"""Bases Flux + ume_modern_pixelart para los novicios encapuchados (estilo de las referencias de Alberto:
chibi de ~2 cabezas, capucha dominante sin rostro, dos ojos claros, medallon dorado, granate sobre gris azulado,
cristal turquesa de Sal en el arma). Solo apoyo: el resultado se limpia sobre la plantilla y pasa el verificador.

  python tools/artgen/pixel/novice_hooded_gen.py [--only A,B] [--seeds 4] [--seed0 8200]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import novice_variants as nv  # noqa: E402

nv.OUT = nv.ROOT / "art" / "pixel" / "novice" / "encapuchados" / "bases"
nv.STYLE = ("pixel art sprite, modern 16-bit metroidvania game character, chibi proportions about two heads tall, "
            "full body visible from hood to boots, standing, side view in profile facing right, big clean shapes, "
            "heavy cloth with 4 tones per material, dark tinted outline, flat colors, hard pixel edges, "
            "no anti-aliasing, plain flat white background, single character, no ground shadow")
nv.COMMON = ("faceless hooded apprentice of a dark order, inside of the hood completely pitch black with two small "
             "glowing white eyes, no face, no hair, cold blue-grey robe with maroon trim, round gold medallion on the "
             "chest, short legs with brown boots, thin dark arms")
nv.CONCEPTS = {
    "A": ("compact wide body, huge pointed soft hood with the tip falling back, wide bell sleeves with dark lining, maroon rope belt, "
          "holding a short gnarled wooden staff topped with a glowing turquoise crystal"),
    "B": ("compact wide body, very large rounded hood that falls over the shoulders like a capelet, open maroon overtunic over a dark "
          "blue-grey robe, holding a short wand with a glowing turquoise crystal tip"),
    "C": ("large hood with a maroon trimmed shoulder mantle, long sleeves, two small gold pendants hanging from the "
          "belt, holding a short crooked staff with a turquoise crystal"),
    "D": ("deep square-edged hood with a maroon cloth veil hanging from the hood over the chest, wide sleeves, "
          "holding a small wand with a turquoise crystal spark"),
}

if __name__ == "__main__":
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else None
    seeds = int(args[args.index("--seeds") + 1]) if "--seeds" in args else 4
    seed0 = int(args[args.index("--seed0") + 1]) if "--seed0" in args else 8200
    nv.gen(only, seeds, seed0)
