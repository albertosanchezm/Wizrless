"""Fondo de los pasos y huecos cerrados en la gama P1 (scripts/escuela_marcos.gd): la piedra del nivel de cada
material (sillar, mamposteria, ladrillo) con el mismo tratamiento que los fondos P1 (fondo_p1.jerarquia), algo mas
honda que la pared de las salas. Mosaico de 128 px nativos guardado x4 (assets/props/escuela/marco_pozo_p1_<n>.png);
el juego lo alinea con la rejilla del mundo, asi las juntas siguen las de los muros."""
import numpy as np
from PIL import Image

import fondo_p1 as F


class _S:
    def __init__(self, m):
        self.material = m


def main():
    for m in range(3):
        p = F.pano(_S(m), 0.55)
        img = F.jerarquia(Image.fromarray(p.astype(np.uint8)), 0.9)
        out = F.PIEZAS / f"marco_pozo_p1_{m}.png"
        img.resize((512, 512), Image.NEAREST).save(out)
        print(out.relative_to(F.ROOT))
    # la pilastra de las juntas (marcos_paso.py) en la misma gama: menos saturada, algo mas oscura que el suelo
    for n in ("marco_jamba", "marco_basa"):
        im = Image.open(F.PIEZAS / f"{n}.png").convert("RGBA")
        rgb = F.jerarquia(im.convert("RGB"), 0.8, gris=0.5, contraste=0.8)
        rgb.putalpha(im.getchannel("A"))
        rgb.save(F.PIEZAS / f"{n}_p1.png")
        print(n + "_p1.png")


if __name__ == "__main__":
    main()
