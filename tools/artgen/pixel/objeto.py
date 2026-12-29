"""La imagen comun de todo lo que se recoge en el nivel: una esfera de cristal con una luz dentro, en su engaste de oro.
No deja ver que guarda; el contenido sale al cogerla (scripts/props/objeto.gd). A pixel de juego, guardada x4 en
assets/props/escuela/objeto.png.

  python tools/artgen/pixel/objeto.py
"""
import math

from PIL import Image

from puerta import OUT

L = 20
C = 9.5
BORDE = (24, 16, 34, 255)
BRUMA = [(48, 34, 84), (76, 56, 130), (112, 92, 176), (160, 146, 214), (212, 206, 240)]
ORO = [(110, 66, 30), (186, 124, 44), (240, 196, 92)]
LUZ = [(255, 246, 214, 255), (250, 214, 130, 255)]


def dibuja():
    im = Image.new("RGBA", (L, L + 3), (0, 0, 0, 0))
    p = im.load()
    for y in range(L):
        for x in range(L):
            dx, dy = x - C, y - C
            r = math.hypot(dx, dy)
            if r > 9.4:
                continue
            if r > 8.4:
                p[x, y] = BORDE
                continue
            # bruma que gira dentro, mas clara hacia el centro y arriba a la izquierda
            a = math.atan2(dy, dx)
            v = 2.6 - r * 0.22 + 0.9 * math.sin(a * 2 + r * 0.75) - (dx + dy) * 0.07
            p[x, y] = BRUMA[max(0, min(4, int(round(v))))] + (255,)
    for k in range(-4, 5):                                   # estrella de cuatro puntas
        for x, y in ((9 + k, 9), (10 + k, 10), (9, 9 + k), (10, 10 + k)):
            p[x, y] = LUZ[0 if abs(k) < 3 else 1]
    for x, y in ((8, 8), (11, 8), (8, 11), (11, 11)):
        p[x, y] = LUZ[1]
    for x, y in ((5, 3), (6, 3), (4, 4), (5, 4), (3, 5), (4, 5), (3, 6)):      # brillo del cristal
        p[x, y] = (244, 244, 255, 255)
    for x in range(3, 17):                                   # engaste de oro, abrazando la esfera por debajo
        y = int(round(C + math.sqrt(max(0, 81 - (x - C) ** 2))))
        p[x, min(y, L - 1)] = ORO[1] + (255,)
        p[x, min(y, L - 1) - 1] = ORO[2 if x < 10 else 1] + (255,)
        p[x, min(y, L - 1) + 1] = BORDE
    for x in range(7, 13):
        p[x, 20] = ORO[0 if x in (7, 12) else 1] + (255,)
        p[x, 21] = BORDE
    p[9, 21] = p[10, 21] = ORO[2] + (255,)
    p[9, 22] = p[10, 22] = BORDE
    return im


if __name__ == "__main__":
    im = dibuja()
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / "objeto.png")
