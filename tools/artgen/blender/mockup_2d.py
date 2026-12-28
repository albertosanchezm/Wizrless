"""Maquetas para replantear la vista en 2D: la misma escena del refectorio (muro con arcos ciegos, columnas, mesa,
Halbert, el centinela y un familiar) renderizada con dos camaras:

  lateral   camara casi horizontal (accion lateral / metroidvania, como el Wizrless 2D original)
  cinturon  camara lateral algo elevada (~22 grados): se mueve en x y en profundidad, como un beat'em up
  cenital   camara alineada con el muro a ~50 grados (vista superior 3/4, sin rombos)

Solo para decidir la direccion de arte; no produce assets del juego.

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/mockup_2d.py -- --out-dir art/capturas/mockup_2d
"""
import argparse
import math
import os
import random
import sys
from types import SimpleNamespace

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anims_humanoid as ah  # noqa: E402
import cloister_kit as ck  # noqa: E402
import familiar as fam  # noqa: E402
import refectory_kit as rk  # noqa: E402
import render_iso as ri  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC = os.path.join(ROOT, "art", "source", "phase0")


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--views", default="lateral,cinturon,cenital")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--res", type=int, default=1920, help="ancho; alto = 9/16")
    return p.parse_args(argv)


def append_character(blend, name, loc, yaw_deg, anim, frame, scale=1.0):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
        dst.actions = [n for n in src.actions]
    objs = [o for o in dst.objects if o is not None and o.type not in ("CAMERA", "LIGHT")]
    for o in objs:
        bpy.context.scene.collection.objects.link(o)
    arm = next(o for o in objs if o.type == "ARMATURE")
    yaw = bpy.data.objects.new(f"{name}_yaw", None)
    bpy.context.scene.collection.objects.link(yaw)
    for o in objs:
        if o.parent is None:
            o.parent = yaw
    yaw.location = loc
    yaw.rotation_euler = (0, 0, math.radians(yaw_deg))
    yaw.scale = (scale,) * 3
    act = next((a for a in dst.actions if a is not None and a.name.split(".")[0] == anim), None)
    if act is None:
        act = ah.make_actions(arm, {anim: 8}, (anim,))[anim]
    if arm.animation_data is None:
        arm.animation_data_create()
    ah.set_action(arm, act)
    return arm, act, frame


def build_floor(stone, mortar, x0, x1, y0, y1, rng):
    b = ck.Builder(rng)
    s = 0.78
    y = y0
    row = 0
    while y < y1:
        x = x0 - (s / 2 if row % 2 else 0)
        while x < x1:
            h = rng.uniform(0.02, 0.05)
            b.block(x + 0.02, x + s - 0.02, y + 0.02, y + s - 0.02, -0.06, h, bevel=0.02)
            x += s
        y += s
        row += 1
    b.to_object("floor", stone)
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, -0.03))
    pl = bpy.context.active_object
    pl.scale = (x1 - x0, y1 - y0, 1)
    pl.data.materials.append(mortar)


def main():
    args = parse()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    # el familiar primero: su build() vacia la escena
    froot, fbody, fwings = fam.build()
    froot.location = (0.6, -0.6, 0.0)
    froot.rotation_euler = (0, 0, math.radians(-80))
    fam.pose(fbody, fwings, "cast", 0.4)

    sargs = SimpleNamespace(engine="cycles", samples=args.samples, res=args.res, exposure=0.45, elev=30.0, ortho=14)
    scene = ri.setup_scene(sargs)
    scene.render.film_transparent = False
    scene.cycles.use_denoising = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.render.resolution_x = args.res
    scene.render.resolution_y = args.res * 9 // 16

    rng = random.Random(5)
    stone, mortar = ck.stone_material(), ck.mortar_material()
    wa = SimpleNamespace(thick=0.55, height=6.4, bay=3, tile_units=1.574)
    L = 22.0
    wall = ck.build_wall(wa, L, rng, 0).to_object("wall", stone)
    wall.location = (-L / 2, 3.2, 0)
    build_floor(stone, mortar, -L / 2, L / 2, -6.0, 3.3, rng)
    for x, y in ((-6.2, 1.4), (6.2, 1.4), (-6.2, -4.6), (6.2, -4.6)):
        c = ck.build_column(random.Random(int(x * 10))).to_object("column", stone)
        c.location = (x, y, 0)
    for o in rk.build(6.5, random.Random(3)):
        o.location.x -= 3.25
        o.location.y += 1.6
    # braseros: luz calida a los lados
    for x in (-8.5, 8.5):
        lt = bpy.data.objects.new("brasa", bpy.data.lights.new("brasa", "POINT"))
        lt.data.energy = 400
        lt.data.color = (1.0, 0.55, 0.25)
        lt.data.shadow_soft_size = 0.4
        lt.location = (x, 1.0, 1.6)
        scene.collection.objects.link(lt)

    poses = [append_character(os.path.join(SRC, "halbert_rigged.blend"), "halbert", (-2.6, -0.4, 0), 70, "cast", 5),
             append_character(os.path.join(SRC, "soldier_rigged.blend"), "sentinel", (3.0, -0.2, 0), -75, "thrust", 3,
                              scale=1.17)]
    for arm, act, f in poses:
        ah.set_action(arm, act)
    print(f"emision en {ri.add_glow(2.0)} material(es)")
    cam = scene.camera
    views = {
        # nombre: (elevacion, centro, ancho visible)
        "lateral": (5.0, Vector((0, 0, 2.9)), 13.0),
        "cinturon": (22.0, Vector((0, -0.8, 2.0)), 14.0),
        "cenital": (50.0, Vector((0, -0.8, 0.6)), 15.0),
    }
    for name in args.views.split(","):
        el_deg, tgt, width = views[name]
        el = math.radians(el_deg)
        cam.location = tgt + Vector((0, -math.cos(el) * 40, math.sin(el) * 40))
        cam.rotation_euler = (math.pi / 2 - el, 0, 0)
        cam.data.ortho_scale = width
        cam.data.clip_end = 200
        # cada armadura en su fotograma: se hornea la pose evaluando su accion
        for arm, act, f in poses:
            scene.frame_set(f)
        scene.frame_set(poses[0][2])
        path = os.path.join(out, f"mockup_{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("render", path)


if __name__ == "__main__":
    main()
