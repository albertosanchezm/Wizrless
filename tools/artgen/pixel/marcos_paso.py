"""Marcos de los pasos de la escuela (scripts/escuela_marcos.gd): lo construido que tapa la junta entre el fondo de una
sala y el de un paso u otra sala, para que nunca se vea una linea recta entre dos imagenes.

    marco_jamba.png     pilastra de sillares, 8 px de ancho, tramo de 16 px que se repite en vertical
    marco_capitel.png   remate de la pilastra arriba (12 x 6)
    marco_basa.png      pie de la pilastra (12 x 5)
    marco_viga.png      viga de madera con su sombra, tramo de 16 px que se repite en horizontal (16 x 6)
    marco_nieve.png     capitel nevado para las pilastras al aire libre (14 x 7)

Pixel nativo, paleta del castillo; x4 en assets/props/escuela/. Originales en art/pixel/marcos/ (no se sobrescriben
si existen, salvo --forzar).

    python tools/artgen/pixel/marcos_paso.py [--forzar]
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from chimeneas import ST, WOOD, MORT, Canvas  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "marcos"
GAME = ROOT / "assets" / "props" / "escuela"
SNOW = [(120, 128, 150), (160, 168, 188), (200, 206, 222), (232, 236, 246)]
CON = (20, 12, 12)


def edges(im, left=True, right=True, top=False, bottom=False):
    a = np.array(im)
    for cond, sl in ((left, (slice(None), 0)), (right, (slice(None), -1)), (top, (0, slice(None))),
                     (bottom, (-1, slice(None)))):
        if cond:
            a[sl] = (*CON, 255)
    return Image.fromarray(a, "RGBA")


def jamba():
    c = Canvas(8, 16)
    rng = random.Random(1)
    for y0, h in ((0, 8), (8, 8)):
        blk = c.mask_rect(1, y0, 6, y0 + h - 2)
        c.part(blk, ST, lo=1, hi=4, cap=1.6)
        c.flat(c.mask_rect(1, y0 + h - 1, 6, y0 + h - 1), MORT, 0)
        if rng.random() < 0.6:
            c.px(rng.randint(2, 5), y0 + rng.randint(1, 5), ST, 1)
    # sombra que arroja sobre el fondo a la derecha
    c.flat(c.mask_rect(7, 0, 7, 15), MORT, 0)
    c.flat(c.mask_rect(0, 0, 0, 15), ST, 0)
    return edges(c.image(outline=False), left=False, right=False)


def capitel(snow=False):
    w = 14 if snow else 12
    c = Canvas(w, 7 if snow else 6)
    c.part(c.mask_rect(0, 2 if snow else 0, w - 1, 3 if snow else 1), ST, lo=2, hi=5, cap=1)
    c.part(c.mask_rect(1, 4 if snow else 2, w - 2, 6 if snow else 5), ST, lo=1, hi=4, cap=1.2)
    if snow:
        for x in range(w):
            for y in range(0, 2 + (1 if x % 4 == 1 else 0)):
                c.px(x, y, SNOW, 3 if y == 0 else 2)
    return c.image()


def basa():
    c = Canvas(12, 5)
    c.part(c.mask_rect(1, 0, 10, 1), ST, lo=1, hi=4, cap=1)
    c.part(c.mask_rect(0, 2, 11, 4), ST, lo=1, hi=4, cap=1.2)
    return c.image()


def viga():
    c = Canvas(16, 6)
    c.part(c.mask_rect(0, 0, 15, 4), WOOD, lo=1, hi=4, cap=1.4)
    for x in (3, 9, 13):
        c.px(x, 2, WOOD, 1)
    c.flat(c.mask_rect(0, 5, 15, 5), MORT, 0)
    return edges(c.image(outline=False), left=False, right=False, top=True)


def pozo():
    """muro de mamposteria oscura para el fondo de los pasos verticales: 32 x 16 que encaja consigo mismo"""
    c = Canvas(32, 16)
    rng = random.Random(5)
    for y0, ws in ((0, (12, 9, 11)), (8, (6, 13, 13))):
        x = 0
        for w in ws:
            blk = c.mask_rect(x, y0, x + w - 2, y0 + 6)
            c.part(blk, ST, lo=0, hi=2, cap=1.4)
            if rng.random() < 0.7:
                c.px(x + rng.randint(1, w - 3), y0 + rng.randint(1, 5), ST, 0)
            c.flat(c.mask_rect(x + w - 1, y0, x + w - 1, y0 + 7), MORT, 0)
            x += w
        c.flat(c.mask_rect(0, y0 + 7, 31, y0 + 7), MORT, 0)
    return c.image(outline=False)


def main():
    forzar = "--forzar" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    for name, fn in (("marco_jamba", jamba), ("marco_capitel", capitel), ("marco_basa", basa), ("marco_viga", viga),
                     ("marco_nieve", lambda: capitel(True)), ("marco_pozo", pozo)):
        p = ART / (name + ".png")
        if p.exists() and not forzar:
            im = Image.open(p).convert("RGBA")
        else:
            im = fn()
            im.save(p)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(GAME / (name + ".png"))
        print(name, im.size)


if __name__ == "__main__":
    main()
