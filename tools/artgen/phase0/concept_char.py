"""Concept de personaje para image-to-3D: cuerpo entero, A-pose, 3/4 frontal, fondo liso (Flux dev, sin LoRA).

Generaliza halbert_adult.py. Sirve con ComfyUI Desktop (8000) o con la ComfyUI de D:\\ComfyUI_trellis (8189),
que ve los mismos modelos de Flux. No quita el fondo: el workflow de Pixal3D/TRELLIS.2 ya lo hace.

Uso:
    python tools/artgen/phase0/concept_char.py "armored soldier of the holy order holding a long spear" \
        --name soldier --variants 4 --server http://127.0.0.1:8189
Salida: art/phase0/concept_<name>_v<N>.png (768x1344).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase0_gen as p0  # noqa: E402

STYLE = ("full body concept art, adult proportions, standing in a neutral A-pose, front three-quarter view, "
         "whole figure visible from head to feet, hand-painted prerendered 3D game character, diablo 2 style, "
         "dark gothic fantasy, desaturated muted palette, soft even studio lighting, plain flat light grey background")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", help="descripcion del personaje, en ingles")
    ap.add_argument("--name", required=True)
    ap.add_argument("--variants", type=int, default=4)
    ap.add_argument("--seed", type=int, default=p0.BASE_SEED + 500)
    ap.add_argument("--server", default=p0.SERVER)
    a = ap.parse_args()
    p0.OUT.mkdir(parents=True, exist_ok=True)
    for i in range(a.variants):
        base = f"concept_{a.name}_v{i + 1}"
        g = p0.paint_graph(f"{a.prompt}, {STYLE}", a.seed + i, False, f"phase0/{base}")
        g["6"]["inputs"].update({"width": 768, "height": 1344})
        outputs, secs = p0.sg.queue_and_wait(a.server, g)
        files = p0.fetch(outputs, a.server)
        (p0.OUT / f"{base}.png").write_bytes(files[f"{base}_raw"])
        print(f"  {base}: {secs:.1f}s")


if __name__ == "__main__":
    main()
