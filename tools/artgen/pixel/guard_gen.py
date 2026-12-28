"""Bases Flux + ume_modern_pixelart para el guardia de la Orden (referencia 2 de Alberto con lanza).
La lanza se dibuja aparte en codigo (guard.py): aqui se pide la figura sin arma, con el puno delantero cerrado.

  python tools/artgen/pixel/guard_gen.py [--only G1,G2] [--seeds 4] [--seed0 9100]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import novice_variants as nv  # noqa: E402

nv.OUT = nv.ROOT / "art" / "pixel" / "guardia" / "bases"
nv.STYLE = ("pixel art sprite, modern 16-bit metroidvania game character, full body visible from hood to boots, "
            "standing firm with feet apart, three quarter view facing right, big clean shapes, heavy cloth with "
            "4 tones per material, dark tinted outline, flat colors, hard pixel edges, no anti-aliasing, "
            "plain flat white background, single character, no ground shadow, no weapon, empty hands")
nv.COMMON = ("faceless hooded guard of a dark order, large grey-green hood falling over the shoulders, inside of the "
             "hood completely pitch black with two small sparkling white eyes, no face, round gold medallion on a "
             "strap on the chest, dark blue-grey tunic, open maroon tabard skirt, thin black arms with pale hands, "
             "black boots, front hand raised in a closed fist")
nv.CONCEPTS = {
    "G1": "simple guard, leather belt",
    "G2": "steel shoulder pauldron and a steel breastplate under the hood, steel greaves",
    "G3": "studded leather jerkin under the tabard, steel bracers, wide stance",
}

if __name__ == "__main__":
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else None
    seeds = int(args[args.index("--seeds") + 1]) if "--seeds" in args else 4
    seed0 = int(args[args.index("--seed0") + 1]) if "--seed0" in args else 9100
    nv.gen(only, seeds, seed0)
