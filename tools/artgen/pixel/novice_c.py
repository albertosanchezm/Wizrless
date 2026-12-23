"""Novicio C ajustado a Halbert: capucha de 16x22 px, alto 51, hombros/pecho/cintura de Halbert.

  python tools/artgen/pixel/novice_c.py
      -> art/pixel/novice/encapuchados/novicio_C2.png (+ _x4) y docs/captures/novicio_C_ajustado.png

Parte de la base Flux elegida (bases/raw/C_8200.png) y la redibuja por zonas a resolucion de juego (cada zona se
reduce desde la imagen de 1024 px a su alto final; no se escala ningun pixel ya reducido):
- capucha: filas 0-15 con la silueta de la capucha de Halbert (plantilla); la cara de C va pegada al borde
  delantero y la nuca se completa con la tela en sombra, asi queda girada a la derecha como Halbert
- cuerpo: esclavina, habito y botas en las filas 16-50, con el ancho de hombros/pecho/cintura de Halbert
Despues: paleta fija (4 tonos por tela), ojos blancos y cristal de Sal, contorno de 1 px y limpieza.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import check_proportions as cp  # noqa: E402
import novice_variants as nv  # noqa: E402

BASE = ROOT / "art" / "pixel" / "novice" / "encapuchados" / "bases" / "raw" / "C_8200.png"
OUT = ROOT / "art" / "pixel" / "novice" / "encapuchados"
TMP = OUT / "tmp_zonas"
SHEET = ROOT / "docs" / "captures" / "novicio_C_ajustado.png"

HOOD_RAW = (82, 508)        # filas de la base: capucha (cima -> borde sobre la esclavina)
BODY_RAW = (500, 942)       # esclavina, habito y botas
HOOD_H = 16
H = 51

OUTLINE = (22, 3, 19)
VOID = (12, 8, 16)
EYE = (236, 244, 240)
# paleta fija: 4 tonos por tela (pliegue, sombra, base, luz)
PAL = {
    "habito": [(40, 46, 78), (68, 82, 122), (106, 126, 170), (154, 174, 212)],
    "granate": [(62, 16, 30), (98, 26, 42), (132, 40, 52), (166, 62, 66)],
    "oro": [(110, 74, 30), (170, 122, 50), (222, 178, 88)],
    "cuero": [(46, 30, 28), (78, 50, 38), (116, 78, 52), (150, 108, 72)],
    "sal": [(52, 140, 170), (120, 214, 236), (214, 248, 252)],
}
ALL = [OUTLINE, VOID, (236, 244, 240)] + [c for v in PAL.values() for c in v]


def zone(y0, y1, h, sx, name):
    """reduce una franja de la base a h filas (contorno incluido) con ensanche sx"""
    im = Image.open(BASE).convert("RGBA")
    a = np.asarray(im).copy()
    a[:y0, ..., 3] = 0
    a[y1:, ..., 3] = 0
    TMP.mkdir(parents=True, exist_ok=True)
    p = TMP / f"{name}.png"
    Image.fromarray(a).save(p)
    return np.asarray(nv.pixelize(p, h_target=h, sx=sx)).copy()


def width_rows(a):
    o = a[..., 3] > 0
    return [(np.nonzero(r)[0].min(), np.nonzero(r)[0].max()) if r.any() else None for r in o]


def snap(a):
    """cada pixel al color mas cercano de la paleta fija"""
    op = a[..., 3] > 0
    pal = np.array(ALL)
    rgb = a[..., :3].astype(int)
    d = ((rgb[..., None, :] - pal[None, None]) ** 2).sum(-1)
    out = a.copy()
    out[..., :3] = pal[d.argmin(-1)]
    out[~op] = 0
    return out


def hood():
    """capucha de Halbert en silueta; dentro, la capucha de C girada a la derecha"""
    pat = json.loads(cp.PATTERN_JSON.read_text(encoding="utf-8"))
    L, R = cp.smooth_profile(pat)
    L, R = L[:HOOD_H] - L[:HOOD_H].min(), R[:HOOD_H] - L[:HOOD_H].min()
    # pico blando hacia atras: la punta de la capucha cae sobre la nuca (filas 0-5), sin pasar de 22 px
    for y, (l, r) in enumerate([(2, 6), (1, 10), (0, 13), (0, 15), (0, 17), (1, 19)]):
        L[y], R[y] = l, r
    w = int(R.max()) + 1
    # la capucha de C, del alto de la de Halbert, ancho natural (de frente)
    c = zone(*HOOD_RAW, HOOD_H, 1.0, "capucha")
    cb = Image.fromarray(c).getbbox()
    c = c[:, cb[0]:cb[2]]
    out = np.zeros((HOOD_H, w, 4), np.uint8)
    # tela de la nuca: tonos de sombra que se aclaran hacia delante
    hab = PAL["habito"]
    for y in range(HOOD_H):
        for x in range(L[y], R[y] + 1):
            t = (x - L[y]) / max(1, R[y] - L[y])
            # tela: luz en la coronilla y al frente, nuca en sombra en bandas limpias
            if y <= 1:
                tone = 2 if x < 4 else 3
            elif t < 0.18:
                tone = 0 if y > 4 else 1
            elif t < 0.45:
                tone = 1
            elif t < 0.8 or y > 12:
                tone = 2
            else:
                tone = 3
            out[y, x] = (*hab[tone], 255)
    # pliegue del pico: de la punta caida hacia la sien, linea de 1 px con luz debajo
    for y, x in ((2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8)):
        out[y, x] = (*hab[0], 255)
        out[y + 1, x] = (*(hab[3] if y < 5 else hab[2]), 255)
    # abertura de la cara (como la de C: hueco negro con dos ojos blancos), girada: pegada al borde delantero
    # con 1 px de ala, ojo cercano delante y ojo lejano mas atras
    FACE = {5: 4, 6: 6, 7: 7, 8: 7, 9: 8, 10: 8, 11: 8, 12: 7, 13: 5}
    for y, k in FACE.items():
        r = R[y] - 1
        for x in range(r - k, r):
            out[y, x] = (*VOID, 255)
        out[y, r] = (*hab[2], 255) if y < 13 else (*hab[1], 255)
        out[y, r - k - 1] = (*hab[3], 255) if y < 11 else (*hab[2], 255)   # ala iluminada de la capucha
    for x in range(R[5] - 6, R[5]):
        out[4, x] = (*hab[3], 255)
    for (ex, ey) in ((R[9] - 4, 9), (R[9] - 4, 10), (R[9] - 8, 9), (R[9] - 8, 10)):
        out[ey, ex] = (*EYE, 255)
    return out, L, R


def body(sx):
    b = zone(*BODY_RAW, H - HOOD_H + 1, sx, "cuerpo")
    return b[1:]                     # fuera la fila de contorno de arriba: la tapa el borde de la capucha


def assemble(sx):
    h, L, R = hood()
    b = body(sx)
    bb = width_rows(b)
    # alineacion: el eje del cuerpo bajo el centro de la capucha (como Halbert, la espalda sale hacia atras)
    hc = (L[-1] + R[-1]) / 2
    top = next(r for r in bb if r)
    bc = (top[0] + top[1]) / 2
    off = int(round(hc - bc))
    W = max(h.shape[1], b.shape[1] + abs(off)) + 6
    pad = 3 + max(0, -off)
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(b.shape[0]):
        for x in range(b.shape[1]):
            if b[y, x, 3]:
                out[HOOD_H + y, pad + off + x] = b[y, x]
    for y in range(HOOD_H):
        for x in range(h.shape[1]):
            if h[y, x, 3]:
                out[y, pad + x] = h[y, x]
    out = snap(out)
    # borde de la capucha sobre la esclavina: linea de sombra (el ribete dorado de C ya separa la esclavina)
    y = HOOD_H
    for x in range(pad + L[-1], pad + R[-1] + 1):
        if out[y, x, 3]:
            out[y, x, :3] = PAL["granate"][0]
    # ribete dorado bajo la esclavina: primera fila sin granate tras la esclavina
    gr = set(PAL["granate"])
    rows = [y for y in range(HOOD_H, HOOD_H + 10)
            if sum(tuple(out[y, x, :3]) in gr for x in range(W) if out[y, x, 3]) >= 6]
    if rows:
        yb = max(r for r in rows if r - HOOD_H < 8) + 1
        # la esclavina cae algo mas ancha que el habito: 1 px a cada lado hasta el ribete
        for y in range(HOOD_H, yb + 1):
            xs = np.nonzero(out[y, :, 3] > 0)[0]
            out[y, xs.min() - 1] = (*PAL["granate"][1], 255)
            out[y, xs.max() + 1] = (*PAL["granate"][2], 255)
        xs = np.nonzero(out[yb, :, 3] > 0)[0]
        for x in xs[1:-1]:
            out[yb, x, :3] = PAL["oro"][1] if (x - xs[0]) % 5 else PAL["oro"][2]
            if out[yb + 1, x, 3]:
                out[yb + 1, x, :3] = PAL["habito"][0]
    medallion(out)
    shade(out)
    # contorno exterior de 1 px
    o = out[..., 3] > 0
    p = np.pad(o, 1)
    edge = o & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    out[edge] = (*OUTLINE, 255)
    im = Image.fromarray(out)
    return im.crop(im.getbbox())


def medallion(out):
    """el medallon de la base sale como un bloque dorado: se borra y se dibuja redondo de 5x5 con su correa"""
    gold = set(PAL["oro"])
    Hh, W = out.shape[:2]
    pts = [(y, x) for y in range(HOOD_H + 4, Hh - 8) for x in range(W)
           if out[y, x, 3] and tuple(int(v) for v in out[y, x, :3]) in gold]
    # el mayor grupo dorado por debajo del ribete
    rows = {}
    for y, x in pts:
        rows.setdefault(y, []).append(x)
    big = [y for y, xs in rows.items() if len(xs) >= 3]
    if not big:
        return
    ys = [y for y in big]
    cy = int(round(np.mean(ys)))
    xs = [x for y, x in pts if y in big]
    cx = int(round(np.mean(xs)))
    for y, x in pts:
        if abs(y - cy) <= 4:
            out[y, x, :3] = PAL["habito"][2]
    disc = ["..o..", ".oOo.", "oOXOo", ".oOo.", "..o.."]
    disc = [".ooo.", "oOOXo", "oOXOo", "oXOOo", ".ooo."]
    col = {"o": PAL["oro"][0], "O": PAL["oro"][1], "X": PAL["oro"][2]}
    for j, row in enumerate(disc):
        for i, ch in enumerate(row):
            if ch != ".":
                out[cy - 2 + j, cx - 2 + i, :3] = col[ch]
    # correa: del cuello al medallon
    for y in range(HOOD_H + 3, cy - 2):
        if tuple(int(v) for v in out[y, cx, :3]) in set(PAL["habito"]):
            out[y, cx, :3] = PAL["cuero"][1]


def shade(out):
    """volumen como Halbert: la tela sube un tono al frente (luz) y baja uno en la espalda; pliegues diagonales
    de 1 px en el habito bajo el cinturon, con la luz a su derecha"""
    hab = PAL["habito"]
    idx = {c: i for i, c in enumerate(hab)}
    Hh, W = out.shape[:2]
    for y in range(HOOD_H + 1, Hh):
        xs = np.nonzero(out[y, :, 3] > 0)[0]
        if len(xs) < 4:
            continue
        l, r = xs.min(), xs.max()
        for x in xs:
            c = tuple(int(v) for v in out[y, x, :3])
            if c not in idx:
                continue
            t = (x - l) / (r - l)
            i = idx[c]
            if t > 0.8:
                i = min(3, i + 1)
            elif t < 0.2:
                i = max(0, i - 1)
            out[y, x, :3] = hab[i]
    # pliegues: desde un poco bajo el cinturon hasta el bajo, abriendose hacia atras
    brown = set(PAL["cuero"])
    belt = [y for y in range(20, 40) if sum(tuple(int(v) for v in out[y, x, :3]) in brown
                                            for x in range(W) if out[y, x, 3]) >= 6]
    y0 = (max(belt) + 2) if belt else 33
    xs = np.nonzero(out[y0, :, 3] > 0)[0]
    l, r = xs.min(), xs.max()
    for c0, lean in ((l + (r - l) * 0.35, 0.22), (l + (r - l) * 0.62, 0.1)):
        for y in range(y0, Hh - 4):
            x = int(round(c0 - (y - y0) * lean))
            if tuple(int(v) for v in out[y, x, :3]) in idx and tuple(int(v) for v in out[y, x + 1, :3]) in idx:
                out[y, x, :3] = hab[0]
                out[y, x + 1, :3] = hab[min(3, idx[tuple(int(v) for v in out[y, x + 1, :3])] + 1)]


def fit():
    target = {"cuello_hombros": 24, "pecho": 22, "cintura": 24.5}
    best = None
    for sx in np.arange(0.6, 1.3, 0.02):
        im = assemble(float(sx))
        z = cp.measure(im)["zonas"]
        sc = sum(abs(z[k] - v) for k, v in target.items())
        if best is None or sc < best[0]:
            best = (sc, float(sx), im)
    return best[1], best[2]


def sheet(old, new):
    hal = cp.first_frame(cp.HALBERT, (80, 72))
    hal = hal.crop(hal.getbbox())
    items = [("Halbert", hal), ("C anterior", old.crop(old.getbbox())), ("C ajustado", new)]
    K, gap, top, foot = 5, 14, 14, 8
    cw = max(f.width for _, f in items) + gap
    Hh = max(f.height for _, f in items) + top + foot
    Wd = cw * len(items)
    mid = Image.open(ROOT / "assets" / "environment" / "claustro_px" / "bg_mid.png").convert("RGBA")
    wall = mid.resize((mid.width // 4, mid.height // 4), Image.NEAREST)
    small = Image.new("RGBA", (Wd, Hh), (58, 44, 40, 255))
    for x in range(0, Wd, wall.width):
        small.alpha_composite(wall, (x - 60, Hh - foot - wall.height + 120))
    small = Image.blend(small, Image.new("RGBA", small.size, (40, 30, 28, 255)), 0.25)
    sil = Image.new("RGBA", (Wd, Hh), (214, 204, 190, 255))
    floor = Hh - foot
    for i, (n, f) in enumerate(items):
        x = i * cw + (cw - f.width) // 2
        small.alpha_composite(f, (x, floor - f.height))
        a = np.asarray(f).copy()
        a[a[..., 3] > 0] = (20, 16, 18, 255)
        sil.alpha_composite(Image.fromarray(a), (x, floor - f.height))
    big = small.resize((Wd * K, Hh * K), Image.NEAREST)
    bsil = sil.resize((Wd * K, Hh * K), Image.NEAREST)
    lines = [("cima", floor - 51), ("capucha (16)", floor - 51 + 16), ("pecho", floor - 51 + 21),
             ("cintura", floor - 51 + 28), ("bajo", floor - 51 + 34), ("pies", floor)]
    for img, col in ((big, (250, 220, 160)), (bsil, (120, 80, 20))):
        d = ImageDraw.Draw(img)
        for txt, yy in lines:
            d.line([(0, yy * K), (Wd * K, yy * K)], fill=(240, 190, 90), width=1)
            d.text((4, yy * K - 12), txt, fill=col)
    d = ImageDraw.Draw(big)
    for i, (n, f) in enumerate(items):
        d.text((i * cw * K + 60, 4), n, fill=(255, 245, 220))
    out = Image.new("RGB", (Wd * K, Hh * K * 2 + Hh * 2 + 30), (30, 24, 24))
    out.paste(big.convert("RGB"), (0, 0))
    out.paste(bsil.convert("RGB"), (0, Hh * K))
    ImageDraw.Draw(out).text((6, Hh * K * 2 + 4), "tamano real y x2:", fill=(230, 220, 200))
    out.paste(small.convert("RGB"), (6, Hh * K * 2 + 22))
    out.paste(small.resize((Wd * 2, Hh * 2), Image.NEAREST).convert("RGB"), (Wd + 20, Hh * K * 2 + 22))
    out.save(SHEET)
    print(SHEET, out.size)


def main():
    sx, im = fit()
    im.save(OUT / "novicio_C2.png")
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / "novicio_C2_x4.png")
    print(f"cuerpo ensanche {sx:.2f}")
    cp.report([OUT / "novicio_C2.png"])
    sheet(Image.open(OUT / "novicio_C.png").convert("RGBA"), im)


if __name__ == "__main__":
    main()
