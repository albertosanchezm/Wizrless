"""Genera sprites 32x32 para Wizrless con Solstice 62M (pack ComfyUI "Pixel Art Nodes").

Solstice dibuja el sprite directamente a 32x32 con alfa: sin VAE, sin KSampler y sin reducir
desde 1024 px como hace sprite_gen.py (Flux). Despues se ajusta a la paleta maestra del art bible
(tools/comfyui/palette.py) y se guarda una vista ampliada x8 (nearest).

Uso (con ComfyUI Desktop abierto y el pack comfyui-pixel-art-nodes instalado):
    python tools/comfyui/solstice_gen.py "young wizard in grey hooded robes, idle" --kind character --name halbert_idle
    python tools/comfyui/solstice_gen.py "armored soldier with spear" --kind enemy --name order_soldier --variants 4
    python tools/comfyui/solstice_gen.py "..." --encoder "Solstice T5Gemma-2b fp8" --student teacher

Guarda en assets/sprites/ai/<kind>/: <name>_solstice_NNNNN_.png (32x32, paleta 'world')
y <name>_solstice_x8_NNNNN_.png (vista previa). Los modelos se descargan solos la primera vez
a C:/ComfyUI_models/models/pixel_art/ y models/text_encoders/.
"""
import argparse
import json
import random
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import palette as wpal  # noqa: E402
from sprite_gen import queue_and_wait  # noqa: E402  misma cola/espera que el pipeline Flux

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "sprites" / "ai"
KINDS = ["character", "enemy", "boss", "spell", "prop", "icon"]
ENCODERS = ["Solstice Prism 140M", "Solstice Prism 60M", "Solstice T5Gemma-2b fp8",
            "Solstice Prism 140M fp8", "Solstice Prism 60M fp8", "Solstice (HF cache)"]


def build_graph(prompt, seed, prefix, encoder, release, student, guidance, steps):
    """Grafo API: ModelPicker -> TextEncoderLoader -> ClipEncode -> Sampler -> SaveImage (RGBA 32x32)."""
    return {
        "1": {"class_type": "PixelArtModelPicker",
              "inputs": {"family": "Solstice", "release": release, "weight": "safetensors", "student": student}},
        "2": {"class_type": "PixelArtTextEncoderLoader",
              "inputs": {"encoder": encoder, "weight_dtype": "default", "allow_download": True}},
        "3": {"class_type": "PixelArtClipEncode",
              "inputs": {"model": ["1", 0], "clip": ["2", 0], "prompt": prompt}},
        "4": {"class_type": "PixelArtSampler",
              "inputs": {"model": ["1", 0], "conditioning": ["3", 0], "seed": seed, "steps": steps,
                         "guidance": guidance, "preview_every": 0}},
        "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0], "filename_prefix": f"wizrless/{prefix}"}},
    }


def main():
    p = argparse.ArgumentParser(description="Sprites 32x32 con Solstice (Pixel Art Nodes) para Wizrless")
    p.add_argument("prompt", help="que dibujar, en ingles; el pack ya antepone 'pixel art, 32px'")
    p.add_argument("--kind", choices=KINDS, default="character")
    p.add_argument("--name", default=None, help="nombre de archivo (por defecto el kind)")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--variants", type=int, default=1, help="cuantas versiones con semillas seguidas")
    p.add_argument("--encoder", choices=ENCODERS, default="Solstice Prism 140M",
                   help="codificador de texto; 'Solstice (HF cache)' es T5Gemma-2b, 11 GB y restringido en HF")
    p.add_argument("--release", default="d62-1211")
    p.add_argument("--student", default="student-20-step",
                   help="teacher (Regular, 30 pasos), guidance-40-step o student-20/10/5/2-step (Turbo)")
    p.add_argument("--guidance", type=float, default=4.0)
    p.add_argument("--steps", type=int, default=0, help="0 = los del checkpoint")
    p.add_argument("--palette", choices=["world", "spell", "none"], default=None,
                   help="por defecto spell para --kind spell, world para el resto")
    p.add_argument("--preview", type=int, default=8)
    p.add_argument("--server", default="http://127.0.0.1:8000")
    a = p.parse_args()

    from PIL import Image
    name = a.name or a.kind
    pal_name = a.palette or ("spell" if a.kind == "spell" else "world")
    pal = None if pal_name == "none" else wpal.get_palette(pal_name)
    base_seed = a.seed if a.seed is not None else random.randint(0, 2**48)
    server = a.server.rstrip("/")
    out_dir = OUT_DIR / a.kind
    out_dir.mkdir(parents=True, exist_ok=True)

    for i in range(max(1, a.variants)):
        seed = base_seed + i
        g = build_graph(a.prompt, seed, f"{a.kind}/{name}_solstice", a.encoder, a.release, a.student,
                        a.guidance, a.steps)
        outputs, secs = queue_and_wait(server, g, timeout=1800)  # la 1a vez descarga modelos
        saved = []
        for node_out in outputs.values():
            for img in node_out.get("images", []):
                q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"],
                                            "type": img["type"]})
                dest = out_dir / img["filename"]
                dest.write_bytes(urllib.request.urlopen(f"{server}/view?{q}").read())
                im = Image.open(dest).convert("RGBA")
                if pal:
                    im = wpal.apply_palette(im, pal)
                    im.save(dest)
                saved.append(dest)
                suffix = dest.name[len(f"{name}_solstice"):]  # _00001_.png
                pv = dest.with_name(f"{name}_solstice_x{a.preview}{suffix}")
                im.resize((im.width * a.preview, im.height * a.preview), Image.NEAREST).save(pv)
                saved.append(pv)
        print(f"[{i + 1}/{a.variants}] listo en {secs:.1f}s (seed {seed}, paleta {pal_name}):")
        for s in saved:
            print("   ", s.relative_to(ROOT))


if __name__ == "__main__":
    main()
