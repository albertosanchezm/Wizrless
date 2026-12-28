"""Guardia de la Orden (referencia 2 de Alberto con lanza en lugar de vara), a la medida de Halbert.

  python tools/artgen/pixel/guard.py
      -> art/pixel/guardia/guardia_G{1,2,3}.png (cuerpo), _lanza.png (pieza aparte), _con_lanza.png, _x4
         y docs/captures/guardia_variantes.png

Mismo proceso que el novicio C (novice_c.py): capucha de Halbert (16x22) dibujada en codigo con pico blando,
abertura negra y dos ojos blancos; cuerpo reducido por zonas desde la base Flux (guard_gen.py) al ancho de Halbert
(hombros 2-3 px mas anchos); paleta fija de 4 tonos por tela; contorno de 1 px. La lanza se dibuja aparte: asta
de madera nudosa mas alta que el guardia, regaton de hierro y hoja de acero con un toque turquesa (su foco).
G1: fiel a la referencia. G2: mas armadura (hombrera y peto de acero). G3: lanza de hoja ancha con gancho
(alabarda corta).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import check_proportions as cp  # noqa: E402
import novice_c as nc  # noqa: E402

RAW = ROOT / "art" / "pixel" / "guardia" / "bases" / "raw"
OUT = ROOT / "art" / "pixel" / "guardia"
SHEET = ROOT / "docs" / "captures" / "guardia_variantes.png"

# capucha y manto gris verdoso (la "tela" principal que sombrea novice_c), tunica azul pizarra, granate de la
# falda, negro de brazos y botas, acero de la armadura y la hoja
GPAL = {
    "habito": [(38, 50, 46), (62, 82, 72), (94, 118, 102), (138, 162, 140)],
    "tunica": [(30, 34, 54), (50, 60, 90), (76, 90, 126), (110, 126, 164)],
    "granate": [(62, 16, 30), (98, 26, 42), (132, 40, 52), (166, 62, 66)],
    "oro": [(110, 74, 30), (170, 122, 50), (222, 178, 88)],
    "cuero": [(46, 30, 28), (78, 50, 38), (116, 78, 52), (150, 108, 72)],
    "negro": [(36, 32, 44), (58, 54, 68)],
    "piel": [(150, 112, 92), (206, 170, 142), (236, 212, 186)],
    "acero": [(66, 74, 88), (108, 118, 134), (160, 170, 186), (218, 224, 232)],
    "sal": [(52, 140, 170), (120, 214, 236), (214, 248, 252)],
}
WOOD = [(52, 34, 26), (88, 58, 38), (124, 86, 54)]
IRON = [(52, 54, 64), (96, 100, 112)]

VARIANTS = {
    #       base,      filas del cuerpo en la base, objetivo de anchos, lanza
    "G1": ("G1_9100", (262, 1012), {"cuello_hombros": 26.5, "pecho": 23, "cintura": 24.5}, "hoja"),
    "G2": ("G2_9102", (252, 998), {"cuello_hombros": 26.5, "pecho": 23, "cintura": 24.5}, "hoja"),
    "G3": ("G3_9100", (268, 1016), {"cuello_hombros": 26.5, "pecho": 23, "cintura": 24.5}, "ancha"),
}


def use(base):
    nc.BASE = RAW / f"{base}.png"
    nc.TMP = OUT / "tmp_zonas"
    nc.PAL = GPAL
    nc.ALL = [nc.OUTLINE, nc.VOID, nc.EYE] + [c for v in GPAL.values() for c in v]


def _rows(a):
    o = a[..., 3] > 0
    return [int(np.nonzero(r)[0].max() - np.nonzero(r)[0].min() + 1) if r.any() else 0 for r in o]


def half(y0, y1, h, sx, name):
    """una franja de la base reducida a h filas (sin la fila de contorno de arriba)"""
    return nc.zone(y0, y1, h + 1, sx, name)[1:]


def fit_half(y0, y1, h, name, zones):
    """el ensanche cuyo ancho por zonas (filas locales) se acerca mas al objetivo"""
    best = None
    for sx in np.arange(0.5, 1.6, 0.03):
        a = half(y0, y1, h, float(sx), name)
        w = _rows(a)
        sc = 0
        for (r0, r1, tgt, how) in zones:
            seg = [v for v in w[r0:r1] if v]
            if not seg:
                sc += 99
                continue
            val = max(seg) if how == "max" else float(np.median(seg))
            sc += abs(val - tgt)
        if best is None or sc < best[0]:
            best = (sc, float(sx), a)
    return best[1], best[2]


DARK_G = (24, 34, 32)        # borde selectivo del manto (como el granate oscuro de Alberto en la esclavina)
HI_GRANATE = (129, 69, 82)   # brillo granate de Alberto


def assemble(raw_rows):
    """capucha de Halbert + cuerpo de la base en dos mitades (hombros-cintura y bajo-pies), cada una con su ancho,
    unidas bajo la capucha"""
    H, HH = nc.H, nc.HOOD_H
    y0, y1 = raw_rows
    ys = int(y0 + (y1 - y0) * 18 / 35)
    hu, hl = 18, H - HH - 18                     # filas 16-33 y 34-50
    sxu, up = fit_half(y0, ys, hu, "arriba", [(0, 5, 26.5, "max"), (5, 12, 23, "med"), (12, 18, 24.5, "med")])
    sxl, lo = fit_half(ys, y1, hl, "abajo", [(0, 11, 31, "med")])
    h, L, R = nc.hood()
    hc = (L[-1] + R[-1]) / 2
    W, pad = 64, 18
    out = np.zeros((H, W, 4), np.uint8)
    wu = [(np.nonzero(r)[0].min(), np.nonzero(r)[0].max()) for r in up[..., 3] > 0 if r.any()]
    offu = int(round(pad + hc - (wu[0][0] + wu[0][1]) / 2))
    for y in range(up.shape[0]):
        for x in range(up.shape[1]):
            if up[y, x, 3] and 0 <= offu + x < W:
                out[HH + y, offu + x] = up[y, x]
    # la mitad de abajo, con el borde delantero bajo el de la ultima fila de arriba (el manto cae detras)
    lastu = [x for x in range(W) if out[HH + hu - 1, x, 3]]
    wl = [(np.nonzero(r)[0].min(), np.nonzero(r)[0].max()) for r in lo[..., 3] > 0 if r.any()]
    offl = (max(lastu) - wl[0][1]) if lastu else pad
    for y in range(lo.shape[0]):
        for x in range(lo.shape[1]):
            if lo[y, x, 3] and 0 <= offl + x < W:
                out[HH + hu + y, offl + x] = lo[y, x]
    out = nc.snap(out)
    # contorno interior de la union (filas 33-34): pasa al color de su vecino de dentro
    for yj in (HH + hu - 1, HH + hu):
        for x in range(1, W - 1):
            if out[yj, x, 3] and tuple(int(v) for v in out[yj, x, :3]) == nc.OUTLINE \
                    and out[yj - 1, x, 3] and out[yj + 1, x, 3]:
                src = out[yj - 1, x] if yj == HH + hu else out[yj + 1, x]
                if tuple(int(v) for v in src[:3]) != nc.OUTLINE:
                    out[yj, x] = src
    for y in range(HH):
        for x in range(h.shape[1]):
            if h[y, x, 3]:
                out[y, pad + x] = h[y, x]
    nc.medallion(out)
    nc.shade(out)
    o = out[..., 3] > 0
    p = np.pad(o, 1)
    edge = o & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    out[edge] = (*nc.OUTLINE, 255)
    selout(out)
    im = Image.fromarray(out)
    return (sxu, sxl), im.crop(im.getbbox())


def selout(out):
    """criterio de Alberto en el novicio: en la nuca el borde de la capucha es el negro del hueco y el manto no
    lleva contorno sino su tono mas oscuro; brillo granate en la falda"""
    H, W = out.shape[:2]
    green = set(GPAL["habito"])
    gran = set(GPAL["granate"])

    def col(y, x):
        return tuple(int(v) for v in out[y, x, :3])
    for y in range(H):
        xs = np.nonzero(out[y, :, 3] > 0)[0]
        if not len(xs):
            continue
        l = xs.min()
        if col(y, l) != nc.OUTLINE or l + 1 >= W:
            continue
        inner = col(y, l + 1)
        if 8 <= y < nc.HOOD_H - 1 and inner in green:
            out[y, l, :3] = nc.VOID                 # nuca de la capucha
        elif nc.HOOD_H <= y < H - 6 and inner in green:
            out[y, l, :3] = DARK_G                  # borde de atras del manto
    for y in range(nc.HOOD_H, H):
        xs = [x for x in range(W) if out[y, x, 3] and col(y, x) in gran]
        if len(xs) >= 3:
            out[y, max(xs) - 1, :3] = HI_GRANATE    # luz de frente en la tela granate


def front_hand(im):
    """mano delantera: el grupo de piel mas a la derecha (mira a la derecha) por debajo de la capucha"""
    a = np.asarray(im)
    skin = set(GPAL["piel"])
    pts = [(y, x) for y in range(nc.HOOD_H, a.shape[0] - 6) for x in range(a.shape[1])
           if a[y, x, 3] and tuple(int(v) for v in a[y, x, :3]) in skin]
    if not pts:
        return a.shape[0] // 2, a.shape[1] - 3
    xm = max(x for _, x in pts)
    near = [(y, x) for y, x in pts if x >= xm - 3]
    return int(round(np.mean([y for y, _ in near]))), int(round(np.mean([x for _, x in near])))


def spear(kind, length, hand_y):
    """lanza vertical, pieza aparte (mismo alto de celda que el cuerpo mas lo que sobresale): x=centro del asta
    en la columna 4; devuelve la imagen y la fila de la mano"""
    W = 11
    a = np.zeros((length, W, 4), np.uint8)
    cx = 5

    def p(x, y, c):
        if 0 <= x < W and 0 <= y < length:
            a[y, x] = (*c, 255)

    blade_h = 12 if kind == "hoja" else 13
    # asta nudosa: 2 px, luz a la derecha, nudos cada 7-9 filas y ligera ondulacion
    for y in range(blade_h + 1, length - 3):
        dx = 1 if (y // 11) % 3 == 1 else 0
        p(cx - 1 + dx, y, WOOD[1])
        p(cx + dx, y, WOOD[2] if y % 9 else WOOD[1])
        if y % 8 == 3:
            p(cx - 2 + dx, y, WOOD[0])          # nudo
            p(cx + 1 + dx, y, WOOD[1])
    # regaton de hierro
    for y in range(length - 3, length):
        p(cx - 1, y, IRON[0])
        p(cx, y, IRON[1])
    st = GPAL["acero"]
    sal = GPAL["sal"]
    if kind == "hoja":
        # hoja de hoja de laurel: 5 px de ancho, punta afilada, nervio central claro
        prof = [0, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 0]
        for y, hw in enumerate(prof):
            for x in range(cx - hw, cx + hw + 1):
                c = st[1] if x < cx else (st[2] if x > cx else st[3])
                p(x, y, c)
            p(cx - hw, y, st[0])
    else:
        # hoja ancha de alabarda corta: punta, hoja ancha hacia delante y gancho hacia atras
        for y in range(0, 13):
            hw = 0 if y == 0 else (1 if y < 3 else 2)
            for x in range(cx - hw, cx + hw + 1):
                p(x, y, st[3] if x == cx else st[2])
            p(cx - hw, y, st[0])
        for y in range(4, 12):                     # filo ancho hacia delante (derecha)
            ext = [1, 2, 3, 3, 3, 3, 2, 1][y - 4]
            for x in range(cx + 3, cx + 3 + ext):
                p(x, y, st[2] if x < cx + 2 + ext else st[3])
        for y, x in ((6, cx - 3), (7, cx - 3), (7, cx - 4), (8, cx - 4)):   # gancho de atras
            p(x, y, st[1])
    # cubo con el toque turquesa: la lanza es su foco
    yb = blade_h
    p(cx - 1, yb, IRON[0]); p(cx, yb, IRON[1]); p(cx + 1, yb, IRON[0])
    p(cx, yb - 1 if kind == "hoja" else yb - 2, sal[1])
    p(cx - 1, yb + 1, sal[0]); p(cx, yb + 1, sal[2])
    # contorno de 1 px
    o = a[..., 3] > 0
    pp = np.pad(o, 1)
    ring = (pp[:-2, 1:-1] | pp[2:, 1:-1] | pp[1:-1, :-2] | pp[1:-1, 2:]) & ~o
    a[ring] = (*nc.OUTLINE, 255)
    return Image.fromarray(a), cx


def with_spear(body, spr, cx, hand):
    """lanza delante del cuerpo, asta por la mano delantera; el puno se vuelve a pintar encima del asta"""
    hy, hx = hand
    top = body.height - spr.height + 1           # el regaton toca el suelo (fila de los pies)
    pad_top = max(0, -top)
    W = max(body.width, hx + spr.width) + 2
    out = Image.new("RGBA", (W, body.height + pad_top))
    out.alpha_composite(body, (0, pad_top))
    out.alpha_composite(spr, (hx - cx, pad_top + top))
    # la mano rodea el asta: 2x2 de piel con contorno encima
    d = np.asarray(out).copy()
    sk = GPAL["piel"]
    y0 = pad_top + hy
    for y, x, c in ((y0 - 1, hx - 1, sk[1]), (y0 - 1, hx, sk[2]), (y0, hx - 1, sk[0]), (y0, hx, sk[1])):
        d[y, x] = (*c, 255)
    return Image.fromarray(d), pad_top


def sheet(items):
    hal = cp.first_frame(cp.HALBERT, (80, 72))
    hal = hal.crop(hal.getbbox())
    nov = Image.open(ROOT / "art" / "pixel" / "novice" / "encapuchados" / "novicio_C2.png").convert("RGBA")
    rows = [("Halbert", hal, 0), ("Novicio C", nov, 0)] + items
    K, gap, top, foot = 4, 16, 16, 8
    cw = max(f.width for _, f, _ in rows) + gap
    Hh = max(f.height for _, f, _ in rows) + top + foot
    Wd = cw * len(rows)
    mid = Image.open(ROOT / "assets" / "environment" / "claustro_px" / "bg_mid.png").convert("RGBA")
    wall = mid.resize((mid.width // 4, mid.height // 4), Image.NEAREST)
    small = Image.new("RGBA", (Wd, Hh), (58, 44, 40, 255))
    for x in range(0, Wd, wall.width):
        small.alpha_composite(wall, (x - 60, Hh - foot - wall.height + 120))
    small = Image.blend(small, Image.new("RGBA", small.size, (40, 30, 28, 255)), 0.25)
    sil = Image.new("RGBA", (Wd, Hh), (214, 204, 190, 255))
    floor = Hh - foot
    for i, (n, f, _) in enumerate(rows):
        x = i * cw + (cw - f.width) // 2
        small.alpha_composite(f, (x, floor - f.height))
        a = np.asarray(f).copy()
        a[a[..., 3] > 0] = (20, 16, 18, 255)
        sil.alpha_composite(Image.fromarray(a), (x, floor - f.height))
    big = small.resize((Wd * K, Hh * K), Image.NEAREST)
    bsil = sil.resize((Wd * K, Hh * K), Image.NEAREST)
    lines = [("cima 51", floor - 51), ("capucha 16", floor - 51 + 16), ("pecho", floor - 51 + 21),
             ("cintura", floor - 51 + 28), ("bajo", floor - 51 + 34), ("pies", floor)]
    for img, col in ((big, (250, 220, 160)), (bsil, (120, 80, 20))):
        d = ImageDraw.Draw(img)
        for txt, yy in lines:
            d.line([(0, yy * K), (Wd * K, yy * K)], fill=(240, 190, 90), width=1)
            d.text((4, yy * K - 12), txt, fill=col)
    d = ImageDraw.Draw(big)
    for i, (n, f, _) in enumerate(rows):
        d.text((i * cw * K + 50, 4), n, fill=(255, 245, 220))
    out = Image.new("RGB", (Wd * K, Hh * K * 2 + Hh * 2 + 30), (30, 24, 24))
    out.paste(big.convert("RGB"), (0, 0))
    out.paste(bsil.convert("RGB"), (0, Hh * K))
    ImageDraw.Draw(out).text((6, Hh * K * 2 + 4), "tamano real y x2:", fill=(230, 220, 200))
    out.paste(small.convert("RGB"), (6, Hh * K * 2 + 22))
    out.paste(small.resize((Wd * 2, Hh * 2), Image.NEAREST).convert("RGB"), (Wd + 20, Hh * K * 2 + 22))
    out.save(SHEET)
    print(SHEET, out.size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    only = sys.argv[1:] or list(VARIANTS)
    for name in only:
        base, rows, target, kind = VARIANTS[name]
        use(base)
        sx, body = assemble(rows)
        body.save(OUT / f"guardia_{name}.png")
        hand = front_hand(body)
        spr, cx = spear(kind, 66, hand[0])
        spr.save(OUT / f"guardia_{name}_lanza.png")
        full, _ = with_spear(body, spr, cx, hand)
        full.save(OUT / f"guardia_{name}_con_lanza.png")
        full.resize((full.width * 4, full.height * 4), Image.NEAREST).save(OUT / f"guardia_{name}_x4.png")
        print(f"{name}: base {base}, ensanche arriba {sx[0]:.2f} abajo {sx[1]:.2f}, mano {hand}")
        cp.report_novice([OUT / f"guardia_{name}.png"], plantilla=cp.GUARD_JSON)
        items.append((name, full, 0))
    if len(items) == 3:
        sheet(items)


if __name__ == "__main__":
    main()
