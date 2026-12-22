"""Rig humanoide reutilizable para modelos de image-to-3D (Pixal3D / TRELLIS.2), en Blender sin ventana.

Hace, en este orden:
  1. Importa el .glb, une las mallas, opcionalmente lo refleja en X (--mirror-x) y lo normaliza:
     2 unidades de alto, centrado en XY, pies en z=0, mirando a -Y.
  2. Reduce la malla (Decimate, conserva UV y textura) a --faces triangulos.
  3. Crea la armadura humanoide (proporciones de la plantilla, ajustables con un JSON por personaje).
  4. Pesos por distancia a los huesos (suaves y estables en mallas no ideales), con:
       - falda: por debajo de la cadera las piernas solo mandan la mitad; el resto va a la cadera,
         asi la tunica se estira entre las piernas en vez de romperse;
       - objeto en mano (baculo): los vertices dentro de una capsula van 100 % a la mano (rigido).
  5. Guarda el .blend del personaje (texturas empaquetadas) y, con --template-out, la plantilla
     (solo armadura a 2 u de alto) para otros humanoides.

Uso:
    D:/Blender/blender-5.3.1-windows-x64/blender.exe -b --factory-startup -P tools/artgen/blender/rig_humanoid.py -- \
        --input art/source/phase0/halbert_v3_pixal3d.glb --config tools/artgen/blender/configs/halbert.json \
        --out art/source/phase0/halbert_rigged.blend --template-out tools/artgen/blender/humanoid_rig.blend

Nombres de hueso (los usa anims_humanoid.py): root, hips, spine, chest, neck, head,
shoulder.L/R, upper_arm.L/R, forearm.L/R, hand.L/R, thigh.L/R, shin.L/R, foot.L/R
(.R = derecha del personaje = -X cuando mira a -Y).
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

# Plantilla: articulaciones en unidades de una figura de 2 u de alto que mira a -Y. (x, y, z), lado R; L se refleja.
TEMPLATE = {
    "hips": [0.0, 0.0, 1.00],
    "spine": [0.0, 0.0, 1.16],
    "chest": [0.0, 0.0, 1.34],
    "neck": [0.0, 0.0, 1.60],
    "head": [0.0, -0.01, 1.70],
    "head_tip": [0.0, -0.01, 1.95],
    "shoulder": [-0.05, 0.0, 1.56],
    "arm": [-0.20, 0.0, 1.55],
    "elbow": [-0.26, 0.02, 1.26],
    "wrist": [-0.28, -0.02, 1.02],
    "hand_tip": [-0.29, -0.05, 0.93],
    "thigh": [-0.09, 0.0, 0.98],
    "knee": [-0.10, -0.02, 0.53],
    "ankle": [-0.10, 0.02, 0.09],
    "toe": [-0.10, -0.13, 0.02],
}
BONES = [  # nombre, cabeza, cola, padre, deforma
    ("root", None, None, None, False),
    ("hips", "hips", "spine", "root", True),
    ("spine", "spine", "chest", "hips", True),
    ("chest", "chest", "neck", "spine", True),
    ("neck", "neck", "head", "chest", True),
    ("head", "head", "head_tip", "neck", True),
    ("shoulder.{s}", "shoulder", "arm", "chest", True),
    ("upper_arm.{s}", "arm", "elbow", "shoulder.{s}", True),
    ("forearm.{s}", "elbow", "wrist", "upper_arm.{s}", True),
    ("hand.{s}", "wrist", "hand_tip", "forearm.{s}", True),
    ("thigh.{s}", "thigh", "knee", "hips", True),
    ("shin.{s}", "knee", "ankle", "thigh.{s}", True),
    ("foot.{s}", "ankle", "toe", "shin.{s}", True),
]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--config", default=None, help="JSON del personaje (articulaciones, objeto en mano, opciones)")
    p.add_argument("--out", required=True)
    p.add_argument("--template-out", default=None)
    p.add_argument("--faces", type=int, default=None, help="triangulos tras reducir (por defecto 36000)")
    return p.parse_args(argv)


def load_config(path):
    cfg = {"joints": {}, "mirror_x": False, "faces": 36000, "skirt": {"enabled": True, "leg_share": 0.5},
           "held": None, "falloff_power": 4.0}
    if path:
        with open(path, encoding="utf-8") as f:
            user = json.load(f)
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    # plantilla escalada a la altura real del cuerpo (sin contar armas que sobresalen) y desplazada
    k = cfg.get("body_height", 2.0) / 2.0
    off = cfg.get("offset", [0.0, 0.0, 0.0])
    joints = {}
    for name, (x, y, z) in TEMPLATE.items():
        joints[name] = [x * k + off[0], y * k + off[1], z * k + off[2]]
        if x:  # el lado L debe reflejarse respecto al centro del cuerpo, no al origen
            joints[name + ".L"] = [-x * k + off[0], y * k + off[1], z * k + off[2]]
    joints.update(cfg["joints"])
    cfg["joints"] = joints
    return cfg


def joint(cfg, name, side):
    """Articulacion `name` del lado `side`. Admite overrides por lado ("wrist.L") en el JSON;
    si no hay, el lado L es el reflejo en X del R."""
    j = cfg["joints"]
    if side and f"{name}.{side}" in j:
        return Vector(j[f"{name}.{side}"])
    x, y, z = j[name]
    if side == "L":
        x = -x
    return Vector((x, y, z))


def import_and_normalize(path, mirror_x):
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in bpy.data.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.parent = None
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    obj.name = "body"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = obj.data
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    if mirror_x:
        co[:, 0] *= -1
    mn, mx = co.min(0), co.max(0)
    s = 2.0 / (mx[2] - mn[2])
    co = (co - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * s
    me.vertices.foreach_set("co", co.ravel())
    if mirror_x:  # reflejar invierte las caras
        me.flip_normals()
    me.update()
    return obj


def decimate(obj, faces):
    n = len(obj.data.polygons)
    if n <= faces:
        return
    mod = obj.modifiers.new("decimate", "DECIMATE")
    mod.ratio = faces / n
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def build_armature(cfg):
    arm_data = bpy.data.armatures.new("humanoid")
    arm = bpy.data.objects.new("humanoid_rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.data.objects:
        o.select_set(o is arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    made = {}
    for name, h, t, parent, deform in BONES:
        sides = ["R", "L"] if "{s}" in name else [None]
        for s in sides:
            bn = name.format(s=s) if s else name
            b = eb.new(bn)
            if h is None:  # root en el suelo
                b.head, b.tail = Vector((0, 0, 0)), Vector((0, 0.3, 0))
            else:
                b.head, b.tail = joint(cfg, h, s), joint(cfg, t, s)
            b.use_deform = deform
            if parent:
                b.parent = made[parent.format(s=s) if s else parent]
                b.use_connect = False
            made[bn] = b
    held = cfg.get("held")
    if held and held.get("prop_bone"):
        # hueso propio para el objeto en mano (hijo de la mano): se anima aparte y la mano no se estira
        a, b = Vector(held["start"]), Vector(held["end"])
        d = (b - a).normalized()
        grip = made[held["parent"]].tail
        t = (grip - a).dot(d)
        pb_ = eb.new(held["prop_bone"])
        pb_.head = a + d * t
        pb_.tail = pb_.head + d * 0.3
        pb_.parent = made[held["parent"]]
        pb_.use_deform = True
    # roll coherente: eje X local de cada hueso hacia +X del mundo (giro adelante/atras = rotar en X local)
    for b in eb:
        b.align_roll(Vector((0, 0, 1)) if abs((b.tail - b.head).normalized().z) < 0.7 else Vector((0, -1, 0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1), t


def split_held(obj, held_mask):
    """Separa las caras del objeto en mano en su propia isla (duplicando los vertices de borde).
    Image-to-3D funde el objeto con el cuerpo; sin separarlo, al moverse arrastra la tunica.
    Devuelve la nueva mascara de vertices del objeto."""
    import bmesh
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    fl = bm.faces.layers.int.new("held")
    # caras con mayoria de vertices del objeto (incluye el borde, sin agujeros en el objeto)
    faces = [f for f in bm.faces if sum(held_mask[v.index] for v in f.verts) * 2 > len(f.verts)]
    for f in faces:
        f[fl] = 1
    bmesh.ops.split(bm, geom=faces, use_only_faces=False)
    bm.to_mesh(me)
    bm.free()
    me.update()
    vals = np.zeros(len(me.polygons), dtype=np.int32)
    me.attributes["held"].data.foreach_get("value", vals)
    mask = np.zeros(len(me.vertices), bool)
    for poly in np.nonzero(vals)[0]:
        mask[list(me.polygons[int(poly)].vertices)] = True
    print(f"objeto separado: {len(faces)} caras, {mask.sum()} vertices")
    return mask


def compute_weights(obj, arm, cfg, forced_mask=None):
    me = obj.data
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    bones = [b for b in arm.data.bones if b.use_deform]
    names = [b.name for b in bones]
    D = np.stack([seg_dist(co, np.array(b.head_local), np.array(b.tail_local))[0] for b in bones], axis=1)
    held_cfg = cfg.get("held") or {}
    if held_cfg.get("prop_bone") in names:  # el hueso del objeto solo recibe el objeto
        D[:, names.index(held_cfg["prop_bone"])] = 1e6
    W = 1.0 / np.power(D + 0.02, cfg["falloff_power"])
    # brazos: solo influyen cerca del hueso (si no, la tunica junto a la mano se va con el brazo)
    lim = cfg.get("limb_radius", {"upper_arm": 0.13, "forearm": 0.10, "hand": 0.09})
    for j, n in enumerate(names):
        r = lim.get(n.split(".")[0])
        if r:
            W[D[:, j] > r, j] = 0.0
    W[W.sum(axis=1) == 0, names.index("hips")] = 1.0
    # solo los 4 huesos mas cercanos
    if W.shape[1] > 4:
        thr = np.sort(W, axis=1)[:, -4][:, None]
        W = np.where(W >= thr, W, 0)
    W /= W.sum(axis=1, keepdims=True)
    hips_z = cfg["joints"]["hips"][2]
    center_x = cfg["joints"]["hips"][0]
    idx = {n: i for i, n in enumerate(names)}

    # falda: bajo la cadera, parte del peso de piernas pasa a la cadera (la tunica no se rompe)
    if cfg["skirt"]["enabled"]:
        legs = [idx[n] for n in names if n.split(".")[0] in ("thigh", "shin", "foot")]
        share = cfg["skirt"]["leg_share"]
        below = co[:, 2] < hips_z
        # el pie (por debajo de 0.12) se queda del pie: sus vertices deben pisar
        feet_zone = co[:, 2] < 0.12
        k = np.where(below & ~feet_zone, 1.0 - share, 0.0)
        moved = W[:, legs].sum(axis=1) * k
        W[:, legs] *= (1 - k)[:, None]
        W[:, idx["hips"]] += moved
        # simetrizar entre piernas en el centro de la falda: transicion suave por x
        x = co[:, 0]
        for leg in ("thigh", "shin"):
            r, l = idx[f"{leg}.R"], idx[f"{leg}.L"]
            tot = W[:, r] + W[:, l]
            mix = np.clip(0.5 - (x - center_x) / 0.16, 0, 1)  # x<centro -> derecha
            W[:, r] = np.where(below & ~feet_zone, tot * mix, W[:, r])
            W[:, l] = np.where(below & ~feet_zone, tot * (1 - mix), W[:, l])

    held = cfg.get("held")
    held_mask = np.zeros(len(co), bool)
    if held and forced_mask is not None:
        held_mask = forced_mask
    elif held:
        a, b = np.array(held["start"], float), np.array(held["end"], float)
        # refinar la linea con los vertices cercanos (ajuste por minimos cuadrados)
        d, t = seg_dist(co, a, b)
        near = (d < held.get("search_radius", 0.10)) & (t > 0.0) & (t < 1.0)
        if near.sum() > 50:
            P = co[near]
            c = P.mean(0)
            u = np.linalg.svd(P - c)[2][0]
            if u @ (b - a) < 0:
                u = -u
            ta = (a - c) @ u
            tb = (b - c) @ u
            a, b = c + ta * u, c + tb * u
        d, t = seg_dist(co, a, b)
        rad = np.where(co[:, 2] > held.get("tip_from_z", 99), held.get("tip_radius", 0.08), held.get("radius", 0.05))
        # zona de agarre: capsula estrecha para dejar los dedos en la mano (si no, se estiran con el objeto)
        grip_bone = arm.data.bones[held["parent"]]
        ab = b - a
        L = np.linalg.norm(ab)
        tg = float(np.clip(((np.array(grip_bone.tail_local) - a) @ ab) / (ab @ ab), 0, 1))
        near_grip = np.abs(t - tg) * L < held.get("grip_half_len", 0.11)
        rad = np.where(near_grip, held.get("grip_radius", 0.036), rad)
        # solo lo que esta claramente mas cerca del objeto que del cuerpo (evita robar la capucha o la manga)
        body = [i for i, n in enumerate(names) if n.split(".")[0] not in ("hand", "forearm", "prop")]
        d_body = D[:, body].min(axis=1)
        held_mask = (d < rad) & (t > -0.02) & (t < 1.04) & (d < held.get("body_ratio", 0.7) * d_body)
        # cerrar huecos: vecinos de malla de la seleccion con d < rad tambien entran (2 pasadas)
        edges = np.zeros(len(me.edges) * 2, dtype=np.int64)
        me.edges.foreach_get("vertices", edges)
        edges = edges.reshape(-1, 2)
        tip = co[:, 2] > held.get("tip_from_z", 99)
        grow_k = np.where(near_grip, 1.0, np.where(tip, 1.7, 1.3))
        for _ in range(held.get("grow_passes", 6)):
            grow = held_mask[edges[:, 0]] ^ held_mask[edges[:, 1]]
            cand = np.unique(edges[grow].ravel())
            cand = cand[~held_mask[cand]]
            cand = cand[(d[cand] < rad[cand] * grow_k[cand]) & (d[cand] < d_body[cand])]
            if not len(cand):
                break
            held_mask[cand] = True
        print(f"objeto en mano: {held_mask.sum()} vertices (linea {a.round(3)} -> {b.round(3)})")
        if held.get("split", True):
            return compute_weights(obj, arm, cfg, forced_mask=split_held(obj, held_mask))
    if held:
        W[held_mask] = 0
        target = held.get("prop_bone") or held["parent"]
        W[held_mask, idx[target]] = 1.0
        print(f"objeto en mano -> {target}")

    W /= W.sum(axis=1, keepdims=True)
    for n in names:
        obj.vertex_groups.new(name=n)
    for j, n in enumerate(names):
        vg = obj.vertex_groups[n]
        col = W[:, j]
        nz = np.nonzero(col > 0.002)[0]
        # agrupar por valor redondeado para no llamar add() vertice a vertice
        vals = np.round(col[nz], 3)
        for v in np.unique(vals):
            vg.add(nz[vals == v].tolist(), float(v), "REPLACE")
    mod = obj.modifiers.new("armature", "ARMATURE")
    mod.object = arm
    obj.parent = arm
    return held_mask.sum()


def pack_and_save(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        bpy.ops.file.pack_all()
    except RuntimeError as e:
        print("no se pudieron empaquetar texturas:", e)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)


def main():
    a = parse_args()
    cfg = load_config(a.config)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = import_and_normalize(os.path.abspath(a.input), cfg["mirror_x"])
    decimate(obj, a.faces or cfg["faces"])
    print(f"malla: {len(obj.data.polygons)} caras, {len(obj.data.vertices)} vertices")
    arm = build_armature(cfg)
    compute_weights(obj, arm, cfg)
    if a.template_out:
        # plantilla: solo la armadura (y las acciones si anims_humanoid las crea despues)
        body = obj
        body_data = body.data
        bpy.data.objects.remove(body)
        bpy.data.meshes.remove(body_data)
        for _ in range(3):
            bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        pack_and_save(a.template_out)
        # reconstruir: volver a cargar todo es mas simple que deshacer
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obj = import_and_normalize(os.path.abspath(a.input), cfg["mirror_x"])
        decimate(obj, a.faces or cfg["faces"])
        arm = build_armature(cfg)
        compute_weights(obj, arm, cfg)
        print(f"plantilla guardada: {a.template_out}")
    pack_and_save(a.out)
    print(f"personaje con rig guardado: {a.out}")


if __name__ == "__main__":
    main()
