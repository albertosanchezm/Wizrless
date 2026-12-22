"""Animaciones procedurales para la armadura humanoide de rig_humanoid.py: idle, walk, cast (baculo) y thrust (lanza).

Cada animacion es una Action de Blender con un fotograma clave por frame (1..N, bucle limpio para idle/walk).
Los sentidos de giro se calibran solos midiendo hacia donde se mueve cada hueso, asi que valen para
cualquier humanoide hecho con rig_humanoid.py aunque cambien las proporciones o el roll de los huesos.

Uso como modulo (lo hace render_iso.py --anims):
    import anims_humanoid as ah
    actions = ah.make_actions(arm, frames=8)        # {"idle": Action, "walk": Action, "cast": Action}

Uso suelto (anade las acciones a un .blend y lo guarda):
    blender -b archivo.blend -P tools/artgen/blender/anims_humanoid.py -- [--frames 8] [--anims idle,walk,thrust] [--save]

Parametros de estilo en STYLE (amplitudes en grados y unidades de una figura de 2 u de alto).
"""
import math
import sys

import bpy
from mathutils import Euler, Matrix, Vector

STYLE = {
    "walk": {"thigh": 32, "knee": 45, "foot": 12, "bob": 0.045, "hip_twist": 9, "chest_counter": 8,
             "free_arm": 24, "held_arm": 8, "lean": 5, "sway": 3},
    "idle": {"breath": 2.2, "head": 1.6, "arm": 2.0, "bob": 0.006},
    "cast": {"wind_arm": 35, "wind_twist": 14, "strike_arm": 55, "strike_hand": 15, "staff_back": 25, "staff_fwd": 65, "strike_lean": 9,
             "strike_twist": 16, "free_arm": 20},
}


def _world_point(arm, pb, q_rest):
    """Posicion (espacio armadura) de un punto de reposo `q_rest` arrastrado por el hueso `pb` en su pose actual."""
    return pb.matrix @ pb.bone.matrix_local.inverted() @ q_rest


def _sign(arm, bone, axis, probe, want):
    """+1 si girar `bone` en +axis mueve el punto `probe` (reposo) en la direccion `want`; -1 si al reves."""
    pb = arm.pose.bones[bone]
    old = pb.rotation_euler.copy()
    bpy.context.view_layer.update()
    p0 = _world_point(arm, pb, probe)
    e = Euler((0, 0, 0), "XYZ")
    e["XYZ".index(axis)] = math.radians(10)
    pb.rotation_euler = e
    bpy.context.view_layer.update()
    p1 = _world_point(arm, pb, probe)
    pb.rotation_euler = old
    bpy.context.view_layer.update()
    return 1.0 if (p1 - p0).dot(want) >= 0 else -1.0


def calibrate(arm):
    """Signos para que 'positivo' signifique: piernas/brazos hacia delante (-Y), tronco inclinado adelante,
    giro del tronco hacia la derecha del personaje, mano: punta del objeto en mano hacia delante."""
    fwd, up, right = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))
    B = arm.data.bones
    s = {}
    for n in ("thigh.R", "thigh.L", "shin.R", "shin.L", "upper_arm.R", "upper_arm.L", "forearm.R", "forearm.L"):
        s[n] = _sign(arm, n, "X", B[n].tail_local, fwd)
    for n in ("foot.R", "foot.L"):
        s[n] = _sign(arm, n, "X", B[n].tail_local, up)  # positivo = punta arriba
    for n in ("spine", "chest", "neck", "head", "hips"):
        s[n] = _sign(arm, n, "X", B[n].tail_local + Vector((0, 0, 0.2)), fwd)  # positivo = inclinar adelante
        # giro (eje Y del hueso vertical): un punto delante del pecho va hacia la derecha
        s[n + "_twist"] = _sign(arm, n, "Y", B[n].head_local + Vector((0, -0.3, 0)), right)
    for n in ("hand.R", "hand.L"):
        s[n] = _sign(arm, n, "X", B[n].head_local + Vector((0, 0, 0.8)), fwd)  # punta de baculo adelante
    for n in ("prop.R", "prop.L"):
        if n in B:
            s[n] = _sign(arm, n, "X", B[n].head_local + Vector((0, 0, 0.8)), fwd)  # punta del objeto adelante
    for n in ("shoulder.R", "shoulder.L"):
        s[n] = _sign(arm, n, "X", B[n].tail_local, up)  # positivo = hombro arriba
    return s


def _key(arm, f, pose, s):
    """Aplica `pose` = {hueso: (rx, ry, rz) en grados 'semanticos'} en el frame f, con signos calibrados."""
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    tilt = pose.get("_staff_tilt")
    slide = pose.get("_prop_slide", 0.0)
    for name, val in pose.items():
        if name in ("_staff_tilt", "_prop_slide", "_fall", "_lift"):
            continue
        if name == "_sway":  # balanceo lateral de la cadera (rotacion Z local del hueso vertical)
            pb = arm.pose.bones["hips"]
            e = pb.rotation_euler.copy()
            e.z = math.radians(val)
            pb.rotation_euler = e
            continue
        if name == "_bob":
            arm.pose.bones["hips"].location = (0, val, 0)  # eje Y local del hueso vertical = arriba
            continue
        if name.endswith("_twist"):
            bone = name[:-6]
            pb = arm.pose.bones[bone]
            e = pb.rotation_euler.copy()
            e.y = math.radians(val) * s[name]
            pb.rotation_euler = e
            continue
        pb = arm.pose.bones[name]
        e = pb.rotation_euler.copy()
        e.x = math.radians(val) * s[name]
        pb.rotation_euler = e
    if pose.get("_fall") or pose.get("_lift"):
        # caida de todo el cuerpo: giro del hueso raiz sobre los talones (eje X del mundo), + hacia atras
        bpy.context.view_layer.update()
        pb = arm.pose.bones["root"]
        heel = Vector((0, 0.12, 0))
        m = (Matrix.Translation(heel + Vector((0, 0, pose.get("_lift", 0.0))))
             @ Matrix.Rotation(-math.radians(pose.get("_fall", 0.0)), 4, "X") @ Matrix.Translation(-heel))
        pb.matrix = m @ pb.matrix
        bpy.context.view_layer.update()
    if tilt is not None:
        _aim_prop(arm, tilt, slide=slide)
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=f)
        pb.keyframe_insert("location", frame=f)


def _new_action(arm, name):
    arm.animation_data_create()
    # reemplazar la accion previa del mismo nombre (y copias .001...) para no acumular versiones
    for old in [a for a in bpy.data.actions if a.name == name or a.name.startswith(name + ".")]:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    return act


def walk_pose(t, st):
    """t en [0,1): ciclo completo (pierna derecha adelante en t=0)."""
    ph = 2 * math.pi * t
    sn, cs = math.sin(ph), math.cos(ph)
    th = st["thigh"]
    # rodilla: se dobla mientras la pierna pasa por detras y avanza
    knee_r = st["knee"] * max(0.0, math.sin(ph - 0.9))
    knee_l = st["knee"] * max(0.0, math.sin(ph + math.pi - 0.9))
    return {
        "thigh.R": th * cs, "thigh.L": -th * cs,
        "shin.R": -knee_r, "shin.L": -knee_l,
        "foot.R": st["foot"] * max(0.0, -cs) * 0.5, "foot.L": st["foot"] * max(0.0, cs) * 0.5,
        "_bob": -st["bob"] * (0.5 + 0.5 * math.cos(2 * ph)),
        "hips_twist": st["hip_twist"] * cs,
        "chest_twist": -st["chest_counter"] * cs,
        "spine": st["lean"],
        "upper_arm.L": st["free_arm"] * cs, "forearm.L": 8 + 6 * max(0.0, cs),
        "upper_arm.R": -st["held_arm"] * cs,
        "_staff_tilt": 3 * cs,
        "head_twist": st["chest_counter"] * 0.5 * cs,
        "_sway": st["sway"] * sn,
    }


def idle_pose(t, st):
    ph = 2 * math.pi * t
    b = math.sin(ph)
    return {
        "chest": st["breath"] * b, "spine": -st["breath"] * 0.4 * b,
        "shoulder.R": st["breath"] * 0.8 * (0.5 + 0.5 * b), "shoulder.L": st["breath"] * 0.8 * (0.5 + 0.5 * b),
        "head": st["head"] * math.sin(ph + 0.8),
        "upper_arm.L": st["arm"] * math.sin(ph + 0.5), "upper_arm.R": st["arm"] * 0.5 * math.sin(ph + 0.5),
        "_bob": st["bob"] * b,
        "_staff_tilt": 0.0,
    }


def cast_pose(t, st):
    """0-0.3 preparacion (baculo atras), 0.3-0.55 golpe (baculo apunta adelante), 0.55-1 recuperacion."""
    def ease(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    wind = ease(t / 0.3) * (1 - ease((t - 0.3) / 0.15))
    strike = ease((t - 0.28) / 0.22) * (1 - ease((t - 0.6) / 0.4))
    return {
        "upper_arm.R": -st["wind_arm"] * wind + st["strike_arm"] * strike,
        "forearm.R": 25 * wind + 15 * strike,
        "hand.R": -15 * wind + st["strike_hand"] * strike,
        "chest_twist": st["wind_twist"] * wind - st["strike_twist"] * strike,
        "spine": -4 * wind + st["strike_lean"] * strike,
        "chest": -3 * wind + st["strike_lean"] * 0.5 * strike,
        "head": 6 * wind - 4 * strike,
        "upper_arm.L": -st["free_arm"] * strike + 8 * wind, "forearm.L": 20 * strike,
        "thigh.R": 10 * strike, "shin.R": -6 * strike, "thigh.L": -6 * strike,
        "_bob": -0.03 * strike,
        "_staff_tilt": -st["staff_back"] * wind + st["staff_fwd"] * strike,
    }


def thrust_pose(t, st):
    """Estocada con arma larga: 0-0.3 baja el arma a horizontal y recoge el brazo, 0.3-0.5 empuje con paso
    adelante, 0.5-1 recupera la guardia. El arma en mano (prop) queda paralela al suelo durante el ataque."""
    def ease(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    ready = ease(t / 0.3) * (1 - ease((t - 0.62) / 0.38))
    lunge = ease((t - 0.3) / 0.2) * (1 - ease((t - 0.55) / 0.45))
    return {
        "upper_arm.R": -st["draw_arm"] * ready * (1 - lunge) + st["lunge_arm"] * lunge,
        "forearm.R": st["draw_forearm"] * ready * (1 - lunge) + 10 * lunge,
        "chest_twist": st["twist"] * ready * (1 - lunge) - st["twist"] * lunge,
        "spine": st["lean"] * lunge,
        "chest": st["lean"] * 0.5 * lunge,
        "thigh.R": st["step"] * lunge, "shin.R": -st["step"] * 0.4 * lunge,
        "thigh.L": -st["step"] * 0.5 * lunge,
        "upper_arm.L": -10 * ready + 12 * lunge, "forearm.L": 25 * ready,
        "_bob": -0.04 * lunge,
        "_staff_tilt": st["level"] * ready,
        "_prop_slide": st["slide"] * ready,
    }


STYLE["thrust"] = {"draw_arm": 30, "draw_forearm": 35, "lunge_arm": 45, "twist": 15, "lean": 10, "step": 22,
                   "level": 88, "slide": 1.0}
def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def hit_pose(t, st):
    """Golpe recibido: retroceso brusco del tronco y la cabeza (pico en t~0.25) y vuelta a la guardia."""
    k = _ease(t / 0.25) * (1 - _ease((t - 0.25) / 0.75))
    return {
        "spine": -st["recoil"] * k, "chest": -st["recoil"] * 0.7 * k, "head": -st["head"] * k,
        "chest_twist": st["twist"] * k, "neck": -4 * k,
        "upper_arm.L": -st["arm"] * k, "forearm.L": 20 * k,
        "upper_arm.R": -st["arm"] * 0.5 * k, "forearm.R": 12 * k,
        "thigh.L": -st["step"] * k, "shin.L": -8 * k, "thigh.R": 6 * k,
        "_bob": -0.03 * k,
    }


def death_pose(t, st):
    """Muerte: 0-0.3 se dobla (rodillas, retroceso), 0.3-0.85 cae de espaldas acelerando, 0.85-1 asienta."""
    buckle = _ease(t / 0.3)
    fall = min(1.0, max(0.0, (t - 0.25) / 0.6)) ** 1.8
    settle = _ease((t - 0.85) / 0.15)
    return {
        "spine": -14 * buckle - 6 * fall, "chest": -8 * buckle, "head": -18 * buckle + 10 * settle,
        "chest_twist": 10 * buckle,
        "thigh.R": 25 * buckle * (1 - fall) + 10 * fall, "thigh.L": 35 * buckle * (1 - fall) + 18 * fall,
        "shin.R": -45 * buckle * (1 - fall) - 15 * fall, "shin.L": -55 * buckle * (1 - fall) - 25 * fall,
        "upper_arm.L": -30 * buckle - 50 * fall, "forearm.L": 30 * buckle,
        "upper_arm.R": -20 * buckle - 40 * fall, "forearm.R": 25 * buckle,
        "_bob": -st["drop"] * buckle * (1 - fall),
        "_fall": st["fall"] * fall - 3 * settle,
        "_lift": 0.10 * fall,
    }


def run_pose(t, st):
    """Carrera de perfil: el paso de walk con mas amplitud, inclinacion y braceo."""
    return walk_pose(t, st)


def jump_pose(t, st):
    """Subida del salto: pierna delantera recogida, la otra estirada atras, brazo libre arriba (t: 0-1 apenas cambia)."""
    k = 0.85 + 0.15 * math.sin(math.pi * t)
    return {
        "thigh.R": st["tuck"] * k, "shin.R": -st["tuck"] * 1.4 * k, "foot.R": 10 * k,
        "thigh.L": -12 * k, "shin.L": -35 * k, "foot.L": -15 * k,
        "spine": 5 * k, "chest": 3 * k, "head": -4 * k,
        "upper_arm.L": -st["arm"] * k, "forearm.L": 35 * k,
        "_bob": 0.02,
    }


def fall_pose(t, st):
    """Caida: piernas separadas para aterrizar, brazo libre abierto para equilibrar."""
    k = 0.85 + 0.15 * math.sin(math.pi * t)
    return {
        "thigh.R": 22 * k, "shin.R": -30 * k, "foot.R": 8 * k,
        "thigh.L": -8 * k, "shin.L": -48 * k,
        "spine": -4 * k, "head": 6 * k,
        "upper_arm.L": st["arm"] * k, "forearm.L": 15 * k, "shoulder.L": 10 * k,
    }


def land_pose(t, st):
    """Aterrizaje: flexion fuerte al tocar el suelo (t=0) y vuelta a la guardia (t=1)."""
    k = 1 - _ease(t)
    return {
        "thigh.R": st["crouch"] * k, "shin.R": -st["crouch"] * 1.7 * k, "foot.R": 18 * k,
        "thigh.L": st["crouch"] * 0.8 * k, "shin.L": -st["crouch"] * 1.5 * k, "foot.L": 16 * k,
        "spine": 14 * k, "chest": 6 * k, "head": -8 * k,
        "upper_arm.L": -15 * k, "forearm.L": 25 * k,
        "_bob": -st["drop"] * k,
    }


STYLE["run"] = {"thigh": 30, "knee": 50, "foot": 14, "bob": 0.06, "hip_twist": 9, "chest_counter": 9,
                "free_arm": 36, "held_arm": 0, "lean": 10, "sway": 2}
STYLE["jump"] = {"tuck": 48, "arm": 35}
STYLE["fall"] = {"arm": 45}
STYLE["land"] = {"crouch": 38, "drop": 0.2}
STYLE["hit"] = {"recoil": 14, "head": 16, "twist": 10, "arm": 25, "step": 12}
STYLE["death"] = {"drop": 0.18, "fall": 86}
ANIMS = {"idle": idle_pose, "walk": walk_pose, "cast": cast_pose, "thrust": thrust_pose,
         "hit": hit_pose, "death": death_pose, "run": run_pose, "jump": jump_pose, "fall": fall_pose,
         "land": land_pose}
FRAMES = {"hit": 5, "death": 10, "jump": 2, "fall": 2, "land": 3}  # fotogramas por defecto si no se indican
ONE_SHOT = {"hit", "death", "land"}   # sin bucle: el ultimo fotograma es la pose final (t = 1)


def held_tilt(pose, arm, side="R"):
    """Compatibilidad: la inclinacion del objeto ('_staff_tilt') ahora se resuelve en _key con la matriz del hueso."""
    return pose


def _aim_prop(arm, tilt_deg, side="R", slide=0.0):
    """Orienta el hueso del objeto en mano (prop.<side>) para que apunte 'tilt_deg' grados hacia delante desde
    la vertical, en el espacio del personaje (0 = vertical, 90 = horizontal hacia -Y), sea cual sea la pose
    del brazo. Se hace con la matriz del hueso, asi vale para cualquier brazo (hacia arriba o hacia abajo).
    `slide` (unidades) desliza el objeto por la mano hacia su punta: p.ej. coger una lanza por el tercio trasero."""
    name = f"prop.{side}"
    if name not in arm.pose.bones:
        return
    pb = arm.pose.bones[name]
    pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    m0 = pb.matrix.copy()
    cur = m0.to_3x3() @ Vector((0, 1, 0))
    rest_dir = pb.bone.matrix_local.to_3x3() @ Vector((0, 1, 0))
    up = 1.0 if rest_dir.z >= 0 else -1.0  # la punta es la cola del hueso si sube; si no, al reves
    t = math.radians(tilt_deg)
    want = Vector((0, -math.sin(t), math.cos(t))) * up
    rot = cur.rotation_difference(want).to_matrix().to_4x4()
    new = rot @ m0
    new.translation = m0.translation + want.normalized() * up * slide
    pb.matrix = new
    bpy.context.view_layer.update()


def make_actions(arm, frames=8, names=("idle", "walk", "cast")):
    """`frames`: entero comun o {animacion: fotogramas}. Las de ONE_SHOT acaban en t = 1."""
    s = calibrate(arm)
    out = {}
    for name in names:
        n = frames.get(name, FRAMES.get(name, 8)) if isinstance(frames, dict) else FRAMES.get(name, frames)
        act = _new_action(arm, f"{name}")
        for i in range(n):
            t = i / (n - 1) if name in ONE_SHOT else i / n
            _key(arm, i + 1, held_tilt(ANIMS[name](t, STYLE[name]), arm), s)
        out[name] = act
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    return out


def set_action(arm, act):
    arm.animation_data.action = act
    try:  # Blender 4.4+: acciones con slots
        if act.slots and arm.animation_data.action_slot is None:
            arm.animation_data.action_slot = act.slots[0]
    except AttributeError:
        pass


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    frames = int(argv[argv.index("--frames") + 1]) if "--frames" in argv else 8
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    names = argv[argv.index("--anims") + 1].split(",") if "--anims" in argv else ("idle", "walk", "cast")
    acts = make_actions(arm, frames, names)
    print("acciones:", ", ".join(acts))
    if "--save" in argv:
        bpy.ops.wm.save_mainfile()
