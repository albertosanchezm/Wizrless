"""Puerta de madera vista de canto, en el grueso del muro (scenes/props/puerta.tscn), a pixel de juego y guardada x4.

El nivel se ve de lado y Halbert cruza el muro de izquierda a derecha: cerrada, de la puerta solo se ve el canto de la
hoja, atravesada en el paso. Celda de 48x64 px: las 3 casillas de ancho del paso y las 4 de alto que quedan bajo el
dintel (la quinta es muro del nivel, lo pone puerta.gd).

- puerta_marco.png (48x64): cerco de madera en la pared del fondo del paso (poste, cabecero bajo el dintel) y umbral.
- puerta_madera.png (6 fotogramas de 48x64): cerrada (0), el canto: tablas, zunchos de hierro y anillas a los dos
  lados. Al abrirse gira sobre la jamba del fondo hacia la derecha: el canto se corre y asoma la cara de tablas, que
  queda pegada a la pared del fondo (5).
- puerta_boton.png (2 fotogramas de 12x18): boton de laton en su placa de hierro, fuera (0) y hundido (1).
- puerta_brillo.png (16x16): brillo del boton cuando se puede pulsar.
- tecla_f.png (13x14): la tecla que lo pulsa; sale sobre Halbert cuando esta al lado.

  python tools/artgen/pixel/puerta.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets" / "props" / "escuela"

CONT = (20, 12, 12)
M0, M1, M2, M3 = (44, 27, 20), (70, 43, 29), (96, 61, 39), (128, 86, 54)       # madera, apagada como los muebles
C0, C1, C2 = (32, 22, 19), (48, 33, 27), (66, 47, 37)                          # cerco, al fondo del paso
H0, H1, H2 = (38, 36, 40), (66, 64, 70), (104, 101, 106)                       # hierro
L0, L1, L2, L3 = (84, 52, 20), (142, 96, 36), (194, 146, 62), (240, 206, 122)  # laton
P0, P1, P2 = (46, 38, 36), (74, 62, 56), (100, 86, 76)                         # piedra del umbral
W, H = 48, 64
X = 16             # donde esta el canto cerrado
GRUESO = 9
ALTO = 4           # por donde empieza la hoja, bajo el cabecero
ZUNCHOS = (12, 32, 52)
MANO = 38          # alto de las anillas


def marco():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((X - 3, 0, X + GRUESO + 2, H - 3), fill=C1, outline=CONT)        # poste del fondo
    d.line((X - 2, 1, X - 2, H - 4), fill=C2)
    d.line((X + GRUESO + 1, 1, X + GRUESO + 1, H - 4), fill=C0)
    d.rectangle((X - 5, 0, X + GRUESO + 4, ALTO - 1), fill=C2, outline=CONT)     # cabecero, pegado al dintel
    d.line((X - 4, 1, X + GRUESO + 3, 1), fill=M2)
    d.rectangle((X - 5, H - 3, X + GRUESO + 4, H - 1), fill=P1, outline=CONT)    # umbral
    d.line((X - 4, H - 2, X + GRUESO + 3, H - 2), fill=P2)
    return im


def anilla(d, x, y, lado):
    """anilla que cuelga, de perfil: asoma del canto por ese lado"""
    d.point((x, y), fill=H2)
    d.line((x + lado, y, x + lado, y + 5), fill=H2)
    d.line((x + 2 * lado, y, x + 2 * lado, y + 6), fill=CONT)
    d.line((x, y + 6, x + lado, y + 6), fill=H1)


def canto(d, x, w, anillas):
    """canto de la hoja: el testero de las tablas, con zunchos"""
    y0, y1 = ALTO, H - 3
    d.rectangle((x, y0, x + w - 1, y1), fill=M1, outline=CONT)
    d.line((x + 1, y0 + 1, x + 1, y1 - 1), fill=M3)
    if w >= 6:
        d.line((x + 2, y0 + 1, x + 2, y1 - 1), fill=M2)
        d.line((x + w // 2, y0 + 1, x + w // 2, y1 - 1), fill=M0)                # las dos capas de tablas
        d.line((x + w - 2, y0 + 1, x + w - 2, y1 - 1), fill=M0)
        for y in range(y0 + 5, y1 - 2, 11):                                     # veta
            d.point((x + 3, y), fill=M0)
            d.point((x + w - 4, y + 6), fill=M2)
    for y in ZUNCHOS:
        d.rectangle((x - (1 if w >= 6 else 0), y, x + w - (0 if w >= 6 else 1), y + 3), fill=H1, outline=CONT)
        d.line((x, y + 1, x + w - 1, y + 1), fill=H2)
        if w >= 6:
            d.point((x + w // 2, y + 2), fill=H0)
    if anillas:
        anilla(d, x - 1, MANO, -1)
        anilla(d, x + w, MANO, 1)


def hoja(cara, w):
    """cara: ancho visto de la cara (0 cerrada); w: grueso visto del canto"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if cara:
        x0, x1, y0, y1 = X + 2, X + 1 + cara, ALTO, H - 3
        d.rectangle((x0, y0, x1, y1), fill=M1, outline=CONT)
        tabla = max(3, round(cara / 4))
        for k, x in enumerate(range(x0 + 1, x1 + 1)):
            c = M0 if k % tabla == tabla - 1 else (M2 if k % tabla == 0 and cara > 8 else M1)
            d.line((x, y0 + 1, x, y1 - 1), fill=c)
        d.rectangle((x0 + 1, y0 + 1, x1, y0 + 2), fill=M0)                       # sombra del cabecero
        for y in ZUNCHOS:
            d.rectangle((x0, y, x1, y + 3), fill=H0)
            d.line((x0, y + 1, x1, y + 1), fill=H1)
            for x in range(x0 + 3, x1 - 1, 6):
                d.point((x, y + 2), fill=H2)
        if cara >= 14:
            cx = x1 - 4
            d.ellipse((cx - 2, MANO, cx + 2, MANO + 5), outline=H2)
            d.point((cx, MANO), fill=H1)
        canto(d, x1, w, False)
    else:
        canto(d, X, w, True)
    return im


def boton(dentro):
    im = Image.new("RGBA", (12, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, 10, 17), fill=H0, outline=CONT)
    d.line((2, 1, 9, 1), fill=H2)
    d.line((2, 1, 2, 16), fill=H1)
    for x, y in ((3, 3), (8, 3), (3, 14), (8, 14)):
        d.point((x, y), fill=H2)
    d.ellipse((2, 5, 9, 12), fill=CONT)
    if dentro:
        d.ellipse((3, 6, 8, 11), fill=L0)
        d.line((5, 10, 6, 10), fill=L1)
    else:
        d.ellipse((2, 4, 9, 11), fill=L1, outline=CONT)
        d.rectangle((4, 5, 7, 8), fill=L2)
        d.line((4, 6, 5, 6), fill=L3)
        d.line((4, 10, 7, 10), fill=L0)
    return im


def brillo():
    n = 16
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    for y in range(n):
        for x in range(n):
            r = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            im.putpixel((x, y), (255, 214, 150, int(200 * max(0.0, 1 - r / 8.0) ** 1.6)))
    return im


def tecla():
    im = Image.new("RGBA", (13, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, 11, 13), fill=CONT)
    d.rectangle((0, 1, 12, 12), fill=CONT)
    d.rectangle((1, 1, 11, 12), fill=(146, 134, 122))
    d.rectangle((1, 1, 11, 10), fill=(232, 224, 208))
    d.line((2, 1, 10, 1), fill=(255, 250, 238))
    d.rectangle((4, 3, 5, 9), fill=CONT)
    d.rectangle((4, 6, 7, 6), fill=CONT)
    d.rectangle((4, 3, 8, 4), fill=CONT)
    return im


def guarda(im, nombre):
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / nombre)


def tira(ims):
    t = Image.new("RGBA", (ims[0].width * len(ims), ims[0].height), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        t.paste(im, (k * im.width, 0))
    return t


def main():
    guarda(marco(), "puerta_marco.png")
    guarda(tira([hoja(c, w) for c, w in ((0, GRUESO), (6, 8), (12, 7), (18, 5), (23, 4), (25, 3))]), "puerta_madera.png")
    guarda(tira([boton(False), boton(True)]), "puerta_boton.png")
    guarda(brillo(), "puerta_brillo.png")
    guarda(tecla(), "tecla_f.png")


if __name__ == "__main__":
    main()
