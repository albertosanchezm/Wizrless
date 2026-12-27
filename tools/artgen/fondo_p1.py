"""Fondos de frente por el metodo P1 (el de la bodega, aprobado por Alberto) para el resto de la escuela.

Reglas comunes: pared de frente, sin fuga ni suelo pintado; la piedra del nivel (material de fondos.json) alineada con
la rejilla del mundo, un 27 % mas oscura y menos saturada que el muro y con poco contraste; sombra de contacto del
techo, los laterales y el suelo; medio pilar pegado a cada lateral, zocalo y cornisa; luz solo de las velas del juego
(una placa de hierro bajo cada una); elementos dibujados a pixel y a escala; paredes de descanso. Cada sala con lo
suyo, y sus repisas como parte de un mueble o de la obra (el tipo de plataforma va en plataformas.json).

  python tools/artgen/fondo_p1.py n1 n6 a1 k2 ...     (o "todas")

Salen a assets/environment/escuela_hd/<archivo>_p1.webp; se eligen con Ajustes.fondo_frontal (<sala>: "p1").
"""
import math
import random
import sys
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "assets" / "environment" / "escuela_hd"
MUROS = ROOT / "assets" / "environment" / "castillo_px" / "muros.png"
PIEZAS = ROOT / "assets" / "props" / "escuela"
NIVEL = ROOT / "data" / "levels" / "escuela_fase1.json"
FONDOS = GAME / "fondos.json"
CONTORNO = (18, 13, 15)
MATERIAL = {"sillar": 0, "mamposteria": 1, "ladrillo": 2}

# velas que el juego cuelga en la pared (Room._build_props), en casillas del mundo, por sala
VELAS = {
    "N1": [(72.5, 25.5), (79.5, 25.5), (86.5, 25.5)],
    "N6": [(171.5, 40.5), (158.5, 43.5), (147.5, 46.5), (166.5, 46.5), (173.5, 46.5), (180.5, 46.5)],
    "A1": [(119.5, 44.5), (109.5, 46.5), (126.5, 46.5), (133.5, 46.5), (140.5, 46.5)],
    "K2": [(188.5, 88.5), (206.5, 88.5), (213.5, 88.5), (220.5, 88.5), (196.5, 91.5), (189.5, 94.5), (194.5, 97.5),
           (187.5, 100.5), (185.5, 103.5), (199.5, 103.5), (206.5, 103.5), (213.5, 103.5), (220.5, 103.5)],
}

_NIVEL = None
# lo que se pinta encima de la pared lisa (hornacinas, muebles, mapas...): ahi no se cuelga una vela.
# Cajas en pixel nativo de la sala; main() las guarda en tile del mundo para tools/artgen/velas_sitios.py
OCUPADO = []
SITIOS = ROOT / "art" / "velas" / "ocupado"


def ocupa(x0, y0, x1, y1, que):
    OCUPADO.append([int(x0), int(y0), int(x1), int(y1), que])


def nivel():
    global _NIVEL
    if _NIVEL is None:
        _NIVEL = json.loads(NIVEL.read_text(encoding="utf-8"))
    return _NIVEL


class Sala:
    def __init__(self, clave):
        d = nivel()
        self.clave = clave
        self.nombre = [k for k in d["salas"] if k.split(" ")[0] == clave][0]
        self.x0, self.y0, self.x1, self.y1 = d["salas"][self.nombre]
        self.w, self.h = (self.x1 - self.x0) * 16, (self.y1 - self.y0) * 16
        meta = json.loads(FONDOS.read_text(encoding="utf-8"))["salas"][self.nombre]
        self.archivo = meta["archivo"]
        self.material = MATERIAL[meta["material"]]
        self.velas = VELAS.get(clave, [])

    def u(self, x):
        return round((x - self.x0) * 16)

    def v(self, y):
        return round((y - self.y0) * 16)

    def repisas(self):
        """repisas de madera de la sala (tambien las de zonas secretas a la vista): (u0, u1, v de la cara de arriba)"""
        d = nivel()
        todas = list(d["repisas"]) + [r for z in d["zonas_secretas"] for r in z.get("repisas", [])]
        return [(self.u(r[0]), self.u(r[2]), self.v(r[1])) for r in todas
                if self.x0 <= r[0] < self.x1 and self.y0 <= r[1] < self.y1]

    def solidos(self, m=3):
        """mascara de piedra del nivel alrededor de la sala, en pixel nativo con m casillas de margen"""
        d = nivel()
        gx0, gy0 = self.x0 - m, self.y0 - m
        W, H = self.x1 - self.x0 + 2 * m, self.y1 - self.y0 + 2 * m
        aire = np.zeros((H, W), bool)

        def pon(r, val):
            a, b, c, e = r
            aire[max(0, b - gy0):max(0, e - gy0), max(0, a - gx0):max(0, c - gx0)] = val

        for r in list(d["salas"].values()) + list(d["pasos"]):
            pon(r, True)
        for z in d["zonas_secretas"]:
            for k in ("sala", "paso"):
                if k in z:
                    pon(z[k], True)
        for f in d["muros_falsos"]:
            pon(f["sala"], True)
        for r in d.get("solidos", []):
            pon(r, False)
        for f in d["muros_falsos"]:
            pon(f["muro"], False)
        return np.kron(~aire, np.ones((16, 16), bool)), m * 16


# ------------------------------------------------------------------------------------------------ piedra
def pano(s, f=1.0, gris=0.08, frio=0.0):
    m = Image.open(MUROS).convert("RGB")
    k = s.material
    p = np.asarray(m.crop((k * 512, 0, k * 512 + 512, 512)).resize((128, 128), Image.NEAREST), dtype=np.float32)
    p = p * f
    g = p.mean(axis=2, keepdims=True)
    p = p * (1 - gris) + g * gris + np.array([-6, -2, 8]) * frio
    return p.clip(0, 255)


def piedra(s, f=1.0, gris=0.08, frio=0.0, desfase=(0, 0)):
    """la piedra del nivel en la posicion del mundo de la sala: las juntas siguen las de los muros"""
    p = pano(s, f, gris, frio)
    x0, y0 = (s.x0 * 16 + desfase[0]) % 128, (s.y0 * 16 + desfase[1]) % 128
    reps = np.tile(p, ((s.h + y0) // 128 + 2, (s.w + x0) // 128 + 2, 1))
    return Image.fromarray(reps[y0:y0 + s.h, x0:x0 + s.w].astype(np.uint8))


def mascara(s, dibuja):
    m = Image.new("L", (s.w, s.h), 0)
    dibuja(ImageDraw.Draw(m))
    return m


def pega_piedra(s, img, mask, f, gris=0.08, frio=0.0, desfase=(40, 6)):
    img.paste(piedra(s, f, gris, frio, desfase), (0, 0), mask)


def oscurece(img, mask, k):
    a = np.asarray(img, dtype=np.float32).copy()
    mm = np.asarray(mask, dtype=np.float32)[..., None] / 255.0
    a[..., :3] = a[..., :3] * (1 - mm * (1 - k))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def sombra_contacto(s, img, fuerza=0.8, alcance=20):
    sol, m = s.solidos()
    dist = ndimage.distance_transform_edt(~sol)[m:m + s.h, m:m + s.w]
    k = 1 - fuerza * np.clip(1 - dist / alcance, 0, 1) ** 1.6
    a = np.asarray(img, dtype=np.float32).copy()
    a[..., :3] *= k[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def jerarquia(img, f=0.95, gris=0.3, contraste=0.55):
    """el ajuste aprobado en la bodega: ~27 % mas oscuro que el muro, menos saturado, poco contraste"""
    a = np.asarray(img, dtype=np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = a * (1 - gris) + g * gris
    m = a.mean((0, 1))
    a = (m + (a - m) * contraste) * f
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------------------------------------ obra
PIEDRA_LUZ = (104, 88, 76)
PIEDRA_SOMBRA = (44, 34, 32)


def pilar(s, img, cx, top=0, ancho=24, f=0.8, zocalo=True):
    """pilastra de la misma piedra, otra fabrica: sombra arrojada a la derecha, canto de luz, zocalo en el suelo"""
    h = s.h
    x0, x1 = cx - ancho // 2, cx + ancho // 2 - 1
    ocupa(x0, top, x1, h, "pilar")      # no tapa una vela: tools/artgen/velas_escena.py las pone simetricas en el
    img.paste(oscurece(img, mascara(s, lambda d: d.rectangle((x1 + 1, top, x1 + 7, h), fill=255)), 0.62))
    pega_piedra(s, img, mascara(s, lambda d: d.rectangle((x0, top, x1, h), fill=255)), f)
    img.paste(oscurece(img, mascara(s, lambda d: d.rectangle((x1 - 4, top, x1, h), fill=255)), 0.72))
    d = ImageDraw.Draw(img)
    d.line((x0, top, x0, h), fill=CONTORNO)
    d.line((x1, top, x1, h), fill=CONTORNO)
    d.line((x0 + 1, top, x0 + 1, h), fill=PIEDRA_LUZ)
    if zocalo:
        d.rectangle((x0 - 3, h - 14, x1 + 3, h - 1), fill=(78, 66, 60), outline=CONTORNO)
        d.line((x0 - 2, h - 13, x1 + 2, h - 13), fill=(110, 94, 84))
        d.line((x0 - 2, h - 7, x1 + 2, h - 7), fill=(40, 32, 30))


def medios_pilares(s, img, ancho=14, f=0.8, izq=(0, None), der=(0, None)):
    """medio pilar pegado a cada lateral: (desde, hasta) en v; hasta None = al suelo"""
    for lado, (top, bot) in ((-1, izq), (1, der)):
        if top is None:
            continue
        bot = s.h if bot is None else bot
        x0, x1 = (0, ancho - 1) if lado < 0 else (s.w - ancho, s.w - 1)
        pega_piedra(s, img, mascara(s, lambda d: d.rectangle((x0, top, x1, bot), fill=255)), f)
        d = ImageDraw.Draw(img)
        xe = x1 if lado < 0 else x0
        d.line((xe, top, xe, bot), fill=CONTORNO)
        d.line((xe - lado, top, xe - lado, bot), fill=PIEDRA_LUZ if lado > 0 else PIEDRA_SOMBRA)
        if bot < s.h:              # acaba en una mensula sobre el hueco de paso
            d.polygon([(x0, bot), (x1, bot), (x1 if lado < 0 else x0, bot + 8)], fill=(70, 58, 52), outline=CONTORNO)


def cornisa(s, img, alto=7):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, s.w, alto), fill=(54, 44, 40))
    d.line((0, alto, s.w, alto), fill=CONTORNO)
    d.line((0, alto - 1, s.w, alto - 1), fill=(88, 74, 66))
    for x in range(4, s.w, 12):
        d.rectangle((x, alto + 1, x + 5, alto + 3), fill=(48, 38, 34), outline=CONTORNO)


def zocalo(s, img, alto=12):
    """banda de losas de piedra al pie de la pared, sobre el suelo del juego"""
    d = ImageDraw.Draw(img)
    y0 = s.h - alto
    m = mascara(s, lambda dd: dd.rectangle((0, y0, s.w, s.h), fill=255))
    pega_piedra(s, img, m, 0.7, desfase=(16, 3))
    d = ImageDraw.Draw(img)
    d.line((0, y0, s.w, y0), fill=CONTORNO)
    d.line((0, y0 + 1, s.w, y0 + 1), fill=(96, 82, 72))
    for x in range(-(s.x0 * 16) % 32, s.w, 32):
        d.line((x, y0 + 2, x, s.h), fill=(36, 28, 26))


def velas_de(s):
    """velas de pared de la sala (assets/environment/escuela_hd/velas.json, tools/artgen/velas_sitios.py):
    [(u, v, lado)] en pixel nativo de la sala"""
    p = GAME / "velas.json"
    if not p.exists():
        return [(s.u(x), s.v(y), 0) for x, y in s.velas]
    d = json.loads(p.read_text(encoding="utf-8"))
    return [(s.u(x), s.v(y), l) for x, y, l in d["pared"] if s.x0 <= x < s.x1 and s.y0 <= y < s.y1]


def candiles(s, img):
    """hollin sobre cada vela de pared (el brazo y su placa son del juego): mancha tenue que sube de la llama"""
    a = np.asarray(img, dtype=np.float32).copy()
    yy, xx = np.mgrid[0:s.h, 0:s.w]
    for cx, cy, _l in velas_de(s):
        fy = cy - 6                                         # llama, en nativo (24 unidades sobre el punto)
        k = np.clip(1 - np.hypot((xx - cx) / 5.0, (yy - (fy - 9)) / 12.0), 0, 1) * (yy < fy)
        a[..., :3] *= (1 - 0.35 * k)[..., None]
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))


def hornacina(s, img, x0, x1, alto, f_dentro=0.28, suelo=None):
    """hueco de medio punto, hondo"""
    suelo = s.h if suelo is None else suelo
    r = (x1 - x0) // 2
    top = suelo - alto
    ocupa(x0 - 5, top - 5, x1 + 5, suelo, "hornacina")
    m = mascara(s, lambda d: (d.rectangle((x0, top + r, x1, suelo), fill=255),
                              d.pieslice((x0, top, x1, top + 2 * r), 180, 360, fill=255)))
    pega_piedra(s, img, m, f_dentro, 0.4, 0.4, (0, 0))
    a = np.asarray(img, dtype=np.float32).copy()
    yy, xx = np.mgrid[0:s.h, 0:s.w]
    k = 1 - 0.55 * np.maximum(np.clip(1 - np.minimum(xx - x0, x1 - xx) / 10.0, 0, 1),
                              np.clip(1 - (yy - top) / (alto * 0.7), 0, 1))
    mm = np.asarray(m) > 0
    a[mm, :3] *= k[mm, None]
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img)
    d.arc((x0 - 5, top - 5, x1 + 5, top + 2 * r + 5), 180, 360, fill=CONTORNO)
    d.arc((x0 - 4, top - 4, x1 + 4, top + 2 * r + 4), 180, 360, fill=(96, 82, 72))
    d.arc((x0, top, x1, top + 2 * r), 180, 360, fill=CONTORNO)
    for xe in (x0, x1):
        d.line((xe, top + r, xe, suelo), fill=CONTORNO)
    return top, r


# ------------------------------------------------------------------------------------------------ muebles y objetos
MADERA = (58, 38, 26)
MADERA_LUZ = (84, 56, 36)
NOGAL = [(26, 17, 13), (38, 25, 18), (52, 34, 24), (66, 45, 31)]
PINO = [(52, 38, 26), (74, 54, 36), (96, 72, 48), (118, 90, 60)]
LOMOS = [(86, 34, 32), (44, 62, 44), (42, 50, 78), (104, 82, 44), (70, 46, 34), (76, 70, 62), (60, 30, 48)]


def caja(d, box, fill, luz=None, sombra=None):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=fill, outline=CONTORNO)
    if luz:
        d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=luz)
    if sombra:
        d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=sombra)


def libros(d, x0, x1, y, rng, alto=(10, 16)):
    """fila de lomos sobre una balda a la altura y"""
    x = x0
    while x < x1 - 2:
        w = rng.choice([2, 3, 3, 4])
        hh = rng.randint(*alto)
        if rng.random() < 0.08:          # hueco o libro tumbado
            d.rectangle((x, y - 3, min(x1, x + 9), y - 1), fill=rng.choice(LOMOS), outline=CONTORNO)
            x += 10
            continue
        c = rng.choice(LOMOS)
        d.rectangle((x, y - hh, x + w - 1, y - 1), fill=c)
        d.line((x, y - hh, x, y - 1), fill=CONTORNO)
        d.point((x + w // 2, y - hh + 3), fill=tuple(min(255, v + 50) for v in c))
        x += w
    d.line((x0, y - 1, x1, y - 1), fill=CONTORNO)


def libreria(s, img, x0, x1, top, bottom, rng, baldas=None, apagado=1.0):
    """libreria de nogal hasta el suelo: costados, copete, baldas cada ~22 px (o las dadas) llenas de lomos;
    apagado < 1 la oscurece para que no compita con las librerias del juego, que van delante"""
    ocupa(x0 - 3, top - 5, x1 + 3, bottom, "libreria")
    d = ImageDraw.Draw(img)
    caja(d, (x0, top, x1, bottom), NOGAL[0])
    baldas = baldas or list(range(top + 24, bottom - 6, 22))
    for y in baldas:
        libros(d, x0 + 4, x1 - 4, y, rng, (10, min(17, 20)))
        d.rectangle((x0 + 3, y, x1 - 3, y + 2), fill=NOGAL[2], outline=CONTORNO)
    for xe in (x0, x1 - 3):
        d.rectangle((xe, top, xe + 3, bottom), fill=NOGAL[2], outline=CONTORNO)
        d.line((xe + 1, top + 1, xe + 1, bottom - 1), fill=NOGAL[3])
    d.rectangle((x0 - 3, top - 5, x1 + 3, top), fill=NOGAL[2], outline=CONTORNO)
    d.line((x0 - 2, top - 4, x1 + 2, top - 4), fill=NOGAL[3])
    d.rectangle((x0 - 1, bottom - 6, x1 + 1, bottom), fill=NOGAL[1], outline=CONTORNO)
    if apagado < 1:
        m = mascara(s, lambda dd: dd.rectangle((x0 - 3, top - 5, x1 + 3, bottom), fill=255))
        img.paste(oscurece(img, m, apagado))
        img.paste(Image.blend(img, Image.new("RGB", img.size, (28, 24, 26)), 0.25), (0, 0), m)


def atril(d, cx, suelo):
    ocupa(cx - 11, suelo - 42, cx + 11, suelo, "atril")
    d.rectangle((cx - 1, suelo - 30, cx + 1, suelo - 2), fill=NOGAL[2], outline=CONTORNO)
    d.rectangle((cx - 6, suelo - 3, cx + 6, suelo - 1), fill=NOGAL[2], outline=CONTORNO)
    d.polygon([(cx - 10, suelo - 36), (cx + 10, suelo - 40), (cx + 10, suelo - 34), (cx - 10, suelo - 30)],
              fill=NOGAL[2], outline=CONTORNO)
    d.polygon([(cx - 9, suelo - 37), (cx, suelo - 40), (cx + 9, suelo - 41), (cx, suelo - 38)], fill=(150, 138, 112))
    d.line((cx, suelo - 40, cx, suelo - 38), fill=(90, 80, 66))


def mapa(d, x0, y0, w, h, rng):
    """mapa de pergamino clavado a la pared, con costas y rosa de los vientos"""
    ocupa(x0, y0, x0 + w, y0 + h, "mapa")
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(122, 106, 78), outline=CONTORNO)
    d.rectangle((x0 + 2, y0 + 2, x0 + w - 2, y0 + h - 2), outline=(96, 80, 58))
    pts = []
    cx, cy = x0 + w * 0.45, y0 + h * 0.5
    for k in range(14):
        a = 2 * math.pi * k / 14
        rr = min(w, h) * (0.22 + 0.14 * rng.random())
        pts.append((cx + rr * math.cos(a) * 1.3, cy + rr * math.sin(a)))
    d.polygon(pts, outline=(70, 54, 40))
    d.line((x0 + w - 9, y0 + 6, x0 + w - 9, y0 + 14), fill=(84, 40, 34))
    d.line((x0 + w - 13, y0 + 10, x0 + w - 5, y0 + 10), fill=(84, 40, 34))
    for x, y in ((x0 + 1, y0 + 1), (x0 + w - 1, y0 + 1)):
        d.point((x, y), fill=(150, 140, 120))


# simbolos alquimicos de 9x9 tallados en las placas del friso (X = surco claro)
GLIFOS = {
    "fuego":   ["....X....", "...X.X...", "...X.X...", "..X...X..", "..X...X..", ".X.....X.", ".X.....X.", "X.......X", "XXXXXXXXX"],
    "agua":    ["XXXXXXXXX", "X.......X", ".X.....X.", ".X.....X.", "..X...X..", "..X...X..", "...X.X...", "...X.X...", "....X...."],
    "aire":    ["....X....", "...X.X...", "..X...X..", "XXXXXXXXX", ".X.....X.", ".X.....X.", "X.......X", "X.......X", "XXXXXXXXX"],
    "tierra":  ["XXXXXXXXX", "X.......X", "X.......X", ".X.....X.", "XXXXXXXXX", "..X...X..", "...X.X...", "...X.X...", "....X...."],
    "sol":     ["..XXXXX..", ".X.....X.", "X.......X", "X.......X", "X...X...X", "X.......X", "X.......X", ".X.....X.", "..XXXXX.."],
    "luna":    ["...XXX...", "..XX.....", ".XX......", ".X.......", ".X.......", ".X.......", ".XX......", "..XX.....", "...XXX..."],
    "azufre":  ["....X....", "...X.X...", "..X...X..", ".X.....X.", "XXXXXXXXX", "....X....", "..XXXXX..", "....X....", "....X...."],
    "mercurio": [".X.....X.", "..XXXXX..", ".X.....X.", ".X.....X.", "..XXXXX..", "....X....", "..XXXXX..", "....X....", "....X...."],
    "sal":     ["..XXXXX..", ".X.....X.", "X.......X", "X.......X", "XXXXXXXXX", "X.......X", "X.......X", ".X.....X.", "..XXXXX.."],
}


def glifo(d, x0, y0, nombre, luz=(150, 132, 108), sombra=(34, 28, 26)):
    """simbolo tallado: surco claro con su sombra debajo a la derecha"""
    filas = GLIFOS[nombre]
    for y, fila in enumerate(filas):
        for x, c in enumerate(fila):
            if c == "X":
                d.point((x0 + x + 1, y0 + y + 1), fill=sombra)
    for y, fila in enumerate(filas):
        for x, c in enumerate(fila):
            if c == "X":
                d.point((x0 + x, y0 + y), fill=luz)


def banco(d, x0, x1, suelo):
    caja(d, (x0, suelo - 12, x1, suelo - 9), PINO[1], PINO[2])
    for x in (x0 + 3, x1 - 6):
        d.rectangle((x, suelo - 9, x + 2, suelo - 1), fill=PINO[0], outline=CONTORNO)


def ventanuco(d, cx, top, ancho=18, alto=22):
    """ventanuco alto: derrame en sombra, cristal apagado emplomado con un parteluz de piedra (sin reja: la escuela
    no es una carcel); no da mas luz que una vela"""
    ocupa(cx - ancho // 2 - 4, top - 4, cx + ancho // 2 + 4, top + alto + 4, "ventana")
    d.rectangle((cx - ancho // 2 - 4, top - 4, cx + ancho // 2 + 4, top + alto + 4), fill=(30, 24, 24), outline=CONTORNO)
    d.rectangle((cx - ancho // 2, top, cx + ancho // 2, top + alto), fill=(34, 40, 52), outline=CONTORNO)
    for y in range(top + 4, top + alto, 5):                        # emplomado fino en rombo
        d.line((cx - ancho // 2 + 1, y, cx + ancho // 2 - 1, y), fill=(28, 32, 42))
    d.rectangle((cx - 1, top, cx + 1, top + alto), fill=(78, 66, 60), outline=CONTORNO)       # parteluz
    d.line((cx - ancho // 2 - 4, top + alto + 4, cx + ancho // 2 + 4, top + alto + 4), fill=(96, 82, 72))


def perchero(d, x0, x1, y):
    """tabla de colgar con clavijas: la capa de novicio con su capucha, el zurron y un rosario; tonos algo mas
    claros que la pared para que se lean"""
    ocupa(x0 - 4, y, max(x1, x0 + 54), y + 53, "perchero")
    caja(d, (x0, y, x1, y + 5), (92, 62, 40), (132, 96, 62), (60, 40, 28))
    for x in (x0 + 2, x1 - 4):
        d.point((x, y + 2), fill=(150, 140, 130))
    for x in range(x0 + 8, x1 - 4, 14):
        d.rectangle((x, y + 5, x + 2, y + 8), fill=(132, 96, 62), outline=CONTORNO)
    # capa: capucha colgando de la clavija, cuerpo que se abre hacia abajo, pliegues y ribete
    cx = x0 + 9
    capa = [(cx - 4, y + 8), (cx + 5, y + 8), (cx + 9, y + 14), (cx + 13, y + 52), (cx - 11, y + 52), (cx - 7, y + 14)]
    d.polygon(capa, fill=(70, 58, 86), outline=CONTORNO)
    d.polygon([(cx - 4, y + 9), (cx + 4, y + 9), (cx + 6, y + 17), (cx - 6, y + 17)], fill=(92, 78, 112))
    d.line((cx - 3, y + 17, cx + 3, y + 17), fill=(40, 32, 50))
    for k, x in enumerate((cx - 5, cx, cx + 6)):
        d.line((x, y + 20, x + (k - 1) * 3, y + 50), fill=(50, 40, 64))
    d.line((cx - 10, y + 51, cx + 12, y + 51), fill=(104, 90, 124))
    d.line((cx - 7, y + 15, cx - 10, y + 50), fill=(96, 84, 118))
    # zurron de cuero con la correa
    bx = x0 + 34
    d.line((bx - 4, y + 8, bx - 8, y + 20), fill=(110, 80, 50))
    d.line((bx + 4, y + 8, bx + 7, y + 20), fill=(110, 80, 50))
    d.rounded_rectangle((bx - 10, y + 19, bx + 9, y + 34), 3, fill=(116, 86, 54), outline=CONTORNO)
    d.line((bx - 9, y + 24, bx + 8, y + 24), fill=(84, 60, 38))
    d.point((bx, y + 27), fill=(170, 150, 110))
    # rosario de cuentas
    rx = x0 + 48
    for k in range(9):
        a = math.pi * k / 8
        d.point((rx + round(5 * math.cos(a)), y + 9 + round(12 * math.sin(a))), fill=(160, 140, 104))
    d.line((rx, y + 21, rx, y + 26), fill=(160, 140, 104))
    d.line((rx - 2, y + 23, rx + 2, y + 23), fill=(160, 140, 104))


def argolla(d, cx, cy, largo=22):
    ocupa(cx - 4, cy - 5, cx + 4, cy + 5 + largo, "argolla")
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), outline=(64, 60, 64))
    d.rectangle((cx - 1, cy - 5, cx + 1, cy - 3), fill=(40, 36, 40), outline=CONTORNO)
    for k in range(0, largo, 3):
        d.ellipse((cx - 1, cy + 3 + k, cx + 1, cy + 5 + k), outline=(54, 50, 54))


def rayas(d, x0, y0, n=11):
    """cuenta de dias arañada en la piedra"""
    ocupa(x0 - 13, y0, x0 + n * 4, y0 + 8, "rayas")
    for k in range(n):
        x = x0 + k * 3 + (k // 5) * 3
        if k % 5 == 4:
            d.line((x - 13, y0 + 2, x, y0 + 7), fill=(98, 86, 76))
        else:
            d.line((x, y0, x, y0 + 8), fill=(98, 86, 76))


def cobres(d, x0, x1, y, rng):
    """barra de hierro con cazos y sartenes de cobre colgados"""
    d.rectangle((x0, y, x1, y + 2), fill=(44, 40, 44), outline=CONTORNO)
    for x in (x0, x1):
        d.rectangle((x - 1, y - 2, x + 1, y + 4), fill=(30, 28, 30))
    x = x0 + 8
    while x < x1 - 10:
        d.line((x, y + 3, x, y + 7), fill=(30, 28, 30))
        if rng.random() < 0.5:
            r = rng.randint(6, 9)
            d.ellipse((x - r, y + 7, x + r, y + 7 + 2 * r), fill=(118, 64, 40), outline=CONTORNO)
            d.ellipse((x - r + 3, y + 10, x + r - 3, y + 4 + 2 * r), outline=(150, 92, 58))
        else:
            d.rectangle((x - 6, y + 7, x + 6, y + 15), fill=(110, 60, 38), outline=CONTORNO)
            d.line((x - 5, y + 8, x + 5, y + 8), fill=(150, 92, 58))
        x += rng.randint(18, 24)


def tarros(d, x0, x1, y, rng):
    for x in range(x0 + 4, x1 - 4, 9):
        k = rng.random()
        if k < 0.4:
            d.rectangle((x - 3, y - 10, x + 3, y - 1), fill=(96, 74, 54), outline=CONTORNO)
            d.rectangle((x - 3, y - 12, x + 3, y - 10), fill=(140, 120, 92), outline=CONTORNO)
        elif k < 0.7:
            d.ellipse((x - 4, y - 12, x + 4, y - 1), fill=(86, 58, 42), outline=CONTORNO)
            d.line((x - 2, y - 9, x - 2, y - 4), fill=(116, 82, 58))
        elif k < 0.85:
            d.ellipse((x - 4, y - 7, x + 4, y - 1), fill=(150, 128, 70), outline=CONTORNO)   # queso
        else:
            d.polygon([(x - 4, y - 1), (x + 4, y - 1), (x + 3, y - 11), (x - 3, y - 11)], fill=(120, 104, 76),
                      outline=CONTORNO)                                                       # saco
            d.line((x - 2, y - 11, x + 2, y - 13), fill=(80, 64, 44))


def despensa(s, img, h, rng, contenido=tarros):
    """mueble de despensa a medida de las repisas del juego: cada repisa es una balda, con dos hiladas de cosas
    debajo y pies hasta el suelo; debajo, la pared a la vista"""
    d = ImageDraw.Draw(img)
    rep = sorted(s.repisas(), key=lambda r: r[2])
    for x0, x1, y in rep:
        abajo = [r for r in rep if r[2] > y and r[0] < x1 - 4 and r[1] > x0 + 4]
        fondo = min(min((r[2] for r in abajo), default=h), y + 4 + 26)
        ocupa(x0, y, x1, fondo, "despensa")
        ocupa(x0, y, x0 + 6, h, "despensa")
        ocupa(x1 - 6, y, x1, h, "despensa")
        d.rectangle((x0 + 2, y + 4, x1 - 3, fondo - 1), fill=PINO[0])
        for xx in range(x0 + 6, x1 - 4, 8):
            d.line((xx, y + 5, xx, fondo - 1), fill=(42, 30, 20))
        contenido(d, x0 + 3, x1 - 4, fondo - 2, rng)
        for px in (x0 + 1, x1 - 5):
            d.rectangle((px, y + 4, px + 3, h - 1), fill=PINO[1], outline=CONTORNO)
            d.line((px + 1, y + 5, px + 1, h - 2), fill=PINO[2])


def estanteria_pared(d, x0, x1, ys, rng, contenido):
    for y in ys:
        contenido(d, x0 + 2, x1 - 2, y, rng)
        caja(d, (x0, y, x1, y + 3), PINO[1], PINO[2])
        for x in (x0 + 4, x1 - 6):
            d.line((x, y + 4, x, y + 10), fill=(30, 28, 30))
            d.line((x, y + 10, x + 4, y + 4), fill=(30, 28, 30))


# ------------------------------------------------------------------------------------------------ salas
# brillo por sala: los muros de cada sala reciben otra luz en el juego; se calibra para quedar ~27 % por debajo
BRILLO = {"T1": 1.15, "T2": 1.1, "N1": 0.95, "N6": 1.15, "A1": 0.95, "K2": 1.3, "K1": 1.1, "G3-G4": 0.78}


def acabado(s, img):
    # el hollin de cada vela lo pone el juego (Room._pon_vela): las velas se mueven a mano en el editor
    return sombra_contacto(s, jerarquia(img, BRILLO.get(s.clave, 0.95)))


def boveda_canon(s, img, arranque, flecha, borde=12, margen=0):
    """boveda de canon rebajada vista de frente, de muro a muro: arco de dovelas que arranca a la altura arranque
    (px desde arriba) sobre impostas, con flecha px de subida; las enjutas de las esquinas de arriba son la misma
    piedra del nivel en sombra (la masa del techo), asi el techo real se lee curvo y no hay costura con la
    silleria de encima. Debajo del arco, la pared se oscurece hacia la clave (la boveda le hace sombra).
    margen > 0 separa los arranques de los muros: el arco apoya en mensulas a margen px de cada lado y por fuera
    la masa del techo baja hasta la imposta"""
    ancho = s.w - 2 * margen
    a = ancho / 2
    R = (a * a + flecha * flecha) / (2 * flecha)
    cy = arranque - flecha + R
    xs = np.arange(s.w)
    curva = cy - np.sqrt(np.maximum(R * R - (xs - margen - a) ** 2, 0))  # intrados: y por columna
    fuera = (xs < margen) | (xs >= s.w - margen)
    curva[fuera] = arranque + borde                                       # fuera del arco: masa hasta la imposta
    yy = np.mgrid[0:s.h, 0:s.w][0]
    enjuta = yy < curva[None, :] - borde
    banda = (yy >= curva[None, :] - borde) & (yy < curva[None, :]) & ~fuera[None, :]
    bajo = (yy >= curva[None, :]) & (yy < curva[None, :] + 40) & ~fuera[None, :]
    a_img = np.asarray(img, dtype=np.float32).copy()
    masa = np.asarray(piedra(s, 0.62, 0.1, 0.0, (0, 0)), dtype=np.float32)          # la silleria del techo
    a_img[enjuta] = masa[enjuta] * (0.8 + 0.2 * np.clip(yy[enjuta] / max(arranque, 1), 0, 1))[:, None]
    dovela = np.asarray(piedra(s, 0.85, 0.12, 0.0, (8, 4)), dtype=np.float32)
    a_img[banda] = dovela[banda]
    k = 0.5 + 0.5 * np.clip((yy - curva[None, :]) / 40.0, 0, 1)
    a_img[bajo] *= k[bajo][:, None]
    img.paste(Image.fromarray(a_img.clip(0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img)
    # contornos del arco y juntas radiales de las dovelas
    pts_i = [(x, curva[x]) for x in range(margen, s.w - margen, 2)] + [(s.w - margen - 1, curva[s.w - margen - 1])]
    pts_e = [(x, curva[x] - borde) for x in range(margen, s.w - margen, 2)] + [(s.w - margen - 1, curva[s.w - margen - 1] - borde)]
    d.line(pts_i, fill=CONTORNO)
    d.line([(x, y + 1) for x, y in pts_i], fill=(60, 48, 44))
    d.line(pts_e, fill=CONTORNO)
    d.line([(x, y + 1) for x, y in pts_e], fill=(112, 96, 84))
    ang0 = math.asin(min(1.0, a / R))
    n = 26
    for k in range(1, n):
        t = -ang0 + 2 * ang0 * k / n
        xi, yi = margen + a + R * math.sin(t), cy - R * math.cos(t)
        xe, ye = margen + a + (R + borde) * math.sin(t), cy - (R + borde) * math.cos(t)
        d.line((xi, yi, xe, ye), fill=CONTORNO)
    # impostas: molduras de arranque en cada muro, o mensulas bajo cada arranque si el arco esta separado del muro
    if margen:
        for c in (margen + 4, s.w - margen - 5):
            d.rectangle((c - 9, arranque - 2, c + 9, arranque + 3), fill=(78, 66, 60), outline=CONTORNO)
            d.line((c - 8, arranque - 1, c + 8, arranque - 1), fill=(118, 100, 88))
            d.polygon([(c - 6, arranque + 3), (c + 6, arranque + 3), (c + 3, arranque + 11), (c, arranque + 15),
                       (c - 3, arranque + 11)], fill=(78, 66, 60), outline=CONTORNO)
    else:
        for x0, x1 in ((0, 14), (s.w - 15, s.w - 1)):
            d.rectangle((x0, arranque - 2, x1, arranque + 4), fill=(78, 66, 60), outline=CONTORNO)
            d.line((x0 + 1, arranque - 1, x1 - 1, arranque - 1), fill=(118, 100, 88))
    ocupa(0, 0, s.w, arranque + 4, "boveda")
    return curva


def jofaina(d, cx, y):
    """jarra y jofaina de barro sobre una balda (y = cara de arriba de la balda)"""
    d.ellipse((cx - 8, y - 5, cx + 8, y + 1), fill=(150, 112, 80), outline=CONTORNO)        # jofaina
    d.line((cx - 6, y - 4, cx + 6, y - 4), fill=(186, 150, 112))
    jx = cx + 13
    d.polygon([(jx - 3, y - 14), (jx + 3, y - 14), (jx + 5, y - 8), (jx + 4, y), (jx - 4, y), (jx - 5, y - 8)],
              fill=(140, 100, 70), outline=CONTORNO)                                         # jarra
    d.line((jx - 2, y - 12, jx - 3, y - 4), fill=(176, 138, 100))
    d.arc((jx + 3, y - 12, jx + 9, y - 5), 270, 90, fill=CONTORNO)


def apunte(d, x0, y0, rng):
    """hoja de apuntes de hechizos clavada en la pared: renglones y un circulo con su glifo"""
    d.polygon([(x0, y0), (x0 + 15, y0 + 1), (x0 + 16, y0 + 20), (x0 + 1, y0 + 19)], fill=(196, 178, 140),
              outline=CONTORNO)
    d.point((x0 + 8, y0 + 2), fill=(60, 50, 44))                                           # clavo
    for y in range(y0 + 5, y0 + 11, 2):
        d.line((x0 + 3, y, x0 + rng.randint(8, 13), y), fill=(120, 100, 80))
    d.ellipse((x0 + 4, y0 + 11, x0 + 12, y0 + 18), outline=(110, 70, 60))
    d.point((x0 + 8, y0 + 14), fill=(110, 70, 60))


def n1():
    """dormitorio del novicio (celda monastica, no prision), abovedado: canon rebajado de muro a muro sobre
    impostas, ventanuco alto emplomado, perchero con el habito, balda con libros, jarra y jofaina, apuntes de
    hechizos clavados y un rebaje de piedra sobre la cama"""
    s = Sala("N1")
    rng = random.Random(1)
    img = piedra(s, 0.62)
    zocalo(s, img)
    d = ImageDraw.Draw(img)
    ventanuco(d, s.u(79.5), 40)
    perchero(d, s.u(81.2), s.u(85.0), s.v(21.6))
    # balda de pared entre la cama y la mesa: libros a un lado, jarra y jofaina al otro
    by = s.v(21.4)
    caja(d, (s.u(73.0), by, s.u(76.6), by + 3), NOGAL[2], NOGAL[3], NOGAL[0])
    for cx in (s.u(73.5), s.u(76.1)):
        mensula(d, cx, by - 5)
    libros(d, s.u(73.2), s.u(74.6), by, rng, (8, 12))
    jofaina(d, s.u(75.2), by)
    apunte(d, s.u(77.0), s.v(20.4), rng)
    # rebaje de piedra sobre la cama 1D (pies en 70: de 68,4 a 72,6)
    hornacina(s, img, s.u(68.7), s.u(72.9), 50, 0.3)
    medios_pilares(s, img, izq=(0, s.v(23)), der=(0, s.v(23)))
    img = acabado(s, img)
    # la boveda va despues del acabado: sus enjutas son la silleria del techo del juego (sin el ajuste de plano de
    # fondo), y asi el techo y la boveda son una misma masa, sin costura
    boveda_canon(s, img, s.v(20.2), 54, margen=18)
    return s, img


def n6():
    """sala de estudio: librerias de nogal hasta el techo entre pilastras, con baldas de libros; las repisas del juego
    son las baldas altas de dos de ellas; atriles con libros abiertos en el suelo y un tramo de pared con un tapiz"""
    s = Sala("N6")
    rng = random.Random(6)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    pil = [s.u(x) for x in (152.0, 165.0, 176.5)]
    rep = s.repisas()
    # librerias: entre pilastras, a medida de las repisas que caen en su tramo
    tramos = [(16, pil[0] - 14), (pil[0] + 14, pil[1] - 14), (pil[1] + 14, pil[2] - 14), (pil[2] + 14, s.w - 16)]
    for i, (a, b) in enumerate(tramos):
        if i in (0, 3):
            continue                  # las librerias del juego van ahi delante: pared de descanso detras

        dentro = [r for r in rep if r[0] < b and r[1] > a]
        top = min([r[2] for r in dentro], default=s.v(39.0)) + 4
        if dentro:
            a, b = min(r[0] for r in dentro) + 1, max(r[1] for r in dentro) - 2
        libreria(s, img, a, b, top, s.h - 12, rng, apagado=0.62)
    d = ImageDraw.Draw(img)
    for x in pil:
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    # tapiz alto a la derecha, por encima de la libreria del juego; el atril a la izquierda de la otra
    tx = (pil[2] + 14 + s.w - 16) // 2
    ocupa(tx - 20, 36, tx + 20, 110, "tapiz")
    d.rectangle((tx - 16, 40, tx + 16, 110), fill=(60, 34, 34), outline=CONTORNO)
    d.rectangle((tx - 13, 43, tx + 13, 107), outline=(108, 86, 50))
    d.polygon([(tx - 6, 60), (tx + 6, 60), (tx, 74)], outline=(108, 86, 50))
    d.line((tx - 20, 38, tx + 20, 38), fill=(44, 40, 44))
    atril(d, s.u(146.9), s.h - 12)
    medios_pilares(s, img, izq=(0, s.v(44)), der=(0, s.v(44)))
    return s, acabado(s, img)


def a1():
    """aula de primeras letras: friso con el abecedario tallado, mapas de pergamino entre pilastras, bancos corridos
    al pie de la pared; la pizarra y el altar del juego quedan delante, con pared lisa detras"""
    s = Sala("A1")
    rng = random.Random(11)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    pil = [s.u(x) for x in (113.0, 126.0, 135.5)]    # la pizarra centrada en su pano; el candelabro en el siguiente
    for x in pil:
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    # friso de letras: placas de piedra con un signo cada una, de pilastra a pilastra
    fy = 40
    ocupa(pil[0] + 12, fy, s.w - 16, fy + 16, "friso")
    d.rectangle((pil[0] + 12, fy, s.w - 16, fy + 16), fill=(70, 60, 56), outline=CONTORNO)
    d.line((pil[0] + 13, fy + 1, s.w - 17, fy + 1), fill=(104, 90, 80))
    sig = list(GLIFOS)
    for k, x in enumerate(range(pil[0] + 17, s.w - 26, 14)):
        if x + 12 > pil[1] - 12 and x < pil[1] + 12 or x + 12 > pil[2] - 12 and x < pil[2] + 12:
            continue
        d.rectangle((x, fy + 3, x + 11, fy + 13), fill=(62, 52, 48), outline=(44, 36, 34))
        glifo(d, x + 1, fy + 4, sig[k % len(sig)])
    # mapas entre pilastras
    mapa(d, pil[0] + 22, 76, 58, 40, rng)
    mapa(d, pil[1] - 70, 84, 44, 32, rng)
    mapa(d, pil[2] + 18, 70, 46, 56, rng)
    medios_pilares(s, img, izq=(0, s.v(44)), der=(0, s.v(44)))
    return s, acabado(s, img)


def ristras(d, x0, x1, y, rng):
    """clavos en la pared con ristras de ajos, manojos de hierbas y un embutido: nada que parezca una balda"""
    ocupa(x0 - 5, y - 2, x1 + 5, y + 28, "ristras")
    for x in range(x0, x1, 22):
        d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=(40, 36, 40), outline=CONTORNO)
        k = rng.random()
        if k < 0.4:
            for j in range(6):
                d.ellipse((x - 3 + (j % 2) * 2, y + 3 + j * 4, x + 2 + (j % 2) * 2, y + 7 + j * 4),
                          fill=(170, 156, 128), outline=CONTORNO)
        elif k < 0.75:
            d.line((x, y + 1, x, y + 5), fill=(90, 70, 44))
            d.polygon([(x - 5, y + 5), (x + 5, y + 5), (x + 2, y + 22), (x - 2, y + 22)], fill=(70, 86, 50),
                      outline=CONTORNO)
        else:
            d.line((x, y + 1, x, y + 4), fill=(90, 70, 44))
            d.rounded_rectangle((x - 3, y + 4, x + 3, y + 26), 3, fill=(116, 52, 40), outline=CONTORNO)


def mensula(d, cx, y):
    """mensula de piedra bajo una balda (y = cara de arriba de la balda)"""
    d.polygon([(cx - 6, y + 8), (cx + 6, y + 8), (cx + 4, y + 16), (cx, y + 22), (cx - 4, y + 16)],
              fill=(78, 66, 60), outline=CONTORNO)
    d.line((cx - 5, y + 9, cx + 5, y + 9), fill=(110, 94, 84))


def cobres_colgados(d, x0, x1, y, rng, evita=()):
    """cazos y sartenes colgados de ganchos bajo la balda (y = cara de arriba)"""
    ocupa(x0, y, x1, y + 36, "cobres")
    x = x0 + 10
    while x < x1 - 10:
        if any(abs(x - e) < 14 for e in evita):
            x += 6
            continue
        d.line((x, y + 8, x, y + 12), fill=(30, 28, 30))
        if rng.random() < 0.5:
            r = rng.randint(6, 8)
            d.ellipse((x - r, y + 12, x + r, y + 12 + 2 * r), fill=(118, 64, 40), outline=CONTORNO)
            d.ellipse((x - r + 3, y + 15, x + r - 3, y + 9 + 2 * r), outline=(150, 92, 58))
        else:
            d.line((x, y + 12, x, y + 20), fill=(70, 40, 28))
            d.ellipse((x - 8, y + 20, x + 8, y + 28), fill=(110, 60, 38), outline=CONTORNO)
            d.line((x - 6, y + 22, x + 6, y + 22), fill=(150, 92, 58))
        x += rng.randint(20, 26)


def k2():
    """cocina grande: a la izquierda la despensa (sus baldas son las repisas del juego) con tarros, quesos y sacos;
    arco tiznado del hogar tras la chimenea del juego; la balda larga de arriba es un vasar sobre mensulas de piedra
    con los cobres colgados debajo; ristras en el muro de la derecha"""
    s = Sala("K2")
    rng = random.Random(2)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    cx = s.u(200.0)
    hornacina(s, img, cx - 44, cx + 44, 190, 0.24)
    izq = [r for r in s.repisas() if r[0] < s.u(202)]
    vasar = [r for r in s.repisas() if r[0] >= s.u(202)]
    s_izq = Sala("K2")
    s_izq.repisas = lambda: izq
    despensa(s_izq, img, s.h, rng)
    d = ImageDraw.Draw(img)
    for x0, x1, y in vasar:
        apoyos = list(range(x0 + 24, x1 - 8, 64))
        for m in apoyos:
            mensula(d, m, y)
        cobres_colgados(d, x0, x1, y, rng, apoyos)
    ristras(d, s.u(216.0), s.u(222.6), s.v(96.0), rng)
    medios_pilares(s, img, izq=(0, s.v(101)), der=(0, s.v(83)))
    return s, acabado(s, img)


# ------------------------------------------------------------------------------------------------ tanda 2
def _ff():
    """las piezas del salon de tools/artgen/fondo_frontal.py (otro trabajo: solo se importa)"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fondo_frontal
    return fondo_frontal


def vidriera_noche(s, img, ff, cx, top, sill, semilla):
    """el ventanal del salon, de noche: los panos apagados, nunca mas claros que una vela"""
    ff.vidriera(img, cx, top, sill, 80, semilla=semilla)
    r = 40
    ocupa(cx - r - 10, top - 6, cx + r + 10, sill + 8, "ventanal")
    m = mascara(s, lambda d: (d.rectangle((cx - r, top + r, cx + r, sill), fill=255),
                              d.pieslice((cx - r, top, cx + r, top + 2 * r), 180, 360, fill=255)))
    img.paste(oscurece(img, m, 0.5))


def estatua(s, img, ff, cx):
    ocupa(cx - 26, s.h - 14 - 68 - 6, cx + 26, s.h, "hornacina")
    ff.hornacina(img, cx, s.h, 40, 68)


def g3():
    """gran salon: pared de sillar con pilastras cada 256, la chimenea monumental en el centro (su repisa es la del
    juego y la repisa alta de la tribuna cruza la campana), tapices arriba en cada tramo, ventanales apagados de
    noche, una estatua de maestro en su hornacina a cada extremo y friso de madera tras las mesas nobles; las repisas
    sobre mensulas de piedra"""
    ff = _ff()
    s = Sala("G3-G4")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    centro = s.w // 2 // 16 * 16
    pil = [centro - 128 - 256, centro - 128, centro + 128, centro + 128 + 256]
    tramos = list(zip([0] + pil, pil + [s.w]))
    rep = s.repisas()
    for i, (a, b) in enumerate(tramos):
        cx = (a + b) // 2
        if a < centro < b:
            continue
        ocupa(cx - 40, 18, cx + 40, 134, "tapiz")
        ff.tapiz(img, cx, 26, 64, 104, ff.TAPICES[i % 4] if i < 2 else ff.TAPICES[(i - 1) % 4])
        vidriera_noche(s, img, ff, cx, 212, 376, i)
        if i in (1, 3):               # mesa noble del juego delante: friso de madera de pilastra a pilastra
            ocupa(a + 22, s.h - 76, b - 22, s.h, "friso")
            ff.friso_madera(img, a + 22, b - 22, s.h)
    estatua(s, img, ff, 48)
    estatua(s, img, ff, s.w - 48)
    for x in pil:
        pilar(s, img, x)
    medio = [r for r in rep if r[0] <= centro <= r[1]]
    repisa_y = max(r[2] for r in medio)
    banda_y = min(r[2] for r in medio)
    ocupa(centro - 94, 0, centro + 94, s.h, "chimenea")      # el friso de la repisa es lo mas ancho
    ff.chimenea_monumental(img, centro, s.h, repisa_y, banda_y)
    d = ImageDraw.Draw(img)
    for x0, x1, y in rep:
        for x in (x0 + 8, x1 - 9):
            if not (centro - 92 < x < centro + 92 and y >= repisa_y):
                ff.mensula_piedra(d, x, y)
    medios_pilares(s, img, izq=(0, None), der=(0, s.v(101)))
    return s, acabado(s, img)


def espetera(d, x0, x1, y, rng):
    """vasar de platos: listón con los platos de peltre de canto, apoyados en la pared (y = pie de los platos)"""
    ocupa(x0 - 2, y - 20, x1 + 2, y + 4, "espetera")
    d.rectangle((x0, y, x1, y + 3), fill=PINO[1], outline=CONTORNO)
    d.line((x0 + 1, y + 1, x1 - 1, y + 1), fill=PINO[3])
    for x in range(x0 + 8, x1 - 6, 15):
        r = 7 if rng.random() < 0.7 else 5
        d.ellipse((x - r, y - 2 * r, x + r, y), fill=(92, 90, 92), outline=CONTORNO)
        d.ellipse((x - r + 3, y - 2 * r + 3, x + r - 3, y - 3), outline=(122, 118, 116))
    d.rectangle((x0 + 2, y - 8, x0 + 4, y), fill=PINO[0])
    d.rectangle((x1 - 4, y - 8, x1 - 2, y), fill=PINO[0])
    d.line((x0, y - 9, x1, y - 9), fill=PINO[0])


def jarras(d, x0, x1, y, rng):
    """jarras y cantaros de barro colgados de clavos (y = altura de los clavos)"""
    ocupa(x0 - 4, y - 2, x1 + 4, y + 26, "jarras")
    for x in range(x0 + 6, x1 - 6, 18):
        d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=(40, 36, 40), outline=CONTORNO)
        alto = rng.randint(14, 20)
        d.line((x, y + 1, x, y + 4), fill=(60, 50, 40))
        d.polygon([(x - 3, y + 4), (x + 3, y + 4), (x + 6, y + 4 + alto // 2), (x + 4, y + 4 + alto),
                   (x - 4, y + 4 + alto), (x - 6, y + 4 + alto // 2)], fill=(112, 70, 48), outline=CONTORNO)
        d.line((x - 3, y + 6, x - 4, y + 3 + alto), fill=(136, 92, 62))


def k1():
    """comedor de servicio: pared de sillar con dos pilastras; la repisa baja es un vasar de platos, la alta un vasar
    sobre mensulas con los cazos colgados debajo y las jarras encima; ventanuco alto a la izquierda y ristras sobre
    el brasero a la derecha; las mesas del refectorio son del juego"""
    s = Sala("K1")
    rng = random.Random(21)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    for x in (s.u(162.0), s.u(175.5)):
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    ventanuco(d, s.u(148.5), 40)
    ocupa(s.u(148.5) - 14, 36, s.u(148.5) + 14, 66, "ventanuco")
    rep = sorted(s.repisas())
    for x0, x1, y in rep:
        apoyos = [x0 + 10, x1 - 11]
        for m in apoyos:
            mensula(d, m, y)
    (b0, b1, by), (a0, a1, ay) = rep
    espetera(d, b0 + 6, b1 - 6, by - 34, rng)
    cobres_colgados(d, a0, a1, ay, rng, [a0 + 10, a1 - 11])
    jarras(d, a0 + 10, a1 - 10, ay - 40, rng)
    ristras(d, s.u(177.5), s.u(181.0), 60, rng)
    medios_pilares(s, img, izq=(0, s.v(101)), der=(0, s.v(101)))
    return s, acabado(s, img)


# ------------------------------------------------------------------------------------------------ tanda 3
def grada(s, img, x0, x1, top, rng):
    """grada de madera: la repisa del juego es su asiento. Detras, el respaldo (tabla con canto claro); debajo, el
    frente en escalones (huella clara, tabica oscura) que baja hasta el suelo, y los pies a los lados"""
    ocupa(x0, top - 22, x1, s.h, "grada")
    d = ImageDraw.Draw(img)
    # respaldo: por encima del asiento, contra el muro
    d.rectangle((x0 + 2, top - 20, x1 - 2, top - 1), fill=PINO[0], outline=CONTORNO)
    d.line((x0 + 3, top - 19, x1 - 3, top - 19), fill=PINO[3])                  # canto del respaldo
    for x in range(x0 + 10, x1 - 6, 16):
        d.line((x, top - 17, x, top - 2), fill=NOGAL[2])
    # frente en escalones: cada uno huella clara arriba y tabica, y algo mas estrecho que el de encima
    y, k = top + 6, 0
    while y < s.h - 4:
        a, b = x0 + 2 + 3 * k, x1 - 2 - 3 * k
        alto = min(12, s.h - 1 - y)
        d.rectangle((a, y, b, y + alto), fill=PINO[0] if k % 2 else NOGAL[3], outline=CONTORNO)
        d.line((a + 1, y + 1, b - 1, y + 1), fill=PINO[3])                     # huella
        y, k = y + alto, k + 1
    d.line((x0 + 1, top + 6, x1 - 1, top + 6), fill=PINO[3])                    # canto del asiento
    for x in (x0 + 1, x1 - 5):                                                  # pies
        d.rectangle((x, top + 6, x + 4, s.h - 1), fill=PINO[1], outline=CONTORNO)
        d.line((x + 1, top + 7, x + 1, s.h - 2), fill=PINO[2])


def catedra(s, img, x0, x1, top):
    """catedra del maestro: el estrado (repisa del juego) sobre un frente tallado y, encima, un dosel de pano rojo"""
    ocupa(x0, 40, x1, s.h, "catedra")
    d = ImageDraw.Draw(img)
    d.rectangle((x0, top + 6, x1, s.h - 1), fill=NOGAL[3], outline=CONTORNO)
    for k, px in enumerate(range(x0 + 8, x1 - 30, 36)):
        caja(d, (px, top + 18, px + 28, s.h - 14), NOGAL[1], PINO[1])
        d.arc((px + 4, top + 22, px + 24, top + 42), 180, 360, fill=NOGAL[3])
    cx = (x0 + x1) // 2
    # respaldo alto y dosel con flecos: nada plano por arriba que parezca una repisa
    d.rectangle((cx - 26, top - 70, cx + 26, top - 2), fill=NOGAL[1], outline=CONTORNO)
    d.rectangle((cx - 20, top - 64, cx + 20, top - 8), fill=(70, 34, 34), outline=NOGAL[0])
    d.polygon([(cx - 40, top - 92), (cx + 40, top - 92), (cx + 34, top - 74), (cx - 34, top - 74)], fill=(84, 36, 36),
              outline=CONTORNO)
    for x in range(cx - 36, cx + 36, 6):
        d.polygon([(x, top - 75), (x + 6, top - 75), (x + 3, top - 69)], fill=(110, 86, 48))
    d.polygon([(cx - 10, top - 92), (cx, top - 104), (cx + 10, top - 92)], fill=NOGAL[2], outline=CONTORNO)


def g3_columna(n, h):
    """columna de primer plano de fondo_frontal (otro trabajo) para una sala con frente: se genera aparte y se copia"""
    import tempfile
    ff = _ff()
    viejo = ff.GAME
    with tempfile.TemporaryDirectory() as t:
        ff.GAME = Path(t)
        try:
            ff.columna(n, h)
            Image.open(Path(t) / f"frente_{n}_v2.webp").save(GAME / f"frente_{n}_p1.webp", lossless=True, method=6)
        finally:
            ff.GAME = viejo


def a2():
    """aula magna: gradas de madera a los lados (sus asientos son las repisas del juego) y la catedra del maestro en
    el centro, con dosel; ventanales altos apagados de noche entre pilastras; pizarras y pupitres son del juego"""
    ff = _ff()
    s = Sala("A2-A3")
    rng = random.Random(23)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    centro = s.w // 2 // 16 * 16
    pil = [centro - 128 - 256, centro - 128, centro + 128, centro + 128 + 256]
    for i, (a, b) in enumerate(zip([0] + pil, pil + [s.w])):
        if a < centro < b:
            continue
        vidriera_noche(s, img, ff, (a + b) // 2, 22, 108, i)
    for x in pil:
        pilar(s, img, x)
    rep = sorted(s.repisas(), key=lambda r: r[0])
    alta = min(rep, key=lambda r: r[2])
    for x0, x1, y in rep:
        if (x0, x1, y) == alta:
            catedra(s, img, x0, x1, y)
        else:
            grada(s, img, x0, x1, y, rng)
    medios_pilares(s, img, izq=(0, None), der=(0, s.v(44)))
    g3_columna("a2_a3", s.h)
    return s, acabado(s, img)


def circulo_runico(d, cx, cy, r):
    ocupa(cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4, "circulo")
    for rr, c in ((r, (104, 92, 84)), (r - 4, (44, 36, 34)), (r - 14, (104, 92, 84))):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=c)
    sig = list(GLIFOS)
    for k in range(8):
        a = 2 * math.pi * k / 8
        glifo(d, round(cx + (r - 9) * math.cos(a)) - 4, round(cy + (r - 9) * math.sin(a)) - 4, sig[k % len(sig)])
    pts = [(cx + (r - 14) * math.cos(2 * math.pi * k / 5 - math.pi / 2),
            cy + (r - 14) * math.sin(2 * math.pi * k / 5 - math.pi / 2)) for k in range(5)]
    for k in range(5):
        d.line((pts[k], pts[(k + 2) % 5]), fill=(96, 84, 76))


def losa_runas(d, x0, y0, w, h, rng):
    """lapida de piedra empotrada con runas talladas en filas"""
    ocupa(x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2, "losa")
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(70, 62, 60), outline=CONTORNO)
    d.line((x0 + 1, y0 + 1, x0 + w - 1, y0 + 1), fill=(104, 92, 84))
    sig = list(GLIFOS)
    for y in range(y0 + 6, y0 + h - 10, 13):
        for x in range(x0 + 5, x0 + w - 10, 12):
            glifo(d, x, y, rng.choice(sig))


def a4():
    """aula de runas, de mamposteria: circulo runico tallado en el muro y dos losas de runas; la escala de repisas de
    la izquierda (bajada desde el aula magna) sobre mensulas de piedra"""
    s = Sala("A4")
    rng = random.Random(4)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    d = ImageDraw.Draw(img)
    circulo_runico(d, s.u(53.5), 70, 40)
    losa_runas(d, s.u(43.6), 80, 56, 84, rng)
    losa_runas(d, s.u(56.2), 30, 50, 78, rng)
    for x0, x1, y in s.repisas():
        if y > 4:
            for m in (x0 + 10, x1 - 11):
                mensula(d, m, y)
    medios_pilares(s, img, izq=(0, None), der=(0, s.v(65)))
    return s, acabado(s, img)


def diana(d, cx, cy, r):
    ocupa(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 8, "diana")
    d.line((cx, cy - r - 3, cx, cy - r), fill=(40, 36, 40))
    for k, c in enumerate(((150, 130, 88), (110, 52, 40), (150, 130, 88), (110, 52, 40), (170, 150, 104))):
        rr = r - k * r // 5
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=c, outline=CONTORNO if k == 0 else None)
    for a in (0.4, 2.1, 4.0):                     # quemaduras de hechizos fallidos alrededor
        x, y = cx + (r + 8) * math.cos(a), cy + (r + 8) * math.sin(a)
        d.ellipse((x - 5, y - 4, x + 5, y + 4), fill=(30, 24, 24))


def armero(d, x0, x1, suelo):
    """armero de baculos de practica, de madera, contra la pared"""
    ocupa(x0 - 2, suelo - 100, x1 + 2, suelo, "armero")
    for y in (suelo - 80, suelo - 30):
        d.rectangle((x0, y, x1, y + 5), fill=PINO[1], outline=CONTORNO)
    for k, x in enumerate(range(x0 + 6, x1 - 4, 10)):
        top = suelo - 96 + (k % 3) * 4
        d.line((x, top, x, suelo - 2), fill=PINO[2 if k % 2 else 3], width=2)
        d.ellipse((x - 3, top - 4, x + 3, top + 2), fill=(70, 60, 80) if k % 2 else (90, 70, 44), outline=CONTORNO)


def monigote(d, cx, suelo):
    """muneco de paja para practicar: poste, travesano y saco"""
    ocupa(cx - 22, suelo - 70, cx + 22, suelo, "monigote")
    d.rectangle((cx - 2, suelo - 64, cx + 2, suelo), fill=PINO[1], outline=CONTORNO)
    d.rectangle((cx - 20, suelo - 50, cx + 20, suelo - 46), fill=PINO[1], outline=CONTORNO)
    d.ellipse((cx - 12, suelo - 52, cx + 12, suelo - 20), fill=(150, 126, 76), outline=CONTORNO)
    d.ellipse((cx - 7, suelo - 66, cx + 7, suelo - 52), fill=(160, 136, 84), outline=CONTORNO)
    for y in (suelo - 44, suelo - 34):
        d.line((cx - 10, y, cx + 10, y), fill=(100, 80, 46))
    d.ellipse((cx - 4, suelo - 40, cx + 4, suelo - 32), fill=(30, 24, 24))           # quemadura


def a5():
    """sala de practicas: dianas con quemaduras de hechizos, armero de baculos, un muneco de paja; sillar con una
    pilastra; las repisas sobre mensulas de piedra"""
    s = Sala("A5")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    pilar(s, img, s.u(95.0))
    d = ImageDraw.Draw(img)
    diana(d, s.u(79.0), 96, 22)
    diana(d, s.u(99.5), 80, 26)
    armero(d, s.u(70.2), s.u(74.6), s.h - 12)
    monigote(d, s.u(84.2), s.h - 12)
    for x0, x1, y in s.repisas():
        for m in (x0 + 10, x1 - 11):
            mensula(d, m, y)
    medios_pilares(s, img, izq=(0, s.v(65)), der=(0, s.v(65)))
    return s, acabado(s, img)


ROPAS = [(52, 44, 82), (78, 36, 36), (40, 60, 50), (70, 58, 40), (50, 50, 56)]


def retrato(d, cx, top, w, h, k):
    """retrato de un maestro antiguo: marco dorado apagado, fondo oscuro, busto con capucha o barba y su placa"""
    x0, x1 = cx - w // 2, cx + w // 2
    ocupa(x0 - 3, top - 3, x1 + 3, top + h + 12, "retrato")
    d.rectangle((x0 - 3, top - 3, x1 + 3, top + h + 3), fill=(98, 78, 44), outline=CONTORNO)
    d.rectangle((x0, top, x1, top + h), fill=(30, 26, 28), outline=(70, 54, 32))
    ropa = ROPAS[k % len(ROPAS)]
    d.polygon([(cx - 16, top + h), (cx + 16, top + h), (cx + 10, top + h * 0.5), (cx - 10, top + h * 0.5)],
              fill=ropa, outline=CONTORNO)
    d.ellipse((cx - 7, top + h * 0.26, cx + 7, top + h * 0.5), fill=(120, 96, 78), outline=CONTORNO)
    if k % 2:
        d.polygon([(cx - 10, top + h * 0.44), (cx, top + h * 0.18), (cx + 10, top + h * 0.44)], outline=ropa,
                  fill=None)                                                    # capucha
        d.pieslice((cx - 11, top + h * 0.2, cx + 11, top + h * 0.56), 180, 360, fill=ropa)
    else:
        d.polygon([(cx - 5, top + h * 0.42), (cx + 5, top + h * 0.42), (cx, top + h * 0.62)], fill=(150, 146, 136))
    d.rectangle((cx - 10, top + h + 5, cx + 10, top + h + 10), fill=(98, 78, 44), outline=CONTORNO)


def a6():
    """galeria de maestros: retratos de los maestros antiguos en fila sobre un friso de madera; sillar; pocas cosas"""
    ff = _ff()
    s = Sala("A6")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    ocupa(16, s.h - 76, s.w - 16, s.h, "friso")
    ff.friso_madera(img, 16, s.w - 16, s.h)
    d = ImageDraw.Draw(img)
    for k, cx in enumerate(range(72, s.w - 40, 108)):
        retrato(d, cx, 44, 44, 64, k)
    medios_pilares(s, img, izq=(0, s.v(65)), der=(0, None))
    return s, acabado(s, img)


# ------------------------------------------------------------------------------------------------ tanda 4
def medios_auto(s, img):
    """medio pilar a cada lado, hasta el hueco de paso mas alto de ese lateral (del nivel)"""
    sol, m = s.solidos()
    lados = []
    for col in (m - 8, m + s.w + 8):
        aire = [y - m for y in range(m, m + s.h) if not sol[y, col]]
        if aire and min(aire) < 24:
            lados.append((None, None))            # hueco desde arriba: sin medio pilar
        else:
            lados.append((0, min(aire) - 2 if aire else None))
    medios_pilares(s, img, izq=lados[0], der=lados[1])


def tizne(img, x0, x1, top, bot, k=0.55):
    """hollin que sube de una boca de fuego: oscurece hacia arriba, mas en el centro"""
    a = np.asarray(img, dtype=np.float32).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    f = np.clip(1 - np.abs(xx - cx) / r, 0, 1) * np.clip((yy - top) / max(1, bot - top), 0, 1) * (yy <= bot)
    a[..., :3] *= (1 - k * f ** 0.7)[..., None]
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))


def pala_horno(d, x, y, largo=70):
    """pala de panadero colgada de un clavo, de canto: mango largo y pala ancha abajo"""
    ocupa(x - 9, y - 2, x + 9, y + largo + 2, "pala")
    d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=(40, 36, 40), outline=CONTORNO)
    d.rectangle((x - 1, y + 2, x + 1, y + largo - 22), fill=PINO[2], outline=CONTORNO)
    d.rounded_rectangle((x - 8, y + largo - 24, x + 8, y + largo), 3, fill=PINO[1], outline=CONTORNO)
    d.line((x - 6, y + largo - 21, x - 6, y + largo - 3), fill=PINO[3])


def panes(d, x0, x1, y, rng):
    for x in range(x0 + 6, x1 - 6, 11):
        if rng.random() < 0.8:
            d.ellipse((x - 5, y - 7, x + 5, y - 1), fill=(150, 104, 58), outline=CONTORNO)
            d.line((x - 2, y - 5, x + 2, y - 5), fill=(186, 140, 84))


def sacos(d, x0, suelo, n, rng):
    """sacos de harina amontonados contra la pared"""
    ocupa(x0 - 2, suelo - 30, x0 + n * 15 + 4, suelo, "sacos")
    for k in range(n):
        x = x0 + k * 15
        d.rounded_rectangle((x, suelo - 22, x + 18, suelo - 1), 5, fill=(140, 124, 96), outline=CONTORNO)
        d.line((x + 4, suelo - 22, x + 9, suelo - 27), fill=(110, 96, 72))
        d.line((x + 3, suelo - 15, x + 15, suelo - 15), fill=(118, 104, 80))
    for k in range(n - 1):
        x = x0 + 8 + k * 15
        d.rounded_rectangle((x, suelo - 38, x + 16, suelo - 20), 5, fill=(150, 134, 104), outline=CONTORNO)


def k3():
    """hornos: tras cada horno del juego, su boca de ladrillo en arco con el tiro tiznado hasta la cornisa; palas
    colgadas entre los dos, una balda con panes y sacos de harina contra la pared; la mesa del juego delante"""
    s = Sala("K3")
    rng = random.Random(3)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    for x in (238.0, 257.0):
        cx = s.u(x)
        tizne(img, cx - 34, cx + 34, 8, s.h - 60, 0.5)
        hornacina(s, img, cx - 40, cx + 40, 104, 0.3)
    d = ImageDraw.Draw(img)
    for k, x in enumerate(range(s.u(243.2), s.u(250.5), 22)):
        pala_horno(d, x, 46 + (k % 2) * 6)
    estanteria_pared(d, s.u(245.0), s.u(254.0), [s.h - 92], rng, panes)
    ocupa(s.u(245.0), s.h - 104, s.u(254.0), s.h - 82, "balda")
    sacos(d, s.u(231.5), s.h - 12, 3, rng)
    ristras(d, s.u(260.0), s.u(262.5), 34, rng)
    medios_auto(s, img)
    return s, acabado(s, img)


def jamones(d, x0, x1, y, rng):
    """viga de madera con jamones y embutidos colgados"""
    ocupa(x0 - 4, y - 2, x1 + 4, y + 40, "viga")
    caja(d, (x0, y, x1, y + 6), NOGAL[2], NOGAL[3])
    for x in range(x0 + 12, x1 - 10, 20):
        d.line((x, y + 6, x, y + 10), fill=(110, 96, 70))
        if rng.random() < 0.55:
            d.polygon([(x - 4, y + 10), (x + 4, y + 10), (x + 9, y + 30), (x + 3, y + 38), (x - 6, y + 32)],
                      fill=(122, 60, 46), outline=CONTORNO)
            d.line((x - 2, y + 14, x + 4, y + 32), fill=(156, 92, 70))
        else:
            for j in range(2):
                d.rounded_rectangle((x - 4 + j * 5, y + 10, x + j * 5, y + 30 - j * 4), 2, fill=(108, 46, 38),
                                    outline=CONTORNO)


def toneletes(d, x0, suelo, n):
    """barriles pequenos de pie contra la pared"""
    ocupa(x0 - 2, suelo - 26, x0 + n * 20 + 2, suelo, "barriles")
    for k in range(n):
        x = x0 + k * 20
        d.rounded_rectangle((x, suelo - 24, x + 18, suelo - 1), 4, fill=(96, 64, 40), outline=CONTORNO)
        for y in (suelo - 19, suelo - 6):
            d.line((x + 1, y, x + 17, y), fill=(50, 46, 48))
        d.line((x + 4, suelo - 22, x + 4, suelo - 3), fill=(124, 86, 56))


def k4():
    """despensa: ladrillo; viga alta con jamones y embutidos, estanteria de pared con tarros y quesos, ristras,
    barriles pequenos y sacos contra el muro; ventanuco de ventilacion; los armarios y cofres del juego delante"""
    s = Sala("K4")
    rng = random.Random(4)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    d = ImageDraw.Draw(img)
    jamones(d, s.u(274.5), s.u(291.5), 26, rng)
    estanteria_pared(d, s.u(276.5), s.u(282.0), [s.h - 92, s.h - 66], rng, tarros)
    ocupa(s.u(276.5), s.h - 106, s.u(282.0), s.h - 56, "estanteria")
    ristras(d, s.u(287.0), s.u(291.0), s.h - 100, rng)
    ventanuco(d, s.u(298.0), 30)
    toneletes(d, s.u(286.6), s.h - 12, 2)
    sacos(d, s.u(296.5), s.h - 12, 2, rng)
    medios_auto(s, img)
    return s, acabado(s, img)


def cano(d, cx, top, suelo):
    """fuente de pared sobre una pila: placa de piedra con mascaron, cano de bronce y el chorro que cae a la pila"""
    ocupa(cx - 16, top - 4, cx + 16, suelo, "cano")
    d.rectangle((cx - 14, top, cx + 14, top + 30), fill=(78, 68, 62), outline=CONTORNO)
    d.line((cx - 13, top + 1, cx + 13, top + 1), fill=(110, 96, 86))
    d.polygon([(cx - 14, top), (cx, top - 8), (cx + 14, top)], fill=(78, 68, 62), outline=CONTORNO)
    d.ellipse((cx - 8, top + 6, cx + 8, top + 24), fill=(96, 84, 76), outline=CONTORNO)        # mascaron
    d.point((cx - 3, top + 12), fill=CONTORNO)
    d.point((cx + 3, top + 12), fill=CONTORNO)
    d.rectangle((cx - 2, top + 18, cx + 2, top + 24), fill=(140, 104, 52), outline=CONTORNO)    # cano
    d.rectangle((cx - 1, top + 25, cx + 1, suelo - 30), fill=(112, 140, 156))                  # chorro
    d.line((cx, top + 25, cx, suelo - 30), fill=(170, 196, 208))


def humedad(img, x0, x1, top, bot):
    a = np.asarray(img, dtype=np.float32).copy()
    a[top:bot, x0:x1, :3] *= np.array([0.86, 0.9, 0.95])
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))


def toallero(d, x0, x1, y, rng):
    """barra de madera con panos de lino colgados"""
    ocupa(x0 - 2, y - 2, x1 + 2, y + 34, "toallero")
    d.rectangle((x0, y, x1, y + 3), fill=PINO[1], outline=CONTORNO)
    for x in range(x0 + 4, x1 - 14, 16):
        l = rng.randint(22, 30)
        d.rectangle((x, y + 3, x + 12, y + 3 + l), fill=(150, 146, 132), outline=CONTORNO)
        d.line((x + 2, y + 5, x + 2, y + 1 + l), fill=(176, 172, 158))
        d.line((x + 1, y + l - 1, x + 11, y + l - 1), fill=(110, 92, 70))


def n5():
    """lavatorio: sillar con pilastras; sobre cada pila del juego, un cano de agua con mascaron y la mancha de
    humedad; panos de lino colgados, un espejo de laton y un ventanuco alto"""
    s = Sala("N5")
    rng = random.Random(5)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    for x in (191.0, 200.0):
        cx = s.u(x)
        humedad(img, cx - 12, cx + 12, 60, s.h - 12)
    pilar(s, img, s.u(195.5))
    pilar(s, img, s.u(213.0))
    d = ImageDraw.Draw(img)
    for x in (191.0, 200.0):
        cano(d, s.u(x), 62, s.h - 12)
    toallero(d, s.u(203.5), s.u(208.5), s.h - 104, rng)
    cx = s.u(210.5)
    ocupa(cx - 12, 70, cx + 12, 104, "espejo")
    d.ellipse((cx - 11, 70, cx + 11, 102), fill=(150, 118, 62), outline=CONTORNO)
    d.ellipse((cx - 8, 73, cx + 8, 99), fill=(70, 74, 80))
    d.line((cx - 4, 78, cx - 6, 90), fill=(110, 116, 124))
    ventanuco(d, s.u(218.5), 32)
    medios_auto(s, img)
    return s, acabado(s, img)


def boveda(s, img, x0, x1, top):
    """arco rebajado de un tunel: la rosca de dovelas sobre el muro, la pared de dentro algo mas honda"""
    d = ImageDraw.Draw(img)
    r = (x1 - x0) // 2
    ocupa(x0 - 8, top - 8, x1 + 8, top + r // 2 + 8, "boveda")
    for k in range(13):
        a0, a1 = math.pi + k * math.pi / 13, math.pi + (k + 1) * math.pi / 13
        cx, cy = (x0 + x1) / 2, top + r * 0.55
        pts = [(cx + (r + 8) * math.cos(a0), cy + (r * 0.55 + 8) * math.sin(a0)),
               (cx + (r + 8) * math.cos(a1), cy + (r * 0.55 + 8) * math.sin(a1)),
               (cx + r * math.cos(a1), cy + r * 0.55 * math.sin(a1)),
               (cx + r * math.cos(a0), cy + r * 0.55 * math.sin(a0))]
        d.polygon(pts, fill=(74, 64, 58) if k % 2 else (64, 54, 50), outline=CONTORNO)


def rueda(d, cx, cy, r):
    """rueda de carro apoyada en la pared"""
    ocupa(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2, "rueda")
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=CONTORNO, width=4)
    d.ellipse((cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1), outline=PINO[2], width=2)
    for k in range(8):
        a = k * math.pi / 4
        d.line((cx, cy, cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)), fill=PINO[1], width=2)
    d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(50, 46, 48), outline=CONTORNO)


def s2():
    """tunel de carros: mamposteria con arcos rebajados de dovelas a lo largo, ruedas de carro apoyadas, argollas
    de atar mulas y un yugo colgado; los toneles del juego se apilan contra el arco de la derecha"""
    s = Sala("S2")
    rng = random.Random(12)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    for x0, x1 in ((s.u(310.5), s.u(321.5)), (s.u(323.0), s.u(334.0))):
        boveda(s, img, x0, x1, 18)
    d = ImageDraw.Draw(img)
    rueda(d, s.u(316.5), s.h - 12 - 26, 26)
    rueda(d, s.u(319.3), s.h - 12 - 22, 22)
    for x in (s.u(322.3), s.u(326.0)):
        argolla(d, x, s.h - 96, 12)
    # yugo de madera colgado de dos clavos
    yx, yy = s.u(324.2), s.h - 140
    ocupa(yx - 30, yy - 4, yx + 30, yy + 16, "yugo")
    for x in (yx - 20, yx + 20):
        d.rectangle((x - 1, yy - 3, x + 1, yy - 1), fill=(40, 36, 40))
    d.arc((yx - 28, yy - 6, yx - 2, yy + 18), 0, 180, fill=PINO[2], width=3)
    d.arc((yx + 2, yy - 6, yx + 28, yy + 18), 0, 180, fill=PINO[2], width=3)
    d.rectangle((yx - 30, yy - 1, yx + 30, yy + 3), fill=PINO[1], outline=CONTORNO)
    medios_auto(s, img)
    return s, acabado(s, img)


# ------------------------------------------------------------------------------------------------ tanda 5
def puerta_celda(d, cx, suelo, n, ancho=30, alto=58):
    """puerta de dormitorio de novicio, cerrada: hoja de tablas de madera oscura metida en un derrame hondo y en
    sombra, dos bisagras, tirador de anilla y el numero tallado en el dintel. Sobria, sin reja ni cerrojo, y sin
    luz, para que no se lea como un paso"""
    x0, x1, top = cx - ancho // 2, cx + ancho // 2, suelo - alto
    ocupa(x0 - 8, top - 14, x1 + 8, suelo, "puerta")
    d.rectangle((x0 - 7, top - 7, x1 + 7, suelo - 1), fill=(24, 19, 20), outline=CONTORNO)       # derrame hondo
    d.rectangle((x0 - 3, top - 3, x1 + 3, suelo - 1), fill=(14, 11, 12))                         # sombra del hueco
    for k in range(3):                                                                            # dintel
        d.line((x0 - 6 + k, top - 6 + k, x1 + 6 - k, top - 6 + k), fill=(40, 33, 33))
    d.rectangle((x0, top + 2, x1, suelo - 1), fill=NOGAL[2], outline=CONTORNO)                    # hoja, metida
    for x in range(x0 + 6, x1 - 2, 6):
        d.line((x, top + 3, x, suelo - 2), fill=NOGAL[0])
    d.line((x0 + 1, top + 3, x0 + 1, suelo - 2), fill=(12, 9, 10))                               # sombra del derrame
    d.line((x0 + 2, top + 3, x1 - 1, top + 3), fill=(12, 9, 10))
    d.line((x0 + 2, top + 24, x1 - 2, top + 30), fill=NOGAL[1])                                  # travesano en Z
    for y in (top + 10, suelo - 12):                                                              # bisagras
        d.rectangle((x0 + 1, y, x0 + 10, y + 2), fill=(48, 46, 50))
    d.ellipse((x1 - 8, top + alto // 2, x1 - 3, top + alto // 2 + 5), outline=(70, 66, 62))       # anilla
    d.rectangle((cx - 8, top - 15, cx + 8, top - 8), fill=(58, 50, 46), outline=CONTORNO)        # numero
    for k in range(n):
        d.line((cx - 5 + k * 3, top - 13, cx - 5 + k * 3, top - 10), fill=(96, 84, 76))


def libres(s, ancho, evita):
    """centros (u) cada ancho px por la sala sin caer delante de los muebles del juego (evita: [(x tile, medio)])"""
    out, x = [], 40
    while x < s.w - 40:
        if all(abs(x - s.u(t)) > m * 16 + ancho / 2 + 6 for t, m in evita):
            out.append(x)
            x += ancho + 40
        else:
            x += 8
    return out


def n2():
    """corredor de celdas: sillar con puertas de celda cerradas a lo largo, numeradas, entre pilastras; las
    estanterias y el candelabro del juego quedan en los tramos sin puerta"""
    s = Sala("N2")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    evita = [(100, 1.9), (126, 1.9), (116, 1.2)]
    puertas = libres(s, 30, evita)
    pil = [(a + b) // 2 for a, b in zip(puertas, puertas[1:]) if b - a > 80]
    for x in pil:
        if all(abs(x - s.u(t)) > m * 16 + 14 for t, m in evita):
            pilar(s, img, x)
    d = ImageDraw.Draw(img)
    for k, x in enumerate(puertas):
        puerta_celda(d, x, s.h - 12, k % 4 + 1)
    medios_auto(s, img)
    return s, acabado(s, img)


def n3():
    """galeria de los ventanales: ventanales altos de noche entre pilastras, a lo largo; los candelabros del juego
    van en los machones de pared entre ventanales"""
    ff = _ff()
    s = Sala("N3")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    evita = [(147, 1.2), (170, 1.2), (179, 1.2)]
    vent = [x for x in libres(s, 80, evita)]
    for i, x in enumerate(vent):
        vidriera_noche(s, img, ff, x, 34, s.h - 70, 30 + i)
    for a, b in zip(vent, vent[1:]):
        pilar(s, img, (a + b) // 2)
    medios_auto(s, img)
    return s, acabado(s, img)


def n4():
    """dormitorio comun, bajo de techo: viga a lo largo, perchas con las capas de los novicios entre las literas del
    juego, un ventanuco y el escudo de la Escuela pintado"""
    ff = _ff()
    s = Sala("N4")
    rng = random.Random(14)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    d = ImageDraw.Draw(img)
    ocupa(0, 12, s.w, 22, "viga")
    caja(d, (0, 12, s.w, 20), NOGAL[2], NOGAL[3])
    for x in range(24, s.w, 96):
        d.polygon([(x - 6, 20), (x + 6, 20), (x, 30)], fill=NOGAL[2], outline=CONTORNO)
    perchero(d, s.u(193.2), s.u(197.4), s.h - 100)
    perchero(d, s.u(212.2), s.u(216.4), s.h - 100)
    ventanuco(d, s.u(219.5), 40)
    cx = s.u(205.0)
    ocupa(cx - 18, 36, cx + 18, 78, "escudo")
    ff.escudo(d, cx, 38, 30, 36)
    medios_auto(s, img)
    return s, acabado(s, img)


def g1():
    """galeria alta: arqueria ciega de piedra a lo largo (arcos poco hondos sobre columnillas), estandartes de la
    Escuela; el tapiz y el candelabro del juego quedan delante de un pano liso"""
    ff = _ff()
    s = Sala("G1")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    evita = [(122, 1.6), (125, 1.0), (138, 1.0)]
    arcos = libres(s, 48, evita)
    for x in arcos:
        hornacina(s, img, x - 22, x + 22, s.h - 64, 0.78, suelo=s.h - 14)     # arco ciego, poco hondo: no es un paso
    d = ImageDraw.Draw(img)
    for a, b in zip(arcos, arcos[1:]):
        if b - a < 120:
            ocupa((a + b) // 2 - 12, 30, (a + b) // 2 + 12, 118, "estandarte")
            ff.estandarte(img, (a + b) // 2, 32, 84, 22)
    medios_auto(s, img)
    return s, acabado(s, img)


def g2():
    """antesala: el altar del juego en el centro, bajo un arco de honor de dovelas con el escudo de la Escuela en la
    clave; tapices a los lados entre pilastras"""
    ff = _ff()
    s = Sala("G2")
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    cx = s.u(130.0)
    hornacina(s, img, cx - 50, cx + 50, s.h - 30, 0.6)
    for x in (cx - 84, cx + 84):
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    ocupa(cx - 18, 18, cx + 18, 60, "escudo")
    ff.escudo(d, cx, 20, 30, 36)
    for tx, dib in ((s.u(113.5), "leon"), (s.u(118.5), "rombos")):
        ocupa(tx - 22, 36, tx + 22, 130, "tapiz")
        ff.tapiz(img, tx, 40, 36, 86, dib)
    medios_auto(s, img)
    return s, acabado(s, img)


# ------------------------------------------------------------------------------------------------ exteriores
NIEVE = [(150, 156, 172), (186, 192, 206), (214, 218, 228)]
FRIO = 0.9          # la piedra del nivel bajo la luna: algo mas fria


TOPE = 140          # alto del cielo sobre el muro de frente, en px nativos: arriba se ve el panorama del patio


def albardilla(s, img, y0=TOPE, alto=10):
    """remate del muro de frente: albardilla de piedra con la nieve encima, que cae en goterones irregulares"""
    d = ImageDraw.Draw(img)
    d.rectangle((0, y0, s.w, y0 + alto), fill=(66, 62, 70), outline=CONTORNO)
    d.line((0, y0 + alto - 1, s.w, y0 + alto - 1), fill=(96, 94, 104))
    rng = random.Random(s.x0)
    x = 0
    while x < s.w:
        l = rng.randint(6, 20)
        cae = rng.randint(0, 4)
        sube = rng.randint(1, 4)
        d.rectangle((x, y0 - sube, x + l, y0 + 3 + cae), fill=NIEVE[1])
        d.line((x, y0 - sube, x + l, y0 - sube), fill=NIEVE[2])
        x += l
    d.line((0, y0 + 4, s.w, y0 + 4), fill=NIEVE[0])


def al_aire(img, y0=TOPE):
    """por encima del remate, transparente: se ve el cielo del patio (su panorama, con su parallax)"""
    a = np.asarray(img.convert("RGBA")).copy()
    nieve = np.all(np.abs(a[:y0, :, :3].astype(int) - np.array(NIEVE[1])) < 3, axis=2) | \
        np.all(np.abs(a[:y0, :, :3].astype(int) - np.array(NIEVE[2])) < 3, axis=2)
    a[:y0, :, 3] = np.where(nieve, 255, 0)
    return Image.fromarray(a)


def nieve_suelo(s, img):
    """nieve amontonada al pie del muro, sobre el zocalo"""
    d = ImageDraw.Draw(img)
    rng = random.Random(s.x0 + 1)
    y = s.h - 12
    for x in range(0, s.w, 3):
        h = 2 + int(2 * math.sin(x / 23.0) + rng.random() * 2)
        d.line((x, y - h, x + 2, y - h), fill=NIEVE[2])
        d.rectangle((x, y - h + 1, x + 2, y), fill=NIEVE[1])


def arbol_espaldera(d, cx, suelo, alto, rng, ancho=70):
    """frutal pelado arrimado al muro: tronco torcido que se abre en ramas y ramillas, nieve en las de arriba"""
    ocupa(cx - ancho // 2 - 4, suelo - alto - 6, cx + ancho // 2 + 4, suelo, "arbol")
    tronco = (88, 78, 82)

    def rama(x, y, ang, largo, grueso, nivel):
        x1, y1 = x + largo * math.cos(ang), y - largo * math.sin(ang)
        d.line((x, y, x1, y1), fill=tronco, width=grueso)
        if grueso >= 3:
            d.line((x - 1, y, x1 - 1, y1), fill=(108, 98, 102))
        if nivel >= 3 and math.sin(ang) > 0.3:
            d.line((x1 - 2, y1 - 1, x1 + 2, y1 - 1), fill=NIEVE[0])
        if nivel < 4 and largo > 6:
            for da in (-0.45 - rng.random() * 0.3, 0.35 + rng.random() * 0.3):
                rama(x1, y1, ang + da, largo * (0.62 + rng.random() * 0.15), max(1, grueso - 1), nivel + 1)

    t = alto * 0.38
    d.line((cx, suelo, cx + rng.randint(-4, 4), suelo - t), fill=tronco, width=7)
    d.line((cx - 2, suelo, cx - 2, suelo - t), fill=(108, 98, 102))
    rama(cx, suelo - t, math.pi / 2 + rng.uniform(-0.15, 0.15), alto * 0.28, 5, 1)
    d.line((cx - 3, suelo - 1, cx + 3, suelo - 1), fill=NIEVE[1])


def cobertizo(s, img, x0, x1, techo):
    """cobertizo de madera contra el muro: su tejadillo es la repisa del juego (techo = cara de arriba), con la
    nieve encima; puerta de tablas y herramientas colgadas"""
    ocupa(x0 - 6, techo - 8, x1 + 6, s.h, "cobertizo")
    d = ImageDraw.Draw(img)
    suelo = s.h - 12
    d.rectangle((x0 + 4, techo + 6, x1 - 4, suelo), fill=(58, 50, 50), outline=CONTORNO)
    for x in range(x0 + 10, x1 - 6, 7):
        d.line((x, techo + 7, x, suelo - 1), fill=(46, 40, 42))
    for x in (x0 + 4, x1 - 8):
        d.rectangle((x, techo + 6, x + 4, suelo), fill=(76, 66, 62), outline=CONTORNO)
    cx = (x0 + x1) // 2
    d.rectangle((cx - 14, techo + 30, cx + 14, suelo), fill=(70, 60, 58), outline=CONTORNO)        # puerta
    for y in (techo + 38, suelo - 12):
        d.line((cx - 13, y, cx + 13, y), fill=(44, 42, 46))
    d.line((cx - 13, techo + 38, cx + 13, suelo - 12), fill=(44, 42, 46))
    d.polygon([(x0 - 4, techo + 8), (x1 + 4, techo + 8), (x1 - 2, techo + 2), (x0 + 2, techo + 2)],
              fill=(52, 46, 50), outline=CONTORNO)                                          # alero bajo la repisa
    # herramientas al lado: horca y azada apoyadas
    for k, hx in enumerate((x1 + 8, x1 + 14)):
        d.line((hx, suelo - 1, hx - 3, suelo - 46), fill=(96, 80, 62), width=2)
        if k == 0:
            for t in (-3, 0, 3):
                d.line((hx - 3 + t, suelo - 46, hx - 3 + t, suelo - 54), fill=(80, 80, 88))
        else:
            d.rectangle((hx - 7, suelo - 50, hx, suelo - 46), fill=(80, 80, 88), outline=CONTORNO)
    ocupa(x1, suelo - 56, x1 + 18, suelo, "herramientas")


def espaldera(s, img, x0, x1, top):
    """espaldera de listones: el travesano de arriba es la repisa del juego; postes al suelo y rombos de liston"""
    ocupa(x0 - 2, top, x1 + 2, s.h, "espaldera")
    d = ImageDraw.Draw(img)
    suelo = s.h - 12
    c = (84, 72, 64)
    for x in (x0 + 2, x1 - 5):
        d.rectangle((x, top + 4, x + 3, suelo), fill=c, outline=CONTORNO)
    for x in range(x0 - 20, x1 + 20, 12):
        d.line((max(x0 + 5, x), top + 6 + max(0, x0 + 5 - x), min(x1 - 5, x + (suelo - top - 6)),
                top + 6 + min(suelo - top - 6, x1 - 5 - x)), fill=(70, 60, 54))
        d.line((min(x1 - 5, x + 12), top + 6 + max(0, x + 12 - (x1 - 5)), max(x0 + 5, x + 12 - (suelo - top - 6)),
                top + 6 + min(suelo - top - 6, x + 12 - x0 - 5)), fill=(70, 60, 54))
    # rama seca enredada
    d.line((x0 + 8, suelo - 4, x0 + 20, top + 14), fill=(60, 50, 44))
    d.line((x0 + 20, top + 14, x1 - 10, top + 10), fill=(60, 50, 44))


def cestos(d, x0, suelo, n, rng):
    ocupa(x0 - 2, suelo - 30, x0 + n * 20 + 2, suelo, "cestos")
    for k in range(n):
        x = x0 + k * 20 - (6 if k == n - 1 and n > 2 else 0)
        y = suelo - (16 if k == n - 1 and n > 2 else 0)
        d.polygon([(x, y - 16), (x + 18, y - 16), (x + 15, y - 1), (x + 3, y - 1)], fill=(110, 92, 64), outline=CONTORNO)
        for yy in range(y - 13, y - 2, 3):
            d.line((x + 2, yy, x + 16, yy), fill=(86, 70, 48))
        d.line((x, y - 16, x + 18, y - 16), fill=NIEVE[1])
    return d


def hiedra_seca(d, x0, y0, x1, y1, rng):
    """hiedra seca de invierno: tallos que trepan y se ramifican pegados al muro, con hojas secas sueltas"""
    ocupa(x0, y0, x1, y1, "hiedra")
    tallo, hoja = (64, 54, 50), [(96, 76, 58), (84, 66, 52), (110, 90, 66)]
    for k in range(5):
        x, y = rng.randint(x0, x1), y1
        while y > y0 + rng.randint(0, 20):
            nx, ny = x + rng.randint(-4, 4), y - rng.randint(4, 8)
            nx = min(max(nx, x0), x1)
            d.line((x, y, nx, ny), fill=tallo)
            if rng.random() < 0.5:
                hx = nx + rng.choice((-3, 1))
                d.rectangle((hx, ny, hx + 1, ny + 1), fill=rng.choice(hoja))
            if rng.random() < 0.2:
                d.line((nx, ny, nx + rng.choice((-8, 8)), ny - 4), fill=tallo)
            x, y = nx, ny


def contrafuerte(s, img, cx, alto, ancho=22):
    """contrafuerte de piedra contra el muro, con su remate en talud nevado"""
    top = s.h - alto
    ocupa(cx - ancho // 2 - 2, top - 10, cx + ancho // 2 + 8, s.h, "contrafuerte")
    x0, x1 = cx - ancho // 2, cx + ancho // 2
    img.paste(oscurece(img, mascara(s, lambda d: d.rectangle((x1 + 1, top, x1 + 7, s.h), fill=255)), 0.6))
    pega_piedra(s, img, mascara(s, lambda d: (d.rectangle((x0, top, x1, s.h), fill=255),
                                            d.polygon([(x0, top), (x1, top), (x0, top - 10)], fill=255))), 0.85, 0.15, FRIO)
    d = ImageDraw.Draw(img)
    d.line((x0, top - 10, x0, s.h), fill=CONTORNO)
    d.line((x1, top, x1, s.h), fill=CONTORNO)
    d.line((x0, top - 10, x1, top), fill=CONTORNO)
    d.line((x0 + 1, top - 11, x1, top - 2), fill=NIEVE[1])
    d.line((x0 + 1, top - 9, x0 + 1, s.h), fill=PIEDRA_LUZ)


def regadera(d, cx, y):
    """regadera de cinc sobre el alfeizar (y = alfeizar)"""
    d.rectangle((cx - 7, y - 12, cx + 5, y - 1), fill=(104, 108, 118), outline=CONTORNO)
    d.line((cx - 6, y - 11, cx - 6, y - 2), fill=(140, 144, 152))
    d.line((cx + 5, y - 8, cx + 12, y - 15), fill=(104, 108, 118), width=2)
    d.rectangle((cx + 11, y - 17, cx + 14, y - 14), fill=(104, 108, 118), outline=CONTORNO)
    d.arc((cx - 6, y - 19, cx + 4, y - 9), 180, 360, fill=(90, 94, 104), width=2)


def saledizo(img, x0, x1, y):
    """palomar en saledizo bajo la tabla alta del huerto (y = cara de arriba de la tabla): caja de tablas con las
    troneras, sobre dos tornapuntas que arrancan del muro por debajo de la albardilla. Se pinta despues de dejar el
    cielo transparente: sobresale del muro"""
    d = ImageDraw.Draw(img)
    a, b = x0 + 6, x1 - 6
    d.rectangle((a, y + 5, b, TOPE + 4), fill=(74, 64, 62, 255), outline=CONTORNO + (255,))
    for xx in range(a + 6, b - 3, 7):
        d.line((xx, y + 6, xx, TOPE + 3), fill=(60, 52, 52, 255))
    for k, xx in enumerate(range(a + 12, b - 8, 22)):                         # troneras con su posadero
        d.pieslice((xx - 5, y + 9, xx + 5, y + 19), 180, 360, fill=(16, 14, 18, 255))
        d.rectangle((xx - 5, y + 14, xx + 5, y + 18), fill=(16, 14, 18, 255))
        d.line((xx - 7, y + 19, xx + 7, y + 19), fill=(104, 92, 84, 255))
    for xx in (a + 4, b - 4):                                                  # tornapuntas hasta el muro
        d.line((xx, TOPE + 4, xx + (8 if xx < (a + b) // 2 else -8), TOPE + 34), fill=(84, 72, 66, 255), width=3)
        d.line((xx, TOPE + 4, xx + (8 if xx < (a + b) // 2 else -8), TOPE + 34), fill=CONTORNO + (255,))
        d.rectangle((xx - 2 + (8 if xx < (a + b) // 2 else -8), TOPE + 32, xx + 2 + (8 if xx < (a + b) // 2 else -8),
                     TOPE + 36), fill=(46, 42, 46, 255))
    d.line((a, TOPE + 5, b, TOPE + 5), fill=NIEVE[1] + (255,))


def t1():
    """huerto: muro de frente de la piedra del nivel, frio de luna, con su albardilla nevada; frutales pelados
    contra el muro, cobertizo (su tejadillo es la repisa alta), espaldera de listones (la repisa baja), cestos y
    nieve al pie; un contrafuerte, hiedra seca, una hornacina con la regadera y un arco cegado rompen el muro; la
    tabla alta (de la zona secreta) es el techo de un palomar en saledizo; la boca del tunel del juego queda delante
    de un tramo liso y en sombra"""
    s = Sala("T1")
    rng = random.Random(31)
    img = piedra(s, 0.62, 0.15, FRIO)
    zocalo(s, img)
    rep = s.repisas()
    alta = [r for r in rep if r[0] == s.u(324) and r[2] == s.v(100)][0]   # tejadillo del cobertizo
    baja = [r for r in rep if r[0] == s.u(312) and r[2] == s.v(103)][0]   # travesano de la espaldera
    palomar = [r for r in rep if r[2] < TOPE]                               # la tabla alta, sobre la albardilla
    bx = s.u(350.5)
    # arco cegado de una puerta antigua, entre el cobertizo y el contrafuerte
    ax = s.u(334.0)
    hornacina(s, img, ax - 26, ax + 26, 120, 0.82, suelo=s.h - 12)
    # la boca del tunel: tramo de muro en sombra detras de ella, para que su luz se lea
    img.paste(oscurece(img, mascara(s, lambda dd: dd.rectangle((bx - 130, 40, s.w, s.h), fill=255)), 0.8))
    contrafuerte(s, img, s.u(329.6), 150)
    d = ImageDraw.Draw(img)
    hiedra_seca(d, s.u(325.0), TOPE + 20, s.u(331.0), alta[2] - 10, rng)
    hiedra_seca(d, s.u(312.5), TOPE + 30, s.u(317.5), baja[2] - 50, rng)
    hornacina(s, img, s.u(315.0) - 16, s.u(315.0) + 16, 40, 0.4, suelo=TOPE + 110)
    d = ImageDraw.Draw(img)
    d.rectangle((s.u(315.0) - 19, TOPE + 110, s.u(315.0) + 19, TOPE + 114), fill=(80, 74, 82), outline=CONTORNO)
    regadera(d, s.u(315.0), TOPE + 110)
    for x, alto in ((s.u(309.5), 205), (s.u(322.0), 215), (s.u(338.5), 200)):
        arbol_espaldera(d, x, s.h - 12, alto, rng)
    cobertizo(s, img, alta[0], alta[1], alta[2])
    espaldera(s, img, baja[0], baja[1], baja[2])
    d = ImageDraw.Draw(img)
    cestos(d, s.u(337.4), s.h - 12, 3, rng)
    nieve_suelo(s, img)
    medios_auto(s, img)
    albardilla(s, img)
    img = al_aire(acabado(s, img))
    for x0, x1, y in palomar:
        ocupa(x0, y, x1, TOPE + 40, "palomar")
        saledizo(img, x0, x1, y)
    return s, img


def jardin_oscuro(s, img, m):
    """lo que se ve por los arcos: el jardin del claustro de noche, la panda de enfrente y la nieve en el suelo"""
    fondo = piedra(s, 0.3, 0.3, FRIO * 1.4, (20, 40))
    d = ImageDraw.Draw(fondo)
    for x in range(-20, s.w, 46):                    # arcos de la panda de enfrente, apagados
        d.rectangle((x + 4, 230, x + 40, s.h - 40), fill=(22, 22, 30))
        d.pieslice((x + 4, 212, x + 40, 248), 180, 360, fill=(22, 22, 30))
    d.rectangle((0, s.h - 44, s.w, s.h), fill=(64, 68, 82))                   # nieve del jardin
    rng = random.Random(7)
    for x in range(30, s.w, 90):                     # arbolillos pelados del jardin, a contraluz
        t = s.h - 44
        d.line((x, t, x, t - 50), fill=(26, 24, 30), width=2)
        for k in range(5):
            y = t - 20 - k * 7
            d.line((x, y, x + rng.randint(-16, 16), y - rng.randint(8, 16)), fill=(26, 24, 30))
    img.paste(fondo, (0, 0), m)


def t2():
    """claustro: arqueria de frente sobre columnas, con el jardin oscuro detras de los arcos y la nieve; encima, el
    muro del piso alto con su albardilla nevada. El tramo del altar es un arco cerrado; la repisa baja es un poyo
    de piedra y la alta un balconcillo sobre mensulas. A la derecha el claustro acaba en un machon que da paso al
    patio, sin arcos que se corten"""
    s = Sala("T2")
    img = piedra(s, 0.62, 0.15, FRIO)
    rep = s.repisas()
    alta = [r for r in rep if r[0] == s.u(374)][0]
    baja = [r for r in rep if r[0] == s.u(362)][0]
    altar = s.u(386.5)
    paso = 64
    centros = [c for c in range(altar - paso * 8, s.w, paso) if 32 <= c <= s.w - 72]
    top, arr = 196, s.h - 12                              # arranque de los arcos y suelo
    huecos = [c for c in centros if abs(c - altar) > 4]
    m = mascara(s, lambda dd: [(dd.rectangle((c - 24, top, c + 24, arr), fill=255),
                                dd.pieslice((c - 24, top - 24, c + 24, top + 24), 180, 360, fill=255)) for c in huecos])
    jardin_oscuro(s, img, m)
    d = ImageDraw.Draw(img)
    for c in centros:                                     # rosca de cada arco y su nieve en la clave
        d.arc((c - 29, top - 29, c + 29, top + 29), 180, 360, fill=CONTORNO, width=5)
        d.arc((c - 27, top - 27, c + 27, top + 27), 200, 340, fill=(104, 100, 110))
        d.arc((c - 24, top - 24, c + 24, top + 24), 180, 360, fill=CONTORNO)
    ocupa(centros[0] - 32, top - 34, centros[-1] + 32, arr, "arqueria")
    hornacina(s, img, altar - 24, altar + 24, arr - top + 24, 0.55)         # el arco del altar, cerrado
    d = ImageDraw.Draw(img)
    for c in [centros[0] - paso // 2] + [c + paso // 2 for c in centros]:      # columnas con capitel y basa
        if c > s.w - 20:
            continue
        d.rectangle((c - 4, top, c + 4, arr - 6), fill=(92, 88, 98), outline=CONTORNO)
        d.line((c - 3, top + 1, c - 3, arr - 7), fill=(124, 120, 130))
        d.rectangle((c - 8, top - 6, c + 8, top), fill=(84, 80, 90), outline=CONTORNO)
        d.line((c - 8, top - 7, c + 8, top - 7), fill=NIEVE[1])
        d.rectangle((c - 7, arr - 6, c + 7, arr - 1), fill=(84, 80, 90), outline=CONTORNO)
    # cornisa del piso alto, con nieve
    d.rectangle((0, top - 44, s.w, top - 36), fill=(70, 66, 76), outline=CONTORNO)
    d.line((0, top - 45, s.w, top - 45), fill=NIEVE[1])
    # poyo de piedra bajo la repisa baja y balconcillo sobre mensulas bajo la alta
    x0, x1, y = baja
    ocupa(x0, y, x1, arr, "poyo")
    pega_piedra(s, img, mascara(s, lambda dd: dd.rectangle((x0 + 2, y + 6, x1 - 2, arr), fill=255)), 0.75, 0.15, FRIO)
    d = ImageDraw.Draw(img)
    d.rectangle((x0 + 2, y + 6, x1 - 2, arr), outline=CONTORNO)
    d.line((x0 + 3, y + 7, x1 - 3, y + 7), fill=(110, 106, 116))
    x0, x1, y = alta
    ocupa(x0, y, x1, y + 30, "balcon")
    d.rectangle((x0 + 2, y + 6, x1 - 2, y + 12), fill=(80, 76, 86), outline=CONTORNO)
    for mx in range(x0 + 12, x1 - 8, 32):
        mensula(d, mx, y + 4)
    nieve_suelo(s, img)
    # machon final, que entrega con el patio
    pega_piedra(s, img, mascara(s, lambda dd: dd.rectangle((s.w - 40, 0, s.w, s.h), fill=255)), 0.7, 0.15, FRIO)
    d = ImageDraw.Draw(img)
    d.line((s.w - 40, TOPE, s.w - 40, s.h), fill=CONTORNO)
    d.line((s.w - 39, TOPE, s.w - 39, s.h), fill=(104, 100, 110))
    medios_auto(s, img)
    albardilla(s, img)
    return s, al_aire(acabado(s, img))


SALAS = {"n1": n1, "n6": n6, "a1": a1, "k2": k2, "k1": k1, "g3": g3, "a2": a2, "a4": a4, "a5": a5, "a6": a6, "k3": k3, "k4": k4, "n5": n5, "s2": s2, "n2": n2, "n3": n3, "n4": n4, "g1": g1, "g2": g2, "t1": t1, "t2": t2}


def main():
    pedidas = sys.argv[1:] or ["todas"]
    SITIOS.mkdir(parents=True, exist_ok=True)
    for k in (SALAS if "todas" in pedidas else pedidas):
        OCUPADO.clear()
        s, img = SALAS[k]()
        cajas = [[s.x0 + a / 16, s.y0 + b / 16, s.x0 + c / 16, s.y0 + e / 16, q] for a, b, c, e, q in OCUPADO]
        (SITIOS / f"{s.nombre.split(' ')[0]}.json").write_text(json.dumps(cajas), encoding="utf-8")
        p = GAME / f"{s.archivo}_p1.webp"
        img.save(p, lossless=True, method=6)
        print(p.relative_to(ROOT), img.size)
        meta = json.loads(FONDOS.read_text(encoding="utf-8"))["salas"][s.nombre]
        if "frente" in meta:
            # las columnas de primer plano son las mismas que con el fondo de frente v2 (fondo_frontal.columna)
            col = GAME / f"{meta['frente']}_v2.webp"
            if col.exists():
                Image.open(col).save(GAME / f"{meta['frente']}_p1.webp", lossless=True, method=6)


if __name__ == "__main__":
    main()
