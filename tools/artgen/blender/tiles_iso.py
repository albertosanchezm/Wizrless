"""Tiles y props isometricos 2:1 con la MISMA camara, luz y escala que los sprites de render_iso.py.

- Suelo: losas de piedra gotica con textura procedural (numpy) en un cuadrado de lado `--tile-units`, girado 45
  grados y visto a 30 grados de elevacion -> rombo 2:1 exacto (`--tile-w` x tile-w/2 px). La junta de mortero
  se reparte a medias en los bordes del cuadrado, asi que cualquier variante casa con cualquier otra sin costuras.
- Muro bajo de claustro: bloque de sillares (textura Brick de Blender) a lo largo de un lado del tile, en las dos
  orientaciones de la rejilla (u = hacia abajo-derecha en pantalla, v = hacia abajo-izquierda).
- Props .glb (p.ej. el brasero de Pixal3D): mismo encuadre, altura en unidades del mundo.

Escala: el lado del rombo mide tile_units*sqrt(2) unidades = tile_w px, asi que px/unidad = tile_w/(tile_units*sqrt 2).
Con tile_w 256 y tile_units 1.574 salen 115 px/unidad = --ppu 115 de render_iso (Halbert ~230 px).

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/tiles_iso.py -- --out-dir assets/environment/claustro \
        --variants 3 --walls --prop art/source/phase0/brasero_v1_pixal3d.glb:brasero:1.0:-45
Salida: floor_v<N>.png, floor_atlas.png, wall_u.png, wall_v.png, <prop>.png, iso_props.json (pivotes en px).
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_iso  # noqa: E402

SS = 2  # supermuestreo: se renderiza al doble y se reduce


def args_parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--tile-w", type=int, default=256)
    p.add_argument("--tile-units", type=float, default=1.574)
    p.add_argument("--period", type=int, default=6, help="el suelo se repite cada P x P tiles (atlas P x P)")
    p.add_argument("--tex-res", type=int, default=3072)
    p.add_argument("--walls", action="store_true")
    p.add_argument("--wall-height", type=float, default=0.85)
    p.add_argument("--prop", action="append", default=[], help="ruta.glb:nombre:altura_unidades[:tilt]")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--exposure", type=float, default=0.55)
    p.add_argument("--elev", type=float, default=30.0)
    p.add_argument("--engine", default="eevee")
    a = p.parse_args(argv)
    a.res = 512
    return a


# ---------------------------------------------------------------- textura de losas (numpy)
def value_noise(rng, n, cells):
    """Ruido de valor PERIODICO (la textura se repite sin costura cada n pixeles)."""
    g = rng.random((cells, cells))
    t = np.linspace(0, cells, n, endpoint=False)
    i = t.astype(int) % cells
    j = (i + 1) % cells
    f = t - np.floor(t)
    f = f * f * (3 - 2 * f)
    a = g[i][:, i]
    b = g[i][:, j]
    c = g[j][:, i]
    d = g[j][:, j]
    fx, fy = f[None, :], f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(rng, n, octaves=(4, 8, 16, 32, 64)):
    out = np.zeros((n, n))
    amp, tot = 1.0, 0.0
    for c in octaves:
        out += value_noise(rng, n, c) * amp
        tot += amp
        amp *= 0.55
    return out / tot


LAYOUTS = [
    [(0, 0, .5, .5), (.5, 0, 1, .5), (0, .5, .5, 1), (.5, .5, 1, 1)],  # 2x2
    [(0, 0, .62, .62), (.62, 0, 1, .38), (.62, .38, 1, 1), (0, .62, .31, 1), (.31, .62, .62, 1)],
    [(0, 0, 1, .34), (0, .34, .45, .68), (.45, .34, 1, .68), (0, .68, .7, 1), (.7, .68, 1, 1)],
    [(0, 0, .5, 1), (.5, 0, 1, .5), (.5, .5, 1, 1)],
]


def stone_texture(seed, n=1024, grout=0.022, bevel=0.03):
    rng = np.random.default_rng(seed)
    lay = LAYOUTS[seed % len(LAYOUTS)]
    y, x = np.mgrid[0:n, 0:n] / n
    height = np.zeros((n, n))
    col = np.zeros((n, n, 3))
    mortar = np.array([0.12, 0.115, 0.105])
    col[:] = mortar
    big = fbm(rng, n)
    fine = fbm(rng, n, (32, 64, 128, 256))
    for (x0, y0, x1, y1) in lay:
        g = grout / 2
        d = np.minimum.reduce([x - x0 - g, x1 - g - x, y - y0 - g, y1 - g - y])
        # bordes irregulares: el ruido mueve el contorno de cada losa
        d = d + (big - 0.5) * 0.012
        m = d > 0
        h = np.clip(d / bevel, 0, 1) ** 0.6
        tone = rng.uniform(0.82, 1.08)
        base = np.array([0.30, 0.285, 0.265]) * tone + rng.normal(0, 0.004, 3)
        c = base[None, None, :] * (0.78 + 0.35 * big[..., None]) * (0.9 + 0.2 * fine[..., None])
        # desgaste: el centro de la losa algo mas claro y liso
        c *= (0.93 + 0.1 * h[..., None])
        col[m] = c[m]
        height[m] = np.maximum(height[m], (h * (0.85 + 0.15 * fine))[m])
    # grietas finas en algunas losas
    for _ in range(rng.integers(1, 4)):
        p = rng.random(2)
        ang = rng.uniform(0, math.pi)
        pts = [p]
        for _s in range(rng.integers(4, 9)):
            ang += rng.normal(0, 0.5)
            p = p + 0.035 * np.array([math.cos(ang), math.sin(ang)])
            pts.append(p)
        for a, b in zip(pts, pts[1:]):
            for t in np.linspace(0, 1, 40):
                q = a + (b - a) * t
                qx, qy = int(q[0] * n), int(q[1] * n)
                if 1 <= qx < n - 1 and 1 <= qy < n - 1:
                    col[qy - 1:qy + 1, qx - 1:qx + 1] *= 0.55
                    height[qy - 1:qy + 1, qx - 1:qx + 1] *= 0.6
    # suciedad en las juntas
    dirt = (height < 0.15)[..., None]
    col = np.where(dirt, col * (0.75 + 0.3 * fine[..., None]), col)
    return np.clip(col, 0, 1), np.clip(height, 0, 1)


def flagstones_periodic(seed, period, n, grout=0.016, bevel=0.035):
    """Losas en hiladas irregulares (anchos y altos aleatorios) sobre un cuadrado de `period` x `period` tiles,
    periodico en ambos ejes: las juntas NO coinciden con los bordes del tile. Medidas en unidades de tile."""
    rng = np.random.default_rng(seed)
    P = period
    rows, y = [], 0.0
    while y < P - 0.3:
        h = rng.uniform(0.24, 0.44)
        rows.append([y, min(y + h, P)])
        y += h
    rows[-1][1] = P
    coord = (np.arange(n, dtype=np.float32) + 0.5) / n * P
    X = np.broadcast_to(coord[None, :], (n, n))
    Y = np.broadcast_to(coord[:, None], (n, n))
    d = np.zeros((n, n), np.float32)
    sid = np.zeros((n, n), np.int32)
    k = 0
    for (y0, y1) in rows:
        ws, tot = [], 0.0
        while tot < P - 0.2:
            w = rng.uniform(0.28, 0.66)
            ws.append(w)
            tot += w
        ws = np.array(ws) * (P / sum(ws))
        bounds = np.concatenate([[0], np.cumsum(ws)])
        off = rng.uniform(0, P)
        r0, r1 = int(y0 / P * n), int(y1 / P * n)
        xs = (X[r0:r1] - off) % P
        idx = np.clip(np.searchsorted(bounds, xs, side="right") - 1, 0, len(ws) - 1)
        dx = np.minimum(xs - bounds[idx], bounds[idx + 1] - xs)
        dy = np.minimum(Y[r0:r1] - y0, y1 - Y[r0:r1])
        d[r0:r1] = np.minimum(dx, dy)
        sid[r0:r1] = idx + k
        k += len(ws)
    big = fbm(rng, n, (3 * P, 6 * P, 12 * P))
    fine = fbm(rng, n, (24 * P, 48 * P, 96 * P))
    stain = fbm(rng, n, (2 * P, 4 * P))
    d = d + (big - 0.5) * 0.02  # bordes algo irregulares
    h = np.clip((d - grout / 2) / bevel, 0, 1) ** 0.6
    tone = rng.uniform(0.85, 1.1, k)[sid]
    warm = rng.uniform(-0.015, 0.015, k)[sid]
    base = np.array([0.30, 0.285, 0.265], np.float32)
    col = base[None, None, :] * tone[..., None]
    col[..., 0] += warm
    col[..., 2] -= warm
    col = col * (0.8 + 0.3 * big[..., None]) * (0.9 + 0.2 * fine[..., None])
    # manchas de humedad / desgaste
    st = np.clip((stain - 0.58) * 3.0, 0, 1)
    col = col * (1 - 0.35 * st[..., None])
    # junta: fina y del tono de la piedra, solo algo mas oscura
    grout_m = (d < grout / 2)[..., None]
    col = np.where(grout_m, col * 0.6, col * (0.92 + 0.08 * h[..., None]))
    # desconchones
    chips = (fine > 0.78) & (h > 0.5)
    col[chips] *= 0.82
    h = np.where(chips, h * 0.7, h)
    return np.clip(col, 0, 1).astype(np.float32), np.clip(h, 0, 1).astype(np.float32)


def np_to_image(name, arr):
    n = arr.shape[0]
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    rgba = np.concatenate([arr, np.ones((n, n, 1))], axis=2)[::-1]  # blender: origen abajo
    img = bpy.data.images.new(name, n, n, alpha=False)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.pack()
    return img


def stone_material(name, col_img, h_img, bump=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = col_img
    th = nt.nodes.new("ShaderNodeTexImage")
    th.image = h_img
    th.image.colorspace_settings.name = "Non-Color"
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.02
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(th.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def brick_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.92
    tex = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.19, 0.18, 0.165, 1)
    br.inputs["Color2"].default_value = (0.15, 0.145, 0.13, 1)
    br.inputs["Mortar"].default_value = (0.07, 0.065, 0.06, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.018
    br.inputs["Brick Width"].default_value = 0.42
    br.inputs["Row Height"].default_value = 0.2
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 0.45
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 0.02
    # sillares en hileras horizontales: (x local a lo largo del muro + y para las testas, z arriba)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs[0], br.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    mix.inputs["Fac"].default_value = 0.6
    nt.links.new(br.outputs["Color"], mix.inputs[1])
    nt.links.new(noise.outputs["Fac"], mix.inputs[2])
    nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------- escena y render
def clear_objects(keep=("cam", "key", "fill")):
    for o in list(bpy.data.objects):
        if o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)


def aim_camera(scene, target, ortho, res_x, res_y, elev):
    cam = scene.camera
    el = math.radians(elev)
    cam.location = Vector(target) + Vector((0, -math.cos(el) * 10, math.sin(el) * 10))
    cam.data.ortho_scale = ortho
    scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
    bpy.context.view_layer.update()


def render_px(scene, path):
    px = render_iso.render_dir(scene, path)  # float 0..1, origen abajo
    return np.ascontiguousarray(np.clip(px[::-1], 0, 1))  # filas de arriba abajo


def project(scene, co):
    from bpy_extras.object_utils import world_to_camera_view
    uv = world_to_camera_view(scene, scene.camera, Vector(co))
    return uv.x * scene.render.resolution_x, (1 - uv.y) * scene.render.resolution_y


def grid_axes():
    """Ejes de la rejilla en el mundo: cuadrado girado 45 grados respecto a la camara (que mira hacia +Y)."""
    s = math.sqrt(0.5)
    return np.array([s, -s, 0.0]), np.array([-s, -s, 0.0])  # u: abajo-derecha en pantalla; v: abajo-izquierda


def make_floor(args, scene, out, meta):
    """Renderiza un bloque de period x period tiles con losas continuas y lo corta en rombos 256x128.
    Atlas de period x period: la casilla (x, y) del TileMapLayer usa el tile (x % P, y % P) y todo encaja."""
    a, w, P = args.tile_units, args.tile_w, args.period
    clear_objects()
    col, h = flagstones_periodic(args.seed, P, args.tex_res)
    mat = stone_material("floor", np_to_image("fc", col), np_to_image("fh", h), bump=0.6)
    bpy.ops.mesh.primitive_plane_add(size=a * P, location=(0, 0, 0), rotation=(0, 0, math.radians(45)))
    pl = bpy.context.active_object
    pl.data.materials.append(mat)
    W = P * w
    aim_camera(scene, (0, 0, 0), a * P * math.sqrt(2), W * SS, W * SS // 2, args.elev)
    px = render_px(scene, os.path.join(out, "_floor.png"))
    os.remove(os.path.join(out, "_floor.png"))
    big = resize(px, W, W // 2)
    th = w // 2
    # mascara de rombo inflada 1 px (los vecinos se solapan con el mismo contenido: sin rendijas)
    yy, xx = np.mgrid[0:th, 0:w].astype(np.float32) + 0.5
    mask = (np.abs(xx - w / 2) / (w / 2) + np.abs(yy - th / 2) / (th / 2)) <= 1.0 + 2.0 / th
    atlas = np.zeros((P * th, P * w, 4), np.float32)
    # orientacion: decidir que esquina del render es el tile (0,0) probando ambos ejes de pantalla
    for i in range(P):
        for j in range(P):
            tx = W // 2 + (i - j) * (w // 2) - w // 2
            ty = (i + j) * (th // 2)
            tile = np.zeros((th, w, 4), np.float32)
            src = big[max(ty, 0):ty + th, max(tx, 0):tx + w]
            tile[:src.shape[0], :src.shape[1]] = src
            tile[..., 3] = np.where(mask, 1.0, 0.0)
            # dentro del rombo inflado puede faltar contenido en el borde exterior del bloque: envolver
            atlas[j * th:(j + 1) * th, i * w:(i + 1) * w] = tile
    # los tiles del borde del bloque no tienen el vecino dentro del render: completar con el lado opuesto
    atlas = _wrap_fill(big, atlas, P, w, th, mask)
    render_iso.save_rgba(atlas, os.path.join(out, "floor_atlas.png"))
    render_iso.save_rgba(big, os.path.join(out, "_floor_block.png"))
    meta["floor"] = {"atlas": "floor_atlas.png", "tile_size": [w, th], "period": P, "atlas_grid": [P, P],
                     "tile_units": a, "px_per_unit": w / (a * math.sqrt(2)),
                     "usage": "set_cell(Vector2i(x, y), 0, Vector2i(x % P, y % P)) con TILE_LAYOUT_DIAMOND_DOWN"}
    print("suelo", P, "x", P, "tiles")


def _wrap_fill(big, atlas, P, w, th, mask):
    """Rellena cada tile leyendo el bloque como un toro: pixel a pixel, coordenadas de rejilla modulo P."""
    H, W = big.shape[:2]
    yy, xx = np.mgrid[0:th, 0:w].astype(np.float32) + 0.5
    for i in range(P):
        for j in range(P):
            X = W / 2 + (i - j) * (w / 2) - w / 2 + xx
            Y = (i + j) * (th / 2) + yy
            # pantalla -> rejilla (u, v) en tiles, envolver, -> pantalla
            u = (X - W / 2) / w + Y / th
            v = Y / th - (X - W / 2) / w
            u, v = u % P, v % P
            Xs = W / 2 + (u - v) * (w / 2)
            Ys = (u + v) * (th / 2)
            xi = np.clip(Xs.astype(int), 0, W - 1)
            yi = np.clip(Ys.astype(int), 0, H - 1)
            t = big[yi, xi].copy()
            t[..., 3] = np.where(mask, 1.0, 0.0)
            atlas[j * th:(j + 1) * th, i * w:(i + 1) * w] = t
    return atlas


def resize(px, w, h):
    return render_iso.resize_rgba(px, w / px.shape[1])


def render_prop(args, scene, out, name, meta, extent):
    """Renderiza lo que haya en escena centrado en el origen; recorta al contenido; pivote = proyeccion del origen."""
    ppu = args.tile_w / (args.tile_units * math.sqrt(2))
    ortho = extent
    res = int(round(ortho * ppu * SS))
    aim_camera(scene, (0, 0, extent * 0.3), ortho, res, res, args.elev)
    px = render_px(scene, os.path.join(out, f"_{name}.png"))
    os.remove(os.path.join(out, f"_{name}.png"))
    piv = project(scene, (0, 0, 0))
    ys, xs = np.nonzero(px[..., 3] > 0.02)
    x0, x1 = max(xs.min() - 2, 0), min(xs.max() + 3, res)
    y0, y1 = max(ys.min() - 2, 0), min(ys.max() + 3, res)
    x0 -= x0 % SS
    y0 -= y0 % SS
    x1 += (SS - (x1 - x0) % SS) % SS
    y1 += (SS - (y1 - y0) % SS) % SS
    crop = px[y0:y1, x0:x1]
    im = resize(crop, crop.shape[1] // SS, crop.shape[0] // SS)
    path = os.path.join(out, f"{name}.png")
    render_iso.save_rgba(im, path)
    pv = [round((piv[0] - x0) / SS, 1), round(min((piv[1] - y0) / SS, im.shape[0] - 4), 1)]
    meta[name] = {"file": f"{name}.png", "size": [im.shape[1], im.shape[0]], "pivot": [float(pv[0]), float(pv[1])]}
    print("prop", path, meta[name])


def make_walls(args, scene, out, meta):
    a = args.tile_units
    u, v = grid_axes()
    for axis_name, axis in (("wall_u", u), ("wall_v", v)):
        clear_objects()
        mat = brick_material(axis_name)
        ang = math.atan2(axis[1], axis[0])
        th = 0.32
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, args.wall_height / 2), rotation=(0, 0, ang))
        body = bpy.context.active_object
        body.scale = (a, th, args.wall_height)
        body.data.materials.append(mat)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, args.wall_height + 0.05), rotation=(0, 0, ang))
        cap = bpy.context.active_object
        cap.scale = (a + 0.02, th + 0.1, 0.1)
        col, h = stone_texture(args.seed + 50, n=512)
        cap.data.materials.append(stone_material("cap", np_to_image("cc", col), np_to_image("ch", h), 0.3))
        for o in (body, cap):
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            o.select_set(False)
        render_prop(args, scene, out, axis_name, meta, extent=a * 1.25)
    # pilar de esquina: une dos muros en cualquier angulo (esquina interior o exterior)
    clear_objects()
    ph = args.wall_height + 0.3
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, ph / 2), rotation=(0, 0, math.radians(45)))
    body = bpy.context.active_object
    body.scale = (0.44, 0.44, ph)
    body.data.materials.append(brick_material("pillar"))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, ph + 0.06), rotation=(0, 0, math.radians(45)))
    cap = bpy.context.active_object
    cap.scale = (0.54, 0.54, 0.12)
    col, h = stone_texture(args.seed + 51, n=512)
    cap.data.materials.append(stone_material("pcap", np_to_image("pc", col), np_to_image("ph", h), 0.3))
    for o in (body, cap):
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.select_set(False)
    render_prop(args, scene, out, "pillar", meta, extent=1.6)


def make_prop(args, scene, out, spec, meta):
    parts = spec.split(":")
    path = ":".join(parts[:-3]) if len(parts) > 4 else parts[0]
    rest = parts[-3:] if len(parts) > 4 else parts[1:]
    name, hgt = rest[0], float(rest[1])
    tilt = float(rest[2]) if len(rest) > 2 else 0.0
    clear_objects()
    root, _ = render_iso.import_model(os.path.abspath(path), tilt)
    root.scale = (hgt / 2.0,) * 3  # import_model normaliza a 2 unidades de alto
    bpy.context.view_layer.update()
    render_prop(args, scene, out, name, meta, extent=max(hgt * 1.4, 1.2))


def main():
    args = args_parse()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = render_iso.setup_scene(args)
    meta = {"elevation": args.elev}
    make_floor(args, scene, out, meta)
    if args.walls:
        make_walls(args, scene, out, meta)
    for spec in args.prop:
        make_prop(args, scene, out, spec, meta)
    with open(os.path.join(out, "iso_props.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("ok", out)


main()
