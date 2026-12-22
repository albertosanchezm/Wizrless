"""Sprites de perfil para el Wizardless lateral: personaje rigged (rig_humanoid.py) visto de lado, mirando a la
derecha (Godot voltea), con camara ortografica a pocos grados de picado.

El brazo que lleva el baculo se separa de la malla (por pesos de sus huesos) y se renderiza aparte apuntando en
N angulos de -90 (abajo) a +90 (arriba): en el juego el cuerpo anima y el brazo elige el angulo mas cercano al
apuntado. Cuerpo y brazo comparten camara y encuadre, asi que se superponen en el mismo punto; el json guarda
cuanto se desplaza el hombro en cada fotograma del cuerpo para que el brazo lo siga.

Uso:
    blender.exe -b --factory-startup -P tools/artgen/blender/render_side.py -- --blend art/source/phase0/halbert_rigged.blend --out-dir assets/characters/halbert --name halbert
Salida: <name>_<anim>.png (una fila por animacion), <name>_arm.png (una fila de angulos) y <name>_side.json.
"""
import argparse
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anims_humanoid as ah  # noqa: E402
import render_iso as ri  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--anims", default="idle:8,run:8,jump:2,fall:2,land:3,cast:6,hit:5,death:10")
    p.add_argument("--arm-angles", type=int, default=9)
    p.add_argument("--arm-groups", default="upper_arm.R,forearm.R,hand.R,prop.R")
    p.add_argument("--no-arm", action="store_true", help="sin capa de brazo (enemigos)")
    p.add_argument("--ppu", type=float, default=90.0)
    p.add_argument("--res", type=int, default=900)
    p.add_argument("--ortho", type=float, default=4.6)
    p.add_argument("--elev", type=float, default=7.0)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--model-scale", type=float, default=1.0)
    p.add_argument("--exposure", type=float, default=0.55)
    p.add_argument("--glow", type=float, default=2.5)
    p.add_argument("--recolor", default=None)
    a = p.parse_args(argv)
    a.engine = "cycles"
    return a


def separate_arm(body, groups):
    idx = {body.vertex_groups[n].index for n in groups if n in body.vertex_groups}
    me = body.data
    sel = np.zeros(len(me.vertices), dtype=bool)
    for v in me.vertices:
        w = sum(g.weight for g in v.groups if g.group in idx)
        sel[v.index] = w > 0.5
    for v in me.vertices:
        v.select = bool(sel[v.index])
    for e in me.edges:
        e.select = bool(sel[e.vertices[0]] and sel[e.vertices[1]])
    for f in me.polygons:
        f.select = bool(all(sel[i] for i in f.vertices))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    before = set(bpy.data.objects)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    new = [o for o in bpy.data.objects if o not in before]
    print(f"brazo separado: {int(sel.sum())} vertices")
    return new[0]


def aim_arm(arm, deg, s):
    """Brazo del baculo estirado hacia `deg` (0 = delante, +90 arriba) en el plano del perfil; baculo alineado."""
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    a = math.radians(deg)
    want = Vector((0, -math.cos(a), math.sin(a)))
    pb = arm.pose.bones["upper_arm.R"]
    m0 = pb.matrix.copy()
    cur = m0.to_3x3() @ Vector((0, 1, 0))
    new = cur.rotation_difference(want).to_matrix().to_4x4() @ m0
    new.translation = m0.translation
    pb.matrix = new
    bpy.context.view_layer.update()
    fa = arm.pose.bones["forearm.R"]  # codo apenas doblado: brazo natural, no rigido
    fa.rotation_euler = (math.radians(-10) * s["forearm.R"], 0, 0)
    bpy.context.view_layer.update()
    ah._aim_prop(arm, 90 - deg, slide=0.3)  # cogido por el tercio trasero: poca vara detras del hombro


def shoulder_px(scene, arm, res):
    bpy.context.view_layer.update()
    pb = arm.pose.bones["upper_arm.R"]
    uv = world_to_camera_view(scene, scene.camera, arm.matrix_world @ pb.head)
    return uv.x * res, (1 - uv.y) * res


def main():
    args = parse()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH")
    arm_mesh = None if args.no_arm else separate_arm(body, args.arm_groups.split(","))
    yaw = bpy.data.objects.new("model_yaw", None)
    bpy.context.scene.collection.objects.link(yaw)
    arm.parent = yaw
    yaw.scale = (args.model_scale,) * 3
    yaw.rotation_euler = (0, 0, math.radians(90))  # el frente del personaje (-Y) pasa a +X: mira a la derecha

    nf = {}
    for item in args.anims.split(","):
        n, _, k = item.strip().partition(":")
        nf[n] = int(k) if k else ah.FRAMES.get(n, 8)
    acts = ah.make_actions(arm, nf, list(nf))
    s = ah.calibrate(arm)
    scene = ri.setup_scene(args)
    print(f"emision en {ri.add_glow(args.glow)} material(es)")
    if args.recolor:
        print(f"tunica recoloreada en {ri.add_recolor(args.recolor)} material(es)")
    catcher = ri.add_shadow_catcher(scene)
    tmp = os.path.join(tempfile.gettempdir(), "render_side_tmp")
    os.makedirs(tmp, exist_ok=True)
    bpy.context.view_layer.update()
    uv = world_to_camera_view(scene, scene.camera, Vector((0, 0, 0)))
    piv_x, piv_y = uv.x * args.res, (1 - uv.y) * args.res  # desde arriba

    raw, shoulders = {}, {}
    for an in nf:
        ah.set_action(arm, acts[an])
        if arm_mesh:
            arm_mesh.hide_render = an != "death"  # al morir cae entero: el brazo va con el cuerpo
        for f in range(nf[an]):
            scene.frame_set(f + 1)
            raw[(an, f)] = ri.render_dir(scene, os.path.join(tmp, "f.png"))[::-1].copy()  # de arriba abajo
            shoulders[(an, f)] = shoulder_px(scene, arm, args.res)
        print(f"{an}: {nf[an]} fotogramas")
    angles = []
    if arm_mesh:
        arm.animation_data.action = None
        body.hide_render = True
        arm_mesh.hide_render = False
        catcher.hide_render = True
        n = args.arm_angles
        angles = [-90 + 180 * i / (n - 1) for i in range(n)]
        for i, deg in enumerate(angles):
            aim_arm(arm, deg, s)
            raw[("arm", i)] = ri.render_dir(scene, os.path.join(tmp, "f.png"))[::-1].copy()
        # hombro de referencia: pose de reposo (con el brazo apuntando, el hombro no se mueve)
        rest_sh = shoulder_px(scene, arm, args.res)
        print(f"brazo: {n} angulos")

    for r in raw.values():
        r[r[:, :, 3] < 0.03] = 0.0
    alpha = np.max(np.stack([r[:, :, 3] for r in raw.values()]), axis=0)
    ys, xs = np.nonzero(alpha > 0.03)
    pad = 4
    y0, y1 = max(0, ys.min() - pad), min(args.res, ys.max() + 1 + pad)
    half = int(max(piv_x - xs.min(), xs.max() + 1 - piv_x)) + pad  # centrado en los pies: voltear no desplaza
    x0, x1 = max(0, int(round(piv_x)) - half), min(args.res, int(round(piv_x)) + half)
    scale = args.ppu / (args.res / scene.camera.data.ortho_scale)
    cells = {}
    for k, r in raw.items():
        c = r[y0:y1, x0:x1]
        cells[k] = ri.resize_rgba(c, scale)
    ch, cw = next(iter(cells.values())).shape[:2]
    pivot = [round((piv_x - x0) * scale, 1), round((piv_y - y0) * scale, 1)]
    os.makedirs(args.out_dir, exist_ok=True)
    meta = {"name": args.name, "cell": [cw, ch], "pivot": pivot, "ppu": args.ppu, "elevation": args.elev,
            "godot_offset": [round(cw / 2 - pivot[0], 1), round(ch / 2 - pivot[1], 1)],
            "faces": "right", "anims": {}, "frames": nf}
    for an in nf:
        row = np.concatenate([cells[(an, f)] for f in range(nf[an])], axis=1)
        path = os.path.join(args.out_dir, f"{args.name}_{an}.png")
        ri.save_rgba(row, path)
        meta["anims"][an] = os.path.basename(path)
    if arm_mesh:
        row = np.concatenate([cells[("arm", i)] for i in range(len(angles))], axis=1)
        ri.save_rgba(row, os.path.join(args.out_dir, f"{args.name}_arm.png"))
        meta["arm"] = {"file": f"{args.name}_arm.png", "angles": angles,
                       "shoulder": [round((rest_sh[0] - piv_x) * scale, 1), round((rest_sh[1] - piv_y) * scale, 1)],
                       # desplazamiento del hombro (px, respecto al reposo) en cada fotograma del cuerpo
                       "shoulder_shift": {an: [[round((shoulders[(an, f)][0] - rest_sh[0]) * scale, 1),
                                                round((shoulders[(an, f)][1] - rest_sh[1]) * scale, 1)]
                                               for f in range(nf[an])] for an in nf}}
    with open(os.path.join(args.out_dir, f"{args.name}_side.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    print("celda", cw, "x", ch, "pivote", pivot)


if __name__ == "__main__":
    main()
