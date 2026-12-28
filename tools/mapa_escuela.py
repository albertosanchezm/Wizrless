"""Esquema de las salas de la escuela (docs/captures/mapa_escuela.png) a partir de data/mapa_escuela.json, para
revisar que las salas y sus salidas casan. No es el mapa del juego. Lo lanza mapa_escuela.bat."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
E = 5           # pixeles por casilla
COL = {"paso": (90, 200, 120), "puerta": (230, 180, 80), "cerrado": (220, 100, 80)}


def fuente(t):
    try:
        return ImageFont.truetype("arial.ttf", t)
    except OSError:
        return ImageFont.load_default()


def main():
    m = json.loads((ROOT / "data/mapa_escuela.json").read_text(encoding="utf-8"))
    w, h = (int(v) * E for v in m["tamano"])
    im = Image.new("RGB", (w, h + 40), (24, 23, 30))
    d = ImageDraw.Draw(im)
    rotulos = []
    for s in m["salas"]:
        x0, y0, x1, y1 = (v * E for v in s["rect"])
        fondo = (62, 52, 84) if s["secreta"] else ((52, 74, 92) if s["tipo"] == "exterior" else (70, 68, 82))
        d.rectangle((x0, y0, x1, y1), fill=fondo, outline=(190, 185, 205), width=2)
        rotulos.append((x0 + 6, y0 + 4, s))
    for s in m["salas"]:
        for o in s["salidas"]:
            d.rectangle([v * E for v in o["rect"]], fill=COL[o["clase"]])
        for x, y in s["altares"]:
            cx, cy = (x + 0.5) * E, y * E
            d.polygon([(cx, cy - 16), (cx + 7, cy - 8), (cx, cy), (cx - 7, cy - 8)], fill=(130, 205, 255))
    for x, y, s in rotulos:
        d.text((x, y), s["id"], font=fuente(20), fill=(255, 235, 170))
        nombre, ancho = s["nombre"], (s["rect"][2] - s["rect"][0]) * E - 10
        while nombre and d.textlength(nombre, font=fuente(13)) > ancho:
            nombre = nombre[:-1]
        d.text((x, y + 22), nombre, font=fuente(13), fill=(225, 222, 235))
    x = 10
    for t, c in (("paso", COL["paso"]), ("puerta", COL["puerta"]), ("cerrado", COL["cerrado"]),
                 ("secreta", (62, 52, 84)), ("altar", (130, 205, 255))):
        d.rectangle((x, h + 12, x + 16, h + 28), fill=c, outline=(190, 185, 205))
        d.text((x + 22, h + 12), t, font=fuente(14), fill=(225, 222, 235))
        x += 110
    f = ROOT / "docs/captures/mapa_escuela.png"
    im.save(f)
    print("esquema:", f.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
