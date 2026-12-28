"""Une las vistas del piloto (-- --nivel-mapa, SHOT_DIR) en una vista general del nivel a 1 px de juego, con el
nombre de cada sala encima. Uso: python level_overview.py <dir_vistas> <nivel.json> <salida.png>"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

src, level_json, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lv = json.loads(level_json.read_text(encoding="utf-8"))
W, H = lv["tamano"][0] * 16, lv["tamano"][1] * 16
canvas = Image.new("RGB", (W, H), (14, 11, 15))
for f in sorted(src.glob("vista_*.png")):
    cx, cy = map(int, re.match(r"vista_(\d+)_(\d+)", f.stem).groups())
    im = Image.open(f).convert("RGB")
    canvas.paste(im, (cx // 4 - im.width // 2, cy // 4 - im.height // 2))
d = ImageDraw.Draw(canvas)
for name, r in lv["salas"].items():
    x, y = r[0] * 16 + 6, max(r[1] * 16 - 14, 2)
    d.text((x + 1, y + 1), name, fill=(0, 0, 0))
    d.text((x, y), name, fill=(255, 236, 200))
s = lv["secreto"]
d.text((s[0] * 16 + 4, s[1] * 16 - 12), "alcoba secreta", fill=(150, 220, 255))
canvas.save(out)
print(out, canvas.size)
