"""Mesas largas del refectorio (Blender, Cycles): tablero de tablones sobre caballetes, dos bancos y algo de
vajilla (cuencos, jarras, pan, un candelabro, algun cuenco volcado). Misma camara, luz, escala y shadow catcher
que cloister_kit.py; la mesa se coloca a lo largo del eje u de la rejilla. Godot la corta en tiras para el
Y-sort como los muros.

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/refectory_kit.py -- --out-dir assets/environment/claustro
Salida: refectory_table.png y refectory.json (pivote = centro de la mesa en el suelo; largo y ancho en tiles).
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloister_kit as ck  # noqa: E402
import render_iso  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--tiles", type=float, default=6.0, help="largo de la mesa en tiles")
    p.add_argument("--tile-units", type=float, default=1.574)
    p.add_argument("--tile-w", type=int, default=256)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--seed", type=int, default=3)
    p.add_argument("--exposure", type=float, default=0.55)
    p.add_argument("--elev", type=float, default=30.0)
    a = p.parse_args(argv)
    a.engine = "cycles"
    a.res = 512
    return a


def wood(name, dark, light, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.68
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.6, scale, scale)  # vetas a lo largo de X
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Distortion"].default_value = 1.5
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark + (1,)
    ramp.color_ramp.elements[1].color = light + (1,)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    L.new(nz.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def flat(name, color, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color + (1,)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def box(x0, x1, y0, y1, z0, z1, m, parts, bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.active_object
    o.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("b", "BEVEL")
    mod.width = bevel
    mod.segments = 2
    o.data.materials.append(m)
    parts.append(o)
    return o


def cyl(x, y, z, r, h, m, parts, verts=16, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(x, y, z + h / 2), rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=(x, y, z + h / 2), rotation=rot)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    parts.append(o)
    return o


def build(L, rng):
    """Mesa a lo largo de +X desde x=0 hasta L, centrada en y=0. Devuelve las piezas."""
    top_m = wood("top", (0.05, 0.028, 0.016), (0.15, 0.085, 0.045))
    leg_m = wood("leg", (0.035, 0.02, 0.012), (0.1, 0.06, 0.03), scale=3.0)
    clay = flat("clay", (0.45, 0.27, 0.16), 0.8)
    glaze = flat("glaze", (0.55, 0.52, 0.42), 0.35)
    iron = flat("iron", (0.12, 0.11, 0.1), 0.45, 0.7)
    bread = flat("bread", (0.55, 0.36, 0.17), 0.85)
    wax = flat("wax", (0.85, 0.8, 0.65), 0.5)
    P = []
    W, H = 0.95, 0.76
    # tablero: tres tablones con juntas
    for i in range(3):
        y0 = -W / 2 + i * W / 3 + 0.004
        box(0.02 + rng.uniform(0, 0.03), L - rng.uniform(0, 0.03), y0, y0 + W / 3 - 0.008, H - 0.07, H, top_m, P, 0.01)
    # caballetes en A y travesano
    for x in (0.55, L * 0.36, L * 0.64, L - 0.55):
        for sy in (-1, 1):
            leg = box(x - 0.05, x + 0.05, -0.05, 0.05, 0.0, H - 0.07, leg_m, P, 0.008)
            leg.rotation_euler = (math.radians(sy * 14), 0, 0)
            leg.location.y = sy * 0.2
        box(x - 0.06, x + 0.06, -0.36, 0.36, H - 0.16, H - 0.07, leg_m, P)
    box(0.5, L - 0.5, -0.04, 0.04, 0.28, 0.36, leg_m, P)
    # bancos a ambos lados
    for sy in (-1, 1):
        yc = sy * (W / 2 + 0.33)
        box(0.25, L - 0.25, yc - 0.15, yc + 0.15, 0.4, 0.46, top_m, P)
        for x in (0.45, L / 2, L - 0.45):
            box(x - 0.04, x + 0.04, yc - 0.11, yc + 0.11, 0.0, 0.4, leg_m, P)
    # vajilla (algo revuelta: los novicios estaban comiendo)
    x = 0.5
    while x < L - 0.4:
        y = rng.uniform(-0.3, 0.3)
        k = rng.random()
        if k < 0.35:   # cuenco
            c = cyl(x, y, H, 0.09, 0.06, glaze, P, r2=0.12)
            if rng.random() < 0.25:  # volcado
                c.rotation_euler = (math.radians(100), 0, rng.uniform(0, 6))
                c.location.z = H + 0.08
        elif k < 0.55:  # jarra
            cyl(x, y, H, 0.07, 0.2, clay, P, r2=0.05)
        elif k < 0.7:  # pan
            o = cyl(x, y, H, 0.1, 0.07, bread, P)
            o.scale = (1.4, 0.8, 1)
        elif k < 0.8:  # candelabro con vela
            cyl(x, y, H, 0.06, 0.03, iron, P)
            cyl(x, y, H + 0.03, 0.015, 0.16, iron, P)
            cyl(x, y, H + 0.19, 0.025, 0.12, wax, P)
        x += rng.uniform(0.45, 0.9)
    return P


def main():
    args = parse()
    out = os.path.abspath(args.out_dir)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = render_iso.setup_scene(args)
    scene.cycles.use_denoising = True
    render_iso.add_shadow_catcher(scene, size=60)
    a = args.tile_units
    L = args.tiles * a
    parts = build(L, random.Random(args.seed))
    # a lo largo del eje u de la rejilla, centrada en el origen
    U, V = ck.grid_axes(a)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    table = bpy.context.active_object
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    table.location = (-L / 2, 0, 0)
    bpy.ops.object.transform_apply(location=True)
    ck.place(table, Vector((0, 0, 0)), U, -V)
    half = U.normalized() * (L / 2 + 0.3)
    side = V.normalized() * 1.1
    pts = [half + side, half - side, -half + side, -half - side, Vector((0, 0, 1.3)) + half, Vector((0, 0, 1.3)) - half,
           -half - side + Vector((1.6, 1.0, 0)), half - side + Vector((1.6, 1.0, 0))]
    size, piv = ck.render_objects(scene, args, out, "refectory_table", Vector((0, 0, 0)), pts)
    with open(os.path.join(out, "refectory.json"), "w", encoding="utf-8") as f:
        json.dump({"table": {"file": "refectory_table.png", "size": size, "pivot": piv, "tiles": args.tiles,
                             "width_tiles": round((0.95 + 2 * 0.48) / a, 2)}}, f, indent=2)
    print("ok", out)


if __name__ == "__main__":
    main()
