"""Letra pixel propia de Wizardless (diseno original, sin licencias de terceros).

Proporcional, mayusculas de 7 px, minusculas de 5, descendentes de 2, con tildes, enes, dieresis y signos de
apertura del castellano. Escribe una fuente BMFont (texto) que Godot importa como FontFile:
  assets/ui/fuente_pixel.fnt + assets/ui/fuente_pixel.png
Celda de 11 px de alto (2 para tildes de mayuscula, 7 de mayuscula, 2 de descendente), linea de 12, base en 9.
Se usa a tamano 11 (x1) en el cuadro de dialogo, dentro del SubViewport de 640x360, y a 44 (x4) en los
bocadillos del mundo: siempre a escala entera.

python tools/artgen/pixel/pixel_font.py
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets" / "ui"
ASC = 2          # filas por encima de la mayuscula (tildes)
CELL_H = 11
BASE = 9
LINE_H = 12

# glifo: (desplazamiento de la primera fila respecto a la cima de la mayuscula, filas separadas por /)
G = {
    "A": (0, ".###./#...#/#...#/#####/#...#/#...#/#...#"),
    "B": (0, "####./#...#/#...#/####./#...#/#...#/####."),
    "C": (0, ".###./#...#/#..../#..../#..../#...#/.###."),
    "D": (0, "####./#...#/#...#/#...#/#...#/#...#/####."),
    "E": (0, "#####/#..../#..../####./#..../#..../#####"),
    "F": (0, "#####/#..../#..../####./#..../#..../#...."),
    "G": (0, ".###./#...#/#..../#.###/#...#/#...#/.###."),
    "H": (0, "#...#/#...#/#...#/#####/#...#/#...#/#...#"),
    "I": (0, "###/.#./.#./.#./.#./.#./###"),
    "J": (0, "..###/...#./...#./...#./#..#./#..#./.##.."),
    "K": (0, "#...#/#..#./#.#../##.../#.#../#..#./#...#"),
    "L": (0, "#..../#..../#..../#..../#..../#..../#####"),
    "M": (0, "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#"),
    "N": (0, "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#"),
    "O": (0, ".###./#...#/#...#/#...#/#...#/#...#/.###."),
    "P": (0, "####./#...#/#...#/####./#..../#..../#...."),
    "Q": (0, ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#"),
    "R": (0, "####./#...#/#...#/####./#.#../#..#./#...#"),
    "S": (0, ".####/#..../#..../.###./....#/....#/####."),
    "T": (0, "#####/..#../..#../..#../..#../..#../..#.."),
    "U": (0, "#...#/#...#/#...#/#...#/#...#/#...#/.###."),
    "V": (0, "#...#/#...#/#...#/#...#/#...#/.#.#./..#.."),
    "W": (0, "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#"),
    "X": (0, "#...#/#...#/.#.#./..#../.#.#./#...#/#...#"),
    "Y": (0, "#...#/#...#/.#.#./..#../..#../..#../..#.."),
    "Z": (0, "#####/....#/...#./..#../.#.../#..../#####"),
    "a": (2, ".###./....#/.####/#...#/.####"),
    "b": (0, "#..../#..../####./#...#/#...#/#...#/####."),
    "c": (2, ".###/#.../#.../#.../.###"),
    "d": (0, "....#/....#/.####/#...#/#...#/#...#/.####"),
    "e": (2, ".###./#...#/#####/#..../.###."),
    "f": (0, "..##/.#../####/.#../.#../.#../.#.."),
    "g": (2, ".####/#...#/#...#/#...#/.####/....#/.###."),
    "h": (0, "#..../#..../####./#...#/#...#/#...#/#...#"),
    "i": (0, "#/./#/#/#/#/#"),
    "j": (0, ".#/../.#/.#/.#/.#/.#/.#/#."),
    "k": (0, "#.../#.../#..#/#.#./##../#.#./#..#"),
    "l": (0, "#./#./#./#./#./#./.#"),
    "m": (2, "####./#.#.#/#.#.#/#.#.#/#.#.#"),
    "n": (2, "####./#...#/#...#/#...#/#...#"),
    "o": (2, ".###./#...#/#...#/#...#/.###."),
    "p": (2, "####./#...#/#...#/#...#/####./#..../#...."),
    "q": (2, ".####/#...#/#...#/#...#/.####/....#/....#"),
    "r": (2, "#.##/##../#.../#.../#..."),
    "s": (2, ".###/#.../.##./...#/###."),
    "t": (0, ".#../.#../####/.#../.#../.#../..##"),
    "u": (2, "#...#/#...#/#...#/#...#/.####"),
    "v": (2, "#...#/#...#/#...#/.#.#./..#.."),
    "w": (2, "#...#/#.#.#/#.#.#/#.#.#/.#.#."),
    "x": (2, "#...#/.#.#./..#../.#.#./#...#"),
    "y": (2, "#...#/#...#/#...#/#...#/.####/....#/.###."),
    "z": (2, "#####/...#./..#../.#.../#####"),
    "0": (0, ".###./#...#/#..##/#.#.#/##..#/#...#/.###."),
    "1": (0, ".#./##./.#./.#./.#./.#./###"),
    "2": (0, ".###./#...#/....#/...#./..#../.#.../#####"),
    "3": (0, ".###./#...#/....#/..##./....#/#...#/.###."),
    "4": (0, "...#./..##./.#.#./#..#./#####/...#./...#."),
    "5": (0, "#####/#..../####./....#/....#/#...#/.###."),
    "6": (0, ".###./#..../#..../####./#...#/#...#/.###."),
    "7": (0, "#####/....#/...#./..#../..#../..#../..#.."),
    "8": (0, ".###./#...#/#...#/.###./#...#/#...#/.###."),
    "9": (0, ".###./#...#/#...#/.####/....#/....#/.###."),
    ".": (6, "#"),
    ",": (6, ".#/#."),
    ":": (2, "#/./././#"),
    ";": (2, ".#/../../.#/#."),
    "!": (0, "#/#/#/#/#/./#"),
    "?": (0, ".###./#...#/....#/...#./..#../...../..#.."),
    "¡": (2, "#/./#/#/#/#/#"),
    "¿": (2, "..#../...../..#../.#.../#..../#...#/.###."),
    "-": (4, "###"),
    "_": (7, "#####"),
    "(": (0, ".#/#./#./#./#./#./.#"),
    ")": (0, "#./.#/.#/.#/.#/.#/#."),
    "[": (0, "##/#./#./#./#./#./##"),
    "]": (0, "##/.#/.#/.#/.#/.#/##"),
    "{": (0, "..#/.#./.#./#../.#./.#./..#"),
    "}": (0, "#../.#./.#./..#/.#./.#./#.."),
    "\"": (0, "#.#/#.#"),
    "'": (0, "#/#"),
    "`": (0, "#./.#"),
    "^": (0, ".#./#.#"),
    "~": (3, ".#.#/#.#."),
    "/": (0, "....#/...#./...#./..#../.#.../.#.../#...."),
    "\\": (0, "#..../.#.../.#.../..#../...#./...#./....#"),
    "|": (0, "#/#/#/#/#/#/#"),
    "+": (1, "..#../..#../#####/..#../..#.."),
    "=": (2, "####/..../####"),
    "*": (1, "#.#/.#./#.#"),
    "<": (0, "...#/..#./.#../#.../.#../..#./...#"),
    ">": (0, "#.../.#../..#./...#/..#./.#../#..."),
    "#": (1, ".#.#./#####/.#.#./#####/.#.#."),
    "%": (0, "##..#/##.#./...#./..#../.#.../.#.##/#..##"),
    "&": (0, ".##../#..#./.##../.#.../#.#.#/#..#./.##.#"),
    "@": (0, ".###./#...#/#.###/#.#.#/#.###/#..../.###."),
    "$": (0, "..#../.####/#.#../.###./..#.#/####./..#.."),
    "…": (6, "#.#.#"),
    "·": (3, "#"),
    "«": (2, "..#.#/.#.#./#.#../.#.#./..#.#"),
    "»": (2, "#.#../.#.#./..#.#/.#.#./#.#.."),
}

ACUTE = {5: "...#./..#..", 4: "..#./.#..", 3: "..#/.#.", 2: ".#/#."}
TILDE = {5: ".##.#/#.##."}
DIAER = {5: ".#.#."}


def rows(spec):
    off, s = spec
    return off, s.split("/")


def compose(base, mark, mark_off):
    off, b = rows(base)
    w = max(len(b[0]), len(mark.split("/")[0]))
    top = min(off, mark_off)
    grid = {}
    for r, line in enumerate(b):
        for c, ch in enumerate(line):
            if ch == "#":
                grid[(off + r, c)] = True
    for r, line in enumerate(mark.split("/")):
        for c, ch in enumerate(line):
            if ch == "#":
                grid[(mark_off + r, c)] = True
    bottom = max(r for r, _ in grid) if grid else top
    out = []
    for r in range(top, bottom + 1):
        out.append("".join("#" if grid.get((r, c)) else "." for c in range(w)))
    return (top, "/".join(out))


DOTLESS_I = (2, "#/#/#/#/#")
for low, up in zip("aeiou", "AEIOU"):
    base = DOTLESS_I if low == "i" else G[low]
    w = len(rows(base)[1][0])
    G[{"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú"}[low]] = compose(base, ACUTE[max(w, 2)], -1)
    wu = len(rows(G[up])[1][0])
    G[{"A": "Á", "E": "É", "I": "Í", "O": "Ó", "U": "Ú"}[up]] = compose(G[up], ACUTE[wu], -2)
G["ñ"] = compose(G["n"], TILDE[5], -1)
G["Ñ"] = compose(G["N"], TILDE[5], -2)
G["ü"] = compose(G["u"], DIAER[5], 0)
G["Ü"] = compose(G["U"], DIAER[5], -1)
SPACE_ADV = 3


def main():
    chars = sorted(G)
    widths = {c: len(rows(G[c])[1][0]) for c in chars}
    total_w = sum(widths[c] + 1 for c in chars) + 1
    img = Image.new("RGBA", (total_w, CELL_H), (0, 0, 0, 0))
    px = img.load()
    entries = []
    x = 1
    for c in chars:
        off, rs = rows(G[c])
        w = widths[c]
        assert all(len(r) == w for r in rs), (c, rs)
        for r, line in enumerate(rs):
            y = ASC + off + r
            assert 0 <= y < CELL_H, (c, y)
            for i, ch in enumerate(line):
                if ch == "#":
                    px[x + i, y] = (255, 255, 255, 255)
        entries.append((ord(c), x, w))
        x += w + 1
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / "fuente_pixel.png")
    lines = [
        'info face="Wizardless Pixel" size=%d bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 '
        'padding=0,0,0,0 spacing=1,1 outline=0' % CELL_H,
        "common lineHeight=%d base=%d scaleW=%d scaleH=%d pages=1 packed=0" % (LINE_H, BASE, total_w, CELL_H),
        'page id=0 file="fuente_pixel.png"',
        "chars count=%d" % (len(entries) + 1),
        "char id=32 x=0 y=0 width=0 height=0 xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15" % SPACE_ADV,
    ]
    for cid, gx, w in entries:
        lines.append("char id=%d x=%d y=0 width=%d height=%d xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15"
                     % (cid, gx, w, CELL_H, w + 1))
    (OUT / "fuente_pixel.fnt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # muestra x4 para revisar a ojo
    sample = img.resize((total_w * 4, CELL_H * 4), Image.NEAREST)
    sample.save(ROOT / "docs" / "captures" / "fuente_pixel_x4.png")
    print("ok", len(entries), "glifos,", total_w, "px")


if __name__ == "__main__":
    main()
