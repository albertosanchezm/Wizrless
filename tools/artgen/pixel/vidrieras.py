"""Vidrieras a color con escenas de hechiceria (scenes/props/vidriera.tscn), a pixel de juego y guardadas x4 en
assets/props/escuela/.

Cada motivo se compone por piezas de vidrio: figuras planas dibujadas en orden sobre un fondo que se corta en rayos y
anillos; donde cambia la pieza va el plomo, y cada una lleva su tono, algo de agua en el vidrio y un filo de luz.
- vidriera_marco.png: marco de piedra y alfeizar, comun a todas (recibe la luz de la sala).
- vidriera_<motivo>.png: el vidrio; el juego lo pinta sin luces, encendido por la luna.
- vidriera_<motivo>_luz.png: el reflejo de sus colores, desenfocado, que cae a la pared y al suelo.
Motivos: maestro, alambique, libro, sello.

  python tools/artgen/pixel/vidrieras.py
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

from puerta import CONT, OUT

W, H = 88, 148                 # vidrio: medio punto de 44 de radio
CX = W // 2
BANDA = 6                      # orla de vidrios pequenos
PLOMO = (16, 13, 20)
MARCO = 8

RUBI, GRANA, ORO, AMBAR = (190, 30, 44), (120, 18, 40), (240, 186, 62), (222, 120, 34)
AZUL, NOCHE, CIELO, HIELO = (38, 74, 178), (26, 38, 112), (70, 140, 214), (176, 222, 244)
VERDE, MUSGO, TURQ = (40, 138, 84), (24, 88, 66), (34, 142, 150)
VIOLA, MORADO = (120, 58, 172), (70, 34, 118)
MARFIL, PIEL, PLATA, TINTA = (244, 232, 200), (226, 176, 136), (196, 206, 224), (40, 24, 44)


def boca():
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((0, 0, W - 1, W - 1), fill=1)
    d.rectangle((0, CX, W - 1, H - 1), fill=1)
    return np.asarray(m, bool)


class Vidrio:
    def __init__(self, semilla):
        self.lab = np.zeros((H, W), int)
        self.col = {0: NOCHE}
        self.n = 0
        self.rng = np.random.default_rng(semilla)

    def _pon(self, dibuja, color):
        m = Image.new("L", (W, H), 0)
        dibuja(ImageDraw.Draw(m))
        self.n += 1
        self.lab[np.asarray(m, bool)] = self.n
        self.col[self.n] = color
        return self.n

    def pol(self, color, *pts):
        return self._pon(lambda d: d.polygon(pts, fill=1), color)

    def disco(self, color, x, y, r, ry=None):
        ry = r if ry is None else ry
        return self._pon(lambda d: d.ellipse((x - r, y - ry, x + r, y + ry), fill=1), color)

    def simetrico(self, color, *pts):
        self.pol(color, *pts)
        self.pol(color, *[(2 * CX - x, y) for x, y in pts])

    def estrella(self, color, x, y, r, puntas=5, dentro=0.42, giro=-90):
        p = []
        for k in range(puntas * 2):
            a = math.radians(giro + k * 180 / puntas)
            q = r if k % 2 == 0 else r * dentro
            p.append((x + q * math.cos(a), y + q * math.sin(a)))
        return self.pol(color, *p)

    def fondo(self, x, y, colores, rayos=14, anillos=(26, 52, 84), giro=0.0):
        """el fondo, en rayos y anillos alrededor de un punto"""
        yy, xx = np.mgrid[0:H, 0:W]
        s = ((np.arctan2(yy - y, xx - x) / (2 * math.pi) + giro) % 1 * rayos).astype(int)
        a = np.digitize(np.hypot(xx - x, yy - y), anillos)
        for i in range(rayos):
            for j in range(len(anillos) + 1):
                m = (s == i) & (a == j)
                if m.any():
                    self.n += 1
                    self.lab[m] = self.n
                    self.col[self.n] = colores[(i + j) % len(colores)] if j else colores[i % 2]

    def linea(self, *pts, ancho=1):
        """plomo suelto: rasgos, pliegues"""
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).line(pts, fill=1, width=ancho)
        self.lab[np.asarray(m, bool)] = -1

    def orla(self, colores):
        b = boca()
        dist = ndimage.distance_transform_edt(np.pad(b, 1))[1:-1, 1:-1]
        yy, xx = np.mgrid[0:H, 0:W]
        arco = np.where(yy < CX, np.arctan2(CX - yy, xx - CX + 0.5) * CX, 0)
        largo = np.where(yy < CX, arco, np.where(xx < CX, CX * math.pi + yy - CX, -(yy - CX)))
        largo = np.where((yy >= H - BANDA) & (xx > BANDA) & (xx < W - BANDA), 1000 + xx, largo)
        k = np.floor(largo / 11.5).astype(int)
        m = b & (dist <= BANDA)
        for i in np.unique(k[m]):
            self.n += 1
            self.lab[m & (k == i)] = self.n
            self.col[self.n] = colores[i % len(colores)]
        self.borde = b & (dist > BANDA) & (dist <= BANDA + 1)

    def imagen(self):
        b = boca()
        lab = self.lab
        plomo = (lab == -1) | self.borde
        for dy, dx in ((0, 1), (1, 0)):
            otro = np.roll(lab, (-dy, -dx), (0, 1))
            plomo |= (lab != otro) & (lab != -1) & (otro != -1)
        plomo |= ~ndimage.binary_erosion(np.pad(b, 1))[1:-1, 1:-1] & b
        out = np.zeros((H, W, 3))
        yy, xx = np.mgrid[0:H, 0:W]
        agua = np.sin(xx * 0.55 + yy * 0.23) + np.sin(yy * 0.41 - xx * 0.17)
        for k in np.unique(lab):
            if k < 0:
                continue
            m = lab == k
            c = np.array(self.col[k], float) * self.rng.uniform(0.88, 1.1) + self.rng.uniform(-6, 6, 3)
            out[m] = c
        f = 1 + 0.07 * np.round(agua)                                 # aguas del vidrio, a escalones
        f *= 1.12 - 0.28 * yy / H                                    # la luna entra por arriba
        filo = np.roll(plomo, 1, 0) | np.roll(plomo, 1, 1)            # filo de luz bajo cada plomo
        f = np.where(filo, f * 1.22, f)
        out *= f[..., None]
        out[plomo] = PLOMO
        a = np.dstack([out.clip(0, 255), np.where(b, 255, 0)]).astype(np.uint8)
        return Image.fromarray(a, "RGBA")


def maestro():
    """un maestro de la Orden, encapuchado, alza el baculo con una estrella"""
    v = Vidrio(3)
    v.fondo(63, 34, [AZUL, NOCHE, CIELO], 16, (16, 34, 58, 90))
    for x, y in ((18, 40), (30, 24), (16, 66)):
        v.estrella(MARFIL, x, y, 4, 4, 0.35)
    v.pol(MUSGO, (0, 122), (24, 112), (50, 120), (88, 110), (88, 148), (0, 148))
    v.pol(VERDE, (0, 134), (40, 126), (88, 132), (88, 148), (0, 148))
    v.pol(AMBAR, (61, 40), (65, 40), (65, 140), (61, 140))                       # baculo
    v.disco(CIELO, 63, 34, 11)
    v.estrella(ORO, 63, 34, 14, 8, 0.45)
    v.disco(MARFIL, 63, 34, 3)
    v.pol(GRANA, (24, 72), (40, 64), (54, 74), (60, 140), (12, 140))             # manto
    v.pol(RUBI, (34, 72), (44, 72), (50, 140), (28, 140))                        # tunica
    v.pol(ORO, (37, 76), (41, 76), (43, 140), (35, 140))                         # estola
    v.pol(RUBI, (46, 70), (56, 76), (67, 62), (69, 70), (58, 90), (46, 86))      # brazo que alza
    v.pol(ORO, (61, 66), (66, 61), (70, 68), (66, 72))
    v.disco(PIEL, 64, 66, 4)
    v.pol(GRANA, (24, 74), (16, 98), (28, 108), (40, 96), (34, 76))              # brazo que recoge el manto
    v.disco(PIEL, 37, 99, 4)
    v.pol(GRANA, (38, 40), (50, 52), (52, 72), (40, 80), (26, 72), (28, 52))     # capucha
    v.disco(PIEL, 40, 62, 7, 9)
    v.pol(MARFIL, (33, 65), (47, 65), (45, 80), (40, 90), (35, 80))              # barba
    v.linea((36, 60), (38, 60))
    v.linea((42, 60), (44, 60))
    v.orla([RUBI, ORO, AZUL])
    return v.imagen()


def alambique():
    """el alambique entre el sol y la luna, sobre el fuego"""
    v = Vidrio(8)
    v.fondo(44, 88, [TURQ, MUSGO, VERDE], 14, (30, 48, 72), 0.02)
    v.estrella(AMBAR, 26, 34, 15, 10, 0.6)
    v.disco(ORO, 26, 34, 8)
    v.disco(PLATA, 62, 32, 11)
    v.disco(NOCHE, 67, 29, 9)
    v.estrella(MARFIL, 68, 30, 4, 5)
    v.pol(TINTA, (18, 126), (70, 126), (76, 134), (12, 134))                     # mesa
    v.pol(GRANA, (16, 134), (72, 134), (72, 148), (16, 148))
    v.pol(TINTA, (26, 104), (29, 104), (25, 126), (21, 126))                     # tripode
    v.pol(TINTA, (47, 104), (50, 104), (55, 126), (51, 126))
    v.pol(RUBI, (28, 126), (30, 114), (35, 118), (38, 106), (43, 117), (47, 112), (49, 126))
    v.pol(ORO, (33, 126), (35, 119), (38, 113), (42, 120), (44, 126))
    v.pol(HIELO, (34, 58), (42, 58), (43, 78), (33, 78))                         # cuello
    v.disco(HIELO, 38, 90, 17)
    v._pon(lambda d: d.chord((21, 73, 55, 107), 5, 175, fill=1), RUBI)           # licor
    v.disco(AMBAR, 34, 97, 3)
    v.disco(ORO, 43, 100, 2)
    v.pol(CIELO, (29, 60), (30, 50), (38, 45), (47, 50), (72, 82), (69, 87), (46, 62))    # caperuza y brazo
    v.pol(HIELO, (66, 86), (73, 86), (73, 98), (66, 98))
    v.disco(HIELO, 69, 107, 10)
    v._pon(lambda d: d.chord((59, 97, 79, 117), 0, 180, fill=1), ORO)
    v.pol(TINTA, (60, 117), (78, 117), (80, 126), (58, 126))
    v.orla([ORO, VERDE, AMBAR])
    return v.imagen()


def libro():
    """el libro de los Siete Fundadores: siete astros, uno por cada materia, sobre las paginas abiertas"""
    v = Vidrio(12)
    v.fondo(44, 104, [MORADO, NOCHE, VIOLA], 18, (34, 60, 88), 0.0278)
    v.pol(AMBAR, (44, 100), (22, 62), (34, 54))                                  # luz que sale del libro
    v.pol(ORO, (44, 100), (36, 52), (52, 52))
    v.pol(AMBAR, (44, 100), (54, 54), (66, 62))
    for k, c in enumerate((PLATA, CIELO, TURQ, ORO, AMBAR, RUBI, VIOLA)):
        a = math.radians(196 + k * 148 / 6)
        x, y = 44 + 29 * math.cos(a), 54 + 32 * math.sin(a)
        if c == ORO:
            v.estrella(MARFIL, x, y, 10, 8, 0.5)
            v.disco(ORO, x, y, 4)
        else:
            v.disco(MARFIL, x, y, 6)
            v.disco(c, x, y, 4)
    v.simetrico(GRANA, (44, 102), (14, 92), (10, 122), (44, 134))                # tapas
    v.simetrico(MARFIL, (44, 100), (32, 91), (15, 90), (13, 116), (31, 117), (44, 127))
    v.linea((44, 100), (44, 134))
    for y in (98, 103, 108):
        v.linea((20, y - 1), (31, y), (38, y + 4))
        v.linea((68, y - 1), (57, y), (50, y + 4))
    v.simetrico(ORO, (44, 134), (10, 122), (10, 127), (44, 140))
    v.orla([AZUL, ORO, VIOLA])
    return v.imagen()


def sello():
    """el demonio encerrado en el circulo de los Fundadores"""
    v = Vidrio(21)
    v.fondo(44, 70, [GRANA, MORADO, RUBI], 14, (38, 58, 80), 0.036)
    v.disco(ORO, 44, 70, 35)
    v.disco(NOCHE, 44, 70, 31)
    p = [(44 + 31 * math.cos(math.radians(-90 + k * 360 * 3 / 7)), 70 + 31 * math.sin(math.radians(-90 + k * 360 * 3 / 7)))
         for k in range(8)]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).line(p, fill=1, width=3)
    v.n += 1
    v.lab[np.asarray(m, bool)] = v.n
    v.col[v.n] = CIELO
    v.simetrico(AMBAR, (38, 58), (27, 54), (22, 40), (29, 46), (40, 50))         # cuernos
    v.simetrico(RUBI, (32, 64), (22, 58), (27, 70), (33, 72))                    # orejas
    v.pol(RUBI, (34, 54), (44, 50), (54, 54), (58, 68), (53, 82), (44, 92), (35, 82), (30, 68))
    v.pol(GRANA, (40, 52), (48, 52), (47, 72), (44, 76), (41, 72))               # frente y nariz
    v.simetrico(ORO, (32, 64), (41, 68), (39, 72), (34, 70))                     # ojos
    v.pol(TINTA, (36, 79), (52, 79), (48, 86), (40, 86))                         # boca
    v.pol(MARFIL, (38, 79), (42, 79), (40, 83))
    v.pol(MARFIL, (46, 79), (50, 79), (48, 83))
    for k, c in enumerate((AMBAR, ORO, AMBAR, RUBI, ORO, AMBAR)):                # fuego que no pasa del sello
        x = 10 + k * 13.6
        v.pol(c, (x - 5, 148), (x - 2, 124 - (k % 2) * 6), (x + 2, 130), (x + 6, 114 + (k % 3) * 5), (x + 11, 148))
    v.simetrico(PLATA, (9, 104), (16, 96), (30, 103), (28, 108), (17, 104), (12, 110))     # manos que lo sostienen
    v.orla([RUBI, AMBAR, MORADO])
    return v.imagen()


def marco():
    w, h = W + 2 * MARCO + 8, H + MARCO + 12
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1 = 4, w - 5
    r = (x1 - x0) / 2
    c1, c2, c3 = (92, 79, 72), (120, 104, 94), (62, 52, 49)
    d.ellipse((x0, 0, x1, 2 * r), fill=c1, outline=CONT)
    d.rectangle((x0, r, x1, h - 10), fill=c1)
    d.line((x0, r, x0, h - 10), fill=CONT)
    d.line((x1, r, x1, h - 10), fill=CONT)
    cx, cy = w / 2 - 0.5, r
    for k in range(1, 12):                                             # dovelas
        a = math.pi * k / 12
        d.line((cx - r * math.cos(a), cy - r * math.sin(a), cx - (r - MARCO) * math.cos(a), cy - (r - MARCO) * math.sin(a)), fill=c3)
    d.arc((x0 + 1, 1, x1 - 1, 2 * r - 1), 180, 360, fill=c2)
    for y in range(int(r) + 10, h - 12, 16):
        d.line((x0, y, x1, y), fill=c3)
    d.line((x0 + 1, r, x0 + 1, h - 11), fill=c2)
    d.rectangle((0, h - 10, w - 1, h - 1), fill=c1, outline=CONT)       # alfeizar
    d.line((1, h - 9, w - 2, h - 9), fill=c2)
    d.line((1, h - 2, w - 2, h - 2), fill=c3)
    hueco = Image.fromarray((boca() * 255).astype(np.uint8))
    im.paste((10, 9, 16, 255), (4 + MARCO, MARCO), hueco)
    return im


def reflejo(im):
    """los colores del vidrio, estirados hacia abajo y desenfocados"""
    c = Image.new("RGB", (W + 80, H + 80))
    c.paste(im.convert("RGB"), (40, 40), im.getchannel("A"))
    return c.filter(ImageFilter.GaussianBlur(13)).resize((168, 200))


if __name__ == "__main__":
    def guarda(im, n):
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / n)
    guarda(marco(), "vidriera_marco.png")
    for f in (maestro, alambique, libro, sello):
        v = f()
        guarda(v, f"vidriera_{f.__name__}.png")
        reflejo(v).save(OUT / f"vidriera_{f.__name__}_luz.png")
