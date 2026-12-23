"""Paleta "Castillo": marrones de castillo medieval, base de todo el nivel de la escuela de hechicería.

28 colores en 10 rampas. Cada rampa desplaza el tono: las sombras van hacia el violeta frío (casan con el contorno
y la túnica de Halbert) y las luces hacia el ocre cálido (luz de antorcha). La saturación del mundo se queda
baja para que la magia (cian, magenta, violeta) siga siendo lo único vivo de la pantalla.

    python tools/artgen/pixel/castle_palette.py            # exporta .gpl, .hex, .json y el muestrario
"""
import json
from pathlib import Path

# nombre de rampa -> (uso, [hex de oscuro a claro]). 28 colores.
RAMPS = {
    "contorno": ("Contorno del escenario y lo más oscuro", ["#140c0c"]),
    "sombra_profunda": ("Huecos, fondo lejano en sombra (tira a violeta)", ["#24161a"]),
    "piedra": ("Sillares de muros, suelos y columnas (el 60 % de la pantalla)",
               ["#3a2626", "#553a32", "#73503f", "#92694f", "#b08862", "#ccaa80"]),
    "madera": ("Repisas, vigas, puertas, mangos de antorcha", ["#2e1810", "#4a2615", "#6b3a1e", "#8c5229", "#ad6f3b"]),
    "argamasa": ("Tierra y argamasa: juntas, suelo de tierra, coronaciones", ["#3b2e22", "#5c4a36", "#7d6a50", "#a08e70"]),
    "hierro": ("Forja: soportes, rejas, candelabros", ["#2f2a2c", "#4e4448"]),
    "oxido": ("Óxido sobre el hierro", ["#7a4a2a", "#a8652e"]),
    "luz": ("Pergamino, vela y luz: llamas, halos y reflejos cálidos (puntual)", ["#d9c294", "#eedcb0", "#fff3d6"]),
    "musgo": ("Humedad en las juntas bajas", ["#2f3320", "#4d5230", "#6f7442"]),
    "estandarte": ("Estandartes y tapices", ["#7a1f1f"]),
}

ROLES = {
    "relleno de muro": "piedra[1] a piedra[3]; sombra con piedra[0]",
    "filo iluminado de la piedra": "piedra[4] y piedra[5]",
    "juntas": "contorno (arriba) y argamasa[0] (abajo)",
    "coronación / suelo transitable": "argamasa[3], argamasa[2], piedra[4]",
    "madera": "madera[1] a madera[3]; filo superior madera[4]",
    "fondo lejano": "contorno, sombra_profunda, piedra[0..2]",
    "luz puntual": "luz (llama), oxido[1] (brasa)",
}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def colors():
    return [hex2rgb(h) for _, (_, hs) in RAMPS.items() for h in hs]


def ramp(name):
    return [hex2rgb(h) for h in RAMPS[name][1]]


def export(out_dir):
    from PIL import Image, ImageDraw
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cols = colors()
    # GIMP / Aseprite / Krita
    lines = ["GIMP Palette", "Name: Wizardless Castillo", "Columns: 6", "#"]
    for name, (_, hs) in RAMPS.items():
        for i, h in enumerate(hs):
            r, g, b = hex2rgb(h)
            lines.append(f"{r:3d} {g:3d} {b:3d}\t{name}_{i}")
    (out / "castillo.gpl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "castillo.hex").write_text("\n".join(h.lstrip("#") for _, (_, hs) in RAMPS.items() for h in hs) + "\n")
    (out / "castillo.json").write_text(json.dumps({k: {"uso": u, "hex": hs} for k, (u, hs) in RAMPS.items()},
                                                  indent=1, ensure_ascii=False), encoding="utf-8")
    # paleta de 1 px por color (para Lospec / cargar en Godot como textura)
    p1 = Image.new("RGB", (len(cols), 1))
    p1.putdata(cols)
    p1.save(out / "castillo_1x.png")
    # muestrario con nombres
    cell, lab = 56, 112
    rows = list(RAMPS.items())
    w = lab + cell * max(len(hs) for _, (_, hs) in rows)
    img = Image.new("RGB", (w, cell * len(rows) + 8), (20, 18, 22))
    d = ImageDraw.Draw(img)
    for j, (name, (_, hs)) in enumerate(rows):
        y = 4 + j * cell
        d.text((8, y + cell // 2 - 6), name, fill=(230, 222, 205))
        for i, h in enumerate(hs):
            c = hex2rgb(h)
            d.rectangle([lab + i * cell, y, lab + (i + 1) * cell - 3, y + cell - 3], fill=c)
            lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
            d.text((lab + i * cell + 4, y + cell - 16), h[1:], fill=(240, 235, 225) if lum < 110 else (25, 20, 20))
    img.save(out / "castillo_muestrario.png")
    return out


if __name__ == "__main__":
    ROOT = Path(__file__).resolve().parents[3]
    out = export(ROOT / "art" / "palettes")
    # tira de 1 px por color para el juego (Godot importa assets/)
    from PIL import Image
    (ROOT / "assets" / "palettes").mkdir(parents=True, exist_ok=True)
    p1 = Image.new("RGB", (len(colors()), 1))
    p1.putdata(colors())
    p1.save(ROOT / "assets" / "palettes" / "castillo.png")
    print(out, len(colors()), "colores")
