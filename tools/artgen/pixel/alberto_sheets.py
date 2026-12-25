"""Corta en fotogramas limpios las hojas de sprites que deja Alberto (sin tocar los originales).

  python tools/artgen/pixel/alberto_sheets.py

Lee assets/characters/evil_cat_sprites.png (celdas 80x64, 12 x 5) y assets/characters/novice_sprites.png (celdas
64x64, 14 x 5) y escribe copias en art/pixel/evil_cat/ y art/pixel/novicio_hoja/: un png por animacion (tira
horizontal), un png por fotograma en frames/, gif y <nombre>.json (celda, pies, fotogramas). Alfa binario (umbral
128: la hoja del gato trae algun borde semitransparente), pixel nativo y la linea de pies a la misma altura en
todas las animaciones. Si Alberto cambia una hoja, basta con volver a lanzarlo; si cambia la distribucion, se
retocan las tablas ROWS de abajo.
Tambien compone docs/captures/sprites_alberto.png: los personajes junto a Halbert y el novicio actual a la misma
escala, y todas las animaciones.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "characters"
CAP = ROOT / "docs" / "captures"

SHEETS = {
    "evil_cat": {
        "file": "evil_cat_sprites.png", "cell": (80, 64), "faces": "left",
        "ground": 47,          # fila de los pies en la hoja (de pie)
        "out_ground": 58,      # fila de los pies en la celda de salida (deja sitio a los que quedan por debajo)
        # nombre provisional -> (fila, [columnas]); lo dudoso lleva "?" en el informe
        "rows": {
            "idle": (0, list(range(8))),
            "run": (1, list(range(8))),
            "pounce": (2, [0, 1, 2]),
            "hit": (2, [4, 5, 6, 7]),
            "death": (2, [9, 10]),
            "attack": (3, [0, 1, 2, 3, 4, 5]),
            "walk": (4, list(range(12))),
            "extra_lie": (0, [10, 11]),
            "extra_flash": (1, [9, 10, 11]),
            "extra_stand": (3, [7]),
        },
        "fps": {"idle": 8, "run": 12, "pounce": 10, "hit": 12, "death": 6, "attack": 12, "walk": 10},
    },
    "novicio_hoja": {
        "file": "novice_sprites.png", "cell": (64, 64), "faces": "right",
        "ground": 63, "out_ground": 63,
        "rows": {
            "walk": (0, list(range(7))),
            "idle": (1, list(range(5))),
            "cast": (2, list(range(5))),
            "death": (3, list(range(12))),
        },
        "fps": {"walk": 10, "idle": 6, "cast": 10, "death": 10},
    },
}


def cut(name, cfg):
    sheet = np.asarray(Image.open(SRC / cfg["file"]).convert("RGBA")).copy()
    sheet[:, :, 3] = np.where(sheet[:, :, 3] >= 128, 255, 0)
    cw, ch = cfg["cell"]
    shift = cfg["out_ground"] - cfg["ground"]
    out = ROOT / "art" / "pixel" / name
    (out / "frames").mkdir(parents=True, exist_ok=True)
    meta = {"name": name, "source": cfg["file"], "faces": cfg["faces"], "cell": [cw, ch],
            "feet_y": cfg["out_ground"], "frames": {}, "fps": cfg["fps"]}
    anims = {}
    for an, (r, cols) in cfg["rows"].items():
        frames = []
        for c in cols:
            cell = sheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            f = np.zeros_like(cell)
            if shift >= 0:
                f[shift:] = cell[:ch - shift]
            else:
                f[:ch + shift] = cell[-shift:]
            frames.append(f)
        anims[an] = frames
        Image.fromarray(np.concatenate(frames, axis=1)).save(out / f"{name}_{an}.png")
        for i, f in enumerate(frames):
            Image.fromarray(f).save(out / "frames" / f"{an}_{i:02d}.png")
        gif(frames, out / f"{name}_{an}.gif", cfg["fps"].get(an, 8))
        meta["frames"][an] = len(frames)
    (out / f"{name}.json").write_text(json.dumps(meta, indent=1))
    return anims


def gif(frames, path, fps, k=4):
    ims = []
    for f in frames:
        bg = Image.new("RGBA", (f.shape[1] * k, f.shape[0] * k), (46, 38, 44, 255))
        bg.alpha_composite(Image.fromarray(f).resize((f.shape[1] * k, f.shape[0] * k), Image.NEAREST))
        ims.append(bg.convert("P", palette=Image.ADAPTIVE))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0, disposal=2)


def trim(im):
    a = np.asarray(im)
    ys, xs = np.nonzero(a[:, :, 3] > 0)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def sheet(cat, nov):
    k = 3
    bgc = (46, 38, 44, 255)
    hal = trim(Image.open(ROOT / "art/pixel/halbert/halbert_idle.png").convert("RGBA").crop((0, 0, 80, 72)))
    novc = trim(Image.open(ROOT / "art/pixel/novicio_c/novicio_c_ref.png").convert("RGBA"))
    brig = trim(Image.open(SRC / "Brightum.png").convert("RGBA"))
    newn = trim(Image.fromarray(nov["idle"][0]))
    catf = trim(Image.fromarray(cat["idle"][0]))
    line = [(hal, "Halbert"), (novc, "novicio actual"), (newn, "novice_sprites"), (catf, "evil_cat"),
            (brig, "Brightum")]
    rows = [("evil_cat", cat, 80), ("novicio_hoja", nov, 64)]
    maxw = max(len(fr) * cw for _, an, cw in rows for fr in an.values()) * 2 + 180
    W = max(maxw, sum(im.width * k + 40 for im, _ in line) + 80)
    H = 60 + max(im.height for im, _ in line) * k + 60
    for _, an, cw in rows:
        H += 30 + len(an) * (64 * 2 + 8)
    img = Image.new("RGBA", (W, H), bgc)
    d = ImageDraw.Draw(img)
    d.text((20, 10), "misma escala (x3, pixeles de juego), pies en la misma linea", fill=(235, 225, 210, 255))
    base = 40 + max(im.height for im, _ in line) * k
    x = 30
    for im, t in line:
        big = im.resize((im.width * k, im.height * k), Image.NEAREST)
        img.alpha_composite(big, (x, base - big.height))
        d.text((x, base + 8), "%s (%d px)" % (t, im.height), fill=(200, 200, 220, 255))
        x += big.width + 40
    d.line([(20, base), (W - 20, base)], fill=(120, 100, 90, 255))
    y = base + 50
    for title, an, cw in rows:
        d.text((20, y), title, fill=(235, 225, 210, 255))
        y += 24
        for a, frames in an.items():
            d.text((20, y + 20), "%s (%d)" % (a, len(frames)), fill=(200, 200, 220, 255))
            x = 150
            for f in frames:
                im = Image.fromarray(f).resize((f.shape[1] * 2, f.shape[0] * 2), Image.NEAREST)
                img.alpha_composite(im, (x, y))
                x += im.width
            y += 64 * 2 + 8
    CAP.mkdir(parents=True, exist_ok=True)
    img = img.crop((0, 0, W, y + 10))
    img.save(CAP / "sprites_alberto.png")


# ---------------------------------------------------------------- exportacion al juego
# assets/characters/<carpeta>/: tiras x4 mirando a la derecha (la hoja del gato mira a la izquierda: se refleja,
# sin redibujar) y <carpeta>_side.json para SideFrames. Colores de Alberto tal cual.
EXPORT = {
    "gato": {"src": "evil_cat", "mirror": True, "feet": (40, 59), "top": 20,
             "anims": {"idle": ("idle", None), "walk": ("walk", None), "run": ("run", None),
                       "crouch": ("extra_flash", [2]), "pounce": ("pounce", None), "attack": ("attack", None),
                       "hit": ("hit", None), "death": ("death", None)}},
    "acolito": {"src": "novicio_hoja", "mirror": False, "feet": (32, 64), "top": 12,
                "cast_tip": (52, 22),
                "anims": {"idle": ("idle", None), "run": ("walk", None), "attack": ("cast", None),
                          "hit": ("idle", [0, 0]), "death": ("death", None)}},
}


def export(folder, cfg, anims):
    out = ROOT / "assets" / "characters" / folder
    out.mkdir(parents=True, exist_ok=True)
    first = next(iter(anims.values()))[0]
    ch, cw = first.shape[:2]
    fx, fy = cfg["feet"]
    meta = {"name": folder, "faces": "right", "pixel": 4, "cell": [cw * 4, ch * 4], "source": cfg["src"],
            "frames": {}, "anims": {}, "pivot": [fx * 4, fy * 4],
            "godot_offset": [(cw // 2 - fx) * 4, (ch // 2 - fy) * 4], "height": (fy - cfg["top"]) * 4}
    if "cast_tip" in cfg:
        meta["cast_tip"] = [(cfg["cast_tip"][0] - fx) * 4, (cfg["cast_tip"][1] - fy) * 4]
    for an, (src, idx) in cfg["anims"].items():
        frames = anims[src] if idx is None else [anims[src][i] for i in idx]
        if cfg["mirror"]:
            frames = [np.ascontiguousarray(f[:, ::-1]) for f in frames]
        im = Image.fromarray(np.concatenate(frames, axis=1))
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(out / f"{folder}_{an}.png")
        meta["frames"][an] = len(frames)
        meta["anims"][an] = f"{folder}_{an}.png"
    (out / f"{folder}_side.json").write_text(json.dumps(meta, indent=1))


def main():
    cat = cut("evil_cat", SHEETS["evil_cat"])
    nov = cut("novicio_hoja", SHEETS["novicio_hoja"])
    sheet(cat, nov)
    export("gato", EXPORT["gato"], cat)
    export("acolito", EXPORT["acolito"], nov)
    print("ok", {n: {a: len(f) for a, f in x.items()} for n, x in (("evil_cat", cat), ("novicio_hoja", nov))})


if __name__ == "__main__":
    main()
