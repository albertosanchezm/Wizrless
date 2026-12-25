"""Piezas provisionales de la escuela (data/levels/escuela_fase1.json): puerta de canto, toneles, hornos, pilas,
pizarra, tapiz, ventanal y los objetos de los muros falsos. Paleta Castillo, pixel nativo; se guardan x4 en
assets/props/escuela/.

    python tools/artgen/pixel/escuela_piezas.py
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from castle_palette import ramp  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / "assets/props/escuela"
K = (20, 12, 12)
P, M, A, H, L, X = (ramp(n) for n in ("piedra", "madera", "argamasa", "hierro", "luz", "oxido"))
V = ramp("musgo")
ROJO = ramp("estandarte")[0]
S = ramp("sombra_profunda")[0]


def lienzo(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def guarda(im, nombre):
    OUT.mkdir(parents=True, exist_ok=True)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / (nombre + ".png"))


def puerta():
    im, d = lienzo(16, 80)
    d.rectangle([2, 0, 13, 79], fill=M[2], outline=K)
    d.line([5, 1, 5, 78], fill=M[1])
    d.line([9, 1, 9, 78], fill=M[1])
    d.line([3, 1, 3, 78], fill=M[3])
    for y in (8, 38, 68):
        d.rectangle([1, y, 14, y + 4], fill=H[0], outline=K)
        d.line([2, y + 1, 13, y + 1], fill=H[1])
        d.point([(4, y + 2), (11, y + 2)], fill=X[1])
    return im


def tonel():
    im, d = lienzo(64, 48)
    d.rounded_rectangle([1, 2, 62, 46], 9, fill=M[2], outline=K)
    for y in range(8, 46, 7):
        d.line([3, y, 60, y], fill=M[1])
        d.line([3, y + 1, 60, y + 1], fill=M[3])
    d.line([9, 3, 54, 3], fill=M[4])
    for x in (10, 29, 49):
        d.rectangle([x, 2, x + 4, 46], fill=H[0])
        d.line([x + 1, 3, x + 1, 45], fill=H[1])
    d.ellipse([38, 20, 43, 25], fill=M[0], outline=K)
    return im


def horno(encendido):
    im, d = lienzo(64, 72)
    d.rectangle([2, 10, 61, 71], fill=P[1], outline=K)
    d.rectangle([12, 0, 51, 10], fill=P[1], outline=K)
    for j, y in enumerate(range(10, 71, 10)):
        d.line([3, y, 60, y], fill=P[0])
        for x in range(8 + 8 * (j % 2), 60, 16):
            d.line([x, y, x, y + 9], fill=P[0])
        d.line([3, y + 1, 60, y + 1], fill=P[2])
    d.pieslice([13, 24, 50, 62], 180, 360, fill=P[3], outline=K)
    d.rectangle([13, 43, 50, 71], fill=P[3])
    d.pieslice([17, 28, 46, 58], 180, 360, fill=S)
    d.rectangle([17, 43, 46, 70], fill=S)
    if encendido:
        r = random.Random(4)
        for x in range(19, 45, 3):
            h = r.randint(8, 19)
            d.polygon([(x - 2, 70), (x + 1, 70 - h), (x + 4, 70)], fill=X[1])
            d.polygon([(x - 1, 70), (x + 1, 70 - h // 2), (x + 3, 70)], fill=L[1])
    else:
        d.rectangle([18, 67, 45, 70], fill=A[1])
        d.line([18, 67, 45, 67], fill=A[2])
    return im


def pila():
    im, d = lienzo(48, 30)
    d.rectangle([18, 12, 29, 29], fill=P[1], outline=K)
    d.polygon([(1, 3), (46, 3), (40, 15), (7, 15)], fill=P[2], outline=K)
    d.line([2, 4, 45, 4], fill=P[4])
    d.line([6, 6, 41, 6], fill=(96, 122, 128))
    return im


def pizarra():
    im, d = lienzo(64, 44)
    d.rectangle([0, 0, 63, 33], fill=M[2], outline=K)
    d.rectangle([3, 3, 60, 30], fill=(38, 44, 40))
    c = (150, 150, 136)
    d.ellipse([8, 8, 24, 24], outline=c)
    d.polygon([(16, 9), (9, 21), (23, 21)], outline=c)
    for y in (9, 14, 19, 24):
        d.line([31, y, 54 - (y % 3) * 4, y], fill=c)
    d.line([8, 34, 4, 43], fill=M[1], width=2)
    d.line([55, 34, 59, 43], fill=M[1], width=2)
    return im


def tapiz():
    im, d = lienzo(44, 76)
    d.line([0, 1, 43, 1], fill=M[3], width=3)
    d.polygon([(3, 3), (40, 3), (40, 66), (21, 75), (3, 66)], fill=ROJO, outline=K)
    d.line([6, 5, 6, 65], fill=X[1])
    d.line([37, 5, 37, 65], fill=X[1])
    d.ellipse([12, 22, 31, 41], outline=L[0], width=2)
    d.polygon([(21, 25), (27, 37), (16, 37)], outline=L[0])
    return im


def ventanal():
    im, d = lienzo(40, 80)
    d.pieslice([0, 0, 39, 39], 180, 360, fill=P[2], outline=K)
    d.rectangle([0, 19, 39, 79], fill=P[2], outline=K)
    d.rectangle([1, 19, 38, 21], fill=P[2])
    d.pieslice([4, 4, 35, 36], 180, 360, fill=(30, 34, 56))
    d.rectangle([4, 20, 35, 73], fill=(30, 34, 56))
    r = random.Random(2)
    for _ in range(16):
        d.point((r.randint(7, 32), r.randint(9, 50)), fill=(170, 176, 200))
    d.rectangle([4, 62, 35, 73], fill=(22, 20, 32))
    d.rectangle([12, 54, 16, 62], fill=(22, 20, 32))
    d.line([19, 4, 19, 73], fill=H[0], width=2)
    for y in (24, 48):
        d.line([4, y, 35, y], fill=H[0])
    d.rectangle([0, 74, 39, 79], fill=P[3], outline=K)
    return im


def fragmento(claro, medio, oscuro):
    im, d = lienzo(16, 20)
    d.polygon([(8, 0), (14, 7), (10, 19), (3, 13), (2, 6)], fill=medio, outline=K)
    d.polygon([(8, 2), (8, 11), (4, 8)], fill=claro)
    d.polygon([(9, 11), (12, 8), (10, 16)], fill=oscuro)
    return im


def carta():
    im, d = lienzo(16, 20)
    d.rectangle([1, 0, 14, 19], fill=L[1], outline=K)
    d.rectangle([3, 2, 12, 17], outline=X[1])
    d.polygon([(8, 5), (11, 10), (8, 14), (5, 10)], fill=(108, 78, 160), outline=K)
    return im


def pagina():
    im, d = lienzo(16, 20)
    d.polygon([(1, 1), (13, 0), (14, 15), (11, 19), (2, 18)], fill=L[0], outline=K)
    for y in range(4, 16, 3):
        d.line([4, y, 11 - (y % 2) * 2, y], fill=M[1])
    d.rectangle([9, 14, 11, 16], fill=ROJO)
    return im


def seto():
    im, d = lienzo(80, 36)
    r = random.Random(5)
    d.rounded_rectangle([1, 6, 78, 35], 7, fill=V[0], outline=K)
    for _ in range(150):
        x, y = r.randint(3, 75), r.randint(7, 32)
        d.line([x, y, x + 1, y], fill=V[2] if y < 14 else V[1] if y < 24 else K)
    for x in range(6, 76, 9):
        d.ellipse([x - 5, 2, x + 5, 11], fill=V[1])
        d.arc([x - 5, 2, x + 5, 11], 200, 320, fill=V[2])
    return im


def bancal():
    im, d = lienzo(80, 30)
    r = random.Random(8)
    d.rectangle([1, 20, 78, 29], fill=M[2], outline=K)
    d.line([2, 21, 77, 21], fill=M[4])
    d.line([2, 25, 77, 25], fill=M[1])
    d.rectangle([4, 17, 75, 20], fill=A[0])
    for i, x in enumerate(range(9, 74, 8)):
        h = r.randint(7, 13)
        d.line([x, 18, x, 18 - h], fill=V[1])
        for y in range(18 - h, 16, 3):
            d.line([x - 3, y - 1, x, y + 1], fill=V[2])
            d.line([x + 3, y - 1, x, y + 1], fill=V[1])
        if i % 3 == 0:
            d.rectangle([x - 1, 16 - h, x + 1, 18 - h], fill=(108, 78, 160))
    return im


def farol():
    im, d = lienzo(20, 64)
    d.rectangle([9, 18, 11, 62], fill=H[0], outline=K)
    d.line([10, 19, 10, 61], fill=H[1])
    d.rectangle([5, 60, 15, 63], fill=P[3], outline=K)
    d.polygon([(10, 0), (17, 5), (3, 5)], fill=H[1], outline=K)
    d.rectangle([4, 5, 16, 18], fill=X[1], outline=K)
    d.rectangle([7, 8, 13, 17], fill=L[1])
    d.line([10, 6, 10, 17], fill=L[2])
    d.line([10, 5, 10, 7], fill=K)
    return im


if __name__ == "__main__":
    for n, im in {"puerta": puerta(), "tonel": tonel(), "horno": horno(True), "horno_apagado": horno(False), "pila": pila(),
                  "pizarra": pizarra(), "tapiz": tapiz(), "ventanal": ventanal(), "carta": carta(), "pagina": pagina(),
                  "seto": seto(), "bancal": bancal(), "farol": farol(),
                  "fragmento_vida": fragmento((255, 190, 180), (190, 40, 48), (110, 18, 34)),
                  "fragmento_magia": fragmento((200, 230, 255), (62, 120, 214), (30, 56, 130))}.items():
        guarda(im, n)
