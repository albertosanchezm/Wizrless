"""Cenicero del horno (escuela, muro falso F4 [236, 106, 240, 110] bajo el hogar apagado de K3 Hornos): al romper el
suelo, el hueco deja de ser un rectangulo gris. Pozo de ladrillo tiznado que se hunde hacia la camara de abajo:
paredes laterales en sombra con hollin que sube, ceniza acumulada en los salientes y cayendo, bordes de suelo rotos
arriba (ladrillos partidos que asoman), unas brasas casi apagadas y la luz calida del fondo que invita a bajar.
Pixel nativo, paleta del castillo; 5 x 4 casillas (la primera columna, vacia: la pieza se centra en una casilla y el
pozo mide 4).

    python tools/artgen/pixel/cenicero.py [--forzar]

Original en art/pixel/cenicero/ (no se sobrescribe si existe, salvo --forzar); x4 en assets/props/escuela/.
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from chimeneas import ST, MORT, SOOT, EMBER, Canvas  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "cenicero"
GAME = ROOT / "assets" / "props" / "escuela"
T = 16
BRICK = [(40, 22, 20), (58, 32, 26), (78, 44, 34), (100, 58, 42), (122, 74, 52)]   # ladrillo de los muros
ASH = [(56, 52, 52), (84, 80, 78), (116, 110, 106), (150, 144, 138)]


def build():
    W, H = 5 * T, 4 * T
    c = Canvas(W, H)
    rng = random.Random(11)
    ox = T                                          # el pozo empieza en la segunda columna
    x0, x1 = ox, W - 1
    inner = c.mask_rect(x0, 0, x1, H - 1)
    # pared del fondo: ladrillo a soga, juntas de argamasa tiznada
    yy, xx = np.mgrid[0:H, 0:W]
    c.flat(inner, MORT, 0)
    for row, y in enumerate(range(0, H, 5)):
        off = 0 if row % 2 == 0 else 5
        for x in range(x0 - off, x1 + 1, 10):
            a, b = max(x, x0), min(x + 8, x1)
            if b <= a:
                continue
            m = c.mask_rect(a, y, b, min(y + 3, H - 1))
            if rng.random() < 0.12:
                continue                            # ladrillo caido: queda el hueco oscuro
            c.part(m, BRICK, lo=1, hi=rng.choice([2, 3, 3, 4]), cap=1.3)
        c.flat(c.mask_rect(x0, min(y + 4, H - 1), x1, min(y + 4, H - 1)), MORT, 0)
    # profundidad: las paredes laterales del pozo en sombra (rampas que se cierran hacia el centro) y todo mas
    # oscuro hacia la mitad; abajo vuelve algo de luz calida de la camara del cenicero
    side = np.minimum(xx - x0, x1 - xx).astype(float)
    c.darken(np.clip(1.0 - side / 14.0, 0, 1) * 3.0, inner)
    c.darken(np.clip(1.0 - np.abs(yy - H * 0.45) / (H * 0.45), 0, 1) * 1.6, inner)
    # hollin que sube por el centro desde el hogar de abajo
    soot = np.clip(1.0 - np.abs(xx - (x0 + x1) * 0.5) / 18.0, 0, 1) * np.clip(1.0 - yy / H, 0, 1)
    c.darken(soot * 2.2, inner)
    # bordes rotos arriba: el canto del suelo partido, con ladrillos que asoman y cuelgan
    for x in range(x0, x1 + 1):
        d = min(x - x0, x1 - x)
        jag = 2 + (rng.randint(0, 3) if d > 3 else rng.randint(3, 6))
        for y in range(0, jag):
            # canto con luz: losa clara arriba y ladrillo partido iluminado, para que se lea que se baja
            c.px(x, y, ST if y < 2 else BRICK, (4 if y == 0 else 3) if y < 2 else (4 if y == 2 else 3))
        c.px(x, jag, ASH, 3 if rng.random() < 0.5 else 2)
    # luz que entra por el hueco: las primeras filas bajo el canto, menos oscuras
    c.darken(-np.clip(1.0 - (yy - 4) / 16.0, 0, 1) * 2.4 * (yy >= 4), inner)
    for _ in range(6):
        x = rng.choice([rng.randint(x0, x0 + 6), rng.randint(x1 - 6, x1)])
        y = rng.randint(4, 8)
        m = c.mask_rect(x, y, min(x + 3, x1), y + 2)
        c.part(m, BRICK, lo=2, hi=4, cap=1.2)
    # ceniza en los salientes de las juntas y cayendo en hilos finos
    for y in range(4, H, 5):
        for x in range(x0, x1 + 1):
            if rng.random() < 0.18:
                c.px(x, y, ASH, rng.choice([1, 2]))
    for _ in range(3):
        x = rng.randint(x0 + 8, x1 - 8)
        for y in range(rng.randint(2, 10), H, 2):
            if rng.random() < 0.6:
                c.px(x + rng.choice([-1, 0, 0, 1]), y, ASH, rng.choice([0, 1, 2]))
    # cumulos de ceniza en el fondo de los lados, y brasas casi apagadas entre ella
    for sx in (x0, x1):
        for k in range(10):
            hgt = max(0, 7 - k)
            x = sx + (k if sx == x0 else -k)
            for y in range(H - hgt, H):
                c.px(x, y, ASH, 1 if y > H - hgt + 1 else 2)
    for _ in range(9):
        x, y = rng.randint(x0 + 1, x1 - 1), rng.randint(H - 5, H - 1)
        c.px(x, y, EMBER, rng.choice([0, 1, 1, 2]))
    for _ in range(14):
        x, y = rng.randint(x0, x1), rng.randint(H - 12, H - 1)
        c.px(x, y, SOOT, rng.choice([0, 1]))
    return c


def main():
    from PIL import Image
    forzar = "--forzar" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    p = ART / "cenicero.png"
    if p.exists() and not forzar:
        im = Image.open(p).convert("RGBA")
    else:
        im = build().image(outline=False)
        im.save(p)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(GAME / "cenicero.png")
    print(im.size)


if __name__ == "__main__":
    main()
