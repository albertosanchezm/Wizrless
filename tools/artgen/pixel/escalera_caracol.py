"""Escalera de caracol de piedra (scenes/props/escalera_caracol.tscn), a pixel de juego y guardada x4.

Los peldanos son cunas de sillar que salen de un eje de tambores y dan vueltas a su alrededor. Se dibuja en dos capas,
para que Halbert pase por detras del eje en media vuelta y por delante en la otra media:
- escalera_<alto>_detras.png: la media vuelta del fondo, en sombra;
- escalera_<alto>_delante.png: el eje y la media vuelta de delante.
La geometria es la misma que anda el juego (scripts/props/escalera_caracol.gd): si cambia aqui, cambia alli.

  python tools/artgen/pixel/escalera_caracol.py
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import muros
from puerta import OUT

R = 91                  # radio de los peldanos
EJE = 13                # radio del eje
HUELLA = 4              # alto de cada peldano
CANTO = 13              # grueso de la losa
INCL = 0.14             # la planta se ve un poco desde arriba
ARRIBA = 52             # sitio sobre el primer peldano, para el remate del eje
W = 200
CX = W // 2
S = muros.SILLAR


def tono(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


def p3(phi, r, y):
    """angulo (0 = izquierda, crece hacia delante y a la derecha), radio y alto -> pantalla"""
    return CX - r * math.cos(phi), ARRIBA + y + r * math.sin(phi) * INCL


def peldano(d, phi, dphi, y, luz, rng):
    n = 4
    arco = [phi + dphi * k / n for k in range(n + 1)]
    sup = [p3(a, R, y) for a in arco]
    dentro = [p3(a, EJE - 2, y) for a in (arco[-1], arco[0])]
    f = luz * rng.uniform(0.93, 1.06)
    m = phi + dphi / 2
    # caras radiales que miran hacia aqui
    for a, sg in ((arco[0], -1), (arco[-1], 1)):
        if sg * math.cos(a) > 0.02:
            q = [p3(a, EJE - 2, y), p3(a, R, y), p3(a, R, y + CANTO), p3(a, EJE - 2, y + CANTO)]
            d.polygon(q, fill=tono(S[2], f * 0.8))
            d.line(q[2:], fill=S[0])
    if math.sin(m) > 0:                      # cara de fuera, redondeada: mas clara de frente
        c = f * (0.62 + 0.42 * math.sin(m))
        inf = [(x, v + CANTO) for x, v in sup]
        d.polygon(sup + inf[::-1], fill=tono(S[3], c))
        d.line([(x, v + 2) for x, v in sup], fill=tono(S[1], c))
        d.line([(x, v + CANTO - 2) for x, v in sup], fill=tono(S[2], c * 0.8))
        d.line(inf, fill=S[0])
        if abs(sup[-1][0] - sup[0][0]) > 3:
            d.line((sup[-1][0], sup[-1][1] + 2, sup[-1][0], inf[-1][1]), fill=tono(S[1], c))
    d.polygon(sup + dentro, fill=tono(S[4], f * 0.92))
    d.line([sup[0], dentro[1]], fill=tono(S[1], f))
    if math.sin(m) > 0:
        d.line(sup, fill=tono(S[5], f * 1.12))       # filo gastado, con luz
        d.line([(x, v + 1) for x, v in sup], fill=tono(S[4], f))
    else:
        d.line(sup, fill=tono(S[2], f))


def eje(d, alto, rng):
    """tambores con una moldura que sube enroscada, zocalo y remate de bola sobre el piso de arriba"""
    y0, y1 = 14, ARRIBA + alto
    for y in range(y0, y1):
        for x in range(-EJE, EJE + 1):
            u = x / (EJE + 0.5)
            b = 0.55 + 0.5 * math.cos(math.asin(u) + 0.5)
            t = 3
            v = (y - x * 0.9) % 26                   # la moldura enroscada
            if v < 2:
                t, b = 1, b * 0.9
            elif v < 5:
                t, b = 5, b * 1.02
            elif (y - y0) % 32 == 0:
                t = 1
            d.point((CX + x, y), fill=tono(S[t], b))
        d.point((CX - EJE - 1, y), fill=S[0])
        d.point((CX + EJE + 1, y), fill=S[0])
    for y, h, r, t in ((y0 - 1, 4, EJE + 4, 4), (y0 + 3, 3, EJE + 2, 3), (y1 - 14, 4, EJE + 3, 3), (y1 - 10, 10, EJE + 6, 3)):
        d.rectangle((CX - r, y, CX + r, y + h - 1), fill=tono(S[t], 0.95), outline=S[0])
        d.line((CX - r + 1, y + 1, CX + r - 1, y + 1), fill=tono(S[5], 1.0))
    d.ellipse((CX - 7, 0, CX + 7, 14), fill=tono(S[3], 1.0), outline=S[0])
    d.ellipse((CX - 5, 2, CX + 1, 7), fill=tono(S[4], 1.05))
    d.point((CX - 3, 3), fill=tono(S[5], 1.15))


def escalera(casillas, vueltas=2):
    alto = casillas * 16
    n = alto // HUELLA
    dphi = 2 * math.pi * vueltas / n
    rng = random.Random(casillas)
    capas = [Image.new("RGBA", (W, ARRIBA + alto), (0, 0, 0, 0)) for _ in range(2)]
    pasos = sorted(range(n), key=lambda k: (round(math.sin((k + 0.5) * dphi), 3), k))
    dibujo = [ImageDraw.Draw(c) for c in capas]
    for k in pasos:
        if math.sin((k + 0.5) * dphi) <= 0:
            peldano(dibujo[0], k * dphi, dphi, (k + 1) * HUELLA, 0.78 + 0.12 * math.sin((k + .5) * dphi), rng)
    eje(dibujo[1], alto, rng)
    for k in pasos:
        if math.sin((k + 0.5) * dphi) > 0:
            peldano(dibujo[1], k * dphi, dphi, k * HUELLA, 1.0, rng)
    # sombra que echa cada vuelta sobre el eje
    a = np.asarray(capas[1]).copy()
    pa = alto / vueltas
    for v in range(vueltas):
        yb = int(ARRIBA + pa * (v + 0.25) + R * INCL + CANTO)
        for j in range(14):
            if yb + j < a.shape[0]:
                a[yb + j, CX - EJE:CX + EJE + 1, :3] = a[yb + j, CX - EJE:CX + EJE + 1, :3] * (0.5 + j * 0.035)
    capas[1] = Image.fromarray(a)
    return capas


if __name__ == "__main__":
    for casillas in (21,):
        for im, n in zip(escalera(casillas), ("detras", "delante")):
            im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / f"escalera_{casillas}_{n}.png")
