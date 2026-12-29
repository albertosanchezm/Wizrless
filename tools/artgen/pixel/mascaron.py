"""Mascaron de leon del lavatorio (scenes/props/mascaron.tscn), a pixel de juego y guardado x4.

La cabeza se modela como un relieve (alturas), se ilumina desde arriba a la izquierda y la luz se reparte en los tonos
de la piedra; ojos, morro y boca se rematan a pixel. Salen:
- mascaron_leon.png: la cabeza sobre su losa, con el cano de bronce en la boca;
- mascaron_agua.png: 4 cuadros del chorro y la salpicadura.

  python tools/artgen/pixel/mascaron.py
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import muros
from puerta import OUT

W, H = 56, 60
CX, CY = 28, 29
N = 6                    # muestras por pixel del relieve
TONOS = [(24, 18, 22), (47, 37, 38), (70, 55, 51), (96, 76, 67), (124, 100, 84), (152, 126, 102), (180, 153, 122)]
BRONCE = [(44, 28, 22), (92, 62, 34), (146, 104, 50), (204, 160, 84)]
AGUA = [(58, 88, 108), (98, 138, 154), (150, 190, 200), (212, 232, 236)]
CAE = 34                 # del cano al agua de la pila


def bulto(x, y, cx, cy, rx, ry, h, p=2.0):
    """loma eliptica: alta en el centro, cero en el borde"""
    q = np.clip(1 - np.abs((x - cx) / rx) ** p - np.abs((y - cy) / ry) ** p, 0, None)
    return h * np.sqrt(q)


def mechones(x, y, r0, r1, n, giro, h, fase=0.0):
    """corona de mechones que salen de la cara, se curvan y acaban en punta"""
    dx, dy = x - CX, (y - CY) * 0.96
    r = np.hypot(dx, dy)
    a = np.arctan2(dx, -dy)                 # 0 arriba, simetrico a los lados
    s = np.sign(a) * (np.abs(a) + giro * ((r - r0) / (r1 - r0)) ** 2) + fase
    u = np.abs(((s * n / (2 * math.pi)) % 1.0) - 0.5) * 2          # 0 en el centro del mechon
    punta = r1 - (r1 - r0) * 0.42 * u ** 1.7
    t = np.clip((r - r0 * 0.6) / (r1 - r0 * 0.6), 0, 1)
    z = h * (1 - 0.55 * t) * (0.45 + 0.55 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))
    return np.where(r < punta, z, 0)


def relieve():
    g = (np.arange(W * N) + 0.5) / N
    v = (np.arange(H * N) + 0.5) / N
    x, y = np.meshgrid(g, v)
    ax = np.abs(x - CX)                     # la cara es simetrica
    z = np.zeros_like(x)
    z = np.maximum(z, mechones(x, y, 13, 27, 18, 0.24, 7.0))
    z = np.maximum(z, 3.0 * (mechones(x, y, 10, 20.5, 14, -0.2, 1.0, 0.22) > 0) + mechones(x, y, 10, 20.5, 14, -0.2, 7.5, 0.22))
    for f in (bulto(ax, y, 11.2, 15.5, 4.4, 4.6, 14),):             # orejas
        z = np.maximum(z, f)
    z = np.where(np.hypot(ax - 11.2, (y - 16.2)) < 2.2, 7, z)
    cara = bulto(x, y, CX, 28.5, 12.6, 15.2, 15, 2.4)
    z = np.maximum(z, np.where(cara > 0, cara + 1.5, 0))
    z += bulto(ax, y, 5.6, 21.3, 5.6, 3.2, 4.6)                     # cejas
    z += bulto(x, y, CX, 24.5, 3.1, 11.5, 4.2)                      # puente de la nariz
    z -= bulto(ax, y, 6.0, 25.6, 3.7, 2.5, 5.0)                     # cuencas
    z += bulto(ax, y, 6.0, 25.8, 2.1, 1.5, 3.0)                     # ojos
    z += bulto(ax, y, 9.0, 30.0, 3.2, 4.0, 2.2)                     # pomulos
    z += bulto(ax, y, 4.3, 35.0, 5.4, 4.3, 5.8)                     # belfos
    z += bulto(x, y, CX, 31.6, 4.2, 2.6, 4.5)                       # nariz
    z += bulto(x, y, CX, 45.0, 5.2, 3.4, 5.0)                       # barbilla
    return z


def cabeza():
    z = relieve()
    gy, gx = np.gradient(z, 1.0 / N)
    n = np.dstack([-gx, -gy, np.full_like(z, 1.55)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array([-0.45, -0.68, 0.58])
    luz = np.clip((n * (l / np.linalg.norm(l))).sum(2), 0, 1)
    luz = luz * 0.86 + 0.14 * np.clip(z / 18, 0, 1)
    p = luz.reshape(H, N, W, N).mean((1, 3))
    alto = z.reshape(H, N, W, N).mean((1, 3))
    dentro = (z > 0).reshape(H, N, W, N).mean((1, 3)) > 0.5
    # surcos: donde el relieve baja de golpe respecto a sus vecinos
    pad = np.pad(alto, 1, mode="edge")
    vec = np.max([pad[1:-1, 2:], pad[1:-1, :-2], pad[2:, 1:-1], pad[:-2, 1:-1]], axis=0)
    p = np.clip(p - 0.05 * np.clip(vec - alto - 1.4, 0, 5), 0, 1)
    q = np.digitize(p, [0.12, 0.27, 0.44, 0.6, 0.76, 0.9])
    return q, dentro


def losa(d):
    """la losa de detras: disco de sillar con baqueton, embutido en la pared"""
    d.ellipse((1, 2, W - 2, H - 3), fill=TONOS[1], outline=muros.CONTORNO if hasattr(muros, "CONTORNO") else (15, 11, 14))
    d.ellipse((2, 3, W - 3, H - 4), fill=TONOS[3])
    d.arc((2, 3, W - 3, H - 4), 175, 300, fill=TONOS[5])
    d.arc((2, 3, W - 3, H - 4), 0, 130, fill=TONOS[2])
    d.ellipse((4, 5, W - 5, H - 6), fill=TONOS[1])


def dibuja():
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    losa(d)
    q, dentro = cabeza()
    a = np.asarray(im).copy()
    borde = np.zeros_like(dentro)
    for dy, dx in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):     # contorno oscuro, mas grueso abajo a la derecha
        borde |= np.roll(dentro, (dy, dx), (0, 1))
    a[borde & ~dentro] = (*TONOS[0], 255)
    for i, c in enumerate(TONOS):
        a[dentro & (q == i)] = (*c, 255)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    px = lambda x, y, c: (d.point((CX - 1 - x, y), fill=c), d.point((CX + x, y), fill=c))
    for x in range(3, 9):                                         # parpado de arriba, inclinado y severo
        px(x, 24 - (x > 5) - (x > 7), TONOS[0])
    for x in (4, 5, 6, 7):
        px(x, 25, TONOS[5] if x != 5 else TONOS[0])
    for x in (4, 5, 6):
        px(x, 26, TONOS[1])
    for x in range(0, 4):                                         # nariz
        px(x, 30, TONOS[2])
        px(x, 31, TONOS[1])
    px(2, 32, TONOS[0]); px(3, 32, TONOS[0]); px(0, 32, TONOS[1]); px(1, 32, TONOS[1])
    px(0, 33, TONOS[0]); px(0, 34, TONOS[0])
    for x, y in ((3, 35), (5, 34), (6, 36), (4, 37)):             # bigotes
        px(x, y, TONOS[2])
    for y, ancho in ((38, 6), (39, 7), (40, 7), (41, 6), (42, 5)):     # boca abierta
        for x in range(ancho):
            px(x, y, TONOS[0] if y < 42 else TONOS[1])
    px(5, 38, TONOS[6]); px(5, 39, TONOS[6]); px(5, 40, TONOS[5])      # colmillos
    # cano de bronce
    d.rectangle((CX - 4, 39, CX + 3, 45), fill=BRONCE[0])
    d.rectangle((CX - 3, 39, CX + 2, 44), fill=BRONCE[2])
    d.line((CX - 2, 39, CX - 2, 44), fill=BRONCE[3])
    d.line((CX + 2, 39, CX + 2, 44), fill=BRONCE[1])
    d.line((CX - 4, 43, CX + 3, 43), fill=BRONCE[3])
    d.line((CX - 4, 44, CX + 3, 44), fill=BRONCE[1])
    d.rectangle((CX - 2, 45, CX + 1, 45), fill=(20, 16, 18))
    return im


def agua():
    """4 cuadros en fila: el chorro, que se afina al caer y brilla a ratos, y la salpicadura con su onda"""
    w, h = 32, CAE + 6
    im = Image.new("RGBA", (w * 4, h))
    for k in range(4):
        d = ImageDraw.Draw(im)
        o = w * k + w // 2
        rng = random.Random(40 + k)
        for y in range(CAE):
            f = (y - k * 3) % 12
            a = 215 if y < CAE - 6 else 190
            d.point((o - 2, y), fill=(*AGUA[1], a) if y < 8 or f in (0, 1, 2, 3) else (0, 0, 0, 0))
            d.point((o - 1, y), fill=(*(AGUA[3] if f in (4, 5, 6) else AGUA[2]), a))
            d.point((o, y), fill=(*(AGUA[2] if f in (9, 10) else AGUA[1]), a))
            d.point((o + 1, y), fill=(*AGUA[0], a) if y < 14 or f in (6, 7, 8, 9) else (0, 0, 0, 0))
        r = 4 + k * 2                                            # onda que se abre
        for s in (-1, 1):
            d.line((o + s * r, CAE + 1, o + s * (r + 2), CAE + 1), fill=(*AGUA[2], 230 - k * 45))
        d.line((o - 4, CAE, o + 3, CAE), fill=(*AGUA[3], 235))
        d.line((o - 3, CAE + 1, o + 2, CAE + 1), fill=(*AGUA[2], 220))
        for _ in range(5):
            x, y = rng.randint(-7, 6), rng.randint(1, 6)
            d.point((o + x, CAE - y), fill=(*AGUA[rng.choice((2, 3))], 220))
    return im


if __name__ == "__main__":
    for n, im in (("leon", dibuja()), ("agua", agua())):
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / f"mascaron_{n}.png")
