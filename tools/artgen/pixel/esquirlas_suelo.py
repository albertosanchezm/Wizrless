"""Esquirlas de hielo clavadas en el suelo (lo que deja la embestida de Devium), pixel art nativo.

Casilla de 16x8 px de juego; el suelo en la fila 7 (abajo). Esquirlas finas y afiladas que asoman 3-7 px, con
contorno oscuro, cara clara y un brillo; base de escarcha. Misma hoja que hielo_suelo.py:

  0-3   tramos      4-7   agrietados (el ultimo segundo)
  8, 9  extremos    10,11 extremos agrietados

Salida: assets/vfx/crystal/esquirlas_suelo.png (x4) y art/pixel/hielo/esquirlas_suelo.png.
python tools/artgen/pixel/esquirlas_suelo.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
TW, TH = 16, 8
FLOOR = 7
LINE = (30, 52, 90)
DEEP = (70, 124, 178)
MID = (128, 190, 230)
LIGHT = (200, 236, 252)
WHITE = (246, 253, 255)


def tile(seed, cracked=False, end=0):
    rng = np.random.default_rng(seed)
    a = np.zeros((TH, TW, 4), np.uint8)

    def put(x, y, c, al=1.0):
        if 0 <= x < TW and 0 <= y < TH:
            a[y, x] = (*c, int(al * 255))

    # base de escarcha
    for x in range(TW):
        if end and (x if end < 0 else TW - 1 - x) < rng.integers(2, 6):
            if rng.random() < 0.3:
                put(x, FLOOR, LIGHT, 0.6)
            continue
        put(x, FLOOR, MID, 0.8)
    # esquirlas: triangulos inclinados
    xs = list(range(1, TW - 1, 3))
    for x0 in xs:
        x0 += int(rng.integers(-1, 2))
        if end and (x0 if end < 0 else TW - 1 - x0) < 4:
            continue
        h = int(rng.integers(3, 8))
        lean = rng.choice([-1, 0, 1])
        for k in range(h):
            y = FLOOR - 1 - k
            cx = x0 + int(round(lean * k / 3.0))
            w = 1 if k > h * 0.5 else 2
            for dx in range(-1, w + 1):
                put(cx + dx, y, LINE)
            for dx in range(0, w):
                put(cx + dx, y, LIGHT if dx == 0 else DEEP)
        tip = (x0 + int(round(lean * (h - 1) / 3.0)), FLOOR - h)
        put(tip[0], tip[1], LINE)
        put(tip[0], tip[1] + 1, WHITE)
        if cracked:
            put(x0, FLOOR - 1 - int(rng.integers(0, h)), LINE)
            if rng.random() < 0.5:
                for k in range(h // 2, h):   # la punta se ha caido
                    for dx in range(-1, 3):
                        a[FLOOR - 1 - k, max(0, min(TW - 1, x0 + int(round(lean * k / 3.0)) + dx)), 3] = 0
    return a


def main():
    frames = [tile(i) for i in range(4)] + [tile(i, True) for i in range(4)]
    frames += [tile(21, end=-1), tile(22, end=1), tile(21, True, -1), tile(22, True, 1)]
    im = Image.fromarray(np.concatenate(frames, axis=1), "RGBA")
    (ROOT / "art/pixel/hielo").mkdir(parents=True, exist_ok=True)
    im.save(ROOT / "art/pixel/hielo/esquirlas_suelo.png")
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(ROOT / "assets/vfx/crystal/esquirlas_suelo.png")
    prev = Image.new("RGBA", (TW * 12, 14), (34, 30, 40, 255))
    prev.alpha_composite(Image.new("RGBA", (TW * 12, 6), (92, 72, 62, 255)), (0, 8))
    prev.alpha_composite(im, (0, 1))
    prev.resize((prev.width * 6, prev.height * 6), Image.NEAREST).save(ROOT / "art/pixel/hielo/vista_esquirlas.png")


if __name__ == "__main__":
    main()
