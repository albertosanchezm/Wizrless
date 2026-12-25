"""Fondos de la escuela: uno por estancia, en dos planos (lejos y cerca), y columnas de primer plano.

Pixel nativo y paleta Castillo; el juego los amplia x4 (scripts/escuela_fondos.gd). Cada fondo se dibuja a la medida
de su sala (data/levels/escuela_fase1.json), con un margen a los lados para el parallax, y con el suelo en el borde
de abajo. El juego los oscurece: aqui van a plena luz.

    python tools/artgen/pixel/escuela_fondos.py [sala ...]     -> assets/environment/escuela_fondos/
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from castle_palette import ramp  # noqa: E402
from muros import LADRI, MAMPO, SILLAR, bloque, mezcla, pano, reparte, tono_al_azar  # noqa: E402

RAIZ = Path(__file__).resolve().parents[3]
OUT = RAIZ / "assets/environment/escuela_fondos"
K = (20, 12, 12)
S0 = ramp("sombra_profunda")[0]
P, M, A, H, X, L, V = (ramp(n) for n in ("piedra", "madera", "argamasa", "hierro", "oxido", "luz", "musgo"))
R = ramp("estandarte")[0]
R2, R0 = mezcla(R, X[1], .35), mezcla(R, K, .5)
N = [(16, 17, 32), (24, 28, 50), (36, 43, 72), (58, 68, 104), (104, 118, 156), (170, 182, 208)]   # noche
ORO = [mezcla(X[0], K, .4), X[0], X[1], mezcla(X[1], L[0], .5), L[1]]
MARGEN = {"lejos": 0.25, "cerca": 0.10}      # parte del ancho de la sala que se desplaza cada plano


class Lienzo:
    def __init__(s, w, h, semilla):
        s.w, s.h = w, h
        s.a = np.zeros((h, w, 4), np.uint8)
        s.r = random.Random(semilla)

    def px(s, x, y, c, al=255):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.a[y, x] = (*c, al)

    def rect(s, x0, y0, x1, y1, c, al=255):
        x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(s.w, int(x1)), min(s.h, int(y1))
        if x1 > x0 and y1 > y0:
            s.a[y0:y1, x0:x1] = (*c, al)

    def marco(s, x0, y0, x1, y1, c):
        s.rect(x0, y0, x1, y0 + 1, c); s.rect(x0, y1 - 1, x1, y1, c)
        s.rect(x0, y0, x0 + 1, y1, c); s.rect(x1 - 1, y0, x1, y1, c)

    def linea(s, x0, y0, x1, y1, c, g=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            for q in range(g):
                s.px(x + (q if abs(y1 - y0) >= abs(x1 - x0) else 0), y + (0 if abs(y1 - y0) >= abs(x1 - x0) else q), c)

    def pega(s, a, x, y):
        """pega un paño RGB o RGBA en (x, y) recortando"""
        h, w = a.shape[:2]
        for sy in range(max(0, -y), min(h, s.h - y)):
            sx0, sx1 = max(0, -x), min(w, s.w - x)
            if sx1 <= sx0:
                return
            fila = a[sy, sx0:sx1]
            if a.shape[2] == 3:
                s.a[y + sy, x + sx0:x + sx1, :3] = fila
                s.a[y + sy, x + sx0:x + sx1, 3] = 255
            else:
                m = fila[:, 3] > 0
                s.a[y + sy, x + sx0:x + sx1][m] = fila[m]

    def muro(s, rampa, hiladas, sillares, y0=0, y1=None, musgo=0.2):
        y1 = s.h if y1 is None else y1
        p = pano(256, 256, rampa, s.r, hiladas, sillares, musgo)
        rep = np.tile(p, ((y1 - y0) // 256 + 1, s.w // 256 + 1, 1))[:y1 - y0, :s.w]
        s.pega(rep, 0, y0)

    def oscurece(s, y0, y1, desde, hasta):
        """sombra vertical en escalones de 4 px, con el borde tramado"""
        for y in range(max(0, y0), min(s.h, y1)):
            t = desde + (hasta - desde) * (y - y0) / max(1, y1 - y0)
            for par in (0, 1):
                q = round((t * 8 + (0.5 if (y + par) % 2 else 0)) // 1) / 8
                s.a[y, par::2, :3] = (s.a[y, par::2, :3] * (1 - q) + np.array(S0) * q).astype(np.uint8)

    def disco(s, cx, cy, r, c, al=255):
        for y in range(int(cy - r), int(cy + r) + 1):
            m = r * r - (y - cy) ** 2
            if m >= 0:
                d = math.sqrt(m)
                s.rect(math.ceil(cx - d), y, math.floor(cx + d) + 1, y + 1, c, al)

    def aro(s, cx, cy, r, c, g=1):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = math.hypot(x - cx, y - cy)
                if r - g < d <= r:
                    s.px(x, y, c)


# ------------------------------------------------------------------------------------------ piezas de arquitectura
def dentro_arco(x, y, cx, base, w, h, punta):
    """punto dentro de un hueco de ancho w y alto h apoyado en base, con arco de medio punto o apuntado"""
    m = w / 2
    dx = abs(x + .5 - cx)
    if dx > m or y >= base or y < base - h:
        return False
    if punta:
        alto = m * 1.45                       # arranque del arco apuntado
        rr = (alto * alto + m * m) / (2 * m)
        ya = base - h + alto
        if y >= ya:
            return True
        return (dx + rr - m) ** 2 + (ya - y) ** 2 <= rr * rr
    ya = base - h + m
    return y >= ya or dx * dx + (ya - y) ** 2 <= m * m


def hueco(l, cx, base, w, h, punta=False, relleno=None, marco=P, g=5):
    """hueco con dovelas; relleno(x, y) da el color de dentro o None para dejarlo como esta"""
    for y in range(int(base - h - g - 1), int(base)):
        for x in range(int(cx - w / 2 - g - 1), int(cx + w / 2 + g + 2)):
            if dentro_arco(x, y, cx, base, w, h, punta):
                if relleno:
                    c = relleno(x, y)
                    if c is not None:
                        l.px(x, y, c)
            elif dentro_arco(x, y, cx, base, w + 2 * g, h + g, punta):
                borde = dentro_arco(x, y, cx, base, w + 2, h + 1, punta)
                fuera = not dentro_arco(x, y, cx, base, w + 2 * g - 2, h + g - 1, punta)
                ang = math.atan2(base - h + w / 2 - y, x - cx) if y < base - h + w / 2 else (base - y) / 11.0
                junta = (ang * (5.2 if y < base - h + w / 2 else 1)) % 1.0 < .11
                c = marco[1] if borde else marco[4] if fuera and x > cx else marco[1] if fuera else marco[3]
                l.px(x, y, marco[0] if junta or (fuera and x < cx and borde) else c)


def cielo(l, luna=None):
    r = random.Random(l.w)
    est = {(r.randint(0, l.w), r.randint(0, l.h)) for _ in range(l.w * l.h // 160)}

    def f(x, y):
        if luna and math.hypot(x - luna[0], y - luna[1]) < luna[2]:
            return N[5] if (x * 3 + y * 5) % 11 else N[4]
        if (x, y) in est:
            return N[5] if (x + y) % 3 else N[4]
        t = y / l.h * 2.2 + ((x + y) % 2) * .35
        return N[1] if t < .8 else N[2]
    return f


def vidriera(l, cx, base, w, h, punta=True, tono=None, luna=None):
    """ventana con cielo, parteluz y emplomado; con tono, vidrio de color en el centro"""
    c = cielo(l, luna)

    def f(x, y):
        dx = x - int(cx)
        if dx == 0 or (w > 34 and abs(dx) == int(w / 3.2)):
            return H[1]
        if (base - y) % 26 == 0:
            return H[0]
        if (dx + (y // 2)) % 13 == 0 and tono:
            return H[0]
        if tono and base - h * .8 < y < base - 12:
            q = (dx // 5 + y // 9) % 4
            return (tono[0], tono[1], mezcla(tono[0], N[3], .5), N[3])[q]
        return c(x, y)
    hueco(l, cx, base, w, h, punta, f)
    x0, x1 = int(cx - w / 2 - 7), int(cx + w / 2 + 8)
    l.rect(x0, base, x1, base + 4, P[3]); l.rect(x0, base, x1, base + 1, P[5]); l.rect(x0, base + 4, x1, base + 5, K)


def columna(l, cx, y0, y1, w, rampa=P, capitel=True, haz=1, tambor=26, base=True):
    """fuste redondo con sombreado por bandas; haz > 1 lo hace de varias cañas"""
    x0 = int(cx - w / 2)
    for i in range(w):
        t = (i + .5) / w
        if haz > 1:
            t = (t * haz) % 1.0
        luz = math.sin(math.pi * min(1, max(0, (t - .08) * .92))) * .75 + t * .3
        k = max(0, min(4, int(luz * 4.6)))
        l.rect(x0 + i, y0, x0 + i + 1, y1, rampa[k])
        if 0 < k < 4:            # trama entre bandas
            for y in range(int(y0) + i % 2, int(y1), 2):
                if l.r.random() < .16:
                    l.px(x0 + i, y, rampa[k - 1 if l.r.random() < .6 else k + 1])
    l.rect(x0, y0, x0 + 1, y1, K)
    if tambor:
        y = y1 - tambor + l.r.randint(-4, 4)
        while y > y0 + 6:
            l.rect(x0, y, x0 + w, y + 1, rampa[0])
            y -= tambor + l.r.randint(-5, 5)

    def moldura(yy, alto, saliente, c):
        l.rect(x0 - saliente, yy, x0 + w + saliente, yy + alto, rampa[c])
        l.rect(x0 - saliente, yy, x0 + w + saliente, yy + 1, rampa[min(5, c + 2)])
        l.rect(x0 - saliente, yy + alto - 1, x0 + w + saliente, yy + alto, rampa[max(0, c - 2)])
        l.rect(x0 - saliente, yy, x0 - saliente + 2, yy + alto, rampa[max(0, c - 2)])
    e = max(3, w // 5)
    if capitel:
        moldura(y0, 5, e + 2, 3)
        moldura(y0 + 5, 7, e, 2)
        moldura(y0 + 12, 3, 1, 3)
    if base:
        moldura(y1 - 9, 9, e + 2, 2)
        moldura(y1 - 14, 5, e - 1, 3)


def arqueria(l, xs, yarr, w, alto, rampa=P, punta=True, grosor=7, tapa=True):
    """arcos entre columnas consecutivas; tapa rellena de sillar por encima"""
    relleno = pano(256, 128, rampa if len(rampa) == 6 and rampa is not P else SILLAR, l.r,
                   (6, 8) if rampa is LADRI else (9, 13), (13, 18) if rampa is LADRI else (14, 26))
    for a, b in zip(xs, xs[1:]):
        cx, luz = (a + b) / 2, b - a - w
        for y in range(0 if tapa else max(0, int(yarr - alto - grosor)), int(yarr)):
            for x in range(int(a), int(b)):
                d = dentro_arco(x, y, cx, yarr, luz, alto, punta)
                if d:
                    continue
                e = dentro_arco(x, y, cx, yarr, luz + 2 * grosor, alto + grosor, punta)
                if e:
                    i = dentro_arco(x, y, cx, yarr, luz + 4, alto + 2, punta)
                    ang = math.atan2(yarr - y, x - cx) * 7 % 1.0 < .1
                    l.px(x, y, rampa[0] if ang else rampa[1] if i else rampa[4] if x > cx else rampa[3])
                elif tapa:
                    l.px(x, y, tuple(int(v) for v in relleno[y % 128, x % 256]))


def vigas(l, y, alto=9, cada=74, tornapunta=True):
    """viga maestra con cabezas y tornapuntas"""
    l.rect(0, y, l.w, y + alto, M[2]); l.rect(0, y, l.w, y + 1, M[4]); l.rect(0, y + alto - 2, l.w, y + alto, M[0])
    for _ in range(l.w // 9):
        x = l.r.randint(0, l.w); yy = l.r.randint(y + 2, y + alto - 4)
        l.rect(x, yy, x + l.r.randint(5, 14), yy + 1, M[1] if l.r.random() < .6 else M[3])
    for x in range(cada // 2, l.w, cada):
        l.rect(x - 5, 0, x + 5, y + alto + 3, M[2]); l.rect(x + 3, 0, x + 5, y + alto + 3, M[3])
        l.rect(x - 5, 0, x - 4, y + alto + 3, M[0]); l.rect(x - 5, y + alto + 1, x + 5, y + alto + (20 if tornapunta else 3), M[2] if tornapunta else M[0])
        if tornapunta:
            for q in range(18):
                for lado in (-1, 1):
                    xx = x + lado * (4 + 18 - q)
                    l.rect(xx - 3, y + alto + q, xx + 3, y + alto + q + 1, M[2])
                    l.px(xx + 2, y + alto + q, M[3]); l.px(xx - 3, y + alto + q, M[0])


def poste(l, x, y0, y1, w=9):
    l.rect(x, y0, x + w, y1, M[2]); l.rect(x + w - 2, y0, x + w, y1, M[3]); l.rect(x, y0, x + 1, y1, M[0])
    for _ in range(int((y1 - y0) / 14)):
        y = l.r.randint(int(y0), int(y1) - 6); q = l.r.randint(2, w - 3)
        l.rect(x + q, y, x + q + 1, y + l.r.randint(4, 12), M[1])


def panel(l, y0, y1, ancho=30, rampa=M):
    """zocalo de cuarterones"""
    l.rect(0, y0, l.w, y1, rampa[2])
    l.rect(0, y0, l.w, y0 + 3, rampa[3]); l.rect(0, y0, l.w, y0 + 1, rampa[4]); l.rect(0, y0 + 3, l.w, y0 + 4, rampa[0])
    for x in range(0, l.w, ancho):
        l.rect(x, y0 + 4, x + 1, y1, rampa[0]); l.rect(x + 1, y0 + 4, x + 2, y1, rampa[3])
        l.rect(x + 5, y0 + 9, x + ancho - 4, y1 - 7, rampa[1])
        l.rect(x + 5, y0 + 9, x + ancho - 4, y0 + 10, rampa[0]); l.rect(x + 5, y0 + 9, x + 6, y1 - 7, rampa[0])
        l.rect(x + 5, y1 - 8, x + ancho - 4, y1 - 7, rampa[4]); l.rect(x + ancho - 5, y0 + 9, x + ancho - 4, y1 - 7, rampa[3])
    l.rect(0, y1 - 4, l.w, y1, rampa[1]); l.rect(0, y1 - 4, l.w, y1 - 3, rampa[3])


def yeso(l, y0, y1):
    """revoco viejo con desconchones que dejan ver la piedra"""
    base = mezcla(A[1], P[2], .4)
    luz, som = mezcla(A[2], P[3], .35), mezcla(A[0], P[1], .5)
    m = np.zeros((l.h, l.w), bool)
    for _ in range(l.w // 55 + 1):
        cx, cy = l.r.randint(0, l.w), l.r.randint(y0, y1)
        for _ in range(14):
            x, y, w, h = cx + l.r.randint(-18, 12), cy + l.r.randint(-10, 8), l.r.randint(5, 17), l.r.randint(3, 8)
            m[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = True
    for y in range(max(0, y0), y1):
        for x in range(l.w):
            if m[y, x]:
                if y > 0 and not m[y - 1, x]:
                    l.px(x, y, K)
                elif y + 1 < l.h and not m[y + 1, x]:
                    l.px(x, y, luz)
                continue
            l.px(x, y, base)
    for _ in range(l.w * (y1 - y0) // 130):
        x, y = l.r.randint(0, l.w - 1), l.r.randint(y0, y1 - 1)
        if not m[y, x]:
            c = luz if l.r.random() < .45 else som
            for q in range(l.r.randint(2, 9)):
                if x + q < l.w and not m[y, x + q]:
                    l.px(x + q, y, c)


def libreria(l, x, y0, y1, w, tarros=False):
    l.rect(x, y0, x + w, y1, M[0]); l.rect(x, y0, x + 3, y1, M[2]); l.rect(x + w - 3, y0, x + w, y1, M[3])
    l.rect(x - 2, y0 - 4, x + w + 2, y0 + 1, M[3]); l.rect(x - 2, y0 - 4, x + w + 2, y0 - 3, M[4])
    lomos = [R, M[3], V[1], P[2], X[0], N[2], A[1], mezcla(R, M[1], .4), L[0]]
    y = y1 - 5
    while y - 17 > y0:
        l.rect(x + 3, y, x + w - 3, y + 2, M[3]); l.rect(x + 3, y + 2, x + w - 3, y + 3, K)
        q = x + 4
        while q < x + w - 8:
            if tarros:
                c = l.r.choice([V[1], X[0], A[2], P[3], N[3]])
                l.rect(q, y - 9, q + 6, y, c); l.rect(q + 4, y - 8, q + 5, y - 1, mezcla(c, L[1], .4))
                l.rect(q + 1, y - 11, q + 5, y - 9, M[4]); q += l.r.randint(8, 11)
                continue
            if l.r.random() < .12:
                q += l.r.randint(3, 7)
                continue
            n, h, c = l.r.randint(2, 4), l.r.randint(9, 14), l.r.choice(lomos)
            l.rect(q, y - h, q + n, y, c); l.rect(q + n - 1, y - h, q + n, y, mezcla(c, L[0], .25))
            l.rect(q, y - h + 3, q + n, y - h + 4, ORO[2]); l.rect(q, y - h, q + 1, y, mezcla(c, K, .4))
            q += n
        y -= 18


def tapiz(l, cx, y0, w, h, fondo=R, signo=0):
    x0 = int(cx - w / 2)
    l.rect(x0 - 4, y0 - 3, x0 + w + 4, y0, M[3]); l.rect(x0 - 4, y0 - 3, x0 + w + 4, y0 - 2, M[4])
    osc, cla = mezcla(fondo, K, .4), mezcla(fondo, L[0], .18)
    for i in range(w):
        pliegue = math.sin(i / w * math.pi * 5)
        c = osc if pliegue < -.45 else cla if pliegue > .7 else fondo
        fin = y0 + h + (abs(i - w // 2) * -10 // w) + 5
        l.rect(x0 + i, y0, x0 + i + 1, fin, c); l.rect(x0 + i, fin - 2, x0 + i + 1, fin, ORO[2])
    l.rect(x0 + 2, y0, x0 + 3, y0 + h - 2, ORO[1]); l.rect(x0 + w - 3, y0, x0 + w - 2, y0 + h - 2, ORO[2])
    cy, q = y0 + h * .42, w * .27
    l.aro(cx, cy, q, ORO[3], 1 if w < 34 else 2)
    if signo == 0:
        l.linea(cx - q * .7, cy + q * .5, cx + q * .7, cy + q * .5, ORO[3])
        l.linea(cx - q * .7, cy + q * .5, cx, cy - q * .75, ORO[3]); l.linea(cx + q * .7, cy + q * .5, cx, cy - q * .75, ORO[3])
    else:
        l.linea(cx, cy - q, cx, cy + q, ORO[3]); l.linea(cx - q, cy, cx + q, cy, ORO[3])
        l.disco(cx, cy, 2, ORO[4])


def retrato(l, cx, cy, w, h):
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    l.rect(x0 - 4, y0 - 4, x0 + w + 4, y0 + h + 4, ORO[1]); l.marco(x0 - 4, y0 - 4, x0 + w + 4, y0 + h + 4, ORO[0])
    l.rect(x0 - 3, y0 - 3, x0 + w + 3, y0 - 2, ORO[3]); l.rect(x0 + w + 2, y0 - 3, x0 + w + 3, y0 + h + 3, ORO[3])
    l.rect(x0, y0, x0 + w, y0 + h, mezcla(S0, M[1], .4)); l.marco(x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1, K)
    c = l.r.choice([R0, V[0], N[1], P[1], M[1]])
    for y in range(int(h * .55), h):                        # hombros y capucha, sin rostro
        m = min(w / 2 - 2, 5 + (y - h * .55) * .9)
        l.rect(cx - m, y0 + y, cx + m, y0 + y + 1, c)
    l.disco(cx, y0 + h * .42, w * .23, mezcla(c, L[0], .18)); l.disco(cx, y0 + h * .46, w * .15, K)
    l.rect(cx - 1, y0 + h - 9, cx + 1, y0 + h - 6, ORO[3])
    l.rect(cx - 5, y0 + h + 1, cx + 5, y0 + h + 3, ORO[4])


def puerta_celda(l, cx, base):
    def f(x, y):
        dx = x - int(cx)
        if (base - y) in (10, 11, 34, 35):
            return H[1]
        if abs(dx) < 6 and 26 < base - y - 14 < 36:
            return K if dx % 3 else H[1]
        return M[0] if dx % 6 == 0 else M[2] if dx % 6 < 4 else M[3]
    hueco(l, cx, base, 32, 60, False, f, g=6)
    l.rect(cx + 9, base - 27, cx + 12, base - 22, ORO[2])


def cadena(l, x, y0, y1):
    for y in range(int(y0), int(y1)):
        if (y // 3) % 2:
            l.px(x, y, H[1])
        else:
            l.px(x - 1, y, H[1]); l.px(x + 1, y, H[0])


def lampara(l, cx, y0, y, w=46):
    """corona de velas colgada de una cadena"""
    cadena(l, cx, y0, y - 12)
    l.linea(cx, y - 12, cx - w // 2, y, H[1]); l.linea(cx, y - 12, cx + w // 2, y, H[1])
    l.rect(cx - w // 2, y, cx + w // 2 + 1, y + 4, H[0]); l.rect(cx - w // 2, y, cx + w // 2 + 1, y + 1, X[1])
    for x in range(int(cx - w // 2 + 2), int(cx + w // 2), 8):
        l.rect(x, y - 6, x + 3, y, L[0]); l.px(x + 1, y - 7, L[2]); l.px(x + 1, y - 8, L[2]); l.px(x + 1, y - 9, X[1])


def estatua(l, cx, base, h=62):
    """mago encapuchado de piedra sobre su peana, con las manos juntas y el baculo al lado"""
    t = [P[0], P[1], P[2], P[3], P[4], P[5]]
    l.rect(cx - 15, base - 12, cx + 16, base, t[2]); l.rect(cx - 15, base - 12, cx + 16, base - 10, t[4])
    l.rect(cx - 10, base - 8, cx + 11, base - 3, t[1])
    y0, alto = base - h, h - 12
    for y in range(alto):
        q = y / alto
        if q < .24:                                     # capucha en punta
            m = 1.5 + 6 * math.sin(min(1, q / .2) * math.pi / 2)
        elif q < .34:
            m = 6 + (q - .24) * 50                      # hombros
        elif q < .6:
            m = 11 - (q - .34) * 8
        else:
            m = 9 + (q - .6) * 9                        # vuelo de la tunica
        for x in range(int(cx - m), int(cx + m) + 1):
            u = (x - cx + m) / (2 * m)
            k = 1 if u < .22 else 2 if u < .5 else 3 if u < .82 else 4
            if q > .6 and (x - cx) % 5 == 0:            # pliegues
                k = 1
            l.px(x, y0 + y, t[k])
    cy = y0 + int(alto * .17)
    for y in range(-5, 6):
        m = 3.6 * math.sqrt(1 - (y / 6) ** 2)
        l.rect(cx - m, cy + y, cx + m + 1, cy + y + 1, K)
    ym = y0 + int(alto * .46)                           # mangas que se juntan
    for i in range(9):
        l.rect(cx - 9 + i, ym - 4 + i // 2, cx - 7 + i, ym + 4, t[1]); l.rect(cx + 7 - i, ym - 4 + i // 2, cx + 9 - i, ym + 4, t[4 if i < 3 else 3])
    l.rect(cx - 2, ym, cx + 3, ym + 3, t[5])
    l.rect(cx + 14, y0 + 4, cx + 16, base - 12, t[4]); l.rect(cx + 14, y0 + 4, cx + 15, base - 12, t[2])
    l.disco(cx + 15, y0 + 2, 4, t[2]); l.disco(cx + 16, y0 + 1, 2, t[5])


def barril(l, cx, cy, r):
    l.disco(cx, cy, r, K); l.disco(cx, cy, r - 1, H[1]); l.disco(cx, cy, r - 3, M[1])
    for x in range(int(cx - r + 4), int(cx + r - 3)):
        m = math.sqrt(max(0, (r - 4) ** 2 - (x - cx) ** 2))
        l.rect(x, cy - m, x + 1, cy + m, M[0] if (x - int(cx)) % 6 == 0 else M[3] if x > cx + r * .3 else M[2])
    l.rect(cx - r + 5, cy - 2, cx + r - 4, cy + 1, M[1]); l.rect(cx - 1, cy + r * .45, cx + 2, cy + r * .45 + 4, ORO[2])


def cazo(l, cx, y, r):
    l.rect(cx, y, cx + 1, y + 6, H[1])
    for q in range(r + 2):
        m = math.sqrt(max(0, r * r - (q * .95) ** 2))
        l.rect(cx - m, y + 6 + q, cx + m, y + 7 + q, X[0] if q else ORO[3])
        l.px(int(cx + m * .5), y + 6 + q, X[1]); l.px(int(cx - m), y + 6 + q, M[0])


def jamon(l, cx, y):
    l.rect(cx, y, cx + 1, y + 5, H[1])
    for q in range(19):
        m = 1.5 + 4.5 * math.sin(min(1, q / 15) * math.pi * .75)
        l.rect(cx - m, y + 5 + q, cx + m, y + 6 + q, mezcla(R, M[2], .55)); l.px(int(cx + m) - 1, y + 5 + q, X[1])
        l.px(int(cx - m), y + 5 + q, M[0])


RUNAS = ["100 110 101 100 100", "111 101 111 101 101", "010 111 010 010 010", "101 101 010 101 101", "110 100 110 001 110",
         "010 101 010 101 010", "100 100 111 001 001", "111 010 010 010 111", "001 011 101 001 001", "101 111 101 101 010"]


def runa(l, x, y, n, c, e=2):
    for j, f in enumerate(RUNAS[n % len(RUNAS)].split()):
        for i, b in enumerate(f):
            if b == "1":
                l.rect(x + i * e, y + j * e, x + i * e + e, y + j * e + e, c)


def reparto(w, cada, fase=0.0):
    """posiciones cada tantos px, contadas desde el centro (asi casan los dos planos) y cubriendo los bordes"""
    n = int(w / 2 / cada) + 2
    return [int(w / 2 + (i + fase) * cada) for i in range(-n, n + 1) if -cada <= w / 2 + (i + fase) * cada <= w + cada]


def nervios(l, xs, y, alto, c=P):
    """arranques de boveda: nervios que suben de cada columna y se cruzan"""
    for a, b in zip(xs, xs[1:]):
        for g in range(4):
            for lado in (0, 1):
                for i in range(b - a):
                    t = i / (b - a)
                    yy = y - alto * math.sin(t * math.pi / 2) if not lado else y - alto * math.sin((1 - t) * math.pi / 2)
                    l.px(a + i, int(yy) + g, c[(4, 3, 2, 0)[g]])


# ---------------------------------------------------------------------------------------------------- estancias
def f_celda(l, c):
    l.muro(MAMPO, (12, 18), (18, 36))
    cx = l.w // 2 + 10
    vidriera(l, cx, 74, 30, 40, False, luna=(cx + 5, 52, 6))
    for x in range(cx - 13, cx + 15, 7):
        l.rect(x, 34, x + 2, 74, H[1]); l.rect(x, 34, x + 1, 74, H[0])
    for x0 in (cx - 95, cx + 70):                       # dias contados en la piedra
        for i in range(9):
            x = x0 + i * 4 + (i // 5) * 4
            l.linea(x, 118 + l.r.randint(-1, 1), x, 128, P[4])
        l.linea(x0 - 1, 127, x0 + 18, 119, P[4])
    for x in (cx - 50, cx + 48):
        l.rect(x - 2, 84, x + 3, 88, H[1]); cadena(l, x, 88, 122); l.aro(x, 126, 5, H[1], 2)
    l.oscurece(0, 40, .7, .1)
    vigas(c, 6, 9, 92)


def f_corredor(l, c):
    l.muro(SILLAR, (10, 15), (18, 34))
    for i, x in enumerate(reparto(l.w, 104)):
        puerta_celda(l, x, l.h)
        runa(l, x - 3, l.h - 82, i, ORO[3])
        l.rect(x + 46, l.h - 92, x + 50, l.h - 74, H[0])
    l.oscurece(0, 60, .75, 0)
    xs = reparto(c.w, 104, .5)
    for x in xs:
        columna(c, x, c.h - 118, c.h, 15, tambor=22)
    arqueria(c, xs, c.h - 118, 15, 44, punta=False)


def f_ventanales(l, c):
    l.muro(SILLAR, (11, 16), (20, 38))
    xs = reparto(l.w, 92)
    for i, x in enumerate(xs):
        vidriera(l, x, l.h - 34, 46, l.h - 74, True, luna=(xs[len(xs) // 2] + 9, 82, 11))
        l.rect(x - 34, l.h - 30, x + 35, l.h, P[2]); l.rect(x - 34, l.h - 30, x + 35, l.h - 28, P[4])
        for q in range(x - 28, x + 26, 18):
            l.rect(q, l.h - 22, q + 14, l.h - 6, P[1]); l.rect(q, l.h - 7, q + 14, l.h - 6, P[4])
    l.oscurece(0, 40, .6, 0)
    xs = reparto(c.w, 92, .5)
    for x in xs:
        columna(c, x, c.h - 178, c.h, 13, haz=3, tambor=0)
    nervios(c, xs, c.h - 178, 60)


def f_dormitorio(l, c):
    l.muro(SILLAR, (9, 13), (14, 26))
    yeso(l, 0, l.h - 40)
    panel(l, l.h - 40, l.h, 26)
    for i, x in enumerate(reparto(l.w, 118)):
        if i % 2 == 0:
            vidriera(l, x, 78, 26, 44, False, luna=(x + 5, 50, 5) if x == l.w // 2 else None)
        else:                                          # percha con tunicas
            l.rect(x - 24, 56, x + 24, 60, M[3]); l.rect(x - 24, 56, x + 24, 57, M[4])
            for q, t in ((-16, N[2]), (0, R), (15, N[2])):
                for y in range(38):
                    m = 3 + y * .13
                    l.rect(x + q - m, 60 + y, x + q + m, 61 + y, mezcla(t, K, .35) if y % 11 == 9 else t)
                    l.px(int(x + q + m) - 1, 60 + y, mezcla(t, L[0], .25)); l.px(x + q - 1, 60 + y, mezcla(t, K, .5))
    vigas(c, 8, 10, 78)
    for x in range(39, c.w, 156):
        poste(c, x - 5, 18, c.h)


def f_lavatorio(l, c):
    l.muro(SILLAR, (10, 14), (16, 30))
    az = [N[1], mezcla(N[2], A[1], .5), mezcla(N[3], A[1], .5), mezcla(N[3], A[2], .5), mezcla(N[4], A[3], .5), L[0]]
    y0 = l.h - 92
    for y in range(y0, l.h, 8):
        for x in range(-(y // 8 % 2) * 4, l.w, 8):
            t = l.r.choices([1, 2, 3], [.25, .55, .2])[0]
            l.rect(x, y, x + 8, y + 8, az[0]); l.rect(x, y, x + 7, y + 7, az[t]); l.rect(x, y, x + 7, y + 1, az[t + 1])
    l.rect(0, y0 - 6, l.w, y0, P[3]); l.rect(0, y0 - 6, l.w, y0 - 5, P[5]); l.rect(0, y0, l.w, y0 + 1, K)
    for x in reparto(l.w, 96):
        hueco(l, x, l.h - 26, 36, 56, False, lambda q, y: az[1] if (q + y) % 9 else az[2])
        l.rect(x - 2, l.h - 62, x + 3, l.h - 56, ORO[2]); l.rect(x - 1, l.h - 56, x + 2, l.h - 26, N[4])
        l.rect(x, l.h - 56, x + 1, l.h - 26, N[5])
        l.rect(x - 20, l.h - 27, x + 21, l.h - 20, P[3]); l.rect(x - 20, l.h - 27, x + 21, l.h - 26, P[5])
        l.rect(x - 17, l.h - 20, x + 18, l.h - 8, P[2])
    for x in reparto(l.w, 192):
        vidriera(l, x, y0 - 26, 34, 74, False)
    c.rect(0, 58, c.w, 63, ORO[1]); c.rect(0, 58, c.w, 59, ORO[3]); c.rect(0, 62, c.w, 63, ORO[0])     # tuberia
    for x in reparto(c.w, 192, .5):
        columna(c, x, 0, c.h, 17, capitel=False)
        c.rect(x + 26, 58, x + 31, c.h - 60, ORO[1]); c.rect(x + 30, 58, x + 31, c.h - 60, ORO[3])
        c.disco(x + 28, 90, 5, R); c.aro(x + 28, 90, 5, X[1])


def f_estudio(l, c):
    l.muro(SILLAR, (10, 14), (16, 30))
    panel(l, l.h - 172, l.h, 40)
    for i, x in enumerate(reparto(l.w, 92)):
        if round((x - l.w / 2) / 92) % 3 == 0:
            vidriera(l, x, l.h - 62, 34, 112, True, luna=(x + 6, l.h - 140, 7) if x == l.w // 2 else None)
        else:
            libreria(l, x - 38, l.h - 150, l.h, 76)
    l.oscurece(0, 70, .7, 0)
    xs = reparto(c.w, 92, .5)[::2]
    vigas(c, c.h - 196, 10, 118, False)
    for x in xs:
        poste(c, x - 6, c.h - 190, c.h, 12)
        c.rect(x - 9, c.h - 8, x + 9, c.h, M[3])


def f_letras(l, c):
    l.muro(SILLAR, (10, 14), (16, 30))
    yeso(l, 40, l.h - 52)
    panel(l, l.h - 52, l.h, 32)
    n = 0
    for i, x in enumerate(reparto(l.w, 104)):
        if i % 2:
            vidriera(l, x, l.h - 74, 32, 84, False)
        else:                                           # lamina con las primeras runas
            y = l.h - 150
            l.rect(x - 36, y, x + 36, y + 66, L[0]); l.marco(x - 36, y, x + 36, y + 66, M[1])
            l.rect(x - 40, y - 4, x + 40, y, M[3]); l.rect(x - 40, y + 66, x + 40, y + 70, M[3])
            for j in range(3):
                for q in range(5):
                    runa(l, x - 30 + q * 13, y + 8 + j * 19, n, R if (n * 7) % 5 == 0 else M[0]); n += 1
    vigas(c, 34, 10, 96)


def f_aula_magna(l, c):
    l.muro(SILLAR, (12, 18), (22, 42))
    m = l.w // 2
    for x in reparto(l.w, 176):
        if abs(x - m) < 90:
            continue
        vidriera(l, x, l.h - 78, 50, 150, True)
    # esfera de los astros, el centro de la sala
    cy = l.h - 158
    l.disco(m, cy, 76, P[1]); l.aro(m, cy, 78, P[4], 4); l.aro(m, cy, 73, ORO[1], 2); l.disco(m, cy, 62, N[1])
    r = random.Random(3)
    for _ in range(90):
        a, d = r.random() * 6.28, r.random() * 60
        l.px(int(m + math.cos(a) * d), int(cy + math.sin(a) * d), N[4] if r.random() < .7 else N[5])
    for q in (22, 40, 61):
        l.aro(m, cy, q, ORO[2])
    for i in range(12):
        a = i / 12 * math.tau
        l.linea(m + math.cos(a) * 63, cy + math.sin(a) * 63, m + math.cos(a) * 71, cy + math.sin(a) * 71, ORO[3])
    for d, a, t, k in ((22, .7, 5, ORO[3]), (40, 2.6, 6, N[4]), (40, 5.2, 4, R2), (61, 4.0, 5, A[3])):
        l.disco(m + math.cos(a) * d, cy + math.sin(a) * d, t, k)
    l.disco(m, cy, 9, ORO[3]); l.disco(m + 2, cy - 2, 5, ORO[4])
    for i in range(4):                                  # gradas
        y = l.h - 14 * (i + 1)
        l.rect(0, y, l.w, y + 14, M[2 - i // 2]); l.rect(0, y, l.w, y + 2, M[4 - i // 2]); l.rect(0, y + 12, l.w, y + 14, K)
        for x in range(i * 9 % 46, l.w, 46):
            l.rect(x, y + 2, x + 2, y + 13, M[0])
    l.oscurece(0, 70, .7, 0)
    xs = reparto(c.w, 176, .5)
    for x in xs:
        columna(c, x, c.h - 160, c.h, 22, haz=3)
    arqueria(c, xs, c.h - 160, 22, 96, tapa=False)
    for x in reparto(c.w, 352, .5):
        lampara(c, x, 0, 70, 60)


def f_runas(l, c):
    l.muro(MAMPO, (14, 20), (24, 44))
    luz = [mezcla(N[4], (70, 200, 210), .5), mezcla(N[2], (40, 120, 140), .5), (190, 240, 236)]
    n = 0
    for i, x in enumerate(reparto(l.w, 74)):
        if round((x - l.w / 2) / 74) % 4 == 0:                                  # circulo mayor grabado
            cy = l.h - 104
            l.disco(x, cy, 47, P[1]); l.aro(x, cy, 47, P[3], 2); l.aro(x, cy, 41, luz[1]); l.aro(x, cy, 26, luz[1])
            for q in range(8):
                a = q / 8 * math.tau
                runa(l, int(x + math.cos(a) * 33) - 3, int(cy + math.sin(a) * 33) - 5, q, luz[0])
            for q in range(3):
                a, b = q / 3 * math.tau - 1.57, (q + 1) / 3 * math.tau - 1.57
                l.linea(x + math.cos(a) * 25, cy + math.sin(a) * 25, x + math.cos(b) * 25, cy + math.sin(b) * 25, luz[0])
            continue
        h = l.r.randint(120, 146)                       # estelas
        l.rect(x - 22, l.h - h, x + 22, l.h, P[2]); l.rect(x - 22, l.h - h, x + 22, l.h - h + 2, P[4])
        l.rect(x + 19, l.h - h, x + 22, l.h, P[3]); l.rect(x - 22, l.h - h, x - 20, l.h, P[0])
        for q in range((h - 24) // 17):
            viva = l.r.random() < .55
            runa(l, x - 11, l.h - h + 10 + q * 17, n, luz[0] if viva else P[0]); n += 1
            runa(l, x + 5, l.h - h + 10 + q * 17, n * 3 + 1, luz[0] if l.r.random() < .4 else P[0])
    l.oscurece(0, 70, .75, 0)
    xs = reparto(c.w, 148, .5)
    for x in xs:
        columna(c, x, c.h - 156, c.h, 19)
    arqueria(c, xs, c.h - 156, 19, 72)


def f_practicas(l, c):
    l.muro(SILLAR, (11, 16), (18, 36))
    for i, x in enumerate(reparto(l.w, 86)):
        y = l.h - 78
        if i % 2 == 0:                                  # diana quemada
            for q in range(260):
                a, d = l.r.random() * 6.28, abs(l.r.gauss(0, 20))
                l.px(int(x + 9 + math.cos(a) * d), int(y - 8 + math.sin(a) * d), K if d < 24 else S0)
            for d, k in ((25, M[1]), (24, L[0]), (19, R), (14, L[0]), (9, R), (4, L[1])):
                l.disco(x, y, d, k)
            for q in range(26):
                a, d = l.r.random() * 1.8 - 1.4, l.r.randint(6, 22)
                l.disco(x + math.cos(a) * d, y + math.sin(a) * d, l.r.randint(1, 3), K)
            l.rect(x - 2, y + 25, x + 3, l.h, M[2])
        else:                                           # escudo y baculos cruzados
            y = l.h - 118
            l.linea(x - 27, y + 32, x + 27, y - 32, M[3], 3); l.linea(x + 27, y + 32, x - 27, y - 32, M[3], 3)
            l.disco(x + 28, y - 33, 4, N[4]); l.disco(x - 26, y - 33, 4, N[4])
            for q in range(38):
                m = 16 if q < 18 else 16 * math.sqrt(max(0, 1 - ((q - 18) / 20) ** 2))
                l.rect(x - m, y - 18 + q, x + m + 1, y - 17 + q, H[1]); l.rect(x - m + 2, y - 16 + q, x + m - 1, y - 15 + q, R if q < 34 else H[1])
            l.aro(x, y - 2, 8, ORO[3])
    l.oscurece(0, 70, .7, 0)
    vigas(c, c.h - 190, 11, 104)
    for x in range(52, c.w, 208):
        poste(c, x - 6, c.h - 180, c.h, 12)


def f_maestros(l, c):
    l.muro(SILLAR, (10, 14), (18, 32))
    l.rect(0, l.h - 186, l.w, l.h - 48, mezcla(R0, M[1], .3))       # tela de damasco
    for y in range(l.h - 184, l.h - 50, 14):
        for x in range((y // 14 % 2) * 9, l.w, 18):
            for q in range(4):
                l.rect(x - q, y + q, x + q + 1, y + q + 1, mezcla(R0, R, .55)); l.rect(x - q, y + 7 - q, x + q + 1, y + 8 - q, mezcla(R0, R, .55))
    panel(l, l.h - 48, l.h, 34)
    l.rect(0, l.h - 192, l.w, l.h - 186, M[3]); l.rect(0, l.h - 192, l.w, l.h - 191, M[4])
    for i, x in enumerate(reparto(l.w, 74)):
        retrato(l, x, l.h - (118 if i % 2 else 110), 38 if i % 2 else 32, 56 if i % 2 else 44)
    l.oscurece(0, 66, .7, 0)
    for x in reparto(c.w, 148, .25):
        columna(c, x, c.h - 200, c.h, 16, rampa=[M[0], M[1], M[2], M[3], M[4], M[4]], tambor=0)
    c.rect(0, c.h - 208, c.w, c.h - 199, M[2]); c.rect(0, c.h - 208, c.w, c.h - 206, M[4]); c.rect(0, c.h - 201, c.w, c.h - 199, M[0])


def f_galeria(l, c):
    l.muro(SILLAR, (12, 18), (20, 40))
    l.rect(0, 24, l.w, l.h - 30, S0)                    # el vacio del gran salon, al otro lado
    for x in reparto(l.w, 232):
        vidriera(l, x, l.h - 44, 30, 92, True, (R, ORO[2]))
    for x in reparto(l.w, 232, .5):
        l.rect(x - 8, 24, x + 8, l.h - 30, P[0])
    xs = reparto(c.w, 116, .5)
    y = c.h - 40
    for x in range(0, c.w, 12):                         # balaustrada
        for q, m in enumerate([2, 2, 3, 4, 4, 5, 5, 5, 4, 4, 3, 2, 2, 2, 3, 3, 4, 4, 4, 3, 3, 2, 2, 3, 4]):
            c.rect(x + 6 - m, y + 7 + q, x + 6 + m, y + 8 + q, P[2]); c.px(x + 5 + m, y + 7 + q, P[4]); c.px(x + 6 - m, y + 7 + q, P[0])
    c.rect(0, y, c.w, y + 7, P[3]); c.rect(0, y, c.w, y + 1, P[5]); c.rect(0, y + 6, c.w, y + 7, K)
    c.rect(0, c.h - 8, c.w, c.h, P[2]); c.rect(0, c.h - 8, c.w, c.h - 7, P[4])
    for x in xs:
        columna(c, x, c.h - 122, c.h, 18)
    arqueria(c, xs, c.h - 122, 18, 52)


def f_antesala(l, c):
    l.muro(SILLAR, (12, 17), (20, 38))
    for x in reparto(l.w, 200):
        hueco(l, x, l.h - 18, 46, 108, True, lambda q, y: S0 if (q + y) % 4 else P[0])
        estatua(l, x - 2, l.h - 18, 84)
        l.rect(x - 29, l.h - 18, x + 30, l.h, P[2]); l.rect(x - 29, l.h - 18, x + 30, l.h - 16, P[4])
        for q in (-58, 58):
            tapiz(l, x + q, l.h - 146, 34, 92, R, int(q > 0))
    l.oscurece(0, 50, .7, 0)
    xs = reparto(c.w, 200, .5)
    for x in xs:
        columna(c, x, c.h - 128, c.h, 20)
    arqueria(c, xs, c.h - 128, 20, 58, punta=False)


def f_salon(l, c):
    l.muro(SILLAR, (14, 20), (26, 48))
    m = l.w // 2
    for i, x in enumerate(reparto(l.w, 132, .5)):
        if abs(x - m) < 150:
            continue
        vidriera(l, x, l.h - 150, 58, 244, True, (R, ORO[2]) if i % 2 else (N[3], N[4]))
        l.rect(x - 38, l.h - 146, x + 39, l.h - 142, P[3])
    cy = l.h - 312                                       # roseton
    l.disco(m, cy, 92, P[1]); l.aro(m, cy, 94, P[4], 5); l.aro(m, cy, 86, P[2], 4); l.disco(m, cy, 82, H[0])
    for q in range(12):
        a = q / 12 * math.tau
        cx2, cy2 = m + math.cos(a) * 58, cy + math.sin(a) * 58
        l.disco(cx2, cy2, 14, (R, N[3], ORO[2], N[2])[q % 4]); l.disco(cx2 + 3, cy2 - 3, 7, (R2, N[4], ORO[3], N[3])[q % 4])
        l.linea(m + math.cos(a + .26) * 34, cy + math.sin(a + .26) * 34, m + math.cos(a + .26) * 82, cy + math.sin(a + .26) * 82, P[3], 2)
    l.disco(m, cy, 32, P[2]); l.disco(m, cy, 28, N[2]); l.aro(m, cy, 20, ORO[3], 2)
    l.linea(m - 15, cy + 9, m + 15, cy + 9, ORO[4], 2); l.linea(m - 15, cy + 9, m, cy - 17, ORO[4], 2); l.linea(m + 15, cy + 9, m, cy - 17, ORO[4], 2)
    # zocalo con arcos ciegos y el estrado
    y = l.h - 124
    l.rect(0, y - 6, l.w, y, P[3]); l.rect(0, y - 6, l.w, y - 5, P[5]); l.rect(0, y, l.w, y + 1, K)
    for x in range(26, l.w, 52):
        hueco(l, x, l.h - 12, 34, 88, True, lambda q, yy: P[0] if (q * 3 + yy) % 8 else S0, g=4)
    for x in reparto(l.w, 264):
        if x != m:
            tapiz(l, x, l.h - 262, 54, 118, R, 0)
    l.oscurece(0, 150, .8, 0)
    xs = reparto(c.w, 264, .5)
    for x in xs:
        columna(c, x, c.h - 330, c.h, 34, haz=4, tambor=34)
    nervios(c, xs, c.h - 330, 140)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        lampara(c, (a + b) // 2, 0, 190 if i % 2 else 150, 84)


def f_comedor(l, c):
    l.muro(SILLAR, (9, 13), (14, 28))
    yeso(l, 30, l.h - 46)
    panel(l, l.h - 46, l.h, 28)
    for i, x in enumerate(reparto(l.w, 124)):
        if i % 2 == 0:                                  # platero
            for j in range(3):
                y = l.h - 76 - j * 24
                l.rect(x - 42, y, x + 42, y + 3, M[3]); l.rect(x - 42, y, x + 42, y + 1, M[4]); l.rect(x - 42, y + 3, x + 42, y + 4, K)
                for q in range(-34, 40, 17):
                    if l.r.random() < .85:
                        l.disco(x + q, y - 8, 7, A[2]); l.aro(x + q, y - 8, 7, A[3]); l.disco(x + q, y - 8, 3, A[1])
        else:                                           # ventanillo de la cocina, con luz de lumbre
            hueco(l, x, l.h - 62, 50, 54, False, lambda q, y: X[1] if (y + q) % 5 == 0 else X[0] if y > l.h - 90 else M[1])
            l.rect(x - 32, l.h - 62, x + 33, l.h - 56, M[3]); l.rect(x - 32, l.h - 62, x + 33, l.h - 61, M[4])
    vigas(c, 26, 11, 84)


def f_cocina(l, c):
    l.muro(LADRI, (6, 8), (13, 18), musgo=0)
    m = l.w // 2
    for x in reparto(l.w, 170):
        vidriera(l, x, 118, 38, 64, False)
    # campana de la chimenea grande
    for y in range(0, l.h - 150):
        a = 52 + max(0, y - (l.h - 270)) * .85
        l.rect(m - a, y, m + a, y + 1, P[2] if y % 15 else P[0]); l.rect(m + a - 4, y, m + a, y + 1, P[4]); l.rect(m - a, y, m - a + 3, y + 1, P[0])
    a = 52 + 120 * .85
    l.rect(m - a - 8, l.h - 150, m + a + 8, l.h - 138, P[3]); l.rect(m - a - 8, l.h - 150, m + a + 8, l.h - 148, P[5]); l.rect(m - a - 8, l.h - 139, m + a + 8, l.h - 138, K)

    def lumbre(q, y):
        t = (l.h - y) / 90 + abs(q - m) / 190 + ((q * 7 + y * 3) % 5) * .05
        return ORO[4] if t < .16 else ORO[3] if t < .3 else X[1] if t < .48 else X[0] if t < .7 else M[1] if t < .95 else K
    hueco(l, m, l.h, 170, 124, False, lumbre, g=9)
    l.linea(m - 60, l.h - 52, m + 60, l.h - 52, H[1], 2)
    for x in (m - 34, m + 30):
        cadena(l, x, l.h - 100, l.h - 48); l.disco(x, l.h - 38, 13, H[0]); l.rect(x - 15, l.h - 50, x + 16, l.h - 47, H[1])
    for lado in (-1, 1):
        for q in range(150, l.w // 2 - 40, 92):
            libreria(l, m + lado * q - 34 + lado * 36, l.h - 128, l.h - 40, 68, True)
            l.rect(m + lado * q - 40 + lado * 36, l.h - 40, m + lado * q + 40 + lado * 36, l.h - 34, M[4])
    l.oscurece(0, 90, .75, 0)
    xs = reparto(c.w, 220, .5)
    for x in xs:
        columna(c, x, c.h - 270, c.h, 28, rampa=LADRI, tambor=7)
    arqueria(c, xs, c.h - 270, 28, 100, rampa=LADRI, punta=False, tapa=False)
    for a, b in zip(xs, xs[1:]):                         # barra de cobres
        q = (a + b) // 2
        cadena(c, q - 50, 0, 150); cadena(c, q + 50, 0, 150); c.rect(q - 62, 150, q + 63, 153, H[1])
        for i, x in enumerate(range(q - 52, q + 56, 21)):
            cazo(c, x, 153, (7, 10, 8, 11, 7, 9)[i % 6])


def f_hornos(l, c):
    l.muro(LADRI, (6, 8), (13, 18), musgo=0)
    for x in reparto(l.w, 112):
        def brasa(q, y):
            t = (l.h - 26 - y) / 26 + abs(q - x) / 46 + ((q * 5 + y * 3) % 5) * .06
            return ORO[4] if t < .22 else X[1] if t < .55 else X[0] if t < .9 else M[0]
        l.rect(x - 34, l.h - 22, x + 35, l.h, P[2]); l.rect(x - 34, l.h - 22, x + 35, l.h - 20, P[4])
        hueco(l, x, l.h - 26, 42, 40, False, brasa, g=7)
        l.rect(x - 34, l.h - 26, x + 35, l.h - 21, P[3])
        for y in range(0, l.h - 74):                    # tiro
            l.rect(x - 10, y, x + 10, y + 1, LADRI[3] if y % 6 else K); l.rect(x + 8, y, x + 10, y + 1, LADRI[5])
        for q in range(180):                            # hollin
            a = l.r.gauss(0, 11)
            l.px(int(x + a), int(l.h - 74 - abs(l.r.gauss(0, 18))), K)
    l.oscurece(0, 60, .7, 0)
    xs = reparto(c.w, 176, .5)
    for x in xs:
        columna(c, x, c.h - 112, c.h, 22, rampa=LADRI, tambor=7)
    arqueria(c, xs, c.h - 112, 22, 70, rampa=LADRI, punta=False)


def f_despensa(l, c):
    l.muro(MAMPO, (9, 14), (14, 28))
    for i, x in enumerate(reparto(l.w, 98)):
        libreria(l, x - 40, l.h - 134, l.h - (0 if i % 2 else 34), 80, True)
        if i % 2 == 0:                                  # sacos
            for q, k in ((-24, A[2]), (2, A[1]), (25, A[2])):
                for y in range(30):
                    m = 13 - max(0, 12 - y) * .75
                    l.rect(x + q - m, l.h - 30 + y, x + q + m, l.h - 29 + y, k); l.px(int(x + q + m) - 1, l.h - 30 + y, A[3])
                    l.px(int(x + q - m), l.h - 30 + y, A[0])
                l.rect(x + q - 5, l.h - 24, x + q + 5, l.h - 22, M[2])
    l.oscurece(0, 60, .7, 0)
    vigas(c, 24, 10, 90)
    for x in range(20, c.w, 30):
        if (x // 30) % 4 == 3:
            cazo(c, x, 34, 7)
        elif (x // 30) % 4 != 1:
            jamon(c, x, 34)
        else:                                           # ristra de ajos
            for q in range(6):
                c.disco(x + (q % 2) * 3, 40 + q * 5, 3, L[0]); c.px(x + (q % 2) * 3 - 2, 41 + q * 5, A[2])


def f_bodega(l, c):
    l.muro(MAMPO, (9, 15), (13, 28), musgo=1.5)
    for x in reparto(l.w, 208):
        hueco(l, x, l.h, 124, 150, False, lambda q, y: S0 if (q + y) % 3 else K, g=8)
        for j, n in enumerate((3, 2)):
            for q in range(n):
                barril(l, x + (q - (n - 1) / 2) * 38, l.h - 24 - j * 36, 18)
            l.rect(x - n * 20, l.h - 6 - j * 36, x + n * 20, l.h - 3 - j * 36, M[2])
    l.oscurece(0, 90, .75, 0)
    xs = reparto(c.w, 208, .5)
    for x in xs:
        columna(c, x, c.h - 118, c.h, 30, rampa=[A[0], P[0], A[1], P[2], A[2], A[3]], tambor=18)
    arqueria(c, xs, c.h - 118, 30, 88, rampa=[K, A[0], P[1], A[1], A[2], A[3]], punta=False, grosor=9)


def f_tunel(l, c):
    l.rect(0, 0, l.w, l.h, S0)                          # roca viva
    ro = [K, S0, P[0], mezcla(P[0], P[1], .6), P[1], P[2]]
    for y in range(-6, l.h, 17):
        x = -l.r.randint(0, 30)
        while x < l.w:
            w, h = l.r.randint(22, 46), l.r.randint(17, 26)
            t = l.r.choice([2, 3, 3, 4])
            for j in range(h):
                b = int(6 * abs(j / h - .45) ** 1.5 * 4)
                for i in range(b, w - b):
                    k = t + (1 if j < 3 or (i > w - b - 4 and j < h * .6) else -1 if j > h - 6 or i < b + 3 else 0)
                    if (i * 5 + j * 11 + w) % 29 == 0:
                        k -= 1
                    l.px(x + i, y + j, ro[max(0, min(5, k))])
            x += w - 3
    for x in reparto(l.w, 230):                         # bocas de galerias con un farol al fondo
        hueco(l, x, l.h, 60, 76, False, lambda q, y: K, marco=[M[0], M[1], M[2], M[3], M[4]], g=6)
        l.disco(x + 12, l.h - 42, 9, M[0]); l.disco(x + 12, l.h - 42, 5, X[0]); l.disco(x + 12, l.h - 42, 2, L[1])
    l.oscurece(0, 80, .8, 0)
    y = c.h - 190                                       # entibado
    for x in reparto(c.w, 126):
        for q in (-38, 32):
            poste(c, x + q, y, c.h, 11)
        c.rect(x - 52, y - 11, x + 58, y, M[2]); c.rect(x - 52, y - 11, x + 58, y - 9, M[4]); c.rect(x - 52, y - 2, x + 58, y, M[0])
        c.linea(x - 27, y + 22, x - 6, y, M[3], 4); c.linea(x + 31, y + 22, x + 12, y, M[3], 4)


def fachada(c, x0, x1, alto, r):
    """cuerpo del edificio a contraluz, con ventanas encendidas"""
    t = [N[0], mezcla(N[0], P[0], .6), mezcla(N[1], P[0], .7), mezcla(N[2], P[1], .6)]
    y = c.h - alto
    c.rect(x0, y, x1, c.h, t[1]); c.rect(x1 - 2, y, x1, c.h, t[3])
    for q in range(x0, x1, 14):
        c.rect(q, y - 7, q + 8, y, t[1]); c.rect(q, y - 7, q + 8, y - 6, t[3])
    c.rect(x0, y + 5, x1, y + 7, t[3]); c.rect(x0, y + 7, x1, y + 8, t[0])
    for _ in range((x1 - x0) * alto // 260):
        a, b = r.randint(x0, x1 - 9), r.randint(y + 9, c.h - 3)
        c.rect(a, b, a + r.randint(4, 8), b + 1, t[r.choice([0, 2, 2])])
    for a in range(x0 + 20, x1 - 14, 34):
        for b in range(y + 40, c.h - 24, 50):
            viva = r.random() < .3
            hueco(c, a, b, 9, 20, True, (lambda q, yy: H[0] if q == a else ORO[3] if yy > b - 12 else X[1]) if viva
                  else (lambda q, yy: N[0]), marco=[t[0], t[2], t[2], t[2], t[3]], g=2)


def f_huerto(l, c):
    r = random.Random(12)
    fachada(l, -10, 150, 230, r); fachada(l, 150, 260, 140, r); fachada(l, 330, l.w + 10, 104, r)
    # tapia con enredadera y arboles pelados
    t = [N[0], mezcla(N[0], P[0], .7), mezcla(P[0], P[1], .5), P[1], P[2]]
    c.rect(0, c.h - 46, c.w, c.h, t[1]); c.rect(0, c.h - 48, c.w, c.h - 44, t[3])
    for _ in range(c.w // 3):
        a, b = r.randint(0, c.w), r.randint(c.h - 42, c.h - 4)
        c.rect(a, b, a + r.randint(4, 9), b + 1, t[r.choice([0, 2])])
    for _ in range(c.w * 2):
        a = r.randint(0, c.w)
        if (a // 60) % 2:
            c.px(a, c.h - 48 + int(abs(r.gauss(0, 15))), V[r.choice([0, 0, 1])])

    def rama(x, y, ang, n, g):
        for _ in range(n):
            c.rect(x, y, x + g, y + 1, t[0] if r.random() < .5 else t[2])
            x += math.cos(ang); y -= math.sin(ang); ang += r.uniform(-.09, .09)
        if g > 1:
            rama(x, y, ang + r.uniform(.3, .7), int(n * .72), g - 1); rama(x, y, ang - r.uniform(.3, .7), int(n * .72), g - 1)
        elif n > 7:
            rama(x, y, ang + .5, n // 2, 1); rama(x, y, ang - .5, n // 2, 1)
    for x in reparto(c.w, 210):
        rama(x + r.randint(-20, 20), c.h - 1, 1.57, 42, 5)


def f_claustro(l, c):
    r = random.Random(20)
    fachada(l, 40, 210, 168, r); fachada(l, 260, 330, 250, r); fachada(l, 330, l.w - 90, 120, r)
    t = [N[0], mezcla(N[0], P[0], .7), mezcla(P[0], P[1], .5), P[1], P[2], P[3]]
    xs = reparto(c.w, 76, .5)
    c.rect(0, c.h - 148, c.w, c.h - 128, t[2])
    for x in xs:
        columna(c, x, c.h - 82, c.h - 14, 9, rampa=t, tambor=0)
    arqueria(c, xs, c.h - 82, 9, 42, rampa=t)
    c.a[:c.h - 150] = 0
    c.rect(0, c.h - 150, c.w, c.h - 146, t[4]); c.rect(0, c.h - 146, c.w, c.h - 145, K)
    for x in range(0, c.w, 9):                          # tejadillo
        c.rect(x, c.h - 160, x + 8, c.h - 150, t[1]); c.rect(x, c.h - 151, x + 8, c.h - 150, t[3])
    c.rect(0, c.h - 14, c.w, c.h, t[2]); c.rect(0, c.h - 14, c.w, c.h - 12, t[4])
    x = c.w - 34                                        # machon que remata la galeria hacia la arena
    c.a[:, x + 22:] = 0
    y = c.h - 172
    while y < c.h:
        n = c.r.randint(9, 13)
        c.rect(x, y, x + 22, y + n, t[3 if c.r.random() < .5 else 2]); c.rect(x, y, x + 22, y + 1, t[4])
        c.rect(x, y + n - 1, x + 22, y + n, t[0]); c.rect(x + 20, y, x + 22, y + n - 1, t[4]); c.rect(x, y, x + 1, y + n, t[0])
        y += n
    c.rect(x - 3, c.h - 177, x + 25, c.h - 171, t[4]); c.rect(x - 3, c.h - 177, x + 25, c.h - 176, t[5])


# sala -> (dibujo, material de sus muros, primer plano)
SALAS = {
    "N1 Celda": (f_celda, "mamposteria", None), "N2 Corredor de celdas": (f_corredor, "sillar", None),
    "N3 Galería de los ventanales": (f_ventanales, "sillar", None), "N4 Dormitorio común": (f_dormitorio, "sillar", None),
    "N5 Lavatorio": (f_lavatorio, "sillar", None), "N6 Sala de estudio": (f_estudio, "sillar", None),
    "A1 Primeras letras": (f_letras, "sillar", None), "A2-A3 Aula magna": (f_aula_magna, "sillar", "haz"),
    "A4 Aula de runas": (f_runas, "mamposteria", None), "A5 Sala de prácticas": (f_practicas, "sillar", None),
    "A6 Galería de maestros": (f_maestros, "sillar", None), "G1 Galería alta": (f_galeria, "sillar", None),
    "G2 Antesala": (f_antesala, "sillar", None), "G3-G4 Gran salón": (f_salon, "sillar", "haz"),
    "K1 Comedor de servicio": (f_comedor, "sillar", None), "K2 Cocina grande": (f_cocina, "ladrillo", "ladrillo"),
    "K3 Hornos": (f_hornos, "ladrillo", None), "K4 Despensa": (f_despensa, "ladrillo", None),
    "S1 Bodega": (f_bodega, "mamposteria", "sotano"), "S2 Túnel de carros": (f_tunel, "mamposteria", None),
    "T1 Huerto": (f_huerto, "sillar", None), "T2 Claustro": (f_claustro, "sillar", None)}


def frente(tipo, alto):
    """columna de primer plano, de techo a suelo y algo mas: va a contraluz, casi en silueta"""
    osc = [mezcla(S0, K, .5), S0, mezcla(S0, P[0], .6), P[0], mezcla(P[0], P[1], .6), mezcla(P[1], P[2], .3)]
    if tipo == "ladrillo":
        osc = [K, S0, mezcla(S0, LADRI[1], .6), LADRI[1], mezcla(LADRI[1], LADRI[2], .7), LADRI[3]]
    if tipo == "sotano":
        osc = [K, S0, mezcla(S0, A[0], .5), mezcla(S0, A[0], .8), A[0], mezcla(A[0], A[1], .5)]
    w = {"haz": 40, "ladrillo": 40, "sotano": 46}[tipo]
    l = Lienzo(96, alto, 5)
    columna(l, 48, 34, alto, w, rampa=osc, haz=3 if tipo == "haz" else 1, tambor={"haz": 40, "ladrillo": 8, "sotano": 22}[tipo])
    for y in range(34):                                  # arranque de los arcos, que se pierde en el techo
        m = w / 2 + 7 + (34 - y) ** 1.35 * .2
        for x in range(int(48 - m), int(48 + m)):
            t = (x - 48 + m) / (2 * m)
            l.px(x, y, osc[1 if t < .3 else 3 if t < .8 else 4])
    return l


def main():
    d = json.loads((RAIZ / "data/levels/escuela_fase1.json").read_text(encoding="utf8"))
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"lejos": MARGEN["lejos"], "cerca": MARGEN["cerca"], "salas": {}, "frente": {}}
    for n, (sala, (f, mat, fr)) in enumerate(SALAS.items()):
        x0, y0, x1, y1 = d["salas"][sala]
        w, h = (x1 - x0) * 16, (y1 - y0) * 16
        clave = sala.split()[0].lower().replace("-", "_")
        m = {"archivo": clave, "material": mat}
        if fr:
            m["frente"] = "frente_" + clave
        meta["salas"][sala] = m
        if sys.argv[1:] and sala.split()[0] not in sys.argv[1:]:
            continue
        ls = [Lienzo(int(w * (1 + MARGEN[p])) // 2 * 2, h, 100 + n * 2 + i) for i, p in enumerate(("lejos", "cerca"))]
        f(*ls)
        for l, p in zip(ls, ("lejos", "cerca")):
            Image.fromarray(l.a).save(OUT / f"{clave}_{p}.png")
        if fr:
            Image.fromarray(frente(fr, h + 28).a).save(OUT / f"frente_{clave}.png")
    # pared lisa para pasos, huecos de escalera y salas secretas
    r = random.Random(77)
    Image.fromarray(pano(256, 256, SILLAR, r, (11, 16), (18, 36), .3)).save(OUT / "liso.png")
    (OUT / "fondos.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
