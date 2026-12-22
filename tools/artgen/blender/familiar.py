"""Familiar de la Orden: pequeno espiritu-lechuza de cristal y luz que flota (no humanoide, sin rig).
Se modela por piezas en Blender (cuerpo, disco facial, ojos, orejas y alas de plumas de cristal), se anima
por fotogramas clave (aleteo, golpe, caida) y se renderiza con la misma camara isometrica que los personajes
(30 grados, 115 px/u) en 8 direcciones. Salida compatible con sprites_export.py (<name>_sheets.json + hojas).

Animaciones: idle (aleteo lento), walk (aleteo rapido, inclinado), cast (alas abiertas que vibran: aviso del
pulso), hit, death (se desploma con las alas plegadas). Sin sombra horneada: flota; Godot le pone una sombra.

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/familiar.py -- --out-dir assets/characters/familiar
"""
import argparse
import json
import math
import os
import sys
import tempfile
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_iso as ri  # noqa: E402

HOVER = 1.05          # altura del centro del cuerpo (u)
FRAMES = {"idle": 6, "walk": 6, "cast": 6, "hit": 3, "death": 7}


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--name", default="familiar")
    p.add_argument("--res", type=int, default=480)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--ppu", type=float, default=115.0)
    return p.parse_args(argv)


def mat(name, base, emit, strength, rough=0.35, layer=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = base + (1,)
    b.inputs["Roughness"].default_value = rough
    if layer:
        # canto mas brillante que la cara (cristal): mezcla por layer weight
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.25
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = emit + (1,)
        mix.inputs["B"].default_value = layer + (1,)
        L.new(lw.outputs["Facing"], mix.inputs["Factor"])
        L.new(mix.outputs["Result"], b.inputs["Emission Color"])
    else:
        b.inputs["Emission Color"].default_value = emit + (1,)
    b.inputs["Emission Strength"].default_value = strength
    return m


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o) if o.name not in bpy.context.scene.collection.objects else None
    if parent:
        o.parent = parent
    return o


def sphere(name, loc, scale, m, parent, segs=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.parent = parent
    return o


def crystal(name, length, radius, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), sides=5):
    """Pluma/espina de cristal: piramide facetada alargada a lo largo de +X desde el origen."""
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius, radius2=0.0, depth=length,
                                    location=(length / 2, 0, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    o.data.materials.append(m)
    o.location = loc
    o.rotation_euler = rot
    o.parent = parent
    return o


def build():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    body_m = mat("body", (0.42, 0.5, 0.62), (0.3, 0.45, 0.75), 0.12, rough=0.5)
    face_m = mat("face", (0.72, 0.7, 0.64), (0.8, 0.72, 0.5), 0.1, rough=0.55)
    eye_m = mat("eye", (1.0, 0.75, 0.25), (1.0, 0.7, 0.2), 3.0, rough=0.2)
    pupil_m = mat("pupil", (0.05, 0.04, 0.08), (0.0, 0.0, 0.0), 0.0, rough=0.3)
    wing_m = mat("wing", (0.08, 0.35, 0.65), (0.05, 0.3, 0.85), 0.8, rough=0.12, layer=(0.55, 0.9, 1.0))
    root = bpy.data.objects.new("familiar", None)
    link(root)
    root.scale = (1.35, 1.35, 1.35)  # mas grande que una lechuza real: que se lea a la distancia de la camara
    bodyp = bpy.data.objects.new("bodyp", None)
    link(bodyp, root)
    bodyp.location = (0, 0, HOVER / 1.35)
    # cuerpo de lechuza: pera achatada; cabeza integrada (las lechuzas no tienen cuello visible)
    sphere("body", (0, 0, 0), (0.2, 0.18, 0.24), body_m, bodyp)
    sphere("belly", (0, -0.07, -0.04), (0.15, 0.12, 0.17), face_m, bodyp)
    head = sphere("head", (0, -0.01, 0.2), (0.19, 0.17, 0.16), body_m, bodyp)
    # disco facial y ojos grandes que brillan (lo que mas se lee a distancia)
    for sx in (-1, 1):
        sphere(f"disc{sx}", (sx * 0.075, -0.12, 0.21), (0.085, 0.04, 0.085), face_m, bodyp)
        sphere(f"eye{sx}", (sx * 0.075, -0.155, 0.215), (0.045, 0.025, 0.045), eye_m, bodyp, segs=16)
        sphere(f"pupil{sx}", (sx * 0.075, -0.175, 0.215), (0.018, 0.01, 0.022), pupil_m, bodyp, segs=12)
        # orejas de cristal
        crystal(f"ear{sx}", 0.16, 0.03, wing_m, bodyp, loc=(sx * 0.11, 0.0, 0.3),
                rot=(0, -math.radians(70), math.radians(90 + sx * 70)))
    # pico
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.022, depth=0.06, location=(0, -0.17, 0.17),
                                    rotation=(math.radians(110), 0, 0))
    beak = bpy.context.active_object
    beak.data.materials.append(eye_m)
    beak.parent = bodyp
    # cola de tres plumas de cristal
    for i, a in enumerate((-18, 0, 18)):
        crystal(f"tail{i}", 0.22, 0.03, wing_m, bodyp, loc=(0, 0.12, -0.15),
                rot=(0, math.radians(55), math.radians(90 + a)))
    # alas: abanico de plumas de cristal en un pivote en cada hombro (gira en el eje Y = adelante-atras)
    wings = {}
    for sx in (-1, 1):
        piv = bpy.data.objects.new(f"wing{sx}", None)
        link(piv, bodyp)
        piv.location = (sx * 0.16, 0.02, 0.06)
        for i, (ln, ang) in enumerate(((0.46, 8), (0.42, -10), (0.36, -28), (0.28, -46))):
            f = crystal(f"feather{sx}_{i}", ln, 0.045 - i * 0.006, wing_m, piv, loc=(0, 0.02 * i, 0),
                        rot=(0, math.radians(-ang), 0), sides=4)
            if sx < 0:  # reflejo: la pluma apunta a -X
                f.rotation_euler = (0, math.radians(180 + ang), 0)
            f.scale = (1, 0.35, 1)  # plumas planas
        wings[sx] = piv
    # nucleo de luz dentro del pecho (luz puntual suave, color de la Orden)
    lt = bpy.data.objects.new("core", bpy.data.lights.new("core", "POINT"))
    lt.data.energy = 2.0
    lt.data.color = (0.75, 0.88, 1.0)
    lt.data.shadow_soft_size = 0.2
    link(lt, bodyp)
    lt.location = (0, -0.25, 0.05)
    return root, bodyp, wings


def pose(bodyp, wings, anim, t):
    """t en [0, 1): flap = angulo del ala (+ arriba), bob = altura, pitch = inclinacion del cuerpo."""
    s = math.sin(t * math.tau)
    flap, bob, pitch, roll = 0.0, 0.0, 0.0, 0.0
    spread = 0.0  # abre el abanico hacia delante
    if anim == "idle":
        flap = 18 + 38 * s
        bob = 0.03 * math.sin(t * math.tau + 1.2)
    elif anim == "walk":
        flap = 10 + 48 * s
        bob = 0.04 * math.sin(t * math.tau + 1.2)
        pitch = 14
    elif anim == "cast":
        # alas abiertas en alto, vibrando, cuerpo erguido: se prepara para lanzarse
        flap = 62 + 10 * math.sin(t * math.tau * 2)
        spread = 25
        bob = 0.06 * t
        pitch = -10
    elif anim == "hit":
        k = math.sin(t * math.pi)
        flap = 30 - 40 * k
        pitch = -25 * k
        bob = 0.05 * k
    elif anim == "death":
        flap = -55 * t
        pitch = 70 * t
        roll = 35 * t
        bob = -(HOVER - 0.18) * t * t
    bodyp.location = (0, 0, (HOVER + bob) / 1.35)
    bodyp.rotation_euler = (math.radians(pitch), math.radians(roll), 0)
    for sx, w in wings.items():
        w.rotation_euler = (math.radians(spread), -sx * math.radians(flap), 0)


def main():
    args = parse()
    root, bodyp, wings = build()
    sargs = SimpleNamespace(engine="eevee", samples=args.samples, res=args.res, exposure=0.55, elev=30.0, ortho=3.2)
    scene = ri.setup_scene(sargs)
    tmp = os.path.join(tempfile.gettempdir(), "familiar_tmp")
    os.makedirs(tmp, exist_ok=True)
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    uv = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
    piv_x, piv_y = uv.x * args.res, uv.y * args.res
    raw = {}
    for an, n in FRAMES.items():
        for di in range(8):
            root.rotation_euler = (0, 0, math.radians(-di * 45.0))
            for f in range(n):
                t = f / n if an in ("idle", "walk", "cast") else f / max(n - 1, 1)
                pose(bodyp, wings, an, t)
                bpy.context.view_layer.update()
                raw[(an, di, f)] = ri.render_dir(scene, os.path.join(tmp, "f.png"))
        print(f"{an}: {8 * n} fotogramas", flush=True)
    alpha = np.max(np.stack([r[:, :, 3] for r in raw.values()]), axis=0)
    ys, xs = np.nonzero(alpha > 0.03)
    pad = 4
    # filas de abajo arriba: desde el suelo (pivote) hasta lo mas alto del aleteo
    y0, y1 = max(0, min(ys.min(), int(piv_y)) - pad), min(args.res, ys.max() + 1 + pad)
    half = int(max(piv_x - xs.min(), xs.max() + 1 - piv_x)) + pad
    x0, x1 = max(0, int(round(piv_x)) - half), min(args.res, int(round(piv_x)) + half)
    scale = args.ppu / (args.res / scene.camera.data.ortho_scale)
    cells = {}
    for k, r in raw.items():
        c = r[y0:y1, x0:x1][::-1]
        cells[k] = ri.resize_rgba(c, scale) if abs(scale - 1) > 1e-3 else c
    ch, cw = next(iter(cells.values())).shape[:2]
    pivot = [round((piv_x - x0) * scale, 1), round((y1 - piv_y) * scale, 1)]
    os.makedirs(args.out_dir, exist_ok=True)
    meta = {"name": args.name, "cell": [cw, ch], "pivot": pivot, "ppu": args.ppu, "model_scale": 1.0,
            "rows": ri.SHEET_ROWS, "frames": 6, "anim_frames": FRAMES, "elevation": 30.0, "anims": {}}
    for an, n in FRAMES.items():
        rows = []
        for dn in ri.SHEET_ROWS:
            di = ri.DIR_NAMES.index(dn)
            rows.append(np.concatenate([cells[(an, di, f)] for f in range(n)], axis=1))
        sheet = np.concatenate(rows, axis=0)
        path = os.path.join(args.out_dir, f"{args.name}_{an}_sheet.png")
        ri.save_rgba(sheet, path)
        meta["anims"][an] = os.path.basename(path)
        print(f"hoja {an}: {path} ({sheet.shape[1]}x{sheet.shape[0]}, celda {cw}x{ch})")
    with open(os.path.join(args.out_dir, f"{args.name}_sheets.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    print("pivote en la celda:", pivot)


if __name__ == "__main__":
    main()
