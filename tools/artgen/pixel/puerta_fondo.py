"""Puerta de la pared del fondo que lleva a otra sala (scenes/props/puerta_fondo.tscn) y su llave, a pixel de juego y
guardadas x4 en assets/props/escuela/.

- puerta_fondo.png (4 fotogramas de 46x74): del mismo corte que las puertas de celda pintadas en N2 (fondo_p1.py,
  puerta_celda), pero con zunchos, cerradura de laton y peldano: cerrada (0), girando (1, 2) y abierta (3), con el
  arranque de una escalera en lo oscuro. Llega hasta el suelo.
- llave.png (18x9): la llave de laton que se recoge.
- tecla_llave.png (17x14): sale sobre Halbert, en el sitio de la tecla F, cuando falta la llave.

  python tools/artgen/pixel/puerta_fondo.py
"""
from PIL import Image, ImageDraw

from puerta import CONT, H0, H1, H2, L0, L1, L2, L3, P0, P1, P2, guarda, tira

W, H = 46, 74
X0, X1, Y0, Y1 = 8, 37, 12, 67                   # hueco: la hoja lo llena cerrada
N0, N1, N2, N3 = (46, 28, 20), (66, 41, 28), (88, 56, 37), (112, 74, 48)


def hoja(d, ancho):
    """hoja con las bisagras a la izquierda, vista con ese ancho segun gira"""
    x1 = X0 + ancho - 1
    f = ancho / (X1 - X0 + 1)
    d.rectangle((X0, Y0, x1, Y1), fill=N2 if f > 0.9 else N1, outline=CONT)
    for k in range(1, 5):
        x = X0 + round(k * 6 * f)
        d.line((x, Y0 + 1, x, Y1 - 1), fill=N0)
        if f > 0.5:
            d.line((x + 1, Y0 + 1, x + 1, Y1 - 1), fill=N3 if f > 0.9 else N2)
    for y in (Y0 + 7, Y1 - 13):                                       # zunchos
        d.rectangle((X0, y, x1, y + 4), fill=H0, outline=CONT)
        d.line((X0 + 1, y + 1, x1 - 1, y + 1), fill=H1)
        for k in range(1, 5):
            d.point((X0 + round(k * 6 * f) - 2, y + 2), fill=H2)
    if f > 0.4:                                                       # cerradura y anilla
        c = X0 + round(24 * f)
        a = 3 if f > 0.9 else 2
        y = (Y0 + Y1) // 2
        d.rectangle((c - a, y - 2, c + a, y + 8), fill=L1, outline=CONT)
        d.line((c - a + 1, y - 1, c + a - 1, y - 1), fill=L3)
        d.line((c + a - 1, y, c + a - 1, y + 7), fill=L2)
        d.rectangle((c, y + 2, c, y + 5), fill=CONT)
        d.point((c - 1, y + 2), fill=CONT)


def puerta(ancho):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 5, W - 2, H - 5), fill=P1, outline=CONT)          # jambas de sillar
    for k, y in enumerate(range(5, H - 5, 11)):
        for x in (1, X1 + 1):
            d.rectangle((x, y, x + 7, min(y + 11, H - 5)), fill=P1 if k % 2 else P0, outline=CONT)
            d.line((x + 1, y + 1, x + 6, y + 1), fill=P2)
    d.rectangle((0, 1, W - 1, 9), fill=P1, outline=CONT)              # dintel, con la marca de los Fundadores
    d.line((1, 2, W - 2, 2), fill=P2)
    d.ellipse((W // 2 - 4, 1, W // 2 + 3, 8), fill=L1, outline=CONT)
    d.point((W // 2 - 1, 3), fill=L3)
    d.point((W // 2, 4), fill=L2)
    d.rectangle((X0 - 1, Y0 - 2, X1 + 1, Y1 + 1), fill=(12, 9, 11))   # hueco
    for k in range(4):                                                # escalera que sube hacia dentro
        y = Y1 - 4 - 6 * k
        d.rectangle((X0 + 2 + 2 * k, y, X1 - 2 - 2 * k, y + 5), fill=[(50, 41, 39), (38, 31, 31), (28, 23, 24), (20, 16, 18)][k])
        d.line((X0 + 2 + 2 * k, y, X1 - 2 - 2 * k, y), fill=[(74, 62, 56), (54, 45, 42), (38, 32, 32), (26, 22, 23)][k])
    if ancho:
        hoja(d, ancho)
    d.rectangle((3, H - 6, W - 4, H - 1), fill=P1, outline=CONT)      # peldano
    d.line((4, H - 5, W - 5, H - 5), fill=P2)
    return im


def llave(k0=L1, k1=L2, k2=L3, cont=CONT):
    im = Image.new("RGBA", (18, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, 8, 8), fill=cont)
    d.ellipse((1, 1, 7, 7), fill=k1)
    d.arc((1, 1, 7, 7), 180, 300, fill=k2)
    d.rectangle((3, 3, 5, 5), fill=(0, 0, 0, 0))
    d.rectangle((8, 2, 17, 6), fill=cont)
    d.line((7, 4, 16, 4), fill=k1)
    d.line((8, 3, 15, 3), fill=k2)
    d.rectangle((12, 5, 17, 8), fill=cont)
    d.line((13, 5, 13, 7), fill=k1)
    d.line((16, 5, 16, 7), fill=k0)
    return im


def tecla_llave():
    im = Image.new("RGBA", (22, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, 20, 13), fill=CONT)
    d.rectangle((0, 1, 21, 12), fill=CONT)
    d.rectangle((1, 1, 20, 12), fill=(58, 50, 50))
    d.rectangle((1, 1, 20, 10), fill=(84, 74, 72))
    im.alpha_composite(llave(), (2, 2))
    return im


if __name__ == "__main__":
    guarda(tira([puerta(30), puerta(20), puerta(9), puerta(0)]), "puerta_fondo.png")
    guarda(llave(), "llave.png")
    guarda(tecla_llave(), "tecla_llave.png")
