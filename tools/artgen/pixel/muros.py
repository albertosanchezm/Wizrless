"""Muros del castillo: sillar, mamposteria de sotano y ladrillo de cocina. Paleta Castillo, pixel nativo.

A diferencia de los tiles antiguos (pixel_kit.py), la piedra se dibuja en paños de 128x128 que casan por los cuatro
lados, asi que un sillar puede ocupar varias casillas y el dibujo no se repite cada 16 px. scripts/room.gd elige el
trozo por la posicion de la casilla y pone encima el canto (coronacion, dintel y esquinas) segun donde haya aire.

    python tools/artgen/pixel/muros.py      -> assets/environment/castillo_px/muros.png, cantos.png y trabas.png (x4)

trabas.png: donde se tocan dos materiales, los bloques del que manda (sillar sobre ladrillo sobre mamposteria) que
cruzan la junta entran enteros en el otro. 4 direcciones (de donde viene el bloque: izquierda, derecha, arriba, abajo)
x 8 casillas de ancho; 8 filas de sillar y 8 de ladrillo.
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from castle_palette import ramp  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / "assets/environment/castillo_px"
K = (20, 12, 12)
SOMBRA = ramp("sombra_profunda")[0]
PIEDRA, ARGA, MUSGO, OXIDO, MADERA = (ramp(n) for n in ("piedra", "argamasa", "musgo", "oxido", "madera"))


def mezcla(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# rampas de 6 tonos por material: [junta honda, sombra, medio oscuro, medio, luz, filo]
SILLAR = [K, PIEDRA[0], mezcla(PIEDRA[0], PIEDRA[1], .6), PIEDRA[1], mezcla(PIEDRA[1], PIEDRA[2], .6), PIEDRA[3]]
MAMPO = [K, SOMBRA, ARGA[0], mezcla(ARGA[0], PIEDRA[1], .5), mezcla(ARGA[1], PIEDRA[2], .4), ARGA[2]]
LADRI = [K, mezcla(SOMBRA, MADERA[1], .5), mezcla(MADERA[1], PIEDRA[1], .4), mezcla(MADERA[2], PIEDRA[1], .55),
         mezcla(OXIDO[0], PIEDRA[2], .55), mezcla(OXIDO[1], PIEDRA[3], .55)]


def reparte(total, lo, hi, r):
    """trozos de entre lo y hi que suman total"""
    while True:
        out, s = [], 0
        while total - s > hi:
            n = r.randint(lo, hi)
            out.append(n)
            s += n
        if lo <= total - s <= hi:
            return out + [total - s]


def bloque(a, x0, y0, w, h, rampa, r, tono, redondeo=1, wrap=True):
    """un sillar en relieve: filo de luz arriba y a la derecha, sombra abajo y a la izquierda, junta alrededor"""
    H, W = a.shape[:2]

    def put(x, y, c):
        if wrap:
            a[y % H, x % W] = c
        elif 0 <= x < W and 0 <= y < H:
            a[y, x] = c
    for j in range(h - 1):
        for i in range(w - 1):
            esquina = (i in (0, w - 2)) + (j in (0, h - 2)) == 2
            if esquina and redondeo:
                continue
            t = tono
            if j == 0:
                t += 1
            elif j == h - 2:
                t -= 1
            if i == w - 2 and 0 < j < h - 2:
                t += 1
            elif i == 0 and j > 0:
                t -= 1
            put(x0 + i, y0 + j, rampa[max(1, min(5, t))])
    # vetas y picaduras: pocas manchas pequeñas, no ruido
    for _ in range(max(1, w * h // 70)):
        if w < 7 or h < 6:
            break
        i, j = r.randint(2, w - 5), r.randint(2, h - 4)
        c = rampa[max(1, tono - 1)] if r.random() < .65 else rampa[min(5, tono + 1)]
        for q in range(r.randint(1, 3)):
            put(x0 + i + q, y0 + j, c)
        if r.random() < .35:
            put(x0 + i, y0 + j + 1, c)
    if w > 12 and r.random() < .13:      # grieta que baja desde el borde
        i, j = r.randint(4, w - 5), 0
        while j < h - 2 and r.random() < .88:
            put(x0 + i, y0 + j, rampa[0 if j < 3 else 1])
            put(x0 + i + 1, y0 + j, rampa[min(5, tono + 1)])
            i += r.choice([-1, 0, 0, 1])
            j += 1
            i = max(2, min(w - 4, i))
    if w > 9 and r.random() < .16:       # esquina rota
        n = r.randint(2, 3)
        for j in range(n):
            for i in range(n - j):
                put(x0 + w - 2 - i, y0 + h - 2 - j, rampa[0 if i + j < n - 1 else 1])


def tono_al_azar(r):
    return r.choices([2, 3, 4], [.3, .52, .18])[0]


def pano(w, h, rampa, r, hiladas, sillares, musgo=0.0, bloques=None):
    """paño de hiladas irregulares que casa consigo mismo; en bloques deja [x, y, ancho, alto] de cada sillar"""
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = rampa[0]
    y = 0
    previas = []
    for alto in reparte(h, *hiladas, r):
        for _ in range(200):                 # sin juntas en vertical con la hilada de arriba
            x = r.randint(0, 40)
            anchos = reparte(w, *sillares, r)
            js, q = [], x
            for n in anchos:
                js.append(q % w)
                q += n
            if all(abs(p - n) > 2 for p in js for n in previas):
                break
        previas = js
        for n, jx in zip(anchos, js):
            bloque(a, jx, y, n, alto, rampa, r, tono_al_azar(r))
            if bloques is not None:
                bloques.append((jx, y, n, alto))
        y += alto
    if musgo:
        for _ in range(int(w * h / 400 * musgo)):
            x, y = r.randint(0, w - 1), r.randint(0, h - 1)
            if tuple(a[y, x]) == tuple(rampa[0]):
                for q in range(r.randint(1, 4)):
                    if tuple(a[y, (x + q) % w]) == tuple(rampa[0]):
                        a[y, (x + q) % w] = MUSGO[r.randint(0, 1)]
    return a


CURVA = {5: (5, 3, 2, 1, 1), 2: (2, 1)}      # px que se come cada fila desde la esquina


def esquina(a, rampa, mask, v):
    """la casilla de esquina entera: un sillar que hace las dos caras, con el canto gastado (transparente). Aqui el
    paño no se dibuja (room.gd), asi que todo lo que no sea canto tiene que ser piedra"""
    arriba, abajo, izq, der = (bool(mask & b) for b in (1, 2, 4, 8))
    base = np.zeros((16, 16, 3), np.uint8)
    base[:] = rampa[3]
    base[0 if not arriba else 6] = rampa[4]
    base[8] = rampa[2]
    if not abajo:
        base[14], base[15] = rampa[2], K
    if not (izq and der):                     # junta con la hilada de al lado
        base[:, 15 if izq else 0] = K
        base[:, 14 if izq else 1] = rampa[4 if izq else 2]
    for x, y in ((5, 4), (6, 4), (10, 7), (4 + v, 12), (9, 11 - v)):
        base[y, x] = rampa[2]
    hueco = a[..., 3] < 255
    a[hueco, :3] = np.where(a[hueco, 3:] > 0, base[hueco] // 2, base[hueco])
    a[..., 3] = 255
    for lado, x0, d in ((izq, 0, 1), (der, 15, -1)):
        if not lado:
            continue
        for hay, y0, e, n in ((arriba, 0, 1, 2), (abajo, 15, -1, 5)):
            if not hay:
                continue
            for j, come in enumerate(CURVA[n]):
                a[y0 + e * j, [x0 + d * i for i in range(come)]] = 0
                a[y0 + e * j, x0 + d * come, :3] = K if n == 5 else rampa[2]
            if n == 5:
                a[y0 - 5, x0, :3] = K


def canto(rampa, mask, v, r):
    """canto de una casilla con aire arriba (1), abajo (2), a la izquierda (4) o a la derecha (8)"""
    a = np.zeros((16, 16, 4), np.uint8)

    def put(x, y, c, al=255):
        if 0 <= x < 16 and 0 <= y < 16:
            a[y, x] = tuple(c) + (al,)
    arriba, abajo, izq, der = (bool(mask & b) for b in (1, 2, 4, 8))
    for lado, x0, d in ((izq, 0, 1), (der, 15, -1)):
        if not lado:
            continue
        # cadena de esquina: sillares largos y cortos alternos, una pieza por casilla
        largo = 9 if v % 2 else 6
        for y in range(16):
            for i in range(largo):
                x = x0 + d * i
                t = 4
                if y == 0:
                    t = 5
                elif y >= 14:
                    t = 2
                if i == largo - 1 or y == 15:
                    t = 0
                elif i == 0:
                    t = 5 if der and d == -1 else 3
                put(x, y, rampa[t])
        for _ in range(3):
            put(x0 + d * r.randint(2, largo - 3), r.randint(3, 12), rampa[3])
    if abajo:
        # dintel: moldura con el canto de abajo en sombra
        for x in range(16):
            put(x, 9, rampa[0])
            put(x, 10, rampa[4])
            put(x, 11, rampa[3])
            put(x, 12, rampa[3])
            put(x, 13, rampa[2])
            put(x, 14, rampa[1])
            put(x, 15, K)
        if v in (1, 2):
            for y in range(10, 15):
                put(4 + v * 3, y, rampa[1])
                put(5 + v * 3, y, rampa[4 if y < 13 else 3])
    if arriba:
        # coronacion: losas gastadas con filo de luz, canto y sombra arrojada
        for x in range(16):
            put(x, 0, mezcla(ARGA[3], PIEDRA[5], .45))
            put(x, 1, mezcla(ARGA[3], PIEDRA[3], .35))
            put(x, 2, mezcla(ARGA[2], PIEDRA[3], .35))
            put(x, 3, mezcla(ARGA[2], PIEDRA[2], .5))
            put(x, 4, ARGA[1])
            put(x, 5, K)
            put(x, 6, K, 150)
            put(x, 7, K, 80)
        junta = {0: 5, 1: None, 2: 11, 3: 2}[v]
        if junta is not None:
            for y in range(0, 5):
                put(junta, y, ARGA[0])
            put(junta + 1, 1, mezcla(ARGA[3], PIEDRA[5], .45))
        for _ in range(2):
            x = r.randint(0, 13)
            put(x, 2, ARGA[2])
            put(x + 1, 2, ARGA[1])
        if v == 1:                      # mella
            put(9, 0, ARGA[1]); put(10, 0, ARGA[1]); put(10, 1, ARGA[1])
        if v == 3:                      # matas de musgo que cuelgan
            for x, n in ((7, 2), (8, 4), (9, 3), (12, 2)):
                put(x, 0, MUSGO[2])
                for y in range(1, 1 + n):
                    put(x, y, MUSGO[1])
        if izq:
            for y in range(5):
                put(0, y, mezcla(ARGA[3], PIEDRA[5], .2) if y else ARGA[1])
        if der:
            for y in range(5):
                put(15, y, PIEDRA[5] if y else ARGA[1])
    if mask & 3 and mask & 12:
        esquina(a, rampa, mask, v)
    else:
        # cada piedra de la arista, con las puntas gastadas: la linea del muro no baja a cordel
        for lado, x0, d in ((izq, 0, 1), (der, 15, -1)):
            if lado:
                put(x0, 0, rampa[0]); put(x0, 13, rampa[0]); put(x0, 14, rampa[0]); put(x0 + d, 14, rampa[0])
                put(x0 + d, 0, rampa[3])
                if v in (1, 2):
                    put(x0, 1, rampa[0]); put(x0, 12, rampa[1])
                if v == 3:
                    put(x0, 6, rampa[1]); put(x0, 7, rampa[1])
    return a


def trabas(a, bloques):
    """(128, 512) RGBA: por direccion, lo que entra en cada casilla de los bloques que vienen de la de al lado"""
    out = np.zeros((128, 512, 4), np.uint8)
    for k in range(4):
        for cy in range(8):
            for cx in range(8):
                celda = np.zeros((16, 16, 4), np.uint8)
                for bx, by, w, h in bloques:
                    for dx in (-128, 0, 128):
                        for dy in (-128, 0, 128):
                            x0, y0 = bx + dx - cx * 16, by + dy - cy * 16          # en la casilla
                            x1, y1 = x0 + w, y0 + h                                # incluye su junta (dcha. y abajo)
                            if x1 <= 0 or y1 <= 0 or x0 >= 16 or y0 >= 16:
                                continue
                            cruza = (x0 < 0, x1 > 17, y0 < 0, y1 > 17)[k]
                            if not cruza:
                                continue
                            fila = slice(max(y0 - 1, 0), min(y1, 16))
                            col = slice(max(x0 - 1, 0), min(x1, 16))
                            if k == 0 and x1 > 16 or k == 1 and x0 < 1:            # muy largo: se corta en la junta
                                celda[fila, 0 if k == 0 else 15] = K + (255,)
                                continue
                            yy, xx = np.mgrid[fila, col]
                            celda[fila, col, :3] = a[(yy + cy * 16) % 128, (xx + cx * 16) % 128]
                            celda[fila, col, 3] = 255
                out[cy * 16:cy * 16 + 16, (k * 8 + cx) * 16:(k * 8 + cx) * 16 + 16] = celda
    return out


MATERIALES = [("sillar", SILLAR, (9, 13), (13, 27), .5), ("mamposteria", MAMPO, (6, 11), (7, 17), 1.6),
              ("ladrillo", LADRI, (5, 6), (11, 14), .15)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    panos, cantos, trab = [], [], []
    for i, (_, rampa, hil, sil, mus) in enumerate(MATERIALES):
        r = random.Random(41 + i)
        bloques = []
        panos.append(pano(128, 128, rampa, r, hil, sil, mus, bloques))
        if i != 1:
            trab.append(trabas(panos[-1], bloques))
        cantos.append(np.concatenate([np.concatenate([canto(rampa, m, v, r) for m in range(16)], 1) for v in range(4)], 0))
    for n, a in (("muros", np.concatenate(panos, 1)), ("cantos", np.concatenate(cantos, 0)),
                 ("trabas", np.concatenate(trab, 0))):
        im = Image.fromarray(a)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(OUT / (n + ".png"))


if __name__ == "__main__":
    main()
