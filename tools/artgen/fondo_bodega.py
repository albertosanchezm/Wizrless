"""Bodega (S1): tres propuestas de fondo de frente, sin punto de fuga ni suelo pintado, integradas con los muros.

  P1  muro con hornacinas: la misma mamposteria del nivel, mas oscura; contrafuertes donde estan las velas del
      juego; hornacinas de medio punto a ras de suelo con los toneles del juego de frente, tinajas y botellas; a la
      izquierda un botellero de madera cuyas baldas son las repisas del juego
  P2  arqueria en planos paralelos: pilares y arcos rebajados de la misma piedra; detras una segunda arqueria mas
      pequena y oscura y al fondo casi negro con una luz fria que baja. Tres planos fijos (S1 no lleva parallax)
  P3  imagen de FLUX.2 [klein] sobre la maqueta plana de P1, a la paleta del castillo y con el filtro aprobado

Todo en pixel nativo (16 por casilla) y del tamano de la sala; la piedra va alineada con la rejilla del mundo, asi que
sus juntas siguen las de los muros. Sombra de contacto del techo, los laterales y el suelo del nivel.

  python tools/artgen/fondo_bodega.py p1|p2|todas
  python tools/artgen/fondo_bodega.py gen [--seeds 4] [--seed0 500] [--denoise 0.55]     (P3: necesita ComfyUI)
  python tools/artgen/fondo_bodega.py p3 --v1 <semilla>

Salen a assets/environment/escuela_hd/s1_p1|p2|p3.webp; se elige con Ajustes.fondo_frontal ("S1 Bodega": "p1").
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "artgen"))
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
import fondos_hd as fh  # noqa: E402

GAME = fh.GAME
OUT = fh.OUT / "frontal"
MUROS = ROOT / "assets" / "environment" / "castillo_px" / "muros.png"
PIEZAS = ROOT / "assets" / "props" / "escuela"
NIVEL = ROOT / "data" / "levels" / "escuela_fase1.json"
SALA = "S1 Bodega"
CONTORNO = (18, 13, 15)
MATERIAL = 1                    # mamposteria (fondos.json)

# casillas del mundo (de los datos del nivel): velas del juego en la pared (Room._build_props) y la sala
VELAS = [(275.5, 112.5), (274.5, 118.5), (279.5, 121.5), (271.5, 124.5), (286.5, 124.5), (293.5, 124.5),
         (300.5, 124.5)]


def nivel():
    return json.loads(NIVEL.read_text(encoding="utf-8"))


def sala():
    return nivel()["salas"][SALA]


def medidas():
    x0, y0, x1, y1 = sala()
    return (x1 - x0) * 16, (y1 - y0) * 16


def u(x):
    """casilla del mundo -> pixel nativo de la imagen"""
    return round((x - sala()[0]) * 16)


def v(y):
    return round((y - sala()[1]) * 16)


def repisas():
    """repisas de madera de la sala: (u0, u1, v de su cara de arriba)"""
    x0, y0, x1, y1 = sala()
    return [(u(r[0]), u(r[2]), v(r[1])) for r in nivel()["repisas"] if x0 <= r[0] < x1 and y0 <= r[1] < y1]


def solidos():
    """mascara (alto, ancho) de pixel nativo: True donde el nivel tiene piedra, con un margen de 2 casillas alrededor de
    la sala (para la sombra de contacto). Se rehace el mapa con salas y pasos, como plano_fase1."""
    d = nivel()
    x0, y0, x1, y1 = sala()
    m = 3
    gx0, gy0 = x0 - m, y0 - m
    W, H = x1 - x0 + 2 * m, y1 - y0 + 2 * m
    aire = np.zeros((H, W), bool)
    for r in list(d["salas"].values()) + [p for p in d["pasos"]]:
        a, b, c, e = r
        aire[max(0, b - gy0):max(0, e - gy0), max(0, a - gx0):max(0, c - gx0)] = True
    for r in d.get("solidos", []):
        a, b, c, e = r
        aire[max(0, b - gy0):max(0, e - gy0), max(0, a - gx0):max(0, c - gx0)] = False
    for f in d["muros_falsos"]:
        a, b, c, e = f["muro"]
        aire[max(0, b - gy0):max(0, e - gy0), max(0, a - gx0):max(0, c - gx0)] = False
    big = np.kron(~aire, np.ones((16, 16), bool))
    return big, m * 16


def sombra_contacto(img, fuerza=0.8, alcance=20):
    """oscurece el fondo junto a la piedra del nivel (techo, laterales, suelo): esta detras y pegado"""
    sol, m = solidos()
    dist = ndimage.distance_transform_edt(~sol)[m:m + img.height, m:m + img.width]
    k = 1 - fuerza * np.clip(1 - dist / alcance, 0, 1) ** 1.6
    a = np.asarray(img, dtype=np.float32).copy()
    a[..., :3] *= k[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------------------------------------ piedra del juego
def pano(f=1.0, gris=0.25, frio=0.0):
    m = Image.open(MUROS).convert("RGB")
    p = np.asarray(m.crop((MATERIAL * 512, 0, MATERIAL * 512 + 512, 512)).resize((128, 128), Image.NEAREST),
                   dtype=np.float32)
    p = p * f
    g = p.mean(axis=2, keepdims=True)
    p = p * (1 - gris) + g * gris + np.array([-6, -2, 8]) * frio
    return p.clip(0, 255)


def piedra(w, h, f=1.0, gris=0.08, frio=0.0, desfase=(0, 0)):
    """la mamposteria del nivel en la posicion del mundo de la sala: las juntas siguen las de los muros. desfase:
    otra fabrica (pilares), con sus hiladas propias"""
    p = pano(f, gris, frio)
    x0, y0 = (sala()[0] * 16 + desfase[0]) % 128, (sala()[1] * 16 + desfase[1]) % 128
    reps = np.tile(p, ((h + y0) // 128 + 2, (w + x0) // 128 + 2, 1))
    return Image.fromarray(reps[y0:y0 + h, x0:x0 + w].astype(np.uint8))


def pega_piedra(img, mask, f, gris=0.08, frio=0.0, desfase=(0, 0)):
    """rellena la mascara con la misma piedra (alineada) a otro tono"""
    p = piedra(img.width, img.height, f, gris, frio, desfase)
    img.paste(p, (0, 0), mask)


def mascara(w, h, dibuja):
    m = Image.new("L", (w, h), 0)
    dibuja(ImageDraw.Draw(m))
    return m


def oscurece(img, mask, k):
    a = np.asarray(img, dtype=np.float32).copy()
    mm = np.asarray(mask, dtype=np.float32)[..., None] / 255.0
    a[..., :3] = a[..., :3] * (1 - mm * (1 - k))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def pieza(nombre, f=1.0):
    im = Image.open(PIEZAS / nombre).convert("RGBA")
    im = im.resize((im.width // 4, im.height // 4), Image.NEAREST)
    a = np.asarray(im, dtype=np.float32).copy()
    a[..., :3] *= f
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------------------------------------ elementos
MADERA = (58, 38, 26)
MADERA_LUZ = (84, 56, 36)
MADERA_SOMBRA = (34, 22, 16)


def contrafuerte(img, cx, h, ancho=26, top=0, f=0.8):
    """pilar de la misma piedra algo mas clara, con zocalo en el suelo y la vela del juego encima; llega al techo"""
    x0, x1 = cx - ancho // 2, cx + ancho // 2 - 1
    # sombra que el pilar echa sobre la pared, a su derecha (luz de las velas de arriba a la izquierda)
    img.paste(oscurece(img, mascara(img.width, img.height, lambda d: d.rectangle((x1 + 1, top, x1 + 7, h), fill=255)),
                       0.62))
    m = mascara(img.width, img.height, lambda d: d.rectangle((x0, top, x1, h), fill=255))
    pega_piedra(img, m, f, 0.06, 0, (40, 6))
    # volumen: canto de luz a la izquierda y cara en sombra a la derecha
    img.paste(oscurece(img, mascara(img.width, img.height, lambda d: d.rectangle((x1 - 4, top, x1, h), fill=255)),
                       0.72))
    d = ImageDraw.Draw(img)
    d.line((x0, top, x0, h), fill=CONTORNO)
    d.line((x1, top, x1, h), fill=CONTORNO)
    d.line((x0 + 1, top, x0 + 1, h), fill=(104, 88, 76))
    d.line((x1 - 1, top, x1 - 1, h), fill=(44, 34, 32))
    # zocalo: dos hiladas que sobresalen, apoyadas en el suelo
    d.rectangle((x0 - 3, h - 14, x1 + 3, h - 1), fill=(78, 66, 60), outline=CONTORNO)
    d.line((x0 - 2, h - 13, x1 + 2, h - 13), fill=(110, 94, 84))
    d.line((x0 - 2, h - 7, x1 + 2, h - 7), fill=(40, 32, 30))


def medio_pilar(img, lado, h, top=0, bottom=None, ancho=14, f=0.8):
    """medio pilar pegado a un lateral de la sala (arranca del muro real)"""
    bottom = h if bottom is None else bottom
    x0, x1 = (0, ancho - 1) if lado < 0 else (img.width - ancho, img.width - 1)
    m = mascara(img.width, img.height, lambda d: d.rectangle((x0, top, x1, bottom), fill=255))
    pega_piedra(img, m, f, 0.2, 0, (40, 6))
    d = ImageDraw.Draw(img)
    xe = x1 if lado < 0 else x0
    d.line((xe, top, xe, bottom), fill=CONTORNO)
    d.line((xe - lado, top, xe - lado, bottom), fill=(104, 88, 76) if lado > 0 else (44, 34, 32))
    if bottom >= h - 1:
        d.rectangle((min(x0, x1 + 3) if lado > 0 else x0, h - 14, x1 if lado > 0 else x1 + 3, h - 1),
                    fill=(78, 66, 60), outline=CONTORNO)
    return x0, x1


def cornisa(img, alto=7):
    """cornisa bajo el techo, de la que nacen los nervios"""
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.width, alto), fill=(54, 44, 40))
    d.line((0, alto, img.width, alto), fill=CONTORNO)
    d.line((0, alto - 1, img.width, alto - 1), fill=(88, 74, 66))
    for x in range(4, img.width, 12):
        d.rectangle((x, alto + 1, x + 5, alto + 3), fill=(48, 38, 34), outline=CONTORNO)       # canecillos


def hornacina(img, x0, x1, h, alto, f_dentro=0.3):
    """hueco de medio punto a ras de suelo, hondo: la piedra de dentro mucho mas oscura y la sombra del arco"""
    r = (x1 - x0) // 2
    top = h - alto
    OCUPADO.append([x0 - 5, top - 5, x1 + 5, h, "hornacina"])
    def hueco(d, g=0):
        d.rectangle((x0 + g, top + r, x1 - g, h), fill=255)
        d.pieslice((x0 + g, top + g, x1 - g, top + 2 * r - g), 180, 360, fill=255)
    m = mascara(img.width, img.height, hueco)
    pega_piedra(img, m, f_dentro, 0.4, 0.4)
    # sombra interior: mas honda arriba y en los costados (el arco tapa la luz)
    a = np.asarray(img, dtype=np.float32).copy()
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    lado = np.clip(1 - np.minimum(xx - x0, x1 - xx) / 12.0, 0, 1)
    arriba = np.clip(1 - (yy - top) / (alto * 0.7), 0, 1)
    k = 1 - 0.55 * np.maximum(lado, arriba)
    mm = np.asarray(m) > 0
    a[mm, :3] *= k[mm, None]
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img)
    # rosca del arco: dovelas de la piedra clara, y jambas
    d.arc((x0 - 5, top - 5, x1 + 5, top + 2 * r + 5), 180, 360, fill=CONTORNO)
    d.arc((x0 - 4, top - 4, x1 + 4, top + 2 * r + 4), 180, 360, fill=(96, 82, 72))
    d.arc((x0 - 2, top - 2, x1 + 2, top + 2 * r + 2), 180, 360, fill=(70, 58, 52))
    d.arc((x0, top, x1, top + 2 * r), 180, 360, fill=CONTORNO)
    import math
    for k in range(1, 8):
        ang = math.pi + math.pi * k / 8
        cx, cy = (x0 + x1) / 2, top + r
        d.line((cx + (r + 1) * math.cos(ang), cy + (r + 1) * math.sin(ang),
                cx + (r + 5) * math.cos(ang), cy + (r + 5) * math.sin(ang)), fill=CONTORNO)
    for xe in (x0, x1):
        d.line((xe, top + r, xe, h), fill=CONTORNO)
    d.line((x0 - 1, top + r, x0 - 1, h), fill=(96, 82, 72))
    return top, r


def balda(d, x0, x1, y, grueso=4):
    d.rectangle((x0, y, x1, y + grueso), fill=MADERA, outline=CONTORNO)
    d.line((x0 + 1, y + 1, x1 - 1, y + 1), fill=MADERA_LUZ)


def toneles(img, x0, x1, y_suelo, f=0.62, filas=2):
    """los toneles del juego (su mismo dibujo, de frente) apilados en estanteria dentro de una hornacina"""
    nombres = ["tonel_v2.png", "tonel_v2_b.png", "tonel_v2_c.png"]
    d = ImageDraw.Draw(img)
    y = y_suelo
    for fila in range(filas):
        n = max(1, (x1 - x0) // 64)
        ox = x0 + ((x1 - x0) - n * 64) // 2
        for k in range(n):
            p = pieza(nombres[(k + fila) % 2], f * (0.86 if fila else 1.0))
            img.paste(p, (ox + k * 64, y - 48), p)
        y -= 48
        balda(d, x0 - 2, x1 + 2, y - 4)
        y -= 4
    return y


def tinajas(d, x0, x1, y, alto=22):
    for k, x in enumerate(range(x0 + 10, x1 - 8, 20)):
        w = 7 + (k % 2)
        d.ellipse((x - w, y - alto, x + w, y), fill=(88, 60, 44), outline=CONTORNO)
        d.rectangle((x - 3, y - alto - 4, x + 3, y - alto + 1), fill=(88, 60, 44), outline=CONTORNO)
        d.line((x - w + 3, y - alto + 6, x - w + 3, y - 6), fill=(116, 82, 58))
        d.line((x - w + 1, y - alto // 2, x + w - 1, y - alto // 2), fill=(64, 42, 32))


def botellas(d, x0, x1, y):
    cols = [(40, 58, 44), (52, 40, 30), (36, 46, 58)]
    for k, x in enumerate(range(x0 + 3, x1 - 3, 6)):
        c = cols[k % 3]
        d.rectangle((x - 2, y - 11, x + 2, y), fill=c, outline=CONTORNO)
        d.rectangle((x - 1, y - 15, x + 1, y - 11), fill=c)
        d.point((x - 1, y - 9), fill=tuple(min(255, v + 40) for v in c))


def botellero(img, h):
    """botellero de madera a la izquierda: sus baldas son las repisas del juego (que dejan de flotar); pies hasta el
    suelo junto a cada extremo de repisa y celdas de botellas tumbadas entre balda y balda"""
    d = ImageDraw.Draw(img)
    rep = sorted(repisas(), key=lambda r: r[2])
    for x0, x1, y in rep:
        # bajo cada repisa, hasta la de debajo que la cubra o hasta el suelo
        abajo = [r for r in rep if r[2] > y and r[0] < x1 - 4 and r[1] > x0 + 4]
        fondo = min((r[2] for r in abajo), default=h)
        # solo dos o tres hiladas de botellas bajo cada balda: debajo, la pared a la vista entre los pies
        fondo = min(fondo, y + 4 + 29)
        OCUPADO.extend([[x0, y, x1, fondo, "botellero"], [x0, y, x0 + 6, h, "botellero"], [x1 - 6, y, x1, h, "botellero"]])
        # fondo del mueble: tablas oscuras
        d.rectangle((x0 + 2, y + 4, x1 - 3, fondo - 1), fill=(34, 23, 17))
        for xx in range(x0 + 6, x1 - 4, 8):
            d.line((xx, y + 5, xx, fondo - 1), fill=(28, 18, 14))
        # celdas en rombo con botellas tumbadas (culos de botella)
        for yy in range(y + 10, fondo - 6, 9):
            for xx in range(x0 + 7 + (yy // 9 % 2) * 4, x1 - 7, 8):
                d.ellipse((xx - 2, yy - 2, xx + 2, yy + 2), fill=(30, 44, 36), outline=(16, 12, 12))
                d.point((xx - 1, yy - 1), fill=(70, 96, 78))
        for yy in range(y + 6, fondo, 9):
            d.line((x0 + 3, yy, x1 - 4, yy), fill=(52, 34, 24))
        # pies: postes hasta el suelo en los extremos
        for px in (x0 + 1, x1 - 5):
            d.rectangle((px, y + 4, px + 3, h - 1), fill=MADERA, outline=CONTORNO)
            d.line((px + 1, y + 5, px + 1, h - 2), fill=MADERA_LUZ)


OCUPADO = []     # lo pintado sobre la pared lisa: ahi no va una vela (tools/artgen/velas_sitios.py)


def guarda_ocupado():
    import json as _j
    x0, y0 = sala()[:2]
    p = ROOT / "art" / "velas" / "ocupado"
    p.mkdir(parents=True, exist_ok=True)
    cajas = [[x0 + a / 16, y0 + b / 16, x0 + c / 16, y0 + e / 16, q] for a, b, c, e, q in OCUPADO]
    (p / "S1.json").write_text(_j.dumps(cajas), encoding="utf-8")


def hollin(img):
    """hollin sobre cada vela de pared de velas.json (el brazo y su placa son del juego)"""
    import json as _j
    p = ROOT / "assets" / "environment" / "escuela_hd" / "velas.json"
    if not p.exists():
        return img
    x0, y0, x1, y1 = sala()
    a = np.asarray(img, dtype=np.float32).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    for x, y, _l in _j.loads(p.read_text(encoding="utf-8"))["pared"]:
        if not (x0 <= x < x1 and y0 <= y < y1):
            continue
        cx, fy = u(x), v(y) - 6
        k = np.clip(1 - np.hypot((xx - cx) / 5.0, (yy - (fy - 9)) / 12.0), 0, 1) * (yy < fy)
        a[..., :3] *= (1 - 0.35 * k)[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def candil_pilar(d, cx, cy):
    """placa de hierro bajo cada vela del juego: la vela esta clavada en el pilar"""
    d.rectangle((cx - 3, cy + 4, cx + 2, cy + 9), fill=(40, 36, 38), outline=CONTORNO)


# ------------------------------------------------------------------------------------------------ propuestas
def jerarquia(img, f=0.95, gris=0.3, contraste=0.55):
    """fondo apagado y de poco contraste, en un tono medio: Halbert (oscuro) y los enemigos se leen como silueta
    delante y las repisas y el suelo, claros, por encima"""
    a = np.asarray(img, dtype=np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = a * (1 - gris) + g * gris
    m = a.mean((0, 1))
    a = (m + (a - m) * contraste) * f
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def p1():
    w, h = medidas()
    img = piedra(w, h, 0.62)
    cornisa(img)
    # izquierda: botellero con las repisas del juego como baldas
    botellero(img, h)
    pil = [u(x) for x in (286.5, 293.5, 300.5)]
    # hornacinas entre contrafuertes; la del altar, vacia y mas honda: que el altar destaque
    bahias = [(u(284.0) + 6, pil[0] - 18), (pil[0] + 18, pil[1] - 18), (pil[1] + 18, pil[2] - 18),
              (pil[2] + 18, w - 22)]
    altar = u(290.5)
    for x0, x1 in bahias:
        if x1 - x0 < 24:
            continue
        alto = min(160, (x1 - x0) // 2 + 96)
        top, r = hornacina(img, x0, x1, h, alto, 0.22 if x0 < altar < x1 else 0.3)
        d = ImageDraw.Draw(img)
        if x0 < altar < x1:
            continue
        reales = [t for t in nivel().get("piezas", []) if t[0] == "tonel" and x0 <= u(t[1] + 0.5) <= x1
                  and t[2] == sala()[3]]
        if reales:
            # el tonel del juego ya esta en esta hornacina: no se pinta otro detras; balda alta con botellas
            balda(d, x0 + 1, x1 - 1, h - 66)
            botellas(d, x0 + 2, x1 - 2, h - 70)
        elif x1 - x0 >= 64:
            y = toneles(img, x0 + 2, x1 - 2, h)
            if y - 30 > top + r * 0.6:
                tinajas(d, x0 + 4, x1 - 4, y)
        else:
            balda(d, x0 + 1, x1 - 1, h - 60)
            balda(d, x0 + 1, x1 - 1, h - 110)
            tinajas(d, x0, x1, h - 1)
            botellas(d, x0 + 2, x1 - 2, h - 64)
            botellas(d, x0 + 2, x1 - 2, h - 114)
    for x in pil:
        contrafuerte(img, x, h)
    medio_pilar(img, +1, h, bottom=v(122))
    medio_pilar(img, -1, h, bottom=h)
    # el hollin de cada vela lo pone el juego (Room._pon_vela): las velas se mueven a mano en el editor
    img = jerarquia(img)
    return sombra_contacto(img)


def arco_rebajado(d, x0, x1, imposta, flecha, fill=255):
    """arco rebajado (segmento de circulo) entre x0 y x1 que nace a la altura imposta y sube flecha px"""
    c = (x1 - x0) / 2
    R = (c * c + flecha * flecha) / (2 * flecha)
    cx, cy = (x0 + x1) / 2, imposta - flecha + R
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=fill)
    d.rectangle((x0, imposta, x1, 10_000), fill=fill)


def arqueria(img, pilares, imposta, flecha_f, h, f_pilar, f_hueco_mask_out, ancho):
    """devuelve la mascara de los huecos entre pilares (arcos rebajados) y pinta pilares e impostas"""
    W, H = img.size
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for a, b in zip(pilares, pilares[1:]):
        x0, x1 = a + ancho // 2, b - ancho // 2
        if x1 - x0 < 12:
            continue
        arco_rebajado(d, x0, x1, imposta, max(6, (x1 - x0) * flecha_f))
    return m


def plano_fondo(w, h):
    """tercer plano: casi negro, con una luz fria que baja de arriba a la izquierda"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.zeros((h, w, 3), np.float32) + np.array([14, 13, 18])
    haz = np.clip(1 - np.abs((xx - w * 0.62) - (yy - h * 0.1) * 0.35) / 60.0, 0, 1) * np.clip(1 - yy / h, 0.25, 1)
    base += haz[..., None] * np.array([34, 44, 62])
    # la luz fria que baja se queda en el suelo del fondo: contraluz para las siluetas que pasan delante
    base += (np.clip((yy - h * 0.55) / (h * 0.45), 0, 1) ** 1.5)[..., None] * np.array([22, 28, 40])
    return Image.fromarray(base.clip(0, 255).astype(np.uint8))


def p2():
    w, h = medidas()
    # plano 3
    fondo = plano_fondo(w, h)
    # plano 2: arqueria pequena y oscura, piedra fria
    p2_ = piedra(w, h, 0.42, 0.45, 0.8, (24, 0))
    pil2 = list(range(-20, w + 60, 46))
    m2 = arqueria(p2_, pil2, round(h * 0.42), 0.22, h, 0.3, None, 14)
    plano2 = Image.composite(fondo, p2_, m2)
    d2 = ImageDraw.Draw(plano2)
    for x in pil2:
        d2.line((x - 7, 0, x - 7, h), fill=(14, 12, 16))
        d2.line((x + 7, 0, x + 7, h), fill=(14, 12, 16))
        d2.rectangle((x - 9, round(h * 0.42) - 4, x + 9, round(h * 0.42)), fill=(30, 28, 34), outline=(14, 12, 16))
    d2.line((0, round(h * 0.42) - 70, w, round(h * 0.42) - 70), fill=(14, 12, 16))
    # plano 1: arqueria del juego
    img = piedra(w, h, 0.62)
    pil = [0, u(271.5), u(280.0), u(286.5), u(293.5), u(300.5), w]
    ancho = 28
    imposta = 110
    m1 = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m1)
    ciego = (u(271.5), u(280.0))           # tramo de las velas altas y las repisas: arco ciego (pared)
    for a, b in zip(pil, pil[1:]):
        x0, x1 = a + (ancho // 2 if 0 < a < w else 14), b - (ancho // 2 if 0 < b < w else 14)
        if (a, b) == ciego:
            continue
        arco_rebajado(d, x0, x1, imposta, max(8, (x1 - x0) * 0.2))
    img = Image.composite(plano2, img, m1)
    # sombra de los pilares y del arco sobre el segundo plano
    sm = m1.filter(ImageFilter.MinFilter(9))
    img = oscurece(img, Image.fromarray(((np.asarray(m1) > 0) & (np.asarray(sm) == 0)).astype(np.uint8) * 255), 0.55)
    d = ImageDraw.Draw(img)
    # roscas de los arcos (dovelas) y el ciego
    for a, b in zip(pil, pil[1:]):
        x0, x1 = a + (ancho // 2 if 0 < a < w else 14), b - (ancho // 2 if 0 < b < w else 14)
        fl = max(8, (x1 - x0) * 0.2)
        c = (x1 - x0) / 2
        R = (c * c + fl * fl) / (2 * fl)
        cx, cy = (x0 + x1) / 2, imposta - fl + R
        import math
        a0 = math.degrees(math.atan2(imposta - cy, x0 - cx)) % 360
        a1 = math.degrees(math.atan2(imposta - cy, x1 - cx)) % 360
        for k, col in ((0, CONTORNO), (2, (70, 58, 52)), (4, (96, 82, 72)), (6, CONTORNO)):
            d.arc((cx - R - k, cy - R - k, cx + R + k, cy + R + k), a0, a1, fill=col)
        n = max(5, int((x1 - x0) / 14))
        for i in range(1, n):
            ang = math.radians(a0 + (a1 - a0) * i / n)
            d.line((cx + (R + 1) * math.cos(ang), cy + (R + 1) * math.sin(ang),
                    cx + (R + 6) * math.cos(ang), cy + (R + 6) * math.sin(ang)), fill=CONTORNO)
        if (a, b) == ciego:
            # arco ciego: la pared del fondo dentro, algo mas oscura
            mc = mascara(w, h, lambda dd: arco_rebajado(dd, x0, x1, imposta, fl))
            img = oscurece(img, mc, 0.78)
            d = ImageDraw.Draw(img)
    # pilares del primer plano: arrancan del suelo (zocalo) y suben a la cornisa; medio pilar en cada lateral
    for x in pil[1:-1]:
        contrafuerte(img, x, h, ancho=ancho, f=0.78)
        d = ImageDraw.Draw(img)
        d.rectangle((x - ancho // 2 - 3, imposta - 6, x + ancho // 2 + 2, imposta), fill=(80, 68, 62), outline=CONTORNO)
        d.line((x - ancho // 2 - 2, imposta - 5, x + ancho // 2 + 1, imposta - 5), fill=(112, 96, 86))
    medio_pilar(img, -1, h, ancho=14, f=0.78)
    medio_pilar(img, +1, h, bottom=v(122), ancho=14, f=0.78)
    d = ImageDraw.Draw(img)
    for xe in (13, w - 14):
        d.rectangle((xe - 3 if xe > 20 else 0, imposta - 6, xe + 3 if xe < 20 else w, imposta), fill=(80, 68, 62),
                    outline=CONTORNO)
    # nervios que nacen de la cornisa sobre cada pilar
    cornisa(img)
    d = ImageDraw.Draw(img)
    for x in pil[1:-1]:
        d.polygon([(x - 8, 8), (x + 7, 8), (x + 4, 20), (x - 5, 20)], fill=(58, 48, 44), outline=CONTORNO)
    # menulas de piedra bajo las repisas que cruzan un pilar; jabalcon de madera a las otras
    for x0, x1, y in repisas():
        sobre = [x for x in pil[1:-1] if x0 - ancho // 2 < x < x1 + ancho // 2]
        for x in sobre:
            d.polygon([(x - 9, y + 4), (x + 8, y + 4), (x + 8, y + 8), (x + 3, y + 16), (x - 4, y + 16), (x - 9, y + 8)],
                      fill=(74, 62, 56), outline=CONTORNO)
            d.line((x - 8, y + 5, x + 7, y + 5), fill=(100, 86, 76))
        if not sobre:
            for x in (x0 + 6, x1 - 8):
                d.polygon([(x, y + 4), (x + 3, y + 4), (x + 3, y + 18), (x, y + 18)], fill=MADERA, outline=CONTORNO)
    for vx, vy in VELAS:
        candil_pilar(d, u(vx), v(vy))
    img = jerarquia(img)
    return sombra_contacto(img)


# ------------------------------------------------------------------------------------------------ P3 (FLUX)
PROMPT = ("Photograph of the flat back wall of a medieval wine cellar in a gothic castle that houses an old school of "
          "sorcery, at night, shot straight-on from far away with a long telephoto lens so that there is no visible "
          "perspective: the wall is parallel to the image and fills it edge to edge, no floor, no ceiling, no side "
          "walls, no vanishing point, every horizontal line level and every vertical line plumb, like an "
          "orthographic front elevation. Rough dark brown rubble masonry of small stones with real texture. Low "
          "round-arched niches at the bottom with oak wine barrels seen from the front on wooden racks, clay jars and "
          "dusty bottles, stone buttresses between the niches, a tall wooden wine rack with bottles on the left, a "
          "plain dark empty niche in the middle. Photorealistic, real aged materials, soot, grime, cobwebs, low-key "
          "moody lighting, dim warm candlelight, muted colours, low contrast. Empty, no people, no text, no frame, no "
          "lamps.")


def gen(seeds, seed0, denoise):
    from sprite_gen import queue_and_wait, upload_image
    import fondo_frontal as ff
    OUT.mkdir(parents=True, exist_ok=True)
    w, h = medidas()
    base = p1()
    base.save(OUT / "s1_maqueta.png")
    big = base.resize((w * 3, h * 3), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    src = OUT / "s1_maqueta_x3.png"
    big.save(src)
    W, H = big.width // 16 * 16, big.height // 16 * 16
    nombre = upload_image(fh.SERVER, src)
    for s in range(seed0, seed0 + seeds):
        p = OUT / f"s1_p3_{s}.png"
        if p.exists():
            continue
        out, t = queue_and_wait(fh.SERVER, ff.graph_img2img(PROMPT, nombre, s, W, H, denoise), timeout=1800)
        p.write_bytes(fh.fetch(out, "18"))
        print(f"{p.name} {t:.0f}s", flush=True)


def p3(semilla):
    w, h = medidas()
    im = Image.open(OUT / f"s1_p3_{semilla}.png").convert("RGB").resize((w * 4, h * 4), Image.LANCZOS)
    ref = np.asarray(p1().resize(im.size, Image.NEAREST), dtype=np.float32)
    a = np.asarray(im, dtype=np.float32)
    a = (a - a.mean((0, 1))) / (a.std((0, 1)) + 1) * ref.std((0, 1)) + ref.mean((0, 1))
    img = fh.pixela(Image.fromarray(a.clip(0, 255).astype(np.uint8)), w)
    # lo que tiene que casar con el juego, a pixel encima: medios pilares, cornisa, velas, repisas sujetas
    img = img.convert("RGB")
    cornisa(img)
    botellero(img, h)
    medio_pilar(img, +1, h, bottom=v(122))
    medio_pilar(img, -1, h, bottom=h)
    d = ImageDraw.Draw(img)
    for vx, vy in VELAS:
        candil_pilar(d, u(vx), v(vy))
    return sombra_contacto(jerarquia(img, 0.92, 0.1))


def guarda(img, n):
    p = GAME / f"s1_{n}.webp"
    img.save(p, lossless=True, method=6)
    print(p.relative_to(ROOT), img.size)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=["p1", "p2", "p3", "todas", "gen"])
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--seed0", type=int, default=500)
    ap.add_argument("--denoise", type=float, default=0.55)
    ap.add_argument("--v1", type=int, default=500)
    a = ap.parse_args()
    if a.orden in ("p1", "todas"):
        OCUPADO.clear()
        guarda(p1(), "p1")
        guarda_ocupado()
    if a.orden in ("p2", "todas"):
        guarda(p2(), "p2")
    if a.orden == "gen":
        gen(a.seeds, a.seed0, a.denoise)
    if a.orden == "p3":
        guarda(p3(a.v1), "p3")


if __name__ == "__main__":
    main()
