"""Patron de proporciones de los personajes encapuchados (medido sobre Halbert) y verificador.

  python tools/artgen/pixel/check_proportions.py patron
      mide a Halbert (art/pixel/halbert/halbert_idle.png, fotograma 0), escribe
      art/pixel/plantilla/humanoide_encapuchado.json y la plantilla-maniqui humanoide_encapuchado.png
  python tools/artgen/pixel/check_proportions.py <sprite.png> [...] [--cell WxH] [--tol 1]
      compara cada sprite (primer fotograma; recorte a su caja) con el patron y da la desviacion por zona

Las anchuras se miden sobre la masa del cuerpo: se quita lo que mide 1 px de grueso (varitas, baculos, mechones)
con una apertura de 2x2 y se toma la componente mayor. Las zonas van en filas relativas a la cabeza de la silueta
para un alto de 51 px; si el sprite mide otra cosa se escalan.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
PLANT = ROOT / "art" / "pixel" / "plantilla"
PATTERN_JSON = PLANT / "humanoide_encapuchado.json"
HALBERT = ROOT / "art" / "pixel" / "halbert" / "halbert_idle.png"
OUTLINE = (22, 3, 19)

# zonas en filas relativas (alto 51): (nombre, fila0, fila1, medida)
ZONES = [
    ("capucha", 0, 15, "max"),
    ("cuello_hombros", 16, 20, "max"),
    ("pecho", 21, 27, "median"),
    ("cintura", 28, 33, "median"),
    ("bajo", 34, 44, "median"),
    ("pies", 45, 50, "max"),
]


def first_frame(path, cell=None):
    im = Image.open(path).convert("RGBA")
    if cell:
        im = im.crop((0, 0, cell[0], cell[1]))
    elif im.width > im.height * 1.5:          # tira de animacion: celdas cuadradas o del alto de la tira
        im = im.crop((0, 0, im.height if im.width % im.height == 0 else im.width, im.height))
    return im


def body_mask(a):
    """mascara opaca sin lo que mide 1 px de grueso; componente mayor"""
    op = a[..., 3] > 0
    h, w = op.shape
    # apertura 2x2: erosion y dilatacion
    er = op[:-1, :-1] & op[1:, :-1] & op[:-1, 1:] & op[1:, 1:]
    di = np.zeros_like(op)
    di[:-1, :-1] |= er; di[1:, :-1] |= er; di[:-1, 1:] |= er; di[1:, 1:] |= er
    di &= op
    # componente mayor (4-vecinos)
    lab = np.zeros((h, w), int)
    best, best_n, cur = 0, 0, 0
    for y, x in zip(*np.nonzero(di)):
        if lab[y, x]:
            continue
        cur += 1
        st, n = [(y, x)], 0
        lab[y, x] = cur
        while st:
            cy, cx = st.pop()
            n += 1
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and di[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = cur
                    st.append((ny, nx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best


def _largest_component(mask, top_limit):
    """componente 4-conexa mayor de la mascara que empieza por encima de top_limit"""
    h, w = mask.shape
    seen = np.zeros_like(mask)
    best = None
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x] or y > top_limit:
            continue
        st, pts = [(y, x)], []
        seen[y, x] = True
        while st:
            cy, cx = st.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    st.append((ny, nx))
        if best is None or len(pts) > len(best):
            best = pts
    if best is None:
        return None
    out = np.zeros_like(mask)
    for y, x in best:
        out[y, x] = True
    return out


def measure(im):
    a = np.asarray(im)
    m = body_mask(a)
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1]
    H = m.shape[0]
    L = np.array([np.nonzero(r)[0].min() if r.any() else -1 for r in m])
    R = np.array([np.nonzero(r)[0].max() if r.any() else -1 for r in m])
    W = np.where(L >= 0, R - L + 1, 0)
    k = H / 51.0
    # alto de la cabeza/capucha: primera fila (entre 8/51 y 24/51) cuya anchura supera en 3 px
    # a la minima de la cabeza desde 8/51 (donde empiezan los hombros)
    lo, hi = int(round(8 * k)), int(round(24 * k))
    wmin, head = W[lo], hi
    for y in range(lo, hi):
        wmin = min(wmin, W[y])
        if W[y] >= wmin + 3 and y > int(round(10 * k)):
            head = y
            break
    # encapuchado sin rostro: el hueco negro de la capucha marca la cabeza (su fondo + 3 px de barbilla)
    rgb = np.asarray(im)[..., :3].astype(int)[ys.min():ys.max() + 1]
    lum = rgb @ np.array([30, 59, 11]) / 100
    void = (lum < 28) & m
    void[int(H * 0.6):] = False
    inner = void.copy()
    inner[:, 1:] &= void[:, :-1]; inner[:, :-1] &= void[:, 1:]
    head_rule = "hombros"
    comp = _largest_component(inner, top_limit=int(H * 0.4))
    if comp is not None and comp.sum() >= 30:
        cw = comp.sum(1)
        vy = np.nonzero(cw >= max(2, cw.max() * 0.5))[0]       # el hueco hasta donde aun tiene media anchura
        head = int(min(H - 1, vy.max() + 3))
        head_rule = "hueco de la capucha"
    z = {}
    for name, r0, r1, how in ZONES:
        seg = W[int(round(r0 * k)):int(round(r1 * k)) + 1]
        z[name] = int(seg.max()) if how == "max" else float(np.median(seg))
    full = np.asarray(im)[..., 3] > 0
    fy = np.nonzero(full.any(1))[0]
    return {"alto": int(fy.max() - fy.min() + 1), "alto_masa": H, "cabeza_alto": int(head), "regla_cabeza": head_rule,
            "cabezas_de_alto": round(H / head, 2), "ancho_max": int(W.max()),
            "ancho_alto": round(float(W.max()) / H, 3), "zonas": z,
            "filas": {"L": L.tolist(), "R": R.tolist()}}


def compare(meas, pat):
    k = meas["alto_masa"] / pat["alto_masa"]
    out = {"alto": meas["alto"] - pat["alto"],
           "cabeza_alto": meas["cabeza_alto"] - round(pat["cabeza_alto"] * k),
           "cabezas_de_alto": round(meas["cabezas_de_alto"] - pat["cabezas_de_alto"], 2)}
    for name in pat["zonas"]:
        out[name] = round(meas["zonas"][name] - pat["zonas"][name] * k, 1)
    return out


def palette_info(im):
    a = np.asarray(im).reshape(-1, 4)
    a = a[a[:, 3] > 0]
    cols, n = np.unique(a[:, :3], axis=0, return_counts=True)
    semi = int(((np.asarray(im)[..., 3] > 0) & (np.asarray(im)[..., 3] < 255)).sum())
    return {"colores": int(len(cols)), "alfa_parcial": semi}


def make_pattern():
    im = first_frame(HALBERT, (80, 72))
    pat = measure(im)
    pat["fuente"] = "art/pixel/halbert/halbert_idle.png, fotograma 0 (80x72, pies en la fila 71)"
    pat["contorno"] = list(OUTLINE)
    pat["tolerancia_px"] = 1
    # perfil suavizado para la plantilla: borde delantero (R) y trasero (L) relativos al eje de la capucha
    L, R = np.array(pat["filas"]["L"]), np.array(pat["filas"]["R"])
    axis = int(round((L[:16].min() + R[:16].max()) / 2))
    pat["eje"] = axis
    PLANT.mkdir(parents=True, exist_ok=True)
    PATTERN_JSON.write_text(json.dumps(pat, indent=1, ensure_ascii=False), encoding="utf-8")
    draw_template(pat)
    return pat


def smooth_profile(pat):
    """bordes trasero (L) y delantero (R) de la masa de Halbert, mediana de 3 filas (sin los jirones de la capa)"""
    L, R = np.array(pat["filas"]["L"]), np.array(pat["filas"]["R"])
    H = len(L)
    Ls = np.array([int(np.median(L[max(0, y - 1):y + 2])) for y in range(H)])
    Rs = np.array([int(np.median(R[max(0, y - 1):y + 2])) for y in range(H)])
    Ls[0], Rs[0] = L[0], R[0]
    return Ls, Rs


def draw_template(pat):
    """maniqui: silueta gris con la masa de Halbert suavizada y guias de zona; x4 y con margen para rotulos"""
    Ls, Rs = smooth_profile(pat)
    H = len(Ls)
    pad = 4
    w = int(Rs.max()) + pad * 2 + 1
    base = Image.new("RGBA", (w, H + 2 * pad), (0, 0, 0, 0))
    px = base.load()
    head = pat["cabeza_alto"]
    for y in range(H):
        for x in range(Ls[y], Rs[y] + 1):
            c = (150, 150, 160, 255) if y < head else (120, 124, 134, 255)
            px[x + pad, y + pad] = c
    # contorno: el borde de la masa (las filas L/R ya incluyen el contorno de Halbert)
    a = np.asarray(base).copy()
    o = a[..., 3] > 0
    p = np.pad(o, 1)
    inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    a[o & ~inner] = (*OUTLINE, 255)
    small = Image.fromarray(a)
    small.save(PLANT / "humanoide_encapuchado_mascara.png")
    K = 8
    big = Image.new("RGBA", (small.width * K + 260, small.height * K), (44, 40, 44, 255))
    big.alpha_composite(small.resize((small.width * K, small.height * K), Image.NEAREST))
    d = ImageDraw.Draw(big)
    guides = [("cima capucha", 0), (f"fin capucha ({head} px)", head)]
    guides += [(f"{n} ({pat['zonas'][n]:g} px)", r0) for n, r0, r1, _ in ZONES[1:]]
    guides += [("pies", H)]
    last = -99
    for txt, r in guides:
        y = (r + pad) * K
        d.line([(0, y), (small.width * K + 10, y)], fill=(240, 200, 110), width=1)
        ty = max(y - 6, last + 13)
        d.text((small.width * K + 14, ty), txt, fill=(250, 230, 190))
        last = ty
    ax = (pat["eje"] + pad) * K + K // 2
    d.line([(ax, 0), (ax, big.height)], fill=(120, 200, 240), width=1)
    d.text((ax + 4, big.height - 14), "eje capucha", fill=(150, 210, 240))
    big.save(PLANT / "humanoide_encapuchado.png")


NOVICE_JSON = PLANT / "novicio_encapuchado.json"
GUARD_JSON = PLANT / "guardia_encapuchado.json"


def report_novice(paths, cell=None, plantilla=NOVICE_JSON):
    """compara con una plantilla de objetivos (novicio o guardia): objetivo y tolerancia por zona (alto y pixel
    de Halbert, capucha y masa de las referencias)"""
    pat = json.loads(Path(plantilla).read_text(encoding="utf-8"))
    rows = []
    for p in paths:
        im = first_frame(p, cell)
        m = measure(im)
        dev, ok = {}, True
        for key, (target, tol) in pat["objetivos"].items():
            val = m[key] if key in m else m["zonas"][key]
            dev[key] = round(val - target, 1)
            ok &= abs(val - target) <= tol
        rows.append((Path(p).name, m, dev, ok, palette_info(im)))
        print(f"{Path(p).name}: " + ", ".join(
            f"{k} {m[k] if k in m else m['zonas'][k]:g} ({v:+g}, tol {pat['objetivos'][k][1]})" for k, v in dev.items())
            + f" | {palette_info(im)['colores']} colores | {'CUMPLE' if ok else 'NO CUMPLE'}")
    return rows


def report(paths, cell=None, tol=1):
    pat = json.loads(PATTERN_JSON.read_text(encoding="utf-8"))
    rows = []
    for p in paths:
        im = first_frame(p, cell)
        m = measure(im)
        dev = compare(m, pat)
        zones_dev = {k: v for k, v in dev.items() if k in pat["zonas"]}
        worst = max(abs(v) for v in zones_dev.values())
        ok = worst <= tol and abs(dev["cabeza_alto"]) <= tol and abs(dev["alto"]) <= tol
        rows.append((Path(p).name, m, dev, ok, palette_info(im)))
        print(f"{Path(p).name}: alto {m['alto']} ({dev['alto']:+d}), cabeza {m['cabeza_alto']} px "
              f"({dev['cabeza_alto']:+d}), {m['cabezas_de_alto']} cabezas ({dev['cabezas_de_alto']:+.2f}) | "
              + ", ".join(f"{k} {m['zonas'][k]:g} ({v:+g})" for k, v in zones_dev.items())
              + f" | {'CUMPLE' if ok else 'NO CUMPLE'} (tolerancia {tol} px)")
    return rows


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "patron":
        p = make_pattern()
        print(json.dumps({k: v for k, v in p.items() if k != "filas"}, ensure_ascii=False))
    else:
        cell = None
        tol = 1
        if "--cell" in args:
            i = args.index("--cell")
            cell = tuple(int(v) for v in args[i + 1].split("x"))
            args = args[:i] + args[i + 2:]
        if "--tol" in args:
            i = args.index("--tol")
            tol = float(args[i + 1])
            args = args[:i] + args[i + 2:]
        if "--novicio" in args:
            args.remove("--novicio")
            report_novice(args, cell)
        elif "--guardia" in args:
            args.remove("--guardia")
            report_novice(args, cell, GUARD_JSON)
        else:
            report(args, cell, tol)
