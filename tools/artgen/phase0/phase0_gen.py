"""Fase 0 de Wizardless: prueba de estilo isometrico (pixel vs pintado) con ComfyUI local.

Genera Halbert, un brasero de azufre, un suelo de losas goticas y un muro de claustro en dos estilos:
  - pixel:   Flux dev + LoRA ume_modern_pixelart, reducido a cuadricula y ajustado a la paleta del art bible
             (mismo pipeline que tools/comfyui/sprite_gen.py, cambiando "side view" por vista isometrica).
  - pintado: Flux dev sin LoRA, "hand-painted prerendered 3D game sprite, diablo 2 style", sin pixelizar
             ni cuantizar, fondo quitado (RMBG/INSPYRENET) y escalado con Lanczos.
Despues monta una captura falsa 1280x720 por estilo (mock_pixel.png, mock_pintado.png).

Uso (ComfyUI Desktop abierto en el puerto 8000):
    python tools/artgen/phase0/phase0_gen.py                 # todo
    python tools/artgen/phase0/phase0_gen.py --only halbert  # un asset
    python tools/artgen/phase0/phase0_gen.py --mock-only     # rehacer solo las capturas falsas

Salida: art/phase0/<estilo>_<tipo>_v<N>.png (+ _raw a 1024 px). No modifica sprite_gen.py.
"""
import argparse
import json
import random
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
import palette as wpal  # noqa: E402
import sprite_gen as sg  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

OUT = ROOT / "art" / "phase0"
SERVER = "http://127.0.0.1:8000"
BASE_SEED = 20261220

ISO = "isometric 3/4 top-down view, 2:1 isometric game, diablo-like"
WORLD = sg.WORLD_COLORS
FIRE = "vivid magenta crimson sulfur magic fire fading to white at the core, not orange"

PIXEL_STYLE = (f"pixel art sprite, 16-bit game, dark gothic fantasy, {ISO}, flat colors, hard pixel edges, "
               "no anti-aliasing, limited palette, dark outline, plain flat white background")
PAINT_STYLE = (f"hand-painted prerendered 3D game sprite, diablo 2 style, {ISO}, dark gothic fantasy, "
               "painterly detail, soft rim light, plain flat white background")
# El suelo se genera como textura cenital y se proyecta a rombo 2:1 en Pillow (tileable siempre).
PIXEL_TILE = ("pixel art seamless square tile texture, top-down view, 16-bit game, dark gothic fantasy, flat colors, "
              "hard pixel edges, no anti-aliasing, limited palette")
PAINT_TILE = ("hand-painted seamless square tile texture, top-down orthographic view, diablo 2 style, "
              "dark gothic fantasy, painterly detail")

# name: (prompt, variantes, pixel_scale, pixel_colors, palette, quitar_fondo, es_suelo, alto_pintado)
ASSETS = {
    "halbert": ("young novice wizard boy, long ash grey robe with the hood up covering his head, holding a staff "
                "topped with a glowing electric cyan crystal, standing idle, full body visible, single character, "
                f"readable silhouette, {WORLD}", 4, 16, 16, ("spell", "ice"), True, False, 256),
    "brasero": (f"single iron brazier on three legs filled with burning coals, {FIRE}, full object visible, "
                f"{WORLD}", 2, 16, 14, ("spell", "fire"), True, False, 192),
    "suelo": (f"gothic cathedral floor of large worn grey stone slabs with cracks and mortar lines, {WORLD}",
              2, 16, 12, ("world", None), False, True, 256),
    "muro": ("single straight segment of a gothic cloister wall with a pointed stone arch and a pillar, "
             f"weathered grey stone blocks, full object visible, {WORLD}", 2, 8, 16, ("world", None), True, False, 320),
}


def fetch(outputs, server):
    """Descarga las imagenes de salida de ComfyUI: {prefijo_sin_contador: bytes}."""
    res = {}
    for node_out in outputs.values():
        for img in node_out.get("images", []):
            q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
            key = img["filename"].rsplit("_", 2)[0]
            res[key] = urllib.request.urlopen(f"{server}/view?{q}").read()
    return res


def paint_graph(text, seed, remove_bg, prefix, steps=24, guidance=3.5):
    """Flux dev sin LoRA -> 1024 px -> (RMBG alfa) -> guardar. Sin pixelizar ni cuantizar."""
    g = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "flux_dev.safetensors"}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": text}},
        "4": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["3", 0], "guidance": guidance}},
        "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["3", 0]}},
        "6": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0],
                                                    "latent_image": ["6", 0], "seed": seed, "steps": steps, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["1", 2]}},
        "23": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": f"wizardless/{prefix}_raw"}},
    }
    if remove_bg:
        g["11"] = {"class_type": "RMBG", "inputs": {"image": ["8", 0], "model": "INSPYRENET", "sensitivity": 1.0,
                                                     "process_res": 1024, "mask_blur": 0, "mask_offset": 0,
                                                     "invert_output": False, "refine_foreground": True,
                                                     "unload_model": False, "background": "Alpha",
                                                     "background_color": "#222222"}}
        g["20"] = {"class_type": "SaveImage", "inputs": {"images": ["11", 0], "filename_prefix": f"wizardless/{prefix}_cut"}}
    return g


def crop_alpha(im):
    bb = im.getchannel("A").getbbox() if im.mode == "RGBA" else None
    return im.crop(bb) if bb else im


def iso_diamond(tex, width, resample):
    """Proyecta una textura cuadrada cenital a rombo 2:1 de `width` px de ancho."""
    tex = tex.convert("RGBA")
    big = tex.resize((width, width), resample).rotate(45, resample=Image.NEAREST if resample == Image.NEAREST else Image.BICUBIC, expand=True)
    d = big.resize((width, width // 2), resample)
    # recorta al rombo exacto
    mask = Image.new("L", d.size, 0)
    ImageDraw.Draw(mask).polygon([(width // 2, 0), (width - 1, width // 4), (width // 2, width // 2 - 1),
                                  (0, width // 4)], fill=255)
    d.putalpha(mask)
    return d


def gen_pixel(name, spec, server, log):
    prompt, n, scale, colors, (pal, elem), bg, is_floor, _ = spec
    style = PIXEL_TILE if is_floor else PIXEL_STYLE
    for i in range(n):
        seed = BASE_SEED + i
        prefix = f"phase0/pixel_{name}_v{i + 1}"
        g = sg.build_prompt(prompt, style, seed, 1024, 1024, scale, colors, bg, 24, 3.5,
                            "ume_modern_pixelart.safetensors", 1.0, prefix, 4)
        outputs, secs = sg.queue_and_wait(server, g)
        files = fetch(outputs, server)
        base = f"pixel_{name}_v{i + 1}"
        raw = files.get(f"{base}_raw")
        (OUT / f"{base}_raw.png").write_bytes(raw)
        sprite = Image.open(__import__("io").BytesIO(files[base]))
        sprite = wpal.apply_palette(sprite, wpal.get_palette(pal, elem))
        if is_floor:
            sprite.convert("RGB").save(OUT / f"{base}_textura.png")
            sprite = iso_diamond(sprite, 64, Image.NEAREST)
        sprite.save(OUT / f"{base}.png")
        sprite.resize((sprite.width * 4, sprite.height * 4), Image.NEAREST).save(OUT / f"{base}_x4.png")
        log.append((base, secs))
        print(f"  {base}: {secs:.1f}s ({sprite.width}x{sprite.height})")


def gen_paint(name, spec, server, log):
    prompt, n, _, _, _, bg, is_floor, height = spec
    style = PAINT_TILE if is_floor else PAINT_STYLE
    for i in range(n):
        seed = BASE_SEED + 100 + i
        base = f"pintado_{name}_v{i + 1}"
        g = paint_graph(f"{prompt}, {style}", seed, bg, f"phase0/{base}")
        outputs, secs = sg.queue_and_wait(server, g)
        files = fetch(outputs, server)
        io = __import__("io")
        (OUT / f"{base}_raw.png").write_bytes(files[f"{base}_raw"])
        if is_floor:
            tex = Image.open(io.BytesIO(files[f"{base}_raw"])).convert("RGB")
            tex.resize((512, 512), Image.LANCZOS).save(OUT / f"{base}_textura.png")
            im = iso_diamond(tex.resize((512, 512), Image.LANCZOS), 256, Image.LANCZOS)
        else:
            im = crop_alpha(Image.open(io.BytesIO(files[f"{base}_cut"])).convert("RGBA"))
            im = im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS)
        im.save(OUT / f"{base}.png")
        log.append((base, secs))
        print(f"  {base}: {secs:.1f}s ({im.width}x{im.height})")


# ---------------------------------------------------------------- capturas falsas
def mock(style, out_path, choose=1, hero_path=None, brazier_path=None, hero_k=2.6, brazier_k=2.2):
    """Captura falsa: rejilla isometrica de suelo, muro, brasero y Halbert encima."""
    pixel = style == "pixel"
    W, H = (640, 360) if pixel else (1280, 720)       # pixel: se compone a 640x360 y se escala x2
    tw = 64 if pixel else 128                           # ancho de baldosa (2:1)
    th = tw // 2
    rs = Image.NEAREST if pixel else Image.LANCZOS
    v = f"v{choose}"
    canvas = Image.new("RGBA", (W, H), (12, 12, 16, 255))
    ox, oy = W // 2, -th * 2

    def to_screen(gx, gy):
        return ox + (gx - gy) * tw // 2, oy + (gx + gy) * th // 2

    # Suelo: plano continuo (texturas cenitales v1/v2 espejadas para ocultar costuras) proyectado a 2:1
    texs = [Image.open(OUT / f"{style}_suelo_v{k}_textura.png").convert("RGBA").resize((tw, tw), rs) for k in (1, 2)]
    n = 22
    plane = Image.new("RGBA", (n * tw, n * tw))
    for gy in range(n):
        for gx in range(n):
            t = texs[1] if (gx * 7 + gy * 13) % 5 == 0 else texs[0]
            if gx % 2:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if gy % 2:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            plane.paste(t, (gx * tw, gy * tw))
    plane = plane.rotate(45, resample=Image.NEAREST if pixel else Image.BICUBIC, expand=True)
    plane = plane.resize((plane.width * 10 // 14, plane.height * 10 // 28), rs)
    canvas.alpha_composite(plane, (W // 2 - plane.width // 2, H // 2 - plane.height // 2))

    def place(img, gx, gy, target_h):
        img = crop_alpha(img.convert("RGBA"))
        if pixel:
            f = max(1, round(target_h / img.height)) if img.height < target_h else 1
            img = img.resize((img.width * f, img.height * f), Image.NEAREST)
        else:
            img = img.resize((round(img.width * target_h / img.height), target_h), Image.LANCZOS)
        x, y = to_screen(gx, gy)
        # sombra de contacto
        sh = Image.new("RGBA", (img.width, max(4, img.width // 3)), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(0, 0, 0, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(2 if pixel else 4))
        canvas.alpha_composite(sh, (x - sh.width // 2, y + th // 2 - sh.height // 2))
        canvas.alpha_composite(img, (x - img.width // 2, y + th // 2 - img.height))

    wall = Image.open(OUT / f"{style}_muro_{v}.png")
    brazier = Image.open(brazier_path or OUT / f"{style}_brasero_{v}.png")
    hero = Image.open(hero_path or OUT / f"{style}_halbert_{v}.png")
    # un tramo de muro al fondo
    place(wall, 8, 3, int(th * 7))
    if pixel:
        place(brazier, 7, 8, 0)
        place(brazier, 11, 6, 0)
        place(hero, 9, 9, 0)
    else:
        place(brazier, 7, 8, int(th * brazier_k))
        place(brazier, 11, 6, int(th * brazier_k))
        place(hero, 9, 9, int(th * hero_k))
    # tinte magenta alrededor de los braseros (luz de azufre)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for gx, gy in ((7, 8), (11, 6)):
        x, y = to_screen(gx, gy)
        r = tw * 1.4
        gd.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(200, 20, 90, 40))
    glow = glow.filter(ImageFilter.GaussianBlur(tw // 3))
    canvas.alpha_composite(glow)
    if pixel:
        canvas = canvas.resize((1280, 720), Image.NEAREST)
    canvas.convert("RGB").save(out_path)
    print(f"  {out_path.relative_to(ROOT)}")


def main():
    p = argparse.ArgumentParser(description="Fase 0: prueba de estilo isometrico")
    p.add_argument("--only", choices=sorted(ASSETS))
    p.add_argument("--style", choices=["pixel", "pintado"])
    p.add_argument("--mock-only", action="store_true")
    p.add_argument("--pick", type=int, default=1, help="variante usada en las capturas falsas")
    p.add_argument("--server", default=SERVER)
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    if not a.mock_only:
        for name, spec in ASSETS.items():
            if a.only and name != a.only:
                continue
            if a.style in (None, "pixel"):
                gen_pixel(name, spec, a.server, log)
            if a.style in (None, "pintado"):
                gen_paint(name, spec, a.server, log)
        (OUT / "tiempos.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    for style in ("pixel", "pintado"):
        try:
            mock(style, OUT / f"mock_{style}.png", a.pick)
            if style == "pintado" and (OUT / "brasero_3d.png").exists() and (OUT / "halbert_8dir_frames").exists():
                # variante con Halbert y brasero renderizados desde 3D (tools/artgen/blender/render_iso.py)
                mock(style, OUT / "mock_pintado_3d.png", a.pick,
                     hero_path=OUT / "halbert_8dir_frames" / "halbert_8dir_d7.png",
                     brazier_path=OUT / "brasero_3d.png", hero_k=3.4, brazier_k=1.8)
        except FileNotFoundError as e:
            print(f"  sin captura {style}: falta {e.filename}")


if __name__ == "__main__":
    main()
