"""La imagen comun de todo lo que se recoge en el nivel: una luz blanca en forma de estrella, con halo. No deja ver que
es; el contenido sale al cogerla (scripts/props/objeto.gd). Luz suave, sin pixelar, para sumarla a lo que tiene detras
(mezcla aditiva): assets/props/escuela/objeto.png.

  python tools/artgen/pixel/objeto.py
"""
import numpy as np
from PIL import Image

from puerta import OUT

L = 256


def dibuja():
    yy, xx = np.mgrid[0:L, 0:L]
    x, y = (xx - (L - 1) / 2) / (L / 2), (yy - (L - 1) / 2) / (L / 2)
    r = np.hypot(x, y)

    def punta(u, v, largo, ancho):
        """rayo en cruz que se afila hacia las puntas"""
        k = np.clip(1 - np.abs(u) / largo, 0, 1)
        return np.exp(-(v / (ancho * k + 1e-4)) ** 2) * k ** 0.8
    d1, d2 = (x + y) / 2 ** 0.5, (x - y) / 2 ** 0.5
    rayos = np.maximum(punta(y, x, 0.78, 0.075), punta(x, y, 0.62, 0.075))
    rayos = np.maximum(rayos, 0.75 * np.maximum(punta(d1, d2, 0.3, 0.06), punta(d2, d1, 0.3, 0.06)))
    nucleo = np.exp(-(r / 0.11) ** 2)
    halo = 0.34 * np.exp(-(r / 0.3) ** 2) + 0.13 * np.exp(-((r - 0.52) / 0.05) ** 2)      # resplandor y aro
    borde = np.clip((1 - r) / 0.25, 0, 1)
    a = np.clip(np.maximum(rayos, nucleo) + halo, 0, 1) * borde
    blanco = np.clip(rayos + nucleo, 0, 1)[..., None]
    rgb = np.array([214, 228, 255]) * (1 - blanco) + 255 * blanco                       # el halo, algo frio
    return Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    dibuja().save(OUT / "objeto.png")
