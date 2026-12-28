"""Fuente rococó del Patio (arena de Devium): tres variantes en pixel art nativo (16 px por casilla), sin hielo.

Solo decorado: sin colision, detras de personajes y proyectiles, algo apagada. El patio queda llano.
Piedra de la paleta del castillo con toques de dorado viejo apagado; agua liquida de azul oscuro (nada de cian),
con chorros y ondas en bucle de 4 fotogramas.

  R1  pila de borde ondulado con venera y volutas, balaustre con hojas de acanto, taza en concha y jarron con
      surtidor en el remate
  R2  pila y cartela asimetrica de rocalla: dos grandes volutas en C y S encontradas que sostienen una concha
      desplazada a un lado; el agua sale de la boca de la voluta
  R3  gran venera erguida detras de la pila y dos conchas a distinta altura: el agua baja de una a otra

Volumen: cada pieza se sombrea desde su propio relieve (mapa de alturas por distancia al borde o de torno), con la
luz arriba a la izquierda, contorno interior oscuro entre piezas y contorno de 1 px por fuera.

Salidas
  art/pixel/fuente/fuente_<v>.png        tira de 4 fotogramas a pixel nativo, sin apagar (solo si no existe;
                                         --rehacer la rehace)
  assets/environment/claustro_px/fuente_<v>.png   x4 y apagada para el juego (hframes 4)
  assets/environment/claustro_px/fuente_<v>.json  {"frames", "fps", "borde"}: borde = alto en px de juego del
                                         borde de la pila sobre el suelo (donde se sienta Devium en la intro)
  docs/captures/fuente_rococo.png        R1-R3 con Halbert al lado, a la misma escala, enteras y como en el juego

python tools/artgen/pixel/fuente_rococo.py [--rehacer]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import castle_palette as CP

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "fuente"
GAME = ROOT / "assets" / "environment" / "claustro_px"
W, H = 168, 150
CX = W // 2
FRAMES = 4

CON = (20, 12, 12)
ST = CP.ramp("piedra")                     # 6 tonos, oscuro..claro
GOLD = [(62, 44, 24), (98, 74, 38), (134, 104, 54), (164, 132, 72), (190, 160, 98)]    # dorado viejo apagado
WATER = [(16, 24, 46), (28, 44, 78), (44, 70, 116), (74, 108, 158), (130, 160, 204)]   # agua: azul oscuro
NIGHT = np.array((26, 26, 44))
LIGHT = np.array([-0.55, -0.7, 0.45])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Canvas:
    def __init__(self):
        self.rgb = np.zeros((H, W, 3), np.uint8)
        self.a = np.zeros((H, W), bool)

    # ---------------------------------------------------------------- piezas con volumen
    def part(self, mask, ramp, height=None, lo=1, hi=None, line=True, soft=1.0):
        """pinta una pieza: tono segun la normal de su relieve (luz arriba-izquierda); contorno interior oscuro"""
        mask = mask & ~np.zeros_like(mask)
        if not mask.any():
            return
        if height is None:
            d = ndimage.distance_transform_edt(mask)
            height = np.minimum(d, 4.0) ** 0.8 * soft
        gy, gx = np.gradient(height)
        n = np.dstack([-gx, -gy, np.ones_like(gx) * 0.9])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        dot = n @ LIGHT
        hi = len(ramp) - 1 if hi is None else hi
        t = np.clip(np.round(lo + (dot - 0.15) / 0.85 * (hi - lo) * 1.15), lo, hi).astype(int)
        cols = np.array(ramp)[t]
        self.rgb[mask] = cols[mask]
        self.a |= mask
        if line:
            edge = mask & ~ndimage.binary_erosion(mask)
            # el contorno interior solo donde la pieza queda delante de otra o del vacio, y mas claro arriba
            self.rgb[edge] = ramp[0]

    def lathe(self, y0, y1, prof, ramp, cx=CX, lo=1, line=True):
        """pieza de torno: prof(t) = medio ancho para t de 0 (arriba) a 1 (abajo)"""
        mask = np.zeros((H, W), bool)
        height = np.zeros((H, W))
        for y in range(int(y0), int(y1)):
            t = (y - y0) / max(y1 - y0 - 1, 1)
            r = prof(t)
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                dx = x + 0.5 - cx
                if 0 <= x < W and abs(dx) <= r:
                    mask[y, x] = True
                    height[y, x] = np.sqrt(max(r * r - dx * dx, 0.0))
        self.part(mask, ramp, height=height * 0.9, lo=lo, line=line)
        return mask

    def poly(self, pts, ramp, lo=1, line=True, soft=1.0):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255)
        mask = np.array(m) > 0
        self.part(mask, ramp, lo=lo, line=line, soft=soft)
        return mask

    def stroke(self, pts, width, ramp, lo=1, line=True):
        """trazo grueso a lo largo de una curva (volutas, tallos): circulos de radio decreciente"""
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        for i, (x, y) in enumerate(pts):
            r = width(i / max(len(pts) - 1, 1))
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        mask = np.array(m) > 0
        self.part(mask, ramp, lo=lo, line=line)
        return mask

    # ---------------------------------------------------------------- detalles
    def px(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.rgb[y, x] = c
            self.a[y, x] = True

    def groove(self, pts, dark, light):
        """estria tallada: linea oscura y una luz debajo a la derecha"""
        for x, y in pts:
            self.px(x + 1, y, light)
        for x, y in pts:
            self.px(x, y, dark)

    def outline(self):
        out = self.rgb.copy()
        grown = ndimage.binary_dilation(self.a)
        ring = grown & ~self.a
        out[ring] = CON
        return out, grown

    def image(self):
        rgb, a = self.outline()
        im = np.dstack([rgb, (a * 255).astype(np.uint8)])
        return Image.fromarray(im, "RGBA")


# ---------------------------------------------------------------- curvas
def spiral(cx, cy, r0, r1, a0, turns, n=60, flip=1):
    """espiral de voluta: de radio r0 a r1 empezando en el angulo a0 (grados)"""
    pts = []
    for i in range(n):
        t = i / (n - 1)
        a = np.radians(a0) + flip * t * turns * 2 * np.pi
        r = r0 + (r1 - r0) * t
        pts.append((cx + np.cos(a) * r, cy + np.sin(a) * r))
    return pts


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n):
        t = i / (n - 1)
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


# ---------------------------------------------------------------- piezas comunes
def basin(c, w, rim_y=H - 30, half=74, asym=0.0):
    """pila de borde festoneado y labio dorado; panza en gola con gallones que convergen hacia el pie; volutas
    enroscadas en los extremos del labio (una mayor que otra) y venera dorada al frente. El agua se ve como una
    lamina entre el labio de atras y el de delante"""
    floor = H
    # labio de atras (fino) y agua entre los dos labios
    c.lathe(rim_y - 7, rim_y - 4, lambda t: half - 5, ST, lo=1)
    w.pools.append((CX - half + 6, CX + half - 5, rim_y - 4, 3))
    # pie: zocalo abocinado y fuste corto
    c.lathe(floor - 5, floor, lambda t: 40 + 6 * t, ST, lo=1)
    c.lathe(floor - 9, floor - 4, lambda t: 26 + 8 * t ** 2, ST, lo=1)
    # panza: cuarto de ovalo que recoge hacia el fuste
    def prof(t):
        return 26 + (half - 2 - 26) * np.sqrt(max(1 - t * t, 0.0))
    body = c.lathe(rim_y + 2, floor - 8, prof, ST, lo=1)
    # gallones: estrias curvas que bajan del labio al fuste
    for k in range(-6, 7):
        if k == 0:
            continue
        seg = []
        for y in range(rim_y + 4, floor - 9):
            t = (y - rim_y - 2) / (floor - 8 - rim_y - 2)
            r = prof(t)
            seg.append((CX + k / 7.0 * r * 0.95, y))
        c.groove(seg, ST[1], ST[4])
    # labio de delante: banda con el canto de arriba festoneado
    m = np.zeros((H, W), bool)
    tops = {}
    for x in range(CX - half, CX + half + 1):
        u = (x - CX) / half
        wave = 2.0 * abs(np.sin((x - CX) * np.pi / 13.0 + asym))
        top = rim_y - 1 - wave * (0.4 + 0.6 * (1 - abs(u)))
        tops[x] = top
        for y in range(int(round(top)), rim_y + 4):
            m[y, x] = True
    c.part(m, ST, lo=2, soft=0.8)
    for x in range(CX - half + 2, CX + half - 1):
        c.px(x, round(tops[x]) + 1, GOLD[3] if (x - CX) < 8 else GOLD[2])
    # volutas enroscadas en los extremos del labio (asimetricas)
    c.stroke(spiral(CX - half - 1, rim_y + 6, 6.5, 1.2, -70, 1.15, flip=-1), lambda t: 2.4 - 1.4 * t, ST, lo=2)
    c.stroke(spiral(CX + half + 1, rim_y + 5, 5, 1.0, 250, 1.1), lambda t: 2.0 - 1.0 * t, ST, lo=2)
    # cartela: venera dorada con dos hojas
    leaf(c, CX - 6 + asym * 2, rim_y + 15, -1, 9)
    leaf(c, CX + 6 + asym * 2, rim_y + 15, 1, 8)
    shell(c, CX + asym * 2, rim_y + 13, 9, up=True, ramp=GOLD, ribs=8)
    return rim_y


def shell(c, cx, cy, r, up=True, ramp=ST, ribs=11, lo=1):
    """venera: abanico de costillas con el borde festoneado; up = se abre hacia arriba"""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    pts = [(cx, cy)]
    n = ribs * 6
    for i in range(n + 1):
        a = np.pi + np.pi * i / n if up else np.pi * i / n
        rr = r * (0.9 + 0.1 * abs(np.cos(i * np.pi / 6)))
        pts.append((cx + np.cos(a) * rr, cy + np.sin(a) * rr * 0.9))
    d.polygon(pts, fill=255)
    mask = np.array(m) > 0
    c.part(mask, ramp, lo=lo, soft=0.9)
    # costillas
    for k in range(1, ribs):
        a = np.pi + np.pi * k / ribs if up else np.pi * k / ribs
        line = [(cx + np.cos(a) * rr * 0.25, cy + np.sin(a) * rr * 0.25 * 0.9) for rr in [r * 0.25]]
        seg = [(cx + np.cos(a) * t, cy + np.sin(a) * t * 0.9) for t in np.linspace(r * 0.3, r * 0.85, int(r))]
        c.groove(seg, ramp[1], ramp[min(len(ramp) - 1, 4)])
    c.px(cx, cy - (1 if up else -1), ramp[0])
    return mask


def leaf(c, x, y, sx, size):
    """hoja de acanto: sale hacia arriba y se curva hacia fuera, con el borde dentado"""
    pts = []
    for i in range(14):
        t = i / 13
        pts.append((x + sx * (size * 0.9 * t ** 1.7), y - size * np.sin(t * np.pi * 0.85)))
    c.stroke(pts, lambda t: 2.6 * (1 - t) + 0.8, ST, lo=2)
    # dientes
    for i in (4, 8, 11):
        px, py = pts[i]
        c.px(px - sx, py + 1, ST[1])


def baluster(c, y0, y1, w=10, cx=CX):
    """balaustre en pera con collarines y hojas de acanto en la base"""
    def prof(t):
        return w * (0.45 + 0.55 * np.sin(np.pi * (0.15 + 0.75 * t)) ** 2) if t < 0.92 else w * 0.9
    m = c.lathe(y0, y1, prof, ST, cx=cx, lo=1)
    for yy in (y0 + 2, y1 - 3):
        for x in range(cx - w, cx + w + 1):
            if 0 <= yy < H and m[yy, x]:
                c.px(x, yy, GOLD[2] if x < cx else GOLD[1])
    for sx in (-1, 1):
        leaf(c, cx + sx * 4, y1 - 2, sx, 8)


def shell_bowl(c, cx, y, half, depth=10, asym=0.0):
    """taza en concha: cuenco festoneado con costillas que se abren hacia abajo y labio dorado"""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    pts = []
    n = 40
    for i in range(n + 1):
        t = i / n
        x = cx - half + 2 * half * t
        top = y - 1.5 * abs(np.sin(t * np.pi * 6 + asym))
        pts.append((x, top))
    for i in range(n, -1, -1):
        t = i / n
        x = cx + (-half + 2 * half * t) * (0.25 + 0.75 * (1 - 0)) * (0.35 + 0.65 * np.sin(np.pi * t) ** 0.3) ** 0
        bottom = y + depth * np.sin(np.pi * t) ** 0.7
        pts.append((cx - half + 2 * half * t, bottom))
    d.polygon(pts, fill=255)
    mask = np.array(m) > 0
    c.part(mask, ST, lo=1, soft=0.9)
    for k in range(1, 7):
        t = k / 7
        x0 = cx - half + 2 * half * t
        seg = [(x0 + (cx - x0) * s * 0.5, y + 1 + depth * 0.85 * s * np.sin(np.pi * t) ** 0.7) for s in np.linspace(0, 1, depth)]
        c.groove(seg, ST[1], ST[4])
    for i in range(n + 1):
        t = i / n
        c.px(cx - half + 2 * half * t, y - 1.5 * abs(np.sin(t * np.pi * 6 + asym)), GOLD[3] if t < 0.5 else GOLD[2])
    return mask


def urn(c, cx, y0, y1):
    def prof(t):
        if t < 0.12:
            return 4.5
        if t < 0.2:
            return 3
        return 3 + 4.5 * np.sin(np.pi * (t - 0.2) / 0.8 * 0.95) ** 1.2
    m = c.lathe(y0, y1, prof, ST, cx=cx, lo=1)
    yy = int(y0 + (y1 - y0) * 0.55)
    for x in range(cx - 8, cx + 9):
        if m[yy, x]:
            c.px(x, yy, GOLD[3] if x < cx else GOLD[2])
    # asas en voluta
    c.stroke(spiral(cx - 8, yy - 2, 3, 1, 90, 0.8), lambda t: 1.2, ST, lo=2)
    c.stroke(spiral(cx + 8, yy - 2, 3, 1, 90, 0.8, flip=-1), lambda t: 1.2, ST, lo=2)


# ---------------------------------------------------------------- agua animada
class Water:
    """laminas, chorros y ondas: se pintan por fotograma desplazando el patron (bucle de 4)"""

    def __init__(self):
        self.falls = []      # (x, y0, y1, ancho)
        self.arcs = []       # (puntos)
        self.pools = []      # (x0, x1, y, alto)

    def draw(self, im, f):
        a = np.array(im)

        def put(x, y, c):
            x, y = int(round(x)), int(round(y))
            if 0 <= x < W and 0 <= y < H:
                a[y, x] = list(c) + [255]

        for (x0, x1, y, hgt) in self.pools:
            for x in range(int(x0), int(x1)):
                for dy in range(hgt):
                    put(x, y + dy, WATER[2] if dy == 0 else WATER[1])
                k = (x + f * 3) % 9
                if k == 0:
                    put(x, y, WATER[4])
                    put(x + 1, y, WATER[3])
                elif k == 5:
                    put(x, y + 1, WATER[3])
        for (x, y0, y1, w) in self.falls:
            for y in range(int(y0), int(y1)):
                for dx in range(w):
                    k = (y - f * 2 + dx * 3) % 8
                    c = WATER[4] if k < 2 else WATER[3] if k < 5 else WATER[2]
                    if dx == 0 or dx == w - 1:
                        c = WATER[3] if k < 3 else WATER[2]
                    put(x + dx, y, c)
            # espuma al caer
            for i, ox in enumerate(range(-2, w + 2)):
                if (i + f) % 3 != 0:
                    put(x + ox, y1 - 1, WATER[4] if (i + f) % 2 else WATER[3])
            if f % 2 == 0:
                put(x - 2, y1 - 2, WATER[3])
                put(x + w + 1, y1 - 2, WATER[3])
        for pts in self.arcs:
            # chorro continuo de 2 px con brillos que avanzan (no punteado: que no parezca un proyectil)
            for i, (x, y) in enumerate(pts):
                k = (i - f * 2) % 6
                put(x, y, WATER[4] if k < 2 else WATER[3])
                put(x, y + 1, WATER[2])
        return Image.fromarray(a, "RGBA")


def leafy(c, pts, every=7, size=6, side=1):
    """hojas de acanto a lo largo de una voluta (alternando lado)"""
    for i in range(every // 2, len(pts) - 4, every):
        x, y = pts[i]
        nx, ny = pts[i + 1]
        dx, dy = nx - x, ny - y
        nrm = np.array([-dy, dx]) / (np.hypot(dx, dy) + 1e-6) * side
        side = -side
        leaf_pts = [(x + nrm[0] * size * t + dx * t * 2, y + nrm[1] * size * t - 2 * t * t) for t in np.linspace(0, 1, 8)]
        c.stroke(leaf_pts, lambda t: 1.8 * (1 - t) + 0.5, ST, lo=2)


# ---------------------------------------------------------------- variantes
def r1():
    c, w = Canvas(), Water()
    rim = basin(c, w, rim_y=H - 30, half=74)
    top = H - 80
    baluster(c, top + 8, rim - 5, w=9)
    shell_bowl(c, CX, top + 6, 34, depth=12)
    urn(c, CX, top - 22, top + 4)
    # surtidor del jarron: dos arcos que caen en la taza
    for s in (-1, 1):
        w.arcs.append([(CX + s * (2 + 1.7 * i), top - 23 - 7 * np.sin(i / 15 * np.pi) + i * 0.6) for i in range(17)])
    # cortinas de agua que caen de los festones de la taza a la pila
    for x, wd in ((CX - 34, 4), (CX - 22, 3), (CX + 18, 3), (CX + 29, 4)):
        w.falls.append((x, top + 7, rim - 4, wd))
    return c, w, H - rim


def r2():
    c, w = Canvas(), Water()
    rim = basin(c, w, rim_y=H - 29, half=72, asym=0.9)
    # cartela de rocalla: gran voluta en C a la izquierda y en S a la derecha, encontradas, con hojas de acanto
    left = bezier((CX - 6, rim - 6), (CX - 34, rim - 24), (CX - 30, rim - 66), (CX - 8, rim - 74)) + \
        spiral(CX - 8, rim - 66, 8, 1.5, -90, 1.0)
    c.stroke(left, lambda t: 5.5 - 4 * t, ST, lo=1)
    c.groove([(x - 1.5, y) for x, y in left[2:38]], ST[2], ST[5])
    right = bezier((CX + 6, rim - 6), (CX + 30, rim - 18), (CX + 2, rim - 42), (CX + 22, rim - 50)) + \
        spiral(CX + 17, rim - 47, 5, 1.2, -30, 1.1, flip=-1)
    c.stroke(right, lambda t: 4.5 - 3.2 * t, ST, lo=1)
    c.groove([(x - 1, y) for x, y in right[2:34]], ST[2], ST[5])
    leaf(c, CX - 10, rim - 5, -1, 11)
    leaf(c, CX + 10, rim - 5, 1, 9)
    shell(c, CX + 1, rim - 8, 9, up=True, ramp=GOLD, ribs=7)
    # concha desplazada a la derecha, sobre la voluta en S
    shell_bowl(c, CX + 30, rim - 54, 21, depth=9, asym=0.5)
    # remate: venera dorada sobre la voluta izquierda
    shell(c, CX - 10, rim - 78, 8, up=True, ramp=GOLD, ribs=7)
    # agua: sale de la boca de la voluta izquierda en arco hasta la concha, y de la concha cae a la pila
    w.arcs.append(bezier((CX - 4, rim - 66), (CX + 8, rim - 80), (CX + 24, rim - 74), (CX + 28, rim - 58), n=26))
    w.falls.append((CX + 10, rim - 53, rim - 4, 3))
    w.falls.append((CX + 47, rim - 53, rim - 4, 4))
    return c, w, H - rim


def r3():
    c, w = Canvas(), Water()
    # gran venera erguida detras (se pinta primero: queda detras de la pila)
    shell(c, CX - 4, H - 30, 60, up=True, ramp=ST, ribs=13)
    c.stroke(spiral(CX - 62, H - 40, 9, 2, 160, 1.1), lambda t: 3 - 2 * t, ST, lo=2)
    c.stroke(spiral(CX + 54, H - 46, 7, 1.5, 20, 1.0, flip=-1), lambda t: 2.6 - 1.6 * t, ST, lo=2)
    rim = basin(c, w, rim_y=H - 30, half=76, asym=1.7)
    # remate dorado de la venera, con la boca de la que sale el agua
    shell(c, CX - 4, H - 90, 9, up=True, ramp=GOLD, ribs=7)
    # dos conchas a distinta altura (cascada asimetrica)
    shell_bowl(c, CX - 24, H - 68, 18, depth=8)
    shell_bowl(c, CX + 22, H - 50, 16, depth=7, asym=1.0)
    w.falls.append((CX - 6, H - 88, H - 69, 3))           # de la boca del remate a la concha alta
    w.falls.append((CX - 9, H - 67, H - 51, 3))           # de la concha alta a la baja
    w.falls.append((CX - 44, H - 67, rim - 4, 3))
    w.falls.append((CX + 36, H - 49, rim - 4, 3))
    w.falls.append((CX + 6, H - 49, rim - 4, 3))
    return c, w, H - rim


def frames(c, w):
    base = c.image()
    strip = Image.new("RGBA", (W * FRAMES, H), (0, 0, 0, 0))
    for f in range(FRAMES):
        strip.alpha_composite(w.draw(base, f), (f * W, 0))
    return strip


def dim(im):
    """version de juego: detras de todo, algo apagada y fria para no competir con personajes ni proyectiles"""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    lum = rgb.mean(axis=2, keepdims=True)
    rgb = lum + (rgb - lum) * 0.85
    rgb = rgb * 0.8 + NIGHT * 0.2
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    force = "--rehacer" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    out = {}
    for v, fn in (("R1", r1), ("R2", r2), ("R3", r3)):
        p = ART / f"fuente_{v}.png"
        c, w, borde = fn()
        if force or not p.exists():
            frames(c, w).save(p)
            print("escrito", p.relative_to(ROOT))
        else:
            print("se conserva", p.relative_to(ROOT))
        strip = Image.open(p).convert("RGBA")
        g = dim(strip)
        g.resize((g.width * 4, g.height * 4), Image.NEAREST).save(GAME / f"fuente_{v}.png")
        (GAME / f"fuente_{v}.json").write_text(json.dumps({"frames": FRAMES, "fps": 6, "borde": borde}))
        out[v] = (strip, g)
    # lamina: R1-R3 enteras (arriba) y como en el juego (abajo, apagadas), con Halbert al lado
    hal = Image.open(ROOT / "art" / "pixel" / "halbert" / "halbert_idle.png").convert("RGBA").crop((0, 0, 72, 72))
    cw = W + 40
    sheet = Image.new("RGBA", (cw * 3 + 8, (H + 10) * 2), (30, 30, 48, 255))
    for i, v in enumerate(("R1", "R2", "R3")):
        strip, g = out[v]
        x = 8 + i * cw
        sheet.alpha_composite(strip.crop((0, 0, W, H)), (x, 0))
        sheet.alpha_composite(hal, (x + W - 40, H - 72 + 6))
        sheet.alpha_composite(g.crop((0, 0, W, H)), (x, H + 10))
        sheet.alpha_composite(hal, (x + W - 40, 2 * (H + 10) - 72 - 4))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(ROOT / "docs" / "captures" / "fuente_rococo.png")
    print("lamina docs/captures/fuente_rococo.png")


if __name__ == "__main__":
    main()
