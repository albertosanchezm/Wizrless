"""Iconos de la magia de novicio (Dardo y Descarga): 32x32 de pixel art guardados x4 (128x128).

Violeta muy palido con nucleo casi blanco, contorno oscuro; casa con la barra de magia violeta y no se
confunde con el magenta de Azufre, el cian de Sal ni el azul del alma.
Uso: python tools/artgen/pixel/novice_icons.py  -> assets/ui/icons/dardo.png, descarga.png
"""
from pathlib import Path
import math
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / "assets" / "ui" / "icons"
LINE = (34, 20, 52, 255)
DARK = (92, 62, 150, 255)
MID = (150, 118, 214, 255)
LIGHT = (206, 190, 246, 255)
CORE = (250, 246, 255, 255)


def save(img: Image.Image, name: str) -> None:
    img.resize((128, 128), Image.NEAREST).save(OUT / name)


def outline(img: Image.Image) -> None:
    px = img.load()
    w, h = img.size
    pts = [(x, y) for y in range(h) for x in range(w) if px[x, y][3] == 0 and any(
        0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3] > 0 and px[x + dx, y + dy] != LINE
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for p in pts:
        px[p] = LINE


def dardo() -> None:
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()
    # dardo en diagonal (abajo-izq -> arriba-der): estela que se afina, cuerpo y punta casi blanca
    for i in range(22):
        t = i / 21.0
        cx, cy = 5 + i, 26 - i
        r = 0.6 + 2.2 * t
        for y in range(32):
            for x in range(32):
                d = math.hypot((x - cx) * 0.7071 + (y - cy) * 0.7071, (x - cx) * 0.7071 - (y - cy) * 0.7071 * 1.0)
                if math.hypot(x - cx, y - cy) <= r:
                    col = DARK if t < 0.35 else MID if t < 0.65 else LIGHT
                    if t > 0.8 and math.hypot(x - cx, y - cy) <= r * 0.55:
                        col = CORE
                    if px[x, y][3] == 0 or col in (LIGHT, CORE):
                        px[x, y] = col
    outline(img)
    save(img, "dardo.png")


def descarga() -> None:
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()
    c = 15.5
    # rayos cortos alrededor del orbe (empuje)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        for s in range(11, 15):
            x, y = int(round(c + math.cos(a) * s)), int(round(c + math.sin(a) * s))
            px[x, y] = MID if s < 13 else DARK
    for y in range(32):
        for x in range(32):
            d = math.hypot(x - c, y - c)
            if d <= 9.5:
                px[x, y] = DARK if d > 8 else MID if d > 5.5 else LIGHT if d > 3 else CORE
    # brillo
    for x, y in ((12, 11), (13, 11), (12, 12)):
        px[x, y] = CORE
    outline(img)
    save(img, "descarga.png")


if __name__ == "__main__":
    dardo()
    descarga()
    print("iconos en", OUT)
