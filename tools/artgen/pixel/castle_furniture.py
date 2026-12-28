"""Mobiliario del castillo (escuela de hechiceria): cinco piezas en dos versiones cada una para elegir.

  python tools/artgen/pixel/castle_furniture.py

Paleta Castillo (castle_palette.py) y el mismo trazo que level_props.py: 1 px de juego, contorno oscuro de la
paleta, luz arriba a la izquierda (antorchas), madera con filo claro arriba. A: sobria (la de la celda y el
refectorio). B: de la Orden (herrajes, granate y algo de Sal). Unico color fuera de la paleta: el cian de la Sal.

  1 estanteria de grimorios   2 atril con grimorio   3 arcon herrado   4 armero de la guardia   5 sitial del maestro

Salida: art/pixel/mobiliario/<pieza>_<A|B>.png (nativo) y _x4, y docs/captures/mobiliario_muestras.png (hoja con
nombres) y mobiliario_escala.png (junto a Halbert y al guardia, sobre el muro del nivel).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import castle_palette as CP
from level_props import Canvas

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "art" / "pixel" / "mobiliario"
CAP = ROOT / "docs" / "captures"
CON = CP.ramp("contorno")[0]
SH = CP.ramp("sombra_profunda")[0]
ST = CP.ramp("piedra")
WD = CP.ramp("madera")
MO = CP.ramp("argamasa")
FE = CP.ramp("hierro")
OX = CP.ramp("oxido")
LU = CP.ramp("luz")
MU = CP.ramp("musgo")
RED = CP.ramp("estandarte")[0]
RED_D = (74, 18, 24)          # granate en sombra: estandarte mezclado con la sombra (sigue en la familia)
ICE = [(39, 137, 205), (66, 191, 232), (224, 222, 211)]


def plank(c, x0, y0, x1, y1, ramp=WD, base=2):
    """tabla con luz arriba y a la izquierda y sombra abajo y a la derecha; [x0, x1) x [y0, y1)"""
    c.rect(x0, y0, x1, y1, ramp[base])
    c.hline(x0, x1, y0, ramp[min(base + 2, len(ramp) - 1)])
    c.vline(x0, y0, y1, ramp[base + 1])
    c.hline(x0, x1, y1 - 1, ramp[base - 1])
    c.vline(x1 - 1, y0 + 1, y1, ramp[base - 1])


def rivet(c, x, y):
    c.px(x, y, FE[1]); c.px(x, y - 1, MO[3])


BOOK_COLS = [RED, MU[1], OX[0], WD[1], MO[1], RED_D, MU[2], OX[1]]


def books(c, x0, x1, y_base, seed, max_h=9, tilt_last=True):
    """fila de lomos de distinto alto y color sobre una balda en y_base (exclusivo)"""
    x = x0
    k = seed
    while x < x1 - 1:
        w = 2 + (k * 7) % 2
        h = max_h - (k * 5) % 4
        if x + w > x1:
            break
        col = BOOK_COLS[(k * 3) % len(BOOK_COLS)]
        c.rect(x, y_base - h, x + w, y_base, col)
        c.vline(x, y_base - h, y_base, tuple(min(255, v + 28) for v in col))
        c.px(x + w - 1, y_base - h + 2, LU[0])                  # rotulo dorado
        if (k % 3) == 0:
            c.hline(x, x + w, y_base - h + 1, LU[0])
        x += w
        k += 1
    if tilt_last and x < x1 - 3:                                # el ultimo, apoyado de lado
        for i in range(4):
            c.rect(x + i, y_base - 1 - i * 2, x + i + 2, y_base - i * 2 + 1, RED)


# ------------------------------------------------------------------------------------------------ 1 estanteria
def shelf_A():
    """estanteria baja de madera con tres baldas de grimorios, un frasco y una vela (30 x 44)"""
    c = Canvas(32, 46)
    plank(c, 1, 1, 31, 4, base=3)                               # cornisa
    c.rect(2, 4, 30, 45, WD[0])                                 # fondo
    plank(c, 2, 4, 5, 45)                                       # costados
    plank(c, 27, 4, 30, 45)
    for i, y in enumerate((16, 28, 40)):                       # baldas
        books(c, 5, 27, y, seed=i * 4 + 1)
        plank(c, 5, y, 27, y + 2, base=3)
    c.rect(20, 34, 23, 40, ICE[0]); c.px(21, 35, ICE[2]); c.rect(20, 33, 23, 34, MO[3])  # frasco
    c.rect(22, 9, 24, 16, LU[1]); c.px(22, 7, LU[2]); c.px(22, 8, OX[1])                 # vela
    plank(c, 2, 41, 30, 45, base=1)                             # zocalo
    return c.image()


def shelf_B():
    """libreria alta de la Orden: arco de remate, puertas de reja abiertas, cadena en un grimorio (34 x 54)"""
    c = Canvas(36, 56)
    for x in range(1, 35):                                      # remate en arco
        d = abs(x - 17.5)
        top = int(1 + d * d / 40)
        c.vline(x, top, 7, WD[2])
        c.px(x, top, WD[4])
    c.rect(15, 2, 21, 7, RED); c.px(17, 4, LU[0]); c.px(18, 4, LU[0]); c.px(17, 5, LU[1])  # escudo de la Orden
    c.rect(2, 7, 34, 55, WD[0])
    plank(c, 1, 7, 5, 55, base=2)
    plank(c, 31, 7, 35, 55, base=2)
    for i, y in enumerate((18, 30, 42)):
        books(c, 5, 31, y, seed=i * 5 + 2, max_h=10)
        plank(c, 5, y, 31, y + 2, base=3)
    for y in range(31, 42, 2):                                  # cadena del grimorio prohibido
        c.px(12 + (y // 2) % 2, y, FE[1])
    c.rect(10, 34, 16, 42, SH); c.rect(11, 35, 15, 41, RED_D); c.px(13, 37, ICE[1])  # grimorio con runa
    for y in (8, 54):
        c.hline(2, 34, y, FE[0])
    for x in (2, 33):                                           # herrajes
        for y in (10, 22, 34, 46):
            rivet(c, x, y)
    plank(c, 1, 50, 35, 55, base=1)
    c.rect(6, 45, 30, 50, WD[1])                                # cajon con tirador
    c.hline(6, 30, 45, WD[3]); c.rect(17, 47, 19, 48, FE[1])
    return c.image()


# ------------------------------------------------------------------------------------------------ 2 atril
def lectern_A():
    """atril de madera con un grimorio abierto (18 x 30)"""
    c = Canvas(20, 31)
    for i in range(7):                                          # tablero inclinado
        c.hline(2 + i // 2, 18 - i // 2, 6 + i, WD[3] if i < 2 else WD[2])
    c.rect(3, 3, 17, 7, LU[0]); c.hline(3, 17, 3, LU[1])        # paginas
    c.vline(10, 3, 7, MO[2])
    for x in range(4, 9, 2):
        c.px(x, 5, MO[1]); c.px(x + 8, 5, MO[1])                # renglones
    c.rect(8, 13, 12, 28, WD[2]); c.vline(8, 13, 28, WD[3]); c.vline(11, 13, 28, WD[1])   # pie
    plank(c, 4, 27, 16, 30, base=2)                             # peana
    return c.image()


def lectern_B():
    """atril de hierro y madera con grimorio que brilla en Sal y cinta granate (20 x 34)"""
    c = Canvas(22, 35)
    for i in range(7):
        c.hline(2 + i // 2, 20 - i // 2, 9 + i, WD[2] if i else WD[4])
    c.rect(3, 5, 19, 10, LU[0]); c.hline(3, 19, 5, LU[2]); c.vline(11, 5, 10, MO[2])
    c.px(6, 7, ICE[1]); c.px(7, 7, ICE[1]); c.px(6, 8, ICE[0]); c.px(15, 7, MO[1]); c.px(16, 8, MO[1])  # runa
    c.vline(13, 10, 19, RED); c.px(13, 19, RED_D)               # cinta de lectura
    c.px(7, 3, ICE[2]); c.px(5, 2, ICE[1]); c.px(9, 1, ICE[1])  # chispas de la Sal
    c.rect(10, 16, 12, 31, FE[1]); c.vline(10, 16, 31, MO[3])   # columna de hierro
    for y in (19, 25):
        c.rect(9, y, 13, y + 1, FE[0])
    for i in range(4):                                          # patas en garra
        c.px(9 - i, 30 + i // 2, FE[1]); c.px(12 + i, 30 + i // 2, FE[1])
    c.hline(4, 18, 33, FE[0])
    return c.image()


# ------------------------------------------------------------------------------------------------ 3 arcon
def chest_A():
    """arcon de tablas con flejes de hierro y candado (26 x 16)"""
    c = Canvas(28, 17)
    plank(c, 1, 2, 27, 6, base=3)                               # tapa
    c.hline(2, 26, 1, WD[4])
    plank(c, 2, 6, 26, 16, base=2)
    c.hline(2, 26, 9, WD[1])
    for x in (5, 21):                                           # flejes
        c.rect(x, 1, x + 2, 16, FE[1]); c.vline(x, 1, 16, MO[3])
        rivet(c, x + 1, 4); rivet(c, x + 1, 13)
    c.rect(12, 6, 16, 10, FE[1]); c.px(13, 8, CON); c.px(14, 7, OX[1])   # candado
    return c.image()


def chest_B():
    """arcon de la Orden: tapa abovedada, esquinas de hierro con oxido, pano granate encima (30 x 20)"""
    c = Canvas(32, 21)
    for x in range(1, 31):                                      # tapa curva
        d = abs(x - 15.5)
        top = int(1 + d * d / 70)
        c.vline(x, top, 8, WD[3] if top < 3 else WD[2])
        c.px(x, top, WD[4])
    plank(c, 2, 8, 30, 20, base=2)
    for y in (12, 16):
        c.hline(3, 29, y, WD[1])
    c.hline(1, 31, 8, FE[1])
    for (x, y) in ((2, 8), (27, 8), (2, 16), (27, 16)):        # esquineras
        c.rect(x, y, x + 3, y + 4, FE[1]); c.px(x + 1, y + 1, OX[1])
    c.rect(13, 8, 19, 13, FE[1]); c.rect(15, 10, 17, 12, ICE[0]); c.px(15, 10, ICE[2])   # cerradura de Sal
    for i, x in enumerate(range(6, 13)):                        # pano caido por un lado
        c.vline(x, 1 + int(abs(x - 15.5) ** 2 / 70), 4 + i // 2, RED)
    c.vline(6, 2, 7, RED_D)
    return c.image()


# ------------------------------------------------------------------------------------------------ 4 armero
def halberd_px(c, x, top, bot, blade=True):
    c.vline(x, top + 6, bot, WD[2]); c.vline(x + 1, top + 6, bot, WD[1])
    if blade:
        c.rect(x - 2, top + 2, x + 4, top + 6, ST[5]); c.vline(x - 2, top + 2, top + 6, LU[1])
        c.px(x, top, ST[5]); c.px(x, top + 1, ST[5]); c.px(x + 1, top + 1, ST[4])
        c.rect(x + 2, top + 3, x + 4, top + 5, ST[3])


def rack_A():
    """armero de pared con dos alabardas y una lanza (28 x 46)"""
    c = Canvas(30, 48)
    plank(c, 2, 8, 28, 11, base=3)                              # travesano alto con muescas
    plank(c, 2, 36, 28, 39, base=3)                             # travesano bajo
    plank(c, 3, 39, 27, 47, base=1)                             # caja del suelo
    for x in (6, 14):
        halberd_px(c, x, 1, 44)
    c.vline(22, 3, 44, WD[3]); c.px(22, 1, ST[5]); c.px(22, 2, ST[5]); c.px(21, 2, ST[4]); c.px(23, 2, ST[4])
    for x in (6, 14, 22):                                       # abrazaderas
        c.rect(x - 1, 8, x + 3, 11, FE[1])
    return c.image()


def rack_B():
    """armero de la guardia: alabardas, escudo con el emblema y yelmo de capucha colgado (34 x 50)"""
    c = Canvas(36, 52)
    plank(c, 1, 4, 35, 7, base=3)
    c.rect(2, 7, 34, 46, WD[0])                                 # tablero de fondo
    for y in range(9, 46, 6):
        c.hline(3, 33, y, WD[1])
    plank(c, 1, 46, 35, 51, base=1)
    for x in (5, 29):
        halberd_px(c, x, 0, 49)
        c.rect(x - 1, 12, x + 3, 14, FE[1])
    c.rect(11, 12, 25, 30, ST[3])                               # escudo
    for y in range(12, 30):
        w = 7 - max(0, (y - 22)) * 7 // 8
        c.hline(18 - w, 18 + w, y, RED if y > 13 else ST[4])
    c.vline(18, 14, 29, LU[0]); c.hline(14, 23, 19, LU[0])      # cruz de la Orden
    c.hline(11, 25, 12, FE[1])
    c.rect(14, 34, 22, 40, MU[1]); c.hline(14, 22, 34, MU[2])   # capucha verde de guardia colgada
    c.rect(15, 40, 21, 43, MU[0]); c.rect(16, 36, 20, 39, SH)
    c.px(17, 37, LU[2]); c.px(19, 37, LU[2])
    c.vline(18, 31, 34, FE[1])                                  # gancho
    return c.image()


# ------------------------------------------------------------------------------------------------ 5 sitial
def throne_A():
    """sitial de madera de respaldo alto con cojin rojo (20 x 38)"""
    c = Canvas(22, 39)
    plank(c, 3, 2, 19, 25, base=2)                              # respaldo
    for x in (7, 11, 15):
        c.vline(x, 5, 23, WD[1])
    c.rect(4, 1, 7, 3, WD[4]); c.rect(15, 1, 18, 3, WD[4])      # remates
    plank(c, 1, 24, 21, 28, base=3)                             # asiento
    c.rect(4, 22, 18, 25, RED); c.hline(4, 18, 22, (150, 50, 50))
    for x in (2, 18):
        plank(c, x, 28, x + 2, 38, base=1)                      # patas
    c.hline(4, 18, 33, WD[1])                                   # travesano
    return c.image()


def throne_B():
    """sitial del maestro: respaldo apuntado como las ventanas de la escuela, tapiz granate, brazos tallados y
    un cristal de Sal en la punta (24 x 44)"""
    c = Canvas(26, 45)
    for x in range(3, 23):                                      # respaldo en arco apuntado
        d = abs(x - 12.5)
        top = int(3 + d * 1.1)
        c.vline(x, top, 28, WD[2])
        c.px(x, top, WD[4])
    c.vline(3, 14, 28, WD[3]); c.vline(22, 14, 28, WD[1])
    for x in range(6, 20):                                      # tapiz
        d = abs(x - 12.5)
        c.vline(x, int(7 + d * 1.1), 25, RED)
    c.vline(12, 10, 24, LU[0]); c.vline(13, 10, 24, LU[0]); c.hline(9, 17, 15, LU[0])     # cruz
    c.rect(12, 1, 14, 4, ICE[1]); c.px(12, 1, ICE[2]); c.px(13, 0, ICE[2])               # cristal de Sal
    plank(c, 1, 27, 25, 31, base=3)                             # asiento
    for x in (1, 21):                                           # brazos con voluta
        plank(c, x, 20, x + 4, 23, base=3)
        c.px(x + (0 if x == 1 else 3), 19, WD[4])
        c.vline(x + 1, 23, 27, WD[2])
    plank(c, 2, 31, 24, 36, base=1)                             # frontal tallado
    for x in range(5, 22, 4):
        c.px(x, 33, WD[3]); c.px(x + 1, 34, WD[0])
    for x in (2, 21):
        plank(c, x, 36, x + 3, 44, base=1)
    return c.image()


PIECES = [
    ("estanteria", "Estantería de grimorios", shelf_A, shelf_B),
    ("atril", "Atril con grimorio", lectern_A, lectern_B),
    ("arcon", "Arcón herrado", chest_A, chest_B),
    ("armero", "Armero de la guardia", rack_A, rack_B),
    ("sitial", "Sitial del maestro", throne_A, throne_B),
]


def font(size):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(ims):
    """hoja de muestras: una fila por pieza (A y B), x4, con nombres"""
    k = 4
    cw = max(max(a.width, b.width) for a, b in ims.values()) * k + 40
    rh = max(max(a.height, b.height) for a, b in ims.values()) * k + 60
    W, H = 300 + cw * 2, 70 + rh * len(ims)
    o = Image.new("RGB", (W, H), (36, 26, 28))
    d = ImageDraw.Draw(o)
    f, fb = font(22), font(30)
    d.text((20, 18), "Mobiliario del castillo: elige A o B de cada pieza", font=fb, fill=(238, 220, 176))
    d.text((300 + cw // 2 - 70, 52), "A · sobria", font=f, fill=(204, 170, 128))
    d.text((300 + cw + cw // 2 - 90, 52), "B · de la Orden", font=f, fill=(204, 170, 128))
    for i, (key, (a, b)) in enumerate(ims.items()):
        y0 = 70 + i * rh
        if i % 2:
            d.rectangle([0, y0, W, y0 + rh], fill=(42, 31, 32))
        name = next(n for kk, n, *_ in PIECES if kk == key)
        d.text((20, y0 + rh // 2 - 30), f"{i + 1}. {name}", font=f, fill=(238, 220, 176))
        d.text((20, y0 + rh // 2), f"A {a.width}x{a.height} · B {b.width}x{b.height} px", font=font(17),
               fill=(160, 130, 100))
        for j, im in enumerate((a, b)):
            big = im.resize((im.width * k, im.height * k), Image.NEAREST)
            x = 300 + j * cw + (cw - big.width) // 2
            y = y0 + rh - 30 - big.height
            d.line([300 + j * cw + 20, y0 + rh - 29, 300 + (j + 1) * cw - 20, y0 + rh - 29], fill=(90, 70, 60),
                   width=3)
            o.paste(big, (x, y), big)
    return o


def scale_view(ims):
    """todas las piezas sobre el muro y el suelo del nivel, con Halbert y el guardia para la escala (x3)"""
    kit = ROOT / "assets" / "environment" / "claustro_px"
    W, H = 470, 110
    bg = Image.open(kit / "bg_mid.png").convert("RGBA")
    bg = bg.resize((bg.width // 4, bg.height // 4), Image.NEAREST).crop((0, 140, W, 140 + H))
    o = Image.new("RGBA", (W, H), (40, 28, 30, 255))
    o.alpha_composite(bg)
    tiles = Image.open(kit / "tiles.png").convert("RGBA")
    tiles = tiles.resize((tiles.width // 4, tiles.height // 4), Image.NEAREST)
    floor = H - 12
    for x in range(0, W, 16):
        o.alpha_composite(tiles.crop((0, 0, 16, 16)), (x, floor))
    hal = Image.open(ROOT / "assets" / "characters" / "halbert" / "halbert_idle.png").convert("RGBA")
    import json
    m = json.loads((ROOT / "assets" / "characters" / "halbert" / "halbert_side.json").read_text())
    cw, ch = m["cell"][0] // 4, m["cell"][1] // 4
    hal = hal.resize((hal.width // 4, hal.height // 4), Image.NEAREST).crop((0, 0, cw, ch))
    gua = Image.open(ROOT / "art" / "pixel" / "guardia" / "guardia_ref.png").convert("RGBA")
    x = 6
    row = [("hal", hal), ("A", None)]
    o.alpha_composite(hal, (x - 14, floor - ch + 4))
    x += 34
    for key, (a, b) in ims.items():
        for im in (a, b):
            o.alpha_composite(im, (x, floor - im.height + 1))
            x += im.width + 6
    o.alpha_composite(gua, (W - 62, floor - gua.height + 1))
    return o.resize((W * 3, H * 3), Image.NEAREST)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ims = {}
    for key, _name, fa, fb in PIECES:
        a, b = fa(), fb()
        for tag, im in (("A", a), ("B", b)):
            im.save(OUT / f"{key}_{tag}.png")
            im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / f"{key}_{tag}_x4.png")
        ims[key] = (a, b)
    sheet(ims).save(CAP / "mobiliario_muestras.png")
    scale_view(ims).save(CAP / "mobiliario_escala.png")
    print("ok", {k: (a.size, b.size) for k, (a, b) in ims.items()})


if __name__ == "__main__":
    main()
