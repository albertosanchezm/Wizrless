"""Kit de plataformas pisables (repisas '=' del mapa): un tipo por fila, piezas de 16x16 px nativos en columnas.

Columnas: 0 inicio, 1 tramo, 2 tramo con apoyo, 3 final, 4 suelta (una sola casilla).
Codigo visual unico: TODAS las plataformas llevan el mismo canto de arriba, 1 px claro y 1 px medio (CANTO); lo que no
se pisa (montantes, tirantes, escuadras, mensulas) nunca lo lleva. La colision no cambia: la tabla de arriba, 16 px
de mundo (4 nativos), atravesable desde abajo.

Tipos (fila):
  0 tablon   la repisa de siempre (madera clara con escuadra), con el canto comun
  2 estante  estudio: balda de libreria de nogal, el costado de la libreria baja desde los extremos
  3 despensa cocina: balda de pino de la despensa, con su pie y escuadra de hierro
  4 vasar    cocina: balda de pino sobre mensulas de piedra del muro (sin pies), escuadra de hierro en cada apoyo
  1 balda    bodega: balda gruesa de roble viejo, tablones con clavos, canto gastado; en los extremos el montante del
             botellero que baja, y en el tramo con apoyo un tirante de hierro

    python tools/artgen/pixel/plataformas.py

Salida: art/pixel/plataformas/plataformas.png (nativo) y assets/environment/plataformas/plataformas.png (x4).
El tipo por sala o por repisa va en assets/environment/<fondos>/plataformas.json.
"""
import random
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "plataformas"
GAME = ROOT / "assets" / "environment" / "plataformas"
T = 16
TIPOS = ["tablon", "balda", "estante", "despensa", "vasar"]
CONTORNO = (18, 13, 15)
CANTO = [(232, 206, 150), (176, 142, 98)]          # 1 px claro + 1 px medio: lo que se pisa, en todo el juego
TABLON = [(74, 44, 28), (112, 68, 40), (146, 92, 54), (170, 112, 66)]
ROBLE = [(30, 20, 15), (44, 29, 20), (58, 39, 26), (72, 50, 34), (88, 62, 42)]     # gama de toneles y botellero
NOGAL = [(20, 13, 10), (30, 20, 15), (42, 28, 20), (56, 38, 27), (70, 48, 34)]      # librerias del estudio
PINO = [(40, 29, 20), (56, 41, 28), (78, 58, 39), (98, 74, 50), (118, 90, 60)]      # despensa de la cocina
MADERAS = {"balda": ROBLE, "estante": NOGAL, "despensa": PINO, "vasar": PINO}
HIERRO = [(24, 22, 26), (44, 40, 44), (70, 66, 70)]
CLAVO = (128, 120, 112)


def lienzo():
    return np.zeros((T, T, 4), np.uint8)


def px(a, x, y, c):
    if 0 <= x < T and 0 <= y < T:
        a[y, x] = list(c) + [255]


def canto(a, x0=0, x1=T - 1):
    for x in range(x0, x1 + 1):
        px(a, x, 0, CANTO[0])
        px(a, x, 1, CANTO[1])


def tablon(pieza):
    a = lienzo()
    for x in range(T):
        px(a, x, 2, TABLON[2] if x % 7 else TABLON[1])
        px(a, x, 3, TABLON[1])
        px(a, x, 4, TABLON[0])
    canto(a)
    if pieza == 2:          # escuadra de madera bajo la tabla, como antes
        for i in range(8):
            for x in range(6, 6 + max(1, 8 - i)):
                px(a, x, 5 + i, TABLON[1] if x > 6 else TABLON[0])
            px(a, 6, 5 + i, TABLON[0])
    if pieza in (0, 4):
        for y in range(1, 5):
            px(a, 0, y, TABLON[0])
    if pieza in (3, 4):
        for y in range(1, 5):
            px(a, T - 1, y, TABLON[0])
    return a


def balda(pieza, rng, ROBLE=ROBLE, tirante=True, montante=True):
    """balda gruesa de roble viejo: 6 px de canto (2 de pisada + 4 de madera), veta, junta de tablones y clavos"""
    a = lienzo()
    for x in range(T):
        for y in range(2, 7):
            c = ROBLE[3] if y == 2 else ROBLE[2] if y < 5 else ROBLE[1]
            if y in (3, 5) and rng.random() < 0.3:
                c = ROBLE[1] if y == 3 else ROBLE[0]                     # veta
            px(a, x, y, c)
        px(a, x, 7, CONTORNO)                                            # sombra bajo la balda
    canto(a)
    # canto gastado: el claro de arriba se come en un par de sitios (sigue leyendose como pisable)
    for x in rng.sample(range(2, T - 2), 2):
        px(a, x, 0, CANTO[1])
    if pieza == 1 and rng.random() < 0.5:
        for y in range(2, 7):
            px(a, 9, y, ROBLE[0])                                        # junta entre tablones
    # clavos en la cara de la balda
    for x in ((3, 12) if pieza != 1 else (6,)):
        px(a, x, 4, CLAVO)
    if pieza in (0, 3, 4) and montante:
        # montante del botellero que baja desde la balda (la pata sigue en el fondo)
        lados = {0: [1], 3: [T - 5], 4: [1, T - 5]}[pieza]
        for x0 in lados:
            for y in range(8, T):
                for x in range(x0, x0 + 4):
                    px(a, x, y, ROBLE[2] if x == x0 + 1 else ROBLE[1])
                px(a, x0 - 1, y, CONTORNO)
                px(a, x0 + 4, y, CONTORNO)
            px(a, x0 + 1, 9, CLAVO)
    if pieza == 2 and tirante:
        # tirante de hierro en diagonal hacia la pared, con su argolla
        for i in range(7):
            px(a, 4 + i, 8 + i, HIERRO[1])
            px(a, 5 + i, 8 + i, HIERRO[0])
        px(a, 11, 14, HIERRO[2])
        px(a, 4, 8, HIERRO[2])
    for y in range(2, 7):                                                # testas en los extremos
        if pieza in (0, 4):
            px(a, 0, y, ROBLE[0])
        if pieza in (3, 4):
            px(a, T - 1, y, ROBLE[0])
    return a


def escuadra(a, x):
    """escuadra de hierro bajo la balda, contra el muro: brazo vertical y tornapunta"""
    for y in range(8, T):
        px(a, x, y, HIERRO[1])
        px(a, x + 1, y, HIERRO[0])
    for i in range(6):
        px(a, x + 2 + i, 8 + i, HIERRO[1])
    px(a, x, 8, HIERRO[2])
    px(a, x, 13, CLAVO)


def main():
    rng = random.Random(7)
    filas = []
    for tipo in TIPOS:
        piezas = [tablon(p) if tipo == "tablon" else
                  balda(p, rng, MADERAS[tipo], tipo not in ("estante", "vasar"), tipo != "vasar") for p in range(5)]
        if tipo == "vasar":
            for p in (0, 2, 3, 4):
                escuadra(piezas[p], {0: 3, 2: 7, 3: T - 6, 4: 7}[p])
        filas.append(np.concatenate(piezas, axis=1))
    atlas = Image.fromarray(np.concatenate(filas, axis=0))
    ART.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    atlas.save(ART / "plataformas.png")
    atlas.resize((atlas.width * 4, atlas.height * 4), Image.NEAREST).save(GAME / "plataformas.png")
    print(atlas.size, TIPOS)


if __name__ == "__main__":
    main()
