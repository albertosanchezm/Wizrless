"""Pilar de primer plano de las salas grandes (scripts/escuela_fondos.gd): frente_pilar.webp, a pixel nativo.

Es un haz gotico: fuste de tambores y dos columnillas delante de el, con un anillo cada seis hiladas. Se repite en
vertical sin costura, porque en el juego pasa de lado a lado de la pantalla: esta mas cerca que la sala y no se le ven
ni la basa ni el capitel.

  python tools/artgen/columna_frente.py
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / "pixel"))
import muros  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "assets/environment/escuela_hd/frente_pilar.webp"
W, HIL, N = 48, 22, 12
H = HIL * N
R = np.array(muros.SILLAR, dtype=np.float32)


def rampa(v):
    """0..1 a los tonos de la piedra, con trama en los pasos"""
    y, x = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    t = np.clip(v, 0, 0.999) * (len(R) - 1) + ((x + y) % 2 - 0.5) * 0.34
    return R[np.clip(np.floor(t + 0.5), 1, len(R) - 1).astype(int)]


def cilindro(w):
    u = (np.arange(w) + 0.5) / w * 2 - 1
    n = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    return np.clip(0.1 + 0.78 * np.clip(-0.55 * u + 0.8 * n, 0, 1), 0, 1)


def main():
    rng = random.Random(7)
    v = np.zeros((H, W))
    junta = np.zeros((H, W), bool)
    piezas = [(3, 42, 0.8), (0, 11, 1.05), (37, 11, 0.8), (17, 14, 1.25)]     # x, ancho, luz; el ultimo, delante
    for k, (x0, w, f) in enumerate(piezas):
        c = cilindro(w) * f
        v[:, x0:x0 + w] = c
        junta[:, x0:x0 + w] = False
        junta[:, [x0, x0 + w - 1]] = True
        for i in range(N):
            y = i * HIL + (HIL // 2 if k in (1, 2) else 0)
            v[y % H:y % H + HIL, x0:x0 + w] *= rng.uniform(0.86, 1.1)
            junta[y % H, x0:x0 + w] = True
            v[(y + 1) % H, x0 + 1:x0 + w - 1] *= 1.3               # canto iluminado bajo la junta
            v[(y - 1) % H, x0 + 1:x0 + w - 1] *= 0.7
            for _ in range(w // 9):                                 # picaduras
                a, b = rng.randrange(2, HIL - 3), rng.randrange(2, w - 3)
                v[(y + a) % H, x0 + b:x0 + b + 2] *= 0.62
    for y0 in (HIL * 3 - 4, HIL * 9 - 4):                           # anillos: toro entre dos filetes
        c = np.concatenate([cilindro(11), cilindro(26) * 1.08, cilindro(11) * 0.85])
        for j, g in enumerate((0, .8, 1.25, 1.4, 1.2, .95, .7, 0, .9, .6, 0)):
            v[y0 + j] = c * g
            junta[y0 + j] = g == 0
    rgb = rampa(v)
    rgb[junta] = muros.K
    a = np.dstack([rgb, np.full((H, W), 255)]).clip(0, 255).astype(np.uint8)
    Image.fromarray(a, "RGBA").save(OUT, lossless=True, method=6)


if __name__ == "__main__":
    main()
