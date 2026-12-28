"""Animaciones de Devium para el combate lateral.

  python tools/artgen/pixel/devium_anims.py

Su sprite original del 2D (old/wizrless_2d/assets/sprites/bosses/boss_devium.png, celdas de 64x64 mirando a la
derecha) se usa tal cual, sin redibujar: de esa hoja salen quieto (fila 5), sentado (fila 2), sentado hablando
(fila 1), flotar / deslizarse (fila 3), lanzar (fila 6) e invocar (fila 4). Lo que la hoja no trae se hace por
piezas con cutout.py desde su fotograma quieto: levantarse, carga (inclinado hacia delante con el baston en
ristre), aturdido, arrodillado y golpe.
Salida: assets/characters/devium/ (x4 + devium_side.json, celda 80x64 con los pies en (40, 62)) y
art/pixel/devium/ (nativas, gif y hoja de contacto).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import cutout as C

ROOT = Path(__file__).resolve().parents[3]
SHEET = ROOT / "old" / "wizrless_2d" / "assets" / "sprites" / "bosses" / "boss_devium.png"
NAT = ROOT / "art" / "pixel" / "devium"
OUT = ROOT / "assets" / "characters" / "devium"
UP = 4
CW, CH = 80, 64               # celda de salida: 8 px de margen a cada lado para la carga
OFF = (CW - 64) // 2
FEET = (32, 62)               # pies en la celda original (fila 62 = primera vacia bajo el habito)
OL = (22, 3, 19)

# filas de la hoja original (las del devium.tscn del 2D) -> animacion
ROWS = {"idle": (5, 4), "sit": (2, 4), "sit_talk": (1, 4), "float": (3, 4), "cast": (6, 7), "summon": (4, 4)}

RIG = {
    "cell": [64, 64], "out_cell": [CW, CH], "feet": list(FEET), "outline": list(OL),
    "parts": [
        {"name": "staff", "parent": "torso", "pivot": [50, 36], "z": 6,
         "poly": [[45, 12], [62, 12], [62, 61], [45, 61], [45, 44], [43, 32]]},
        {"name": "head", "parent": "torso", "pivot": [33, 28], "z": 5, "rect": [10, 3, 46, 27]},
        {"name": "torso", "parent": None, "pivot": [33, 44], "z": 4, "rect": [10, 28, 46, 43]},
        {"name": "skirt", "parent": None, "pivot": [33, 44], "z": 3, "rect": [8, 44, 46, 62],
         "warp": {"y0": 44, "cx": 33, "hw": 13, "len": 18}},
    ],
}


def sheet_frames(row, n):
    sh = Image.open(SHEET).convert("RGBA")
    out = []
    for i in range(n):
        a = np.zeros((CH, CW, 4), np.uint8)
        a[:, OFF:OFF + 64] = np.asarray(sh.crop((i * 64, row * 64, i * 64 + 64, row * 64 + 64)))
        out.append(a)
    return out


def anims():
    A = {}
    # levantarse: de sentado (fila 2) a de pie, estirando el cuerpo desde los pies
    A["rise"] = [None] + [{"_root": {"sy": sy, "dy": dy}, "skirt": {"tuck": t}, "head": {"rot": h}}
                          for sy, dy, t, h in [(0.8, 0, 0.3, 4), (0.9, -1, 0.12, 2), (1.0, -1, 0.0, 0)]]
    # carga: inclinado hacia delante, el baston en ristre y el habito barrido hacia atras
    A["charge"] = [{"_root": {"rot": 22 + w, "dy": 1}, "staff": {"rot": 62 + w * 2, "dx": 2},
                    "head": {"rot": 6}, "skirt": {"shear": -5 - w, "flare": 1.2}}
                   for w in (0, 2, 0, -2)]
    # aturdido: se tambalea, la cabeza cae y el baston cuelga
    A["stunned"] = [{"_root": {"rot": r, "dx": dx}, "head": {"rot": h}, "staff": {"rot": s}, "skirt": {"shear": sh}}
                    for r, dx, h, s, sh in [(-7, -1, -10, 10, 2), (-3, 0, -14, 14, 1), (4, 1, -9, 12, -2),
                                            (0, 0, -6, 9, 0)]]
    # arrodillado: habito recogido, cuerpo hacia delante y la cabeza gacha, apoyado en el baston
    A["kneel"] = [{"skirt": {"tuck": 0.42, "flare": 2.0}, "torso": {"rot": 10, "dy": 8 + b},
                   "head": {"rot": 16 + b}, "staff": {"rot": -14, "dy": -2}}
                  for b in (0, 0, 1, 1)]
    A["hit"] = [{"_root": {"rot": -7, "dx": -2}, "head": {"rot": -8}, "staff": {"rot": -6}},
                {"_root": {"rot": -3, "dx": -1}, "head": {"rot": -4}}]
    return A


def main():
    NAT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    frames_of = {an: sheet_frames(r, n) for an, (r, n) in ROWS.items()}
    ref = Image.fromarray(frames_of["idle"][0][:, OFF:OFF + 64])
    rig = C.Rig(ref, RIG)
    rig.palette = sorted(set(rig.palette) | {OL})
    for an, poses in anims().items():
        fr = []
        for p in poses:
            fr.append(frames_of["sit"][0].copy() if p is None else C.post(rig.render(p), rig))
        frames_of[an] = fr
    out = {"name": "devium", "faces": "right", "pixel": UP, "cell": [CW * UP, CH * UP], "frames": {}, "anims": {}}
    sheets = []
    for an, frames in frames_of.items():
        im = C.strip(frames)
        im.save(NAT / f"devium_{an}.png")
        C.upx(im, UP).save(OUT / f"devium_{an}.png")
        out["frames"][an] = len(frames)
        out["anims"][an] = f"devium_{an}.png"
        sheets.append((an, frames))
        C.gif(frames, NAT / f"devium_{an}.gif", 7)
    C.contact_sheet(sheets, NAT / "contact_sheet.png", k=4)
    fx, fy = FEET[0] + OFF, FEET[1]
    out["pivot"] = [fx * UP, fy * UP]
    out["godot_offset"] = [(CW // 2 - fx) * UP, (CH // 2 - fy) * UP]
    out["height"] = (FEET[1] - 5) * UP
    # punta del baston (mundo, desde los pies, mirando a la derecha): quieto y al lanzar
    out["cast_tip"] = [(55 - FEET[0]) * UP, (14 - FEET[1]) * UP]
    (OUT / "devium_side.json").write_text(json.dumps(out, indent=1))
    print("ok devium", out["frames"])


if __name__ == "__main__":
    main()
