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


def candiles(s, img):
    d = ImageDraw.Draw(img)
    for vx, vy in s.velas:
        cx, cy = s.u(vx), s.v(vy)
        if 0 <= cx < s.w and 0 <= cy < s.h:
            d.rectangle((cx - 3, cy + 4, cx + 2, cy + 9), fill=(40, 36, 38), outline=CONTORNO)


def hornacina(s, img, x0, x1, alto, f_dentro=0.28, suelo=None):
    """hueco de medio punto, hondo"""
    suelo = s.h if suelo is None else suelo
    r = (x1 - x0) // 2
    top = suelo - alto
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


def libreria(s, img, x0, x1, top, bottom, rng, baldas=None):
    """libreria de nogal hasta el suelo: costados, copete, baldas cada ~22 px (o las dadas) llenas de lomos"""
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


def atril(d, cx, suelo):
    d.rectangle((cx - 1, suelo - 30, cx + 1, suelo - 2), fill=NOGAL[2], outline=CONTORNO)
    d.rectangle((cx - 6, suelo - 3, cx + 6, suelo - 1), fill=NOGAL[2], outline=CONTORNO)
    d.polygon([(cx - 10, suelo - 36), (cx + 10, suelo - 40), (cx + 10, suelo - 34), (cx - 10, suelo - 30)],
              fill=NOGAL[2], outline=CONTORNO)
    d.polygon([(cx - 9, suelo - 37), (cx, suelo - 40), (cx + 9, suelo - 41), (cx, suelo - 38)], fill=(150, 138, 112))
    d.line((cx, suelo - 40, cx, suelo - 38), fill=(90, 80, 66))


def mapa(d, x0, y0, w, h, rng):
    """mapa de pergamino clavado a la pared, con costas y rosa de los vientos"""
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


def banco(d, x0, x1, suelo):
    caja(d, (x0, suelo - 12, x1, suelo - 9), PINO[1], PINO[2])
    for x in (x0 + 3, x1 - 6):
        d.rectangle((x, suelo - 9, x + 2, suelo - 1), fill=PINO[0], outline=CONTORNO)


def ventanuco(d, cx, top, ancho=18, alto=22):
    """ventanuco de celda: derrame en sombra, cristal apagado y reja; no da mas luz que una vela"""
    d.rectangle((cx - ancho // 2 - 4, top - 4, cx + ancho // 2 + 4, top + alto + 4), fill=(30, 24, 24), outline=CONTORNO)
    d.rectangle((cx - ancho // 2, top, cx + ancho // 2, top + alto), fill=(34, 40, 52), outline=CONTORNO)
    for x in range(cx - ancho // 2 + 4, cx + ancho // 2, 5):
        d.line((x, top, x, top + alto), fill=(22, 20, 22))
    d.line((cx - ancho // 2, top + alto // 2, cx + ancho // 2, top + alto // 2), fill=(22, 20, 22))
    d.line((cx - ancho // 2 - 4, top + alto + 4, cx + ancho // 2 + 4, top + alto + 4), fill=(96, 82, 72))


def perchero(d, x0, x1, y):
    """tabla de colgar con clavijas: capa y zurron colgados"""
    caja(d, (x0, y, x1, y + 4), MADERA, MADERA_LUZ)
    for x in range(x0 + 4, x1 - 2, 10):
        d.rectangle((x, y + 4, x + 1, y + 7), fill=MADERA_LUZ, outline=CONTORNO)
    cx = x0 + 6
    d.polygon([(cx - 3, y + 7), (cx + 4, y + 7), (cx + 8, y + 40), (cx - 6, y + 40)], fill=(54, 46, 58), outline=CONTORNO)
    d.line((cx, y + 10, cx - 2, y + 38), fill=(40, 34, 44))
    bx = x0 + 26
    d.line((bx, y + 7, bx - 3, y + 14), fill=(60, 44, 30))
    d.ellipse((bx - 8, y + 13, bx + 4, y + 26), fill=(86, 66, 44), outline=CONTORNO)


def argolla(d, cx, cy, largo=22):
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), outline=(64, 60, 64))
    d.rectangle((cx - 1, cy - 5, cx + 1, cy - 3), fill=(40, 36, 40), outline=CONTORNO)
    for k in range(0, largo, 3):
        d.ellipse((cx - 1, cy + 3 + k, cx + 1, cy + 5 + k), outline=(54, 50, 54))


def rayas(d, x0, y0, n=11):
    """cuenta de dias arañada en la piedra"""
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
BRILLO = {"N1": 0.95, "N6": 1.15, "A1": 0.95, "K2": 1.3}


def acabado(s, img):
    candiles(s, img)
    return sombra_contacto(s, jerarquia(img, BRILLO.get(s.clave, 0.95)))


def n1():
    """celda del novicio: pared desnuda de mamposteria, ventanuco alto con reja, perchero con la capa, argolla con
    cadena y la cuenta de dias rayada; mucha pared de descanso"""
    s = Sala("N1")
    rng = random.Random(1)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    d = ImageDraw.Draw(img)
    ventanuco(d, s.u(79.5), 34)
    perchero(d, s.u(81.5), s.u(84.5), s.v(22.5))
    argolla(d, s.u(75.0), s.v(23.0))
    rayas(d, s.u(73.2), s.v(21.0))
    # el muro tiene un rebaje de piedra sobre el camastro: la cama esta metida en un arco bajo
    hornacina(s, img, s.u(68.6), s.u(73.6), 54, 0.3)
    medios_pilares(s, img, izq=(0, s.v(23)), der=(0, s.v(23)))
    return s, acabado(s, img)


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
        if i == 3:
            continue                                          # pared de descanso
        dentro = [r for r in rep if r[0] < b and r[1] > a]
        top = min([r[2] for r in dentro], default=s.v(39.0)) + 4
        if dentro:
            a, b = min(r[0] for r in dentro) + 1, max(r[1] for r in dentro) - 2
        libreria(s, img, a, b, top, s.h - 12, rng)
    d = ImageDraw.Draw(img)
    for x in pil:
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    # pared de descanso a la derecha: tapiz y atril
    tx = (pil[2] + 14 + s.w - 16) // 2
    d.rectangle((tx - 16, 40, tx + 16, 110), fill=(60, 34, 34), outline=CONTORNO)
    d.rectangle((tx - 13, 43, tx + 13, 107), outline=(108, 86, 50))
    d.polygon([(tx - 6, 60), (tx + 6, 60), (tx, 74)], outline=(108, 86, 50))
    d.line((tx - 20, 38, tx + 20, 38), fill=(44, 40, 44))
    atril(d, tx, s.h - 12)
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
    pil = [s.u(x) for x in (114.0, 128.5, 135.5)]
    for x in pil:
        pilar(s, img, x)
    d = ImageDraw.Draw(img)
    # friso de letras: placas de piedra con un signo cada una, de pilastra a pilastra
    fy = 40
    d.rectangle((pil[0] + 12, fy, s.w - 16, fy + 16), fill=(70, 60, 56), outline=CONTORNO)
    d.line((pil[0] + 13, fy + 1, s.w - 17, fy + 1), fill=(104, 90, 80))
    for k, x in enumerate(range(pil[0] + 18, s.w - 22, 14)):
        g = rng.choice(["A", "B", "C", "D", "E", "F", "G", "H", "I", "L", "M", "N", "O", "R", "S", "T"])
        d.text((x, fy + 2), g, fill=(150, 130, 100))
    # mapas entre pilastras
    mapa(d, pil[0] + 22, 76, 58, 40, rng)
    mapa(d, pil[1] - 70, 84, 44, 32, rng)
    mapa(d, pil[2] + 18, 70, 46, 56, rng)
    # bancos corridos al pie de la pared
    banco(d, pil[1] + 14, pil[2] - 14, s.h - 12)
    banco(d, pil[2] + 14, s.w - 20, s.h - 12)
    medios_pilares(s, img, izq=(0, s.v(44)), der=(0, s.v(44)))
    return s, acabado(s, img)


def k2():
    """cocina grande: a la izquierda la despensa (sus baldas son las repisas del juego) con tarros, quesos y sacos;
    barra de cobres sobre la chimenea del juego; arco de ladrillo de la campana; vasares a la derecha y pared lisa"""
    s = Sala("K2")
    rng = random.Random(2)
    img = piedra(s, 0.62)
    cornisa(s, img)
    zocalo(s, img)
    despensa(s, img, s.h, rng)
    pil = [s.u(x) for x in (202.5, 216.5)]
    # arco rebajado grande detras de la chimenea del juego (el hogar de la cocina), mas oscuro y tiznado
    cx = s.u(200.5)
    hornacina(s, img, cx - 56, cx + 56, 200, 0.24)
    for x in pil:
        pilar(s, img, x, top=s.v(88.0))
    d = ImageDraw.Draw(img)
    cobres(d, s.u(203.5), s.u(215.5), s.v(92.2), rng)
    estanteria_pared(d, s.u(217.5), s.u(222.5), [s.v(95.5), s.v(99.0)], rng, tarros)
    medios_pilares(s, img, izq=(0, s.v(101)), der=(0, s.v(83)))
    return s, acabado(s, img)


SALAS = {"n1": n1, "n6": n6, "a1": a1, "k2": k2}


def main():
    pedidas = sys.argv[1:] or ["todas"]
    for k in (SALAS if "todas" in pedidas else pedidas):
        s, img = SALAS[k]()
        p = GAME / f"{s.archivo}_p1.webp"
        img.save(p, lossless=True, method=6)
        print(p.relative_to(ROOT), img.size)


if __name__ == "__main__":
    main()
