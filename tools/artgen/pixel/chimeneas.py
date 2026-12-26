"""Chimeneas de la escuela en pixel art nativo (paleta del castillo), en lugar del horno provisional de
escuela_piezas.py. Tres variantes con silueta distinta:

    C1  campana gotica de piedra, sobria: arco apuntado con dovelas, columnillas, repisa sobre mensulas
    C2  senorial: dintel adovelado, columnas estriadas, repisa con dentellones y el escudo de la Escuela
    C3  de cocina: ancha y baja, viga de madera, campana tendida, pescante con caldero y utensilios

Cada una sale en cuatro piezas (pixel nativo en art/pixel/chimenea/, x4 en assets/props/escuela/):
    chimenea_Cn.png           el cuerpo, encendido (troncos y brasas)
    chimenea_Cn_apagada.png   el cuerpo con ceniza fria y troncos quemados
    chimenea_Cn_tiro.png      un tramo del tiro (16 px de alto) que el juego repite hasta el techo
    chimenea_Cn_fuego.png     8 fotogramas de fuego en bucle, en el hueco del hogar
y chimenea.json con donde va el fuego y el tiro.

Los originales de art/pixel/chimenea/ no se sobrescriben si ya existen (retoques a mano): --forzar los rehace.
Los de assets/ se sacan siempre de los originales.

    python tools/artgen/pixel/chimeneas.py [--forzar]
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
import castle_palette as CP  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "chimenea"
GAME = ROOT / "assets" / "props" / "escuela"
FRAMES = 8

CON = (20, 12, 12)
ST = CP.ramp("piedra")                                              # 6 tonos
WOOD = CP.ramp("madera")                                            # 5
MORT = CP.ramp("argamasa")                                          # 4
IRON = [(24, 20, 22), (40, 35, 38), (62, 55, 58), (92, 82, 84), (124, 112, 110)]
GOLD = [(62, 44, 24), (98, 74, 38), (134, 104, 54), (164, 132, 72), (190, 160, 98)]
RED = [(52, 14, 16), (84, 22, 24), (122, 31, 31), (150, 48, 40)]
SOOT = [(18, 12, 12), (28, 18, 18), (40, 26, 24)]
FIRE = [(110, 30, 22), (168, 56, 26), (214, 104, 38), (240, 160, 66), (252, 216, 140), (255, 246, 220)]
EMBER = [(70, 20, 16), (140, 40, 22), (210, 90, 34), (250, 170, 70)]
LIGHT = np.array([-0.55, -0.7, 0.45])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Canvas:
    """lienzo por indices de rampa: cada pixel es (rampa, tono); el hollin y el desgaste bajan el tono"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ramps = []
        self.mat = np.full((h, w), -1, int)
        self.idx = np.zeros((h, w), int)

    def _ramp(self, ramp):
        for i, r in enumerate(self.ramps):
            if r is ramp:
                return i
        self.ramps.append(ramp)
        return len(self.ramps) - 1

    def mask_poly(self, pts):
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255)
        return np.array(m) > 0

    def mask_rect(self, x0, y0, x1, y1):
        m = np.zeros((self.h, self.w), bool)
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        m[max(y0, 0):min(y1 + 1, self.h), max(x0, 0):min(x1 + 1, self.w)] = True
        return m

    def mask_ellipse(self, box):
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).ellipse(box, fill=255)
        return np.array(m) > 0

    def part(self, mask, ramp, height=None, lo=1, hi=None, edge=True, soft=1.0, cap=3.0):
        """tono segun la normal del relieve (luz arriba a la izquierda); filo interior oscuro abajo/derecha"""
        if not mask.any():
            return
        if height is None:
            d = ndimage.distance_transform_edt(mask)
            height = np.minimum(d, cap) ** 0.8 * soft
        gy, gx = np.gradient(height.astype(float))
        n = np.dstack([-gx, -gy, np.ones_like(gx) * 0.9])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        dot = n @ LIGHT
        hi = len(ramp) - 1 if hi is None else hi
        t = np.clip(np.round(lo + (dot - 0.15) / 0.85 * (hi - lo) * 1.15), lo, hi).astype(int)
        r = self._ramp(ramp)
        self.mat[mask] = r
        self.idx[mask] = t[mask]
        if edge:
            er = ndimage.binary_erosion(mask)
            rim = mask & ~er
            # filo: oscuro abajo y a la derecha, claro arriba y a la izquierda
            dn = rim & ~np.roll(mask, -1, 0)
            rt = rim & ~np.roll(mask, -1, 1)
            up = rim & ~np.roll(mask, 1, 0)
            lf = rim & ~np.roll(mask, 1, 1)
            self.idx[up | lf] = np.minimum(self.idx[up | lf] + 1, hi)
            self.idx[dn | rt] = 0
        return mask

    def flat(self, mask, ramp, i):
        r = self._ramp(ramp)
        self.mat[mask] = r
        self.idx[mask] = i

    def px(self, x, y, ramp, i):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.mat[y, x] = self._ramp(ramp)
            self.idx[y, x] = i

    def darken(self, amount, where=None):
        """hollin/desgaste: amount (array o numero) tonos menos; por debajo de 0, a hollin"""
        a = np.round(np.broadcast_to(amount, self.idx.shape)).astype(int)
        m = (self.mat >= 0) if where is None else (where & (self.mat >= 0))
        self.idx[m] -= a[m]

    def image(self, outline=True):
        rgb = np.zeros((self.h, self.w, 3), np.uint8)
        alpha = self.mat >= 0
        for r, ramp in enumerate(self.ramps):
            m = self.mat == r
            if not m.any():
                continue
            i = self.idx[m]
            cols = np.array(ramp)[np.clip(i, 0, len(ramp) - 1)]
            neg = i < 0
            if neg.any():
                cols[neg] = np.array(SOOT)[np.clip(len(SOOT) + i[neg], 0, len(SOOT) - 1)]
            rgb[m] = cols
        if outline:
            rgb = np.pad(rgb, ((1, 1), (1, 1), (0, 0)))
            alpha = np.pad(alpha, 1)
            ring = ndimage.binary_dilation(alpha) & ~alpha
            rgb[ring] = CON
            alpha = alpha | ring
        return Image.fromarray(np.dstack([rgb, alpha.astype(np.uint8) * 255]), "RGBA")


# ---------------------------------------------------------------- piezas comunes
def ashlar(c, region, rng, rows=(6, 9), widths=(9, 17), ramp=ST, lo=1, hi=4, offset=0):
    """sillares irregulares en una region: hiladas de alto variable, juntas de argamasa oscura, aristas gastadas"""
    ys, xs = np.nonzero(region)
    if len(ys) == 0:
        return
    y = ys.min()
    row = 0
    while y <= ys.max():
        hrow = rng.randint(*rows)
        x = xs.min() - rng.randint(0, widths[1]) + offset * (row % 2)
        while x <= xs.max():
            w = rng.randint(*widths)
            blk = c.mask_rect(x, y, x + w - 2, y + hrow - 2) & region
            if blk.sum() > 3:
                # bisel de cada sillar y un tono propio
                tone = rng.choice([0, 0, 0, 1, -1])
                c.part(blk, ramp, lo=max(lo + tone, 0), hi=min(hi + tone, len(ramp) - 1), cap=1.6)
                # desgaste: esquinas mordidas y alguna picadura
                for (cx, cy) in ((x, y), (x + w - 2, y), (x, y + hrow - 2), (x + w - 2, y + hrow - 2)):
                    if rng.random() < 0.35 and 0 <= cy < c.h and 0 <= cx < c.w and region[cy, cx]:
                        c.flat(c.mask_rect(cx, cy, cx, cy), MORT, 0)
                for _ in range(rng.randint(0, 2)):
                    px, py = rng.randint(x + 1, x + w - 3), rng.randint(y + 1, y + hrow - 3)
                    if 0 <= py < c.h and 0 <= px < c.w and blk[py, px]:
                        c.px(px, py, ramp, max(c.idx[py, px] - 2, 0))
            joint = (c.mask_rect(x + w - 1, y, x + w - 1, y + hrow - 1) | c.mask_rect(x, y + hrow - 1, x + w - 1,
                     y + hrow - 1)) & region
            c.flat(joint, MORT, 0)
            x += w
        y += hrow
        row += 1


def column(c, x0, x1, y0, y1, ramp=ST, fluted=False, base=3, capital=3):
    """columnilla: fuste cilindrico, basa y capitel con un toque de moldura"""
    h = np.zeros((c.h, c.w))
    m = c.mask_rect(x0, y0 + capital, x1, y1 - base)
    cx = (x0 + x1 + 1) / 2
    r = (x1 - x0 + 1) / 2
    for x in range(x0, x1 + 1):
        h[:, x] = math.sqrt(max(r * r - (x + 0.5 - cx) ** 2, 0)) * 1.4
    c.part(m, ramp, height=h, lo=1, edge=False)
    if fluted:
        for x in range(x0 + 1, x1, 2):
            for y in range(y0 + capital + 1, y1 - base):
                c.px(x, y, ramp, max(c.idx[y, x] - 2, 0))
    c.part(c.mask_rect(x0 - 1, y1 - base + 1, x1 + 1, y1), ramp, lo=1, cap=1.2)
    c.part(c.mask_rect(x0 - 1, y0, x1 + 1, y0 + capital - 1), ramp, lo=2, cap=1.2)
    c.flat(c.mask_rect(x0 - 1, y0 + capital - 1, x1 + 1, y0 + capital - 1), ramp, 1)


def moulding(c, x0, x1, y0, prof, ramp=ST):
    """moldura horizontal: prof = lista de (alto, desplazamiento, tono) de arriba abajo"""
    y = y0
    for hgt, dx, tone in prof:
        m = c.mask_rect(x0 - dx, y, x1 + dx, y + hgt - 1)
        c.flat(m, ramp, tone)
        # luz en el canto de arriba de cada faja y sombra bajo el vuelo
        c.flat(c.mask_rect(x0 - dx, y, x1 + dx, y), ramp, min(tone + 1, len(ramp) - 1))
        c.flat(c.mask_rect(x0 - dx, y + hgt - 1, x1 + dx, y + hgt - 1), ramp, max(tone - 1, 0))
        y += hgt
    return y


def corbel(c, x0, x1, y0, y1, ramp=ST, side=1):
    """mensula tallada: tres escalones curvos que se recogen hacia abajo, con una voluta"""
    pts = []
    w = x1 - x0
    for i in range(0, y1 - y0 + 1):
        t = i / max(y1 - y0, 1)
        k = (1 - t) ** 1.6
        pts.append((x0 + (w * (1 - k) * 0.5 if side > 0 else 0), y0 + i))
    poly = [(x0, y0), (x1, y0)]
    for i in range(y1 - y0, -1, -1):
        t = i / max(y1 - y0, 1)
        k = 1 - 0.55 * t ** 0.8
        poly.append((x0 + w * (1 - (1 - k)) if side < 0 else x0 + w * k, y0 + i))
    poly.append((x0 if side > 0 else x1, y1))
    m = c.mask_poly([(x0, y0), (x1, y0), (x1 - (w * 0.35 if side > 0 else 0), y1 - 2),
                     ((x0 + x1) / 2, y1), (x0 + (w * 0.35 if side < 0 else 0), y1 - 2)])
    c.part(m, ramp, lo=1, cap=2.2)
    for k in range(3):
        yy = y0 + 2 + k * (y1 - y0) // 3
        for x in range(x0 + 1, x1):
            if 0 <= yy < c.h and m[yy, x]:
                c.px(x, yy, ramp, 0)
    # voluta: un rizo en el frente
    cx, cy = (x0 + x1) / 2, y1 - (y1 - y0) * 0.35
    for a in range(0, 330, 30):
        rr = 2.2 * (1 - a / 400)
        c.px(cx + rr * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a)), ramp, 0)
    c.px(cx, cy, ramp, len(ramp) - 1)


def hearth_inside(c, region, rng, top, bottom):
    """fondo del hogar: ladrillo refractario ennegrecido, mas negro arriba; placa de hierro al fondo"""
    hgt = np.zeros((c.h, c.w))
    c.flat(region, MORT, 0)
    ys, xs = np.nonzero(region)
    for y in range(ys.min(), ys.max() + 1):
        row = (y - top) // 4
        for x in range(xs.min(), xs.max() + 1):
            if not region[y, x]:
                continue
            if (y - top) % 4 == 3 or (x + (row % 2) * 4) % 8 == 0:
                c.px(x, y, SOOT, 0)
            else:
                c.px(x, y, ST, 1 if rng.random() < 0.7 else 0)
    # hollin: de negro arriba a algo de color abajo
    t = np.clip((np.arange(c.h)[:, None] - top) / max(bottom - top, 1), 0, 1)
    c.darken((1 - t) * 3.2 + 0.4, region)
    return hgt


def soot_plume(c, cx, y_bottom, y_top, half_bottom, half_top, strength=2.2, where=None):
    """hollin que sube del hogar por la campana: mas fuerte en el centro y abajo"""
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    t = np.clip((y_bottom - yy) / max(y_bottom - y_top, 1), 0, 1)
    half = half_bottom + (half_top - half_bottom) * t
    d = np.abs(xx + 0.5 - cx) / np.maximum(half, 1)
    a = np.clip(1 - d, 0, 1) ** 1.3 * (1 - t) ** 0.9 * strength
    a[(yy > y_bottom) | (yy < y_top)] = 0
    # irregular
    rng = np.random.default_rng(3)
    a *= 0.75 + 0.5 * rng.random(a.shape)
    c.darken(a, where)


def andirons_logs(c, x0, x1, y_floor, rng, lit=True):
    """morillos de hierro y troncos cruzados con brasas (o ceniza y troncos quemados). Devuelve lo que queda
    delante del fuego (el tronco de abajo y los morillos), que se copia encima de cada fotograma de llamas"""
    w = x1 - x0
    front = np.zeros((c.h, c.w), bool)
    # ceniza / lecho de brasas
    bed = c.mask_rect(x0 + 2, y_floor - 1, x1 - 2, y_floor)
    if lit:
        for y in range(y_floor - 1, y_floor + 1):
            for x in range(x0 + 2, x1 - 1):
                c.px(x, y, EMBER, rng.choice([0, 1, 1, 2, 3]) if y == y_floor - 1 else rng.choice([0, 0, 1]))
    else:
        c.flat(bed, MORT, 2)
        for x in range(x0 + 2, x1 - 1):
            if rng.random() < 0.5:
                c.px(x, y_floor - 1, MORT, 3)
    # morillos: dos postes con pomo y pata
    for ax in (x0 + 4, x1 - 5):
        front |= c.part(c.mask_rect(ax, y_floor - 9, ax + 1, y_floor - 1), IRON, lo=1, cap=1)
        front |= c.part(c.mask_ellipse([ax - 1, y_floor - 12, ax + 2, y_floor - 9]), IRON, lo=1, cap=1.5)
        c.flat(c.mask_rect(ax - 2, y_floor - 1, ax + 3, y_floor - 1), IRON, 1)
        c.flat(c.mask_rect(ax, y_floor - 7, ax + (6 if ax < (x0 + x1) / 2 else -5), y_floor - 7), IRON, 2)
    # troncos: dos tendidos y uno cruzado, con anillos claros en las testas
    logs = [(x0 + 8, y_floor - 10, x1 - 3, y_floor - 6), (x0 + 4, y_floor - 6, x1 - 6, y_floor - 2)]
    for i, (a, b, cc, d) in enumerate(logs):
        m = c.mask_rect(a, b, cc, d)
        c.part(m, WOOD, lo=0, hi=3, cap=2.2)
        for x in range(a + 2, cc - 1, 3):
            c.px(x, b + 1 + (x % 2), WOOD, 1)
        end = c.mask_ellipse([cc - 2, b, cc + 2, d])
        c.part(end, WOOD, lo=2, hi=4, cap=1.5)
        c.px(cc, (b + d) / 2, WOOD, 2)
        if i == 1:
            front |= m | end
        if lit:
            for x in range(a + 1, cc, 2):
                if rng.random() < 0.5:
                    c.px(x, d, EMBER, rng.choice([1, 2, 3]))
        else:
            c.darken(2, m)
    if not lit:
        return front
    # brasas vivas entre los troncos
    for _ in range(w // 2):
        c.px(rng.randint(x0 + 4, x1 - 4), rng.randint(y_floor - 8, y_floor - 2), EMBER, rng.choice([2, 3, 3]))
    return front


def reveals(c, x0, x1, y_top, y_bot, depth=5):
    """caras de dentro de las jambas, en fuga hacia el fondo: dan hondura al hogar"""
    for side in (-1, 1):
        xa = x0 if side < 0 else x1
        pts = [(xa, y_top), (xa - side * depth, y_top + depth), (xa - side * depth, y_bot), (xa, y_bot)]
        m = c.mask_poly(pts)
        c.flat(m, ST, 1 if side < 0 else 0)
        for y in range(y_top + 3, y_bot, 5):
            for x in range(min(xa, xa - side * depth), max(xa, xa - side * depth) + 1):
                if 0 <= y < c.h and m[y, x]:
                    c.px(x, y, SOOT, 1)
        c.darken(np.clip((y_bot - np.arange(c.h)[:, None]) / max(y_bot - y_top, 1), 0, 1) * 2.0, m)


def slab(c, x0, x1, y0, y1):
    """hogar de losa ante la chimenea, apoyado en el suelo"""
    m = c.mask_rect(x0, y0, x1, y1)
    c.part(m, ST, lo=1, hi=4, cap=1.5)
    for x in range(x0 + 7, x1, 13):
        c.flat(c.mask_rect(x, y0 + 1, x, y1), MORT, 0)
    c.flat(c.mask_rect(x0, y0, x1, y0), ST, 4)


# ---------------------------------------------------------------- fuego
def fire_frames(w, h, seed, base_profile, n=FRAMES, sparks=6):
    """fuego en bucle: lenguas con cuerpo que nacen abajo, nucleo claro, lenguas que se sueltan, chispas y humo.
    base_profile(x) = alto maximo (0..1) de la llama en cada columna"""
    rng = np.random.default_rng(seed)
    P = h * 2
    noise = ndimage.gaussian_filter(rng.random((P, w)), (1.6, 1.1), mode="wrap")
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    fine = ndimage.gaussian_filter(rng.random((P, w)), (0.8, 0.8), mode="wrap")
    fine = (fine - fine.min()) / (fine.max() - fine.min())
    prof = np.array([base_profile(x / max(w - 1, 1)) for x in range(w)])
    phase = rng.random(w) * 2 * math.pi
    sp = [(rng.integers(2, w - 2), rng.integers(0, n), rng.uniform(0.6, 1.0)) for _ in range(sparks)]
    out = []
    for f in range(n):
        tt = f / n
        im = np.zeros((h, w, 4), np.uint8)
        off = int(round(tt * P))
        yy = np.arange(h)[:, None]
        rel = (h - 1 - yy) / (h - 1)                      # 0 abajo, 1 arriba
        sway = 1 + 0.18 * np.sin(2 * math.pi * tt + phase)[None, :]
        hmax = prof[None, :] * sway
        nz = np.roll(noise, off, axis=0)[:h]
        fz = np.roll(fine, off * 2 % P, axis=0)[:h]
        # intensidad: alta abajo, cae con la altura; el ruido que sube recorta lenguas y suelta trozos
        I = 1.15 - rel / np.maximum(hmax, 0.05) - (nz - 0.5) * 0.9 - (fz - 0.5) * 0.35
        I = np.clip(I, 0, 1.3)
        I[hmax.repeat(h, 0) < 0.05] = 0
        lv = np.digitize(I, [0.18, 0.34, 0.52, 0.72, 0.9, 1.08])   # 0 nada .. 6 blanco
        for k in range(1, 7):
            m = lv == k
            im[m, :3] = FIRE[k - 1]
            im[m, 3] = 255 if k > 1 else 200
        # humo tenue arriba, del gris al transparente
        smoke = (I < 0.18) & (rel > 0.55) & (nz > 0.62)
        im[smoke & (im[..., 3] == 0)] = (70, 60, 58, 70)
        # chispas que suben y se apagan
        for sx, s0, sv in sp:
            age = ((f - s0) % n) / n
            y = int(h - 1 - age * (h - 1) * sv)
            x = int(sx + math.sin(age * 6 + sx) * 2)
            if 0 <= y < h and 0 <= x < w and age > 0.25:
                im[y, x] = (*FIRE[4 if age < 0.7 else 3], 255)
        out.append(Image.fromarray(im, "RGBA"))
    return out


# ---------------------------------------------------------------- variantes
def c1(lit=True):
    """campana gotica de piedra, sobria"""
    W, H = 80, 132
    c = Canvas(W, H)
    rng = random.Random(11)
    floor = H - 1
    sl0 = floor - 4
    jl, jr = 6, W - 7                     # filos exteriores de las jambas
    ow0, ow1 = 22, W - 23                 # hueco
    spring, apex = sl0 - 30, sl0 - 50
    mant_bot = apex - 5
    # campana: trapecio que se estrecha hasta el tiro
    hood_bot = mant_bot - 9
    top_w = 38
    hood = c.mask_poly([(4, hood_bot + 1), (W - 5, hood_bot + 1), (W / 2 + top_w / 2, 0), (W / 2 - top_w / 2, 0)])
    ashlar(c, hood, rng, rows=(6, 9), widths=(10, 18))
    # imposta a media campana
    sc = int(hood_bot * 0.45)
    hw = (W - 9) / 2 - ((W - 9) / 2 - top_w / 2) * (1 - sc / hood_bot)
    moulding(c, int(W / 2 - hw), int(W / 2 + hw), sc, [(2, 1, 4), (2, 0, 2)])
    soot_plume(c, W / 2, hood_bot, 0, 18, 10, strength=2.6, where=hood)
    # repisa gruesa moldurada
    moulding(c, 3, W - 4, hood_bot + 1, [(2, 1, 5), (2, 0, 4), (3, -1, 3), (2, -2, 1)])
    # jambas de sillares con columnilla
    for (a, b) in ((jl, ow0 - 1), (ow1 + 1, jr)):
        ashlar(c, c.mask_rect(a, mant_bot, b, sl0 - 1), rng, rows=(7, 10), widths=(8, 14))
    column(c, ow0 - 5, ow0 - 2, mant_bot + 1, sl0 - 1)
    column(c, ow1 + 2, ow1 + 5, mant_bot + 1, sl0 - 1)
    # mensulas bajo la repisa, en los extremos
    corbel(c, jl - 1, jl + 8, mant_bot, mant_bot + 10, side=1)
    corbel(c, jr - 8, jr + 1, mant_bot, mant_bot + 10, side=-1)
    # enjutas sobre el arco
    sp = c.mask_rect(ow0, mant_bot, ow1, spring)
    ashlar(c, sp, rng, rows=(5, 7), widths=(7, 11))
    # hueco apuntado
    cx = W / 2
    hw2 = (ow1 - ow0 + 1) / 2
    R = hw2 * 1.35

    def arch_mask(inset):
        m = np.zeros((H, W), bool)
        for y in range(H):
            for x in range(W):
                if y >= spring:
                    m[y, x] = ow0 + inset <= x <= ow1 - inset and y <= sl0 - 1
                else:
                    # dos arcos de radio R con centros desplazados: apuntado
                    dl = math.hypot(x + 0.5 - (ow0 + inset + R), y + 0.5 - spring)
                    dr = math.hypot(x + 0.5 - (ow1 + 1 - inset - R), y + 0.5 - spring)
                    m[y, x] = dl <= R and dr <= R and y >= apex - 6 + inset
        return m

    outer = arch_mask(-4)
    inner = arch_mask(0)
    ring = outer & ~inner & (np.arange(H)[:, None] <= spring + 1)
    # dovelas: el anillo partido en piezas radiales
    yy, xx = np.mgrid[0:H, 0:W]
    ang = np.degrees(np.arctan2(spring - yy, xx + 0.5 - cx))
    for k in range(11):
        a0, a1 = k * 180 / 11, (k + 1) * 180 / 11
        blk = ring & (ang >= a0) & (ang < a1)
        blk = blk & ~(((ang - a0) < 1.6) & ring)
        c.part(blk, ST, lo=1, hi=5, cap=1.5)
    c.flat(ring & (((ang * 11 / 180) % 1) < 0.14), MORT, 0)
    hearth_inside(c, inner, rng, apex, sl0)
    reveals(c, ow0, ow1, spring - 4, sl0 - 1, 4)
    c.front = andirons_logs(c, ow0 + 2, ow1 - 2, sl0 - 1, rng, lit)
    # hollin sobre la clave y la cara de la repisa
    soot_plume(c, cx, spring, hood_bot - 10, 14, 8, strength=2.0, where=(c.mat >= 0) & ~inner)
    slab(c, 0, W - 1, sl0, floor)
    fire = (ow0 + 3, sl0 - 30, ow1 - 3, sl0 - 2)
    return c, fire, (W / 2 - top_w / 2, top_w)


def c2(lit=True):
    """senorial: dintel adovelado, columnas estriadas, dentellones y el escudo de la Escuela"""
    W, H = 92, 140
    c = Canvas(W, H)
    rng = random.Random(23)
    floor = H - 1
    sl0 = floor - 5
    ow0, ow1 = 24, W - 25
    lint_bot = sl0 - 40
    lint_top = lint_bot - 9
    mant_bot = lint_top
    # campana casi vertical, con chaflan arriba
    hood_bot = mant_bot - 12
    top_w = 46
    hood = c.mask_poly([(6, hood_bot + 1), (W - 7, hood_bot + 1), (W - 10, 26), (W / 2 + top_w / 2, 8),
                        (W / 2 + top_w / 2, 0), (W / 2 - top_w / 2, 0), (W / 2 - top_w / 2, 8), (9, 26)])
    ashlar(c, hood, rng, rows=(7, 10), widths=(12, 20))
    soot_plume(c, W / 2, hood_bot, 0, 14, 10, strength=1.6, where=hood & ~c.mask_rect(int(W / 2 - 18), hood_bot - 54, int(W / 2 + 17), hood_bot - 4))
    # marco moldurado y escudo de la Escuela (campo rojo, circulo y triangulo en oro viejo)
    fx0, fx1, fy0, fy1 = int(W / 2 - 17), int(W / 2 + 16), hood_bot - 52, hood_bot - 6
    frame = c.mask_rect(fx0, fy0, fx1, fy1) & ~c.mask_rect(fx0 + 3, fy0 + 3, fx1 - 3, fy1 - 3)
    c.part(frame, ST, lo=2, hi=5, cap=1.4)
    c.flat(c.mask_rect(fx0 + 3, fy0 + 3, fx1 - 3, fy1 - 3), ST, 1)
    sx, sy = W / 2, fy0 + 8
    shield = c.mask_poly([(sx - 11, sy), (sx + 10, sy), (sx + 10, sy + 18), (sx, sy + 30), (sx - 11, sy + 18)])
    c.part(shield, RED, lo=1, hi=3, cap=2.5)
    ring = c.mask_ellipse([sx - 6, sy + 5, sx + 5, sy + 16]) & ~c.mask_ellipse([sx - 4, sy + 7, sx + 3, sy + 14])
    c.part(ring, GOLD, lo=2, hi=4, cap=1)
    tri = c.mask_poly([(sx - 0.5, sy + 6), (sx + 4, sy + 14), (sx - 5, sy + 14)]) & \
        ~c.mask_poly([(sx - 0.5, sy + 9), (sx + 2, sy + 13), (sx - 3, sy + 13)])
    c.part(tri, GOLD, lo=3, hi=4, cap=1)
    c.part(c.mask_poly([(sx - 13, sy - 1), (sx + 12, sy - 1), (sx + 12, sy + 1), (sx - 13, sy + 1)]), GOLD, lo=1, hi=3)
    # rosetas a los lados
    for rx in (fx0 - 10, fx1 + 10):
        c.part(c.mask_ellipse([rx - 3, fy0 + 18, rx + 3, fy0 + 24]), ST, lo=2, hi=5, cap=1.8)
        c.px(rx, fy0 + 21, ST, 0)
    # repisa con dentellones
    y = moulding(c, 2, W - 3, hood_bot + 1, [(2, 2, 5), (3, 1, 4), (2, 0, 2)])
    for x in range(4, W - 4, 4):
        c.part(c.mask_rect(x, y, x + 2, y + 2), ST, lo=2, hi=4, cap=1)
        c.flat(c.mask_rect(x + 3, y, x + 3, y + 2), ST, 0)
    y += 3
    moulding(c, 4, W - 5, y, [(2, 0, 3), (max(mant_bot - y - 2, 1), -1, 2)])
    # dintel adovelado (arco plano con clave)
    lint = c.mask_rect(ow0 - 3, lint_top, ow1 + 3, lint_bot)
    c.part(lint, ST, lo=1, hi=4, cap=1.4)
    cx = W / 2
    for k in range(-4, 5):
        x = cx + k * 5.2
        c.flat(c.mask_poly([(x - 0.4 + k * 0.9, lint_top), (x + 0.6 + k * 0.9, lint_top), (x + 0.6, lint_bot),
                            (x - 0.4, lint_bot)]), MORT, 0)
    key = c.mask_poly([(cx - 4, lint_top - 2), (cx + 3, lint_top - 2), (cx + 2, lint_bot + 1), (cx - 3, lint_bot + 1)])
    c.part(key, ST, lo=2, hi=5, cap=1.5)
    # jambas y columnas estriadas exentas
    for (a, b) in ((8, ow0 - 1), (ow1 + 1, W - 9)):
        ashlar(c, c.mask_rect(a, lint_bot + 1, b, sl0 - 1), rng, rows=(8, 11), widths=(8, 12))
    for x0 in (3, W - 10):
        column(c, x0, x0 + 6, mant_bot - 1, sl0 - 1, fluted=True, base=4, capital=5)
        # capitel de hojas
        for k in range(3):
            c.px(x0 + 1 + k * 2, mant_bot + 2, ST, 5)
            c.px(x0 + 1 + k * 2, mant_bot + 3, ST, 1)
    inner = c.mask_rect(ow0, lint_bot + 1, ow1, sl0 - 1)
    hearth_inside(c, inner, rng, lint_bot + 1, sl0)
    reveals(c, ow0, ow1, lint_bot + 1, sl0 - 1, 6)
    c.front = andirons_logs(c, ow0 + 2, ow1 - 2, sl0 - 1, rng, lit)
    soot_plume(c, cx, lint_bot, lint_top - 4, 16, 12, strength=1.6, where=lint | key)
    slab(c, 0, W - 1, sl0, floor)
    fire = (ow0 + 3, lint_bot - 2, ow1 - 3, sl0 - 2)
    return c, fire, (W / 2 - top_w / 2, top_w)


def c3(lit=True):
    """de cocina: ancha y baja, viga de madera, campana tendida, pescante con caldero y utensilios"""
    W, H = 94, 104
    c = Canvas(W, H)
    rng = random.Random(37)
    floor = H - 1
    sl0 = floor - 4
    ow0, ow1 = 10, W - 11
    beam_bot = sl0 - 46
    beam_top = beam_bot - 7
    # campana tendida: muy ancha abajo, sube en pendiente hasta el tiro
    hood_bot = beam_top
    top_w = 40
    hood = c.mask_poly([(1, hood_bot), (W - 2, hood_bot), (W - 6, hood_bot - 8), (W / 2 + top_w / 2, 0),
                        (W / 2 - top_w / 2, 0), (5, hood_bot - 8)])
    ashlar(c, hood, rng, rows=(5, 8), widths=(9, 16))
    soot_plume(c, W / 2, hood_bot, 0, 32, 14, strength=3.0, where=hood)
    # repisa de tablon con cacharros
    shelf_y = hood_bot - 12
    hw = (W - 3) / 2 - ((W - 3) / 2 - top_w / 2) * (12 / hood_bot) - 4
    c.part(c.mask_rect(int(W / 2 - hw), shelf_y, int(W / 2 + hw), shelf_y + 2), WOOD, lo=1, hi=4, cap=1)
    for k, (px0, wd, ht, ramp) in enumerate([(-hw + 3, 6, 6, MORT), (-hw + 12, 5, 8, ST), (hw - 18, 8, 5, IRON),
                                             (hw - 8, 5, 7, MORT)]):
        x = int(W / 2 + px0)
        m = c.mask_ellipse([x, shelf_y - ht, x + wd, shelf_y + 1]) | c.mask_rect(x + 1, shelf_y - ht + 1, x + wd - 1,
                                                                                    shelf_y - 1)
        c.part(m, ramp, lo=1, cap=2)
    # viga de madera sobre jambas cortas
    beam = c.mask_rect(0, beam_top, W - 1, beam_bot)
    c.part(beam, WOOD, lo=1, hi=4, cap=1.6)
    for x in range(3, W - 3, 5):
        c.px(x, beam_top + 2 + (x % 3), WOOD, 1)
    c.darken(1.2, beam & (np.abs(np.arange(W)[None, :] - W / 2) < 26))
    for (a, b) in ((0, ow0 - 1), (ow1 + 1, W - 1)):
        ashlar(c, c.mask_rect(a, beam_bot + 1, b, sl0 - 1), rng, rows=(6, 9), widths=(5, 9))
    inner = c.mask_rect(ow0, beam_bot + 1, ow1, sl0 - 1)
    hearth_inside(c, inner, rng, beam_bot + 1, sl0)
    reveals(c, ow0, ow1, beam_bot + 1, sl0 - 1, 7)
    c.front = andirons_logs(c, ow0 + 20, ow1 - 20, sl0 - 1, rng, lit)
    # pescante de hierro desde la jamba izquierda, cadena y caldero
    px0 = ow0 + 2
    c.part(c.mask_rect(px0, beam_bot + 2, px0 + 1, sl0 - 3), IRON, lo=1, cap=1)
    c.part(c.mask_rect(px0, beam_bot + 4, W / 2 + 2, beam_bot + 5), IRON, lo=1, cap=1)
    c.flat(c.mask_poly([(px0 + 1, beam_bot + 12), (px0 + 2, beam_bot + 12), (px0 + 14, beam_bot + 5),
                        (px0 + 13, beam_bot + 5)]), IRON, 2)
    for y in range(beam_bot + 6, beam_bot + 12):
        c.px(W / 2 + (y % 2), y, IRON, 3 if y % 2 else 1)
    cy0 = beam_bot + 12
    pot = c.mask_ellipse([W / 2 - 12, cy0 - 1, W / 2 + 12, cy0 + 16]) & (np.arange(H)[:, None] >= cy0 + 2)
    c.part(pot, IRON, lo=0, hi=3, cap=4)
    c.part(c.mask_rect(W / 2 - 11, cy0 + 1, W / 2 + 10, cy0 + 2), IRON, lo=2, hi=4, cap=1)
    c.flat(c.mask_rect(W / 2 - 8, cy0 + 2, W / 2 + 8, cy0 + 2), IRON, 0)
    for k in (-6, 0, 6):
        c.px(W / 2 + k, cy0 + 15, IRON, 1)
    # utensilios colgados de garfios en la viga: cucharon, espumadera y sarten
    for x, kind in ((ow0 + 6, "cucharon"), (ow1 - 14, "espumadera"), (ow1 - 6, "sarten")):
        c.px(x, beam_bot + 1, IRON, 3)
        c.px(x, beam_bot + 2, IRON, 2)
        if kind == "sarten":
            c.part(c.mask_rect(x, beam_bot + 3, x + 1, beam_bot + 12), WOOD, lo=2, hi=4)
            c.part(c.mask_ellipse([x - 5, beam_bot + 12, x + 6, beam_bot + 23]), IRON, lo=0, hi=4, cap=3)
            c.flat(c.mask_ellipse([x - 3, beam_bot + 14, x + 4, beam_bot + 21]), IRON, 1)
        else:
            c.part(c.mask_rect(x, beam_bot + 3, x, beam_bot + 17), IRON, lo=2, hi=4)
            c.part(c.mask_ellipse([x - 3, beam_bot + 17, x + 3, beam_bot + 23]), IRON, lo=1, hi=4, cap=1.5)
            if kind == "espumadera":
                for k in (-1, 1):
                    c.px(x + k, beam_bot + 20, IRON, 0)
    slab(c, 0, W - 1, sl0, floor)
    fire = (int(W / 2 - 17), cy0 + 13, int(W / 2 + 16), sl0 - 2)
    return c, fire, (W / 2 - top_w / 2, top_w)


def flue(width, seed):
    """un tramo del tiro, 16 px de alto, que encaja consigo mismo arriba y abajo"""
    w = int(round(width))
    c = Canvas(w + 2, 16)
    rng = random.Random(seed)
    for row, (y0, y1) in enumerate(((0, 7), (8, 15))):
        x = -rng.randint(0, 8) if row == 0 else -4
        while x < w + 2:
            bw = rng.randint(9, 15)
            blk = c.mask_rect(max(x, 1), y0, min(x + bw - 2, w), y1 - 1)
            c.part(blk, ST, lo=1, hi=4, cap=1.4)
            c.flat(c.mask_rect(x + bw - 1, y0, x + bw - 1, y1), MORT, 0)
            x += bw
        c.flat(c.mask_rect(1, y1, w, y1), MORT, 0)
    # hollin del humo en el centro, constante para que repita
    xx = np.arange(w + 2)[None, :].repeat(16, 0)
    a = np.clip(1 - np.abs(xx + 0.5 - (w + 2) / 2) / (w * 0.32), 0, 1) * 1.4
    c.darken(a)
    c.mat[:, 0] = -1
    c.mat[:, -1] = -1
    im = c.image(outline=False)
    arr = np.array(im)
    arr[:, 0] = (*CON, 255)
    arr[:, -1] = (*CON, 255)
    return Image.fromarray(arr, "RGBA")


def profile_for(name):
    if name == "C2":
        return lambda t: (0.3 + 0.55 * math.exp(-((t - 0.5) / 0.26) ** 2))
    if name == "C3":
        return lambda t: 0.55 + 0.45 * math.exp(-((t - 0.5) / 0.28) ** 2)          # bajo el caldero, ancho
    return lambda t: (0.35 + 0.65 * math.exp(-((t - 0.5) / 0.26) ** 2)) * (0.85 if t < 0.12 or t > 0.88 else 1)


# ---------------------------------------------------------------- salida
def up(im):
    return im.resize((im.width * 4, im.height * 4), Image.NEAREST)


def guarda_original(im, name, forzar):
    p = ART / (name + ".png")
    if p.exists() and not forzar:
        return Image.open(p).convert("RGBA")       # retocado a mano: se respeta
    im.save(p)
    return im


def main():
    forzar = "--forzar" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, fn, seed in (("C1", c1, 5), ("C2", c2, 9), ("C3", c3, 13)):
        on, fire, (tx, tw) = fn(True)
        off, _, _ = fn(False)
        base = guarda_original(on.image(), "chimenea_" + name, forzar)
        cold = guarda_original(off.image(), "chimenea_%s_apagada" % name, forzar)
        tiro = guarda_original(flue(tw, seed), "chimenea_%s_tiro" % name, forzar)
        fw, fh = fire[2] - fire[0] + 1, fire[3] - fire[1] + 1
        frames = fire_frames(fw, fh, seed, profile_for(name))
        # el tronco de delante y los morillos tapan el pie de las llamas
        arr = np.array(base)
        fr = np.pad(on.front, 1)[fire[1] + 1:fire[1] + 1 + fh, fire[0] + 1:fire[0] + 1 + fw]
        for i, f in enumerate(frames):
            a = np.array(f)
            a[fr] = arr[fire[1] + 1:fire[1] + 1 + fh, fire[0] + 1:fire[0] + 1 + fw][fr]
            frames[i] = Image.fromarray(a, "RGBA")
        sheet = Image.new("RGBA", (fw * FRAMES, fh), (0, 0, 0, 0))
        for i, f in enumerate(frames):
            sheet.paste(f, (i * fw, 0))
        sheet = guarda_original(sheet, "chimenea_%s_fuego" % name, forzar)
        for im, n in ((base, ""), (cold, "_apagada"), (tiro, "_tiro"), (sheet, "_fuego")):
            up(im).save(GAME / ("chimenea_%s%s.png" % (name, n)))
        # el cuerpo lleva un px de contorno alrededor: las coordenadas de dentro se desplazan 1
        meta[name] = {"tam": [base.width, base.height], "fuego": [fire[0] + 1, fire[1] + 1, fw, fh],
                      "fotogramas": FRAMES, "tiro_x": int(round(tx)), "tiro_ancho": tiro.width}
    (ART / "chimenea.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    (GAME / "chimenea.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
