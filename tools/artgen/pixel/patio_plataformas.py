"""Plataformas de piedra del Patio de la Fuente (en lugar de las repisas de madera), en pixel art nativo.

Cada una ocupa el hueco de una repisa de antes: 8 casillas de ancho (128 px) con la cara pisable a 3 casillas del
suelo (48 px). La cara pisable lleva el canto de arriba claro (piedra clara y una linea de dorado viejo); lo que
queda por encima (balaustrada, jarrones, macetas) va detras, mas oscuro, y no se pisa. Todo apoya en el suelo
(columnas, pilares, pedestal): nada flota. En el juego son repisas de un sentido (se atraviesan desde abajo) y el
dibujo va detras de los personajes.

  P1  tribuna: losa con cornisa sobre dos columnas, mensulas de voluta y acanto, balaustrada detras
  P2  arqueria del claustro: dos pilares y un arco de medio punto con clave de venera; atico con jarrones
  P3  pedestal central con dos grandes mensulas de voluta que sostienen la losa; naranjos en maceta en los extremos

  B1  banco de piedra (el del juego): 6 casillas de ancho, asiento a 17 px y respaldo de balaustres a 36; se pisan los
      dos, el asiento de escalon y el canto del respaldo para librarse de la carga y de las esquirlas

Salidas: art/pixel/patio/plataforma_<v>.png (solo si no existe; --rehacer), assets/environment/claustro_px/
plataforma_<v>.png (x4) y la lamina docs/captures/patio_plataformas.png la compone el juego (capturas).

python tools/artgen/pixel/patio_plataformas.py [--rehacer]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import fuente_rococo as FR

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "patio"
GAME = ROOT / "assets" / "environment" / "claustro_px"
W, H = 128, 76
TOP = H - 48          # cara pisable (3 casillas sobre el suelo)
BANCO = (36, 17)       # B1: alto del respaldo y del asiento, en px; los mismos que en Level.PISABLES
FR.W, FR.H, FR.CX = W, H, W // 2
ST, GOLD = FR.ST, FR.GOLD
LEAF = [(30, 40, 26), (44, 60, 34), (62, 82, 44), (86, 108, 56), (120, 140, 76)]
ORANGE = (176, 110, 44)
NIGHT = np.array((26, 26, 44))


def slab(c, x0=0, x1=W, top=TOP):
    """losa con cornisa: canto superior claro y linea de dorado, moldura y sombra debajo"""
    m = np.zeros((H, W), bool)
    m[top:top + 5, x0:x1] = True
    m[top + 5:top + 8, x0 + 3:x1 - 3] = True      # moldura que recoge
    c.part(m, ST, lo=1, soft=0.6)
    for x in range(x0 + 1, x1 - 1):
        c.px(x, top, ST[5])                       # canto pisable: claro
        c.px(x, top + 1, ST[4])
        c.px(x, top + 3, GOLD[2] if x % 9 else GOLD[3])
    for x in range(x0 + 3, x1 - 3):
        c.px(x, top + 7, ST[1])


def column(c, cx, y0, y1, w=5):
    c.lathe(y1 - 4, y1, lambda t: w + 2, ST, cx=cx, lo=1)                     # basa
    c.lathe(y0 + 4, y1 - 3, lambda t: w - 0.6 * np.sin(np.pi * t), ST, cx=cx, lo=1)   # fuste con entasis
    c.lathe(y0, y0 + 5, lambda t: w + 3 - 2 * t, ST, cx=cx, lo=1)             # capitel
    c.px(cx - w - 2, y0 + 2, GOLD[3])
    c.px(cx + w + 1, y0 + 2, GOLD[2])


def bracket(c, x, y, sx, size=10):
    """mensula de voluta y acanto bajo la losa"""
    pts = FR.bezier((x, y), (x + sx * size * 0.2, y + size * 0.9), (x + sx * size * 0.9, y + size * 0.4),
                    (x + sx * size, y + size), n=24) + FR.spiral(x + sx * size * 0.8, y + size * 1.05, 2.5, 0.8,
                                                                  -90 if sx > 0 else 270, 0.9, flip=sx)
    c.stroke(pts, lambda t: 2.6 - 1.8 * t, ST, lo=2)


def balustrade(c, x0, x1, top):
    """balaustrada detras de la cara pisable: pasamanos y balaustres en pera, oscura (no se pisa)"""
    y1 = top
    y0 = top - 14
    m = np.zeros((H, W), bool)
    m[y0:y0 + 3, x0:x1] = True
    c.part(m, ST, lo=0, hi=3, soft=0.5)
    for x in range(x0 + 4, x1 - 3, 7):
        c.lathe(y0 + 3, y1, lambda t: 1.2 + 1.8 * np.sin(np.pi * (0.2 + 0.7 * t)) ** 2, ST, cx=x, lo=0, line=True)


def urn(c, cx, base):
    c.lathe(base - 12, base, lambda t: 2 + 3.5 * np.sin(np.pi * min(t * 1.1, 1.0)) ** 1.3 if t < 0.85 else 3, ST,
            cx=cx, lo=0)


def orange_tree(c, cx, base):
    c.lathe(base - 7, base, lambda t: 4 + 1.5 * t, ST, cx=cx, lo=0)          # maceta
    c.px(cx - 2, base - 5, GOLD[1])
    c.px(cx + 2, base - 5, GOLD[1])
    for y in range(base - 12, base - 7):
        c.px(cx, y, (60, 40, 30))
    m = np.zeros((H, W), bool)
    yy, xx = np.mgrid[:H, :W]
    m |= (xx - cx) ** 2 / 36 + (yy - (base - 17)) ** 2 / 30 < 1
    c.part(m, LEAF, lo=0, hi=3, soft=0.8)
    rng = np.random.default_rng(cx)
    for _ in range(4):
        c.px(cx + rng.integers(-4, 5), base - 17 + rng.integers(-3, 4), ORANGE)


def p1():
    c = FR.Canvas()
    balustrade(c, 6, W - 6, TOP)
    for cx in (16, W - 17):
        column(c, cx, TOP + 8, H)
    slab(c)
    for x, sx in ((22, 1), (W - 23, -1), (10, -1), (W - 11, 1)):
        bracket(c, x, TOP + 7, sx, 9)
    return c


def p2():
    c = FR.Canvas()
    # atico detras con jarrones
    for cx in (10, W - 11):
        urn(c, cx, TOP)
    # pilares y arco
    for x0 in (2, W - 14):
        m = np.zeros((H, W), bool)
        m[TOP + 8:H, x0:x0 + 12] = True
        c.part(m, ST, lo=1, soft=0.7)
        for y in range(TOP + 14, H - 2, 8):
            c.groove([(x, y) for x in range(x0 + 2, x0 + 10)], ST[1], ST[4])
    yy, xx = np.mgrid[:H, :W]
    cx, cy = W / 2, H - 2
    ax_o, ay_o = W / 2 - 13, cy - (TOP + 8)          # arco rebajado (eliptico): la clave toca la losa
    ax_i, ay_i = ax_o - 10, ay_o - 9
    eo = ((xx - cx) / ax_o) ** 2 + ((yy - cy) / ay_o) ** 2
    ei = ((xx - cx) / ax_i) ** 2 + ((yy - cy) / ay_i) ** 2
    ring = (eo < 1) & (ei >= 1) & (yy <= cy)
    spandrel = (yy >= TOP + 8) & (yy <= cy) & (eo >= 1) & (xx > 13) & (xx < W - 14)
    c.part(spandrel, ST, lo=1, hi=3, soft=0.4)
    c.part(ring, ST, lo=1, soft=0.8)
    for k in range(1, 12):
        a = np.pi + np.pi * k / 12
        seg = [(cx + np.cos(a) * ax_i * (1 + t), cy + np.sin(a) * ay_i * (1 + t * ay_o / ay_i - t)) for t in
               np.linspace(0.05, (ax_o / ax_i) - 1 - 0.05, 8)]
        c.groove(seg, ST[1], ST[4])
    slab(c)
    FR.shell(c, int(cx), TOP + 16, 6, up=False, ramp=GOLD, ribs=6)        # clave de venera
    return c


def p3():
    c = FR.Canvas()
    for cx in (12, W - 13):
        orange_tree(c, cx, TOP)
    # pedestal central abalaustrado
    c.lathe(H - 5, H, lambda t: 16 + 3 * t, ST, cx=W // 2, lo=1)
    c.lathe(TOP + 10, H - 4, lambda t: 9 + 3 * np.sin(np.pi * (0.1 + 0.8 * t)) ** 2, ST, cx=W // 2, lo=1)
    for y in (TOP + 16, H - 10):
        for x in range(W // 2 - 11, W // 2 + 12):
            c.px(x, y, GOLD[2] if x < W // 2 else GOLD[1])
    # dos grandes mensulas de voluta, de la caña del pedestal a los extremos de la losa
    for sx in (-1, 1):
        pts = FR.bezier((W // 2 + sx * 8, H - 14), (W // 2 + sx * 18, TOP + 22), (W // 2 + sx * 44, TOP + 22),
                        (W // 2 + sx * 56, TOP + 10), n=40) + FR.spiral(W // 2 + sx * 52, TOP + 15, 5, 1.2,
                                                                         -60 if sx > 0 else 240, 1.0, flip=sx)
        c.stroke(pts, lambda t: 4.2 - 3.2 * t, ST, lo=1)
        FR.leaf(c, W // 2 + sx * 20, TOP + 26, sx, 8)
    slab(c)
    FR.shell(c, W // 2, TOP + 15, 6, up=False, ramp=GOLD, ribs=6)
    return c


def b1():
    c = FR.Canvas()
    x0, x1, cx = 16, 112, 64
    seat, back = H - BANCO[1], H - BANCO[0]
    # respaldo: canto con moldura sobre balaustres, dos pilastras y un medallon con venera en el centro
    m = np.zeros((H, W), bool)
    m[seat - 4:seat, x0 + 5:x1 - 5] = True
    c.part(m, ST, lo=0, hi=3, soft=0.5)
    for x in range(x0 + 15, x1 - 14, 6):
        if abs(x - cx) > 12:
            c.lathe(back + 6, seat - 3, lambda t: 1.1 + 1.5 * np.sin(np.pi * (0.2 + 0.7 * t)) ** 2, ST, cx=x, lo=0)
    for a, b in ((x0 + 4, x0 + 12), (x1 - 12, x1 - 4), (cx - 11, cx + 11)):
        m = np.zeros((H, W), bool)
        m[back + 5:seat, a:b] = True
        c.part(m, ST, lo=1, hi=4, soft=0.6)
    slab(c, x0 + 2, x1 - 2, back)
    FR.shell(c, cx, back + 11, 5, up=False, ramp=GOLD, ribs=5)
    # patas: dos pies de voluta y uno central, y la sombra bajo el asiento
    m = np.zeros((H, W), bool)
    m[seat + 6:seat + 9, x0 + 10:x1 - 10] = True
    c.rgb[m] = (24, 16, 18)
    c.a |= m
    for lx in (x0 + 5, cx - 6, x1 - 17):
        c.poly([(lx, seat + 7), (lx + 12, seat + 7), (lx + 9, seat + 12), (lx + 12, H - 1), (lx, H - 1),
                (lx + 3, seat + 12)], ST, lo=1, soft=0.8)
    # asiento, delante del respaldo
    slab(c, x0, x1, seat)
    # brazos: voluta que baja del respaldo al asiento
    for sx, ax in ((1, x0 + 3), (-1, x1 - 4)):
        pts = FR.bezier((ax + sx * 5, back + 7), (ax + sx * 1, back + 9), (ax - sx * 1, back + 13), (ax, seat - 1), n=24)
        c.stroke(pts, lambda t: 1.8 + 0.8 * t, ST, lo=2)
        c.stroke(FR.spiral(ax + sx * 1, seat - 3, 3, 0.6, 200, 1.0, flip=sx), lambda t: 1.4, ST, lo=2)
    return c


def game_version(im, caras):
    """como en el juego: algo apagada (detras de los personajes) salvo los cantos pisables, que quedan claros"""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    rgb2 = rgb * 0.85 + NIGHT * 0.15
    for y in caras:
        rgb2[y:y + 2] = rgb[y:y + 2]               # los cantos que se pisan, a plena luz
    a[..., :3] = np.clip(rgb2, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main():
    force = "--rehacer" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    for v, fn in (("P1", p1), ("P2", p2), ("P3", p3), ("B1", b1)):
        p = ART / f"plataforma_{v}.png"
        if force or not p.exists():
            fn().image().save(p)
            print("escrito", p.relative_to(ROOT))
        im = game_version(Image.open(p).convert("RGBA"), [H - h for h in BANCO] if v == "B1" else [TOP])
        im.resize((W * 4, H * 4), Image.NEAREST).save(GAME / f"plataforma_{v}.png")
    sheet = Image.new("RGBA", (W * 4 + 40, H + 8), (30, 30, 48, 255))
    for i, v in enumerate(("P1", "P2", "P3", "B1")):
        sheet.alpha_composite(Image.open(ART / f"plataforma_{v}.png").convert("RGBA"), (8 + i * (W + 8), 4))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(ART / "lamina.png")


if __name__ == "__main__":
    main()
