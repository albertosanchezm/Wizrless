"""Novicios encapuchados de la Orden: bases Flux limpiadas a la medida del patron del novicio.

  python tools/artgen/pixel/novice_hooded.py
      pasa las bases elegidas (art/pixel/novice/encapuchados/bases/raw/, generadas con novice_hooded_gen.py) a
      pixel real, las ajusta al patron (art/pixel/plantilla/novicio_encapuchado.json: alto de Halbert, hombros
      de 25 px), unifica ojos y cristal, pasa el verificador y compone docs/captures/novicio_variantes_2.png

Patron y decisiones: docs/patron_personajes.md.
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

BASES = ROOT / "art" / "pixel" / "novice" / "encapuchados" / "bases" / "raw"
OUT = ROOT / "art" / "pixel" / "novice" / "encapuchados"
SHEET = ROOT / "docs" / "captures" / "novicio_variantes_2.png"

# variante: (base, voltear, descripcion)
PICKS = {
    "A": ("A_8201", False, "capucha puntiaguda y blanda"),
    "B": ("D_8200", False, "capucha redonda, sobretunica granate"),
    "C": ("C_8200", False, "esclavina ribeteada, baston corto"),
    "D": ("D_8202", False, "capucha recta, velo granate, medallon"),
}
NAMES = {k: v[2] for k, v in PICKS.items()}
EYE = (232, 244, 240)                                   # ojos claros: no son los rojos/azules del alma de Halbert
SAL = [(52, 140, 170), (120, 214, 236), (214, 248, 252)]  # cristal de Sal
SHOULDERS = 25


def unify(im):
    """ojos claros dentro del hueco negro de la capucha; cristal del arma en la rampa de la Sal"""
    a = np.asarray(im).copy()
    rgb = a[..., :3].astype(int)
    op = a[..., 3] > 0
    lum = rgb @ np.array([30, 59, 11]) / 100
    H = a.shape[0]
    dark = (lum < 28) & op
    # ojos: pixel claro con al menos 2 vecinos (de 4) del hueco negro, en la mitad de arriba
    cyan_eye = (rgb[..., 1] - rgb[..., 0] > 50)
    for y in range(1, int(H * 0.5)):
        for x in range(1, a.shape[1] - 1):
            if op[y, x] and lum[y, x] > 90:
                n = dark[y - 1, x] + dark[y + 1, x] + dark[y, x - 1] + dark[y, x + 1]
                if n >= 2 and not (cyan_eye[y, x] and n < 3 and lum[y, x] < 150):
                    a[y, x, :3] = EYE
    # cristal: verdes/cianes saturados (g y b altos sobre r)
    cyan = op & (rgb[..., 1] - rgb[..., 0] > 50) & (rgb[..., 2] - rgb[..., 0] > 20)
    for y, x in zip(*np.nonzero(cyan)):
        l = lum[y, x]
        a[y, x, :3] = SAL[2] if l > 190 else SAL[1] if l > 120 else SAL[0]
    return Image.fromarray(a)


def _join(top, bot, split):
    """capucha de una reduccion y cuerpo de otra: filas < split de top, el resto de bot, alineadas por el
    centro de la masa en la fila de union"""
    ta, ba = np.asarray(top), np.asarray(bot)

    def center(a, y):
        xs = np.nonzero(a[y, :, 3] > 0)[0]
        return (xs.min() + xs.max()) / 2

    off = int(round(center(ta, split - 1) - center(ba, split)))
    pad = max(0, -off) + 2
    W = max(ta.shape[1], ba.shape[1] + abs(off)) + 4
    out = np.zeros((ta.shape[0], W, 4), np.uint8)
    out[:split, pad:pad + ta.shape[1]] = ta[:split]
    bx = pad + off
    seg = ba[split:]
    dst = out[split:, bx:bx + seg.shape[1]]
    m = seg[..., 3] > 0
    dst[m] = seg[m]
    # el borde de la capucha tapa el cuerpo: lo que sobresale bajo ella en la fila de union lleva contorno
    o = out[..., 3] > 0
    p = np.pad(o, 1)
    edge = o & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    out[edge] = (*nv.OUTLINE, 255)
    im = Image.fromarray(out)
    return im.crop((0, 0, W, out.shape[0])).crop(im.getbbox()) if False else im


NOV = json.loads(cp.NOVICE_JSON.read_text(encoding="utf-8"))["objetivos"]


def fit(name, flip):
    """ensanches por separado: capucha para dejar hombros (filas 16-20) en el patron, cuerpo para pecho y
    cintura; se unen bajo el borde de la capucha"""
    def score(m, keys):
        return sum(abs((m[k] if k in m else m["zonas"][k]) - NOV[k][0]) / NOV[k][1] for k in keys)

    tops = []
    for sx in np.arange(0.8, 1.45, 0.03):
        im = nv.pixelize(BASES / f"{name}.png", flip=flip, sx=float(sx))
        tops.append((score(cp.measure(im), ["cuello_hombros"]), float(sx), im))
    _, sxh, top = min(tops, key=lambda t: t[0])
    m = cp.measure(top)
    split = int(min(m["cabeza_alto"], 28))
    best = None
    for sx in np.arange(sxh, sxh + 0.6, 0.03):
        bot = nv.pixelize(BASES / f"{name}.png", flip=flip, sx=float(sx))
        im = _join(top, bot, split)
        sc = score(cp.measure(im), ["cuello_hombros", "pecho", "cintura", "bajo", "pies"])
        if best is None or sc < best[0]:
            best = (sc, float(sx), im)
    im = best[2]
    return (sxh, best[1], split), unify(im.crop(im.getbbox()))


def sheet(figs):
    hal = cp.first_frame(cp.HALBERT, (80, 72))
    hal = hal.crop(hal.getbbox())
    dev = Image.open(ROOT / "art" / "pixel" / "devium" / "devium_idle.png").convert("RGBA").crop((0, 0, 64, 64))
    dev = dev.crop(dev.getbbox())
    items = [("Halbert", hal), ("Devium", dev)] + [(k, figs[k].crop(figs[k].getbbox())) for k in "ABCD"]
    pat = json.loads(cp.PATTERN_JSON.read_text(encoding="utf-8"))
    K, gap, top, foot = 4, 12, 16, 8
    cw = max(f.width for _, f in items) + gap
    Hh = max(f.height for _, f in items) + top + foot
    Wd = cw * len(items)
    mid = Image.open(ROOT / "assets" / "environment" / "claustro_px" / "bg_mid.png").convert("RGBA")
    wall = mid.resize((mid.width // 4, mid.height // 4), Image.NEAREST)
    small = Image.new("RGBA", (Wd, Hh), (58, 44, 40, 255))
    for x in range(0, Wd, wall.width):
        small.alpha_composite(wall, (x, Hh - foot - wall.height + 120))
    small = Image.blend(small, Image.new("RGBA", small.size, (40, 30, 28, 255)), 0.25)
    floor = Hh - foot
    sil = Image.new("RGBA", (Wd, Hh), (214, 204, 190, 255))
    for i, (n, f) in enumerate(items):
        x = i * cw + (cw - f.width) // 2
        small.alpha_composite(f, (x, floor - f.height))
        a = np.asarray(f).copy()
        a[a[..., 3] > 0] = (20, 16, 18, 255)
        sil.alpha_composite(Image.fromarray(a), (x, floor - f.height))
    big = small.resize((Wd * K, Hh * K), Image.NEAREST)
    bsil = sil.resize((Wd * K, Hh * K), Image.NEAREST)
    nov = json.loads(cp.NOVICE_JSON.read_text(encoding="utf-8"))["objetivos"]
    lines = [("cima", floor - 51), ("capucha Halbert", floor - 51 + pat["cabeza_alto"]),
             ("capucha novicio", floor - 51 + nov["cabeza_alto"][0]), ("hombros", floor - 51 + 18),
             ("cintura", floor - 51 + 30), ("pies", floor)]
    for img in (big, bsil):
        d = ImageDraw.Draw(img)
        for txt, yy in lines:
            d.line([(0, yy * K), (Wd * K, yy * K)], fill=(240, 190, 90), width=1)
            d.text((4 if "Halbert" not in txt else 120, yy * K - 12), txt, fill=(250, 220, 160) if img is big else (120, 80, 20))
    d = ImageDraw.Draw(big)
    for i, (n, f) in enumerate(items):
        d.text((i * cw * K + 70, 6), n, fill=(255, 245, 220))
        if n in NAMES:
            d.text((i * cw * K + 70, 20), NAMES[n], fill=(220, 210, 190))
    out = Image.new("RGB", (Wd * K, Hh * K * 2 + Hh + 40), (30, 24, 24))
    out.paste(big.convert("RGB"), (0, 0))
    out.paste(bsil.convert("RGB"), (0, Hh * K))
    ImageDraw.Draw(out).text((6, Hh * K * 2 + 6), "tamano real (1 px de juego = 1 px):", fill=(230, 220, 200))
    out.paste(small.convert("RGB"), (6, Hh * K * 2 + 24))
    out.save(SHEET)
    print(SHEET, out.size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    figs = {}
    for k, (name, flip, _) in PICKS.items():
        sx, im = fit(name, flip)
        figs[k] = im
        im.save(OUT / f"novicio_{k}.png")
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / f"novicio_{k}_x4.png")
        print(f"{k}: {name} ensanche capucha {sx[0]:.2f}, cuerpo {sx[1]:.2f}, union en la fila {sx[2]}")
    paths = [OUT / f"novicio_{k}.png" for k in PICKS]
    cp.report_novice(paths)
    cp.report(paths)
    sheet(figs)


if __name__ == "__main__":
    main()
