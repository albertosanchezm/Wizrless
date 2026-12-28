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


REF = NAT / "novicio_c_ref.png"   # retocado a mano por Alberto: FUENTE DE VERDAD, solo se lee


def reference():
    """la referencia de Alberto tal cual (celda 64x64, pies en la fila 63, mirando a la derecha); si llegara a otra
    escala o con fondo, se normaliza en memoria sin interpolar"""
    im = Image.open(REF).convert("RGBA")
    if im.size != (64, 64):
        k = im.width // 64
        im = im.resize((im.width // k, im.height // k), Image.NEAREST)
    a = np.asarray(im).copy()
    if (a[..., 3] == 255).all():                 # fondo opaco: el color de la esquina pasa a transparente
        a[(a[..., :3] == a[0, 0, :3]).all(-1)] = 0
    a[a[..., 3] < 128] = 0
    a[a[..., 3] >= 128, 3] = 255
    return Image.fromarray(a)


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
EYE = (236, 244, 240)          # ojos blancos: se leen de la referencia (filas de la capucha) y se reponen tras limpiar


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
    # muerte por partes: se le doblan las rodillas, cae de rodillas sobre la tela, el cuerpo se vence hacia
    # delante y la tela se extiende por el suelo; la capucha (rigida) acompana al cuerpo y queda la ultima
    A["death"] = [
        {"torso": {"rot": -8}, "head": {"rot": -6}, "_root": {"dx": -1}, "arm": {"rot": 18}, "skirt": {"shear": 1}},
        {"_root": {"dy": 3}, "front_leg": {"rot": -30, "dy": -2}, "back_leg": {"rot": 25, "dy": -2},
         "torso": {"rot": 3}, "head": {"rot": 2}, "arm": {"rot": 30}, "skirt": {"tuck": 0.2, "flare": 0.4}},
        {"_root": {"dy": 6}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 6}, "head": {"rot": 4},
         "arm": {"rot": 55}, "skirt": {"flare": 1.2, "sy": 0.85}},
        {"_root": {"dy": 8}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 18}, "head": {"rot": 14},
         "arm": {"rot": 75}, "skirt": {"flare": 1.6, "sy": 0.75}},
        {"_root": {"dy": 9}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 42}, "head": {"rot": 26},
         "arm": {"rot": 80}, "skirt": {"flare": 2.0, "sy": 0.65}},
        {"_root": {"dy": 10}, "_hide": ["front_leg", "back_leg"], "torso": {"rot": 62}, "head": {"rot": 34},
         "arm": {"rot": 85}, "skirt": {"flare": 2.3, "sy": 0.6}},
    ]
    return A


EDGE = {OL, (12, 8, 16), (55, 4, 15)}   # bordes de Alberto: contorno, hueco de la capucha y granate oscuro


def post(a, rig):
    """como cutout.post, pero respeta el contorno selectivo de Alberto: no pone contorno junto a un borde que ya
    es hueco negro o granate oscuro (nuca de la capucha, esclavina)"""
    a = C.to_palette(a, rig.palette)
    a = C.clean(a, rig.outline)
    op = a[..., 3] > 0
    edge = op & np.isin(a[..., :3].astype(np.int32) @ np.array([65536, 256, 1]),
                        [r * 65536 + g * 256 + b for r, g, b in EDGE])
    body = op & ~edge
    need = np.zeros_like(op)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        need |= C._shift(body, dx, dy)
    need &= ~op
    a[need] = list(OL) + [255]
    return a


def check_identity(rig):
    """comprobacion automatica: el fotograma 0 de quieto (nativo y x4 del juego) es la referencia de Alberto"""
    ref = np.asarray(reference())
    ox, oy = rig.off
    nat = np.asarray(Image.open(NAT / "novicio_c_idle.png").convert("RGBA"))[oy:oy + 64, ox:ox + 64]
    big = Image.open(OUT / "novicio_c_idle.png").convert("RGBA")
    big = np.asarray(big.resize((big.width // UP, big.height // UP), Image.NEAREST))[oy:oy + 64, ox:ox + 64]
    for name, f in (("nativo", nat), ("x4", big)):
        bad = int((f != ref).any(-1).sum())
        assert bad == 0, f"quieto 0 ({name}) difiere de novicio_c_ref.png en {bad} px"
    print("comprobado: quieto 0 identico a novicio_c_ref.png (nativo y x4)")


def _tip(pose, rig):
    M = rig.world("arm", pose)
    v = M @ np.array([TIP[0] + 0.5, TIP[1] + 0.5, 1.0])
    return int(v[0]), int(v[1])


def main():
    NAT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ref = reference()
    ref.save(NAT / "novicio_c_ref_codigo.png")    # novicio_c_ref.png es el de Alberto: no se escribe nunca
    ra = np.asarray(ref)
    eyes = [(x, y) for y in range(TOP, TOP + 16) for x in range(64)
            if ra[y, x, 3] and tuple(int(v) for v in ra[y, x, :3]) == EYE]
    rig = C.Rig(ref, RIG)
    rig.palette = sorted(set(rig.palette) | {OL})
    A = anims()
    out = {"name": "novicio_c", "faces": "right", "pixel": UP, "cell": [72 * UP, 64 * UP], "frames": {}, "anims": {}}
    sheets = []
    for an, poses in A.items():
        frames = [post(rig.render(p), rig) for p in poses]
        if an == "idle":
            # fotograma 0 de quieto = la referencia de Alberto, pixel a pixel (pose de reposo)
            rest = np.zeros_like(frames[0])
            ox, oy = rig.off
            rest[oy:oy + 64, ox:ox + 64] = ra
            print("quieto 0: el recorte en reposo difiere de la referencia en",
                  int((frames[0] != rest).any(-1).sum()), "px; se usa la referencia exacta")
            frames[0] = rest
        for f, p in zip(frames, poses):
            if "head" in p.get("_hide", []):
                continue
            M = rig.world("head", p)
            for ex, ey in eyes:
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
    check_identity(rig)
    print("ok novicio_c", out["frames"], "punta", out["cast_tip"])


if __name__ == "__main__":
    main()
