"""Render isometrico de un modelo 3D (.glb) en N direcciones con Blender sin ventana.

Camara ortografica a `--elev` grados de elevacion (30 por defecto), luz clave fija arriba a la izquierda
(fija respecto a la camara: gira el modelo, no la luz), fondo transparente. Monta una hoja Nx1 con todas
las direcciones recortadas al mismo encuadre y a `--height` px de alto.

Orden de direcciones (giro de 45 en 45 en sentido horario visto desde arriba):
    0 = de frente a camara (S), 1 = SO, 2 = O, 3 = NO, 4 = espaldas (N), 5 = NE, 6 = E, 7 = SE

Uso:
    D:/Blender/blender-5.3.1-windows-x64/blender.exe -b --factory-startup -P tools/artgen/blender/render_iso.py -- \
        --input art/source/phase0/halbert.glb --out art/phase0/halbert_8dir.png --dirs 8 --height 256

Modo animacion (personaje con rig de rig_humanoid.py, acciones de anims_humanoid.py):
    blender.exe -b --factory-startup -P tools/artgen/blender/render_iso.py -- \
        --blend art/source/phase0/halbert_rigged.blend --anims idle,walk,cast --frames 8 \
        --out-dir assets/characters/halbert --name halbert --height 256
    -> <name>_<anim>_sheet.png (filas = direcciones en orden n, ne, e, se, s, sw, w, nw; columnas = fotogramas),
       <name>_sheets.json (celda, pivote en los pies, orden). Mismo angulo, luz, escala y pivote en todas las hojas.

Opciones: --yaw-offset GRADOS (si el modelo no mira a -Y), --tilt GRADOS (enderezar modelos inclinados), --samples N, --engine eevee|cycles,
--frames-dir CARPETA (guarda tambien cada direccion suelta).
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--input", default=None, help="modelo .glb/.obj (modo estatico)")
    p.add_argument("--out", default=None, help="hoja Nx1 (modo estatico)")
    p.add_argument("--blend", default=None, help=".blend con armadura y malla (modo animacion)")
    p.add_argument("--anims", default="idle,walk,cast")
    p.add_argument("--frames", type=int, default=8)
    p.add_argument("--out-dir", default=None)
    p.add_argument("--name", default="sprite")
    p.add_argument("--ppu", type=float, default=None,
                   help="pixeles por unidad fijos (misma escala entre personajes); sin el, se ajusta a --height")
    p.add_argument("--model-scale", type=float, default=1.0,
                   help="escala del modelo (p.ej. 1.17 si el cuerpo mide 1.8 porque el arma sobresale)")
    p.add_argument("--exposure", type=float, default=0.55, help="exposicion (pasos) para acercarse al concept")
    p.add_argument("--glow", type=float, default=2.5,
                   help="emision suave en zonas cian saturadas de la textura (cristal); 0 = sin emision")
    p.add_argument("--dirs", type=int, default=8)
    p.add_argument("--recolor", default=None, choices=[None, "novice", "acolyte"],
                   help="tunica de otro miembro de la Orden sobre el mismo modelo (ver RECOLOR)")
    p.add_argument("--height", type=int, default=256)
    p.add_argument("--elev", type=float, default=30.0)
    p.add_argument("--yaw-offset", type=float, default=0.0)
    p.add_argument("--tilt", type=float, default=0.0,
                   help="giro corrector en X (grados) si el modelo sale inclinado (p.ej. de una imagen cenital)")
    p.add_argument("--res", type=int, default=None, help="resolucion de render cuadrada antes de recortar")
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--ortho", type=float, default=3.2, help="ancho visible en unidades (agrandar si la sombra o la muerte se cortan)")
    p.add_argument("--shadow-catcher", action="store_true",
                   help="(cycles) plano en z=0 que recoge la sombra y la oclusion de contacto dentro del sprite")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--frames-dir", default=None)
    return p.parse_args(argv)


def set_engine(scene, which, samples):
    if which == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
        except Exception as e:  # sin GPU: CPU
            print("cycles GPU no disponible:", e)
        return
    for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = name
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = samples
    except AttributeError:
        pass


def import_model(path, tilt_x=0.0):
    """Importa el modelo bajo dos empties: `yaw` (giro de direccion, en el origen) y `fit`
    (inclinacion correctora `tilt_x`, escala a 2 unidades de alto, centrado y pies en z=0)."""
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise SystemExit(f"formato no soportado: {ext}")
    objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        raise SystemExit("el archivo no tiene mallas")
    yaw = bpy.data.objects.new("model_yaw", None)
    fit = bpy.data.objects.new("model_fit", None)
    for e in (yaw, fit):
        bpy.context.scene.collection.objects.link(e)
    fit.parent = yaw
    for o in objs:
        if o.parent is None:
            o.parent = fit
    fit.rotation_euler = (math.radians(tilt_x), 0, 0)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    h = mx.z - mn.z
    s = 2.0 / h if h > 0 else 1.0
    fit.scale = (s, s, s)
    fit.location = -Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)) * s
    bpy.context.view_layer.update()
    return yaw, meshes


def setup_scene(args):
    scene = bpy.context.scene
    set_engine(scene, args.engine, args.samples)
    scene.render.resolution_x = scene.render.resolution_y = args.res
    scene.render.film_transparent = True
    scene.render.use_motion_blur = False  # sin estelas entre fotogramas (el sprite debe ser nitido)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"  # respeta los colores de la textura
    scene.view_settings.exposure = args.exposure
    # luz ambiente suave
    world = bpy.data.worlds.new("w") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.42, 0.43, 0.46, 1.0)
        bg.inputs[1].default_value = 0.8

    # camara ortografica mirando al origen desde -Y, a `elev` grados
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    el = math.radians(args.elev)
    dist = 10.0
    target = Vector((0, 0, 1.0))
    cam.location = target + Vector((0, -math.cos(el) * dist, math.sin(el) * dist))
    cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    cam_data.ortho_scale = getattr(args, "ortho", 3.2)
    cam_data.clip_end = 100
    scene.camera = cam

    # luz clave: arriba a la izquierda de la pantalla, fija respecto a la camara
    key = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
    key.data.energy = 3.5
    key.data.angle = math.radians(8)
    # sol alto (unos 60 grados): sombras cortas y legibles en isometrica; misma luz para personajes y entorno
    key.rotation_euler = (math.radians(28), math.radians(-24), math.radians(-30))
    scene.collection.objects.link(key)
    # relleno frio y tenue desde la derecha
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy = 0.8
    fill.data.color = (0.75, 0.85, 1.0)
    fill.rotation_euler = (math.radians(70), math.radians(45), math.radians(40))
    fill.data.use_shadow = False  # el relleno no proyecta sombra (una sola sombra, la de la luz clave)
    scene.collection.objects.link(fill)
    return scene


def add_shadow_catcher(scene, size=40.0):
    """Plano en el suelo (z=0) que solo deja ver la sombra que recibe (Cycles). La sombra sale con la misma luz
    clave que el entorno, y el plano tambien recoge la oclusion de contacto bajo los pies."""
    if scene.render.engine != "CYCLES":
        raise SystemExit("--shadow-catcher necesita --engine cycles")
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    pl = bpy.context.active_object
    pl.name = "shadow_catcher"
    pl.is_shadow_catcher = True
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    return pl


def render_dir(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)  # origen abajo-izquierda
    bpy.data.images.remove(img)
    return px


def add_glow(strength, hue=0.52, hue_width=0.07, sat_min=0.5):
    """Emision suave donde la textura base es cian saturado (el cristal del baculo), sin tocar el resto."""
    if strength <= 0:
        return 0
    n_done = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf or not bsdf.inputs["Base Color"].is_linked:
            continue
        src = bsdf.inputs["Base Color"].links[0].from_socket
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.mode = "HSV"
        nt.links.new(src, sep.inputs[0])

        def math_node(op, a=None, b=None, clamp=False):
            m = nt.nodes.new("ShaderNodeMath")
            m.operation = op
            m.use_clamp = clamp
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    m.inputs[i].default_value = v
                else:
                    nt.links.new(v, m.inputs[i])
            return m.outputs[0]

        d = math_node("ABSOLUTE", math_node("SUBTRACT", sep.outputs[0], hue))
        hue_m = math_node("SUBTRACT", 1.0, math_node("DIVIDE", d, hue_width), clamp=True)
        sat_m = math_node("DIVIDE", math_node("SUBTRACT", sep.outputs[1], sat_min), 0.2)
        sat_m = math_node("MINIMUM", math_node("MAXIMUM", sat_m, 0.0), 1.0)
        val_m = math_node("GREATER_THAN", sep.outputs[2], 0.45)
        mask = math_node("MULTIPLY", math_node("MULTIPLY", hue_m, sat_m), val_m)
        nt.links.new(src, bsdf.inputs["Emission Color"])
        nt.links.new(math_node("MULTIPLY", mask, strength), bsdf.inputs["Emission Strength"])
        n_done += 1
    return n_done


# tunicas de otros miembros de la Orden a partir de un modelo existente: los tonos oscuros y no muy saturados
# (tela, pelo) pasan a una rampa nueva por luminosidad; piel, madera y el cristal (claros o saturados) quedan
RECOLOR = {
    "novice": {"dark": (0.09, 0.055, 0.03), "light": (0.5, 0.36, 0.2), "gain": 2.6, "sat": 0.28},
    "acolyte": {"dark": (0.2, 0.24, 0.3), "light": (0.82, 0.88, 0.94), "gain": 2.4, "sat": 0.28},
}


def add_recolor(preset):
    if not preset:
        return 0
    cfg = RECOLOR[preset]
    n_done = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf or not bsdf.inputs["Base Color"].is_linked:
            continue
        src = bsdf.inputs["Base Color"].links[0].from_socket
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.mode = "HSV"
        nt.links.new(src, sep.inputs[0])
        # mascara: oscuro (V < ~0.5) y no muy saturado (S < ~0.6); piel: tono anaranjado fuera
        mv = nt.nodes.new("ShaderNodeMapRange")
        mv.inputs["From Min"].default_value = 0.55
        mv.inputs["From Max"].default_value = 0.42
        nt.links.new(sep.outputs[2], mv.inputs["Value"])
        ms = nt.nodes.new("ShaderNodeMapRange")
        ms.inputs["From Min"].default_value = 0.7
        ms.inputs["From Max"].default_value = 0.55
        nt.links.new(sep.outputs[1], ms.inputs["Value"])
        hd = nt.nodes.new("ShaderNodeMath")
        hd.operation = "ABSOLUTE"
        hs = nt.nodes.new("ShaderNodeMath")
        hs.operation = "SUBTRACT"
        hs.inputs[1].default_value = 0.07
        nt.links.new(sep.outputs[0], hs.inputs[0])
        nt.links.new(hs.outputs[0], hd.inputs[0])
        mh = nt.nodes.new("ShaderNodeMapRange")  # 0 en tonos de piel (H ~ 0.07), 1 en el resto
        mh.inputs["From Min"].default_value = 0.05
        mh.inputs["From Max"].default_value = 0.1
        nt.links.new(hd.outputs[0], mh.inputs["Value"])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        nt.links.new(mv.outputs[0], m1.inputs[0])
        nt.links.new(ms.outputs[0], m1.inputs[1])
        mk = nt.nodes.new("ShaderNodeMath")
        mk.operation = "MULTIPLY"
        nt.links.new(m1.outputs[0], mk.inputs[0])
        nt.links.new(mh.outputs[0], mk.inputs[1])
        gain = nt.nodes.new("ShaderNodeMath")
        gain.operation = "MULTIPLY"
        gain.use_clamp = True
        gain.inputs[1].default_value = cfg["gain"]
        nt.links.new(sep.outputs[2], gain.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = cfg["dark"] + (1,)
        ramp.color_ramp.elements[1].color = cfg["light"] + (1,)
        nt.links.new(gain.outputs[0], ramp.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(mk.outputs[0], mix.inputs["Factor"])
        nt.links.new(src, mix.inputs["A"])
        nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        n_done += 1
    return n_done


DIR_NAMES = ["s", "sw", "w", "nw", "n", "ne", "e", "se"]   # indice = giro de 45 en sentido horario
SHEET_ROWS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]  # orden de filas en las hojas


def resize_rgba(a, scale):
    """Escalado bilineal premultiplicado con numpy (sin PIL dentro de Blender)."""
    ch, cw = a.shape[:2]
    oh, ow = max(1, round(ch * scale)), max(1, round(cw * scale))
    yi = (np.arange(oh) + 0.5) / scale - 0.5
    xi = (np.arange(ow) + 0.5) / scale - 0.5
    y0_ = np.clip(np.floor(yi).astype(int), 0, ch - 1)
    x0_ = np.clip(np.floor(xi).astype(int), 0, cw - 1)
    y1_ = np.clip(y0_ + 1, 0, ch - 1)
    x1_ = np.clip(x0_ + 1, 0, cw - 1)
    wy = np.clip(yi - y0_, 0, 1)[:, None, None]
    wx = np.clip(xi - x0_, 0, 1)[None, :, None]
    a = a.copy()
    a[:, :, :3] *= a[:, :, 3:4]
    r = (a[y0_][:, x0_] * (1 - wy) * (1 - wx) + a[y0_][:, x1_] * (1 - wy) * wx
         + a[y1_][:, x0_] * wy * (1 - wx) + a[y1_][:, x1_] * wy * wx)
    al = r[:, :, 3:4]
    r[:, :, :3] = np.where(al > 1e-4, r[:, :, :3] / np.maximum(al, 1e-4), 0)
    return r


def save_rgba(arr_top_down, path):
    """Guarda un array (filas de arriba abajo) como PNG con alfa."""
    arr = np.ascontiguousarray(arr_top_down[::-1])
    im = bpy.data.images.new(os.path.basename(path), arr.shape[1], arr.shape[0], alpha=True)
    im.pixels[:] = arr.astype(np.float32).ravel()
    im.filepath_raw = os.path.abspath(path)
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def anim_mode(args):
    import json
    import tempfile
    from bpy_extras.object_utils import world_to_camera_view
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import anims_humanoid as ah

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    yaw = bpy.data.objects.new("model_yaw", None)
    bpy.context.scene.collection.objects.link(yaw)
    arm.parent = yaw
    yaw.scale = (args.model_scale,) * 3
    # "--anims idle,walk,hit:5,death:10": fotogramas por animacion (por defecto --frames o los de anims_humanoid)
    nf = {}
    for item in [n.strip() for n in args.anims.split(",") if n.strip()]:
        n, _, k = item.partition(":")
        nf[n] = int(k) if k else ah.FRAMES.get(n, args.frames)
    names = list(nf)
    acts = {n: bpy.data.actions.get(n) for n in names}
    missing = [n for n, a in acts.items() if a is None]
    if missing:  # el .blend no las trae: crearlas
        acts.update(ah.make_actions(arm, {n: nf[n] for n in missing}, missing))
    args.res = args.res or 512
    scene = setup_scene(args)
    print(f"emision en {add_glow(args.glow)} material(es)")
    print(f"tunica recoloreada en {add_recolor(args.recolor)} material(es)")
    if args.shadow_catcher:
        add_shadow_catcher(scene)
    scene.frame_start, scene.frame_end = 1, max(nf.values())
    tmp = os.path.join(tempfile.gettempdir(), "render_iso_tmp")
    os.makedirs(tmp, exist_ok=True)
    # pivote: el origen (pies) proyectado en la imagen
    bpy.context.view_layer.update()  # sin esto la camara aun no tiene su matriz y el pivote sale mal
    uv = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
    piv_x, piv_y = uv.x * args.res, uv.y * args.res  # y desde abajo
    raw = {}
    for an in names:
        ah.set_action(arm, acts[an])
        for di in range(8):
            yaw.rotation_euler = (0, 0, math.radians(args.yaw_offset - di * 45.0))
            for f in range(nf[an]):
                scene.frame_set(f + 1)
                raw[(an, di, f)] = render_dir(scene, os.path.join(tmp, "f.png"))
        print(f"{an}: {8 * nf[an]} fotogramas")
    # encuadre comun a TODO (mismo tamano de celda y mismo pivote en todas las hojas)
    for r in raw.values():  # ruido del shadow catcher: alfas minimas fuera
        r[r[:, :, 3] < 0.03] = 0.0
    alpha = np.max(np.stack([r[:, :, 3] for r in raw.values()]), axis=0)
    ys, xs = np.nonzero(alpha > 0.03)
    pad = 4
    y0, y1 = max(0, ys.min() - pad), min(args.res, ys.max() + 1 + pad)
    # centrado horizontal en el pivote para que el sprite no "baile" al voltear
    half = int(max(piv_x - xs.min(), xs.max() + 1 - piv_x)) + pad
    x0, x1 = int(round(piv_x)) - half, int(round(piv_x)) + half
    x0, x1 = max(0, x0), min(args.res, x1)
    if args.ppu:  # escala fija: px por unidad del mundo (render: res / ortho_scale px por unidad)
        scale = args.ppu / (args.res / scene.camera.data.ortho_scale)
    else:
        scale = args.height / (y1 - y0) if args.height else 1.0
    cells = {}
    for k, r in raw.items():
        c = r[y0:y1, x0:x1][::-1]  # de arriba abajo
        cells[k] = resize_rgba(c, scale) if abs(scale - 1) > 1e-3 else c
    ch, cw = next(iter(cells.values())).shape[:2]
    pivot = [round((piv_x - x0) * scale, 1), round((y1 - piv_y) * scale, 1)]  # desde arriba-izquierda de la celda
    os.makedirs(args.out_dir, exist_ok=True)
    meta = {"name": args.name, "cell": [cw, ch], "pivot": pivot, "ppu": args.ppu, "model_scale": args.model_scale, "rows": SHEET_ROWS, "frames": args.frames, "anim_frames": nf,
            "elevation": args.elev, "anims": {}}
    for an in names:
        rows = []
        for dn in SHEET_ROWS:
            di = DIR_NAMES.index(dn)
            rows.append(np.concatenate([cells[(an, di, f)] for f in range(nf[an])], axis=1))
        sheet = np.concatenate(rows, axis=0)
        path = os.path.join(args.out_dir, f"{args.name}_{an}_sheet.png")
        save_rgba(sheet, path)
        meta["anims"][an] = os.path.basename(path)
        print(f"hoja {an}: {path} ({sheet.shape[1]}x{sheet.shape[0]}, celda {cw}x{ch})")
    with open(os.path.join(args.out_dir, f"{args.name}_sheets.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    print("pivote (pies) en la celda:", pivot)


def main():
    args = parse_args()
    if args.blend:
        anim_mode(args)
        return
    args.res = args.res or 768
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, _ = import_model(os.path.abspath(args.input), args.tilt)
    scene = setup_scene(args)
    add_glow(args.glow)
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "render_iso_tmp")
    os.makedirs(tmp, exist_ok=True)
    frames = []
    for i in range(args.dirs):
        # sentido horario visto desde arriba -> giro negativo en Z
        root.rotation_euler = (0, 0, math.radians(args.yaw_offset - i * 360.0 / args.dirs))
        bpy.context.view_layer.update()
        frames.append(render_dir(scene, os.path.join(tmp, f"dir_{i}.png")))
        print(f"direccion {i} lista")

    # encuadre comun: union de las cajas con alfa de todas las direcciones
    alpha = np.max(np.stack([f[:, :, 3] for f in frames]), axis=0)
    ys, xs = np.nonzero(alpha > 0.01)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crops = [f[y0:y1, x0:x1] for f in frames]
    ch, cw = crops[0].shape[:2]
    scale = args.height / ch
    ow, oh = max(1, round(cw * scale)), args.height

    def resize(a):  # area simple con numpy (bilineal por muestreo) para no depender de PIL
        yi = (np.arange(oh) + 0.5) / scale - 0.5
        xi = (np.arange(ow) + 0.5) / scale - 0.5
        y0_ = np.clip(np.floor(yi).astype(int), 0, ch - 1)
        x0_ = np.clip(np.floor(xi).astype(int), 0, cw - 1)
        y1_ = np.clip(y0_ + 1, 0, ch - 1)
        x1_ = np.clip(x0_ + 1, 0, cw - 1)
        wy = np.clip(yi - y0_, 0, 1)[:, None, None]
        wx = np.clip(xi - x0_, 0, 1)[None, :, None]
        a = a.copy()
        a[:, :, :3] *= a[:, :, 3:4]  # premultiplicar para no ensuciar bordes
        r = (a[y0_][:, x0_] * (1 - wy) * (1 - wx) + a[y0_][:, x1_] * (1 - wy) * wx
             + a[y1_][:, x0_] * wy * (1 - wx) + a[y1_][:, x1_] * wy * wx)
        al = r[:, :, 3:4]
        r[:, :, :3] = np.where(al > 1e-4, r[:, :, :3] / np.maximum(al, 1e-4), 0)
        return r

    tiles = [resize(c) for c in crops] if abs(scale - 1) > 1e-3 else crops
    sheet = np.concatenate(tiles, axis=1)
    out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0], alpha=True)
    out.pixels[:] = sheet.astype(np.float32).ravel()
    out.filepath_raw = os.path.abspath(args.out)
    out.file_format = "PNG"
    out.save()
    print(f"hoja {args.dirs}x1 guardada: {args.out} ({sheet.shape[1]}x{sheet.shape[0]}, celda {ow}x{oh})")
    if args.frames_dir:
        os.makedirs(args.frames_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(args.out))[0]
        for i, t in enumerate(tiles):
            im = bpy.data.images.new(f"f{i}", t.shape[1], t.shape[0], alpha=True)
            im.pixels[:] = t.astype(np.float32).ravel()
            im.filepath_raw = os.path.join(os.path.abspath(args.frames_dir), f"{base}_d{i}.png")
            im.file_format = "PNG"
            im.save()


if __name__ == "__main__":
    main()
