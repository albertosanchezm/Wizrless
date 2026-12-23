"""Animaciones del novicio C (encapuchado de la Orden) por piezas con cutout.py.

  python tools/artgen/pixel/novice_c_anims.py

Referencia: art/pixel/novice/encapuchados/novicio_C2.png (novice_c.py), colocada en una celda de 64x64 con los
pies en (31, 63) mirando a la derecha. Piezas: capucha, torso (esclavina y pecho), brazo delantero con el baston,
falda del habito (con deformacion de tela) y las dos botas. La capucha es una pieza rigida: mide 16x22 px en todos
los fotogramas.
Animaciones: quieto 6, andar 8, aviso y lanzamiento 7 (el cristal brilla en el aviso y la chispa sale de el en el
fotograma 4), golpe 2 y muerte 6.
Salida: assets/characters/novicio_c/ (x4 + novicio_c_side.json) y art/pixel/novicio_c/ (nativas, gif, hoja).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import cutout as C

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "art" / "pixel" / "novice" / "encapuchados" / "novicio_C2.png"
NAT = ROOT / "art" / "pixel" / "novicio_c"
OUT = ROOT / "assets" / "characters" / "novicio_c"
UP = 4
OL = (22, 3, 19)
SAL = [(52, 140, 170), (120, 214, 236), (214, 248, 252)]
TOP = 13                      # fila de la cima de la capucha en la celda (alto 51, pies en 63)


def reference():
    im = Image.open(SRC).convert("RGBA")
    a = np.asarray(im)
    xs = np.nonzero(a[-3:, :, 3])[1]
    ox = 31 - (xs.min() + xs.max()) // 2
    cell = Image.new("RGBA", (64, 64))
    cell.alpha_composite(im, (ox, TOP))
    return cell


RIG = {
    "cell": [64, 64], "out_cell": [72, 64], "feet": [31, 63], "outline": list(OL),
    "parts": [
        {"name": "arm", "parent": "torso", "pivot": [40, 41], "z": 6,
         "poly": [[37, 40], [44, 40], [52, 44], [52, 55], [37, 55]]},
        {"name": "head", "parent": "torso", "pivot": [30, 29], "z": 5, "rect": [16, 11, 43, 29]},
        {"name": "torso", "parent": None, "pivot": [30, 44], "z": 4, "rect": [15, 29, 43, 43]},
        {"name": "skirt", "parent": None, "pivot": [30, 44], "z": 3, "rect": [14, 44, 43, 58],
         "warp": {"y0": 44, "cx": 30, "hw": 12, "len": 14}},
        {"name": "front_leg", "parent": None, "pivot": [35, 58], "z": 2, "rect": [31, 59, 41, 63]},
        {"name": "back_leg", "parent": None, "pivot": [27, 58], "z": 1, "rect": [21, 59, 30, 63]},
    ],
}
TIP = (49, 48)                # cristal del baston en la referencia
EYES = [(33, 22), (33, 23), (37, 22), (37, 23)]   # ojos blancos en la referencia (la limpieza los borraria)
EYE = (236, 244, 240)


def anims():
    A = {}
    A["idle"] = [{"_root": {"dy": dy}, "arm": {"rot": r}, "skirt": {"flare": f}, "head": {"rot": h}}
                 for dy, r, f, h in [(0, 0, 0, 0), (0, -2, 0.3, 0), (1, -3, 0.5, 1), (1, -2, 0.6, 1),
                                     (0, 0, 0.3, 0), (0, 1, 0, 0)]]
    run = []
    for i in range(8):
        s = np.sin(i / 8 * 2 * np.pi)
        c = np.cos(i / 8 * 2 * np.pi)
        run.append({"_root": {"dy": -1 if abs(c) > 0.7 else 0},
                    "front_leg": {"rot": -24 * s, "dx": int(round(2 * s))},
                    "back_leg": {"rot": 24 * s, "dx": int(round(-2 * s))},
                    "skirt": {"shear": -2.5 * s, "flare": 0.8},
                    "torso": {"rot": 3}, "head": {"rot": -1}, "arm": {"rot": 8 * s - 3}})
    A["run"] = run
    # aviso (0-3: alza el baston, el cristal brilla) y lanzamiento (4-6)
    A["attack"] = [
        {"arm": {"rot": -15}, "torso": {"rot": -2}},
        {"arm": {"rot": -35}, "torso": {"rot": -4}, "skirt": {"flare": 0.3}},
        {"arm": {"rot": -55}, "torso": {"rot": -5}, "head": {"rot": -2}, "skirt": {"shear": 1}},
        {"arm": {"rot": -60}, "torso": {"rot": -6}, "head": {"rot": -3}, "skirt": {"shear": 1}},
        {"arm": {"rot": -30}, "torso": {"rot": 5}, "head": {"rot": 2}, "_root": {"dx": 1},
         "front_leg": {"rot": -8}, "skirt": {"shear": -2}},
        {"arm": {"rot": -18}, "torso": {"rot": 4}, "_root": {"dx": 1}, "skirt": {"shear": -1}},
        {"arm": {"rot": -6}, "torso": {"rot": 1}},
    ]
    A["hit"] = [
        {"torso": {"rot": -10}, "head": {"rot": -8}, "_root": {"dx": -2}, "arm": {"rot": 20}, "skirt": {"shear": 2}},
        {"torso": {"rot": -5}, "head": {"rot": -3}, "_root": {"dx": -1}, "arm": {"rot": 8}, "skirt": {"shear": 1}},
    ]
    A["death"] = [
        {"torso": {"rot": -10}, "head": {"rot": -10}, "_root": {"dx": -2}, "arm": {"rot": 25}},
        {"torso": {"rot": 8}, "head": {"rot": 10}, "arm": {"rot": 40}, "_root": {"dy": 3},
         "front_leg": {"rot": -20}, "back_leg": {"rot": 18}, "skirt": {"tuck": 0.3}},
        {"torso": {"rot": 18}, "head": {"rot": 18}, "arm": {"rot": 60}, "_root": {"dy": 7},
         "front_leg": {"rot": -40, "dy": -3}, "back_leg": {"rot": 30, "dy": -3}, "skirt": {"tuck": 0.5}},
        {"_root": {"dy": 10}, "torso": {"rot": 30}, "head": {"rot": 24}, "arm": {"rot": 70},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.6}},
        {"_root": {"dy": 13}, "torso": {"rot": 48}, "head": {"rot": 32}, "arm": {"rot": 45},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.7}},
        {"_root": {"dy": 15}, "torso": {"rot": 58}, "head": {"rot": 38}, "arm": {"rot": 25},
         "_hide": ["front_leg", "back_leg"], "skirt": {"tuck": 0.75}},
    ]
    return A


def _tip(pose, rig):
    M = rig.world("arm", pose)
    v = M @ np.array([TIP[0] + 0.5, TIP[1] + 0.5, 1.0])
    return int(v[0]), int(v[1])


def main():
    NAT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ref = reference()
    ref.save(NAT / "novicio_c_ref.png")
    rig = C.Rig(ref, RIG)
    rig.palette = sorted(set(rig.palette) | {OL})
    A = anims()
    out = {"name": "novicio_c", "faces": "right", "pixel": UP, "cell": [72 * UP, 64 * UP], "frames": {}, "anims": {}}
    sheets = []
    for an, poses in A.items():
        frames = [C.post(rig.render(p), rig) for p in poses]
        for f, p in zip(frames, poses):
            if "head" in p.get("_hide", []):
                continue
            M = rig.world("head", p)
            for ex, ey in EYES:
                v = M @ np.array([ex + 0.5, ey + 0.5, 1.0])
                x, y = int(v[0]), int(v[1])
                if 0 <= x < 72 and 0 <= y < 64 and f[y, x, 3]:
                    f[y, x] = list(EYE) + [255]
        if an == "attack":
            # el cristal se carga en el aviso (1-3) y destella al soltar la chispa (4)
            for fi, r in ((1, 1), (2, 1), (3, 2), (4, 2)):
                tip = _tip(poses[fi], rig)
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if abs(dx) + abs(dy) <= r:
                            x, y = tip[0] + dx, tip[1] + dy
                            if 0 <= x < 72 and 0 <= y < 64:
                                frames[fi][y, x] = list(SAL[2] if (dx, dy) == (0, 0) else SAL[1]) + [255]
        im = C.strip(frames)
        im.save(NAT / f"novicio_c_{an}.png")
        C.upx(im, UP).save(OUT / f"novicio_c_{an}.png")
        out["frames"][an] = len(frames)
        out["anims"][an] = f"novicio_c_{an}.png"
        sheets.append((an, frames))
        C.gif(frames, NAT / f"novicio_c_{an}.gif", 8)
    C.contact_sheet(sheets, NAT / "contact_sheet.png", k=4)
    feet = (31 + rig.off[0], 63 + rig.off[1])
    out["pivot"] = [feet[0] * UP, (feet[1] + 1) * UP]
    out["godot_offset"] = [(36 - feet[0] - 0.5) * UP, (32 - feet[1] - 1) * UP]
    tip = _tip(A["attack"][4], rig)
    out["cast_tip"] = [(tip[0] - feet[0] - 0.5) * UP, (tip[1] - feet[1] - 1) * UP]
    out["height"] = (64 - TOP) * UP
    (OUT / "novicio_c_side.json").write_text(json.dumps(out, indent=1))
    print("ok novicio_c", out["frames"], "punta", out["cast_tip"])


if __name__ == "__main__":
    main()
