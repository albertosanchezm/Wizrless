"""Piezas de la escuela redibujadas en pixel art nativo con la paleta del castillo, en lugar de las provisionales
de escuela_piezas.py (que se conservan): mismo nivel que las chimeneas, volumen por pieza, luz arriba a la
izquierda, desgaste y contorno de 1 px.

    pila      lavatorio de piedra: placa con dos mascarones y canos, pila larga, toallas
    tapiz     tapiz tejido con el escudo de la Escuela, cenefa, pliegues, barra y flecos
    pizarra   pizarra en caballete: marco de madera, restos de tiza, diagramas sin texto legible, repisa
    tonel     tonel en su burro de madera (tres dibujos); el larguero de arriba es el borde que se pisa
    bancal    bancal de huerto nevado (tres dibujos: tablas y lavanda, piedra y coles, zarzo y tallos secos)
    seto      seto recortado nevado (dos dibujos)
    farol     farol de forja con cristal y vela

Salen como <pieza>_v2.png (y _v2_b, _v2_c donde se repite): pixel nativo en art/pixel/piezas/, x4 en
assets/props/escuela/. El juego los usa en lugar de los antiguos (level._pieza_dibujo; Ajustes.piezas_antiguas
vuelve a los antiguos). Los originales no se sobrescriben si ya existen (retoques a mano): --forzar los rehace.
El tonel conserva exactamente su tamano (64x48), porque los apilados de S2 son la escalera.

    python tools/artgen/pixel/piezas_castillo.py [pieza ...] [--forzar]
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from chimeneas import CON, GOLD, IRON, MORT, ST, WOOD, Canvas, ashlar, up  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "piezas"
GAME = ROOT / "assets" / "props" / "escuela"

OUT = [CON]
SNOW = [(104, 112, 134), (146, 156, 178), (192, 200, 218), (232, 236, 246)]
LEAF = [(20, 30, 22), (30, 46, 28), (46, 66, 36), (68, 90, 46), (98, 118, 60)]
SAGE = [(40, 50, 42), (62, 76, 62), (92, 106, 86), (128, 140, 114)]
SOIL = [(28, 18, 14), (44, 30, 22), (62, 44, 32), (84, 62, 44)]
WATER = [(22, 38, 50), (38, 64, 80), (62, 98, 114), (104, 144, 154), (170, 204, 208)]
LINEN = [(80, 70, 60), (118, 104, 86), (158, 144, 118), (200, 188, 158), (230, 222, 196)]
SLATE = [(20, 24, 24), (28, 34, 33), (38, 45, 43), (50, 58, 55), (62, 70, 66)]
CHALK = [(104, 108, 102), (150, 154, 146), (200, 202, 192)]
CLOTH = [(44, 12, 14), (70, 19, 21), (100, 28, 28), (122, 31, 31), (150, 52, 44)]   # alrededor de estandarte
IVORY = [(110, 96, 74), (160, 144, 112), (206, 190, 150), (236, 222, 184)]
BRONZE = [(46, 32, 22), (80, 58, 34), (120, 90, 50), (160, 126, 72)]
LAV = [(48, 34, 74), (78, 56, 116), (114, 86, 156), (156, 126, 194)]
CABB = [(26, 44, 40), (40, 66, 56), (62, 94, 74), (96, 126, 96), (140, 160, 120)]
STRAW = [(70, 52, 30), (106, 82, 46), (146, 118, 70), (186, 160, 106)]
FLAME = [(214, 104, 38), (240, 160, 66), (252, 216, 140), (255, 246, 220)]
GLASS = [(92, 70, 44), (150, 116, 66), (206, 164, 96), (240, 206, 140)]
CER = [(150, 136, 112), (196, 184, 156), (232, 224, 200)]
IRON5 = IRON


# ---------------------------------------------------------------- utilidades
def grid(c):
    return np.mgrid[0:c.h, 0:c.w]


def paint(c, mask, ramp, idx):
    """como Canvas.flat, con un tono por pixel"""
    if not mask.any():
        return
    c.mat[mask] = c._ramp(ramp)
    c.idx[mask] = np.broadcast_to(np.asarray(idx, int), mask.shape)[mask]


def noise(h, w, seed, scale=3):
    rng = np.random.default_rng(seed)
    small = rng.random((h // scale + 3, w // scale + 3))
    return ndimage.zoom(small, scale, order=1)[:h, :w]


def line(c, pts, ramp, i, width=1):
    m = np.zeros((c.h, c.w), bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for t in np.linspace(0, 1, n):
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            m[max(y, 0):min(y + width, c.h), max(x, 0):min(x + width, c.w)] = True
    paint(c, m, ramp, i)
    return m


def ring(c, cx, cy, r, ramp, i, th=1.0):
    yy, xx = grid(c)
    d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
    m = (d <= r) & (d > r - th)
    paint(c, m, ramp, i)
    return m


def disc(c, cx, cy, rx, ry=None):
    yy, xx = grid(c)
    ry = rx if ry is None else ry
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def cyl_x(c, mask, x0, x1, ramp, lo=0, hi=None, bias=0.0):
    """cilindro de eje vertical: claro a la izquierda del centro, oscuro en el filo derecho"""
    yy, xx = grid(c)
    hi = len(ramp) - 1 if hi is None else hi
    u = (xx + 0.5 - (x0 + x1 + 1) / 2) / ((x1 - x0 + 1) / 2)
    t = 1 - np.clip(np.abs(u + 0.35) / 1.25, 0, 1) ** 1.4 + bias
    t = np.where(u > 0.75, t - 0.25, t)
    paint(c, mask, ramp, np.clip(np.round(lo + t * (hi - lo)), lo, hi))


def cyl_y(c, mask, y0, y1, ramp, lo=0, hi=None, bias=0.0):
    """cilindro de eje horizontal: claro arriba, oscuro abajo"""
    yy, xx = grid(c)
    hi = len(ramp) - 1 if hi is None else hi
    u = (yy + 0.5 - (y0 + y1 + 1) / 2) / ((y1 - y0 + 1) / 2)
    t = 1 - np.clip(np.abs(u + 0.4) / 1.3, 0, 1) ** 1.3 + bias
    t = np.where(u > 0.7, t - 0.3, t)
    paint(c, mask, ramp, np.clip(np.round(lo + t * (hi - lo)), lo, hi))


def snow_on_top(c, region, rng, depth=(1, 3), drip=0.12, skip=0.0, where=None):
    """nieve sobre las caras de arriba de region: unos px por columna, con algun goteo"""
    cols = np.nonzero(region.any(0))[0]
    m = np.zeros((c.h, c.w), bool)
    for x in cols:
        if rng.random() < skip:
            continue
        ys = np.nonzero(region[:, x])[0]
        y0 = ys.min()
        d = rng.randint(*depth)
        m[max(y0 - 1, 0):y0 + d - 1, x] = True
        if rng.random() < drip:
            m[y0 + d - 1:y0 + d + rng.randint(0, 2), x] = True
    m = ndimage.binary_closing(m, np.ones((1, 3))) & ~ndimage.binary_dilation(np.zeros_like(m))
    if where is not None:
        m &= where
    yy, xx = grid(c)
    top = m & ~np.roll(m, 1, 0)
    bot = m & ~np.roll(m, -1, 0)
    paint(c, m, SNOW, 2)
    paint(c, top, SNOW, 3)
    paint(c, bot & ~top, SNOW, 1)
    return m


def wood_planks(c, mask, rng, horizontal=True, size=5, lo=1, hi=3, grain=True):
    """tablas con veta, juntas oscuras y algun nudo"""
    yy, xx = grid(c)
    k = yy if horizontal else xx
    ys, xs = np.nonzero(mask)
    start = (ys.min() if horizontal else xs.min())
    band = (k - start) // size
    t = np.full(mask.shape, (lo + hi) // 2)
    nb = int(band[mask].max()) + 1 if mask.any() else 0
    for b in range(nb):
        t[band == b] = rng.choice([lo + 1, lo + 1, hi - 1, (lo + hi) // 2])
    paint(c, mask, WOOD, t)
    if grain:
        g = noise(c.h, c.w, rng.randint(0, 999), 2)
        stre = (np.sin((xx if horizontal else yy) * 0.9 + g * 6) > 0.85) & mask
        c.idx[stre] = np.maximum(c.idx[stre] - 1, 0)
    joint = mask & (((k - start) % size) == size - 1)
    paint(c, joint, WOOD, 0)
    first = mask & (((k - start) % size) == 0)
    c.idx[first] = np.minimum(c.idx[first] + 1, len(WOOD) - 1)


# ---------------------------------------------------------------- pila del lavatorio
def pila():
    W, H = 62, 44
    c = Canvas(W, H)
    rng = random.Random(21)
    yy, xx = grid(c)
    rough = noise(H, W, 17, 2)
    # placa de pared de sillares con remate de arco rebajado
    plate = (c.mask_rect(7, 9, 54, 22) | disc(c, 30.5, 12, 24, 10)) & (yy <= 22) & (xx >= 7) & (xx <= 54)
    ashlar(c, plate, rng, rows=(5, 7), widths=(8, 13), lo=1, hi=4)
    arch = plate & ~ndimage.binary_erosion(plate, iterations=2)
    c.part(arch & (yy <= 12), ST, lo=2, hi=5, cap=1)
    # dos conchas talladas sobre los canos de bronce
    for sx in (19.5, 42.5):
        shell = disc(c, sx, 11, 5.2, 4.6) & (yy <= 12)
        ang = np.arctan2(yy + 0.5 - 12, xx + 0.5 - sx)
        ray = (np.floor((ang + math.pi) / math.pi * 9) % 2 == 0)
        lit_side = (xx + 0.5) < sx
        paint(c, shell, ST, np.where(ray, np.where(lit_side, 5, 4), np.where(lit_side, 3, 2)))
        paint(c, shell & ~ndimage.binary_erosion(shell), ST, 1)
        paint(c, shell & ~ndimage.binary_erosion(shell) & (yy <= 8), ST, 5)
        paint(c, c.mask_rect(sx - 2, 12, sx + 1, 12), ST, 1)
        boss = disc(c, sx, 14.5, 1.8)
        c.part(boss, BRONZE, lo=1, hi=3, cap=1)
        spout = c.mask_rect(sx - 1.5, 15, sx + 0.5, 16)
        cyl_x(c, spout, int(sx - 1.5), int(sx + 0.5), BRONZE, lo=0, hi=3)
        # humedad bajo el cano
        streak = plate & (np.abs(xx + 0.5 - sx) <= 2.2 + rough) & (yy > 16)
        c.idx[streak] = np.maximum(c.idx[streak] - 1, 0)
        # chorro hasta el agua, con brillos, y salpicadura
        for y in range(17, 24):
            c.px(sx - 1, y, WATER, 4 if (y % 3 == 0) else 3)
            c.px(sx, y, WATER, 2)
        for dx in (-3, -2, 1, 2):
            c.px(sx + dx - 0.5, 23 - (abs(dx) >= 3), WATER, 4)
    # pila: borde trasero, agua, labio grueso, frente con arqueria ciega, base maciza y zocalo
    paint(c, c.mask_rect(2, 21, 59, 21), ST, 1)
    wat = c.mask_rect(3, 22, 58, 23)
    paint(c, wat, WATER, np.where(yy == 22, np.where((xx % 6) < 2, 4, 3), 2))
    lip = c.mask_rect(1, 24, 60, 26)
    c.part(lip, ST, lo=2, hi=5, cap=1.2)
    paint(c, c.mask_rect(1, 24, 60, 24), ST, 5)
    body = c.mask_rect(3, 27, 58, 37)
    c.part(body, ST, lo=1, hi=4, cap=2)
    for k in range(6):
        x0 = 6 + k * 9
        a_ = (c.mask_rect(x0, 30, x0 + 6, 36) | disc(c, x0 + 3.5, 30.5, 3.5)) & (yy <= 36)
        paint(c, a_, ST, 1)
        sh = a_ & (~np.roll(a_, 1, 0) | ~np.roll(a_, 1, 1))
        paint(c, sh, ST, 0)
        lt = a_ & (~np.roll(a_, -1, 1))
        paint(c, lt, ST, 3)
        paint(c, c.mask_rect(x0 + 7, 29, x0 + 8, 36), ST, 3)              # pilarcillo entre arcos
        paint(c, c.mask_rect(x0 + 8, 29, x0 + 8, 36), ST, 2)
    paint(c, c.mask_rect(3, 37, 58, 37), ST, 0)
    plinth = c.mask_rect(1, 38, 60, 43)
    c.part(plinth, ST, lo=1, hi=4, cap=1.3)
    paint(c, c.mask_rect(1, 38, 60, 38), ST, 4)
    # piedra picada: textura y desconchones
    tex = (c.mat == c._ramp(ST)) & (rough > 0.9) & (yy >= 38)
    c.idx[tex] = np.maximum(c.idx[tex] - 1, 0)
    for _ in range(10):
        x, y = rng.randint(3, 58), rng.randint(25, 42)
        if c.mat[y, x] >= 0:
            c.px(x, y, MORT, 0)
    # verdin bajo el labio
    for x in range(3, 59):
        if rng.random() < 0.22:
            for y in range(27, 27 + rng.randint(1, 4)):
                c.idx[y, x] = max(c.idx[y, x] - 1, 0)
    # toalla echada sobre el labio izquierdo, otra colgada de una clavija
    tw = c.mask_poly([(3, 22), (12, 22), (13, 34), (11, 37), (8, 35), (5, 37), (3, 34)])
    fold = np.sin((xx - 3) * 1.25) * 1.2 + ndimage.distance_transform_edt(tw).clip(0, 2)
    c.part(tw, LINEN, height=fold, lo=1, hi=4)
    paint(c, tw & (yy >= 31) & (yy <= 32), CLOTH, np.where(xx % 3 == 0, 2, 3))
    paint(c, tw & (yy == 24), LINEN, 4)
    c.part(c.mask_rect(50, 6, 52, 7), WOOD, lo=1, hi=4, cap=1)
    tw2 = c.mask_poly([(48, 7), (54, 7), (56, 19), (54, 21), (51, 19), (48, 21), (47, 18)])
    fold2 = np.sin((xx - 47) * 1.4 + 1) * 1.1 + ndimage.distance_transform_edt(tw2).clip(0, 2)
    c.part(tw2, LINEN, height=fold2, lo=1, hi=4)
    paint(c, tw2 & (yy == 16), CLOTH, 3)
    paint(c, tw2 & (yy == 17), CLOTH, 2)
    return [c.image()]


# ---------------------------------------------------------------- tapiz
def tapiz():
    W, H = 46, 80
    c = Canvas(W, H)
    yy, xx = grid(c)
    rng = random.Random(4)
    # tela: arriba festoneada entre las anillas, abajo recta; pliegues que se abren hacia abajo
    top = 5 + 1.3 * np.abs(np.sin((xx - 4) * math.pi / 9))
    cloth = (xx >= 4) & (xx <= 41) & (yy >= top) & (yy <= 70)
    folds = np.sin((xx - 4) / 37 * 2 * math.pi * 2.6 + 0.5) * (1.0 + 1.6 * yy / H)
    c.part(cloth, CLOTH, height=folds + ndimage.distance_transform_edt(cloth).clip(0, 1.5), lo=1, hi=4, edge=True)
    base = c.idx.copy()
    # tejido: trama fina
    weave = cloth & ((xx + yy * 2) % 4 == 0)
    c.idx[weave] = np.maximum(c.idx[weave] - 1, 0)
    # cenefa de oro y filete oscuro, siguiendo la luz de los pliegues
    inset = ndimage.distance_transform_edt(cloth)
    border = cloth & (inset > 2) & (inset <= 4.2)
    paint(c, border, GOLD, np.clip(base - 0, 0, 4))
    paint(c, cloth & (inset > 4.2) & (inset <= 5.2), CLOTH, np.maximum(base - 2, 0))
    # motivo de la cenefa: rombos oscuros cada 5 px
    dia = border & (((xx + yy) % 5 == 0) | ((xx - yy) % 5 == 0))
    c.idx[dia] = np.maximum(c.idx[dia] - 2, 0)
    # escudo de la Escuela: campo de marfil, filo de oro, el circulo y el triangulo en rojo
    sx, sy = 22.5, 30
    shield = c.mask_poly([(13, 21), (32, 21), (32, 34), (29, 41), (22.5, 46), (16, 41), (13, 34)])
    paint(c, shield, IVORY, np.clip(base - 1, 0, 3))
    rim = shield & ~ndimage.binary_erosion(shield)
    paint(c, rim, GOLD, np.clip(base, 1, 4))
    ring(c, sx, sy + 1.5, 6.2, CLOTH, 2, th=1.3)
    line(c, [(sx, sy - 3.5), (sx + 4.6, sy + 4.5), (sx - 4.4, sy + 4.5), (sx, sy - 3.5)], CLOTH, 2)
    c.px(sx - 0.5, sy + 1.5, CLOTH, 3)
    # sobre el escudo, tres estrellas de oro; debajo, una banda de lazos
    for x in (17, 22, 28):
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
            c.px(x + dx, 15 + dy, GOLD, 4 if (dx, dy) == (0, 0) else 2)
    band = cloth & (yy >= 54) & (yy <= 60) & (inset > 5)
    knot = band & ((np.abs(((xx - 6) % 8) - 4) + np.abs(yy - 57)) <= 3)
    paint(c, knot, GOLD, np.clip(base - 1, 0, 3))
    hole = band & ((np.abs(((xx - 6) % 8) - 4) + np.abs(yy - 57)) <= 1)
    paint(c, hole, CLOTH, np.maximum(base - 1, 0))
    # flecos de oro con borlas cada 6 px
    for x in range(5, 41):
        ln = rng.randint(3, 5)
        for y in range(71, 71 + ln):
            c.px(x, y, GOLD, 3 if x % 2 else 1)
    for x in range(7, 41, 6):
        paint(c, c.mask_rect(x - 1, 71, x + 1, 72), GOLD, 4)
        paint(c, c.mask_rect(x - 1, 73, x + 1, 77), GOLD, 2)
        c.px(x - 1, 73, GOLD, 4)
    paint(c, c.mask_rect(4, 70, 41, 70), CLOTH, 0)
    # barra de forja con remates y anillas
    rod = c.mask_rect(1, 2, 44, 3)
    cyl_y(c, rod, 2, 3, IRON5, lo=0, hi=4)
    for x in (1.5, 44.5):
        c.part(disc(c, x, 2.5, 2, 2.2), IRON5, lo=1, hi=4, cap=1.5)
    for x in range(5, 42, 9):
        ring(c, x + 0.5, 4.5, 1.8, IRON5, 3)
    return [c.image()]


# ---------------------------------------------------------------- pizarra
def pizarra():
    W, H = 64, 46
    c = Canvas(W, H)
    yy, xx = grid(c)
    rng = random.Random(9)
    # caballete: pata trasera en sombra y dos delanteras abiertas
    line(c, [(31, 1), (31, 45)], WOOD, 0, width=2)
    for (x0, x1) in ((10, 5), (52, 57)):
        m = line(c, [(x0, 0), (x1, 45)], WOOD, 2, width=3)
        lt = m & ~np.roll(m, 1, 1)
        paint(c, lt, WOOD, 3)
    paint(c, c.mask_rect(8, 40, 55, 41), WOOD, 1)
    paint(c, c.mask_rect(8, 40, 55, 40), WOOD, 2)
    # pizarra
    slate = c.mask_rect(6, 6, 57, 29)
    n = noise(H, W, 2, 3)
    paint(c, slate, SLATE, np.clip(np.round(1 + n * 1.6), 0, 3))
    # borrones de tiza
    sm = noise(H, W, 7, 7)
    smear = slate & (sm > 0.62)
    c.idx[smear] = np.minimum(c.idx[smear] + 1, 4)
    for _ in range(4):
        x0, y0 = rng.randint(10, 50), rng.randint(9, 26)
        for k in range(rng.randint(8, 14)):
            c.px(x0 + k, y0 + int(math.sin(k * 0.7) * 1.2), SLATE, 4)
    # circulo de transmutacion: circulo doble, triangulo, punto central y marcas
    cx, cy = 18.5, 17.5
    ring(c, cx, cy, 9, CHALK, 1)
    ring(c, cx, cy, 6.5, CHALK, 0)
    line(c, [(cx, cy - 6), (cx + 5.4, cy + 3.4), (cx - 5.4, cy + 3.4), (cx, cy - 6)], CHALK, 1)
    c.px(cx - 0.5, cy + 0.5, CHALK, 2)
    for a in range(0, 360, 45):
        r = math.radians(a)
        c.px(cx + math.cos(r) * 10.5 - 0.5, cy + math.sin(r) * 10.5 - 0.5, CHALK, 1)
    # simbolos: sol con punto, luna creciente, una flecha hacia un matraz
    ring(c, 52.5, 10.5, 2.6, CHALK, 1)
    c.px(52, 10, CHALK, 2)
    ring(c, 45.5, 10.5, 2.8, CHALK, 1)
    paint(c, disc(c, 46.8, 10, 2.4) & slate, SLATE, 2)
    line(c, [(30, 20), (37, 20)], CHALK, 1)
    line(c, [(35, 18), (37, 20), (35, 22)], CHALK, 1)
    line(c, [(42, 14), (42, 17), (39, 25), (49, 25), (46, 17), (46, 14)], CHALK, 2)
    line(c, [(41, 14), (47, 14)], CHALK, 1)
    for x in range(41, 48):
        if (x % 2) == 0:
            c.px(x, 23, CHALK, 0)
    # renglones de signos sueltos: trazos cortos, sin letras legibles
    for y in (9, 13):
        x = 26
        while x < 39:
            g = rng.choice(["|", "-", "^", "o", "/", "."])
            if g == "|":
                line(c, [(x, y - 1), (x, y + 1)], CHALK, 0)
            elif g == "-":
                line(c, [(x, y), (x + 1, y)], CHALK, 0)
            elif g == "^":
                c.px(x, y + 1, CHALK, 0); c.px(x + 1, y, CHALK, 1); c.px(x + 2, y + 1, CHALK, 0)
            elif g == "o":
                c.px(x, y, CHALK, 1); c.px(x + 1, y, CHALK, 0)
            elif g == "/":
                c.px(x, y + 1, CHALK, 0); c.px(x + 1, y, CHALK, 0)
            x += rng.randint(2, 4)
    for y in (27,):
        for x in range(28, 55, 2):
            if rng.random() < 0.6:
                c.px(x, y, CHALK, 0)
    # polvo de tiza abajo
    dust = slate & (yy >= 27) & (noise(H, W, 11, 2) > 0.55)
    c.idx[dust] = np.minimum(c.idx[dust] + 1, 4)
    # marco de madera con ingletes y clavijas
    frame = c.mask_rect(3, 3, 60, 32) & ~slate
    c.part(frame, WOOD, lo=1, hi=4, cap=1.6)
    for (x, y) in ((4, 4), (59, 4), (4, 31), (59, 31)):
        c.px(x, y, WOOD, 0)
    paint(c, c.mask_rect(6, 6, 57, 6) | c.mask_rect(6, 6, 6, 29), SLATE, 0)    # sombra del marco
    # repisa con tizas, un trapo y polvo
    shelf = c.mask_rect(2, 33, 61, 35)
    c.part(shelf, WOOD, lo=1, hi=4, cap=1.2)
    paint(c, c.mask_rect(2, 33, 61, 33), WOOD, 4)
    for x0 in (15, 19, 44):
        paint(c, c.mask_rect(x0, 31, x0 + 3, 32), CER, 1)
        paint(c, c.mask_rect(x0, 31, x0 + 3, 31), CER, 2)
    rag = c.mask_poly([(27, 33), (29, 30), (34, 29), (38, 31), (37, 33)])
    c.part(rag, LINEN, height=np.sin(xx * 1.5) + 1, lo=0, hi=2)
    for x in range(8, 58, 3):
        if rng.random() < 0.5:
            c.px(x, 33, CHALK, 1)
    return [c.image()]


# ---------------------------------------------------------------- tonel
def _burro(c, rng):
    """burro de madera: largueros arriba y abajo, postes y escuadras de hierro; el de arriba se pisa"""
    yy, xx = grid(c)
    back = c.mask_rect(4, 4, 57, 40)
    wood_planks(c, back, rng, horizontal=False, size=6, lo=0, hi=2)
    c.idx[back] = np.maximum(c.idx[back] - 1, -1)
    for x0, x1 in ((0, 3), (58, 61)):
        post = c.mask_rect(x0, 0, x1, 45)
        cyl_x(c, post, x0, x1, WOOD, lo=1, hi=3)
    top = c.mask_rect(0, 0, 61, 3)
    wood_planks(c, top, rng, horizontal=True, size=4, lo=1, hi=3)
    paint(c, c.mask_rect(0, 0, 61, 0), WOOD, 4)                         # el borde que se pisa, claro
    paint(c, c.mask_rect(0, 3, 61, 3), WOOD, 0)
    bot = c.mask_rect(0, 41, 61, 45)
    wood_planks(c, bot, rng, horizontal=True, size=5, lo=1, hi=3)
    paint(c, c.mask_rect(4, 41, 57, 41), WOOD, 3)
    for (x, y) in ((0, 0), (56, 0), (0, 40), (56, 40)):
        pl = c.mask_rect(x, y, x + 5, y + 5) & (c.mat >= 0)
        paint(c, pl & (c.mask_rect(x + 1, y + 1, x + 4, y + 4) == False) & (
            (yy == y + (0 if y == 0 else 5)) | (xx == x + (0 if x == 0 else 5))), IRON5, 2)
        c.px(x + (1 if x == 0 else 4), y + (1 if y == 0 else 4), IRON5, 4)


def _cabeza(c, cx, cy, r, rng, espita=True, tiza=True):
    """tonel visto de frente: aro de hierro, canto de las duelas, tapa de tablas hundida, espita"""
    yy, xx = grid(c)
    d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
    body = d <= r
    hoop = body & (d > r - 2)
    chime = body & (d <= r - 2) & (d > r - 4.5)
    head = d <= r - 4.5
    ang = np.arctan2(yy + 0.5 - cy, xx + 0.5 - cx)
    lit = -np.cos(ang + math.pi * 0.75)               # luz arriba a la izquierda
    paint(c, hoop, IRON5, np.clip(np.round(2 + lit * 1.6), 0, 4))
    seg = (np.floor((ang + math.pi) / (2 * math.pi) * 22) % 2 == 0)
    paint(c, chime, WOOD, np.clip(np.round(2.5 + lit * 1.4 + seg * 0.6), 1, 4))
    planks = ((xx - int(cx - r)) // 5)
    t = 2 + (planks % 3 == 1) * 1 - (planks % 3 == 2) * 0
    paint(c, head, WOOD, t)
    paint(c, head & ((xx - int(cx - r)) % 5 == 4), WOOD, 0)
    inner_sh = head & (d > r - 6.5) & (lit > -0.1)
    c.idx[inner_sh] = np.maximum(c.idx[inner_sh] - 1, 0)   # la tapa esta hundida: sombra arriba a la izquierda
    inner_lt = head & (d > r - 6) & (lit < -0.55)
    c.idx[inner_lt] = np.minimum(c.idx[inner_lt] + 1, 4)
    for a in range(0, 360, 40):                         # clavos del aro
        rr = math.radians(a)
        c.px(cx + math.cos(rr) * (r - 1) - 0.5, cy + math.sin(rr) * (r - 1) - 0.5, IRON5, 4)
    if tiza:
        line(c, [(cx - 5, cy - r * 0.45), (cx - 1, cy - r * 0.45 + 1)], CHALK, 1)
        line(c, [(cx - 3, cy - r * 0.45 - 2), (cx - 3, cy - r * 0.45 + 3)], CHALK, 0)
    if espita:
        sy = cy + r * 0.42
        blk = c.mask_rect(cx - 2.5, sy - 2, cx + 1.5, sy + 1)
        c.part(blk, WOOD, lo=1, hi=4, cap=1)
        sp = c.mask_rect(cx - 1.5, sy + 2, cx + 0.5, sy + 4)
        cyl_x(c, sp, int(cx - 1.5), int(cx + 0.5), BRONZE, lo=0, hi=3)
        paint(c, c.mask_rect(cx - 2.5, sy - 4, cx + 1.5, sy - 3), BRONZE, 3)   # la llave
        c.px(cx - 0.5, sy + 5, WATER, 2)
    return body


def _tonel_frente(seed):
    c = Canvas(62, 46)
    rng = random.Random(seed)
    _burro(c, rng)
    _cabeza(c, 31, 22.5, 18.5, rng)
    for x0 in (14, 42):
        wedge = c.mask_poly([(x0, 40), (x0 + 6, 40), (x0 + 3, 36)])
        c.part(wedge, WOOD, lo=1, hi=3, cap=1)
    return c


def _tonel_dos(seed):
    c = Canvas(62, 46)
    rng = random.Random(seed)
    _burro(c, rng)
    _cabeza(c, 17.5, 26.5, 13.5, rng, espita=True, tiza=False)
    _cabeza(c, 44.5, 26.5, 13.5, rng, espita=False, tiza=True)
    # un cazo colgado del larguero, entre los dos
    line(c, [(31, 4), (31, 10)], IRON5, 2)
    cup = disc(c, 31, 12.5, 3, 2.4) & (grid(c)[0] >= 11)
    c.part(cup, BRONZE, lo=0, hi=3, cap=1.5)
    return c


def _tonel_lado(seed):
    c = Canvas(62, 46)
    rng = random.Random(seed)
    yy, xx = grid(c)
    _burro(c, rng)
    # tonel tumbado de lado: panza, duelas a lo largo, aros remachados y el tapon arriba
    x0, x1, cy = 6, 55, 22.5
    u = (xx + 0.5 - (x0 + x1 + 1) / 2) / ((x1 - x0 + 1) / 2)
    half = 13.5 + 4.5 * np.sqrt(np.clip(1 - u ** 2, 0, 1))
    body = (np.abs(u) <= 1) & (np.abs(yy + 0.5 - cy) <= half)
    v = (yy + 0.5 - cy) / half
    t = 1 - np.clip(np.abs(v + 0.4) / 1.3, 0, 1) ** 1.3
    t = np.where(v > 0.7, t - 0.3, t)
    paint(c, body, WOOD, np.clip(np.round(0.6 + t * 3.4), 0, 4))
    stave = body & (np.abs(np.round(v * 6) - v * 6) < 0.09)
    c.idx[stave] = np.maximum(c.idx[stave] - 2, 0)
    for uu in (-0.86, -0.5, 0.5, 0.86):
        band = body & (np.abs(u - uu) < 0.05)
        paint(c, band, IRON5, np.clip(np.round(1 + t * 3), 0, 4))
        for vv in (-0.7, 0, 0.7):
            xr = int((x0 + x1 + 1) / 2 + uu * (x1 - x0 + 1) / 2)
            hy = 13.5 + 4.5 * math.sqrt(max(1 - uu ** 2, 0))
            c.px(xr, cy + vv * hy, IRON5, 4)
    ends = body & (np.abs(u) > 0.95)
    c.idx[ends] = np.maximum(c.idx[ends] - 1, 0)
    bung = c.mask_rect(29, 5, 32, 7)
    c.part(bung, WOOD, lo=0, hi=2, cap=1)
    paint(c, c.mask_rect(29, 8, 32, 8), WOOD, 0)
    line(c, [(20, 30), (24, 27), (27, 31)], CHALK, 0)
    for x0 in (16, 40):
        wedge = c.mask_poly([(x0, 40), (x0 + 7, 40), (x0 + 3, 37)])
        c.part(wedge, WOOD, lo=1, hi=3, cap=1)
    return c


def tonel():
    return [_tonel_frente(31).image(), _tonel_dos(32).image(), _tonel_lado(33).image()]


# ---------------------------------------------------------------- bancal
def _tierra(c, x0, x1, top, bot, rng):
    yy, xx = grid(c)
    hump = top + 1.5 * (1 - np.sin(np.clip((xx - x0) / (x1 - x0), 0, 1) * math.pi))
    soil = (xx >= x0) & (xx <= x1) & (yy >= hump) & (yy <= bot)
    n = noise(c.h, c.w, rng.randint(0, 99), 2)
    paint(c, soil, SOIL, np.clip(np.round(1 + n * 2 - (yy - top) * 0.15), 0, 3))
    for _ in range(14):
        x, y = rng.randint(x0, x1), rng.randint(top + 1, bot)
        if soil[y, x]:
            c.px(x, y, MORT, 1)                          # piedrecillas
    return soil


def _lavanda(c, x, base, rng, h):
    for k in range(-3, 4):
        hh = h - abs(k) * rng.randint(1, 2)
        tip = (x + k * 1.2, base - hh)
        line(c, [(x + k * 0.4, base), tip], SAGE, 1 if k > 0 else 2)
        for j in range(3):
            c.px(tip[0], tip[1] + j, LAV, 3 - j if k < 0 else 2 - min(j, 2))
    for k in (-2, 0, 2):
        c.px(x + k, base - 1, SAGE, 3)


def _col(c, x, base, rng):
    yy, xx = grid(c)
    outer = disc(c, x, base - 3, 6, 3.6) & (yy <= base)
    c.part(outer, CABB, lo=0, hi=3, cap=2)
    head = disc(c, x - 0.5, base - 5, 3.6, 3.2)
    c.part(head, CABB, lo=1, hi=4, cap=2.5)
    vein = head & (np.abs(xx + 0.5 - x) < 0.6)
    c.idx[vein] = np.minimum(c.idx[vein] + 1, 4)
    return head | outer


def _bancal_tablas(seed):
    W, H = 82, 30
    c = Canvas(W, H)
    rng = random.Random(seed)
    yy, xx = grid(c)
    soil = _tierra(c, 3, 78, 16, 20, rng)
    plants = np.zeros((H, W), bool)
    for x in range(9, 76, 11):
        before = c.mat.copy()
        _lavanda(c, x + rng.randint(-1, 1), 17, rng, rng.randint(8, 11))
        plants |= (c.mat != before)
    board = c.mask_rect(1, 20, 80, 29)
    wood_planks(c, board, rng, horizontal=True, size=5, lo=1, hi=3)
    paint(c, c.mask_rect(1, 20, 80, 20), WOOD, 4)
    for x0 in (0, 39, 77):
        st = c.mask_rect(x0, 16, x0 + 3, 29)
        cyl_x(c, st, x0, x0 + 3, WOOD, lo=0, hi=3)
        c.px(x0 + 1, 24, IRON5, 3)
    snow_on_top(c, c.mask_rect(0, 16, 81, 29) & (c.mat >= 0) & ~plants, rng, depth=(1, 3), drip=0.15,
                skip=0.12)
    snow_on_top(c, plants, rng, depth=(1, 2), drip=0, skip=0.55)
    return c


def _bancal_piedra(seed):
    W, H = 82, 30
    c = Canvas(W, H)
    rng = random.Random(seed)
    soil = _tierra(c, 3, 78, 17, 21, rng)
    heads = np.zeros((H, W), bool)
    for x in (12, 27, 42, 57, 70):
        heads |= _col(c, x + rng.randint(-1, 1), 19, rng)
    # puerro entre col y col
    for x in (20, 35, 50, 64):
        line(c, [(x, 19), (x, 12)], SAGE, 3)
        line(c, [(x, 14), (x - 2, 9)], CABB, 2)
        line(c, [(x + 1, 13), (x + 3, 9)], CABB, 3)
        paint(c, c.mask_rect(x, 17, x, 19), CER, 2)
    curb = c.mask_rect(1, 21, 80, 29)
    ashlar(c, curb, rng, rows=(4, 5), widths=(8, 13), lo=1, hi=4)
    c.part(c.mask_rect(0, 20, 81, 21), ST, lo=2, hi=5, cap=1)
    # estaca sin letrero escrito
    c.part(c.mask_rect(74, 11, 79, 15), WOOD, lo=1, hi=4, cap=1)
    line(c, [(76, 16), (76, 21)], WOOD, 1, width=2)
    snow_on_top(c, c.mask_rect(0, 8, 81, 29) & (c.mat >= 0) & ~heads, rng, depth=(1, 3), drip=0.1, skip=0.2)
    snow_on_top(c, heads, rng, depth=(1, 2), drip=0, skip=0.35)
    return c


def _bancal_zarzo(seed):
    W, H = 82, 30
    c = Canvas(W, H)
    rng = random.Random(seed)
    yy, xx = grid(c)
    soil = _tierra(c, 3, 78, 17, 21, rng)
    straw = soil & (yy <= 18) & (noise(H, W, 5, 2) > 0.45)
    paint(c, straw, STRAW, 1)
    stalks = np.zeros((H, W), bool)
    for x in range(8, 76, 9):
        hgt = rng.randint(9, 15)
        before = c.mat.copy()
        line(c, [(x, 18), (x + rng.randint(-1, 1), 18 - hgt)], STRAW, 2)
        tx = x
        # umbela seca
        for k in range(-3, 4):
            c.px(tx + k, 18 - hgt - (2 - abs(k) // 2), STRAW, 3 if k < 0 else 1)
            if abs(k) == 3:
                line(c, [(tx, 18 - hgt + 1), (tx + k, 18 - hgt - 1)], STRAW, 1)
        line(c, [(x, 14), (x + 3, 11)], STRAW, 1)
        stalks |= (c.mat != before)
    # borde de dos troncos tumbados, con la corteza y los anillos de las testas
    for y0 in (20, 25):
        log = c.mask_rect(2, y0, 79, y0 + 4)
        cyl_y(c, log, y0, y0 + 4, WOOD, lo=0, hi=3)
        bark = log & (noise(H, W, y0, 2) > 0.62)
        c.idx[bark] = np.maximum(c.idx[bark] - 1, 0)
        for x in range(6, 78, rng.randint(9, 12)):
            c.px(x, y0 + 2, WOOD, 0)
            c.px(x + 1, y0 + 1, WOOD, 0)
        for ex in (1.5, 80.5):
            end = disc(c, ex, y0 + 2.5, 1.8, 2.6)
            paint(c, end, STRAW, 2)
            c.px(ex - 0.5, y0 + 2, STRAW, 0)
    paint(c, c.mask_rect(2, 24, 79, 24), WOOD, 0)
    snow_on_top(c, c.mask_rect(0, 17, 81, 29) & (c.mat >= 0) & ~stalks, rng, depth=(1, 3), drip=0.2, skip=0.1)
    snow_on_top(c, stalks, rng, depth=(1, 2), drip=0, skip=0.4)
    return c


def bancal():
    return [_bancal_tablas(41).image(), _bancal_piedra(42).image(), _bancal_zarzo(43).image()]


# ---------------------------------------------------------------- seto
def _seto(seed, maceta):
    W, H = 82, 38
    c = Canvas(W, H)
    rng = random.Random(seed)
    yy, xx = grid(c)
    bottom = 27 if maceta else 34
    top = 4
    # silueta: hogaza recortada, con los cantos redondos y bultos de poda por arriba
    prof = np.full(W, float(top + 3))
    for k in range(9):
        bx = 6 + k * 8.8 + rng.uniform(-1, 1)
        prof = np.minimum(prof, top + 3 - 2.6 * np.sqrt(np.clip(1 - ((np.arange(W) + 0.5 - bx) / 5.2) ** 2, 0, 1)))
    ends = np.clip(np.maximum(9 - np.arange(W), np.arange(W) - (W - 10)), 0, None)
    prof = prof + ends ** 1.6 * 0.35
    leaf = (yy >= prof[None, :]) & (yy <= bottom) & (xx >= 1) & (xx <= W - 2)
    leaf &= ~((yy > bottom - 4) & ((xx < 1 + (yy - bottom + 4)) | (xx > W - 2 - (yy - bottom + 4))))
    d = ndimage.distance_transform_edt(leaf)
    hgt = np.minimum(d, 7.0) ** 0.75 * 2.2
    for k in range(9):
        bx = 6 + k * 8.8
        sph = 30 - (xx + 0.5 - bx) ** 2 - ((yy + 0.5 - top - 6) * 1.2) ** 2
        hgt = hgt + np.sqrt(np.clip(sph, 0, None)) * 0.35
    # racimos de hoja por todo el cuerpo: cada uno con su luz arriba a la izquierda
    clump = np.zeros((H, W))
    for gy in range(top + 8, bottom + 1, 4):
        for gx in range(2 + (gy // 4) % 2 * 2, W, 5):
            px_, py_ = gx + rng.uniform(-1, 1), gy + rng.uniform(-1, 1)
            r2 = rng.uniform(5, 8)
            clump = np.maximum(clump, np.sqrt(np.clip(r2 - (xx + 0.5 - px_) ** 2 - (yy + 0.5 - py_) ** 2, 0, None)))
    hgt = hgt + clump * 1.3
    c.part(leaf, LEAF, height=hgt, lo=0, hi=3, edge=True)
    # sombra hacia el pie
    low = leaf & (yy > (top + bottom) / 2 + 3)
    c.idx[low] = np.maximum(c.idx[low] - 1, 0)
    # matas de hoja: racimos claros donde da la luz, huecos oscuros
    n = noise(H, W, rng.randint(0, 99), 2)
    tuft = leaf & (n > 0.6) & (c.idx >= 2)
    c.idx[tuft] = np.minimum(c.idx[tuft] + 1, 4)
    hole = leaf & (n < 0.2)
    c.idx[hole] = np.maximum(c.idx[hole] - 1, 0)
    for _ in range(110):
        x, y = rng.randint(3, 78), rng.randint(top + 2, bottom - 2)
        if leaf[y, x] and c.idx[y, x] >= 2:
            c.px(x, y, LEAF, 4)
            if rng.random() < 0.5 and x + 1 < W and leaf[y, x + 1]:
                c.px(x + 1, y, LEAF, 3)
        elif leaf[y, x] and c.idx[y, x] <= 1 and rng.random() < 0.4:
            c.px(x, y, LEAF, 0)
    if maceta:
        box = c.mask_rect(2, 28, 79, 37)
        ashlar(c, box, rng, rows=(4, 5), widths=(9, 14), lo=1, hi=4)
        c.part(c.mask_rect(1, 27, 80, 28), ST, lo=2, hi=5, cap=1)
    else:
        # pie: ramas que asoman bajo el recorte
        for x in range(7, 76, 6):
            line(c, [(x, 37), (x + rng.randint(-1, 1), 31)], WOOD, 1)
            line(c, [(x, 35), (x + 2, 32)], WOOD, 0)
        paint(c, c.mask_rect(5, 36, 76, 37), SOIL, 1)
    snow_on_top(c, leaf, rng, depth=(1, 3), drip=0.18, skip=0.18)
    if maceta:
        snow_on_top(c, c.mask_rect(0, 27, 81, 37) & (c.mat >= 0) & ~leaf & (yy >= 27), rng, depth=(1, 2), drip=0.1,
                    skip=0.3)
    return c


def seto():
    return [_seto(51, False).image(), _seto(52, True).image()]


# ---------------------------------------------------------------- farol
def farol():
    W, H = 22, 66
    c = Canvas(W, H)
    rng = random.Random(61)
    yy, xx = grid(c)
    # zocalo de piedra
    plinth = c.mask_poly([(5, 58), (16, 58), (17, 60), (17, 65), (4, 65), (4, 60)])
    c.part(plinth, ST, lo=1, hi=4, cap=1.6)
    paint(c, c.mask_rect(4, 61, 17, 61), ST, 1)
    # poste de forja: collarin, tramo retorcido, anillo y volutas
    post = c.mask_rect(10, 21, 11, 57)
    cyl_x(c, post, 10, 11, IRON5, lo=1, hi=4)
    tw = post & (yy >= 31) & (yy <= 43)
    paint(c, tw, IRON5, np.where(((yy + xx) % 3) == 0, 4, np.where(((yy + xx) % 3) == 1, 2, 1)))
    for y0, y1, x0, x1 in ((53, 57, 8, 13), (44, 45, 9, 12), (29, 30, 9, 12), (20, 22, 8, 13)):
        m = c.mask_rect(x0, y0, x1, y1)
        cyl_x(c, m, x0, x1, IRON5, lo=0, hi=4)
    for side in (-1, 1):
        pts = [(10.5 + side * 1.5, 26), (10.5 + side * 4, 24), (10.5 + side * 5, 21), (10.5 + side * 3.5, 19.5),
               (10.5 + side * 2.5, 21)]
        line(c, pts, IRON5, 2 if side < 0 else 1)
    # farol: tejadillo con remate, jaula de forja, cristales calientes y la vela
    roof = c.mask_poly([(10.5, 2), (16.5, 7), (4.5, 7)])
    c.part(roof, IRON5, lo=1, hi=4, cap=1.5)
    c.part(disc(c, 11, 1.5, 1.4), IRON5, lo=2, hi=4, cap=1)
    paint(c, c.mask_rect(4, 7, 17, 7), IRON5, 3)
    glass = c.mask_rect(6, 8, 15, 17)
    gy = (yy - 8) / 9
    paint(c, glass, GLASS, np.clip(np.round(3 - np.abs(xx - 10.5) * 0.35 - gy * 0.8), 0, 3))
    paint(c, (c.mask_rect(6, 8, 6, 17) | c.mask_rect(15, 8, 15, 17) | c.mask_rect(10, 8, 11, 8)
              | c.mask_rect(6, 12, 15, 12)), IRON5, 2)
    paint(c, c.mask_rect(15, 8, 15, 17), IRON5, 1)
    candle = c.mask_rect(10, 14, 11, 17)
    paint(c, candle, CER, np.where(xx == 10, 2, 1))
    paint(c, c.mask_rect(10, 10, 11, 13), FLAME, np.where(yy <= 10, 1, np.where(yy == 13, 2, 3)))
    c.px(7, 9, FLAME, 3)                                              # reflejo en el cristal
    c.px(7, 10, FLAME, 2)
    paint(c, c.mask_rect(5, 18, 16, 19), IRON5, 2)
    paint(c, c.mask_rect(5, 19, 16, 19), IRON5, 0)
    # nieve en el tejadillo y en el zocalo
    snow_on_top(c, roof, rng, depth=(1, 2), drip=0.0, skip=0.1)
    snow_on_top(c, plinth, rng, depth=(1, 2), drip=0.2, skip=0.1)
    return [c.image()]


# ---------------------------------------------------------------- salida
PIEZAS = {"pila": pila, "tapiz": tapiz, "pizarra": pizarra, "tonel": tonel, "bancal": bancal, "seto": seto,
          "farol": farol}


def guarda(im, name, forzar):
    p = ART / (name + ".png")
    if p.exists() and not forzar:
        im = Image.open(p).convert("RGBA")          # retocado a mano: se respeta
    else:
        im.save(p)
    up(im).save(GAME / (name + ".png"))
    return im


def main():
    forzar = "--forzar" in sys.argv
    pedidas = [a for a in sys.argv[1:] if not a.startswith("--")] or list(PIEZAS)
    ART.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    for n in pedidas:
        for k, im in enumerate(PIEZAS[n]()):
            name = n + "_v2" + ("", "_b", "_c")[k]
            im = guarda(im, name, forzar)
            print(name, im.size)


if __name__ == "__main__":
    main()
