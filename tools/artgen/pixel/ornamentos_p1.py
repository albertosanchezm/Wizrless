"""Ornamentos del juego en la gama de los fondos P1: version <pieza>_p1.png de cada mueble aprobado (y de su
version solida) y de las piezas de la escuela, sin tocar las originales ni su dibujo.

Solo cambia el color: la madera naranja de la lamina pasa a roble pardo (menos saturada y un poco mas fria, la gama
de toneles, botellero y plataformas), el hierro y la piedra se quedan, la tela pierde algo de saturacion. El nivel
las usa en las salas con fondo P1 (Ajustes.ornamentos_p1) con su propio tono: mas claras que el fondo y mas
apagadas que los personajes y los bordes pisables.

  python tools/artgen/pixel/ornamentos_p1.py
"""
import colorsys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
CAST = ROOT / "assets" / "props" / "castillo"
ESC = ROOT / "assets" / "props" / "escuela"
MUEBLES = ["1A", "1B", "1C", "1D", "2A", "2B", "2C", "3A", "3B", "3C", "4A", "4B", "4C", "5A", "5B", "5C"]
SOLIDOS = ["2A", "2B", "2C", "5A", "5B", "5C"]
PIEZAS = ["tonel_v2", "tonel_v2_b", "tonel_v2_c", "pizarra_v2", "tapiz_v2", "pila_v2",
          "bancal_v2", "bancal_v2_b", "bancal_v2_c", "seto_v2", "seto_v2_b", "farol_v2"]


def color(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if 0.0 <= h <= 0.13 and s > 0.25 and v > 0.12:      # madera naranja -> roble pardo
        s = s * 0.72
        h = h * 0.85 + 0.075 * 0.15
        v = v * 0.84
    elif h > 0.9 or h < 0.02:                           # rojos de tela
        s *= 0.8
    else:
        s *= 0.85
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return round(r * 255), round(g * 255), round(b * 255)


def convierte(src, dst):
    im = Image.open(src).convert("RGBA")
    cache = {}
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[3] == 0:
                continue
            k = c[:3]
            if k not in cache:
                cache[k] = color(*k)
            px[x, y] = cache[k] + (c[3],)
    im.save(dst)


def sin_vela(ruta):
    """el farol sin la vela pintada dentro: el juego le pone la llama de particulas (level.gd); queda el cristal"""
    im = Image.open(ruta).convert("RGBA")
    px = im.load()
    cristal = (173, 146, 107, 255)
    for y in range(26, 80):
        for x in range(24, 72):
            r, g, b, a = px[x, y]
            if a and (r + g + b > 470 or r > 190 and g < 170) and b < r:
                px[x, y] = cristal
    im.save(ruta)


def main():
    n = 0
    for pid in MUEBLES:
        convierte(CAST / f"{pid}.png", CAST / f"{pid}_p1.png")
        n += 1
    for pid in SOLIDOS:
        convierte(CAST / f"{pid}_solido.png", CAST / f"{pid}_solido_p1.png")
        n += 1
    for p in PIEZAS:
        if (ESC / f"{p}.png").exists():
            convierte(ESC / f"{p}.png", ESC / f"{p}_p1.png")
            n += 1
    sin_vela(ESC / "farol_v2_p1.png")
    print("ok", n)


if __name__ == "__main__":
    main()
