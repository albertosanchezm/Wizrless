"""Animaciones del guardia G3 por piezas con cutout.py, desde la referencia de Alberto.

  python tools/artgen/pixel/guard_anims.py

Referencia: art/pixel/guardia/guardia_ref.png (72 x 84, pies en (35, 83), mirando a la derecha). Es la fuente
de verdad y este script solo la lee. Piezas: alabarda (hija del brazo), brazo de delante con el puno, capucha
(rigida: 16 px en todos los fotogramas), torso (esclavina y jubon), falda (sobretunica, con tela) y dos piernas.
Animaciones: quieto 6, andar pesado 8, aviso y ataque 7 (alza la alabarda en 0-3, unos 0,8 s, y al bajarla en el
4 sale el tajo de Sal), golpe 2 y muerte por partes 7 (rodillas, alabarda que cae, cuerpo, tela).
Comprobacion automatica: el fotograma 0 de quieto es la referencia pixel a pixel (nativo y x4).
Salida: assets/characters/guardia/ (x4 + guardia_side.json) y art/pixel/guardia/anim/ (nativas, gif, hoja).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import cutout as C

ROOT = Path(__file__).resolve().parents[3]
REF = ROOT / "art" / "pixel" / "guardia" / "guardia_ref.png"     # de Alberto (retocable): solo se lee
NAT = ROOT / "art" / "pixel" / "guardia" / "anim"
OUT = ROOT / "assets" / "characters" / "guardia"
UP = 4
OL = (22, 3, 19)
VOID = (12, 8, 16)
G_EDGE = (24, 34, 32)
EYE = (236, 244, 240)
SAL = [(52, 140, 170), (120, 214, 236), (214, 248, 252)]
CW, CH = 72, 84
FEET = (35, 83)
TOP = 33                          # cima de la capucha (alto 51)
GRIP = (53, 61)                   # puno sobre el asta
BLADE = (55, 26)                  # centro del filo de la alabarda (para el brillo del aviso)
OUT_CELL = (160, 108)

RIG = {
    "cell": [CW, CH], "out_cell": list(OUT_CELL), "feet": list(FEET), "outline": list(OL),
    "parts": [
        {"name": "arm", "parent": "torso", "pivot": [41, 56], "z": 7,
         "poly": [[39, 54], [46, 54], [46, 58], [57, 58], [57, 64], [39, 64]]},
        {"name": "halberd", "parent": "arm", "pivot": list(GRIP), "z": 6,
         "poly": [[46, 0], [66, 0], [66, 84], [50, 84], [50, 32], [46, 32]]},
        {"name": "head", "parent": "torso", "pivot": [34, 49], "z": 5, "rect": [14, 28, 47, 48]},
        {"name": "torso", "parent": None, "pivot": [34, 66], "z": 4, "rect": [12, 49, 49, 65]},
        # piernas enteras (calza azul y bota), antes que la falda para que no se las quede; pivote en la cadera
        {"name": "front_leg", "parent": None, "pivot": [40, 71], "z": 2,
         "poly": [[37, 74], [43, 74], [43, 78], [46, 78], [46, 83], [37, 83]]},
        {"name": "back_leg", "parent": None, "pivot": [26, 72], "z": 1,
         "poly": [[24, 76], [28, 76], [28, 78], [29, 78], [29, 83], [22, 83], [22, 79], [24, 79]]},
        {"name": "skirt", "parent": None, "pivot": [34, 66], "z": 3, "rect": [10, 66, 50, 78],
         "warp": {"y0": 66, "cx": 34, "hw": 14, "len": 12}},
    ],
}


def reference():
    im = Image.open(REF).convert("RGBA")
    if im.size != (CW, CH):
        k = im.width // CW
        im = im.resize((im.width // k, im.height // k), Image.NEAREST)
    a = np.asarray(im).copy()
    if (a[..., 3] == 255).all():
        a[(a[..., :3] == a[0, 0, :3]).all(-1)] = 0
    a[a[..., 3] < 128] = 0
    a[a[..., 3] >= 128, 3] = 255
    return Image.fromarray(a)


def anims():
    A = {}
    A["idle"] = [{"_root": {"dy": dy}, "arm": {"rot": r}, "skirt": {"flare": f}}
                 for dy, r, f in [(0, 0, 0), (0, -1, 0.3), (1, -2, 0.5), (1, -2, 0.5), (0, -1, 0.3), (0, 0, 0)]]
    run = []      # andar pesado: zancada amplia desde la cadera, la falda se recoge y deja ver las calzas,
    for i in range(8):  # el cuerpo baja en la zancada abierta (dy 2) y la alabarda se mece
        s = np.sin(i / 8 * 2 * np.pi)
        c = np.cos(i / 8 * 2 * np.pi)
        run.append({"_root": {"dy": int(round(1.6 * abs(s)))},
                    "front_leg": {"rot": -30 * s, "dy": -1 if s > 0.5 else 0},
                    "back_leg": {"rot": 30 * s, "dy": -1 if s < -0.5 else 0},
                    "skirt": {"shear": -2.5 * s, "flare": 0.9, "tuck": 0.22},
                    "torso": {"rot": 2}, "arm": {"rot": 4 * s - 2}, "halberd": {"rot": -3 * s}})
    A["run"] = run
    # aviso (0-3): alza la alabarda por encima de la capucha, inclinada atras; ataque (4-6): la baja de un tajo
    A["attack"] = [
        {"arm": {"rot": -20}, "halberd": {"rot": 10}, "torso": {"rot": -2}},
        {"arm": {"rot": -55}, "halberd": {"rot": 25}, "torso": {"rot": -4}, "skirt": {"flare": 0.3}},
        {"arm": {"rot": -85}, "halberd": {"rot": 35}, "torso": {"rot": -6}, "skirt": {"shear": 1}},
        {"arm": {"rot": -95}, "halberd": {"rot": 40}, "torso": {"rot": -7}, "skirt": {"shear": 1},
         "_root": {"dx": -1}},
        # tajo: la hoja baja en diagonal y muerde el suelo delante (de ahi nace la media luna), no se queda en
        # horizontal como una estocada
        {"arm": {"rot": 16}, "halberd": {"rot": 84}, "torso": {"rot": 9}, "_root": {"dx": 2},
         "front_leg": {"rot": -14}, "skirt": {"shear": -2}},
        {"arm": {"rot": 20}, "halberd": {"rot": 88}, "torso": {"rot": 8}, "_root": {"dx": 2},
         "front_leg": {"rot": -12}, "skirt": {"shear": -1}},
        {"arm": {"rot": 8}, "halberd": {"rot": 40}, "torso": {"rot": 3}, "_root": {"dx": 1}},
    ]
    A["hit"] = [
        {"torso": {"rot": -8}, "head": {"rot": -6}, "_root": {"dx": -2}, "arm": {"rot": 12}, "skirt": {"shear": 2}},
        {"torso": {"rot": -4}, "head": {"rot": -2}, "_root": {"dx": -1}, "arm": {"rot": 5}, "skirt": {"shear": 1}},
    ]
    # muerte por partes: se le doblan las rodillas, suelta la alabarda (cae hacia delante), se vence el cuerpo
    # y la tela se aplasta en el suelo
    A["death"] = [
        {"torso": {"rot": -6}, "head": {"rot": -5}, "_root": {"dx": -1}, "arm": {"rot": 10}},
        {"_root": {"dy": 3}, "front_leg": {"rot": -25, "dy": -2}, "back_leg": {"rot": 20, "dy": -2},
         "torso": {"rot": 3}, "arm": {"rot": 25}, "halberd": {"rot": 15}, "skirt": {"tuck": 0.2, "flare": 0.4}},
        {"_root": {"dy": 6}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 6}, "head": {"rot": 4},
         "arm": {"rot": 40}, "skirt": {"flare": 1.1, "sy": 0.85}, "_drop": {"rot": 40, "dy": 4, "dx": 2}},
        {"_root": {"dy": 7}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 12}, "head": {"rot": 10},
         "arm": {"rot": 55}, "skirt": {"flare": 1.4, "sy": 0.78}, "_drop": {"rot": 72, "dy": 13, "dx": 4}},
        {"_root": {"dy": 8}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 24}, "head": {"rot": 18},
         "arm": {"rot": 70}, "skirt": {"flare": 1.7, "sy": 0.72}, "_drop": {"rot": 92, "dy": 21, "dx": 6}},
        {"_root": {"dy": 9}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 44}, "head": {"rot": 28},
         "arm": {"rot": 80}, "skirt": {"flare": 2.0, "sy": 0.66}, "_drop": {"rot": 90, "dy": 21, "dx": 6}},
        {"_root": {"dy": 10}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 60}, "head": {"rot": 34},
         "arm": {"rot": 85}, "skirt": {"flare": 2.2, "sy": 0.6}, "_drop": {"rot": 90, "dy": 21, "dx": 6}},
    ]
    return A


EDGE = {OL, VOID, G_EDGE}        # bordes de Alberto (contorno, hueco, borde oscuro del manto): sin contorno extra


def post(a, rig):
    a = C.to_palette(a, rig.palette)
    a = C.clean(a, rig.outline)
    op = a[..., 3] > 0
    key = a[..., :3].astype(np.int32) @ np.array([65536, 256, 1])
    edge = op & np.isin(key, [r * 65536 + g * 256 + b for r, g, b in EDGE])
    body = op & ~edge
    need = np.zeros_like(op)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        need |= C._shift(body, dx, dy)
    need &= ~op
    a[need] = list(OL) + [255]
    return a


PARTS = [p["name"] for p in RIG["parts"]]


def render(rig, pose):
    """como rig.render; con "_drop" la alabarda se suelta: se pinta sola (girada sobre el puno, que ya no sigue
    al brazo) detras del cuerpo"""
    if "_drop" not in pose:
        return rig.render(pose)
    body = rig.render({**pose, "_hide": list(pose.get("_hide", [])) + ["halberd"]})
    hal = rig.render({"halberd": pose["_drop"], "_hide": [n for n in PARTS if n != "halberd"]})
    m = body[..., 3] == 0
    body[m] = hal[m]
    return body


def _pt(rig, part, pose, p):
    v = rig.world(part, pose) @ np.array([p[0] + 0.5, p[1] + 0.5, 1.0])
    return int(v[0]), int(v[1])


def check_identity(rig, ra):
    ox, oy = rig.off
    nat = np.asarray(Image.open(NAT / "guardia_idle.png").convert("RGBA"))[oy:oy + CH, ox:ox + CW]
    big = Image.open(OUT / "guardia_idle.png").convert("RGBA")
    big = np.asarray(big.resize((big.width // UP, big.height // UP), Image.NEAREST))[oy:oy + CH, ox:ox + CW]
    for name, f in (("nativo", nat), ("x4", big)):
        bad = int((f != ra).any(-1).sum())
        assert bad == 0, f"quieto 0 ({name}) difiere de guardia_ref.png en {bad} px"
    print("comprobado: quieto 0 identico a guardia_ref.png (nativo y x4)")


def main():
    NAT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ref = reference()
    ra = np.asarray(ref)
    eyes = [(x, y) for y in range(TOP, TOP + 16) for x in range(CW)
            if ra[y, x, 3] and tuple(int(v) for v in ra[y, x, :3]) == EYE]
    rig = C.Rig(ref, RIG)
    rig.palette = sorted(set(rig.palette) | {OL})
    A = anims()
    Wo, Ho = OUT_CELL
    out = {"name": "guardia", "faces": "right", "pixel": UP, "cell": [Wo * UP, Ho * UP], "frames": {}, "anims": {}}
    sheets = []
    for an, poses in A.items():
        frames = [post(render(rig, p), rig) for p in poses]
        for f, p in zip(frames, poses):
            for ex, ey in eyes:
                x, y = _pt(rig, "head", p, (ex, ey))
                if 0 <= x < Wo and 0 <= y < Ho and f[y, x, 3]:
                    f[y, x] = list(EYE) + [255]
        if an == "idle":
            rest = np.zeros_like(frames[0])
            ox, oy = rig.off
            rest[oy:oy + CH, ox:ox + CW] = ra
            print("quieto 0: el recorte en reposo difiere de la referencia en",
                  int((frames[0] != rest).any(-1).sum()), "px; se usa la referencia exacta")
            frames[0] = rest
        if an == "attack":
            # la hoja se carga de Sal durante el aviso (1-3) y destella al bajar (4)
            for fi, r in ((1, 1), (2, 1), (3, 2), (4, 2)):
                tip = _pt(rig, "halberd", poses[fi], BLADE)
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if abs(dx) + abs(dy) <= r:
                            x, y = tip[0] + dx, tip[1] + dy
                            if 0 <= x < Wo and 0 <= y < Ho:
                                frames[fi][y, x] = list(SAL[2] if (dx, dy) == (0, 0) else SAL[1]) + [255]
        im = C.strip(frames)
        im.save(NAT / f"guardia_{an}.png")
        C.upx(im, UP).save(OUT / f"guardia_{an}.png")
        out["frames"][an] = len(frames)
        out["anims"][an] = f"guardia_{an}.png"
        sheets.append((an, frames))
        C.gif(frames, NAT / f"guardia_{an}.gif", 8)
    C.contact_sheet(sheets, NAT / "contact_sheet.png", k=2)
    feet = (FEET[0] + rig.off[0], FEET[1] + rig.off[1])
    out["pivot"] = [feet[0] * UP, (feet[1] + 1) * UP]
    out["godot_offset"] = [(Wo / 2 - feet[0] - 0.5) * UP, (Ho / 2 - feet[1] - 1) * UP]
    tip = _pt(rig, "halberd", A["attack"][3], BLADE)          # hoja en alto: ahi brilla el aviso
    out["cast_tip"] = [(tip[0] - feet[0] - 0.5) * UP, (tip[1] - feet[1] - 1) * UP]
    low = _pt(rig, "halberd", A["attack"][5], BLADE)          # hoja abajo, delante: de ahi sale el tajo
    out["slash_from"] = [(low[0] - feet[0] - 0.5) * UP, 0]
    out["height"] = (CH - TOP) * UP
    (OUT / "guardia_side.json").write_text(json.dumps(out, indent=1))
    check_identity(rig, ra)
    print("ok guardia", out["frames"], "aviso en", out["cast_tip"], "tajo desde", out["slash_from"])


if __name__ == "__main__":
    main()
