"""Mobiliario del lavatorio (sala N5), que sustituye a las pasarelas de madera de la pared.

- 7A Lavamanos: 48 px de alto (3 casillas), con dos cajones y un hueco abierto con jarras de cobre y panos.
- 7B Ropero de lienzos: 96 px de alto (6 casillas), baldas con la ropa blanca doblada y dos puertas debajo.

Mismo trazo, paleta y contorno que 6A-6C (mobiliario_corredor.py). Guarda x4 las originales y las _p1 en
assets/props/castillo/ y anade las piezas a muebles_kit.json con su "tablero" (lo que se pisa si el mueble lleva
Repisa marcado en la sala).

  python tools/artgen/pixel/mobiliario_lavatorio.py
"""
import json
import random

from PIL import Image

import muebles as M
from mobiliario_corredor import CAST, UP, cuarteron, tirador
from ornamentos_p1 import convierte


def pano(s, x, yb, w, n, cinta=None):
    """pila de n lienzos doblados, con el lomo redondeado hacia fuera"""
    for i in range(n):
        y = yb - 3 * (i + 1)
        d = (i * 7 + w) % 2
        s.r(x + d, y, w - d, 3, "v2")
        s.r(x + d, y, w - d, 1, "v1")
        s.r(x + d, y + 2, w - d, 1, "t4")
        s.px(x + d, y + 1, "v1")
        s.px(x + w - 1, y, "v2"); s.px(x + w - 1, y + 1, "t4")
        if cinta and i == n - 1:
            s.r(x + w // 2 - 1, y, 2, 3, cinta)


def rollo(s, x, yb):
    """lienzo enrollado, visto por la punta"""
    s.r(x + 1, yb - 6, 4, 6, "v2"); s.r(x, yb - 5, 6, 4, "v2")
    s.r(x + 1, yb - 6, 4, 1, "v1"); s.r(x, yb - 5, 1, 3, "v1"); s.r(x + 1, yb - 1, 4, 1, "t4"); s.r(x + 5, yb - 4, 1, 3, "t4")
    s.r(x + 2, yb - 4, 2, 2, "t4"); s.px(x + 2, yb - 4, "v1")


def colgado(s, x, y, w, h):
    """pano que cuelga de una barra, con dos pliegues y una lista roja"""
    s.r(x, y, w, h, "v2"); s.r(x, y, w, 1, "v1"); s.r(x, y, 2, h, "v1")
    s.r(x + w // 2, y + 1, 1, h - 1, "t4"); s.r(x + w - 1, y + 1, 1, h - 1, "t4")
    s.r(x, y + h - 5, w, 2, "r")
    s.r(x, y + h - 1, w, 1, "t4")


def jarra(s, x, yb, h=13):
    """aguamanil de cobre: panza, cuello, pico y asa"""
    s.r(x + 1, yb - 8, 8, 7, "o1"); s.r(x, yb - 7, 10, 5, "o1"); s.r(x + 2, yb - 1, 6, 1, "o1")
    s.r(x + 3, yb - h, 4, h - 8, "o1"); s.r(x + 2, yb - h, 6, 1, "o2")
    s.r(x + 2, yb - 7, 2, 4, "o2"); s.px(x + 4, yb - h + 2, "o2"); s.px(x + 2, yb - 8, "o2")
    s.px(x + 1, yb - h + 1, "o2"); s.px(x + 8, yb - h + 2, "o1"); s.r(x + 10, yb - h + 3, 1, 5, "o1"); s.px(x + 9, yb - h + 2, "o1")


def palangana(s, x, yb, w=20):
    s.r(x, yb - 6, w, 1, "o2"); s.r(x + 1, yb - 5, w - 2, 2, "o1"); s.r(x + 2, yb - 3, w - 4, 1, "o1")
    s.r(x + 4, yb - 2, w - 8, 1, "o1"); s.r(x + 6, yb - 1, w - 12, 1, "o1"); s.r(x + 3, yb - 5, 4, 1, "o2")


def lavamanos():
    s = M.S(66, 47)
    s.ph(0, 0, 66, 4, seed=4)
    s.r(2, 4, 62, 1, "m1")
    s.r(3, 5, 60, 12, "m3")
    for n, x in enumerate((6, 34)):
        s.ph(x, 7, 26, 7, seed=n + 3)
        s.r(x, 14, 26, 1, "k")
        tirador(s, x + 12, 9)
    s.ph(3, 16, 60, 2, seed=8)
    s.r(5, 18, 56, 22, "k")                                 # hueco abierto
    for x in range(8, 58, 9):
        s.r(x, 19, 1, 21, "m1")
    jarra(s, 8, 40, 16)
    palangana(s, 21, 40)
    pano(s, 23, 34, 16, 3, "r")
    jarra(s, 44, 40, 14)
    s.r(5, 18, 56, 1, "m1")
    s.pv(1, 5, 4, 42); s.pv(61, 5, 4, 42)
    s.ph(1, 40, 64, 3, seed=9)
    return s.fin()


def ropero():
    s = M.S(74, 95)
    s.ph(0, 0, 74, 4, seed=2)
    s.r(2, 4, 70, 2, "m2"); s.r(2, 4, 70, 1, "m1")
    s.ph(1, 6, 72, 3, seed=5)
    for x in range(5, 69, 6):
        s.r(x, 9, 3, 2, "m4"); s.px(x, 10, "m2")
    s.r(3, 11, 68, 79, "m3")
    s.r(5, 11, 64, 50, "k")
    for x in range(12, 68, 9):
        s.r(x, 12, 1, 49, "m1")
    rng = random.Random(3)
    for k, yb in enumerate((27, 44, 61)):                   # tres baldas
        if k == 1:
            colgado(s, 40, yb - 16, 11, 14); colgado(s, 54, yb - 16, 11, 14)
            s.r(38, yb - 16, 30, 1, "o1")
            pano(s, 8, yb, 14, 4); pano(s, 24, yb, 12, 3, "r")
        elif k == 0:
            pano(s, 8, yb, 16, 3, "r"); pano(s, 27, yb, 14, 4)
            for x in (45, 52, 59):
                rollo(s, x, yb)
            rollo(s, 49, yb - 6)
        else:
            for x in (8, 15, 22):
                rollo(s, x, yb)
            rollo(s, 12, yb - 6); rollo(s, 19, yb - 6)
            pano(s, 32, yb, 16, 4, "r"); pano(s, 51, yb, 15, 3)
        s.ph(5, yb, 64, 2, seed=k + 11)
        s.r(5, yb + 2, 64, 1, "m1")
    s.r(5, 11, 64, 2, "m1")
    for x in (7, 38):                                       # puertas de abajo
        s.r(x, 65, 29, 23, "m3")
        s.r(x, 65, 29, 1, "m4"); s.r(x, 65, 1, 23, "m2"); s.r(x + 28, 65, 1, 23, "m4"); s.r(x, 87, 29, 1, "m1")
        cuarteron(s, x + 4, 68, 21, 16)
    s.r(36, 65, 2, 23, "k")
    tirador(s, 33, 75); tirador(s, 39, 75)
    for y in (67, 83):
        s.hierro(6, y, 6, 2); s.hierro(62, y, 6, 2)
    s.pv(1, 11, 4, 84); s.pv(69, 11, 4, 84)
    s.ph(1, 89, 72, 3, seed=3)
    return s.fin()


def main():
    kit_p = CAST / "muebles_kit.json"
    kit = json.loads(kit_p.read_text(encoding="utf-8"))
    for pid, nombre, im, pisa in (("7A", "Lavamanos", lavamanos(), 48), ("7B", "Ropero de lienzos", ropero(), 96)):
        w = im.width * UP
        im.resize((w, im.height * UP), Image.NEAREST).save(CAST / f"{pid}.png")
        convierte(CAST / f"{pid}.png", CAST / f"{pid}_p1.png")
        kit["piezas"][pid] = {"file": f"{pid}.png", "nombre": nombre, "size": [w, im.height * UP], "frames": 1,
                              "tablero": [-w // 2, w // 2, pisa * UP]}
        print(pid, im.size, kit["piezas"][pid])
    kit_p.write_text(json.dumps(kit, ensure_ascii=False, indent=1), encoding="utf-8", newline="\r\n")


if __name__ == "__main__":
    main()
