"""Novicio de la Escuela, propio (no sale de los pixeles de Halbert): un alumno joven, mas bajo, sin capucha (cara
y pelo a la vista), habito corto gris azulado con cinturon de cuerda y ribete rojo de la Orden, piernas y botas
visibles y una varita corta con punta de cristal de Sal en lugar de baculo.

1. Dibuja la referencia a mano en codigo (celda 64 x 64, pies en (31, 63), mirando a la derecha), con contorno de
   1 px como Halbert y Devium.
2. La anima por piezas con cutout.py (cabeza, torso, brazos, falda del habito y piernas): quieto, andar, aviso y
   lanzamiento (la chispa sale de la punta de la varita), golpe y muerte.
3. Guarda las hojas x4 en assets/characters/novicio/ con novicio_side.json (formato de SideFrames) y la nativa,
   la hoja de contacto y los gif en art/pixel/novicio/.

Uso: python tools/artgen/pixel/novice_anims.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import cutout as C

ROOT = Path(__file__).resolve().parents[3]
NAT = ROOT / "art" / "pixel" / "novicio"
OUT = ROOT / "assets" / "characters" / "novicio"
UP = 4

OL = (22, 3, 19)                                                     # contorno (el de Halbert)
HAB = [(56, 64, 82), (86, 98, 120), (124, 138, 160), (166, 180, 200)]  # habito gris azulado frio
TRIM = [(122, 31, 31), (168, 52, 42)]                                # ribete rojo de la Orden
ROPE = [(125, 106, 80), (160, 142, 112)]                             # cinturon de cuerda
SKIN = [(138, 86, 68), (207, 134, 115), (250, 190, 162)]
HAIR = [(46, 26, 22), (82, 48, 34), (118, 74, 46)]
BOOT = [(38, 24, 22), (66, 42, 32)]
WAND = [(74, 38, 21), (140, 86, 50)]
ICE = [(39, 137, 205), (66, 191, 232), (224, 222, 211)]              # cian de la Sal
EYE = (30, 16, 20)


class Pix:
    def __init__(self, w=64, h=64):
        self.a = np.zeros((h, w, 4), np.uint8)

    def p(self, x, y, c):
        if 0 <= x < self.a.shape[1] and 0 <= y < self.a.shape[0]:
            self.a[y, x] = list(c) + [255]

    def rect(self, x0, y0, x1, y1, c):            # incluye x1, y1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)

    def row(self, y, x0, x1, c):
        self.rect(x0, y, x1, y, c)


def reference():
    d = Pix()
    # pierna de atras y bota (mas oscura)
    d.rect(28, 53, 30, 59, HAB[0])
    d.rect(27, 60, 31, 61, BOOT[0]); d.row(62, 26, 31, BOOT[0])
    # pierna de delante y bota
    d.rect(32, 53, 34, 59, HAB[1])
    d.rect(32, 60, 36, 61, BOOT[1]); d.row(62, 32, 37, BOOT[0]); d.p(36, 60, BOOT[0])
    # falda del habito: trapecio de y 41 a 53, ribete rojo abajo
    for y in range(41, 54):
        t = (y - 41) / 12
        x0 = int(round(26 - 2.0 * t))
        x1 = int(round(37 + 2.0 * t))
        d.row(y, x0, x1, HAB[2])
        d.p(x0, y, HAB[1])
        d.p(x0 + 1, y, HAB[1])
        if (y - 41) % 4 == 2:
            d.p(31, y, HAB[1])                     # pliegue
        d.p(x1, y, HAB[3] if y < 50 else HAB[2])
    d.row(52, 24, 39, TRIM[0]); d.row(53, 24, 39, TRIM[0]); d.row(52, 30, 36, TRIM[1])
    # brazo de atras (detras del torso)
    d.rect(25, 32, 27, 40, HAB[0]); d.rect(25, 41, 27, 42, SKIN[0])
    # torso
    d.rect(27, 31, 37, 40, HAB[2])
    d.rect(27, 31, 28, 40, HAB[1])
    d.rect(36, 32, 37, 39, HAB[3])
    d.row(31, 29, 36, TRIM[0])                     # ribete del cuello
    d.p(33, 33, TRIM[0]); d.p(33, 34, TRIM[0]); d.p(33, 35, TRIM[0])   # abertura del pecho
    # capucha bajada sobre los hombros
    d.rect(25, 28, 31, 32, HAB[1]); d.row(28, 26, 30, HAB[2]); d.rect(24, 29, 25, 31, HAB[0])
    d.row(32, 25, 30, HAB[0])
    # cinturon de cuerda con nudo y cabo que cuelga
    d.row(41, 26, 38, ROPE[0]); d.row(40, 27, 37, ROPE[1])
    d.p(38, 41, ROPE[1]); d.rect(38, 42, 38, 46, ROPE[0]); d.p(38, 47, ROPE[1]); d.p(39, 42, ROPE[0])
    # cuello
    d.rect(32, 28, 34, 30, SKIN[0])
    # cabeza: cara a la derecha, pelo corto castano por arriba y detras
    d.rect(30, 18, 38, 27, SKIN[1])
    d.rect(35, 19, 39, 26, SKIN[2])
    d.row(27, 32, 37, SKIN[0])
    d.p(39, 23, SKIN[1]); d.p(40, 23, SKIN[1]); d.p(40, 24, SKIN[0])   # nariz
    d.rect(29, 16, 37, 18, HAIR[1]); d.row(15, 30, 36, HAIR[1])
    d.rect(28, 17, 31, 25, HAIR[1]); d.rect(28, 19, 29, 26, HAIR[0])
    d.row(16, 31, 35, HAIR[2]); d.p(37, 18, HAIR[1]); d.p(38, 18, HAIR[1]); d.p(38, 19, HAIR[0])  # flequillo
    d.p(36, 19, HAIR[1])
    d.rect(32, 22, 33, 24, SKIN[0]); d.p(32, 22, SKIN[1])             # oreja
    d.p(37, 22, EYE); d.p(37, 23, EYE); d.p(36, 21, HAIR[0]); d.p(37, 21, HAIR[0])  # ojo y ceja
    d.p(38, 26, SKIN[0]); d.p(37, 26, SKIN[0])                         # boca
    # brazo de delante (manga), mano y varita hacia delante y algo abajo
    d.rect(32, 32, 35, 39, HAB[3]); d.rect(32, 32, 32, 39, HAB[2]); d.row(39, 32, 35, TRIM[0]); d.row(40, 32, 35, TRIM[0])
    d.rect(33, 41, 35, 42, SKIN[1]); d.p(35, 41, SKIN[2])
    for i in range(7):                                                 # varita
        d.p(36 + i, 42 - i // 3, WAND[1] if i % 2 else WAND[0])
    d.p(43, 39, ICE[1]); d.p(43, 38, ICE[2]); d.p(44, 39, ICE[0]); d.p(42, 39, ICE[0])
    a = shorten(d.a)
    # contorno de 1 px
    op = a[..., 3] > 0
    need = np.zeros_like(op)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        need |= C._shift(op, dx, dy)
    a[need & ~op] = list(OL) + [255]
    return Image.fromarray(a)


CUT_ROWS = [46, 55, 56, 57]   # filas que se quitan (una del habito, tres de las piernas): 4 px mas bajo que Halbert


def shorten(a):
    """quita CUT_ROWS y rellena por arriba: los pies siguen en la fila 63"""
    b = np.delete(a, CUT_ROWS, axis=0)
    return np.concatenate([np.zeros((len(CUT_ROWS),) + a.shape[1:], a.dtype), b], 0)


def ry(y):
    """fila de la referencia dibujada -> fila tras shorten"""
    return y + sum(1 for r in CUT_ROWS if r > y) if y not in CUT_ROWS else ry(y - 1)


def _remap(spec):
    for prt in spec["parts"]:
        prt["pivot"] = [prt["pivot"][0], ry(prt["pivot"][1])]
        if "rect" in prt:
            x0, y0, x1, y1 = prt["rect"]
            prt["rect"] = [x0, ry(y0), x1, ry(y1)]
        if "poly" in prt:
            prt["poly"] = [[x, ry(y)] for x, y in prt["poly"]]
        if "warp" in prt:
            w = prt["warp"]
            y0 = ry(w["y0"])
            prt["warp"] = {**w, "y0": y0, "len": ry(w["y0"] + w["len"]) - y0}
    return spec


RIG = {
    "cell": [64, 64], "out_cell": [72, 64], "feet": [31, 63], "outline": list(OL),
    "parts": [
        {"name": "arm", "parent": "torso", "pivot": [33, 33], "z": 6, "poly": [[31, 31], [37, 31], [37, 38], [46, 34], [46, 44], [31, 44]]},
        {"name": "head", "parent": "torso", "pivot": [33, 29], "z": 5, "rect": [26, 13, 42, 30]},
        {"name": "back_arm", "parent": "torso", "pivot": [26, 33], "z": 1, "rect": [23, 32, 27, 44]},
        {"name": "torso", "parent": None, "pivot": [32, 41], "z": 4, "rect": [23, 27, 40, 41]},
        {"name": "skirt", "parent": None, "pivot": [32, 42], "z": 3, "rect": [22, 42, 41, 53],
         "warp": {"y0": 42, "cx": 31, "hw": 7, "len": 11}},
        {"name": "front_leg", "parent": None, "pivot": [33, 53], "z": 2, "rect": [31, 54, 38, 63]},
        {"name": "back_leg", "parent": None, "pivot": [29, 53], "z": 0, "rect": [25, 54, 31, 63]},
    ],
}
RIG = _remap(RIG)
TIP = (44, ry(38))      # punta de la varita en la referencia (pies en 31, 63)


def anims():
    A = {}
    A["idle"] = [{"_root": {"dy": dy}, "arm": {"rot": r}, "skirt": {"flare": f}} for dy, r, f in
                 [(0, 0, 0), (0, -2, 0.3), (1, -3, 0.5), (1, -2, 0.5), (0, 0, 0.3), (0, 1, 0)]]
    run = []
    for i in range(8):
        s = np.sin(i / 8 * 2 * np.pi)
        c = np.cos(i / 8 * 2 * np.pi)
        run.append({"_root": {"dy": -1 if abs(c) > 0.7 else 0},
                    "front_leg": {"rot": -28 * s}, "back_leg": {"rot": 28 * s},
                    "skirt": {"shear": -2.5 * s, "flare": 0.8},
                    "torso": {"rot": 4}, "arm": {"rot": 12 * s - 4}, "back_arm": {"rot": -16 * s}})
    A["run"] = run
    # aviso (0-3: alza la varita, brilla) y lanzamiento (4-6)
    A["attack"] = [
        {"arm": {"rot": -20}, "torso": {"rot": -3}},
        {"arm": {"rot": -50}, "torso": {"rot": -5}, "back_arm": {"rot": 10}},
        {"arm": {"rot": -78}, "torso": {"rot": -6}, "back_arm": {"rot": 16}, "skirt": {"shear": 1}},
        {"arm": {"rot": -84}, "torso": {"rot": -7}, "back_arm": {"rot": 18}, "skirt": {"shear": 1}},
        {"arm": {"rot": -48}, "torso": {"rot": 6}, "_root": {"dx": 1}, "front_leg": {"rot": -10}, "skirt": {"shear": -2}},
        {"arm": {"rot": -24}, "torso": {"rot": 5}, "_root": {"dx": 1}, "front_leg": {"rot": -8}, "skirt": {"shear": -1}},
        {"arm": {"rot": -10}, "torso": {"rot": 2}},
    ]
    A["hit"] = [
        {"torso": {"rot": -12}, "head": {"rot": -10}, "_root": {"dx": -2}, "arm": {"rot": 25}, "back_arm": {"rot": 20},
         "skirt": {"shear": 2}},
        {"torso": {"rot": -6}, "head": {"rot": -4}, "_root": {"dx": -1}, "arm": {"rot": 10}, "skirt": {"shear": 1}},
    ]
    A["death"] = [
        {"torso": {"rot": -10}, "head": {"rot": -12}, "_root": {"dx": -2}, "arm": {"rot": 30}},
        {"torso": {"rot": 10}, "head": {"rot": 14}, "arm": {"rot": 50}, "_root": {"dy": 3},
         "front_leg": {"rot": -30}, "back_leg": {"rot": 25}, "skirt": {"tuck": 0.3}},
        {"torso": {"rot": 22}, "head": {"rot": 20}, "arm": {"rot": 70}, "_root": {"dy": 7},
         "front_leg": {"rot": -60, "dy": -4}, "back_leg": {"rot": 45, "dy": -4}, "skirt": {"tuck": 0.5}},
        {"_root": {"dy": 9}, "torso": {"rot": 34}, "head": {"rot": 22}, "arm": {"rot": 70}, "back_arm": {"rot": 40},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.6}},
        {"_root": {"dy": 11}, "torso": {"rot": 52}, "head": {"rot": 30}, "arm": {"rot": 40}, "back_arm": {"rot": 50},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.7}},
        {"_root": {"dy": 12}, "torso": {"rot": 62}, "head": {"rot": 36}, "arm": {"rot": 20}, "back_arm": {"rot": 55},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.75}},
    ]
    return A


def main():
    NAT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ref = reference()
    ref.save(NAT / "novicio_ref.png")
    rig = C.Rig(ref, RIG)
    rig.palette = sorted(set(rig.palette) | {OL})
    A = anims()
    out = {"name": "novicio", "faces": "right", "pixel": UP, "cell": [72 * UP, 64 * UP], "frames": {}, "anims": {}}
    sheets = []
    for an, poses in A.items():
        frames = [C.post(rig.render(p), rig) for p in poses]
        if an == "attack":
            # brillo de Sal en la punta durante el aviso (fotogramas 1-3) y destello al lanzar (4)
            for fi, r in ((1, 1), (2, 1), (3, 2), (4, 2)):
                tip = _tip(poses[fi], rig)
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if abs(dx) + abs(dy) <= r:
                            x, y = tip[0] + dx, tip[1] + dy
                            if 0 <= x < 72 and 0 <= y < 64:
                                frames[fi][y, x] = list(ICE[2] if (dx, dy) == (0, 0) else ICE[1]) + [255]
        im = C.strip(frames)
        im.save(NAT / f"novicio_{an}.png")
        C.upx(im, UP).save(OUT / f"novicio_{an}.png")
        out["frames"][an] = len(frames)
        out["anims"][an] = f"novicio_{an}.png"
        sheets.append((an, frames))
        C.gif(frames, NAT / f"novicio_{an}.gif", 8)
    C.contact_sheet(sheets, NAT / "contact_sheet.png", k=4)
    feet = (31 + rig.off[0], 63 + rig.off[1])
    out["pivot"] = [feet[0] * UP, (feet[1] + 1) * UP]
    out["godot_offset"] = [(36 - feet[0] - 0.5) * UP, (32 - feet[1] - 1) * UP]
    tip = _tip(A["attack"][4], rig)
    out["cast_tip"] = [(tip[0] - feet[0] - 0.5) * UP, (tip[1] - feet[1] - 1) * UP]   # desde los pies, mirando a la derecha
    out["height"] = (64 - ry(13)) * UP
    (OUT / "novicio_side.json").write_text(json.dumps(out, indent=1))
    print("ok novicio", {k: v for k, v in out["frames"].items()}, "punta", out["cast_tip"])


def _tip(pose, rig):
    M = rig.world("arm", pose)
    v = M @ np.array([TIP[0] + 0.5, TIP[1] + 0.5, 1.0])
    return int(v[0]), int(v[1])


if __name__ == "__main__":
    main()
