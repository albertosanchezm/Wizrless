"""Cama de novicio a la medida de Halbert (51 px de alto): variante 1D del catre 1A, sin tocar la 1A.

Medidas en px de juego (se guarda x4, vecino mas cercano, como el resto del mobiliario):
- largo util del colchon 58 px, mas cabecero (4) y pie (4): 66 px en total;
- colchon a 19-20 px del suelo (muslo de Halbert), 6 px de grueso, sobre un larguero de 5;
- cabecero de 34 px de alto con travesano, pie de 25; patas gruesas;
- manta de lana parda doblada a los pies y almohada de lienzo.
Misma paleta que la 1A (madera, lienzo, lana) y contorno oscuro. Anade "1D" a muebles_kit.json.

  python tools/artgen/pixel/cama_novicio.py   (y luego ornamentos_p1.py para la version _p1)
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
CAST = ROOT / "assets" / "props" / "castillo"

CONT = (20, 12, 12)
M0, M1, M2, M3 = (74, 38, 21), (107, 58, 30), (140, 82, 41), (173, 111, 59)     # madera, de sombra a luz
L0, L1, L2, L3 = (125, 106, 80), (160, 142, 112), (217, 194, 148), (238, 220, 176)  # lienzo
W0, W1, W2 = (59, 46, 34), (92, 74, 54), (146, 105, 79)                           # lana parda
W, H = 66, 34


def dibuja():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    suelo = H - 1
    # cabecero (izquierda) y pie (derecha): postes gruesos con remate
    d.rectangle((0, 0, 4, suelo), fill=M1, outline=CONT)
    d.line((1, 1, 1, suelo - 1), fill=M3)
    d.rectangle((0, 0, 4, 2), fill=M2, outline=CONT)
    d.rectangle((W - 5, 9, W - 1, suelo), fill=M1, outline=CONT)
    d.line((W - 4, 10, W - 4, suelo - 1), fill=M3)
    d.rectangle((W - 5, 9, W - 1, 11), fill=M2, outline=CONT)
    # travesanos del cabecero y del pie
    for y in (4, 9):
        d.rectangle((4, y, 8, y + 2), fill=M2, outline=CONT)
    d.rectangle((W - 9, 13, W - 5, 15), fill=M2, outline=CONT)
    # larguero: 5 px, con la cara de luz arriba
    top_l = suelo - 19 + 6           # el colchon queda con su cara de arriba a 19 px del suelo
    d.rectangle((4, top_l, W - 5, top_l + 5), fill=M1, outline=CONT)
    d.line((5, top_l + 1, W - 6, top_l + 1), fill=M3)
    d.line((5, top_l + 4, W - 6, top_l + 4), fill=M0)
    # patas bajo el larguero, junto a los postes (dan peso) y una en medio
    for x in (W // 2 - 2,):
        d.rectangle((x, top_l + 5, x + 3, suelo), fill=M0, outline=CONT)
    # colchon de lienzo, 6 px, a lo largo de los 58 px utiles
    c0, c1 = 5, W - 6
    ytop = top_l - 6
    d.rounded_rectangle((c0, ytop, c1, top_l), 2, fill=L1, outline=CONT)
    d.line((c0 + 2, ytop + 1, c1 - 2, ytop + 1), fill=L2)
    for x in range(c0 + 8, c1 - 4, 9):          # bastas del colchon
        d.point((x, ytop + 3), fill=L0)
    # almohada en la cabecera
    d.rounded_rectangle((c0 + 1, ytop - 4, c0 + 13, ytop + 1), 2, fill=L2, outline=CONT)
    d.line((c0 + 3, ytop - 3, c0 + 10, ytop - 3), fill=L3)
    # manta de lana doblada a los pies, cayendo por el lado
    m0 = c1 - 24
    d.rectangle((m0, ytop - 2, c1, top_l + 2), fill=W1, outline=CONT)
    d.line((m0 + 1, ytop - 1, c1 - 1, ytop - 1), fill=W2)
    d.line((m0 + 1, ytop + 3, c1 - 1, ytop + 3), fill=W0)
    for x in range(m0 + 4, c1 - 1, 5):
        d.line((x, ytop + 4, x, top_l + 1), fill=W0)
    return im


def main():
    im = dibuja()
    out = CAST / "1D.png"
    im.resize((W * 4, H * 4), Image.NEAREST).save(out)
    kit_p = CAST / "muebles_kit.json"
    kit = json.loads(kit_p.read_text(encoding="utf-8"))
    kit["piezas"]["1D"] = {"file": "1D.png", "nombre": "Cama de novicio (a la medida de Halbert)",
                           "size": [W * 4, H * 4], "frames": 1}
    kit_p.write_text(json.dumps(kit, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out.relative_to(ROOT), im.size)


if __name__ == "__main__":
    main()
