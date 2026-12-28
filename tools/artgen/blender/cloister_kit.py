"""Kit de claustro modelado (Blender, Cycles): muros altos de sillares con relieve, zocalo, cornisa,
contrafuertes, arcos ojivales ciegos y pilares de esquina, mas una columna suelta. Misma camara, luz y escala
que render_iso.py / tiles_iso.py. Cada lado de la sala se renderiza entero (con su sombra sobre el suelo y la
oclusion de contacto gracias a un shadow catcher) y Godot lo corta en tiras verticales para el Y-sort.

Geometria real: cada sillar es un bloque biselado con medidas y profundidad algo aleatorias; juntas hundidas
(nucleo de mortero oscuro detras). Material procedural: color por sillar, ruido y picado (bump), humedad
verdosa en la base, suciedad en las juntas (nodo AO de Cycles).

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/cloister_kit.py -- \
        --out-dir assets/environment/claustro --room 12
Salida: wall_<lado>.png (lados v0, u0 = fondo; vN, uN = primer plano), column.png y cloister.json con, por
lado, el pivote (px de la esquina de inicio de la rejilla en la imagen), la esquina de inicio y fin en
coordenadas de rejilla, y px por unidad.
"""
import argparse
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_iso  # noqa: E402

SS = 2


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--room", type=int, default=12, help="lado de la sala en tiles")
    p.add_argument("--tile-units", type=float, default=1.574)
    p.add_argument("--tile-w", type=int, default=256)
    p.add_argument("--height", type=float, default=3.0)
    p.add_argument("--front-height", type=float, default=1.35,
                   help="altura de los muros de primer plano (bajos, estilo Diablo: no tapan la sala)")
    p.add_argument("--thick", type=float, default=0.55)
    p.add_argument("--bay", type=int, default=4, help="tiles entre contrafuertes")
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--seed", type=int, default=11)
    p.add_argument("--sides", default="v0,u0,vN,uN")
    p.add_argument("--no-column", action="store_true")
    p.add_argument("--exposure", type=float, default=0.55)
    p.add_argument("--elev", type=float, default=30.0)
    a = p.parse_args(argv)
    a.engine = "cycles"
    a.res = 512
    return a


# ---------------------------------------------------------------- material
def stone_material():
    m = bpy.data.materials.new("cloister_stone")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.88
    tc = N.new("ShaderNodeTexCoord")
    attr = N.new("ShaderNodeAttribute")
    attr.attribute_name = "blk"          # aleatorio por sillar (0..1)
    attr.attribute_type = "GEOMETRY"
    ramp = N.new("ShaderNodeValToRGB")   # paleta de piedra: gris calido a ocre gris
    # albedo bajo: con Cycles y la misma luz que los personajes la piedra debe quedar en el tono del suelo
    ramp.color_ramp.elements[0].color = (0.085, 0.08, 0.072, 1)
    ramp.color_ramp.elements[1].color = (0.15, 0.135, 0.115, 1)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (0.115, 0.11, 0.1, 1)
    L.new(attr.outputs["Fac"], ramp.inputs["Fac"])
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], noise.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi")  # picado / poros
    vor.inputs["Scale"].default_value = 38.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    def vmul(x, y):
        n = N.new("ShaderNodeVectorMath")
        n.operation = "MULTIPLY"
        L.new(x, n.inputs[0])
        L.new(y, n.inputs[1])
        return n.outputs[0]

    # variacion por sillar * ruido (0.55..1)
    nr = N.new("ShaderNodeMapRange")
    nr.inputs["To Min"].default_value = 0.45
    L.new(noise.outputs["Fac"], nr.inputs["Value"])
    c1 = vmul(ramp.outputs["Color"], nr.outputs["Result"])
    # humedad en la base: factor (0..1) por debajo de ~0.8 u, modulado por el ruido; tinte verdoso oscuro
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    damp = N.new("ShaderNodeMapRange")
    damp.inputs["From Min"].default_value = 0.0
    damp.inputs["From Max"].default_value = 0.8
    damp.inputs["To Min"].default_value = 0.55
    damp.inputs["To Max"].default_value = 0.0
    L.new(sep.outputs["Z"], damp.inputs["Value"])
    wetcol = N.new("ShaderNodeCombineXYZ")  # 1 - k*(1 - tinte)
    wetk = N.new("ShaderNodeVectorMath")
    wetk.operation = "SCALE"
    wetk.inputs[0].default_value = (0.5, 0.42, 0.55)
    L.new(damp.outputs["Result"], wetk.inputs["Scale"])
    one = N.new("ShaderNodeVectorMath")
    one.operation = "SUBTRACT"
    one.inputs[0].default_value = (1.0, 1.0, 1.0)
    L.new(wetk.outputs[0], one.inputs[1])
    c2 = vmul(c1, one.outputs[0])
    # suciedad en juntas y rincones (AO de Cycles)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.12
    aor = N.new("ShaderNodeMapRange")
    aor.inputs["To Min"].default_value = 0.4
    L.new(ao.outputs["AO"], aor.inputs["Value"])
    c3 = vmul(c2, aor.outputs["Result"])
    L.new(c3, bsdf.inputs["Base Color"])
    # relieve: ruido + poros
    bsum = N.new("ShaderNodeMath")
    bsum.operation = "ADD"
    L.new(noise.outputs["Fac"], bsum.inputs[0])
    L.new(vor.outputs["Distance"], bsum.inputs[1])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.01
    L.new(bsum.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mortar_material():
    m = bpy.data.materials.new("mortar")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.07, 0.065, 0.06, 1)
    b.inputs["Roughness"].default_value = 1.0
    return m


# ---------------------------------------------------------------- geometria
class Builder:
    """Acumula sillares biselados en un solo bmesh con el atributo 'blk' (aleatorio por bloque)."""

    def __init__(self, rng):
        self.bm = bmesh.new()
        self.rng = rng
        self.lay = self.bm.faces.layers.float.new("blk")

    def block(self, x0, x1, y0, y1, z0, z1, bevel=0.025, rot=None, center=None):
        bm = self.bm
        before = set(bm.verts)
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r["verts"]
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=vs)
        if rot is not None:
            bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=rot)
        c = center if center is not None else Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        bmesh.ops.translate(bm, vec=c, verts=vs)
        faces = list({f for v in vs for f in v.link_faces})
        edges = list({e for f in faces for e in f.edges})
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, sx / 3, sy / 3, sz / 3), segments=2,
                            profile=0.6, affect="EDGES")
        val = self.rng.random()
        newf = {f for v in bm.verts if v not in before for f in v.link_faces}
        for f in newf:
            f[self.lay] = val

    def to_object(self, name, mat):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        # pasar el atributo de cara a uno de malla que el nodo Attribute lea
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.use_smooth = False
        return ob


def arch_inside(x, z, cx, w, spring, pad=0.0):
    """Hueco de arco apuntado (equilatero) de ancho w, arranque a `spring`: x,z dentro (+pad)."""
    hw = w / 2 + pad
    if z < spring:
        return abs(x - cx) < hw
    r = w + pad
    return (math.hypot(x - (cx + w / 2), z - spring) < r and math.hypot(x - (cx - w / 2), z - spring) < r
            and z < spring + w * math.sin(math.pi / 3) + pad)


def build_wall(args, length, rng, visible_face_y, with_features=True, height=None):
    """Muro en coordenadas locales: x a lo largo [0, length], y = grosor [0, T] (y=0 = linea de la rejilla),
    z arriba. `visible_face_y` = 0 (cara interior hacia camara) o T (exterior hacia camara): ahi van
    contrafuertes y arcos."""
    T, H = args.thick, (height or args.height)
    b = Builder(rng)
    gap = 0.012
    plinth_h, cornice_h, cop_h = 0.42, 0.18, 0.14
    face_sign = -1.0 if visible_face_y == 0 else 1.0
    # zocalo: sobresale 0.07 hacia ambos lados
    x = 0.0
    while x < length - 1e-3:
        w = min(rng.uniform(0.6, 1.1), length - x)
        b.block(x + gap, x + w - gap, -0.07, T + 0.07, 0.0, plinth_h - gap, bevel=0.03)
        x += w
    # arcos ciegos: uno por crujia, centrado entre contrafuertes
    bay_len = args.bay * args.tile_units
    arches = []
    if with_features:
        k = 0
        while (k + 0.5) * bay_len < length:
            arches.append(((k + 0.5) * bay_len, 1.5, plinth_h + 0.75))
            k += 1
    # hiladas de sillares
    z = plinth_h
    top = H - cornice_h - cop_h
    while z < top - 0.05:
        h = min(rng.uniform(0.26, 0.36), top - z)
        x = -rng.uniform(0, 0.5)
        while x < length - 1e-3:
            w = rng.uniform(0.36, 0.78)
            x0, x1 = max(x, 0.0), min(x + w, length)
            if x1 - x0 > 0.06:
                cx = (x0 + x1) / 2
                hit = any(arch_inside(px, pz, ax, aw, asp, pad=0.12)
                          for (ax, aw, asp) in arches for px in (x0 + 0.03, cx, x1 - 0.03)
                          for pz in (z + 0.03, z + h - 0.03))
                inset = rng.uniform(-0.012, 0.012)
                ya, yb = 0.0 + inset * (visible_face_y == 0), T - inset * (visible_face_y != 0)
                if not hit:
                    b.block(x0 + gap, x1 - gap, ya, yb, z + gap, z + h - gap, bevel=0.022)
                else:  # trocear y conservar lo que queda fuera del hueco
                    n = 4
                    for q in range(n):
                        qa, qb = x0 + (x1 - x0) * q / n, x0 + (x1 - x0) * (q + 1) / n
                        pts = [(px, pz) for px in (qa + 0.01, (qa + qb) / 2, qb - 0.01) for pz in (z + 0.03, z + h - 0.03)]
                        if not any(arch_inside(px, pz, ax, aw, asp, pad=0.12) for (ax, aw, asp) in arches
                                   for (px, pz) in pts):
                            b.block(qa + gap, qb - gap, ya, yb, z + gap, z + h - gap, bevel=0.015)
                        elif any(arch_inside((qa + qb) / 2, z + h / 2, ax, aw, asp) for (ax, aw, asp) in arches):
                            # dentro del hueco: el mismo aparejo, rehundido 0.16 (fondo del arco ciego)
                            yr = (0.16, T) if visible_face_y == 0 else (0.0, T - 0.16)
                            b.block(qa + gap, qb - gap, yr[0], yr[1], z + gap, z + h - gap, bevel=0.015)
            x += w
        z += h
    # cornisa y albardilla
    x = 0.0
    while x < length - 1e-3:
        w = min(rng.uniform(0.7, 1.2), length - x)
        b.block(x + gap, x + w - gap, -0.09, T + 0.09, top, top + cornice_h - gap, bevel=0.04)
        b.block(x + gap, x + w - gap, -0.03, T + 0.03, top + cornice_h, H, bevel=0.05)
        x += w
    for (ax, aw, asp) in arches:
        _arch(b, ax, aw, asp, visible_face_y, T, rng)
    # contrafuertes en la cara visible, en cada limite de crujia (no en los extremos: ahi van los pilares)
    if with_features:
        k = 1
        while k * bay_len < length - 0.2:
            _buttress(b, k * bay_len, face_sign, visible_face_y, T, H - 0.35, rng)
            k += 1
    return b


def _arch(b, cx, w, spring, vy, T, rng):
    """Arco apuntado ciego: dovelas alrededor del hueco, jambas y fondo rehundido (0.16 u)."""
    rec = 0.16
    # fondo rehundido
    y0, y1 = (rec, T) if vy == 0 else (0.0, T - rec)
    apex = spring + w * math.sin(math.pi / 3)
    # jambas
    z = 0.42
    while z < spring - 0.02:
        h = min(0.32, spring - z)
        for side in (-1, 1):
            xc = cx + side * (w / 2 + 0.11)
            b.block(xc - 0.11, xc + 0.11, -0.03 if vy == 0 else 0.0, T if vy == 0 else T + 0.03,
                    z + 0.01, z + h - 0.01, bevel=0.02)
        z += h
    # dovelas: 7 por lado siguiendo cada arco
    n = 7
    for side in (-1, 1):
        ccx = cx - side * w / 2  # centro del arco de este lado
        for i in range(n):
            a0 = math.radians(60) * i / n
            a1 = math.radians(60) * (i + 1) / n
            am = (a0 + a1) / 2
            r = w + 0.11
            px = ccx + side * r * math.cos(am)
            pz = spring + r * math.sin(am)
            seg = 2 * r * math.sin((a1 - a0) / 2) - 0.02
            rot = Matrix.Rotation(-side * am, 3, "Y")  # eje largo de la dovela tangente al arco
            yc = (T / 2 - 0.015) if vy == 0 else (T / 2 + 0.015)
            b.block(0, 0.22, 0, T + 0.03, 0, seg, bevel=0.018, rot=rot, center=Vector((px, yc, pz)))


def _buttress(b, x, face_sign, vy, T, H, rng):
    """Contrafuerte de sillares en la cara visible: dos cuerpos escalonados con remate inclinado."""
    w, d1, d2 = 0.6, 0.42, 0.26
    y_face = 0.0 if vy == 0 else T
    z = 0.0
    while z < H - 0.05:
        h = min(rng.uniform(0.3, 0.42), H - z)
        d = d1 if z < H * 0.55 else d2
        ya, yb = sorted((y_face, y_face + face_sign * d))
        b.block(x - w / 2 + 0.01, x + w / 2 - 0.01, ya, yb, z + 0.01, z + h - 0.01, bevel=0.025)
        z += h
    ya, yb = sorted((y_face, y_face + face_sign * (d2 + 0.04)))
    b.block(x - w / 2 - 0.03, x + w / 2 + 0.03, ya, yb, H, H + 0.16, bevel=0.04)


def build_pillar(rng, H):
    """Pilar de esquina macizo (0.8 x 0.8) un poco mas alto que el muro, con base y remate."""
    b = Builder(rng)
    s = 0.4
    b.block(-s - 0.08, s + 0.08, -s - 0.08, s + 0.08, 0, 0.45, bevel=0.04)
    z = 0.45
    while z < H + 0.2:
        h = min(rng.uniform(0.3, 0.42), H + 0.2 - z)
        b.block(-s, s, -s, s, z + 0.01, z + h - 0.01, bevel=0.03)
        z += h
    b.block(-s - 0.1, s + 0.1, -s - 0.1, s + 0.1, H + 0.2, H + 0.38, bevel=0.05)
    b.block(-s + 0.05, s - 0.05, -s + 0.05, s - 0.05, H + 0.38, H + 0.62, bevel=0.07)
    return b


def build_column(rng):
    """Columna gotica exenta: basa, fuste de tambores, capitel."""
    b = Builder(rng)
    b.block(-0.36, 0.36, -0.36, 0.36, 0, 0.22, bevel=0.04)
    b.block(-0.28, 0.28, -0.28, 0.28, 0.22, 0.36, bevel=0.05)
    me_cyl = []
    z = 0.36
    while z < 2.45:
        h = min(rng.uniform(0.42, 0.6), 2.45 - z)
        bm = b.bm
        before = set(bm.verts)
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.2, radius2=0.2, depth=h - 0.015)
        bmesh.ops.translate(bm, vec=(0, 0, z + h / 2), verts=r["verts"])
        val = rng.random()
        for f in {f for v in bm.verts if v not in before for f in v.link_faces}:
            f[b.lay] = val
        z += h
    b.block(-0.3, 0.3, -0.3, 0.3, 2.45, 2.65, bevel=0.05)
    b.block(-0.36, 0.36, -0.36, 0.36, 2.65, 2.8, bevel=0.04)
    return b


# ---------------------------------------------------------------- render
def grid_axes(a):
    s = math.sqrt(0.5)
    return Vector((s, -s, 0)) * a, Vector((-s, -s, 0)) * a  # u: abajo-derecha; v: abajo-izquierda


def side_frame(side, N, a):
    """Esquina de inicio (rejilla), direccion a lo largo (u o v), hacia fuera de la sala, y cara visible."""
    U, V = grid_axes(a)
    if side == "v0":
        return (0, 0), (N, 0), U, -V, 0
    if side == "u0":
        return (0, 0), (0, N), V, -U, 0
    if side == "vN":
        return (0, N), (N, N), U, V, 1
    if side == "uN":
        return (N, 0), (N, N), V, U, 1
    raise ValueError(side)


def place(ob, origin, along, outward):
    X = along.normalized()
    Y = outward.normalized()
    Z = Vector((0, 0, 1))
    M = Matrix((X, Y, Z)).transposed().to_4x4()
    M.translation = origin
    ob.matrix_world = M
    if M.to_3x3().determinant() < 0:  # base izquierda: corregir normales al aplicar
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        ob.select_set(False)


def render_objects(scene, args, out, name, world_pivot, pts):
    """Encuadra los puntos `pts` (mundo), renderiza con supermuestreo y recorta; pivote = proyeccion de
    `world_pivot`. Devuelve (tamano, pivote px)."""
    from bpy_extras.object_utils import world_to_camera_view
    ppu = args.tile_w / (args.tile_units * math.sqrt(2))
    cam = scene.camera
    el = math.radians(args.elev)
    c = sum(pts, Vector()) / len(pts)
    cam.location = c + Vector((0, -math.cos(el) * 40, math.sin(el) * 40))
    cam.data.clip_end = 200
    # extension en pantalla
    right = Vector((1, 0, 0))
    up = Vector((0, math.sin(el), math.cos(el)))
    xs = [(p - c).dot(right) for p in pts]
    ys = [(p - c).dot(up) for p in pts]
    wu = (max(xs) - min(xs)) + 1.2
    hu = (max(ys) - min(ys)) + 1.2
    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2
    cam.location += right * cx + up * cy
    ortho = max(wu, hu)
    cam.data.ortho_scale = ortho
    res_x = int(round(wu * ppu * SS))
    res_y = int(round(hu * ppu * SS))
    if wu >= hu:
        cam.data.sensor_fit = "HORIZONTAL"
    else:
        cam.data.sensor_fit = "VERTICAL"
    scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
    bpy.context.view_layer.update()
    tmp = os.path.join(out, f"_{name}.png")
    px = render_iso.render_dir(scene, tmp)
    os.remove(tmp)
    px = np.ascontiguousarray(np.clip(px[::-1], 0, 1))
    px[px[..., 3] < 0.03] = 0.0
    uv = world_to_camera_view(scene, cam, world_pivot)
    piv = (uv.x * res_x, (1 - uv.y) * res_y)
    ys_, xs_ = np.nonzero(px[..., 3] > 0.03)
    x0, x1 = max(xs_.min() - 2, 0), min(xs_.max() + 3, res_x)
    y0, y1 = max(ys_.min() - 2, 0), min(ys_.max() + 3, res_y)
    x0 -= x0 % SS
    y0 -= y0 % SS
    x1 += (SS - (x1 - x0) % SS) % SS
    y1 += (SS - (y1 - y0) % SS) % SS
    crop = px[y0:y1, x0:x1]
    im = render_iso.resize_rgba(crop, 1.0 / SS)
    path = os.path.join(out, f"{name}.png")
    render_iso.save_rgba(im, path)
    pv = [round((piv[0] - x0) / SS, 1), round((piv[1] - y0) / SS, 1)]
    print("render", path, im.shape[1], "x", im.shape[0], "pivote", pv)
    return [im.shape[1], im.shape[0]], pv


def clear_geometry():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    args = parse()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = render_iso.setup_scene(args)
    scene.cycles.use_denoising = True
    stone = stone_material()
    mortar = mortar_material()
    N, a = args.room, args.tile_units
    length = N * a
    meta = {"room": N, "tile_units": a, "px_per_unit": args.tile_w / (a * math.sqrt(2)), "height": args.height,
            "front_height": args.front_height, "sides": {}}
    jp = os.path.join(out, "cloister.json")
    if os.path.exists(jp):  # renders parciales (--sides): conservar los demas lados
        with open(jp, encoding="utf-8") as f:
            old = json.load(f)
        if old.get("room") == N:
            meta["sides"].update(old.get("sides", {}))
            if "column" in old:
                meta["column"] = old["column"]
    for side in args.sides.split(","):
        clear_geometry()
        render_iso.add_shadow_catcher(scene, size=200)
        g0, g1, along, outward, vis = side_frame(side, N, a)
        U, V = grid_axes(a)
        origin = U * g0[0] + V * g0[1]
        rng = random.Random(args.seed + hash(side) % 1000)
        hw = args.height if vis == 0 else args.front_height
        w = build_wall(args, length, rng, 0 if vis == 0 else args.thick, with_features=(vis == 0), height=hw)
        wall = w.to_object(f"wall_{side}", stone)
        place(wall, origin, along, outward)
        # nucleo de mortero (se ve en las juntas)
        bpy.ops.mesh.primitive_cube_add(size=1)
        core = bpy.context.active_object
        core.scale = (length - 0.02, args.thick - 0.36, hw - 0.1)  # detras del fondo de los arcos
        core.location = (length / 2, args.thick / 2, (hw - 0.1) / 2)
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
        core.data.materials.append(mortar)
        place(core, origin, along, outward)
        # pilares en ambas esquinas
        for gp in (g0, g1):
            pb = build_pillar(random.Random(args.seed + 7), hw)
            p = pb.to_object("pillar", stone)
            p.location = U * gp[0] + V * gp[1] + outward.normalized() * (args.thick / 2)
        end = U * g1[0] + V * g1[1]
        Hh = hw + 0.7
        pts = [origin, end, origin + Vector((0, 0, Hh)), end + Vector((0, 0, Hh)),
               origin + outward.normalized() * (args.thick + 0.6), end + outward.normalized() * (args.thick + 0.6),
               origin - outward.normalized() * 1.2, end - outward.normalized() * 1.2]
        size, piv = render_objects(scene, args, out, f"wall_{side}", origin, pts)
        meta["sides"][side] = {"file": f"wall_{side}.png", "size": size, "pivot": piv,
                               "start": list(g0), "end": list(g1), "front": vis == 1}
    if args.no_column:
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        print("ok", out)
        return
    # columna exenta
    clear_geometry()
    render_iso.add_shadow_catcher(scene, size=60)
    col = build_column(random.Random(args.seed + 3)).to_object("column", stone)
    pts = [Vector((x, y, z)) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (0, 2.9)] + [Vector((1.8, 1.2, 0))]
    size, piv = render_objects(scene, args, out, "column", Vector((0, 0, 0)), pts)
    meta["column"] = {"file": "column.png", "size": size, "pivot": piv}
    with open(os.path.join(out, "cloister.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("ok", out)


if __name__ == "__main__":
    main()
