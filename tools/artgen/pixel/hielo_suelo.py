"""Hielo sobre el suelo (rastro de la carga de Devium y suelo helado del patio), pixel art nativo.

Una casilla de 16x8 px de juego. El suelo queda en la fila 5: encima, la capa de hielo (1-3 px, borde de arriba
irregular, canto claro); debajo, un velo translucido sobre la cara de la losa con escarcha y brillos, que deja ver
las juntas. Hoja de 12 cuadros:

  0-3   tramos (cuatro variantes)
  4-7   los mismos agrietados (el ultimo segundo, al deshacerse)
  8, 9  extremo izquierdo / derecho (se deshace en escarcha suelta)
  10,11 extremos agrietados

Salida: assets/vfx/crystal/hielo_suelo.png (x4) y art/pixel/hielo/hielo_suelo.png (nativo).
python tools/artgen/pixel/hielo_suelo.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
TW, TH, FLOOR = 16, 8, 5
LINE = (38, 64, 104)
DEEP = (78, 128, 178)
MID = (132, 188, 226)
LIGHT = (196, 232, 250)
WHITE = (244, 252, 255)


def tile(seed, cracked=False, end=0):
    """end: 0 tramo, -1 extremo izquierdo, 1 extremo derecho"""
    rng = np.random.default_rng(seed)
    a = np.zeros((TH, TW, 4), np.uint8)

    def put(x, y, c, al):
        if 0 <= x < TW and 0 <= y < TH:
            a[y, x] = (*c, int(al * 255))

    # altura de la capa sobre el suelo (1-3 px), suave y continua entre casillas (1 en los bordes)
    h = np.clip(np.round(1.6 + 0.9 * np.sin(np.arange(TW) * 0.9 + seed) + rng.normal(0, 0.35, TW)), 1, 3).astype(int)
    h[0] = h[-1] = 1
    for x in range(TW):
        fade = 1.0
        if end:
            d = x if end < 0 else TW - 1 - x            # distancia al extremo
            fade = min(1.0, d / 9.0)
            if rng.random() > fade * 1.2:
                if rng.random() < 0.35:                 # escarcha suelta
                    put(x, FLOOR - 1 + rng.integers(0, 3), LIGHT, 0.75)
                continue
        hh = max(1, int(round(h[x] * fade)))
        top = FLOOR - hh
        put(x, top - 1, LINE, 0.45)                     # contorno tenue
        put(x, top, WHITE if rng.random() < 0.25 else LIGHT, 0.95)   # canto claro
        for y in range(top + 1, FLOOR):
            put(x, y, MID, 0.75)
        put(x, FLOOR, LIGHT, 0.7)                       # filo de la losa, mojado de hielo
        for y in range(FLOOR + 1, TH):                  # velo sobre la cara de la losa: deja ver las juntas
            put(x, y, DEEP if y == TH - 1 else MID, 0.32 if y < TH - 1 else 0.2)
    # brillos y escarcha
    for _ in range(3):
        x = rng.integers(1, TW - 1)
        if a[FLOOR + 1, x, 3]:
            put(x, FLOOR + 1, WHITE, 0.8)
    x = rng.integers(2, TW - 3)
    if a[FLOOR - 1, x, 3] and a[FLOOR - 1, x + 1, 3]:
        put(x, FLOOR - 1, WHITE, 1.0)
        put(x + 1, FLOOR - 1, WHITE, 0.8)
    if cracked:                                         # grietas oscuras quebradas y trozos que faltan
        for _ in range(2):
            x = rng.integers(2, TW - 2)
            y = FLOOR - 1
            while y < TH and 0 <= x < TW:
                if a[y, x, 3]:
                    put(x, y, LINE, 0.95)
                y += 1
                x += rng.integers(-1, 2)
        for _ in range(3):
            x, y = rng.integers(0, TW), rng.integers(FLOOR - 2, TH)
            a[y, x, 3] = 0
    return a


def main():
    frames = [tile(i) for i in range(4)] + [tile(i, True) for i in range(4)]
    frames += [tile(11, end=-1), tile(12, end=1), tile(11, True, -1), tile(12, True, 1)]
    sheet = np.concatenate(frames, axis=1)
    im = Image.fromarray(sheet, "RGBA")
    (ROOT / "art/pixel/hielo").mkdir(parents=True, exist_ok=True)
    im.save(ROOT / "art/pixel/hielo/hielo_suelo.png")
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(ROOT / "assets/vfx/crystal/hielo_suelo.png")
    # vista previa sobre losas
    prev = Image.new("RGBA", (TW * 12, 16), (34, 30, 40, 255))
    slab = Image.new("RGBA", (TW * 12, 16 - FLOOR), (92, 72, 62, 255))
    prev.alpha_composite(slab, (0, FLOOR))
    for x in range(0, TW * 12, 16):
        for y in range(FLOOR, 16):
            prev.putpixel((x, y), (60, 46, 42, 255))
    prev.alpha_composite(im, (0, 0))
    prev.resize((prev.width * 6, prev.height * 6), Image.NEAREST).save(ROOT / "art/pixel/hielo/vista.png")


if __name__ == "__main__":
    main()
