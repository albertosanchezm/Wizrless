"""Exporta los altares al juego, ampliados x4 (assets/props/altares/): el normal (altar_orden.py) y el del padre,
version B "El umbral" (altar.py). Uso, desde la raiz del proyecto: python tools/artgen/pixel/altares_juego.py"""
from PIL import Image
from altar import version_b, emerge, tira
from altar_orden import entero, roto, rompe
OUT = "assets/props/altares/"
HOJAS = {"orden_dormido": [entero(0)], "orden_encendido": [entero(1, i / 8) for i in range(8)],
         "orden_rompe": [rompe(i) for i in range(18)], "orden_roto": [roto()],
         "padre_dormido": [version_b(0, 0, None).img()], "padre_encendido": [version_b(1, i / 8, None).img() for i in range(8)],
         "padre_emerge": [emerge(version_b, i, 20, 0) for i in range(20)]}
for n, fr in HOJAS.items():
    t = tira(fr)
    t.resize((t.width * 4, t.height * 4), Image.NEAREST).save(OUT + n + ".png")
