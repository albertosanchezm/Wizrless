"""Velas solo con lo solido (cera con goterones, mecha, plato y hierro): la llama la pone el juego con particulas
(scenes/fx/llama.tscn). Tonos del fondo P1: hierro casi negro, cera marfil apagada, sin pintar luz de llama.

  python tools/artgen/pixel/velas.py

Variantes (art/pixel/velas/*.png nativas, assets/props/velas/*.png x4, velas_kit.json):
  pared   brazo de hierro con su placa clavada al muro y la arandela con la vela
  mesa    palmatoria de hierro con asa
  pie     candelero alto de hierro de tres patas
  altar   tres cirios gruesos de distinta altura en una bandeja de hierro (sustituye a candles.png)

Y las piezas aprobadas que llevan llama (2A, 2B, 2C, 5A, 5B, 5C) en version solida, <id>_solido.png de un
fotograma, sin tocar las originales: se quitan los pixeles de llama de sus cajas (muebles_kit.flames) y el
contorno que los rodeaba; la mecha se queda.

En el kit, por pieza: tamano en unidades de mundo y la mecha (punto donde nace la llama) desde el pie, centro abajo.
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
ART = ROOT / "art" / "pixel" / "velas"
OUT = ROOT / "assets" / "props" / "velas"
CAST = ROOT / "assets" / "props" / "castillo"
NAT = ROOT / "art" / "pixel" / "muebles"
UP = 4

K = (20, 14, 16)                      # contorno
H = [(30, 27, 30), (48, 43, 46), (72, 66, 68), (98, 92, 92)]        # hierro
C = [(132, 120, 98), (170, 158, 128), (198, 186, 154), (220, 210, 180)]  # cera
M = (24, 18, 16)                      # mecha


class P:
    def __init__(s, w, h):
        s.im = Image.new("RGBA", (w, h))
        s.p = s.im.load()
        s.w, s.h = w, h

    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.p[x, y] = c + (255,)

    def r(s, x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                s.px(x + i, y + j, c)

    def contorno(s):
        q = s.im.copy()
        a, b = s.im.load(), q.load()
        for y in range(s.h):
            for x in range(s.w):
                if a[x, y][3] == 0 and any(0 <= x + i < s.w and 0 <= y + j < s.h and a[x + i, y + j][3]
                                           for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    b[x, y] = K + (255,)
        s.im = q
        s.p = q.load()


def vela(s, x, y, alto, ancho=2, gotas=(0,)):
    """cera de x..x+ancho-1, de y (arriba) a y+alto-1; mecha en y-1; goterones que bajan por la cara"""
    s.r(x, y, ancho, alto, C[2])
    s.r(x + ancho - 1, y, 1, alto, C[1])
    if ancho > 2:
        s.r(x, y, 1, alto, C[3])
    s.r(x, y, ancho, 1, C[3])
    for g in gotas:
        gx = x + (g % ancho)
        for j in range(1, 2 + g % 3):
            s.px(gx, y + j, C[3])
        s.px(gx, y + 2 + g % 3, C[1])
    cx = x + (ancho - 1) // 2
    s.px(cx, y - 1, M)
    return cx, y - 1                   # mecha


def pared():
    """placa de hierro con dos clavos, brazo en ese que sale del muro, arandela y vela"""
    s = P(14, 18)
    s.r(1, 6, 4, 10, H[1]); s.r(1, 6, 1, 10, H[2]); s.r(4, 6, 1, 10, H[0])
    s.px(2, 7, H[3]); s.px(2, 14, H[3])
    s.r(5, 11, 3, 1, H[1]); s.px(7, 10, H[1]); s.r(8, 9, 1, 2, H[1]); s.px(8, 11, H[0])
    s.r(6, 8, 6, 1, H[2]); s.r(6, 9, 6, 1, H[0])                       # arandela
    s.px(6, 7, H[1]); s.px(11, 7, H[1])
    mecha = vela(s, 8, 2, 6, 2, (1,))
    s.contorno()
    return s, mecha


def mesa():
    s = P(12, 12)
    s.r(1, 9, 9, 2, H[1]); s.r(1, 9, 9, 1, H[2]); s.r(2, 10, 7, 1, H[0])
    s.r(9, 6, 1, 3, H[1]); s.r(10, 6, 1, 1, H[1])                      # asa
    s.r(4, 7, 3, 2, H[1]); s.px(4, 7, H[2])
    mecha = vela(s, 4, 2, 5, 2, (0,))
    s.contorno()
    return s, mecha


def pie():
    s = P(14, 44)
    for x, y in ((1, 42), (2, 41), (3, 40), (4, 39), (12, 42), (11, 41), (10, 40), (9, 39)):
        s.px(x, y, H[1])
    s.r(6, 38, 2, 4, H[1]); s.px(6, 42, H[1]); s.px(7, 42, H[1])
    s.r(6, 12, 2, 27, H[1]); s.r(6, 12, 1, 27, H[2])
    for y in (18, 28):
        s.r(5, y, 4, 2, H[2]); s.r(5, y + 1, 4, 1, H[0])
    s.r(3, 10, 8, 2, H[2]); s.r(3, 11, 8, 1, H[0]); s.px(3, 9, H[1]); s.px(10, 9, H[1])
    mecha = vela(s, 6, 2, 8, 2, (0, 1))
    s.contorno()
    return s, mecha


def altar():
    """tres cirios gruesos en una bandeja de hierro (para el altar); varias mechas"""
    s = P(16, 16)
    s.r(0, 13, 16, 2, H[1]); s.r(0, 13, 16, 1, H[2]); s.r(1, 15, 14, 1, H[0])
    mechas = [vela(s, 1, 6, 7, 3, (0, 2)), vela(s, 6, 2, 11, 4, (1, 3)), vela(s, 12, 8, 5, 3, (1,))]
    s.contorno()
    return s, mechas


def solido(pid, boxes):
    """la pieza aprobada sin los pixeles de llama de sus cajas ni el contorno que solo rodeaba la llama"""
    import muebles_kit as MK
    im = Image.open(NAT / f"{pid}.png").convert("RGBA")
    p = im.load()
    W_, H_ = im.size
    for (x0, y0, x1, y1), _k in boxes:
        for y in range(max(0, y0), min(H_, y1 + 1)):
            for x in range(max(0, x0), min(W_, x1 + 1)):
                if p[x, y] in MK.FLAME:
                    p[x, y] = (0, 0, 0, 0)
    contorno = MK.M.RGB["k"]
    for (x0, y0, x1, y1), _k in boxes:
        for _ in range(2):
            for y in range(max(0, y0 - 1), min(H_, y1 + 2)):
                for x in range(max(0, x0 - 1), min(W_, x1 + 2)):
                    if p[x, y] != contorno:
                        continue
                    vecinos = [p[x + i, y + j] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                               if 0 <= x + i < W_ and 0 <= y + j < H_]
                    if not any(v[3] and v != contorno for v in vecinos):
                        p[x, y] = (0, 0, 0, 0)
    # brasero: un monton de brasas sobre el borde del cuenco (la llama la ponen las particulas)
    for (x0, y0, x1, y1), k in boxes:
        if k != "brasero":
            continue
        cols = []
        for x in range(max(0, x0 + 3), min(W_, x1 - 2)):
            ys = [y for y in range(H_) if p[x, y][3]]
            if ys:
                cols.append((x, ys[0]))
        if not cols:
            continue
        base = min(y for _, y in cols)
        for i, (x, _y) in enumerate(cols):
            alto = 2 + (1 if 0.25 < i / len(cols) < 0.75 else 0)
            for j in range(alto):
                y = base - 1 - j
                c = (46, 36, 34) if (x + j) % 3 else (34, 26, 26)
                if (x * 7 + j * 3) % 5 == 0:
                    c = (170, 82, 40) if j == 0 else (120, 50, 30)
                p[x, y] = c + (255,)
            p[x, base - 1 - alto] = MK.M.RGB["k"]
    return im


def main():
    import muebles_kit as MK
    ART.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    kit = {"pixel": UP, "piezas": {}}
    for nombre, fn in (("pared", pared), ("mesa", mesa), ("pie", pie), ("altar", altar)):
        s, m = fn()
        im = s.im
        im.save(ART / f"{nombre}.png")
        im.resize((im.width * UP, im.height * UP), Image.NEAREST).save(OUT / f"{nombre}.png")
        ms = m if isinstance(m, list) else [m]
        kit["piezas"][nombre] = {"file": f"{nombre}.png", "size": [im.width * UP, im.height * UP],
                                 "mechas": [[round((x + 0.5 - im.width / 2) * UP), round((y + 0.5 - im.height) * UP)]
                                            for x, y in ms]}
    for pid in ("2A", "2B", "2C", "5A", "5B", "5C"):
        im = solido(pid, MK.flames(pid))
        im.save(ART / f"{pid}_solido.png")
        im.resize((im.width * UP, im.height * UP), Image.NEAREST).save(CAST / f"{pid}_solido.png")
    (OUT / "velas_kit.json").write_text(json.dumps(kit, indent=1), encoding="utf-8")
    print("ok", list(kit["piezas"]))


if __name__ == "__main__":
    main()
