"""Texturas de VFX de cristal (rama Sal) renderizadas en Blender/Cycles:
  crystal_lance.png  lanza de cristal facetado, horizontal (apunta a +x en la imagen)
  crystal_shards.png 4 esquirlas sueltas en una tira de celdas de 64x64
  crystal_shell.png  coraza de cristales (vista isometrica, 30 grados, 115 px/u) para el estado Cristalizado
  crystal_icon.png   icono del ataque (lanza en diagonal) para el HUD
Mas vfx.json con tamanos y pivotes.

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/vfx_crystal.py -- --out-dir assets/vfx/crystal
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
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_iso  # noqa: E402

PPU = 115.0


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--seed", type=int, default=5)
    return p.parse_args(argv)


def crystal_material():
    """Cristal cian electrico: emision cian que vira a blanco en las facetas de canto (layer weight), mas
    reflejo especular de las luces en caras planas."""
    m = bpy.data.materials.new("crystal")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.06, 0.32, 0.62, 1)
    b.inputs["Roughness"].default_value = 0.12
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.2
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.0, 0.2, 0.85, 1)
    mix.inputs["B"].default_value = (0.55, 0.93, 1.0, 1)
    L.new(lw.outputs["Facing"], mix.inputs["Factor"])
    L.new(mix.outputs["Result"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.9
    return m


def make_crystal(name, length, radius, rng, sides=6, tip=0.28, jitter=0.25):
    """Bipiramide prismatica a lo largo de X, con radios y puntas algo irregulares (facetas desiguales)."""
    bm = bmesh.new()
    t0, t1 = -length / 2, length / 2
    a, b = t0 + length * tip * rng.uniform(0.6, 1.0), t1 - length * tip * rng.uniform(0.8, 1.2)
    rings = []
    for x in (a, b):
        ring = []
        for i in range(sides):
            ang = 2 * math.pi * i / sides + rng.uniform(-0.15, 0.15)
            r = radius * (1 + rng.uniform(-jitter, jitter))
            ring.append(bm.verts.new((x + rng.uniform(-0.02, 0.02) * length, math.cos(ang) * r, math.sin(ang) * r)))
        rings.append(ring)
    v0 = bm.verts.new((t0, rng.uniform(-0.1, 0.1) * radius, rng.uniform(-0.1, 0.1) * radius))
    v1 = bm.verts.new((t1, 0, 0))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        bm.faces.new((v0, rings[0][j], rings[0][i]))
        bm.faces.new((v1, rings[1][i], rings[1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(bpy.data.materials["crystal"])
    return ob


def clear():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)


def shoot(scene, out, name, res, ortho, target, elev, crop=True, pivot_world=None):
    cam = scene.camera
    el = math.radians(elev)
    cam.location = Vector(target) + Vector((0, -math.cos(el) * 10, math.sin(el) * 10))
    cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    cam.data.ortho_scale = ortho
    cam.data.sensor_fit = "HORIZONTAL"
    scene.render.resolution_x, scene.render.resolution_y = res
    bpy.context.view_layer.update()
    tmp = os.path.join(out, f"_{name}.png")
    px = render_iso.render_dir(scene, tmp)
    os.remove(tmp)
    px = np.ascontiguousarray(np.clip(px[::-1], 0, 1))
    px[px[..., 3] < 0.02] = 0.0
    piv = None
    if pivot_world is not None:
        from bpy_extras.object_utils import world_to_camera_view
        uv = world_to_camera_view(scene, cam, Vector(pivot_world))
        piv = [uv.x * res[0], (1 - uv.y) * res[1]]
    x0 = y0 = 0
    if crop:
        ys, xs = np.nonzero(px[..., 3] > 0.02)
        x0, x1 = max(xs.min() - 2, 0), min(xs.max() + 3, res[0])
        y0, y1 = max(ys.min() - 2, 0), min(ys.max() + 3, res[1])
        px = px[y0:y1, x0:x1]
    path = os.path.join(out, f"{name}.png")
    render_iso.save_rgba(px, path)
    info = {"file": f"{name}.png", "size": [int(px.shape[1]), int(px.shape[0])]}
    if piv is not None:
        info["pivot"] = [round(piv[0] - x0, 1), round(piv[1] - y0, 1)]
    print("vfx", path, info)
    return info


def main():
    args = parse()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a = argparse.Namespace(engine="cycles", samples=args.samples, res=256, exposure=0.0, elev=30.0)
    scene = render_iso.setup_scene(a)
    scene.cycles.use_denoising = True
    crystal_material()
    rng = random.Random(args.seed)
    meta = {}

    # lanza: cristal largo, vista lateral algo elevada (se ven facetas arriba y en el costado)
    clear()
    make_crystal("lance", 1.0, 0.075, rng, sides=6, tip=0.3, jitter=0.18)
    meta["lance"] = shoot(scene, out, "crystal_lance", (512, 160), 1.15, (0, 0, 0), 18)

    # esquirlas: 4 fragmentos en una tira (celdas de 64 px, sin recortar)
    clear()
    for i in range(4):
        o = make_crystal(f"shard{i}", rng.uniform(0.5, 0.75), rng.uniform(0.11, 0.16), rng, sides=rng.choice((4, 5, 6)),
                         tip=0.45, jitter=0.35)
        o.location = (-1.5 + i, 0, 0)
        o.rotation_euler = Euler((rng.uniform(0, 6.28), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28)))
    meta["shards"] = shoot(scene, out, "crystal_shards", (256, 64), 4.0, (0, 0, 0), 30, crop=False)
    meta["shards"]["cells"] = 4

    # coraza: corona de cristales que brotan del suelo alrededor de los pies, vista isometrica real
    clear()
    n = 15
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.18, 0.36)
        ln = rng.uniform(0.55, 1.35) * (1.15 if abs(math.sin(ang)) < 0.6 else 1.0)
        o = make_crystal(f"c{i}", ln, rng.uniform(0.07, 0.12), rng, sides=rng.choice((5, 6)), tip=0.35, jitter=0.3)
        tilt = math.radians(rng.uniform(12, 32))
        # eje del cristal (X local) hacia arriba y algo hacia fuera
        o.rotation_euler = Euler((0, -(math.pi / 2 - tilt), ang))
        base = Vector((math.cos(ang) * r, math.sin(ang) * r, 0))
        o.location = base + Vector((math.cos(ang) * math.cos(tilt), math.sin(ang) * math.cos(tilt),
                                    math.sin(tilt))) * (ln * 0.38)
    res = 320
    meta["shell"] = shoot(scene, out, "crystal_shell", (res, res), res / PPU, (0, 0, 0.8), 30, pivot_world=(0, 0, 0))

    # icono: la lanza en diagonal
    clear()
    o = make_crystal("icon", 1.0, 0.1, random.Random(args.seed + 1), sides=6, tip=0.3, jitter=0.15)
    o.rotation_euler = (math.radians(15), math.radians(45), 0)  # giro en Y = diagonal en pantalla
    meta["icon"] = shoot(scene, out, "crystal_icon", (128, 128), 1.0, (0, 0, 0), 0, crop=False)

    with open(os.path.join(out, "vfx.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("ok", out)


if __name__ == "__main__":
    main()
