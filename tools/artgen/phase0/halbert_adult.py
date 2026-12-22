"""Fase 0b: Halbert adulto de cuerpo entero (A-pose, fondo liso) como entrada para image-to-3D.

Uso (ComfyUI Desktop abierto en el puerto 8000):
    python tools/artgen/phase0/halbert_adult.py --variants 4
Salida: art/phase0/pintado_halbert_adulto_v<N>.png (recorte con alfa, 1024 px) + _raw.
"""
import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase0_gen as p0  # noqa: E402

from PIL import Image  # noqa: E402

PROMPT = ("full body concept art of a gaunt young adult novice wizard, adult proportions, tall and thin, "
          "long ash grey robe with the hood up shadowing his face, holding a tall wooden staff topped with a "
          "glowing electric cyan crystal in his right hand, standing in a neutral A-pose, front three-quarter view, "
          "whole figure visible from head to feet, hand-painted prerendered 3D game character, diablo 2 style, "
          "dark gothic fantasy, soft even studio lighting, plain flat light grey background")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", type=int, default=4)
    ap.add_argument("--seed", type=int, default=p0.BASE_SEED + 300)
    ap.add_argument("--server", default=p0.SERVER)
    a = ap.parse_args()
    p0.OUT.mkdir(parents=True, exist_ok=True)
    for i in range(a.variants):
        base = f"pintado_halbert_adulto_v{i + 1}"
        g = p0.paint_graph(PROMPT, a.seed + i, True, f"phase0/{base}")
        g["6"]["inputs"].update({"width": 768, "height": 1344})  # retrato: cabe el cuerpo entero
        outputs, secs = p0.sg.queue_and_wait(a.server, g)
        files = p0.fetch(outputs, a.server)
        (p0.OUT / f"{base}_raw.png").write_bytes(files[f"{base}_raw"])
        Image.open(io.BytesIO(files[f"{base}_cut"])).convert("RGBA").save(p0.OUT / f"{base}.png")
        print(f"  {base}: {secs:.1f}s")


if __name__ == "__main__":
    main()
