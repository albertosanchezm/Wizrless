"""Variantes de novicio: generacion con Flux dev + LoRA ume_modern_pixelart y paso a pixel real a medida de Halbert.

  python tools/artgen/pixel/novice_variants.py gen [--only k1,k2] [--seeds N] [--seed0 S]
      genera N imagenes por concepto en art/pixel/novice/variantes/raw/<concepto>_<seed>.png (1024 px, alfa RMBG)
  python tools/artgen/pixel/novice_variants.py pix <raw.png> [...]
      pasa cada raw a pixel real (alto de Halbert) en art/pixel/novice/variantes/pix/
  python tools/artgen/pixel/novice_variants.py sheet <pix1> ... <pix6>
      hoja docs/captures/novicio_variantes.png (las 6 junto a Halbert, x4 y a tamano real)

Necesita ComfyUI Desktop en 127.0.0.1:8000 (flux_dev.safetensors, ume_modern_pixelart.safetensors, nodo RMBG).
Halbert solo marca las medidas: alto 51 px de juego (pies en la ultima fila), cabeza ~16 px, hombros ~24 px.
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
from sprite_gen import queue_and_wait  # noqa: E402

OUT = ROOT / "art" / "pixel" / "novice" / "variantes"
SERVER = "http://127.0.0.1:8000"

# Medidas de Halbert (art/pixel/halbert/halbert_idle.png, fotograma 0): alto de silueta 51 px de juego,
# capucha/cabeza 16 px, hombros 24 px, ancho maximo 35 px (capa en los pies), pies en la fila 71 de 72.
H_TARGET = 51

STYLE = ("pixel art sprite, 16-bit metroidvania game character, full body visible from head to feet, "
         "standing, side view in profile facing right, readable silhouette, flat colors, hard pixel edges, "
         "no anti-aliasing, limited palette, dark outline, plain flat white background, single character, "
         "muted desaturated castle palette, no ground shadow, no cast shadow")

COMMON = ("young student apprentice of a medieval wizard school, face clearly visible, "
          "cold blue-grey wool habit with red trim")

CONCEPTS = {
    "asustado": ("nervous scrawny teenage boy with messy short dark hair, short knee-length blue-grey tunic habit, "
                 "rope belt, holding a short wooden wand forward with trembling hands, hunched frightened pose"),
    "decidida": ("determined young girl with a long braided red ponytail, ankle-length blue-grey habit with a short "
                 "shoulder cape, red trimmed hem, pointing a short crystal wand forward, confident upright stance"),
    "estudioso": ("studious bespectacled young man with neat combed brown hair, long blue-grey habit, "
                  "holding an open spellbook in front of him, leather satchel, calm focused pose"),
    "robusto": ("stocky broad-shouldered chubby teenage boy with a shaved head and round young face, short blue-grey habit with lowered hood on the "
                "shoulders, thick rope belt, leather bracers, gripping a short thick wand, sturdy stance, side profile facing right"),
    "capucha": ("slender young woman with short black bob haircut, blue-grey habit with the hood lowered behind the "
                "neck, red trimmed cuffs, a small book hanging from the belt, wand raised casting a small spark"),
    "pelirrojo": ("freckled young boy with curly ginger hair, oversized blue-grey habit with rolled up sleeves, "
                  "red sash belt, carrying a big book under one arm and a short wand in the other hand, cheerful"),
    "rubia": ("tall thin young woman with long straight blond hair, long blue-grey habit with a red trimmed "
              "shoulder capelet, holding a short wand with both hands near the chest, serious studious look"),
    "rapado": ("lanky young boy with a tonsure haircut, plain short blue-grey habit, red cord belt, "
               "barefoot sandals, clutching a small closed book to his chest, shy timid pose"),
}


def graph(prompt, seed, w=768, h=1024, steps=26, guidance=3.5, lora_strength=0.9, prefix="nv"):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "flux_dev.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1],
                                                      "lora_name": "ume_modern_pixelart.safetensors",
                                                      "strength_model": lora_strength,
                                                      "strength_clip": lora_strength}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1], "text": prompt}},
        "4": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["3", 0], "guidance": guidance}},
        "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["3", 0]}},
        "6": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "positive": ["4", 0], "negative": ["5", 0],
                                                    "latent_image": ["6", 0], "seed": seed, "steps": steps,
                                                    "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
                                                    "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["1", 2]}},
        "11": {"class_type": "RMBG", "inputs": {"image": ["8", 0], "model": "INSPYRENET", "sensitivity": 1.0,
                                                 "process_res": 1024, "mask_blur": 0, "mask_offset": 0,
                                                 "invert_output": False, "refine_foreground": False,
                                                 "unload_model": False, "background": "Alpha",
                                                 "background_color": "#222222"}},
        "20": {"class_type": "SaveImage", "inputs": {"images": ["11", 0], "filename_prefix": f"wizrless/{prefix}"}},
        "21": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": f"wizrless/{prefix}_full"}},
    }


def _fix_alpha(dest, full):
    """RMBG a veces se come caras y telas claras: suma a su mascara todo lo que no es el fondo blanco liso"""
    m = Image.open(dest).convert("RGBA")
    f = np.asarray(Image.open(full).convert("RGB")).astype(int)
    bg = np.median(np.concatenate([f[:8].reshape(-1, 3), f[-8:].reshape(-1, 3)]), 0)
    away = np.abs(f - bg).sum(-1) > 150
    a = np.asarray(m).copy()
    # solo dentro de la caja de la figura que vio RMBG, ampliada un poco
    al = a[..., 3] > 128
    ys, xs = np.nonzero(al)
    box = np.zeros_like(al)
    box[max(0, ys.min() - 60):ys.max() + 10, max(0, xs.min() - 60):xs.max() + 60] = True
    add = away & box & ~al
    a[add, :3] = f[add]
    a[add, 3] = 255
    Image.fromarray(a).save(dest)


def gen(only=None, seeds=3, seed0=7100):
    raw = OUT / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for k, desc in CONCEPTS.items():
        if only and k not in only:
            continue
        for i in range(seeds):
            seed = seed0 + i
            dest = raw / f"{k}_{seed}.png"
            if dest.exists():
                continue
            prompt = f"{desc}, {COMMON}, {STYLE}"
            outs, secs = queue_and_wait(SERVER, graph(prompt, seed, prefix=f"nv_{k}"))
            got = {}
            for nid, o in outs.items():
                for img in o.get("images", []):
                    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"],
                                                "type": img["type"]})
                    got[nid] = urllib.request.urlopen(f"{SERVER}/view?{q}").read()
            dest.write_bytes(got["20"])
            if "21" in got:
                (raw / f"{k}_{seed}_full.png").write_bytes(got["21"])
                _fix_alpha(dest, raw / f"{k}_{seed}_full.png")
            print(f"{dest.name} {secs:.0f}s", flush=True)
    (OUT / "prompts.json").write_text(json.dumps({"style": STYLE, "common": COMMON, "concepts": CONCEPTS},
                                                 indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- paso a pixel real
OUTLINE = (22, 3, 19)       # contorno de Halbert/Devium
N_COLORS = 13               # + contorno = 14


def _grid(img):
    """tamano de celda del pixel art del LoRA (autocorrelacion de bordes horizontales)"""
    a = np.asarray(img.convert("L"), np.float32)
    d = np.abs(np.diff(a, axis=1)).sum(0)
    best, bs = 0, 8
    for s in range(6, 24):
        sc = np.mean([d[o::s].sum() for o in range(s)])
        top = max(d[o::s].sum() for o in range(s))
        if top / (sc + 1e-6) > best:
            best, bs = top / (sc + 1e-6), s
    return bs


def _drop_shadow(a):
    """quita la sombra del suelo que deja RMBG: grises claros poco saturados en la franja de los pies"""
    al = a[..., 3] > 128
    ys, _ = np.nonzero(al)
    y0, y1 = ys.min(), ys.max()
    band = np.zeros_like(al)
    band[int(y1 - (y1 - y0) * 0.09):] = True
    rgb = a[..., :3].astype(np.float32) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / (mx + 1e-6)
    shadow = band & al & (sat < 0.16) & (mx > 0.28)
    a = a.copy()
    a[shadow, 3] = 0
    return a


def _cool_habit(a):
    """el habito tira a azul saturado: lo lleva a gris azulado frio (baja la saturacion de los azules)"""
    rgb = a[..., :3].astype(np.float32)
    mx, mn = rgb.max(-1), rgb.min(-1)
    hue_blue = (rgb[..., 2] >= rgb[..., 0]) & (rgb[..., 2] >= rgb[..., 1] - 6) & (mx - mn > 12)
    g = rgb.mean(-1, keepdims=True)
    k = np.where(hue_blue, 0.68, 1.0)[..., None]
    out = a.copy()
    out[..., :3] = np.clip(g + (rgb - g) * k, 0, 255).astype(np.uint8)
    return out


def _drop_fringe(a):
    """quita el halo claro del recorte: pixeles casi blancos y poco saturados en el borde de la figura"""
    rgb = a[..., :3].astype(np.float32) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    pale = (mx > 0.78) & ((mx - mn) / (mx + 1e-6) < 0.12)
    al = a[..., 3] > 128
    out = a.copy()
    for _ in range(6):
        p = np.pad(al, 1)
        edge = al & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        kill = edge & pale
        if not kill.any():
            break
        out[kill, 3] = 0
        al = out[..., 3] > 128
    return out


def pixelize(path, h_target=H_TARGET, colors=N_COLORS, flip=False, sx=1.0):
    a = _drop_shadow(np.asarray(Image.open(path).convert("RGBA")))
    a = _cool_habit(_drop_fringe(a))
    if flip:
        a = a[:, ::-1]
    al = a[..., 3] > 128
    ys, xs = np.nonzero(al)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    al = a[..., 3] > 128
    # paleta limitada elegida a resolucion completa (solo opacos); los muy oscuros pasan al contorno
    op_px = a[..., :3][al]
    q = Image.fromarray(op_px.reshape(1, -1, 3)).quantize(colors, method=Image.Quantize.MEDIANCUT, kmeans=4)
    pal = np.array(q.getpalette()[:colors * 3]).reshape(-1, 3)
    lum = pal @ np.array([30, 59, 11]) / 100
    pal[lum < 34] = OUTLINE
    full = np.full(al.shape, -1, int)
    full[al] = np.asarray(q).reshape(-1)
    dark = set(np.nonzero(lum < 34)[0].tolist())
    lum_full = a[..., :3].astype(int) @ np.array([30, 59, 11]) / 100
    # reduccion por celdas: el indice mas frecuente; el contorno gana si cubre un tercio de la celda
    body_h = h_target - 2
    w = max(1, round(a.shape[1] * body_h / a.shape[0] * sx))
    ey = np.linspace(0, a.shape[0], body_h + 1).astype(int)
    ex = np.linspace(0, a.shape[1], w + 1).astype(int)
    res = np.zeros((body_h, w, 4), np.uint8)
    for j in range(body_h):
        for i in range(w):
            c = full[ey[j]:ey[j + 1], ex[i]:ex[i + 1]].ravel()
            if (c >= 0).mean() < (0.25 if j in (0, body_h - 1) else 0.45):
                continue
            c = c[c >= 0]
            cnt = np.bincount(c, minlength=colors)
            dk = sum(cnt[d] for d in dark)
            # en la cabeza (cuarto superior) basta menos contorno: ojos, gafas y boca sobreviven a la reduccion
            need = len(c) * (0.09 if j < body_h * 0.26 else 0.33)
            k = max(dark, key=lambda d: cnt[d]) if dark and dk >= need else int(cnt.argmax())
            res[j, i, :3] = pal[k]
            res[j, i, 3] = 255
            # destellos (ojos claros en la capucha negra, cristal): un poco de luz fuerte en una celda oscura
            cell_l = lum_full[ey[j]:ey[j + 1], ex[i]:ex[i + 1]]
            cov = (full[ey[j]:ey[j + 1], ex[i]:ex[i + 1]] >= 0).mean()
            if k in dark and cov > 0.97 and j < body_h * 0.6 and (cell_l > 185).mean() >= 0.12:
                bright = a[ey[j]:ey[j + 1], ex[i]:ex[i + 1], :3][cell_l > 185]
                res[j, i, :3] = np.median(bright, 0)
            # ojos: celda de piel en la cabeza con algo oscuro dentro -> pixel de contorno
            if j < body_h * 0.3:
                r, g, b = (int(v) for v in pal[k])
                cell = lum_full[ey[j]:ey[j + 1], ex[i]:ex[i + 1]]
                if r > 140 and r > g > b and (cell < 85).mean() >= 0.07:
                    res[j, i, :3] = OUTLINE
    res = _clean(res)
    # lienzo con 1 px de margen para el contorno exterior
    can = np.zeros((h_target, w + 2, 4), np.uint8)
    can[1:-1, 1:-1] = res
    o = can[..., 3] > 0
    ring = np.zeros_like(o)
    ring[1:] |= o[:-1]; ring[:-1] |= o[1:]; ring[:, 1:] |= o[:, :-1]; ring[:, :-1] |= o[:, 1:]
    ring &= ~o
    can[ring] = (*OUTLINE, 255)
    return Image.fromarray(can)


def _clean(res):
    """quita pixeles sueltos (opacos sin vecinos y huecos de un pixel) y unifica los aislados de color"""
    op = res[..., 3] > 0
    h, w = op.shape
    for _ in range(2):
        n = np.zeros((h, w), int)
        p = np.pad(op, 1)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    n += p[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
        res[op & (n <= 1)] = 0
        hole = (~op) & (n >= 7)
        for y, x in zip(*np.nonzero(hole)):
            nb = res[max(0, y - 1):y + 2, max(0, x - 1):x + 2].reshape(-1, 4)
            nb = nb[nb[:, 3] > 0]
            res[y, x] = nb[len(nb) // 2]
        op = res[..., 3] > 0
    # pixel de color unico rodeado de otro color: toma el mayoritario de sus 4 vecinos
    key = res[..., 0].astype(int) * 65536 + res[..., 1].astype(int) * 256 + res[..., 2]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not op[y, x]:
                continue
            nb = [key[y - 1, x], key[y + 1, x], key[y, x - 1], key[y, x + 1]]
            if key[y, x] not in nb and nb.count(nb[0]) == 4 and op[y - 1, x]:
                res[y, x] = res[y - 1, x]
    return res


FLIP = {"asustado_7102"}     # mirando a la izquierda en la imagen generada


def pix(paths):
    d = OUT / "pix"
    d.mkdir(parents=True, exist_ok=True)
    for p in paths:
        p = Path(p)
        im = pixelize(p, flip=p.stem in FLIP)
        im.save(d / p.name)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(d / (p.stem + "_x4.png"))
        print(p.name, im.size)


# ---------------------------------------------------------------- hoja de comparacion
def sheet(paths, out=ROOT / "docs" / "captures" / "novicio_variantes.png", labels=None):
    hal = Image.open(ROOT / "art" / "pixel" / "halbert" / "halbert_idle.png").convert("RGBA").crop((0, 0, 80, 72))
    hal = hal.crop(hal.getbbox())
    figs = [("Halbert", hal)] + [(str(i + 1), Image.open(p).convert("RGBA")) for i, p in enumerate(paths)]
    figs = [(n, f.crop(f.getbbox())) for n, f in figs]
    mid = Image.open(ROOT / "assets" / "environment" / "claustro_px" / "bg_mid.png").convert("RGBA")
    wall = mid.resize((mid.width // 4, mid.height // 4), Image.NEAREST)   # muro del claustro a escala de juego
    K, gap, top, foot = 4, 10, 14, 6
    cw = max(f.width for _, f in figs) + gap
    H = max(f.height for _, f in figs) + top + foot
    W = cw * len(figs)
    small = Image.new("RGBA", (W, H), (58, 44, 40, 255))
    for x in range(0, W, wall.width):
        small.alpha_composite(wall, (x, H - foot - wall.height + 120))
    small = Image.blend(small, Image.new("RGBA", small.size, (40, 30, 28, 255)), 0.25)
    floor = H - foot
    for i, (n, f) in enumerate(figs):
        small.alpha_composite(f, (i * cw + (cw - f.width) // 2, floor - f.height))
    big = small.resize((W * K, H * K), Image.NEAREST)
    d = ImageDraw.Draw(big)
    yh = (floor - hal.height) * K
    d.line([(0, yh), (W * K, yh)], fill=(240, 200, 120), width=2)
    d.line([(0, floor * K), (W * K, floor * K)], fill=(240, 200, 120), width=2)
    d.text((6, yh - 14), f"alto de Halbert: {hal.height} px de juego", fill=(250, 230, 190))
    for i, (n, f) in enumerate(figs):
        d.text((i * cw * K + 8, 8), n, fill=(255, 245, 220))
        if labels and i > 0:
            d.text((i * cw * K + 8, 22), labels[i - 1], fill=(220, 210, 190))
        d.text((i * cw * K + 8, floor * K + 6), f"{f.width}x{f.height}", fill=(220, 210, 190))
    res = Image.new("RGB", (W * K, H * K + H + 30), (30, 24, 24))
    res.paste(big.convert("RGB"), (0, 0))
    ImageDraw.Draw(res).text((6, H * K + 4), "tamano real (1 px de juego = 1 px):", fill=(230, 220, 200))
    res.paste(small.convert("RGB"), (6, H * K + 22))
    res.save(out)
    print(out, res.size)


if __name__ == "__main__":
    cmd = sys.argv[1]
    args = sys.argv[2:]
    if cmd == "gen":
        only = None
        seeds, seed0 = 3, 7100
        if "--only" in args:
            only = args[args.index("--only") + 1].split(",")
        if "--seeds" in args:
            seeds = int(args[args.index("--seeds") + 1])
        if "--seed0" in args:
            seed0 = int(args[args.index("--seed0") + 1])
        gen(only, seeds, seed0)
    elif cmd == "pix":
        pix(args)
    elif cmd == "sheet":
        labels = None
        if "--labels" in args:
            i = args.index("--labels")
            labels = args[i + 1].split("|")
            args = args[:i] + args[i + 2:]
        sheet(args, labels=labels)
