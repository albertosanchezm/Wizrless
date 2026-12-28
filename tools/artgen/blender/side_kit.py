"""Kit del claustro para la vista lateral (Blender, Cycles): tileset de 64x64 de frente, fondos de paralaje y
el pilar del Muro de escarcha. Misma piedra que cloister_kit.py y la misma luz que los personajes.

Tiles (atlas horizontal, 64 px a 90 px/unidad = 0,711 u): cada tile es un trozo de muro de sillares que acaba
en junta de mortero en sus cuatro bordes, asi se repite sin costuras.
    0-3  relleno (dos hiladas)      4-5  coronacion (hilada + albardilla, para el borde superior del suelo)
    6    repisa de madera atravesable (solo arriba)      7 repisa con ménsula

Fondos (capas de paralaje, opacos o con alfa):
    bg_far.png   muro del claustro con arcos ciegos, grande y lejano
    bg_mid.png   arqueria de columnas (alfa entre columnas)
Pilar: crystal_pillar.png (cristal que brota del suelo; pivote = centro de la base).

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/side_kit.py -- --out-dir assets/environment/claustro_side
"""
import argparse
import json
import math
import os
import random
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloister_kit as ck  # noqa: E402
import refectory_kit as rk  # noqa: E402
import render_iso as ri  # noqa: E402
import vfx_crystal as vc  # noqa: E402

PPU = 90.0
TILE_PX = 64
T = TILE_PX / PPU
SS = 2


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--only", default="tiles,far,mid,pillar")
    p.add_argument("--far-size", default="2800x1250")
    p.add_argument("--mid-size", default="3400x1320")
    return p.parse_args(argv)


def clear():
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "LIGHT") and o.name not in ("key", "fill"):
            bpy.data.objects.remove(o, do_unlink=True)


def shoot(scene, x0, x1, z0, z1, w_px, h_px, path=None, elev=0.0):
    """Camara frontal que encuadra exactamente [x0,x1] x [z0,z1] (plano y = 0) a w_px x h_px; devuelve RGBA
    de arriba abajo."""
    cam = scene.camera
    el = math.radians(elev)
    c = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    cam.location = c + Vector((0, -math.cos(el) * 40, math.sin(el) * 40))
    cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale = x1 - x0
    cam.data.clip_end = 200
    scene.render.resolution_x, scene.render.resolution_y = w_px * SS, h_px * SS
    bpy.context.view_layer.update()
    tmp = os.path.join(os.path.dirname(path) if path else ".", "_tmp_side.png")
    px = ri.render_dir(scene, tmp)
    os.remove(tmp)
    px = np.ascontiguousarray(np.clip(px[::-1], 0, 1))
    return ri.resize_rgba(px, 1.0 / SS)


def mortar_plane(m, x0, x1, z0, z1, y=0.05):
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, y, (z0 + z1) / 2), rotation=(math.pi / 2, 0, 0))
    pl = bpy.context.active_object
    pl.scale = (x1 - x0, z1 - z0, 1)
    pl.data.materials.append(m)
    return pl


def course(b, rng, z0, z1, x0=0.0, x1=T, gap=0.01, depth=0.5):
    """Una hilada de sillares que llena [x0,x1] con juntas en los extremos."""
    n = rng.choice([1, 2, 2, 3])
    cuts = sorted(rng.uniform(0.25, 0.75) * (x1 - x0) + x0 for _ in range(n - 1)) if n > 1 else []
    edges = [x0] + cuts + [x1]
    for a, c in zip(edges[:-1], edges[1:]):
        inset = rng.uniform(-0.012, 0.012)
        b.block(a + gap, c - gap, inset, depth, z0 + gap, z1 - gap, bevel=0.022)


def tile_fill(stone, mortar, rng):
    b = ck.Builder(rng)
    course(b, rng, 0.0, T / 2)
    course(b, rng, T / 2, T)
    b.to_object("tile", stone)
    mortar_plane(mortar, -0.05, T + 0.05, -0.05, T + 0.05, y=0.04)


def tile_top(stone, mortar, rng):
    b = ck.Builder(rng)
    course(b, rng, 0.0, T * 0.52)
    cap = T * 0.27
    # albardilla: losa saliente con el canto biselado (la luz de arriba le saca brillo)
    b.block(-0.004, T + 0.004, -0.07, 0.6, T - cap, T - 0.004, bevel=0.035)
    course(b, rng, T * 0.52, T - cap)
    b.to_object("tile", stone)
    mortar_plane(mortar, -0.05, T + 0.05, -0.05, T + 0.05, y=0.04)


def tile_ledge(wood_top, wood_leg, bracket):
    P = []
    th = 0.2
    rk.box(-0.002, T + 0.002, -0.08, 0.5, T - th, T, wood_top, P, 0.012)
    if bracket:
        # mensula de madera en escuadra bajo la repisa
        rk.box(T * 0.42, T * 0.58, 0.0, 0.3, T - th - 0.32, T - th, wood_leg, P, 0.01)
        s = rk.box(T * 0.44, T * 0.56, 0.02, 0.28, T - th - 0.3, T - th - 0.02, wood_leg, P, 0.01)
        s.scale.z = 1.0
    return P


def render_tiles(scene, out, rng):
    stone, mortar = ck.stone_material(), ck.mortar_material()
    wood_top = rk.wood("top", (0.09, 0.05, 0.025), (0.24, 0.14, 0.07))
    wood_leg = rk.wood("leg", (0.06, 0.035, 0.02), (0.16, 0.09, 0.045), scale=3.0)
    tiles = []
    for i in range(8):
        clear()
        if i < 4:
            tile_fill(stone, mortar, random.Random(100 + i))
        elif i < 6:
            tile_top(stone, mortar, random.Random(200 + i))
        else:
            tile_ledge(wood_top, wood_leg, bracket=(i == 7))
        tiles.append(shoot(scene, 0.0, T, 0.0, T, TILE_PX, TILE_PX, os.path.join(out, "x")))
    for i in range(4):  # el relleno es opaco: el mortero cubre todo el tile
        tiles[i][..., 3] = 1.0
    atlas = np.concatenate(tiles, axis=1)
    ri.save_rgba(atlas, os.path.join(out, "tiles.png"))
    print("tiles.png", atlas.shape)


def render_far(scene, out, w_px, h_px):
    clear()
    stone, mortar = ck.stone_material(), ck.mortar_material()
    rng = random.Random(7)
    k = 2.4  # arquitectura grande y lejana
    W, H = w_px / PPU, h_px / PPU
    wa = SimpleNamespace(thick=0.55, height=H / k + 0.2, bay=2, tile_units=1.574)
    wall = ck.build_wall(wa, W / k + 0.4, rng, 0).to_object("wall", stone)
    wall.scale = (k, k, k)
    wall.location = (-0.2 * k, 0.3, -0.2)
    core = mortar_plane(mortar, -1, W + 1, -1, H + 1, y=1.6)
    img = shoot(scene, 0, W, 0, H, w_px, h_px, os.path.join(out, "x"))
    img[..., 3] = 1.0
    ri.save_rgba(img, os.path.join(out, "bg_far.png"))
    print("bg_far.png", img.shape)


def render_mid(scene, out, w_px, h_px):
    clear()
    stone = ck.stone_material()
    W, H = w_px / PPU, h_px / PPU
    k = 1.9
    x = 1.4
    i = 0
    while x < W:
        c = ck.build_column(random.Random(30 + i)).to_object("column", stone)
        c.scale = (k, k, k * 1.25)
        c.location = (x, 0.0, -0.1)
        x += 4.2
        i += 1
    # arquitrabe que une las columnas, con dovelas
    b = ck.Builder(random.Random(3))
    zt = 2.8 * k * 1.25 - 0.1
    xx = -0.2
    while xx < W + 0.2:
        w = random.uniform(0.7, 1.1)
        b.block(xx + 0.015, xx + w - 0.015, -0.3, 0.3, zt, zt + 0.55, bevel=0.04)
        xx += w
    b.to_object("beam", stone)
    img = shoot(scene, 0, W, 0, H, w_px, h_px, os.path.join(out, "x"))
    ri.save_rgba(img, os.path.join(out, "bg_mid.png"))
    print("bg_mid.png", img.shape)


def render_pillar(scene, out):
    clear()
    if "crystal" not in bpy.data.materials:
        vc.crystal_material()
    rng = random.Random(9)
    W, Hc = 0.85, 1.9
    # haz de prismas verticales de alturas desiguales, el central mas alto
    specs = [(0.0, Hc, 0.2), (-0.24, Hc * 0.78, 0.15), (0.25, Hc * 0.84, 0.16), (-0.36, Hc * 0.5, 0.11),
             (0.37, Hc * 0.55, 0.12), (0.1, Hc * 0.95, 0.13), (-0.12, Hc * 0.9, 0.12)]
    for i, (x, h, r) in enumerate(specs):
        ob = vc.make_crystal(f"c{i}", h * 1.15, r, rng, tip=0.12)
        ob.rotation_euler = (0, -math.pi / 2 + rng.uniform(-0.08, 0.08), 0)
        ob.location = (x, rng.uniform(-0.1, 0.1), h * 1.15 / 2 - 0.12)
    # repisa superior plana (es plataforma): losa de cristal
    ob = vc.make_crystal("top", W * 1.05, 0.09, rng, sides=6, tip=0.08, jitter=0.1)
    ob.location = (0, 0, Hc - 0.02)
    ob.scale = (1, 2.0, 1)
    x0, x1, z0, z1 = -0.6, 0.6, -0.05, Hc + 0.25
    w_px, h_px = int(round((x1 - x0) * PPU)), int(round((z1 - z0) * PPU))
    img = shoot(scene, x0, x1, z0, z1, w_px, h_px, os.path.join(out, "x"))
    ri.save_rgba(img, os.path.join(out, "crystal_pillar.png"))
    print("crystal_pillar.png", img.shape)
    return {"file": "crystal_pillar.png", "size": [w_px, h_px], "pivot": [round(-x0 * PPU, 1), round(z1 * PPU, 1)],
            "top": round((z1 - Hc) * PPU, 1)}


def main():
    args = parse()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sargs = SimpleNamespace(engine="cycles", samples=args.samples, res=256, exposure=0.55, elev=0.0, ortho=1.0)
    scene = ri.setup_scene(sargs)
    scene.cycles.use_denoising = True
    only = args.only.split(",")
    jp = os.path.join(out, "side_kit.json")
    meta = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else {}
    meta.update({"ppu": PPU, "tile": TILE_PX})
    if "tiles" in only:
        render_tiles(scene, out, random.Random(1))
        meta["tiles"] = {"file": "tiles.png", "fill": [0, 1, 2, 3], "top": [4, 5], "ledge": [6, 7]}
    if "far" in only:
        w, h = (int(v) for v in args.far_size.split("x"))
        render_far(scene, out, w, h)
        meta["far"] = {"file": "bg_far.png", "size": [w, h]}
    if "mid" in only:
        w, h = (int(v) for v in args.mid_size.split("x"))
        render_mid(scene, out, w, h)
        meta["mid"] = {"file": "bg_mid.png", "size": [w, h]}
    if "pillar" in only:
        meta["pillar"] = render_pillar(scene, out)
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print("ok", out)


if __name__ == "__main__":
    main()
