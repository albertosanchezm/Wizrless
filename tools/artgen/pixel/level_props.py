"""Piezas de ambientacion del nivel "Descenso a la Fuente" (data/levels/descenso_fuente.json), en pixel art y en
la paleta Castillo: catre y mesa de la celda, puertas de celda del corredor, escalera rota de fondo, patas de las
mesas del refectorio, altar con velas y puerta sellada de la capilla, cielo nocturno y fuente helada del patio,
frasco de curacion y rastrillo de las puertas de combate. Lo llama pixel_kit.py (--only level).

Todo se dibuja a 1 px de juego y se guarda x4 (save_pair). El hielo y el brillo de la puerta sellada usan el cian
de la Sal (ICE del art bible): es el unico color fuera de la paleta Castillo y marca lo frio y lo magico.
"""
import numpy as np
from PIL import Image

import castle_palette as CP

CON = CP.ramp("contorno")[0]
SH = CP.ramp("sombra_profunda")[0]
ST = CP.ramp("piedra")
WD = CP.ramp("madera")
MO = CP.ramp("argamasa")
FE = CP.ramp("hierro")
OX = CP.ramp("oxido")
LU = CP.ramp("luz")
RED = CP.ramp("estandarte")[0]
ICE = [(39, 137, 205), (66, 191, 232), (224, 222, 211)]   # cian de la Sal (art bible)


class Canvas:
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = list(c[:3]) + [255]

    def rect(self, x0, y0, x1, y1, c):
        """rellena [x0, x1) x [y0, y1)"""
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.px(x, y, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1, y + 1, c)

    def vline(self, x, y0, y1, c):
        self.rect(x, y0, x + 1, y1, c)

    def image(self, outline=True):
        a = self.a
        if outline:
            op = a[..., 3] > 0
            out = a.copy()
            for y in range(self.h):
                for x in range(self.w):
                    if op[y, x]:
                        continue
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < self.w and 0 <= yy < self.h and op[yy, xx]:
                            out[y, x] = list(CON) + [255]
                            break
            a = out
        return Image.fromarray(a)


def cot():
    """catre de madera con jergon de lana (32 x 12)"""
    c = Canvas(34, 13)
    c.rect(1, 5, 33, 8, WD[2])                 # bastidor
    c.hline(1, 33, 5, WD[3])
    c.hline(1, 33, 7, WD[1])
    for x in (2, 31):                          # patas
        c.rect(x, 8, x + 2, 12, WD[1])
    c.rect(3, 2, 31, 5, MO[2])                 # jergon
    c.hline(3, 31, 2, MO[3])
    for x in range(5, 30, 6):
        c.px(x, 3, MO[1])
    c.rect(26, 1, 31, 4, LU[0])                # almohada de lino
    c.hline(26, 31, 3, MO[3])
    c.rect(4, 3, 14, 5, RED)                   # manta
    return c.image()


def table():
    """mesa baja con vela y libro (22 x 18)"""
    c = Canvas(24, 19)
    c.rect(1, 8, 23, 10, WD[3])
    c.hline(1, 23, 8, WD[4])
    c.hline(1, 23, 10, WD[1])
    for x in (2, 20):
        c.rect(x, 11, x + 2, 18, WD[1])
    c.rect(4, 5, 11, 8, RED)                   # libro
    c.hline(4, 11, 5, OX[1])
    c.rect(15, 4, 17, 8, LU[1])                # vela
    c.px(15, 2, LU[2]); c.px(15, 3, OX[1]); c.px(16, 3, LU[2])
    return c.image()


def cell_door():
    """puerta de celda en el muro del corredor: arco de sillares, tablones y ventanuco con reja (20 x 32)"""
    c = Canvas(22, 33)
    c.rect(1, 4, 21, 33, ST[2])                # marco de piedra
    for y in range(6, 33, 5):
        c.hline(1, 21, y, ST[1])
    c.rect(3, 6, 19, 33, WD[1])                # puerta
    for x in range(3, 19, 4):
        c.vline(x, 6, 33, WD[0])
        c.vline(x + 1, 6, 33, WD[2])
    for y in (12, 25):                         # herrajes
        c.hline(3, 19, y, FE[1])
        c.px(5, y, OX[0]); c.px(16, y, OX[1])
    c.rect(8, 9, 14, 13, SH)                   # ventanuco
    for x in (9, 11, 13):
        c.vline(x, 9, 13, FE[1])
    c.px(16, 19, FE[1]); c.px(16, 20, OX[1])   # aldaba
    # arco
    for x in range(1, 21):
        d = abs(x - 10.5)
        top = int(4 - max(0, 3 - d * 0.35))
        c.vline(x, top, 6, ST[3])
    return c.image()


def broken_stair():
    """restos de una escalera de caracol en el muro del fondo: peldanos partidos que suben en diagonal (64 x 72)"""
    c = Canvas(64, 72)
    rng = np.random.default_rng(5)
    for i in range(9):
        x = 4 + i * 6
        y = 64 - i * 7
        if i in (3, 6):          # peldanos que faltan
            c.rect(x, y + 3, x + 3, y + 5, ST[0])
            continue
        c.rect(x, y, x + 10, y + 4, ST[2])
        c.hline(x, x + 10, y, ST[3])
        c.hline(x, x + 10, y + 3, ST[1])
        if rng.random() < 0.5:                  # canto roto
            c.px(x + 9, y, (0, 0, 0, 0)); c.a[y, x + 9, 3] = 0
        c.vline(x + 1, y + 4, y + 7, SH)        # sombra bajo el peldano
    # cascotes al pie
    for x, y in ((6, 69), (9, 70), (14, 69), (21, 70)):
        c.rect(x, y, x + 2, y + 2, ST[1])
    return c.image()


def table_legs():
    """caballete bajo los tableros del refectorio: dos patas en aspa y travesano (24 x 48)"""
    c = Canvas(24, 48)
    for y in range(0, 48):
        t = y / 47
        x0 = int(3 + t * 16)
        x1 = int(19 - t * 16)
        c.rect(x0, y, x0 + 2, y + 1, WD[2])
        c.rect(x1, y, x1 + 2, y + 1, WD[1])
    c.rect(2, 30, 22, 32, WD[1])
    c.hline(2, 22, 30, WD[3])
    return c.image()


def bench():
    """banco largo del refectorio (40 x 10)"""
    c = Canvas(42, 11)
    c.rect(1, 1, 41, 3, WD[3])
    c.hline(1, 41, 1, WD[4])
    for x in (3, 37):
        c.rect(x, 3, x + 2, 10, WD[1])
    return c.image()


def altar():
    """altar de piedra con pano rojo, libro abierto y candelabros (48 x 28)"""
    c = Canvas(50, 29)
    c.rect(4, 12, 46, 28, ST[2])
    c.hline(2, 48, 11, MO[3])
    c.rect(2, 12, 48, 14, MO[2])
    for y in (18, 23):
        c.hline(4, 46, y, ST[1])
    c.rect(18, 12, 32, 26, RED)                # pano
    c.vline(18, 12, 26, SH)
    for x, y in ((22, 17), (27, 17), (24, 15), (25, 15), (24, 19), (25, 19), (24, 21), (25, 21)):
        c.px(x, y, LU[0])                      # emblema
    c.rect(20, 8, 30, 11, LU[1])               # libro abierto
    c.hline(20, 30, 8, LU[2]); c.vline(25, 8, 11, MO[2])
    for x in (6, 42):                          # candelabros
        c.rect(x, 8, x + 3, 11, FE[1])
        c.vline(x + 1, 3, 8, LU[1])
        c.px(x + 1, 1, LU[2]); c.px(x + 1, 2, OX[1])
    return c.image()


def candles():
    """grupo de tres velas en el suelo, 3 fotogramas de llama (12 x 14 cada uno)"""
    frames = []
    for f in range(3):
        c = Canvas(12, 14)
        for i, (x, h) in enumerate(((2, 6), (6, 9), (9, 5))):
            c.rect(x, 13 - h, x + 2, 13, LU[1])
            c.vline(x, 13 - h, 13, LU[0])
            fx = x + (1 if (f + i) % 3 == 1 else 0)
            fy = 13 - h - 2 - (1 if (f + i) % 3 == 2 else 0)
            c.px(fx, fy, LU[2]); c.px(fx, fy + 1, OX[1])
        c.hline(1, 12, 13, MO[1])
        frames.append(c.image())
    o = Image.new("RGBA", (12 * 3, 14))
    for i, f in enumerate(frames):
        o.paste(f, (i * 12, 0))
    return o


def sealed_door():
    """puerta sellada de la capilla: dos hojas de hierro bajo un arco apuntado con runas de luz azul (36 x 52)"""
    c = Canvas(38, 53)
    for x in range(1, 37):
        d = abs(x - 18.5) / 18
        top = int(2 + 14 * (1 - np.sqrt(max(0.0, 1 - d * d))) + d * 6)
        c.vline(x, top, 53, ST[3])
    for x in range(5, 33):
        d = abs(x - 18.5) / 14
        top = int(8 + 12 * (1 - np.sqrt(max(0.0, 1 - d * d))) + d * 4)
        c.vline(x, top, 53, FE[0])
    c.vline(18, 10, 53, CON)                   # junta de las hojas
    c.vline(19, 10, 53, FE[1])
    for y in range(18, 53, 8):                 # remaches
        for x in (8, 14, 23, 29):
            c.px(x, y, FE[1])
    # sello: circulo de runas
    cx, cy = 18.5, 32
    for t in np.linspace(0, 2 * np.pi, 40, endpoint=False):
        c.px(int(cx + 7 * np.cos(t)), int(cy + 7 * np.sin(t)), ICE[0])
    for x, y in ((18, 26), (19, 26), (15, 31), (22, 31), (18, 37), (19, 37), (18, 31), (19, 32)):
        c.px(x, y, ICE[1])
    c.px(18, 29, ICE[2]); c.px(19, 34, ICE[2])
    return c.image()


def fountain():
    """fuente helada del patio: pila octogonal, columna central y surtidor congelado en carambanos (128 x 72).
    La base cubre el bloque solido [266,40,274,42] (8 x 2 tiles = 128 x 32): la cara de arriba esta en y 40."""
    c = Canvas(128, 72)
    top = 40                                   # y de la cara superior del bloque (pisa ahi)
    c.rect(0, top, 128, 72, ST[2])             # pila
    c.hline(0, 128, top, MO[3])
    c.hline(0, 128, top + 1, MO[2])
    for y in (top + 10, top + 21):
        c.hline(0, 128, y, ST[1])
    for x in range(8, 128, 16):
        c.vline(x, top + 2, 72, ST[1])
        c.vline(x + 1, top + 2, 72, ST[3])
    c.rect(6, top - 3, 122, top, ICE[0])       # agua helada que rebosa la pila
    c.hline(8, 120, top - 3, ICE[2])
    for x in range(10, 120, 9):
        c.px(x, top - 2, ICE[1])
        h = 3 + (x * 7) % 5                    # carambanos por el borde
        for y in range(top + 2, top + 2 + h):
            c.px(x, y, ICE[1] if y < top + 1 + h else ICE[2])
    c.rect(56, 10, 72, top - 3, ST[3])         # columna
    c.vline(56, 10, top - 3, ST[1]); c.vline(71, 10, top - 3, ST[1])
    c.rect(48, 6, 80, 11, ST[3])               # tazon alto
    c.hline(48, 80, 6, MO[3])
    for i, x in enumerate(range(50, 80, 4)):   # surtidor congelado
        h = 6 + (i * 5) % 7
        c.vline(x, 11, 11 + h, ICE[1])
        c.px(x, 11 + h, ICE[2])
    for x in range(60, 69):                    # chorro helado arriba
        h = 6 - abs(x - 64)
        c.vline(x, 6 - h, 6, ICE[1] if x != 64 else ICE[2])
    return c.image()


def night_sky(w=1000, h=680):
    """cielo nocturno del patio: degradado violeta-azul con estrellas, luna y almenas y torres del castillo
    recortadas abajo (sin contorno: es fondo)"""
    rng = np.random.default_rng(11)
    c = Canvas(w, h)
    top, bot = np.array((10, 9, 22)), np.array((40, 44, 70))
    for y in range(h):
        t = y / (h - 1)
        col = tuple(int(v) for v in top * (1 - t) + bot * t)
        c.hline(0, w, y, col)
    for _ in range(900):
        x, y = rng.integers(0, w), rng.integers(0, int(h * 0.85))
        b = rng.random()
        c.px(int(x), int(y), LU[2] if b > 0.92 else (ICE[2] if b > 0.6 else (110, 112, 140)))
    mx, my = int(w * 0.62), int(h * 0.42)                 # luna
    for y in range(my - 10, my + 11):
        for x in range(mx - 10, mx + 11):
            d = np.hypot(x - mx, y - my)
            if d <= 10 and np.hypot(x - mx - 4, y - my + 2) > 8:
                c.px(x, y, LU[2] if d < 8 else LU[1])
    sil = (24, 20, 34)                         # silueta lejana del castillo
    base = h - 96                             # el suelo del patio tapa los ultimos 64 px
    x = 0
    while x < w:
        if rng.random() < 0.18:                # torre
            tw, th = int(rng.integers(14, 26)), int(rng.integers(40, 110))
            c.rect(x, base - th, x + tw, h, sil)
            for k in range(x, x + tw, 4):
                c.rect(k, base - th - 3, k + 2, base - th, sil)
            if rng.random() < 0.6:
                c.rect(x + tw // 2 - 1, base - th + 8, x + tw // 2 + 1, base - th + 12, OX[1])  # ventana encendida
            x += tw
        else:
            seg = int(rng.integers(10, 30))
            c.rect(x, base, x + seg, h, sil)
            for k in range(x, x + seg, 4):
                c.rect(k, base - 3, k + 2, base, sil)
            x += seg
    return c.image(outline=False)


def vial():
    """frasco de curacion de la alcoba secreta (8 x 12)"""
    c = Canvas(9, 12)
    c.rect(2, 4, 7, 11, ICE[1])
    c.rect(3, 6, 6, 10, ICE[2])
    c.hline(2, 7, 4, ICE[0])
    c.rect(3, 1, 6, 4, MO[3])
    c.hline(3, 6, 0, WD[2])
    return c.image()


def portcullis(h_tiles=5):
    """rastrillo de hierro de las puertas de combate, 1 tile de ancho y h_tiles de alto (16 x 16*h)"""
    h = 16 * h_tiles
    c = Canvas(16, h)
    for x in (2, 7, 12):
        c.rect(x, 0, x + 2, h - 2, FE[1])
        c.vline(x, 0, h - 2, FE[0])
        c.rect(x, h - 4, x + 2, h, OX[0])      # puntas
    for y in range(6, h - 4, 14):
        c.rect(0, y, 16, y + 2, FE[1])
        c.hline(0, 16, y + 1, FE[0])
        c.px(3, y, OX[1]); c.px(12, y, OX[1])
    return c.image(outline=False)


PIECES = {"cot": cot, "table": table, "cell_door": cell_door, "broken_stair": broken_stair,
          "table_legs": table_legs, "bench": bench, "altar": altar, "sealed_door": sealed_door,
          "fountain": fountain, "night_sky": night_sky, "vial": vial, "portcullis": portcullis}


def build(native, assets, save_pair, up):
    """genera todas las piezas; devuelve {nombre: {"file", "size" (unidades de mundo), "frames"?}}"""
    out = {}
    for name, fn in PIECES.items():
        im = fn()
        save_pair(im, native, assets, name + ".png")
        out[name] = {"file": name + ".png", "size": [im.width * 4, im.height * 4]}
    im = candles()
    save_pair(im, native, assets, "candles.png")
    out["candles"] = {"file": "candles.png", "size": [im.width * 4 // 3, im.height * 4], "frames": 3}
    return out


def build_devium(old_sheet, native, assets, save_pair):
    """Devium sin combate: la fila 1 de la hoja original (levitar sentado, 4 celdas de 64) copiada tal cual."""
    sheet = Image.open(old_sheet).convert("RGBA")
    frames = [sheet.crop((i * 64, 64, i * 64 + 64, 128)) for i in range(4)]
    o = Image.new("RGBA", (64 * 4, 64))
    for i, f in enumerate(frames):
        o.paste(f, (i * 64, 0))
    save_pair(o, native, assets, "devium_idle.png")
    # pies: fila opaca mas baja
    a = np.array(o)[..., 3] > 0
    foot = int(np.nonzero(a.any(1))[0].max()) + 1
    return {"name": "devium", "faces": "right", "pixel": 4, "cell": [256, 256], "frames": {"idle": 4},
            "anims": {"idle": "devium_idle.png"}, "pivot": [128, foot * 4],
            "godot_offset": [0, (32 - foot) * 4]}
