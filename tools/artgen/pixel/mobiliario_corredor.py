"""Mobiliario de corredor por el que se sube (sala N2): sustituye a las pasarelas de madera de la pared.

- 6A Aparador: 48 px de alto (3 casillas), dos puertas y tres cajones, con la encimera despejada.
- 6B Armario ropero: 96 px de alto (6 casillas), dos hojas de cuarterones, cajon y cornisa plana.
- 6C Lampara de corredor: travesano de roble y hierro con tres faroles por debajo, colgado de una cadena. La cadena
  mide 15 casillas desde el travesano: en N2 sube por la boca del techo hasta las vigas del desvan.

Mismo trazo, paleta y contorno que la lamina 1A-5C (muebles.py). Guarda x4 las originales y las _p1 en
assets/props/castillo/ y anade las piezas a muebles_kit.json con su "tablero" (lo que se pisa si el mueble lleva
Repisa marcado en la sala).

  python tools/artgen/pixel/mobiliario_corredor.py
"""
import json
from pathlib import Path

from PIL import Image

import muebles as M
from ornamentos_p1 import convierte

ROOT = Path(__file__).resolve().parents[3]
CAST = ROOT / "assets" / "props" / "castillo"
UP = 4
CADENA = 240        # px del travesano de la lampara a su anclaje


def cuarteron(s, x, y, w, h):
    """panel rehundido: sombra arriba y a la izquierda, luz abajo y a la derecha"""
    s.r(x, y, w, h, "m2")
    s.r(x, y, w, 1, "m1"); s.r(x, y, 1, h, "m1")
    s.r(x, y + h - 1, w, 1, "m4"); s.r(x + w - 1, y, 1, h, "m4")
    s.r(x + 3, y + 3, w - 6, h - 6, "m3")
    s.r(x + 3, y + 3, w - 6, 1, "m4"); s.r(x + 3, y + h - 4, w - 6, 1, "m1")


def tirador(s, x, y):
    s.r(x, y, 2, 2, "o2"); s.px(x, y + 1, "o1"); s.px(x, y + 2, "k"); s.px(x + 1, y + 2, "k")


def aparador():
    s = M.S(74, 47)
    s.ph(0, 0, 74, 4, seed=4)                               # encimera con vuelo
    s.r(2, 4, 70, 1, "m1")
    s.r(3, 5, 68, 36, "m3")
    for n, x in enumerate((6, 28, 50)):                     # tres cajones
        s.ph(x, 7, 18, 8, seed=n + 1)
        s.r(x, 15, 18, 1, "k")
        tirador(s, x + 8, 10)
    s.ph(3, 17, 68, 2, seed=8)
    for x in (6, 39):                                       # dos puertas
        s.r(x, 20, 29, 20, "m3")
        s.r(x, 20, 29, 1, "m4"); s.r(x, 20, 1, 20, "m2"); s.r(x + 28, 20, 1, 20, "m4"); s.r(x, 39, 29, 1, "m1")
        cuarteron(s, x + 4, 23, 21, 14)
    s.r(36, 20, 2, 20, "k")
    tirador(s, 32, 29); tirador(s, 40, 29)
    s.pv(1, 5, 4, 42); s.pv(69, 5, 4, 42)                   # montantes hasta el suelo
    s.ph(1, 40, 72, 3, seed=9)
    return s.fin()


def armario():
    s = M.S(66, 95)
    s.ph(0, 0, 66, 4, seed=2)                               # cornisa plana, con vuelo
    s.r(2, 4, 62, 2, "m2"); s.r(2, 4, 62, 1, "m1")
    s.ph(1, 6, 64, 3, seed=5)
    for x in range(5, 61, 6):                               # dentellones
        s.r(x, 9, 3, 2, "m4"); s.px(x, 10, "m2")
    s.r(3, 11, 60, 79, "m3"); s.r(3, 11, 60, 1, "m1")
    for x in (7, 34):                                       # hojas: dos cuarterones altos y uno bajo
        s.r(x, 13, 25, 58, "m3")
        s.r(x, 13, 25, 1, "m4"); s.r(x, 13, 1, 58, "m2"); s.r(x + 24, 13, 1, 58, "m4"); s.r(x, 70, 25, 1, "m1")
        cuarteron(s, x + 4, 17, 17, 31)
        cuarteron(s, x + 4, 52, 17, 15)
    s.r(32, 13, 2, 58, "k")
    for y in (19, 60):                                      # bisagras de hierro
        s.hierro(6, y, 7, 2); s.hierro(53, y, 7, 2)
    s.r(27, 47, 3, 6, "h1"); s.r(29, 47, 1, 6, "h2"); s.px(28, 50, "k")     # bocallave
    tirador(s, 36, 49)
    s.ph(3, 73, 60, 2, seed=6)
    s.ph(7, 77, 52, 10, seed=7); s.r(7, 87, 52, 1, "k")     # cajon
    tirador(s, 18, 81); tirador(s, 46, 81)
    s.pv(1, 11, 4, 84); s.pv(61, 11, 4, 84)
    s.ph(1, 89, 64, 3, seed=3)
    return s.fin()


FAROLES = (14, 54, 94)      # x de cada farol en la lampara


def lampara():
    ancho, y0 = 112, CADENA
    s = M.S(ancho, y0 + 29)
    cx = ancho // 2

    def eslabones(x, a, b):
        for y in range(a, b):
            k = (y - a) % 6
            if k < 4:
                s.px(x - 1, y, "h1"); s.px(x + 1, y, "h2")
                if k in (0, 3):
                    s.px(x, y, "h2")
            else:
                s.px(x, y, "h2")

    eslabones(cx, 0, y0 - 34)
    for i in range(34):                                     # tirantes del aro a los extremos del travesano
        d = round(i * 44 / 33)
        for lado in (-1, 1):
            s.px(cx + lado * d, y0 - 34 + i, "h2" if i % 4 < 2 else "h1")
            s.px(cx + lado * d + 1, y0 - 34 + i, "h1")
    s.r(cx - 2, y0 - 37, 5, 5, "h1"); s.r(cx - 2, y0 - 37, 5, 1, "h2"); s.r(cx - 1, y0 - 35, 3, 2, None)   # aro
    s.ph(0, y0, ancho, 6, seed=11)                          # travesano
    s.r(0, y0 + 5, ancho, 1, "m1")
    for x, w in ((0, 3), (11, 9), (51, 9), (91, 9), (ancho - 3, 3)):     # abrazaderas
        s.hierro(x, y0, w, 6)
        s.rem(x + w // 2, y0 + 2)
    for x in FAROLES:                                       # faroles: gancho, sombrerete, vidrio con vela y base
        c = x + 1
        s.r(c, y0 + 6, 1, 3, "h2")
        s.r(c - 1, y0 + 9, 3, 1, "h2"); s.r(c - 3, y0 + 10, 7, 1, "h2"); s.r(c - 5, y0 + 11, 11, 2, "h1")
        s.r(c - 5, y0 + 11, 11, 1, "h2")
        s.r(c - 4, y0 + 13, 9, 13, "t2")                    # vidrio
        s.r(c - 3, y0 + 14, 7, 11, "t1")
        s.r(c - 1, y0 + 21, 3, 5, "v1"); s.r(c + 1, y0 + 21, 1, 5, "v2"); s.px(c, y0 + 20, "k")
        s.r(c - 5, y0 + 13, 1, 13, "h1"); s.r(c + 5, y0 + 13, 1, 13, "h2")
        s.r(c - 5, y0 + 26, 11, 2, "h1"); s.r(c - 5, y0 + 26, 11, 1, "h2"); s.r(c - 1, y0 + 28, 3, 1, "h1")
    return s.fin()


def main():
    kit_p = CAST / "muebles_kit.json"
    kit = json.loads(kit_p.read_text(encoding="utf-8"))
    for pid, nombre, im, pisa in (("6A", "Aparador", aparador(), 48), ("6B", "Armario ropero", armario(), 96),
                                  ("6C", "Lámpara de corredor", lampara(), 30)):
        grande = im.resize((im.width * UP, im.height * UP), Image.NEAREST)
        w = im.width * UP
        pieza = {"file": f"{pid}.png", "nombre": nombre, "size": [w, im.height * UP], "frames": 1,
                 "tablero": [-w // 2, w // 2, pisa * UP]}       # se pisa la fila clara, bajo el contorno
        nombres = [pid]
        if pid == "6C":
            nombres.append("6C_solido")                         # las llamas las pone el juego (particulas)
            pieza["colgante"] = True
            pieza["luces"] = [[round((x + 2.5 - im.width / 2) * UP), -13 * UP, "vela"] for x in FAROLES]
        for n in nombres:
            grande.save(CAST / f"{n}.png")
            convierte(CAST / f"{n}.png", CAST / f"{n}_p1.png")
        kit["piezas"][pid] = pieza
        print(pid, im.size, pieza)
    kit_p.write_text(json.dumps(kit, ensure_ascii=False, indent=1), encoding="utf-8", newline="\r\n")


if __name__ == "__main__":
    main()
