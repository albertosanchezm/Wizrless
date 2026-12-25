"""Retratos de dialogo en alta resolucion a partir del pixel art de cada personaje.

Modelo: FLUX.2 [klein] base 4B (Apache-2.0) en edicion por referencia (ReferenceLatent), con Qwen3-4B (Apache-2.0)
como codificador de texto y el VAE de FLUX.2 (Apache-2.0). El sprite se amplia con vecino mas cercano y se le da al
modelo como referencia; el texto describe la lista cerrada de rasgos de cada uno.

  python tools/artgen/retratos_hd.py refs                  amplia los sprites a art/retratos_hd/refs/
  python tools/artgen/retratos_hd.py gen <quien> [--seeds N] [--seed0 S] [--variante v] [--ref archivo]
                                                           genera en art/retratos_hd/raw/<quien>_<variante>_<seed>.png
  python tools/artgen/retratos_hd.py cut <raw.png> <nombre> recorta el fondo (InSPyReNet, nodo RMBG de ComfyUI) y guarda
                                                           art/retratos_hd/cut/<nombre>.png (no sobrescribe)
  python tools/artgen/retratos_hd.py game                  copia los recortes elegidos (ELEGIDOS) a assets/ui/retratos_hd/

Necesita ComfyUI Desktop en 127.0.0.1:8000 con flux-2-klein-base-4b en diffusion_models, qwen_3_4b en
text_encoders y flux2-vae en vae. Nada de art/retratos_hd/ se sobrescribe: si el archivo existe, se salta.
"""
import json
import random
import shutil
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
from sprite_gen import queue_and_wait, upload_image  # noqa: E402

SERVER = "http://127.0.0.1:8000"
OUT = ROOT / "art" / "retratos_hd"
GAME = ROOT / "assets" / "ui" / "retratos_hd"

STYLE = ("dark fantasy game character portrait illustration, painterly 2D concept art with clean readable shapes, "
         "bust portrait from the chest up, soft cel shading, cool moonlight from the upper left, "
         "plain flat light grey background, no text, no frame")

TRAITS = {
    "halbert": (
        "Turn this pixel art character into a detailed high resolution illustrated bust portrait of the same "
        "character, facing right in three-quarter view. Keep exactly his design: a deep violet hood whose pointed tip "
        "falls backwards behind the head, the face completely hidden in total black shadow with no facial features "
        "at all, only two glowing pale eyes visible inside the darkness, a torn ragged maroon cape over the "
        "shoulders fastened with a copper clasp and a copper-orange scarf at the neck, violet tunic underneath, "
        "a gnarled wooden staff held near the shoulder. Same violet, maroon and copper colours as the sprite. "),
    "devium": (
        "Turn this pixel art character into a detailed high resolution illustrated bust portrait of the same "
        "character, facing left in three-quarter view. Keep exactly his design: a midnight blue hood and habit, "
        "two curved translucent ice crystal horns growing out of the hood and sweeping outwards and upwards, "
        "the face completely hidden in total black shadow with no facial features, only two glowing white-cyan eyes, "
        "a frost-covered collar with small icicles, a dull dark red round brooch on the chest, dark maroon lining, "
        "a frozen ice staff with a crystal head. Same midnight blue, ice cyan and dull red colours as the sprite. "),
}
VARIANTES = {
    "normal": "",
    "vencido": ("He is defeated and kneeling, exhausted, head bowed low, shoulders slumped, the eyes dim and "
                "half-closed, the ice horns cracked and dull, frost melting. "),
}

REFS = {
    "halbert": ("art/pixel/halbert/halbert_idle.png", (0, 0, 72, 72)),
    "devium": ("art/pixel/devium/devium_hielo_ref.png", (0, 0, 80, 64)),
}


def save_new(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        print("se conserva", p.relative_to(ROOT))
        return p
    im.save(p)
    print("escrito", p.relative_to(ROOT))
    return p


def refs():
    for who, (src, box) in REFS.items():
        im = Image.open(ROOT / src).convert("RGBA").crop(box)
        bb = im.getbbox()
        im = im.crop(bb)
        k = max(1, 768 // max(im.size))
        big = im.resize((im.width * k, im.height * k), Image.NEAREST)
        canvas = Image.new("RGBA", (1024, 1024), (200, 200, 204, 255))
        canvas.alpha_composite(big, ((1024 - big.width) // 2, (1024 - big.height) // 2))
        save_new(canvas.convert("RGB"), OUT / "refs" / f"{who}_ref.png")


def graph(ref_name, prompt, seed, steps=40, cfg=4.0, size=1024):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-base-4b.safetensors",
                                                     "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "LoadImage", "inputs": {"image": ref_name}},
        "5": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["4", 0], "upscale_method": "nearest-exact",
                                                                  "megapixels": 1.0, "resolution_steps": 16}},
        "6": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "8": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["7", 0], "latent": ["6", 0]}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["2", 0]}},
        "10": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["9", 0], "latent": ["6", 0]}},
        "11": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["10", 0],
                                                     "cfg": cfg}},
        "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "13": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "14": {"class_type": "Flux2Scheduler", "inputs": {"steps": steps, "width": size, "height": size}},
        "15": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": size, "height": size, "batch_size": 1}},
        "16": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["11", 0],
                                                                 "sampler": ["13", 0], "sigmas": ["14", 0],
                                                                 "latent_image": ["15", 0]}},
        "17": {"class_type": "VAEDecode", "inputs": {"samples": ["16", 0], "vae": ["3", 0]}},
        "18": {"class_type": "SaveImage", "inputs": {"images": ["17", 0], "filename_prefix": "retratos_hd/tmp"}},
    }


def fetch(outputs, node):
    img = outputs[node]["images"][0]
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
    return urllib.request.urlopen(f"{SERVER}/view?{q}").read()


def gen(who, seeds=4, seed0=None, variante="normal", ref=None):
    ref_path = Path(ref) if ref else OUT / "refs" / f"{who}_ref.png"
    name = upload_image(SERVER, ref_path)
    prompt = TRAITS[who] + VARIANTES[variante] + STYLE
    seed0 = seed0 if seed0 is not None else random.randint(0, 10**6)
    for s in range(seed0, seed0 + seeds):
        p = OUT / "raw" / f"{who}_{variante}_{s}.png"
        if p.exists():
            print("ya existe", p.name)
            continue
        out, t = queue_and_wait(SERVER, graph(name, prompt, s), timeout=900)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(fetch(out, "18"))
        print(f"{p.relative_to(ROOT)} {t:.0f}s", flush=True)


def cut(raw, nombre):
    dst = OUT / "cut" / f"{nombre}.png"
    if dst.exists():
        print("se conserva", dst.relative_to(ROOT))
        return
    name = upload_image(SERVER, raw)
    g = {
        "1": {"class_type": "LoadImage", "inputs": {"image": name}},
        # InSPyReNet (MIT), ya descargado; RMBG-2.0 no: su licencia es no comercial
        "2": {"class_type": "RMBG", "inputs": {"image": ["1", 0], "model": "INSPYRENET",
                                               "sensitivity": 1.0, "process_res": 1024, "mask_blur": 0,
                                               "mask_offset": 0, "invert_output": False, "refine_foreground": True,
                                               "background": "Alpha"}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["2", 0], "filename_prefix": "retratos_hd/cut"}},
    }
    out, _ = queue_and_wait(SERVER, g, timeout=600)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(fetch(out, "3"))
    print("escrito", dst.relative_to(ROOT))


# recortes que usa el juego: nombre en assets/ui/retratos_hd/ -> recorte en art/retratos_hd/cut/
ELEGIDOS = {
    "halbert_normal.png": "H5.png",
    "devium_normal.png": "D5.png",
    "devium_vencido.png": "D5.png",      # derivado del normal (ver _vencido): las 4 generadas (raw/devium_vencido_
                                         # 400-403) salen fieles pero de pie y enteras, sin aire de derrota
}
# original de cada recorte (para rellenar los agujeros que el recorte abre dentro de la figura: los ojos)
ORIGINALES = {
    "H5.png": "elegidos/halbert_tmp_00015.png",     # ComfyUI retratos_hd/tmp_00015_ (= raw/halbert_normal_106)
    "D5.png": "elegidos/devium_tmp_00019.png",      # ComfyUI retratos_hd/tmp_00019_ (= raw/devium_vencido_302)
}
GAME_H = 660   # alto en el juego: el hueco mide 330 en la base 1920x1080, asi queda nitido hasta 4K


def _fit(im):
    im = im.crop(im.getbbox())
    k = GAME_H / im.height
    return im.resize((round(im.width * k), GAME_H), Image.LANCZOS)


def _eyes(im):
    """Separa los ojos de Halbert: capa blanca aparte (el juego la tine del color del alma) y, en el retrato,
    el hueco de los ojos relleno con la sombra de la cara."""
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = a[..., :3].mean(axis=2)
    sat = a[..., :3].max(axis=2) - a[..., :3].min(axis=2)
    h, w = lum.shape
    # la cara en sombra: lo muy oscuro del tercio de arriba; los ojos, lo claro y sin color dentro de ella
    from scipy import ndimage
    dark = (lum < 0.1) & (a[..., 3] > 0.9)
    dark[h // 2:] = False
    lab, n = ndimage.label(dark)
    sizes = ndimage.sum(np.ones_like(lum), lab, range(1, n + 1))
    face = ndimage.binary_fill_holes(lab == (int(np.argmax(sizes)) + 1))
    face = ndimage.binary_erosion(face, iterations=4)   # sin el borde de la capucha
    m = np.clip((lum - 0.4) / 0.4, 0, 1) * (sat < 0.35) * face
    base = a.copy()
    shadow = np.median(a[..., :3][dark], axis=0)
    base[..., :3] = base[..., :3] * (1 - m[..., None]) + shadow * m[..., None]
    eyes = np.zeros_like(a)
    eyes[..., :3] = 1.0
    eyes[..., 3] = m
    return (Image.fromarray((base * 255).astype(np.uint8), "RGBA"),
            Image.fromarray((eyes * 255).astype(np.uint8), "RGBA"))


def _clean(cut_im, raw_path):
    """recorte limpio: los huecos cerrados dentro de la figura (ojos claros que el recorte tomo por fondo) vuelven
    opacos con el color del original; el borde pierde el halo claro del fondo (se oscurece hacia el color de dentro)"""
    from scipy import ndimage
    a = np.asarray(cut_im).astype(np.float32) / 255.0
    alpha = a[..., 3]
    solid = alpha > 0.5
    filled = ndimage.binary_fill_holes(solid)
    holes = filled & ~solid
    holes = ndimage.binary_dilation(holes, iterations=2) & filled
    if raw_path is not None and holes.any():
        raw = np.asarray(Image.open(raw_path).convert("RGB")).astype(np.float32) / 255.0
        a[..., :3][holes] = raw[holes]
        alpha[holes] = 1.0
    # halo: en el borde semitransparente, el color se toma del interior mas cercano
    inner = alpha > 0.95
    _, idx = ndimage.distance_transform_edt(~inner, return_indices=True)
    edge = (alpha > 0.0) & ~inner
    near = a[..., :3][idx[0], idx[1]]
    a[..., :3][edge] = near[edge]
    alpha[alpha < 0.08] = 0.0
    a[..., 3] = alpha
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA")


def _vencido(im):
    """Devium vencido desde el normal: mas oscuro y apagado, el hielo sin brillo, los ojos casi apagados y el busto
    algo hundido (mas bajo en el hueco)"""
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb = a[..., :3]
    lum = rgb.mean(axis=2, keepdims=True)
    eyes = (rgb[..., 2] > 0.75) & (rgb[..., 0] < 0.75) & (lum[..., 0] > 0.6)
    h = a.shape[0]
    eyes[int(h * 0.45):] = False
    rgb = lum + (rgb - lum) * 0.6
    rgb = rgb * 0.62
    rgb[eyes] = rgb[eyes] * 0.55
    a[..., :3] = rgb
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA")
    sunk = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sunk.alpha_composite(out.rotate(-4, resample=Image.BICUBIC), (0, int(h * 0.06)))
    return sunk


def game():
    GAME.mkdir(parents=True, exist_ok=True)
    for dst, src in ELEGIDOS.items():
        raw = ORIGINALES.get(src)
        im = _clean(Image.open(OUT / "cut" / src).convert("RGBA"), OUT / raw if raw else None)
        im = _fit(im)
        if dst == "devium_vencido.png":
            im = _vencido(im)
        if dst.startswith("halbert"):
            im, eyes = _eyes(im)
            eyes.save(GAME / "halbert_ojos.png")
        im.save(GAME / dst)
        print("juego:", dst, im.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)

    def opt(k, d=None, f=str):
        return f(a[a.index(k) + 1]) if k in a else d

    if a[0] == "refs":
        refs()
    elif a[0] == "gen":
        gen(a[1], opt("--seeds", 4, int), opt("--seed0", None, int), opt("--variante", "normal"), opt("--ref"))
    elif a[0] == "cut":
        cut(a[1], a[2])
    elif a[0] == "game":
        game()
