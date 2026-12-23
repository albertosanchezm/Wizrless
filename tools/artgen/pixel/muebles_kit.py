"""Lleva el mobiliario aprobado (muebles.py, lamina 1A-5C) al juego.

  python tools/artgen/pixel/muebles.py art/pixel/muebles     # nativas (no se tocan)
  python tools/artgen/pixel/muebles_kit.py                   # x4 + kit para el nivel

Lee las nativas de art/pixel/muebles/ (las de la lamina, tal cual) y las guarda x4 con vecino mas cercano en
assets/props/castillo/, mas muebles_kit.json con el tamano de cada pieza en unidades de mundo. El nivel las coloca
desde data/levels/*.json ("muebles": [[id, x, y], ...], apoyadas en el suelo del tile y): son decorado, sin
colision y detras de los personajes.
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
NAT = ROOT / "art" / "pixel" / "muebles"
OUT = ROOT / "assets" / "props" / "castillo"
UP = 4
NOMBRES = {
    "1A": "Catre de novicio", "1B": "Cama del maestro", "1C": "Litera",
    "2A": "Mesa del refectorio", "2B": "Mesa noble", "2C": "Escritorio",
    "3A": "Estantería de libros", "3B": "Estantería de alquimia", "3C": "Libros prohibidos",
    "4A": "Baúl plano", "4B": "Cofre curvo", "4C": "Arcón tallado",
    "5A": "Candelabro", "5B": "Cirio", "5C": "Brasero",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kit = {"pixel": UP, "piezas": {}}
    for pid, nombre in NOMBRES.items():
        im = Image.open(NAT / f"{pid}.png").convert("RGBA")
        frames = [im]
        strip = Image.new("RGBA", (im.width * len(frames), im.height))
        for i, f in enumerate(frames):
            strip.paste(f, (i * im.width, 0))
        strip.resize((strip.width * UP, strip.height * UP), Image.NEAREST).save(OUT / f"{pid}.png")
        kit["piezas"][pid] = {"file": f"{pid}.png", "nombre": nombre, "size": [im.width * UP, im.height * UP],
                              "frames": len(frames)}
    (OUT / "muebles_kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False), encoding="utf-8")
    print("ok", len(kit["piezas"]), "piezas en", OUT)


if __name__ == "__main__":
    main()
