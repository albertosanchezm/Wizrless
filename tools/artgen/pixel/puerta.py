"""Puerta de madera con marco de piedra en arco (scenes/props/puerta.tscn), a pixel de juego y guardada x4.

- puerta_marco.png (48x80): jambas de sillares, arco rebajado de dovelas y timpano de piedra encima (macizo: el paso
  queda de 4 casillas de alto), en la gama de los fondos P1. Por dentro del arco, transparente.
- puerta_madera.png (6 fotogramas de 48x80): la hoja vista de frente, de tablas con dos herrajes, tirador de anilla
  y bisagras a la izquierda; al abrirse gira sobre las bisagras hacia el que mira y se queda de canto contra la
  jamba (fotograma 5).
- puerta_brillo.png (12x12): brillo suave del tirador cuando Halbert puede abrirla (sin textos).

  python tools/artgen/pixel/puerta.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets" / "props" / "escuela"

CONT = (20, 12, 12)
P0, P1, P2, P3 = (46, 38, 36), (66, 56, 52), (88, 76, 68), (112, 98, 86)       # piedra (gama P1)
M0, M1, M2, M3 = (60, 32, 18), (92, 52, 28), (124, 74, 38), (156, 100, 54)     # madera de la hoja
H0, H1 = (40, 38, 42), (92, 90, 96)                                            # hierro
W, H = 48, 80
JAMBA = 6
ARCO = 14          # alto del arco (de la imposta a la clave)
TOPE = 6           # piedra del timpano por encima de la clave


def intrados(x):
    """y del intrados del arco en la columna x (dentro de la luz)"""
    a = (W - 2 * JAMBA) / 2
    t = (x - JAMBA - a) / a
    return TOPE + ARCO * (t * t)


def marco():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in range(W):
        dentro = JAMBA <= x < W - JAMBA
        y1 = int(intrados(x)) if dentro else H
        if y1 > 0:
            d.line((x, 0, x, y1 - 1), fill=P1)
    # sillares de las jambas
    for x0 in (0, W - JAMBA):
        for k, y in enumerate(range(TOPE + ARCO, H, 9)):
            d.rectangle((x0, y, x0 + JAMBA - 1, min(H - 1, y + 8)), fill=P2 if k % 2 else P1, outline=CONT)
            d.line((x0 + 1, y + 1, x0 + JAMBA - 2, y + 1), fill=P3)
    # dovelas del arco
    for x in range(JAMBA - 2, W - JAMBA + 2):
        yi = int(intrados(min(max(x, JAMBA), W - JAMBA - 1)))
        d.line((x, yi - 5, x, yi - 1), fill=P2)
        d.point((x, yi - 5), fill=P3)
    for x in range(JAMBA, W - JAMBA, 5):
        yi = int(intrados(x))
        d.line((x, yi - 6, x, yi - 1), fill=CONT)
    for x in range(JAMBA, W - JAMBA):
        d.point((x, int(intrados(x))), fill=CONT)
    d.line((0, 0, W - 1, 0), fill=CONT)
    # impostas
    for x0 in (0, W - JAMBA - 2):
        d.rectangle((x0, TOPE + ARCO - 2, x0 + JAMBA + 1, TOPE + ARCO), fill=P3, outline=CONT)
    return im


def hoja(ancho, sombra):
    """hoja de ancho px desde la bisagra (x = JAMBA); sombra 0..1 la oscurece al girar"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1 = JAMBA, JAMBA + max(ancho, 2) - 1
    def osc(c):
        return tuple(int(v * (1 - 0.45 * sombra)) for v in c)
    for x in range(x0, x1 + 1):
        # la hoja sigue el arco por arriba mientras esta cerrada; al girar, su canto superior baja con el giro
        xr = JAMBA + (x - x0) * (W - 2 * JAMBA) / max(ancho, 1)
        top = int(intrados(min(xr, W - JAMBA - 1))) + 1
        d.line((x, top, x, H - 1), fill=osc(M1))
    if ancho >= 6:
        for x in range(x0 + 6, x1, 6):
            d.line((x, TOPE + 4, x, H - 2), fill=osc(M0))
        d.line((x0 + 1, TOPE + ARCO, x0 + 1, H - 2), fill=osc(M3))
        for y in (TOPE + ARCO + 8, H - 14):                       # herrajes
            d.rectangle((x0, y, x1, y + 2), fill=osc(H0))
            d.line((x0, y, x1, y), fill=osc(H1))
        if ancho > 20:                                           # tirador de anilla
            cx, cy = x1 - 7, H // 2 + 4
            d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), outline=osc(H1))
            d.point((cx, cy - 3), fill=osc(H0))
    # canto de la hoja (grueso de las tablas) en el lado libre, con su filo de luz
    d.rectangle((x1 - 1, TOPE + ARCO // 2, x1 + 2, H - 1), fill=osc(M2), outline=CONT)
    d.line((x1 + 1, TOPE + ARCO // 2 + 1, x1 + 1, H - 2), fill=M3)
    d.line((x0, H - 1, x1, H - 1), fill=CONT)
    d.line((x0, TOPE + ARCO // 2, x0, H - 1), fill=CONT)
    return im


# lo que se ve por el hueco abierto de cada puerta: el fondo de la sala de al lado (webp, 16 px por casilla) desde
# su columna x0 y su fila y0 en px nativos, mas la sombra del grueso del muro y el suelo
HUECOS = {"N1-N2": ("assets/environment/escuela_hd/n2_p1.webp", 66, 128)}   # tramo liso, sin puertas pintadas


def hueco(fondo, x0, y0):
    """lo que se ve por el hueco con la puerta abierta: la pared P1 de la sala de al lado (su fondo, alineado),
    con la sombra del grueso del muro en el derrame (izquierda y bajo el arco) y el suelo"""
    src = Image.open(fondo).convert("RGBA")
    im = src.crop((x0, y0, x0 + W, y0 + H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            k = 1.0
            k *= 0.45 + 0.55 * min(1.0, max(0.0, (x - JAMBA) / 14.0))          # derrame: sombra del muro
            k *= 0.55 + 0.45 * min(1.0, max(0.0, (y - TOPE - ARCO) / 12.0))   # bajo el arco
            px[x, y] = (int(r * k), int(g * k), int(b * k), 255)
    d = ImageDraw.Draw(im)
    d.line((JAMBA, JAMBA, JAMBA, H - 1), fill=(12, 9, 10))
    d.rectangle((0, H - 3, W - 1, H - 1), fill=(70, 58, 50))                  # suelo que sigue
    d.line((0, H - 3, W - 1, H - 3), fill=(110, 94, 80))
    return im


def brillo():
    im = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
    for y in range(12):
        for x in range(12):
            r = ((x - 5.5) ** 2 + (y - 5.5) ** 2) ** 0.5
            a = max(0.0, 1 - r / 6.0) ** 1.6
            im.putpixel((x, y), (255, 214, 150, int(200 * a)))
    return im


def main():
    marco().resize((W * 4, H * 4), Image.NEAREST).save(OUT / "puerta_marco.png")
    # abierta (ultimo fotograma) queda en escorzo de 7 px contra la jamba: tablas, herrajes y canto con luz
    anchos = [36, 30, 22, 14, 9, 7]
    hojas = Image.new("RGBA", (W * len(anchos), H), (0, 0, 0, 0))
    for k, a in enumerate(anchos):
        hojas.alpha_composite(hoja(a, 0.3 * k / (len(anchos) - 1)), (W * k, 0))
    hojas.resize((hojas.width * 4, H * 4), Image.NEAREST).save(OUT / "puerta_madera.png")
    brillo().resize((48, 48), Image.NEAREST).save(OUT / "puerta_brillo.png")
    for pid, (fondo, x0, y0) in HUECOS.items():
        hueco(ROOT / fondo, x0, y0).resize((W * 4, H * 4), Image.NEAREST).save(OUT / ("puerta_hueco_%s.png" % pid))
    print("puerta_marco.png, puerta_madera.png (%d fotogramas), puerta_brillo.png" % len(anchos))


if __name__ == "__main__":
    main()
