"""Genera sprites pixel-art para Wizrless con ComfyUI local (Flux dev + LoRA pixel-art).

Adaptado de Returnless (tools/comfyui/sprite_gen.py). Estilo y tamanos segun design/art/art-bible.md:
mundo desaturado (gris piedra, oxido, verdin), hechizos con color saturado no naturalista,
personajes legibles en silueta, frames de jugador de 64x64.

Uso (con ComfyUI Desktop abierto, puerto 8000 por defecto):
    python tools/comfyui/sprite_gen.py "young wizard in long grey hooded robes, idle pose" --kind character --name halbert_idle
    python tools/comfyui/sprite_gen.py "armored soldier of the order with spear" --kind enemy --name soldier
    python tools/comfyui/sprite_gen.py "horned demon sorcerer with cape" --kind boss --name devium
    python tools/comfyui/sprite_gen.py "fireball projectile" --kind spell --element fire --name fireball
    python tools/comfyui/sprite_gen.py "cracked gothic stone wall with moss" --kind tile --name wall_moss
    python tools/comfyui/sprite_gen.py "..." --kind prop --variants 4      # 4 semillas distintas de una vez
    python tools/comfyui/sprite_gen.py "..." --ui workflow.json            # solo exporta el workflow para ComfyUI

Pipeline: Flux dev + ume_modern_pixelart -> 1024px -> quitar fondo (InSPyReNet)
-> reducir (nearest) a cuadricula real -> paleta de N colores -> PNG con alfa.
Guarda en assets/sprites/ai/<kind>/: el sprite, una vista previa ampliada (_xN) y el original (_raw).

Requisitos en ComfyUI: models/checkpoints/flux_dev.safetensors, models/loras/ume_modern_pixelart.safetensors
y el nodo personalizado ComfyUI-RMBG (nodo "RMBG", modelo INSPYRENET).
"""
import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import palette as wpal  # noqa: E402  paleta maestra del art bible

# Parte tecnica comun: es lo que hace que la LoRA + la reduccion den pixel art limpio.
BASE_STYLE = (
    "pixel art sprite, 16-bit metroidvania game, dark gothic fantasy, side view, flat colors, "
    "hard pixel edges, no anti-aliasing, limited palette, dark outline, plain flat white background"
)

# Paleta del mundo (art bible 4.1): desaturada, origen material.
WORLD_COLORS = "desaturated muted palette, ash grey stone, dark slate shadows, rust brown accents, verdigris, bone beige"

# Familias de hechizo (art bible 4.2): colores que el mundo no produce.
ELEMENTS = {
    "fire": "vivid magenta crimson magic fire fading to white at the core, not orange",
    "ice": "electric cyan magic ice crystals with white facets, not pale blue",
    "shadow": "deep violet void magic with luminous violet edges",
    "lightning": "acid yellow plasma lightning pulsing to near white",
    "conjuration": "amber gold arcane geometric construct with hard edges",
    "dissolution": "acid green corrosive magic eating inward",
}

# Presets por tipo de asset. scale = factor de reduccion desde 1024 px.
KINDS = {
    "character": {"scale": 16, "colors": 16, "bg": True,
                  "style": f"single character, full body visible, readable silhouette, {WORLD_COLORS}"},
    "enemy": {"scale": 16, "colors": 16, "bg": True,
              "style": f"single enemy character, full body visible, rectangular soldier silhouette, {WORLD_COLORS}"},
    "boss": {"scale": 8, "colors": 24, "bg": True,
             "style": f"single boss character, full body visible, asymmetric expressive silhouette, {WORLD_COLORS}"},
    "spell": {"scale": 32, "colors": 12, "bg": True,
              "style": "single magic effect centered, glowing, bold readable shape"},
    "prop": {"scale": 32, "colors": 12, "bg": True,
             "style": f"single object centered, full object visible, {WORLD_COLORS}"},
    "tile": {"scale": 32, "colors": 12, "bg": False,
             "style": f"seamless square tile texture, front view, gothic stone architecture, {WORLD_COLORS}"},
    "icon": {"scale": 32, "colors": 12, "bg": True,
             "style": "single game ui icon centered, bold simple shape"},
}

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "sprites" / "ai"


def build_style(kind, element):
    parts = [KINDS[kind]["style"]]
    if element:
        parts.append(ELEMENTS[element])
    parts.append(BASE_STYLE)
    return ", ".join(parts)


def build_prompt(text, style, seed, width, height, scale, colors, remove_bg, steps, guidance, lora,
                 lora_strength, prefix, preview, init_image=None, denoise=1.0):
    """Devuelve el grafo en formato API de ComfyUI."""
    full = f"{text}, {style}"
    g = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "flux_dev.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1], "lora_name": lora,
                                                      "strength_model": lora_strength, "strength_clip": lora_strength}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1], "text": full}},
        "4": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["3", 0], "guidance": guidance}},
        "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["3", 0]}},
        "6": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "positive": ["4", 0], "negative": ["5", 0],
                                                    "latent_image": ["6", 0], "seed": seed, "steps": steps, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["1", 2]}},
        # Reduccion a cuadricula real de pixeles + paleta limitada
        "9": {"class_type": "ImageScaleBy", "inputs": {"image": ["8", 0], "upscale_method": "nearest-exact",
                                                        "scale_by": 1.0 / scale}},
        "10": {"class_type": "ImageQuantize", "inputs": {"image": ["9", 0], "colors": colors, "dither": "none"}},
    }
    if init_image:
        # img2img: imagen base -> escalar al tamano de trabajo -> codificar a latente
        g["30"] = {"class_type": "LoadImage", "inputs": {"image": init_image, "upload": "image"}}
        g["31"] = {"class_type": "ImageScale", "inputs": {"image": ["30", 0], "upscale_method": "lanczos",
                                                           "width": width, "height": height, "crop": "center"}}
        g["6"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["31", 0], "vae": ["1", 2]}}
        g["7"]["inputs"]["denoise"] = denoise
    final = ["10", 0]
    if remove_bg:
        g.update({
            "11": {"class_type": "RMBG", "inputs": {"image": ["8", 0], "model": "INSPYRENET", "sensitivity": 1.0,
                                                     "process_res": 1024, "mask_blur": 0, "mask_offset": 0,
                                                     "invert_output": False, "refine_foreground": False,
                                                     "unload_model": False, "background": "Alpha",
                                                     "background_color": "#222222"}},
            "12": {"class_type": "MaskToImage", "inputs": {"mask": ["11", 1]}},
            "13": {"class_type": "ImageScaleBy", "inputs": {"image": ["12", 0], "upscale_method": "nearest-exact",
                                                             "scale_by": 1.0 / scale}},
            "14": {"class_type": "ImageToMask", "inputs": {"image": ["13", 0], "channel": "red"}},
            "15": {"class_type": "ThresholdMask", "inputs": {"mask": ["14", 0], "value": 0.5}},
            "16": {"class_type": "InvertMask", "inputs": {"mask": ["15", 0]}},  # JoinImageWithAlpha usa 1-mask
            "17": {"class_type": "JoinImageWithAlpha", "inputs": {"image": ["10", 0], "alpha": ["16", 0]}},
        })
        final = ["17", 0]
    g["20"] = {"class_type": "SaveImage", "inputs": {"images": final, "filename_prefix": f"wizrless/{prefix}"}}
    g["21"] = {"class_type": "ImageScaleBy", "inputs": {"image": final, "upscale_method": "nearest-exact",
                                                         "scale_by": float(preview)}}
    g["22"] = {"class_type": "SaveImage", "inputs": {"images": ["21", 0],
                                                      "filename_prefix": f"wizrless/{prefix}_x{preview}"}}
    g["23"] = {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": f"wizrless/{prefix}_raw"}}
    return g


def api_to_ui(g):
    """Convierte el grafo API en un workflow de interfaz (posiciones simples) para ComfyUI Desktop."""
    widget_order = {
        "CheckpointLoaderSimple": ["ckpt_name"],
        "LoraLoader": ["lora_name", "strength_model", "strength_clip"],
        "CLIPTextEncode": ["text"],
        "FluxGuidance": ["guidance"],
        "ConditioningZeroOut": [],
        "EmptyLatentImage": ["width", "height", "batch_size"],
        "KSampler": ["seed", "__control__", "steps", "cfg", "sampler_name", "scheduler", "denoise"],
        "VAEDecode": [],
        "ImageScaleBy": ["upscale_method", "scale_by"],
        "ImageQuantize": ["colors", "dither"],
        "RMBG": ["model", "sensitivity", "process_res", "mask_blur", "mask_offset", "invert_output",
                 "refine_foreground", "unload_model", "background", "background_color"],
        "MaskToImage": [],
        "ImageToMask": ["channel"],
        "ThresholdMask": ["value"],
        "InvertMask": [],
        "JoinImageWithAlpha": [],
        "SaveImage": ["filename_prefix"],
        "LoadImage": ["image", "upload"],
        "ImageScale": ["upscale_method", "width", "height", "crop"],
        "VAEEncode": [],
    }
    out_types = {
        "CheckpointLoaderSimple": ["MODEL", "CLIP", "VAE"], "LoraLoader": ["MODEL", "CLIP"],
        "CLIPTextEncode": ["CONDITIONING"], "FluxGuidance": ["CONDITIONING"], "ConditioningZeroOut": ["CONDITIONING"],
        "EmptyLatentImage": ["LATENT"], "KSampler": ["LATENT"], "VAEDecode": ["IMAGE"], "ImageScaleBy": ["IMAGE"],
        "ImageQuantize": ["IMAGE"], "RMBG": ["IMAGE", "MASK", "IMAGE"], "MaskToImage": ["IMAGE"],
        "ImageToMask": ["MASK"], "ThresholdMask": ["MASK"], "InvertMask": ["MASK"], "JoinImageWithAlpha": ["IMAGE"],
        "SaveImage": [],
        "LoadImage": ["IMAGE", "MASK"], "ImageScale": ["IMAGE"], "VAEEncode": ["LATENT"],
    }
    nodes, links = [], []
    link_id = 0
    outputs_links = {}
    cols = {"1": 0, "2": 1, "3": 2, "5": 2, "6": 2, "4": 3, "7": 4, "8": 5, "9": 6, "10": 7, "11": 6, "12": 7,
            "13": 8, "14": 9, "15": 10, "16": 11, "17": 12, "20": 13, "21": 13, "22": 14, "23": 6,
            "30": 0, "31": 1}
    rows = {}
    for nid, n in g.items():
        inputs = []
        for name, val in n["inputs"].items():
            if isinstance(val, list):
                link_id += 1
                src, slot = val
                stype = out_types[g[src]["class_type"]][slot]
                links.append([link_id, int(src), slot, int(nid), len(inputs), stype])
                outputs_links.setdefault((src, slot), []).append(link_id)
                inputs.append({"name": name, "type": stype, "link": link_id})
        wv = []
        for w in widget_order[n["class_type"]]:
            wv.append("fixed" if w == "__control__" else n["inputs"][w])
        c = cols.get(nid, 0)
        r = rows.get(c, 0)
        rows[c] = r + 1
        nodes.append({"id": int(nid), "type": n["class_type"], "pos": [c * 330, r * 300], "size": [300, 200],
                      "flags": {}, "order": 0, "mode": 0, "inputs": inputs,
                      "outputs": [], "properties": {"Node name for S&R": n["class_type"]}, "widgets_values": wv})
    for node in nodes:
        for slot, t in enumerate(out_types[node["type"]]):
            node["outputs"].append({"name": t, "type": t, "links": outputs_links.get((str(node["id"]), slot), [])})
    return {"last_node_id": max(int(k) for k in g), "last_link_id": link_id, "nodes": nodes, "links": links,
            "groups": [], "config": {}, "extra": {}, "version": 0.4}


def upload_image(server, path):
    """Sube una imagen local a ComfyUI (/upload/image) y devuelve el nombre para LoadImage."""
    path = Path(path)
    if not path.is_file():
        sys.exit(f"No existe la imagen base: {path}")
    boundary = f"----wizrless{random.randint(0, 2**32)}"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{path.name}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{server}/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        resp = json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ComfyUI rechazo la subida: {e.read().decode()}")
    except urllib.error.URLError as e:
        sys.exit(f"No se pudo conectar con ComfyUI en {server} ({e.reason}). Esta abierto ComfyUI Desktop?")
    sub = resp.get("subfolder") or ""
    return f"{sub}/{resp['name']}" if sub else resp["name"]


def queue_and_wait(server, g, timeout=600):
    data = json.dumps({"prompt": g, "client_id": "wizrless-sprite-gen"}).encode()
    req = urllib.request.Request(f"{server}/prompt", data=data, headers={"Content-Type": "application/json"})
    try:
        resp = json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ComfyUI rechazo el workflow: {e.read().decode()}")
    except urllib.error.URLError as e:
        sys.exit(f"No se pudo conectar con ComfyUI en {server} ({e.reason}). Esta abierto ComfyUI Desktop?")
    pid = resp["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout:
        hist = json.loads(urllib.request.urlopen(f"{server}/history/{pid}").read())
        if pid in hist:
            status = hist[pid].get("status", {})
            if status.get("status_str") == "error":
                sys.exit(f"Error en ComfyUI: {json.dumps(status, indent=1)[:2000]}")
            return hist[pid]["outputs"], time.time() - t0
        time.sleep(1)
    sys.exit("Tiempo de espera agotado")


def snap_outputs(saved, name, pal_name, element, preview):
    """Ajusta el sprite final a la paleta maestra (sobrescribe) y rehace su vista ampliada."""
    try:
        from PIL import Image
    except ImportError:
        print("    (Pillow no esta instalado: sin ajuste de paleta. pip install pillow)")
        return
    pal = wpal.get_palette(pal_name, element)
    mains = [s for s in saved if s.name.startswith(f"{name}_0")]
    for m in mains:
        res = wpal.apply_palette(Image.open(m), pal)
        res.save(m)
        suffix = m.name[len(name):]  # _00001_.png
        pv = m.with_name(f"{name}_x{preview}{suffix}")
        if pv in saved:
            res.resize((res.width * preview, res.height * preview), Image.NEAREST).save(pv)
    if mains:
        print(f"    paleta '{pal_name}'{' / ' + element if element else ''} aplicada a {len(mains)} sprite(s)")


def main():
    p = argparse.ArgumentParser(description="Generador de sprites pixel-art para Wizrless (ComfyUI)")
    p.add_argument("prompt", help="que dibujar, en ingles (p.ej. 'armored soldier with spear, walking pose')")
    p.add_argument("--kind", choices=sorted(KINDS), default="character",
                   help="tipo de asset: fija tamano, colores, estilo y si se quita el fondo")
    p.add_argument("--element", choices=sorted(ELEMENTS), help="familia de hechizo (colores del art bible)")
    p.add_argument("--name", default=None, help="nombre de archivo (por defecto el kind)")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--variants", type=int, default=1, help="cuantas versiones con semillas seguidas")
    p.add_argument("--width", type=int, default=1024)
    p.add_argument("--height", type=int, default=1024)
    p.add_argument("--scale", type=int, default=None,
                   help="factor de reduccion; 1024/16 = 64 px (character), /8 = 128 (boss), /32 = 32 (spell, tile)")
    p.add_argument("--colors", type=int, default=None)
    p.add_argument("--steps", type=int, default=24)
    p.add_argument("--guidance", type=float, default=3.5)
    p.add_argument("--lora", default="ume_modern_pixelart.safetensors")
    p.add_argument("--lora-strength", type=float, default=1.0)
    p.add_argument("--bg", dest="bg", action="store_true", default=None, help="forzar quitar el fondo")
    p.add_argument("--no-bg", dest="bg", action="store_false", help="no quitar el fondo (tiles, fondos)")
    p.add_argument("--init-image", metavar="PATH", help="imagen local de partida (img2img)")
    p.add_argument("--denoise", type=float, default=0.6, help="cuanto cambia la imagen base (solo con --init-image)")
    p.add_argument("--palette", choices=["auto", "world", "spell", "none"], default="auto",
                   help="ajustar el sprite a la paleta maestra (auto: spell para --kind spell, world para el resto)")
    p.add_argument("--server", default="http://127.0.0.1:8000")
    p.add_argument("--ui", metavar="FILE", help="solo escribir el workflow de interfaz y salir")
    p.add_argument("--print-prompt", action="store_true", help="mostrar el prompt completo y salir")
    a = p.parse_args()

    preset = KINDS[a.kind]
    scale = a.scale or preset["scale"]
    colors = a.colors or preset["colors"]
    remove_bg = preset["bg"] if a.bg is None else a.bg
    name = a.name or a.kind
    preview = max(1, 256 // (a.width // scale))  # vista previa de ~256 px
    style = build_style(a.kind, a.element)
    pal_name = a.palette if a.palette != "auto" else ("spell" if a.kind == "spell" else "world")

    if a.print_prompt:
        print(f"{a.prompt}, {style}")
        print(f"-> {a.width // scale}x{a.height // scale} px, {colors} colores, quitar fondo: {remove_bg}")
        return

    base_seed = a.seed if a.seed is not None else random.randint(0, 2**48)
    server = a.server.rstrip("/")
    out_dir = OUT_DIR / a.kind
    init_name = None
    if a.init_image:
        init_name = Path(a.init_image).name if a.ui else upload_image(server, a.init_image)
    for i in range(max(1, a.variants)):
        seed = base_seed + i
        g = build_prompt(a.prompt, style, seed, a.width, a.height, scale, colors, remove_bg, a.steps,
                         a.guidance, a.lora, a.lora_strength, f"{a.kind}/{name}", preview,
                         init_image=init_name, denoise=a.denoise if init_name else 1.0)
        if a.ui:
            Path(a.ui).write_text(json.dumps(api_to_ui(g), indent=1), encoding="utf-8")
            print(f"Workflow escrito en {a.ui}")
            return

        outputs, secs = queue_and_wait(server, g)
        out_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        for node_out in outputs.values():
            for img in node_out.get("images", []):
                q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"],
                                            "type": img["type"]})
                dest = out_dir / img["filename"]
                dest.write_bytes(urllib.request.urlopen(f"{server}/view?{q}").read())
                saved.append(dest)
        if pal_name != "none":
            snap_outputs(saved, name, pal_name, a.element, preview)
        print(f"[{i + 1}/{a.variants}] listo en {secs:.1f}s (seed {seed}, {a.width // scale}x{a.height // scale} px):")
        for s in saved:
            print("   ", s.relative_to(ROOT))


if __name__ == "__main__":
    main()
