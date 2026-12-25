"""Altar del Padre (punto de guardado). Pixel art nativo: tile 16 px, Halbert 51 px. Luz de arriba a la derecha.
Genera, por version (A, B, C), las tiras apagado / encendido / emerge a escala nativa. Uso: python altar.py SALIDA"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

W, H, GY = 112, 116, 114            # celda; GY = linea del suelo
def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
K = hx("140c0c")
PIEDRA = [hx(c) for c in ("17101a", "281c2a", "3d2d3b", "584452", "7a6369", "a38b89")]    # roca del Velo
TELA   = [hx(c) for c in ("120c14", "1f1521", "2f212f", "443240", "5f4954", "7d656a")]
HUESO  = [hx(c) for c in ("24161a", "46302f", "6e5148", "9a7c66", "c4a888", "eedcb0")]
ORO    = [hx(c) for c in ("2e1810", "5a3218", "7a4a2a", "a8652e", "cf9a4e", "f2d58c")]
HIERRO = [hx(c) for c in ("140c0c", "2f2a2c", "2f2a2c", "4e4448", "6d6166", "a08e70")]
BRASA  = [hx(c) for c in ("3a1216", "6e1c1a", "a8341f", "dd5f28", "ffa648", "ffe9ae")]
L = np.array([.55, -.68, .48]); L = L / np.linalg.norm(L)

class Altar:
    """Piezas de atras adelante; cada una con volumen propio, contorno oscuro y brillo de la brasa si esta encendido."""
    def __init__(s, brasa=None, fuerza=0.0, radio=46):
        s.c = np.zeros((H, W, 4), np.uint8); s.b, s.f, s.r = brasa, fuerza, radio
    def mask(s, fn):
        im = Image.new("L", (W, H)); fn(ImageDraw.Draw(im)); return np.array(im) > 0
    def pieza(s, m, ramp, vol=6, base=.0, grano=0, plano=False, borde=True, seed=1, frente=1.0):
        d = np.zeros((H, W)); e = m.copy(); p = np.pad(e, 1)
        for _ in range(vol):
            d += e; p = np.pad(e, 1)
            e = e & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        q = np.clip(d / vol, 0, 1); z = np.sqrt(1 - (1 - q) ** 2) * vol
        for _ in range(2):
            zp = np.pad(z, 1, mode="edge")
            z = (zp[1:-1, 1:-1] * 2 + zp[:-2, 1:-1] + zp[2:, 1:-1] + zp[1:-1, :-2] + zp[1:-1, 2:]) / 6
        gy, gx = np.gradient(z); n = np.dstack([-gx, -gy, np.full_like(z, .9)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        t = np.clip((n @ L), 0, 1) * .95 + base
        if plano: t = np.full_like(z, .42 + base)
        idx = np.clip((t * 5.2).astype(int), 0, 4)
        R = random.Random(seed)
        ys, xs = np.nonzero(m)
        if grano:
            for _ in range(int(len(ys) * grano)):
                i = R.randrange(len(ys)); y, x = ys[i], xs[i]
                for k in range(R.randint(1, 3)):
                    if x + k < W and m[y, x + k]: idx[y, x + k] = max(0, min(4, idx[y, x + k] + R.choice((-1, -1, 1))))
        sup = m & ~np.pad(m, ((1, 0), (0, 0)))[:-1]          # canto superior con luz
        idx[sup] = np.minimum(idx[sup] + 1, 5)
        col = np.array(ramp, np.uint8)[idx]
        if s.b and s.f > 0:
            yy, xx = np.mgrid[0:H, 0:W]; dx, dy = s.b[0] - xx, s.b[1] - yy; dist = np.hypot(dx, dy) + 1e-3
            v = np.dstack([dx / dist, dy / dist, np.full_like(dist, .45)]); lam = np.clip((n * v).sum(2), 0, 1.2)
            w = lam * np.clip(1 - dist / s.r, 0, 1) * s.f * frente
            for lim, k in ((.17, 0), (.27, 1), (.40, 2), (.56, 3), (.76, 4)):
                sel = w > lim
                col[sel] = (np.array(BRASA[k]) * .72 + col[sel] * .42).clip(0, 255) if k < 3 else BRASA[k]
        if borde:
            p = np.pad(m, 1); o = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m
            s.c[o] = K + (255,)
        s.c[m, :3] = col[m]; s.c[m, 3] = 255
        return s
    def poly(s, pts, ramp, **k): return s.pieza(s.mask(lambda d: d.polygon([tuple(map(round, p)) for p in pts], fill=255)), ramp, **k)
    def rect(s, x0, y0, x1, y1, ramp, **k): return s.pieza(s.mask(lambda d: d.rectangle([x0, y0, x1, y1], fill=255)), ramp, **k)
    def eli(s, x0, y0, x1, y1, ramp, **k): return s.pieza(s.mask(lambda d: d.ellipse([x0, y0, x1, y1], fill=255)), ramp, **k)
    def tubo(s, pts, rs, ramp, **k):
        def f(d):
            n = 90
            for i in range(n + 1):
                t = i / n; x, y = bez(pts, t); r = rs[0] + (rs[1] - rs[0]) * t
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        return s.pieza(s.mask(f), ramp, **k)
    def px(s, x, y, c, a=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H: s.c[y, x] = tuple(c) + (a,)
    def linea(s, pts, c):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
            for i in range(n + 1): s.px(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, c)
    def img(s): return Image.fromarray(s.c, "RGBA")

def bez(p, t):
    p = [np.array(q, float) for q in p]
    while len(p) > 1: p = [a + (b - a) * t for a, b in zip(p, p[1:])]
    return p[0]
def esp(pts, cx): return [(2 * cx - x, y) for x, y in pts]

def llama(s, cx, by, h, t, ancho=5.0):
    """llama de brasa: lengua ancha que oscila, con nucleo claro y chispas"""
    for capa, (kh, kw, c) in enumerate(((1, 1, BRASA[2]), (.80, .74, BRASA[3]), (.56, .52, BRASA[4]), (.30, .32, BRASA[5]))):
        hh = h * kh * (1 + .07 * math.sin(t * 2 * math.pi + capa))
        for j in range(int(hh)):
            u = j / hh; w = ancho * kw * (math.sin(math.pi * min(1, u * .82 + .24)) ** .9) * (1 - u ** 3)
            o = math.sin(t * 2 * math.pi + u * 4.2) * 2.0 * u
            for x in range(round(cx + o - w), round(cx + o + w) + 1): s.px(x, by - j, c)
    for k in range(4):
        u = (t + k / 4) % 1
        if u < .85: s.px(cx + math.sin(k * 2.4 + u * 5) * (3 + 5 * u), by - h * .7 - u * 20, BRASA[4 if u < .4 else 3 if u < .65 else 2])

def cadena(s, pts, on):
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        c = HIERRO[4] if i % 2 else HIERRO[3]
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if s.c[int(y) + dy, int(x) + dx, 3] == 0 or 1: s.px(x + dx, y + dy, K)
    for i, (x, y) in enumerate(pts): s.px(x, y, HIERRO[5] if i % 3 == 0 else HIERRO[3]); 
def tramo(p, n): return [bez(p, i / (n - 1)) for i in range(n)]

def sello(s, cx, cy, r, on, roto=True):
    """sello de los Siete Fundadores, partido en dos: siete clavos alrededor de un circulo"""
    c = BRASA[3] if on else PIEDRA[0]; c2 = BRASA[4] if on else ORO[2]
    for a in range(0, 360, 4):
        s.px(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), c)
    for k in range(7):
        a = math.radians(-90 + k * 360 / 7); s.px(cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a), c2)
    s.linea([(cx + 1, cy - r - 2), (cx - 1, cy - 3), (cx + 1, cy), (cx - 1, cy + 3), (cx, cy + r + 1)], BRASA[4] if on else K)

def ojos(s, cx, y, sep, on, t=0, alto=2):
    if on is None: return
    c = on
    for x in (cx - sep, cx + sep):
        for j in range(alto): s.px(x, y + j, c); s.px(x + (1 if x > cx else -1), y + j, tuple(int(v * .55) for v in c))

def base(s, cx, a1, a2, seed):
    s.rect(cx - a1, 108, cx + a1, GY, PIEDRA, vol=3, grano=.05, seed=seed)
    s.rect(cx - a2, 102, cx + a2, 107, PIEDRA, vol=3, base=.03, grano=.05, seed=seed + 1)

# ---------------------------------------------------------------- A: el regazo (figura que ofrece la brasa)
def version_a(on, t, ojo):
    cx = 56; s = Altar((cx, 62), on * (1 + .06 * math.sin(t * 2 * math.pi)), 44)
    der = [(cx + 8, 31), (cx + 25, 32), (cx + 30, 15), (cx + 15, 4)]                       # cuernos en creciente
    for p in (der, esp(der, cx)): s.tubo(p, (4.4, .7), HUESO, vol=4, base=-.06)
    for p, q in ((der, 1), (esp(der, cx), -1)):
        for u in (.12, .24, .36, .48):
            x, y = bez(p, u); s.px(x, y - 1, HUESO[1]); s.px(x, y, HUESO[1]); s.px(x + q, y + 1, HUESO[1])
    # manto
    manto = [(cx - 9, 42), (cx - 21, 48), (cx - 27, 62), (cx - 29, 84), (cx + 29, 84), (cx + 27, 62), (cx + 21, 48), (cx + 9, 42)]
    s.poly(manto, TELA, vol=11, grano=.012, base=-.08, frente=.50)
    for x0, x1 in ((-20, -24), (20, 24), (-14, -17), (14, 17)):
        s.linea([(cx + x0, 58), (cx + x1, 83)], TELA[0]); s.linea([(cx + x0 + 1, 59), (cx + x1 + 1, 83)], TELA[3])
    # capucha
    cap = [(cx, 19), (cx + 7, 22), (cx + 12, 30), (cx + 14, 42), (cx + 11, 51), (cx - 11, 51), (cx - 14, 42), (cx - 12, 30), (cx - 7, 22)]
    s.poly([(cx - 8, 44), (cx + 8, 44), (cx + 22, 50), (cx + 17, 58), (cx, 54), (cx - 17, 58), (cx - 22, 50)], TELA, vol=4, base=.06, frente=.55)   # esclavina
    s.poly(cap, TELA, vol=7, base=.05, frente=.7)
    s.poly([(cx, 26), (cx + 5, 29), (cx + 8, 37), (cx + 7, 45), (cx, 50), (cx - 7, 45), (cx - 8, 37), (cx - 5, 29)], [K] * 6, plano=True, frente=0, borde=False)
    s.linea([(cx + 1, 25), (cx + 6, 29), (cx + 9, 37), (cx + 8, 45)], TELA[4]); s.linea([(cx - 1, 25), (cx - 6, 29), (cx - 9, 37), (cx - 8, 45)], TELA[2])
    ojos(s, cx, 38, 3, ojo)
    if on:                                                       # la brasa solo asoma por el borde de la cara
        for x in range(-4, 5): s.px(cx + x, 48 - abs(x) // 2, BRASA[1])
    # bloque con el sello partido
    base(s, cx, 40, 34, 3)
    s.rect(cx - 27, 83, cx + 27, 101, PIEDRA, vol=6, grano=.05, seed=8)
    for x in (cx - 21, cx + 21): s.linea([(x, 86), (x, 99)], PIEDRA[1]); s.linea([(x + 1, 86), (x + 1, 99)], PIEDRA[4])
    sello(s, cx, 93, 7, on)
    s.rect(cx - 32, 78, cx + 32, 82, PIEDRA, vol=2, base=.08, grano=.04, seed=5)
    # brazos: las mangas bajan y se cierran alrededor del cuenco
    m = [(cx + 19, 53), (cx + 34, 63), (cx + 27, 76), (cx + 14, 72)]
    for p in (m, esp(m, cx)): s.tubo(p, (5.0, 6.2), TELA, vol=6, base=.05, frente=.8)
    for q in (1, -1):                                            # bocamangas con ribete y manos de hueso
        s.poly([(cx + q * 15, 65), (cx + q * 12, 65), (cx + q * 11, 78), (cx + q * 14, 78)], ORO, vol=2, frente=.5)
    s.poly([(cx - 9, 67), (cx + 9, 67), (cx + 6, 73), (cx + 3, 75), (cx - 3, 75), (cx - 6, 73)], ORO, vol=4, base=-.02, frente=.5)
    for q in (1, -1):
        s.poly([(cx + q * 11, 68), (cx + q * 8, 69), (cx + q * 5, 72), (cx + q * 5, 75), (cx + q * 8, 77), (cx + q * 11, 76)], HUESO, vol=3, base=.06, frente=.35)
        for k in range(2): s.linea([(cx + q * 8, 71 + k * 2), (cx + q * 5, 72 + k * 2)], HUESO[1])
    s.linea([(cx - 9, 67), (cx + 9, 67)], ORO[5] if on else ORO[4])
    # cadenas de los siete: tensas mientras duerme, rotas al encenderse
    for q in (1, -1):
        if on: cadena(s, tramo([(cx + q * 30, 66), (cx + q * 34, 72), (cx + q * 33, 80 + math.sin(t * 6.28 + q) * .8)], 14), on)
        else:  cadena(s, tramo([(cx + q * 30, 66), (cx + q * 38, 84), (cx + q * 37, 107)], 34), on)
        s.rect(cx + q * 37 - 2, 105, cx + q * 37 + 2, 108, HIERRO, vol=2)
        if on: s.px(cx + q * 37, 104, BRASA[3])
    if on: llama(s, cx, 66, 17, t, 5.2)
    else:
        for x in range(-6, 7): s.px(cx + x, 66, BRASA[0] if (x * 7) % 3 else hx("2f2a2c"))
    return s

# ---------------------------------------------------------------- B: el umbral (sin figura: cuernos y vacio)
def version_b(on, t, ojo):
    cx = 56; fl = math.sin(t * 2 * math.pi); s = Altar((cx, 50), on * (1 + .06 * fl), 46)
    der = [(cx + 15, 84), (cx + 45, 74), (cx + 40, 22), (cx + 8, 10)]
    for p in (der, esp(der, cx)): s.tubo(p, (7.5, .8), PIEDRA, vol=6, base=.04, grano=.03)
    for p in (der, esp(der, cx)):
        for u in (.16, .27, .38, .49, .60, .70):
            x, y = bez(p, u); x2, y2 = bez(p, u + .02); a = math.atan2(y2 - y, x2 - x) + math.pi / 2; r = 7.5 - 6.7 * u
            for k in np.arange(-r + 1, r, .5): s.px(x + k * math.cos(a), y + k * math.sin(a), ORO[3 if k < 0 else 2] if u in (.16, .49) else PIEDRA[1])
    base(s, cx, 38, 31, 13)
    s.poly([(cx - 20, 101), (cx - 15, 80), (cx + 15, 80), (cx + 20, 101)], PIEDRA, vol=7, grano=.05, seed=21)
    s.rect(cx - 21, 75, cx + 21, 80, PIEDRA, vol=2, base=.08, seed=4)
    sello(s, cx, 91, 6, on)
    # rombo de roca del Velo suspendido
    y0 = 50 + (round(fl * 1.5) if on else 8); r = 9
    s.poly([(cx, y0 - 14), (cx + r, y0), (cx, y0 + 14), (cx - r, y0)], PIEDRA, vol=5, frente=0)
    s.linea([(cx, y0 - 14), (cx, y0 + 14)], PIEDRA[4])
    if on:
        for j in range(-9, 10):
            w = int(5 * (1 - abs(j) / 10))
            for x in range(-w, w + 1): s.px(cx + x, y0 + j, BRASA[5 if abs(x) + abs(j) / 3 < 1.4 else 4 if abs(x) + abs(j) / 3 < 3 else 3])
        for j in range(-6, 7): s.px(cx, y0 + j, K)
        for k in range(6):
            u = (t + k / 6) % 1; s.px(cx + math.sin(k * 2.1) * 13 * (1 - u * .5), 76 - u * 34, BRASA[4 if u < .4 else 2])
    return s

# ---------------------------------------------------------------- C: el caido (cabeza colosal derribada)
def version_c(on, t, ojo):
    cx = 56; s = Altar((cx + 2, 88), on * (1 + .06 * math.sin(t * 2 * math.pi)), 50)
    izq = [(cx - 17, 62), (cx - 44, 60), (cx - 50, 34), (cx - 32, 20)]
    s.tubo(izq, (7.5, .8), HUESO, vol=6, base=-.05)
    for u in (.10, .2, .3, .4, .5, .6):
        x, y = bez(izq, u); x2, y2 = bez(izq, u + .02); a = math.atan2(y2 - y, x2 - x) + math.pi / 2; r = 7 - 6 * u
        for k in np.arange(-r, r, .5): s.px(x + k * math.cos(a), y + k * math.sin(a), HUESO[1])
    s.tubo([(cx + 17, 60), (cx + 28, 59), (cx + 34, 53)], (7.5, 6), HUESO, vol=6, base=-.05)          # cuerno partido
    s.poly([(cx + 31, 46), (cx + 34, 50), (cx + 37, 48), (cx + 41, 56), (cx + 36, 59)], HUESO, vol=2, base=-.2)
    s.poly([(cx - 3, 34), (cx + 9, 37), (cx + 21, 49), (cx + 29, 72), (cx + 33, 102), (cx - 33, 102), (cx - 29, 72), (cx - 21, 49), (cx - 11, 38)], PIEDRA, vol=15, grano=.03, seed=31)
    for q in (1, -1): s.linea([(cx + q * 14, 47), (cx + q * 22, 68), (cx + q * 26, 101)], PIEDRA[1]); s.linea([(cx + q * 14 + 1, 47), (cx + q * 22 + 1, 68), (cx + q * 26 + 1, 101)], PIEDRA[4])
    s.poly([(cx, 49), (cx + 10, 56), (cx + 17, 72), (cx + 15, 88), (cx + 9, 102), (cx - 9, 102), (cx - 15, 88), (cx - 17, 72), (cx - 10, 56)], [K] * 6, plano=True, frente=0)
    s.linea([(cx + 1, 48), (cx + 11, 55), (cx + 18, 72), (cx + 16, 88), (cx + 10, 101)], PIEDRA[5]); s.linea([(cx - 1, 48), (cx - 11, 55), (cx - 18, 72), (cx - 16, 88), (cx - 10, 101)], PIEDRA[3])
    g = [(cx + 6, 37), (cx + 3, 42), (cx + 8, 45), (cx + 5, 52)]
    s.linea(g, BRASA[3] if on else K); s.linea([(cx + 8, 45), (cx + 14, 50)], BRASA[2] if on else K)
    if ojo:
        for q in (1, -1): s.poly([(cx + q * 5, 70), (cx + q * 7, 67), (cx + q * 9, 69), (cx + q * 9, 72), (cx + q * 7, 74), (cx + q * 5, 73)], [ojo] * 6, plano=True, borde=False, frente=0)
    s.rect(cx - 44, 108, cx + 44, GY, PIEDRA, vol=3, grano=.06, seed=41)
    s.rect(cx - 37, 102, cx + 38, 107, PIEDRA, vol=3, base=.04, grano=.05, seed=42)
    for x, w, h in ((-46, 6, 5), (40, 9, 7), (34, 5, 4)): s.poly([(cx + x, GY), (cx + x + 1, GY - h + 1), (cx + x + w // 2, GY - h), (cx + x + w, GY - 2), (cx + x + w, GY)], PIEDRA, vol=3)
    s.poly([(cx - 11, 95), (cx + 11, 95), (cx + 7, 101), (cx - 7, 101)], ORO, vol=3); s.linea([(cx - 11, 95), (cx + 11, 95)], ORO[5] if on else ORO[4])
    for x, h in ((-32, 7), (-27, 4), (26, 5), (31, 8)):
        for j in range(h):
            for i in range(3): s.px(cx + x + i, 101 - j, hx("d9c294") if i else hx("a08e70"))
        if on:
            for j, c in ((h, BRASA[5]), (h + 1, BRASA[4]), (h + 2, BRASA[3])): s.px(cx + x + 1 + (j == h + 2 and t > .5), 101 - j, c)
    if on: llama(s, cx, 94, 15, t, 5.0)
    return s

VER = {"A": version_a, "B": version_b, "C": version_c}
PALIDO, ROJO, AZUL = hx("d8d4dc"), hx("ff4a3a"), hx("4f95ff")

def emerge(fn, i, n, t):
    """fotograma i de n: grieta de brasa, el altar sube del suelo entre ceniza y prende"""
    u = i / (n - 1); out = Image.new("RGBA", (W, H)); R = random.Random(77)
    sube = min(1, max(0, (u - .18) / .56)); sube = 1 - (1 - sube) ** 2
    if sube > 0:
        im = fn(0, 0, PALIDO if u > .84 else None).img(); dy = round((1 - sube) * (H - 6)); tb = (i % 2) if sube < 1 else 0
        out.paste(im.crop((0, 0, W, GY + 1 - dy)), (tb, dy))
    s = Altar(); s.c = np.array(out)
    a = min(1, u / .16) * (1 if u < .74 else max(0, 1 - (u - .74) / .2)); an = round(46 * a)
    for x in range(-an, an + 1):
        j = round(1.2 * math.sin(x * .9) + .8 * math.sin(x * .37)); v = abs(x) / max(1, an)
        s.px(56 + x, GY + min(0, j), BRASA[5 if v < .3 else 4 if v < .6 else 3 if v < .85 else 2])
        if v < .8 and j <= 0: s.px(56 + x, GY - 1 + j, BRASA[2])
    if .05 < u < .95:
        for k in range(46):
            p = (R.random() + u * 1.6) % 1; x = 56 + R.uniform(-44, 44); y = GY - p * R.uniform(18, 70)
            c = R.choice((BRASA[4], BRASA[3], PIEDRA[3], PIEDRA[2], PIEDRA[4]))
            if p < .75 and a > .15 or p < .4 and u < .85: s.px(x + math.sin(p * 6 + k) * 2, y, c)
    return s.img()

def tira(fr):
    o = Image.new("RGBA", (W * len(fr), H))
    for i, f in enumerate(fr): o.paste(f, (i * W, 0))
    return o
def cuadros(fn):
    n = 8
    return {"dormido": [fn(0, 0, None).img()], "encendido": [fn(1, i / n, PALIDO).img() for i in range(n)],
            "encendido_legado": [fn(1, i / n, ROJO).img() for i in range(n)], "encendido_luz": [fn(1, i / n, AZUL).img() for i in range(n)],
            "emerge": [emerge(fn, i, 20, 0) for i in range(20)]}

if __name__ == "__main__":
    out = sys.argv[1]
    for v, fn in VER.items():
        os.makedirs(f"{out}/{v}", exist_ok=True)
        for k, fr in cuadros(fn).items(): tira(fr).save(f"{out}/{v}/altar_{v}_{k}.png")
