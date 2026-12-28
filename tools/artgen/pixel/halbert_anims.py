"""Todas las animaciones de Halbert en pixel art, generadas con el pipeline por piezas (cutout.py) a partir del
sprite original del Wizrless 2D (una sola celda de referencia: la pose quieta).

    python tools/artgen/pixel/halbert_anims.py            # genera todo
    python tools/artgen/pixel/halbert_anims.py --only run,idle --no-gif

Salidas:
  assets/characters/halbert/   halbert_<anim>.png (x4), halbert_arm.png, capas del alma (_eyes, _cracks),
                               halbert.tres (SpriteFrames), halbert_soul.tres, halbert_side.json
  art/pixel/halbert/           nativo (1x), contact_sheet.png, gif/<anim>.gif, metrics.json
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cutout as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
UP = 4
TAU = math.tau

# ------------------------------------------------------------------------------------------ poses
# Convenciones: rot en grados (+ = horario = inclinarse hacia delante, Halbert mira a la derecha); dx/dy en pixeles
# de juego; shear/flare/tuck deforman telas por filas (cizalla del bajo, vuelo a cada lado, recogido 0-1).


def cyc(i, n, phase=0.0):
    return math.sin(TAU * (i / n + phase))


def idle(n=8):
    out = []
    for i in range(n):
        b = cyc(i, n)
        out.append({
            "torso": {"dy": round(0.6 * (1 - b)) * 0},
            "mantle": {"dy": 1 if b < -0.3 else 0},
            "hood": {"dy": 1 if b < -0.6 else 0, "rot": 1.5 * cyc(i, n, 0.15)},
            "cape": {"rot": 2.5 * cyc(i, n, 0.3), "shear": -1.0 * cyc(i, n, 0.4)},
            "skirt": {"flare": 0.6 + 0.6 * cyc(i, n, 0.5)},
        })
    return out


def run(n=8):
    out = []
    for i in range(n):
        s = cyc(i, n)                 # zancada (+ pierna delantera adelante)
        bob = abs(cyc(i, n, 0.25))    # arriba en el paso cruzado
        out.append({
            "_root": {"dy": -round(2 * bob)},
            "torso": {"rot": 9},
            "hood": {"rot": -9, "dy": 1 if cyc(i, n, 0.1) > 0.5 else 0},   # deshace el giro del torso: mira al frente
            "cape": {"rot": -24 - 8 * bob, "shear": -4 - 2 * cyc(i, n, 0.3), "z": 0},
            "skirt": {"shear": 3.5 * s, "flare": 1.2 + 1.3 * abs(s)},
            "_feet": [[31 + 7 * s, 62], [27 - 6 * s, 62 + (1 if s > 0 else 0)]] if abs(s) > 0.35 else [[30, 62]],
        })
    return out


def jump_rise(n=3):
    out = []
    for i, (sx, sy, tuck, cape) in enumerate([(0.9, 1.1, 0.25, -25), (0.94, 1.06, 0.3, -35), (0.97, 1.03, 0.25, -40)]):
        out.append({
            "_root": {"sx": sx, "sy": sy},
            "torso": {"rot": 4},
            "hood": {"rot": -4, "dy": -1},
            "cape": {"rot": cape, "shear": 2},
            "skirt": {"tuck": tuck, "shear": -2, "flare": -1},
            "_feet": [[29, 63 - 3], [33, 63 - 2]],
        })
    return out


def jump_apex(n=2):
    return [{
        "torso": {"rot": 2},
        "hood": {"rot": -2},
        "cape": {"rot": -50 - 6 * i, "shear": 3},
        "skirt": {"flare": 1.5 + i, "tuck": 0.15},
        "_feet": [[28, 61], [34, 61]],
    } for i in range(n)]


def fall(n=3):
    return [{
        "torso": {"rot": -4},
        "hood": {"rot": -6, "dy": 1},
        "mantle": {"dy": -1},
        "cape": {"rot": -78 - 6 * cyc(i, n), "shear": 4},
        "skirt": {"flare": 3 + cyc(i, n, 0.3), "shear": -1.5, "tuck": 0.1},
        "_feet": [[29, 62], [33, 62]],
    } for i in range(n)]


def land(n=3):
    keys = [(1.12, 0.84, 3.5, 8), (1.05, 0.93, 2, 3), (1.0, 1.0, 0.8, 0)]
    return [{
        "_root": {"sx": sx, "sy": sy},
        "torso": {"rot": r},
        "hood": {"rot": r * 0.5},
        "cape": {"rot": 12 - 4 * i},
        "skirt": {"flare": fl},
    } for i, (sx, sy, fl, r) in enumerate(keys)]


def cast(n=4):
    keys = [(-6, -2), (-3, -1), (8, 2), (4, 1)]
    return [{
        "torso": {"rot": r},
        "hood": {"rot": r * 0.6},
        "cape": {"rot": -r * 2 - 6, "shear": -c * 2},
        "skirt": {"shear": c, "flare": 1},
    } for r, c in keys]


def cast_heavy(n=8):
    # carga (brazo y baculo arriba, cuerpo atras) y descarga (golpe hacia delante y abajo)
    keys = [
        (-4, -10, -6, 0), (-8, -35, -12, 0), (-10, -60, -16, 0), (-10, -65, -18, 1),
        (6, 15, -4, 0), (14, 60, 4, 0), (12, 55, 6, 0), (4, 20, 2, 0)]
    out = []
    for body, arm, armdy, sh in keys:
        out.append({
            "torso": {"rot": body},
            "hood": {"rot": body * 0.5},
            "staff_arm": {"rot": arm, "dy": armdy * 0.3},
            "cape": {"rot": -abs(body) * 2.5 - 8, "shear": -3},
            "skirt": {"shear": body * 0.25, "flare": 1 + abs(body) * 0.1},
            "_feet": [[33 + max(0, body) * 0.4, 62], [27, 62]],
        })
    return out


def hit(n=3):
    keys = [(-3, -14, 4), (-2, -9, 2), (-1, -4, 1)]
    return [{
        "_root": {"dx": dx},
        "torso": {"rot": r},
        "hood": {"rot": r * 0.8, "dx": -1 if i == 0 else 0},
        "cape": {"rot": 10 + abs(r), "shear": c},
        "skirt": {"shear": -c, "flare": 1},
    } for i, (dx, r, c) in enumerate(keys)]


def dash(n=5):
    keys = [  # rot, sx, sy, cape, shear, tuck, dx
        (-6, 0.95, 0.95, -20, 2, 0.1, -1), (22, 1.12, 0.9, -70, -5, 0.25, 2), (26, 1.15, 0.88, -82, -6, 0.3, 3),
        (24, 1.12, 0.9, -80, -6, 0.3, 3), (-10, 1.0, 0.95, -30, 4, 0.1, 0)]
    return [{
        "_root": {"rot": r, "sx": sx, "sy": sy, "dx": dx},
        "torso": {"rot": 0},
        "hood": {"rot": -r * 0.2},
        "cape": {"rot": cape, "shear": 3},
        "skirt": {"shear": sh, "tuck": tk, "flare": 1},
    } for r, sx, sy, cape, sh, tk, dx in keys]


def double_jump(n=4):
    # voltereta completa sobre el centro del cuerpo
    return [{
        "_root": {"rot": 90 * (i + 1) - 18, "pivot": [32, 42], "dy": -4},
        "cape": {"rot": -40, "shear": 3},
        "skirt": {"tuck": 0.35, "flare": -1},
        "hood": {"dy": 1},
    } for i in range(n)]


def glide(n=3):
    return [{
        "torso": {"rot": 6},
        "hood": {"rot": 2},
        "cape": {"rot": -95 + 6 * cyc(i, n), "sx": 1.35, "shear": 5},
        "skirt": {"flare": 3 + cyc(i, n, 0.3), "shear": -2, "tuck": 0.15},
        "_feet": [[28, 61], [34, 61]],
    } for i in range(n)]


def dive(n=3):
    return [{
        "_root": {"rot": 55 + 4 * i, "pivot": [32, 42]},
        "hood": {"rot": 6},
        "cape": {"rot": -55 - 6 * cyc(i, n), "shear": 5},
        "skirt": {"tuck": 0.3, "shear": -3},
    } for i in range(n)]


def grapple_throw(n=3):
    keys = [(-30, -4, 0), (-95, 6, 2), (-80, 8, 3)]
    return [{
        "torso": {"rot": body},
        "hood": {"rot": body * 0.5},
        "staff_arm": {"rot": arm, "dy": -2 if i else 0},
        "cape": {"rot": -14 - body, "shear": -2},
        "skirt": {"shear": sh, "flare": 1},
        "_feet": [[33, 62], [27, 62]],
    } for i, (arm, body, sh) in enumerate(keys)]


def grapple_hang(n=4):
    out = []
    for i in range(n):
        s = cyc(i, n)
        out.append({
            "_root": {"rot": 8 * s, "pivot": [42, 18], "dy": -2},
            "staff_arm": {"rot": -168 - 4 * s, "dy": -3},
            "hood": {"rot": -4 * s},
            "cape": {"rot": -6 * s, "shear": -4 * s},
            "skirt": {"shear": -3 * s, "flare": 1.5},
            "_feet": [[30 - 2 * s, 64], [34 - 2 * s, 65]],
        })
    return out


def swim(n=6):
    out = []
    for i in range(n):
        s = cyc(i, n)
        out.append({
            "_root": {"rot": 78, "pivot": [32, 44], "dy": -6, "dx": 2},
            "staff_arm": {"rot": -40 + 45 * s},
            "hood": {"rot": -10},
            "cape": {"rot": -20 + 8 * cyc(i, n, 0.25), "shear": 4 * cyc(i, n, 0.25)},
            "skirt": {"shear": 4 * s, "flare": 1.5 + cyc(i, n, 0.5)},
        })
    return out


def interact(n=3):
    keys = [(-20, 4), (-55, 8), (-50, 6)]
    return [{
        "torso": {"rot": b},
        "hood": {"rot": b * 0.5},
        "staff_arm": {"rot": a, "dx": 1},
        "cape": {"rot": -b},
        "skirt": {"flare": 1},
    } for a, b in keys]


def _kneel(t):
    """t 0 = de pie, 1 = arrodillado."""
    return {
        "_root": {"sy": 1 - 0.2 * t, "sx": 1 + 0.06 * t},
        "torso": {"rot": 10 * t},
        "hood": {"rot": 14 * t, "dy": round(1 * t)},
        "staff_arm": {"rot": 6 * t},
        "cape": {"rot": 8 * t},
        "skirt": {"flare": 1 + 3 * t, "tuck": 0.1 * t},
    }


def kneel_in(n=4):
    return [_kneel((i + 1) / n) for i in range(n)]


def kneel_loop(n=2):
    out = []
    for i in range(n):
        p = _kneel(1.0)
        p["mantle"] = {"dy": i}
        p["hood"]["dy"] += i
        out.append(p)
    return out


def kneel_out(n=3):
    return [_kneel(1 - (i + 1) / (n + 1)) for i in range(n)]


def pickup(n=3):
    keys = [0.5, 1.0, 0.5]
    return [{
        "_root": {"sy": 1 - 0.1 * t},
        "torso": {"rot": 26 * t},
        "hood": {"rot": 10 * t},
        "staff_arm": {"rot": -20 * t},
        "cape": {"rot": -10 * t},
        "skirt": {"flare": 1 + t, "shear": 2 * t},
    } for t in keys]


def turn(n=2):
    return [{"_root": {"sx": sx}, "cape": {"rot": -10}, "skirt": {"flare": 1}} for sx in (0.7, 0.42)]


# ------------------------------------------------------------------------------------------ baston de apoyo
# Sin atacar, Halbert lleva el baculo como baston: anims "<nombre>_baston". La manga y el baculo son dos piezas
# (la referencia las trae juntas): se fija donde apoya la punta y donde va la mano, y la manga llega hasta la mano.
# "_baston" de una pose: tip (px que se adelanta la punta), lift (px que se levanta del suelo), hand (px que se
# adelanta la mano). Todo por detras del cuerpo, como el brazo que apunta.
SLEEVE = {"name": "sleeve", "parent": "torso", "pivot": [42, 36], "z": -1,
          "poly": [[42, 34], [47, 34], [47, 48], [45, 46], [42, 41]]}
STAFF = {"name": "staff", "parent": None, "pivot": [50.5, 39.5], "z": -2, "rect": [45, 13, 60, 63]}
STAFF_FOOT = (50.5, 63.5)     # punta que apoya
STAFF_KNOB = (52.0, 22.0)     # centro del nudo: de ahi salen los brillos


class CaneRig(C.Rig):
    """Rig con el baculo suelto: la matriz de la manga y del baculo sale de _baston, no de la jerarquia."""

    def __init__(self, ref, spec, layers):
        parts = [SLEEVE, STAFF] + [p for p in spec["parts"] if p["name"] != "staff_arm"]
        super().__init__(ref, {**spec, "parts": parts}, layers)

    def world(self, name, pose):
        if name not in ("sleeve", "staff"):
            return super().world(name, pose)
        b = pose["_baston"]
        hx0, hy0 = STAFF["pivot"]
        length = STAFF_FOOT[1] - hy0
        foot = (STAFF_FOOT[0] + b.get("tip", 0), STAFF_FOOT[1] - b.get("lift", 0))
        hand_x = hx0 + b.get("hand", 0)
        lean = math.asin(max(-0.9, min(0.9, (hand_x - foot[0]) / length)))   # + = nudo hacia delante
        hand = (hand_x, foot[1] - length * math.cos(lean))
        off = C.T(*self.off)
        if name == "staff":
            return off @ C.local((hx0, hy0), hand[0] - hx0, hand[1] - hy0, math.degrees(lean))
        px, py = SLEEVE["pivot"]
        sh = np.linalg.inv(off) @ super().world("torso", pose) @ np.array([px, py, 1.0])
        a0 = math.degrees(math.atan2(hy0 - py, hx0 - px))
        a1 = math.degrees(math.atan2(hand[1] - sh[1], hand[0] - sh[0]))
        k = math.hypot(hand[0] - sh[0], hand[1] - sh[1]) / math.hypot(hx0 - px, hy0 - py)
        return off @ C.T(sh[0], sh[1]) @ C.R(a1) @ C.S(k, 1) @ C.R(-a0) @ C.T(-px, -py)


def _con_baston(poses, keys):
    return [{**p, "_baston": dict(zip(("tip", "lift", "hand"), k))} for p, k in zip(poses, keys)]


def idle_baston(n=8):
    return _con_baston(idle(n), [(0, 0, 0)] * n)


def run_baston(n=8):
    # la punta apoya 3 fotogramas y retrocede lo que avanza Halbert (470 u/s a 12 fps: 9,8 px por fotograma), asi
    # que no patina; los otros 5 se levanta y se adelanta. Cuerpo mas erguido que apuntando
    keys = [(10, 0, 3), (0, 0, 1), (-10, 0, -2), (-9, 3, -1), (-3, 5, 0), (4, 5, 2), (9, 4, 3), (11, 2, 3)]
    out = []
    for i, p in enumerate(run(n)):
        bob = abs(cyc(i, n, 0.25))
        p["torso"] = {"rot": 5}
        p["hood"]["rot"] = -5
        p["_root"] = {"dy": -round(1.4 * bob)}
        p["cape"] = {"rot": -15 - 6 * bob, "shear": -3 - 2 * cyc(i, n, 0.3), "z": 0}
        out.append(p)
    return _con_baston(out, keys)


def jump_rise_baston(n=3):
    return _con_baston(jump_rise(n), [(-3, 2, 0), (-5, 3, 0), (-5, 4, 0)])


def jump_apex_baston(n=2):
    return _con_baston(jump_apex(n), [(-3, 4, 0), (-2, 4, 0)])


def fall_baston(n=3):
    return _con_baston(fall(n), [(2, 5, 1), (3, 6, 1), (2, 6, 1)])


def land_baston(n=3):
    return _con_baston(land(n), [(3, 0, 2), (2, 0, 1), (0, 0, 0)])


def hit_baston(n=3):
    return _con_baston(hit(n), [(1, 3, -3), (1, 2, -2), (0, 0, -1)])


# nombre, funcion, fotogramas, bucle, fps, lleva el brazo del baculo en el cuerpo (si no, va la capa que apunta)
ANIMS = [
    ("idle", idle, 8, True, 6, False),
    ("run", run, 8, True, 12, False),
    ("jump_rise", jump_rise, 3, False, 12, False),
    ("jump_apex", jump_apex, 2, True, 8, False),
    ("fall", fall, 3, True, 10, False),
    ("land", land, 3, False, 16, False),
    ("cast", cast, 4, False, 14, False),
    ("hit", hit, 3, False, 12, False),
    ("cast_heavy", cast_heavy, 8, False, 12, True),
    ("dash", dash, 5, False, 16, True),
    ("double_jump", double_jump, 4, False, 16, True),
    ("glide", glide, 3, True, 8, True),
    ("dive", dive, 3, True, 12, True),
    ("grapple_throw", grapple_throw, 3, False, 12, True),
    ("grapple_hang", grapple_hang, 4, True, 6, True),
    ("swim", swim, 6, True, 8, True),
    ("interact", interact, 3, False, 10, True),
    ("kneel_in", kneel_in, 4, False, 8, True),
    ("kneel_loop", kneel_loop, 2, True, 2, True),
    ("kneel_out", kneel_out, 3, False, 8, True),
    ("pickup", pickup, 3, False, 10, True),
    ("turn", turn, 2, False, 16, True),
    ("idle_baston", idle_baston, 8, True, 6, True),
    ("run_baston", run_baston, 8, True, 12, True),
    ("jump_rise_baston", jump_rise_baston, 3, False, 12, True),
    ("jump_apex_baston", jump_apex_baston, 2, True, 8, True),
    ("fall_baston", fall_baston, 3, True, 10, True),
    ("land_baston", land_baston, 3, False, 16, True),
    ("hit_baston", hit_baston, 3, False, 12, True),
]
# formas del Paso: mismo cuerpo, otra paleta
VARIANTS = [("dash_frost", "dash", "frost"), ("dash_shadow", "dash", "shadow"),
            ("glide", "glide", "frost"), ("dive", "dive", "shadow")]


# ------------------------------------------------------------------------------------------ recolores
def recolor(a, mode):
    import colorsys
    out = a.copy()
    op = a[..., 3] > 0
    for y, x in zip(*np.nonzero(op)):
        r, g, b = [v / 255 for v in a[y, x, :3]]
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if l < 0.1:
            continue
        if mode == "frost":       # Paso de Escarcha: blanco helado con sombras cian
            r2, g2, b2 = colorsys.hls_to_rgb(192 / 360, min(0.97, 0.45 + l * 0.75), 0.55 if l < 0.5 else 0.35)
        else:                     # Paso Sombrio: casi negro violeta; los ojos en Fracture White
            if s > 0.6 and 0.5 < h < 0.6:
                r2, g2, b2 = colorsys.hls_to_rgb(55 / 360, 0.88, 0.15)
            else:
                r2, g2, b2 = colorsys.hls_to_rgb(275 / 360, 0.06 + l * 0.28, 0.45)
        out[y, x, :3] = [round(r2 * 255), round(g2 * 255), round(b2 * 255)]
    return out


# ------------------------------------------------------------------------------------------ capas del alma
# ojos del sprite original (cian) -> palidos y apagados: el color de los ojos lo pone el alma en el juego
EYE_PALE = {(66, 191, 232): (178, 180, 190), (39, 137, 205): (128, 130, 142)}


def pale_eyes(a):
    for src, dst in EYE_PALE.items():
        m = np.all(a[..., :3] == src, -1) & (a[..., 3] > 0)
        a[m, :3] = dst
    return a


def soul_layers(ref):
    """Ojos encendidos y grietas de brasa, dibujados sobre la referencia (se reparten por piezas como ella)."""
    h, w = ref.shape[:2]
    eyes = np.zeros_like(ref)
    eye = np.all(ref[..., :3] == (66, 191, 232), -1) | np.all(ref[..., :3] == (39, 137, 205), -1)
    core = (255, 244, 214)
    halo = (236, 64, 122)
    for y, x in zip(*np.nonzero(eye)):
        eyes[y, x] = list(core) + [255]
    for y, x in zip(*np.nonzero(eye)):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < w and 0 <= yy < h and not eye[yy, xx] and ref[yy, xx, 3]:
                eyes[yy, xx] = list(halo) + [200]
    cracks = np.zeros_like(ref)
    rng = random.Random(9)
    body = (ref[..., 3] > 0) & ~np.all(ref[..., :3] == (22, 3, 19), -1)
    hot, dim = (255, 92, 150), (176, 30, 86)
    starts = [(24, 50), (37, 47), (30, 58), (22, 36), (40, 40), (19, 55), (35, 60)]
    for sx, sy in starts:
        x, y = sx, sy
        ang = rng.uniform(0, TAU)
        for k in range(rng.randint(4, 7)):
            ang += rng.uniform(-0.9, 0.9)
            x += round(math.cos(ang))
            y += round(math.sin(ang))
            if 0 <= x < w and 0 <= y < h and body[y, x]:
                cracks[y, x] = list(hot if k % 3 else dim) + [255]
    return Image.fromarray(eyes), Image.fromarray(cracks)


# ------------------------------------------------------------------------------------------ brazo que apunta
ARM_CELL = 96       # celda del brazo: el baculo mide ~37 px desde el hombro; margen para el aura de 4 px


def arm_sheet(ref, angles, cell=ARM_CELL):
    """Brazo con el baculo apuntando: manga y mano dibujadas en la paleta, vara y nudo recortados de la referencia.
    Una celda por angulo (0 = delante, +90 = arriba), con el hombro en el centro de la celda."""
    robe = [(41, 20, 65), (60, 36, 104), (88, 54, 150), (117, 77, 191)]
    skin = [(138, 86, 68), (207, 134, 115), (250, 190, 162)]
    wood = [(59, 37, 35), (104, 69, 64), (138, 86, 68)]
    ol = (22, 3, 19)
    a = np.zeros((cell, cell, 4), np.uint8)
    cx = cy = cell // 2

    def put(x, y, c):
        a[cy + y, cx + x] = list(c) + [255]

    # hombro: disco de tela centrado en el pivote (no cambia al girar) y manga que nace detras de el, ancha en
    # la sisa y estrecha en el puno; asi la union con el cuerpo nunca deja ver el fondo
    for y in range(-SHOULDER_R, SHOULDER_R + 1):
        for x in range(-SHOULDER_R, SHOULDER_R + 1):
            if x * x + y * y <= SHOULDER_R * SHOULDER_R + 1:
                put(x, y, robe[3] if y <= -SHOULDER_R + 1 else robe[1] if y >= SHOULDER_R - 1 else robe[2])
    for x in range(-SLEEVE_BACK, 8):
        top, bot = (-3, 3) if x < 2 else (-2, 3) if x < 5 else (-2, 2)
        for y in range(top, bot + 1):
            put(x, y, robe[3] if y == top else robe[1] if y == bot else robe[2])
    put(6, -1, robe[1]); put(7, -1, robe[1])  # pliegue del puno
    for x, y, c in [(8, -1, skin[2]), (9, -1, skin[1]), (8, 0, skin[1]), (9, 0, skin[1]), (10, 0, skin[0]),
                    (8, 1, skin[1]), (9, 1, skin[0]), (8, 2, skin[0])]:
        put(x, y, c)
    for x in range(10, 25):
        put(x, 0, wood[2])
        put(x, 1, wood[1])
    # nudo del baculo de la referencia (apunta arriba): girado para que apunte hacia delante
    knob = ref[14:27, 45:59].copy()
    kmask = knob[..., 3] > 0
    # solo los tonos del nudo (no el contorno de la vara de abajo)
    knob = np.rot90(knob, k=-1)  # arriba -> derecha
    kh, kw = knob.shape[:2]
    for y in range(kh):
        for x in range(kw):
            if knob[y, x, 3]:
                xx, yy = cx + 23 + x, cy - kh // 2 + y + 1
                if 0 <= xx < cell and 0 <= yy < cell:
                    a[yy, xx] = knob[y, x]
    a = C.add_outline(a, ol)
    up = C.upscale8(a)
    frames = []
    ys, xs = np.mgrid[0:cell, 0:cell]
    pts = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5, np.ones(cell * cell)])
    for ang in angles:
        M = C.local((cx, cy), rot=-ang)  # +ang = arriba = antihorario en pantalla
        src = np.linalg.inv(M) @ pts
        iu = np.floor(src[0] * C.UPK).astype(int)
        iv = np.floor(src[1] * C.UPK).astype(int)
        ok = (iu >= 0) & (iu < up.shape[1]) & (iv >= 0) & (iv < up.shape[0])
        col = np.zeros(cell * cell, np.uint32)
        col[ok] = up[iv[ok], iu[ok]]
        f = C._unpack(col.reshape(cell, cell))
        f = C.clean(f, ol)
        f = C.add_outline(f, ol)
        # sin contorno en la cara que se apoya en el cuerpo: la union no debe dibujar una linea interna
        d = np.array([np.cos(np.radians(ang)), -np.sin(np.radians(ang))])
        oly, olx = np.nonzero(np.all(f[..., :3] == ol, axis=-1) & (f[..., 3] > 0))
        for y, x in zip(oly, olx):
            v = np.array([x + 0.5 - cx, y + 0.5 - cy])
            if v @ d < 1.0 and np.hypot(*v) <= SHOULDER_R + 1.6:
                f[y, x] = 0
        frames.append(f)
    return frames, 23 + kw  # largo del hombro a la punta


DEBUG_GAPS = False
SHOULDER_R = 2      # radio del disco del hombro (px de juego)
SLEEVE_BACK = 3     # cuanto nace la manga por detras del pivote
ARM_INSET = (-5, 1)  # el pivote del brazo se mete en el cuerpo: hacia la espalda y hacia abajo


def arm_gap_check(body_frames, shifts, arm_frames, angles, feet, shoulder, cell=ARM_CELL):
    """Compone el brazo por detras del cuerpo (como en Godot, z -1) en cada fotograma y angulo y cuenta los
    pixeles transparentes en la union (eje del brazo de -1 a 4 px desde el hombro, 2 px a cada lado) y los pixeles
    de la raiz (la mitad del hombro detras del pivote) que asoman fuera de la silueta del cuerpo.
    Devuelve [(fotograma, angulo, huecos, raiz_fuera)]."""
    bad = []
    for fi, (bf, sh) in enumerate(zip(body_frames, shifts)):
        H, W = bf.shape[:2]
        for ai, (af, ang) in enumerate(zip(arm_frames, angles)):
            sx = feet[0] + shoulder[0] + sh[0]
            sy = feet[1] + shoulder[1] + sh[1]
            op = bf[..., 3] > 0
            ay, ax = np.nonzero(af[..., 3] > 0)
            yy, xx = (ay - cell // 2 + int(round(sy))), (ax - cell // 2 + int(round(sx)))
            ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
            # raiz: la mitad del hombro que queda detras del pivote (respecto a la direccion del brazo)
            dvec = np.array([np.cos(np.radians(ang)), -np.sin(np.radians(ang))])
            root_out = 0
            for y_, x_, ya, xa in zip(yy[ok], xx[ok], ay[ok], ax[ok]):
                v = np.array([xa + 0.5 - cell // 2, ya + 0.5 - cell // 2])
                if np.hypot(*v) <= SHOULDER_R + 1 and v @ dvec <= 0 and not op[y_, x_]:
                    root_out += 1
            op = op.copy()
            op[yy[ok], xx[ok]] = True
            d = np.array([np.cos(np.radians(ang)), -np.sin(np.radians(ang))])
            nrm = np.array([-d[1], d[0]])
            n = 0
            for t in np.arange(-1, 4.01, 0.5):  # la union: de detras del hombro a media manga
                for k in (-2, -1, 0, 1, 2):
                    px, py = np.array([sx, sy]) + d * t + nrm * k
                    if 0 <= int(py) < H and 0 <= int(px) < W and not op[int(py), int(px)]:
                        if DEBUG_GAPS: print("  hueco", fi, ang, round(t, 1), k)
                        n += 1
            if n or root_out:
                bad.append((fi, ang, n, root_out))
    return bad


# ------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-gif", action="store_true")
    args = ap.parse_args()
    spec = json.loads((ROOT / "tools/artgen/pixel/halbert_rig.json").read_text())
    x0, y0, w, h = spec["reference_cell"]
    ref = Image.open(ROOT / spec["reference"]).convert("RGBA").crop((x0, y0, x0 + w, y0 + h))
    eyes_img, cracks_img = soul_layers(np.array(ref))
    aim_rig = C.Rig(ref, spec, {"eyes": eyes_img, "cracks": cracks_img})
    cane_rig = CaneRig(ref, spec, {"eyes": eyes_img, "cracks": cracks_img})
    rig = aim_rig
    native = ROOT / "art/pixel/halbert"
    assets = ROOT / "assets/characters/halbert"
    (native / "gif").mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)
    only = set(args.only.split(",")) if args.only else None
    W, H = rig.out
    results = {}
    metrics = {}
    shifts = {}
    tips = {}
    for name, fn, n, loop, fps, with_arm in ANIMS:
        if only and name not in only:
            continue
        poses = fn(n)
        cane = name.endswith("_baston")
        rig = cane_rig if cane else aim_rig
        hide = () if with_arm else ("staff_arm",)
        frames, eyes, cracks = [], [], []
        for p in poses:
            f = pale_eyes(C.post(rig.render(p, hide=hide), rig))
            body = f[..., 3] > 0
            e = rig.render(p, layer="eyes", hide=hide)
            c = rig.render(p, layer="cracks", hide=hide)
            e[~body] = 0
            c[~body] = 0
            frames.append(f)
            eyes.append(e)
            cracks.append(c)
        results[name] = (frames, eyes, cracks, loop, fps, with_arm)
        if not with_arm:
            # el hombro sigue al cuerpo: desplazamiento por fotograma respecto a la pose de referencia
            piv = np.array(spec["parts"][0]["pivot"] + [1.0])
            rest = rig.world("staff_arm", {}) @ piv
            shifts[name] = [[round(float(v) * UP, 1) for v in ((rig.world("staff_arm", p) @ piv) - rest)[:2]]
                            for p in poses]
        else:
            # nudo del baculo por fotograma, respecto a los pies (unidades de mundo)
            org = np.array([spec["feet"][0] + rig.off[0], spec["feet"][1] + 1 + rig.off[1]])
            piece = "staff" if cane else "staff_arm"
            tips[name] = [[round(float(v) * UP, 1) for v in (rig.world(piece, p) @ np.array([*STAFF_KNOB, 1.0]))[:2] - org]
                          for p in poses]
        metrics[name] = C.metrics(frames, C.post(rig.render({"_baston": {}}, hide=hide), rig))
    rig = aim_rig
    # muerte: la del sprite original (6) + 2 de reposo, en la celda de salida con los pies alineados
    if not only or "death" in only:
        old = Image.open(ROOT / "old/wizrless_2d/assets/sprites/player/death_main.png").convert("RGBA")
        dfr = []
        for i in range(6):
            cellim = np.zeros((H, W, 4), np.uint8)
            cellim[rig.off[1]:rig.off[1] + 64, rig.off[0]:rig.off[0] + 64] = np.array(old.crop((i * 64, 0, i * 64 + 64, 64)))
            dfr.append(pale_eyes(cellim))
        dfr += [dfr[-1].copy(), dfr[-1].copy()]
        z = [np.zeros_like(f) for f in dfr]
        results["death"] = (dfr, z, z, False, 8, True)
        metrics["death"] = C.metrics(dfr, dfr[0])
    for vname, base, mode in VARIANTS:
        if vname in results or base not in results:
            if vname == base and base in results:
                fr, e, c, loop, fps, wa = results[base]
                results[base] = ([recolor(f, mode) for f in fr], e, c, loop, fps, wa)
            continue
        fr, e, c, loop, fps, wa = results[base]
        results[vname] = ([recolor(f, mode) for f in fr], e, c, loop, fps, wa)
        tips[vname] = tips[base]
    # hojas
    order = [a[0] for a in ANIMS] + ["death", "dash_frost", "dash_shadow"]
    order = [o for o in order if o in results]
    meta = {"name": "halbert", "faces": "right", "pixel": UP, "cell": [W * UP, H * UP], "frames": {}, "anims": {},
            "loop": {}, "fps": {}, "arm_layer": [], "soul": {},
            "pivot": [(spec["feet"][0] + rig.off[0]) * UP, (spec["feet"][1] + 1 + rig.off[1]) * UP]}
    meta["godot_offset"] = [W * UP / 2 - meta["pivot"][0], H * UP / 2 - meta["pivot"][1]]
    for name in order:
        fr, e, c, loop, fps, wa = results[name]
        im = C.strip(fr)
        im.save(native / f"halbert_{name}.png")
        C.upx(im, UP).save(assets / f"halbert_{name}.png")
        meta["frames"][name] = len(fr)
        meta["anims"][name] = f"halbert_{name}.png"
        meta["loop"][name] = loop
        meta["fps"][name] = fps
        if not wa:
            meta["arm_layer"].append(name)
        if any(x.any() for x in e) or any(x.any() for x in c):
            for lname, lf in (("eyes", e), ("cracks", c)):
                li = C.strip(lf)
                C.upx(li, UP).save(assets / f"halbert_{name}_{lname}.png")
            meta["soul"][name] = [f"halbert_{name}_eyes.png", f"halbert_{name}_cracks.png"]
        if not args.no_gif:
            C.gif(fr, native / "gif" / f"{name}.gif", fps)
    # brazo
    angles = [-90, -75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90]
    arm, length = arm_sheet(np.array(ref), angles)
    im = C.strip(arm)
    im.save(native / "halbert_arm.png")
    C.upx(im, UP).save(assets / "halbert_arm.png")
    sh = spec["parts"][0]["pivot"]  # hombro = pivote del brazo del baculo, metido en el cuerpo
    sh = [sh[0] + ARM_INSET[0], sh[1] + ARM_INSET[1]]
    feet = (spec["feet"][0] + rig.off[0], spec["feet"][1] + 1 + rig.off[1])
    shoulder_rel = (sh[0] + rig.off[0] - feet[0], sh[1] + rig.off[1] - feet[1])
    gaps = {}
    for name in shifts:
        fr = results[name][0]
        # mirando a la izquierda Godot voltea cuerpo y brazo juntos: la union es la misma en espejo
        bad = arm_gap_check(fr, [[v[0] / UP, v[1] / UP] for v in shifts[name]], arm, angles, feet, shoulder_rel)
        if bad:
            gaps[name] = bad
    print("hueco hombro-manga / raiz fuera del cuerpo:", gaps if gaps else "ninguno")
    arm_gaps = {k: [list(map(float, b)) for b in v] for k, v in gaps.items()}
    meta["arm"] = {"file": "halbert_arm.png", "angles": angles, "cell": [ARM_CELL * UP, ARM_CELL * UP],
                   "shoulder": [(sh[0] + rig.off[0]) * UP - meta["pivot"][0], (sh[1] + rig.off[1]) * UP - meta["pivot"][1]],
                   "length": length * UP, "shoulder_shift": shifts}
    meta["staff_tip"] = tips   # donde esta el nudo en las anims que llevan el baculo dibujado
    (assets / "halbert_side.json").write_text(json.dumps(meta, indent=1))
    C.write_tres(assets / "halbert.tres", "res://assets/characters/halbert",
                 [(n_, meta["frames"][n_], meta["loop"][n_]) for n_ in order], (W * UP, H * UP), meta["fps"])
    # capas del alma como SpriteFrames aparte (mismos nombres de animacion)
    soul = [(f"{n_}_{l}", meta["frames"][n_], meta["loop"][n_]) for n_ in meta["soul"] for l in ("eyes", "cracks")]
    C.write_tres(assets / "halbert_soul.tres", "res://assets/characters/halbert", soul, (W * UP, H * UP),
                 {f"{n_}_{l}": meta["fps"][n_] for n_ in meta["soul"] for l in ("eyes", "cracks")})
    # hoja de contacto (con el brazo en su angulo 0 sobre las que lo usan) y metricas
    rows = []
    a0 = arm[angles.index(0)]
    for name in order:
        fr = results[name][0]
        if name in meta["arm_layer"]:
            comp = []
            for f in fr:
                g = f.copy()
                sx, sy = sh[0] + rig.off[0] - 40, sh[1] + rig.off[1] - 40
                src = Image.fromarray(g)
                src.alpha_composite(Image.fromarray(a0), (sx, sy)) if sx >= 0 and sy >= 0 else None
                comp.append(np.array(src))
            fr = comp
        rows.append((name, fr))
    rows.append(("arm (angulos)", arm))
    C.contact_sheet(rows, native / "contact_sheet.png")
    (native / "metrics.json").write_text(json.dumps(dict(metrics, _arm_gaps=arm_gaps), indent=1))
    flagged = {k: [i for i, m in enumerate(v) if m["iou_prev"] < 0.6 or m["color_dist"] > 0.35] for k, v in metrics.items()}
    print("ok", len(order), "animaciones;", "revisar:", {k: v for k, v in flagged.items() if v})


if __name__ == "__main__":
    main()
