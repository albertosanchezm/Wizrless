"""Fondo de los pasos y huecos cerrados en la gama P1 (scripts/escuela_marcos.gd): la piedra del nivel de cada
material (sillar, mamposteria, ladrillo) con el mismo tratamiento que los fondos P1 (fondo_p1.jerarquia), algo mas
honda que la pared de las salas. Mosaico de 128 px nativos guardado x4 (assets/props/escuela/marco_pozo_p1_<n>.png);
el juego lo alinea con la rejilla del mundo, asi las juntas siguen las de los muros."""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import fondo_p1 as F

sys.path.insert(0, str(Path(__file__).parent / "pixel"))
import muros  # noqa: E402


class _S:
    def __init__(self, m):
        self.material = m


def jamba():
    """sillares largos y cortos, de cantos gastados; 12 px de ancho y casa en vertical cada 64"""
    r = random.Random(7)
    a = np.zeros((64, 12, 3), np.uint8)
    lleno = np.zeros((64, 12), bool)
    y = 0
    for k, alto in enumerate((11, 9, 12, 10, 12, 10)):
        x0, w = (0, 13) if k % 2 == 0 else (1, 11)
        muros.bloque(a, x0, y, w, alto, muros.SILLAR, r, 3 + (k % 3 == 0), wrap=False)
        lleno[y:y + alto, x0:x0 + w - 1] = True
        y += alto
    a[(a.sum(2) == 0)] = muros.SILLAR[0]
    return x4(a, lleno)


def imposta():
    """la piedra que corona la jamba y recibe el dintel: tablero y, debajo, un vuelo curvo hasta el ancho de la jamba"""
    anchos = [16, 18, 18, 18, 16, 16, 15, 14, 14, 13, 13, 12, 12]
    s = muros.SILLAR
    a = np.zeros((len(anchos), 18, 3), np.uint8)
    lleno = np.zeros(a.shape[:2], bool)
    for y, w in enumerate(anchos):
        x0 = 9 - w // 2
        x1 = x0 + w - 1
        a[y, x0:x1 + 1] = s[{0: 5, 1: 4, 2: 3, 3: 2, 4: 0, 12: 0}.get(y, 4 if y < 7 else 3)]
        a[y, x1 - 2:x1] = s[2]                       # a la derecha, en sombra, como la jamba
        a[y, [x0, x1]] = s[0]
        lleno[y, x0:x1 + 1] = True
    for x, y in ((4, 2), (12, 1), (6, 7), (10, 9)):
        a[y, x] = s[2]
    return x4(a, lleno)


def x4(a, lleno):
    im = Image.fromarray(np.dstack([a, np.where(lleno, 255, 0).astype(np.uint8)]))
    return im.resize((im.width * 4, im.height * 4), Image.NEAREST)


def main():
    for m in range(3):
        p = F.pano(_S(m), 0.55)
        img = F.jerarquia(Image.fromarray(p.astype(np.uint8)), 0.9)
        out = F.PIEZAS / f"marco_pozo_p1_{m}.png"
        img.resize((512, 512), Image.NEAREST).save(out)
        print(out.relative_to(F.ROOT))
    # la pilastra de las juntas en la misma gama: menos saturada, algo mas oscura que el suelo
    for n, im in (("marco_jamba", jamba()), ("marco_imposta", imposta()),
                  ("marco_basa", Image.open(F.PIEZAS / "marco_basa.png").convert("RGBA"))):
        rgb = F.jerarquia(im.convert("RGB"), 0.8, gris=0.5, contraste=0.8)
        rgb.putalpha(im.getchannel("A"))
        rgb.save(F.PIEZAS / f"{n}_p1.png")
        print(n + "_p1.png")


if __name__ == "__main__":
    main()
