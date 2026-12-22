"""Pixeliza renders de perfil (tools/artgen/blender/render_side.py) al estilo del Wizrless 2D original.

Reduce cada celda a la escala de los sprites existentes (Halbert ~50 px de alto en celda 64x64), aplica
umbral de alfa, tinte opcional del ropaje, cuantiza a una paleta (la del Halbert original o palette.py)
y anade contorno oscuro de 1 px. Uso:

    python tools/artgen/pixel/pixelize.py assets/characters/halbert --name halbert --out assets/pixel/halbert
"""
import argparse
import colorsys
import json
from pathlib import Path

from PIL import Image

OUTLINE = (22, 3, 19)


def palette_from(png, alpha_min=200):
    im = Image.open(png).convert("RGBA")
    cols = [c[1][:3] for c in im.getcolors(1 << 20) if c[1][3] >= alpha_min]
    return sorted(set(cols))


def nearest(c, pal, cache):
    if c not in cache:
        r, g, b = c
        cache[c] = min(pal, key=lambda p: 2 * (p[0] - r) ** 2 + 4 * (p[1] - g) ** 2 + 3 * (p[2] - b) ** 2)
    return cache[c]


def tint_robe(c, hue, sat_boost, max_sat=0.22):
    """Lleva a 'hue' los pixeles poco saturados (el ropaje gris del modelo 3D); deja piel y madera."""
    r, g, b = [v / 255 for v in c]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s > max_sat and l > 0.12:
        return c
    l2 = min(1.0, l * 1.25 + 0.04)
    r, g, b = colorsys.hls_to_rgb(hue, l2, min(1.0, s + sat_boost))
    return (round(r * 255), round(g * 255), round(b * 255))


def outline(im, color=OUTLINE):
    w, h = im.size
    src = im.load()
    out = im.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and src[xx, yy][3] and src[xx, yy][:3] != color:
                    dst[x, y] = color + (255,)
                    break
    return out


def pixel_cell(cell, scale, pal, cache, hue=None, sat=0.35, thr=110):
    w, h = cell.size
    small = cell.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.BOX)
    px = small.load()
    for y in range(small.height):
        for x in range(small.width):
            r, g, b, a = px[x, y]
            if a < thr:
                px[x, y] = (0, 0, 0, 0)
                continue
            # des-premultiplica el borde y cuantiza
            c = (r, g, b)
            if hue is not None:
                c = tint_robe(c, hue, sat)
            px[x, y] = nearest(c, pal, cache) + (255,)
    return outline(small)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src_dir")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--palette-from", default="old/wizrless_2d/assets/sprites/player/player_idle_run_attack.png")
    ap.add_argument("--body-px", type=float, default=50.0, help="alto del cuerpo en pixeles de juego")
    ap.add_argument("--body-src", type=float, default=180.0, help="alto del cuerpo en el render")
    ap.add_argument("--hue", type=float, default=270.0, help="tono del ropaje en grados; -1 sin tinte")
    args = ap.parse_args()

    src = Path(args.src_dir)
    meta = json.loads((src / f"{args.name}_side.json").read_text())
    pal = palette_from(args.palette_from)
    cache = {}
    scale = args.body_px / args.body_src
    hue = None if args.hue < 0 else args.hue / 360.0
    cw, ch = meta["cell"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    new = dict(meta)
    for anim, fname in meta["anims"].items():
        info = {"file": fname}
        sheet = Image.open(src / fname).convert("RGBA")
        n = meta["frames"][anim]
        cells = [pixel_cell(sheet.crop((i * cw, 0, (i + 1) * cw, ch)), scale, pal, cache, hue) for i in range(n)]
        sw, sh = cells[0].size
        o = Image.new("RGBA", (sw * n, sh))
        for i, c in enumerate(cells):
            o.paste(c, (i * sw, 0))
        o.save(out / info["file"])
    if "arm" in meta:
        a = meta["arm"]
        sheet = Image.open(src / a["file"]).convert("RGBA")
        n = len(a["angles"])
        cells = [pixel_cell(sheet.crop((i * cw, 0, (i + 1) * cw, ch)), scale, pal, cache, hue) for i in range(n)]
        sw, sh = cells[0].size
        o = Image.new("RGBA", (sw * n, sh))
        for i, c in enumerate(cells):
            o.paste(c, (i * sw, 0))
        o.save(out / a["file"])
        na = dict(a)
        na["shoulder"] = [round(v * scale) for v in a["shoulder"]]
        if "shoulder_shift" in a:
            na["shoulder_shift"] = {k: [[round(v * scale) for v in p] for p in vs] for k, vs in a["shoulder_shift"].items()}
        new["arm"] = na
    sw, sh = cells[0].size
    new["cell"] = [sw, sh]
    new["pivot"] = [round(v * scale) for v in meta["pivot"]]
    new["godot_offset"] = [round(v * scale) for v in meta["godot_offset"]]
    new["pixel_scale"] = scale
    (out / f"{args.name}_side.json").write_text(json.dumps(new, indent=1))
    print("ok", out, new["cell"])


if __name__ == "__main__":
    main()
