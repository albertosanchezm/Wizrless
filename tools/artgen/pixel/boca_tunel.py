"""Boca de carga del tunel de carros (escuela, paso [344, 106, 356, 115] entre S2 Tunel de carros y T1 Huerto):
el pozo por el que se sube del tunel al huerto deja de ser un hueco gris. Muro de mamposteria que se oscurece hacia
abajo, escalones de piedra bajo las dos repisas, albardilla nevada con carambanos, viga con polea y una caja en el
escalon. Pixel nativo, paleta del castillo; 13 x 9 casillas (la primera columna, vacia: la pieza se centra en una
casilla y el pozo mide 12).

    python tools/artgen/pixel/boca_tunel.py [--forzar]

Original en art/pixel/boca_tunel/ (no se sobrescribe si existe, salvo --forzar); x4 en assets/props/escuela/.
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from chimeneas import ST, WOOD, MORT, IRON, Canvas, ashlar  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "boca_tunel"
GAME = ROOT / "assets" / "props" / "escuela"
SNOW = [(120, 128, 150), (160, 168, 188), (200, 206, 222), (232, 236, 246)]
ROPE = [(70, 52, 34), (110, 84, 52), (140, 110, 70)]
T = 16
X0, Y0 = 344, 106                                    # casilla de arriba a la izquierda del pozo
LEDGES = [(344, 112, 349), (346, 109, 356)]          # repisas del json en ese pozo


def build():
    W, H = 13 * T, 9 * T
    c = Canvas(W, H)
    rng = random.Random(7)
    ox = T                                          # el pozo empieza en la segunda columna
    inner = c.mask_rect(ox, 0, W - 1, H - 1)
    # muro del fondo: mamposteria de piedras irregulares
    ashlar(c, inner, rng, rows=(6, 11), widths=(9, 22), lo=1, hi=3)
    # mas oscuro hacia abajo y hacia la boca del tunel (abajo a la izquierda)
    yy, xx = np.mgrid[0:H, 0:W]
    depth = 1.4 + np.clip(yy / H, 0, 1) * 1.6 + np.clip(1 - np.hypot((xx - ox) / 70, (yy - H) / 60), 0, 1) * 2.0
    c.darken(depth, inner)
    # escalones de piedra bajo cada repisa: un sillar grueso apoyado en mensulas
    for x0, y, x1 in LEDGES:
        a, b = (x0 - X0) * T + ox, (x1 - X0) * T + ox - 1
        top = (y - Y0) * T + 4                      # la tabla de la repisa ocupa los 4 px de arriba
        step = c.mask_rect(a, top, b, top + 7)
        c.part(step, ST, lo=1, hi=4, cap=1.5)
        for x in range(a + 9, b, 11):
            c.flat(c.mask_rect(x, top + 1, x, top + 7), MORT, 0)
        for x in (a + 3, b - 8):
            m = c.mask_poly([(x, top + 8), (x + 6, top + 8), (x + 4, top + 14), (x + 2, top + 14)])
            c.part(m, ST, lo=1, hi=3, cap=1.2)
        # escarcha en el canto
        for x in range(a, b + 1):
            if rng.random() < 0.55:
                c.px(x, top, SNOW, rng.choice([1, 2]))
    # boca: el borde del hueco en sombra (de negro arriba a nada a 1,5 casillas), con nieve caida en los salientes
    c.darken(np.clip(1 - yy / 26.0, 0, 1) * 4.0, inner)
    for x in range(ox, W):
        if rng.random() < 0.25:
            c.px(x, rng.randint(2, 7), SNOW, rng.choice([0, 1]))
    # caja de carga en el escalon de arriba, con la cuerda del montacargas
    lx = W - 4 * T
    crate_y = (109 - Y0) * T + 3
    cr = c.mask_rect(lx - 7, crate_y - 11, lx + 7, crate_y)
    c.part(cr, WOOD, lo=1, hi=3, cap=1.2)
    c.flat(c.mask_rect(lx - 7, crate_y - 6, lx + 7, crate_y - 6), WOOD, 0)
    for k in range(-6, 7):
        c.px(lx + k, crate_y - 11 + abs(k) // 2, WOOD, 1)
    for y in range(10, crate_y - 11):
        c.px(lx, y, ROPE, 1 + (y % 2))
    # un par de nichos de antorcha apagada y manchas de humedad abajo
    for (x, y) in ((ox + 30, 70), (W - 30, 92)):
        c.part(c.mask_rect(x - 3, y, x + 3, y + 8), ST, lo=0, hi=1, cap=1)
        c.flat(c.mask_rect(x - 1, y + 3, x + 1, y + 8), IRON, 1)
    for _ in range(40):
        x, y = rng.randint(ox, W - 1), rng.randint(H - 30, H - 1)
        c.px(x, y, (([47, 51, 32], [61, 66, 40], [79, 84, 52])), rng.choice([0, 1]))
    return c


def brocal():
    """lo que asoma en el huerto: brocales de piedra nevados a los dos lados de la boca y los portones abiertos,
    tumbados hacia fuera sobre el suelo. 15 casillas de ancho, apoyado en el suelo (la boca mide 12)"""
    W, H = 15 * T, 48
    c = Canvas(W, H)
    rng = random.Random(3)
    fl = H - 1
    for side in (-1, 1):
        # brocal: dos sillares con albardilla y nieve encima, en la casilla de fuera de la boca
        x0 = 0 if side < 0 else W - T
        blk = c.mask_rect(x0 + 1, fl - 9, x0 + T - 2, fl)
        c.part(blk, ST, lo=1, hi=4, cap=1.5)
        c.flat(c.mask_rect(x0 + 7, fl - 8, x0 + 7, fl), MORT, 0)
        cap = c.mask_rect(x0, fl - 12, x0 + T - 1, fl - 10)
        c.part(cap, ST, lo=2, hi=5, cap=1)
        for x in range(x0, x0 + T):
            for y in range(fl - 14 - (1 if (x * 7) % 5 == 0 else 0), fl - 11):
                c.px(x, y, SNOW, 3 if y < fl - 12 else 2)
        # porton abierto: tablones con flejes, apoyado inclinado contra el brocal por fuera
        hx = x0 + (T - 3 if side < 0 else 2)        # bisagra en el borde de la boca
        L, ang = 40, 48
        import math
        dx, dy = -side * math.cos(math.radians(ang)) * L, -math.sin(math.radians(ang)) * L
        nx, ny = math.sin(math.radians(ang)) * 4 * side, -math.cos(math.radians(ang)) * 4
        pts = [(hx, fl - 12), (hx + dx, fl - 12 + dy), (hx + dx + nx * 2.2, fl - 12 + dy + ny * 2.2),
               (hx + nx * 2.2, fl - 12 + ny * 2.2)]
        door = c.mask_poly(pts)
        c.part(door, WOOD, lo=1, hi=4, cap=2)
        for k in (0.3, 0.75):
            ax, ay = hx + dx * k, fl - 12 + dy * k
            for t in range(0, 10):
                c.px(ax + nx * 2.2 * t / 9, ay + ny * 2.2 * t / 9, IRON, 2)
        # nieve en el canto de arriba del porton
        for t in range(0, L, 2):
            c.px(hx + dx * t / L + nx * 2.2, fl - 12 + dy * t / L + ny * 2.2 - 1, SNOW, 2)
    return c


def main():
    from PIL import Image
    forzar = "--forzar" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    p = ART / "boca_tunel.png"
    if p.exists() and not forzar:
        im = Image.open(p).convert("RGBA")
    else:
        im = build().image(outline=False)
        im.save(p)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(GAME / "boca_tunel.png")
    p = ART / "boca_tunel_brocal.png"
    if p.exists() and not forzar:
        br = Image.open(p).convert("RGBA")
    else:
        br = brocal().image()
        br.save(p)
    br.resize((br.width * 4, br.height * 4), Image.NEAREST).save(GAME / "boca_tunel_brocal.png")
    print(im.size)


if __name__ == "__main__":
    main()
