"""Paleta maestra de Wizrless (design/art/art-bible.md, seccion 4) y ajuste de sprites a ella.

Uso como script (sirve para cualquier PNG, venga de Flux, Solstice o Aseprite):
    python tools/comfyui/palette.py assets/sprites/ai/character/halbert_00001_.png --palette world
    python tools/comfyui/palette.py sprite.png --palette spell --out sprite_pal.png --preview 8
    python tools/comfyui/palette.py --swatch paleta.png      # dibuja las paletas para revisarlas

Requiere Pillow (pip install pillow).
"""
import argparse
import colorsys
from pathlib import Path


def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360.0, l / 100.0, s / 100.0)
    return (round(r * 255), round(g * 255), round(b * 255))


def ramp(h, s, l, steps=(-18, 0, 14)):
    """Sombra, tono base y luz de un color, sin salirse de 0-100."""
    return [hsl(h, s, max(4, min(96, l + d))) for d in steps]


# 4.1 Mundo (S <= 25 salvo Seam Rust) + Fracture White (4.3). Contorno = Vault Shadow oscurecido.
WORLD_BASE = {
    "ashwork": (220, 6, 72),
    "vault_shadow": (215, 12, 22),
    "seam_rust": (18, 38, 42),
    "verdigris": (168, 28, 38),
    "canker_yellow": (52, 30, 55),
    "bone_mortar": (38, 14, 62),
    "dead_bronze": (30, 20, 30),
}
# 4.2 Familias de hechizo (S 75-100, L 55-75); el nucleo tiende a blanco.
SPELL_BASE = {
    "fire": (340, 95, 60),
    "ice": (192, 100, 62),
    "shadow": (275, 88, 42),
    "lightning": (65, 100, 58),
    "conjuration": (44, 90, 50),
    "dissolution": (145, 96, 50),
}
OUTLINE = hsl(215, 14, 9)
FRACTURE_WHITE = hsl(55, 15, 88)


def build_palettes():
    world = [OUTLINE, FRACTURE_WHITE]
    for h, s, l in WORLD_BASE.values():
        world += ramp(h, s, l)
    spells = {}
    for name, (h, s, l) in SPELL_BASE.items():
        spells[name] = ramp(h, s, l, steps=(-20, 0, 22)) + [hsl(h, 40, 94)]
    spell_all = [OUTLINE] + [c for cs in spells.values() for c in cs]
    return world, spells, spell_all


WORLD, SPELLS, SPELL_ALL = build_palettes()


def get_palette(name, element=None):
    """'world' (personajes, enemigos, props, tiles), 'spell' (efectos; con element, solo esa familia
    mas el mundo para el contorno) o 'castillo' (marrones del nivel de la escuela, 28 colores:
    tools/artgen/pixel/castle_palette.py)."""
    if name == "world":
        return WORLD
    if name == "castillo":
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "artgen" / "pixel"))
        import castle_palette
        return castle_palette.colors()
    if name == "spell":
        if element:
            return [OUTLINE, FRACTURE_WHITE] + SPELLS[element] + WORLD[2:]
        return SPELL_ALL + WORLD[2:]
    raise ValueError(f"paleta desconocida: {name}")


def _nearest(c, pal, cache):
    if c in cache:
        return cache[c]
    # distancia con pesos de luminancia aproximados (mejor que RGB plano para pixel art)
    r, g, b = c
    best = min(pal, key=lambda p: 2 * (p[0] - r) ** 2 + 4 * (p[1] - g) ** 2 + 3 * (p[2] - b) ** 2)
    cache[c] = best
    return best


def apply_palette(img, pal, alpha_threshold=128):
    """Devuelve una copia RGBA con cada pixel opaco ajustado al color mas cercano de pal
    y el alfa binarizado (sin bordes semitransparentes)."""
    img = img.convert("RGBA")
    out = img.copy()
    px = out.load()
    cache = {}
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a < alpha_threshold:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = _nearest((r, g, b), pal, cache) + (255,)
    return out


def snap_file(src, palette="world", element=None, out=None, preview=0):
    from PIL import Image
    src = Path(src)
    out = Path(out) if out else src.with_name(src.stem.rstrip("_") + "_pal.png")
    res = apply_palette(Image.open(src), get_palette(palette, element))
    res.save(out)
    written = [out]
    if preview > 1:
        pv = out.with_name(out.stem + f"_x{preview}.png")
        res.resize((res.width * preview, res.height * preview), Image.NEAREST).save(pv)
        written.append(pv)
    return written


def swatch(path, cell=24):
    from PIL import Image, ImageDraw
    rows = [("world", WORLD)] + [(k, v) for k, v in SPELLS.items()]
    w = cell * max(len(r[1]) for r in rows)
    img = Image.new("RGB", (w, cell * len(rows)), (40, 40, 40))
    d = ImageDraw.Draw(img)
    for j, (_, cols) in enumerate(rows):
        for i, c in enumerate(cols):
            d.rectangle([i * cell, j * cell, (i + 1) * cell - 1, (j + 1) * cell - 1], fill=c)
    img.save(path)
    return path


def main():
    p = argparse.ArgumentParser(description="Ajusta un sprite a la paleta maestra de Wizrless")
    p.add_argument("image", nargs="?")
    p.add_argument("--palette", choices=["world", "spell", "castillo"], default="world")
    p.add_argument("--element", choices=sorted(SPELL_BASE))
    p.add_argument("--out")
    p.add_argument("--preview", type=int, default=0, help="guardar tambien una vista ampliada xN")
    p.add_argument("--swatch", metavar="PNG", help="dibujar las paletas en un PNG y salir")
    a = p.parse_args()
    if a.swatch:
        print(swatch(a.swatch))
        return
    if not a.image:
        p.error("falta la imagen")
    for f in snap_file(a.image, a.palette, a.element, a.out, a.preview):
        print(f)


if __name__ == "__main__":
    main()
