"""Fondos frontales (alzado, sin punto de fuga) para las salas de la escuela: prueba en K1 y en el gran salon.

El fondo de una sala es la pared del fondo vista de frente, paralela a la pantalla, que llega hasta el suelo del juego
con su zocalo; sin suelo pintado, sin paredes laterales ni techo en fuga. Tres versiones:

  V1  imagen de FLUX.2 [klein] hecha sobre una maqueta plana de bloques (img2img), con la paleta y el filtro aprobado
  V2  pared de los propios sillares del juego (castillo_px/muros.png), oscurecidos y algo mas frios, y encima los
      elementos de V1 recortados con las mascaras de la maqueta
  V3  V2 con arcos abiertos a otra sala, mas oscura, que va en una capa aparte con parallax

  python tools/artgen/fondo_frontal.py maqueta k1        maqueta en art/fondos_escuela/frontal/
  python tools/artgen/fondo_frontal.py gen k1 [--seeds 4] [--seed0 300] [--denoise 0.62]
  python tools/artgen/fondo_frontal.py game k1 [--v1 seed]
        V1, V2 y V3 a assets/environment/escuela_hd/<sala>_v1|v2|v3[_fondo].webp; no toca los fondos aprobados

Modelo: el mismo montaje de ComfyUI que tools/artgen/fondos_hd.py (127.0.0.1:8000); de alli se toma el filtro.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "artgen"))
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
import fondos_hd as fh  # noqa: E402  filtro aprobado (pixela) y grafo de FLUX

OUT = fh.OUT / "frontal"
GAME = fh.GAME
MUROS = ROOT / "assets" / "environment" / "castillo_px" / "muros.png"
NIVEL = ROOT / "data" / "levels" / "escuela_fase1.json"
MATERIAL = {"sillar": 0, "mamposteria": 1, "ladrillo": 2}
ESCALA_GEN = 3          # la maqueta se genera a 3 veces el pixel nativo

PROMPT = ("Photograph of the flat back wall of {lugar}, in a medieval gothic castle that houses an old school of "
          "sorcery, at night, shot straight-on from far away with a long telephoto lens so that there is no visible "
          "perspective: the wall is parallel to the image and fills it edge to edge, no floor, no ceiling, no side "
          "walls, every horizontal line level and every vertical line plumb, like an orthographic front elevation. "
          "Worn dark brown ashlar stone blocks of even size with real texture, a low stone plinth along the bottom "
          "edge. {cosas} Photorealistic, real aged materials, soot, grime, fine surface detail, low-key moody "
          "lighting, dim warm firelight, faint cold moonlight, muted colours, low contrast. Empty, no people, no text, "
          "no frame.")

# sala: medidas, material y elementos de la pared. Coordenadas en pixel nativo (16 por casilla) desde la esquina
# superior izquierda de la sala; y = alto de la sala es el suelo del juego.
SALAS = {
    "g3_g4": {"sala": "G3-G4 Gran salón"},
    "k1": {
        "sala": "K1 Comedor de servicio",
        "lugar": "a servants' dining room",
        "cosas": ("In the middle a large stone fireplace with a wide hood rising to the top, a heavy stone mantel and a "
                  "small low fire; to the left a dark oak dresser cabinet against the wall with a plate rack of pewter "
                  "plates above it; a tall narrow arched window with moonlight on the far left; shelves with copper "
                  "pots, jugs and hanging herbs on the right; a row of dark timber beam ends along the top."),
    },
}


def nivel():
    return json.loads(NIVEL.read_text(encoding="utf-8"))


def medidas(n):
    x0, y0, x1, y1 = nivel()["salas"][SALAS[n]["sala"]]
    return (x1 - x0) * 16, (y1 - y0) * 16


def repisas_de(n):
    """Repisas de madera de la sala (tambien las de las zonas secretas, que estan a la vista), en pixel nativo de la
    sala: (x0, x1, y de su cara de arriba)."""
    d = nivel()
    x0, y0, x1, y1 = d["salas"][SALAS[n]["sala"]]
    todas = list(d["repisas"]) + [r for z in d["zonas_secretas"] for r in z.get("repisas", [])]
    return [((r[0] - x0) * 16, (r[2] - x0) * 16, (r[1] - y0) * 16) for r in todas
            if x0 <= r[0] < x1 and y0 <= r[1] < y1]


def sillares(material, w, h, oscuro=0.55, frio=0.06):
    """Muro de los sillares del juego a pixel nativo, oscurecido y enfriado (mas lejos que los muros solidos)."""
    m = Image.open(MUROS).convert("RGB")
    k = MATERIAL[material]
    pano = m.crop((k * 512, 0, k * 512 + 512, 512)).resize((128, 128), Image.NEAREST)
    a = np.asarray(pano, dtype=np.float32)
    a = a * oscuro
    gris = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.25) + gris * 0.25                      # menos saturado
    a = a + np.array([-6, -2, 8]) * frio * 10             # algo mas frio
    pano = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    out = Image.new("RGB", (w, h))
    for y in range(0, h, 128):
        for x in range(0, w, 128):
            out.paste(pano, (x, y))
    return out


# ---------------------------------------------------------------- maqueta de K1
def _rect(d, box, fill, outline=None):
    d.rectangle(box, fill=fill, outline=outline)


def maqueta_k1():
    """Maqueta plana de bloques y mascaras de cada elemento (para recortarlos de V1 en V2)."""
    w, h = medidas("k1")
    rep = repisas_de("k1")
    base = sillares("sillar", w, h)
    d = ImageDraw.Draw(base)
    masks = {}

    def mask(nombre):
        m = Image.new("L", (w, h), 0)
        masks[nombre] = m
        return ImageDraw.Draw(m)

    # zocalo y vigas
    _rect(d, (0, h - 12, w, h), (52, 40, 40))
    d.line((0, h - 12, w, h - 12), fill=(80, 64, 58))
    for x in range(8, w, 48):
        _rect(d, (x, 0, x + 14, 9), (40, 28, 22), (22, 15, 13))
    _rect(d, (0, 0, w, 3), (30, 21, 18))
    # chimenea bajo la repisa alta (su repisa es la de madera del juego)
    alta = min(rep, key=lambda r: r[2])
    cx = (alta[0] + alta[1]) // 2
    md = mask("chimenea")
    top = alta[2] + 10
    campana = [(cx - 62, top), (cx + 62, top), (cx + 36, 12), (cx - 36, 12)]
    for dd, f in ((d, (86, 76, 72)), (md, 255)):
        dd.polygon(campana, fill=f)
        dd.rectangle((cx - 70, top, cx + 70, top + 10), fill=f)            # dintel
        dd.rectangle((cx - 62, top + 10, cx - 48, h - 12), fill=f)         # jambas
        dd.rectangle((cx + 48, top + 10, cx + 62, h - 12), fill=f)
        dd.rectangle((cx - 48, top + 10, cx + 48, h - 12), fill=f if dd is md else (14, 10, 10))
    d.polygon(campana, outline=(58, 50, 48))
    for y in range(22, top, 10):                                            # hiladas de la campana
        a = 36 + (62 - 36) * (y - 12) / (top - 12)
        d.line((cx - a + 2, y, cx + a - 2, y), fill=(70, 62, 60))
    d.polygon([(cx - 30, h - 13), (cx + 30, h - 13), (cx + 14, h - 30), (cx, h - 40), (cx - 16, h - 28)],
              fill=(190, 92, 34))
    _rect(d, (cx - 34, h - 15, cx + 34, h - 12), (40, 30, 26))
    # aparador bajo la repisa baja, con escurreplatos encima
    baja = max(rep, key=lambda r: r[2])
    ma = mask("aparador")
    mr = mask("escurreplatos")
    for dd, f in ((d, (58, 38, 26)), (ma, 255)):
        dd.rectangle((baja[0] + 4, baja[2] + 6, baja[1] - 4, h - 12), fill=f)
    d.rectangle((baja[0] + 8, baja[2] - 58, baja[1] - 8, baja[2] - 4), fill=(44, 30, 22))
    mr.rectangle((baja[0] + 4, baja[2] - 62, baja[1] - 4, baja[2] + 4), fill=255)
    for i in range(3):
        x = baja[0] + 10 + i * (baja[1] - baja[0] - 20) // 3
        d.rectangle((x, baja[2] + 12, x + (baja[1] - baja[0] - 20) // 3 - 6, h - 18), outline=(36, 22, 16))
    for fila in range(3):
        y = baja[2] - 54 + fila * 17
        d.line((baja[0] + 8, y + 15, baja[1] - 8, y + 15), fill=(70, 46, 30), width=2)
        for x in range(baja[0] + 14, baja[1] - 12, 14):
            d.ellipse((x - 6, y + 1, x + 6, y + 14), fill=(120, 118, 116), outline=(70, 70, 72))
    # ventana alta a la izquierda
    mv = mask("ventana")
    vx = baja[0] // 2
    for dd, f in ((d, (34, 44, 68)), (mv, 255)):
        dd.rectangle((vx - 12, 70, vx + 12, 140), fill=f)
        dd.pieslice((vx - 12, 58, vx + 12, 82), 180, 360, fill=f)
    d.line((vx, 60, vx, 140), fill=(20, 18, 20))
    d.rectangle((vx - 16, 140, vx + 16, 145), fill=(80, 70, 66))
    mv.rectangle((vx - 24, 46, vx + 24, 152), fill=255)       # con su marco de piedra, donde lo ponga el modelo
    # estantes de cobre a la derecha
    me = mask("estantes")
    ex0, ex1 = alta[1] + 20, w - 24
    for k, y in enumerate((84, 124)):
        for dd, f in ((d, (64, 42, 28)), (me, 255)):
            dd.rectangle((ex0, y, ex1, y + 4), fill=f)
            if dd is me:
                dd.rectangle((ex0, y - 30, ex1, y), fill=f)
        for x in range(ex0 + 8, ex1 - 8, 18):
            if (x // 18 + k) % 2:
                d.ellipse((x - 6, y - 14, x + 6, y), fill=(150, 80, 44))          # cazo de cobre
            else:
                d.rectangle((x - 4, y - 20, x + 4, y), fill=(110, 90, 70))        # jarra
    for x in range(ex0 + 12, ex1 - 6, 26):                                        # hierbas colgadas
        d.polygon([(x - 4, 130), (x + 4, 130), (x + 2, 156), (x - 2, 156)], fill=(70, 78, 44))
    return base, masks


MAQUETAS = {"k1": maqueta_k1}


# ---------------------------------------------------------------- FLUX
def graph_img2img(prompt, imagen, seed, w, h, denoise, steps=32, cfg=4.0):
    g = fh.graph(prompt, seed, w, h, steps, cfg)
    g["20"] = {"class_type": "LoadImage", "inputs": {"image": imagen}}
    g["21"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["20", 0], "vae": ["3", 0]}}
    g["22"] = {"class_type": "SplitSigmasDenoise", "inputs": {"sigmas": ["14", 0], "denoise": denoise}}
    g["16"]["inputs"]["latent_image"] = ["21", 0]
    g["16"]["inputs"]["sigmas"] = ["22", 1]
    g["18"]["inputs"]["filename_prefix"] = "fondos_hd/frontal"
    return g


def maqueta(n):
    OUT.mkdir(parents=True, exist_ok=True)
    base, masks = MAQUETAS[n]()
    base.save(OUT / f"{n}_maqueta.png")
    for k, m in masks.items():
        m.save(OUT / f"{n}_mascara_{k}.png")
    big = base.resize((base.width * ESCALA_GEN, base.height * ESCALA_GEN), Image.BICUBIC)
    big = big.filter(ImageFilter.GaussianBlur(1.2))
    big.save(OUT / f"{n}_maqueta_x{ESCALA_GEN}.png")
    print("maqueta", n, base.size)


def gen(n, seeds, seed0, denoise):
    from sprite_gen import queue_and_wait, upload_image
    maqueta(n)
    src = OUT / f"{n}_maqueta_x{ESCALA_GEN}.png"
    w, h = Image.open(src).size
    w, h = w // 16 * 16, h // 16 * 16
    nombre = upload_image(fh.SERVER, src)
    prompt = PROMPT.format(lugar=SALAS[n]["lugar"], cosas=SALAS[n]["cosas"])
    for s in range(seed0, seed0 + seeds):
        p = OUT / f"{n}_v1_{s}.png"
        if p.exists():
            print("ya existe", p.name)
            continue
        out, t = queue_and_wait(fh.SERVER, graph_img2img(prompt, nombre, s, w, h, denoise), timeout=1800)
        p.write_bytes(fh.fetch(out, "18"))
        print(f"{p.name} {t:.0f}s", flush=True)


# ---------------------------------------------------------------- al juego
def a_juego(im, w, h, ref):
    """V1 a la sala: a su tamano, con los tonos (media y contraste por canal) de la pared de sillares y el filtro."""
    im = im.convert("RGB").resize((w * 4, h * 4), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32)
    r = np.asarray(ref.resize(im.size), dtype=np.float32)
    a = (a - a.mean((0, 1))) / (a.std((0, 1)) + 1) * r.std((0, 1)) * 1.1 + r.mean((0, 1))
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return fh.pixela(im, w)


def con_filtro(im):
    """La pared de sillares (ya a pixel nativo) con los colores y la trama del filtro aprobado."""
    return fh.pixela(im.resize((im.width * 2, im.height * 2), Image.NEAREST), im.width)


def pared_k1(w, h, oscuro=0.55):
    base = sillares("sillar", w, h, oscuro)
    d = ImageDraw.Draw(base)
    _rect(d, (0, h - 12, w, h), (52, 40, 40))
    d.line((0, h - 12, w, h - 12), fill=(80, 64, 58))
    for x in range(0, w, 32):                       # losas del zocalo
        d.line((x, h - 11, x, h), fill=(38, 28, 28))
    for x in range(8, w, 48):
        _rect(d, (x, 0, x + 14, 9), (40, 28, 22), (22, 15, 13))
    _rect(d, (0, 0, w, 3), (30, 21, 18))
    return base


def mensulas(d, rep, h):
    """Menulas de piedra bajo los extremos de cada repisa de madera: la repisa se apoya en la pared."""
    for x0, x1, y in rep:
        for x in (x0 + 6, x1 - 18):
            d.polygon([(x, y + 5), (x + 12, y + 5), (x + 12, y + 9), (x + 8, y + 17), (x + 4, y + 17), (x, y + 9)],
                      fill=(92, 80, 74), outline=(34, 26, 24))
            d.line((x + 1, y + 6, x + 11, y + 6), fill=(122, 108, 98))


def estantes_k1(d, w, h):
    """Estantes de cobre de la derecha, dibujados a pixel (los del modelo salian como manchas)."""
    rep = repisas_de("k1")
    alta = min(rep, key=lambda r: r[2])
    ex0, ex1 = alta[1] + 20, w - 24
    for k, y in enumerate((84, 124)):
        for x in range(ex0 + 8, ex1 - 8, 18):
            if (x // 18 + k) % 2:                                  # cazo de cobre con mango
                d.ellipse((x - 6, y - 12, x + 6, y), fill=(104, 58, 38), outline=(26, 16, 14))
                d.line((x - 3, y - 9, x + 1, y - 10), fill=(150, 92, 56))
            else:                                                  # jarra de barro
                d.rectangle((x - 4, y - 16, x + 4, y), fill=(84, 66, 54), outline=(26, 18, 16))
                d.rectangle((x - 2, y - 19, x + 2, y - 16), fill=(84, 66, 54), outline=(26, 18, 16))
                d.line((x - 2, y - 14, x - 2, y - 3), fill=(110, 90, 72))
        d.rectangle((ex0, y, ex1, y + 4), fill=(62, 42, 28), outline=(22, 15, 12))
        d.line((ex0 + 1, y + 1, ex1 - 1, y + 1), fill=(92, 64, 42))
        for x in (ex0 + 6, ex1 - 10):                              # escuadras de hierro
            d.line((x, y + 5, x, y + 12), fill=(30, 26, 28))
            d.line((x, y + 12, x + 5, y + 5), fill=(30, 26, 28))
    for x in range(ex0 + 12, ex1 - 6, 26):                         # hierbas colgadas
        d.line((x, 129, x, 134), fill=(40, 30, 24))
        d.polygon([(x - 4, 134), (x + 4, 134), (x + 2, 152), (x - 2, 152)], fill=(58, 64, 40), outline=(24, 26, 18))


def arcos_k1(w, h):
    """Huecos de V3: arcos abiertos sobre un antepecho, donde no hay nada colgado."""
    return [(14, 96), (246, 308)]


def fondo_k1(w, h):
    """Sala de detras de los arcos de V3: mas oscura y fria, con pilares y velas en hornacinas; va con parallax."""
    ancho = math.ceil(w * fh.MARGEN)
    base = sillares("sillar", ancho, h, 0.32, 0.14)
    d = ImageDraw.Draw(base)
    for x in range(20, ancho, 70):
        _rect(d, (x, 0, x + 16, h), (34, 29, 34), (16, 13, 16))
        _rect(d, (x - 2, 36, x + 18, 42), (42, 36, 40), (16, 13, 16))
        hx = x + 40
        d.rectangle((hx - 6, 112, hx + 6, 136), fill=(20, 16, 20))                 # hornacina
        d.pieslice((hx - 6, 106, hx + 6, 118), 180, 360, fill=(20, 16, 20))
        d.rectangle((hx - 1, 126, hx + 1, 134), fill=(170, 160, 140))             # vela
        d.point((hx, 124), fill=(230, 170, 90))
        d.point((hx, 123), fill=(250, 220, 150))
    return base


MACIZOS = {"chimenea", "aparador"}        # se recortan enteros; del resto, solo lo que no es pared
UMBRAL = {"estantes": 18, "escurreplatos": 22}


def mascara_elementos(v1, masks, umbral=30):
    """Lo que se recorta de V1: los elementos macizos enteros y, dentro de la mascara de los demas (agrandada), los
    pixeles que no son pared. La pared de V1 se estima con la mediana de lo que queda fuera de todas las mascaras."""
    a = np.asarray(v1.convert("RGB"), dtype=np.float32)
    todas = np.zeros(a.shape[:2], bool)
    for k in masks.values():
        todas |= np.asarray(k.filter(ImageFilter.MaxFilter(9))) > 0
    pared = np.median(a[~todas], axis=0)
    dist = np.abs(a - pared).sum(axis=2)
    suelto = np.zeros(a.shape[:2], bool)
    for n, k in masks.items():
        if n not in MACIZOS:
            suelto |= (np.asarray(k.filter(ImageFilter.MaxFilter(9))) > 0) & (dist > UMBRAL.get(n, umbral))
    im = Image.fromarray((suelto * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MedianFilter(3))
    m = np.asarray(im) > 0
    for n in MACIZOS & set(masks):
        m |= np.asarray(masks[n].filter(ImageFilter.MaxFilter(5))) > 0
    return Image.fromarray((m * 255).astype(np.uint8))


def piedra_del_juego(v1, mask):
    """La piedra lisa del modelo (campana y jambas) con las juntas de los sillares del juego encima; el fuego no."""
    a = np.asarray(v1.convert("RGB"), dtype=np.float32)
    t = np.asarray(sillares("sillar", v1.width, v1.height, 1.0, 0).convert("L"), dtype=np.float32)
    t = (t / t.mean()) ** 0.7
    fuego = (a[..., 0] > 120) & (a[..., 0] > a[..., 2] * 1.6)
    zona = (np.asarray(mask) > 0) & ~fuego & (a.mean(axis=2) > 38)       # no la boca del hogar
    a[zona] = a[zona] * t[zona, None] * 1.12
    m = np.asarray(mask) > 0
    borde = m & ~(np.asarray(mask.filter(ImageFilter.MinFilter(3))) > 0)
    a[borde] = (18, 13, 13)                                               # contorno, como las piezas
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def game(n, semilla):
    w, h = medidas(n)
    rep = repisas_de(n)
    _, masks = MAQUETAS[n]()
    ref = sillares("sillar", w, h)
    v1 = a_juego(Image.open(OUT / f"{n}_v1_{semilla}.png"), w, h, ref)
    v1.save(GAME / f"{n}_v1.webp", lossless=True, method=6)
    # V2: pared del juego y, encima, lo que hay en V1 dentro de cada mascara (algo agrandada)
    pared = pared_k1(w, h)
    sueltas = [r for r in rep if r != max(rep, key=lambda r: r[2])]     # la baja descansa en el aparador
    pared = con_filtro(pared)
    masks = {k: v for k, v in masks.items() if k != "estantes"}
    m = mascara_elementos(v1, masks)
    v2 = pared.copy()
    v2.paste(piedra_del_juego(v1, masks["chimenea"]), (0, 0), m)
    mensulas(ImageDraw.Draw(v2), sueltas, h)
    estantes_k1(ImageDraw.Draw(v2), w, h)
    v2.save(GAME / f"{n}_v2.webp", lossless=True, method=6)
    # V3: V2 con arcos abiertos (transparentes) y la sala de detras aparte
    v3 = v2.convert("RGBA")
    d = ImageDraw.Draw(v3)
    hueco = Image.new("L", (w, h), 0)
    dh = ImageDraw.Draw(hueco)
    for x0, x1 in arcos_k1(w, h):
        r = (x1 - x0) // 2
        top, alfeizar = 40, h - 60
        for dd, f in ((d, (78, 68, 64, 255)), (dh, 0)):
            pass
        d.rectangle((x0 - 6, top + r - 6, x1 + 6, alfeizar + 8), fill=(70, 60, 58, 255))      # jambas
        d.pieslice((x0 - 6, top - 6, x1 + 6, top + 2 * r + 6), 180, 360, fill=(70, 60, 58, 255))
        dh.rectangle((x0, top + r, x1, alfeizar), fill=255)
        dh.pieslice((x0, top, x1, top + 2 * r), 180, 360, fill=255)
        d.rectangle((x0 - 10, alfeizar, x1 + 10, alfeizar + 7), fill=(96, 84, 78, 255))       # antepecho
        d.line((x0 - 10, alfeizar, x1 + 10, alfeizar), fill=(128, 112, 102, 255))
        for k in range(top, top + r, 5):                                                    # dovelas
            pass
    a = np.asarray(v3).copy()
    a[..., 3] = np.where(np.asarray(hueco) > 0, 0, 255)
    v3 = Image.fromarray(a)
    v3c = con_filtro(v3.convert("RGB"))
    v3c.putalpha(v3.getchannel("A"))
    v3c.save(GAME / f"{n}_v3.webp", lossless=True, method=6)
    con_filtro(fondo_k1(w, h)).save(GAME / f"{n}_v3_fondo.webp", lossless=True, method=6)
    print("V1, V2 y V3 de", n, "en", GAME.relative_to(ROOT))


# ---------------------------------------------------------------- gran salon (G3-G4), mismo metodo que V2 de K1
PIEZAS = ROOT / "assets" / "props" / "escuela"
CONTORNO = (18, 13, 15)


def _pieza(nombre):
    im = Image.open(PIEZAS / nombre).convert("RGBA")
    return im.resize((im.width // 4, im.height // 4), Image.NEAREST)


def _oscurece(im, f, tinte=(1.0, 1.0, 1.0)):
    a = np.asarray(im, dtype=np.float32).copy()
    a[..., :3] *= np.array(tinte) * f
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def piedra_gris(w, h, f=0.8, desde=0):
    """Sillares del juego algo mas grises y claros que la pared: pilastras, campana de la chimenea."""
    a = np.asarray(sillares("sillar", w + desde, h, f, 0), dtype=np.float32)[:, desde:]
    g = a.mean(axis=2, keepdims=True)
    return Image.fromarray((a * 0.55 + g * 0.45).clip(0, 255).astype(np.uint8))


def pilastra(img, x, w, h, ancho=28):
    """Pilastra de sillares mas claros, con basa y capitel, de arriba abajo."""
    piedra = piedra_gris(ancho, h, 0.85, desde=x % 64)
    img.paste(piedra, (x - ancho // 2, 0))
    d = ImageDraw.Draw(img)
    x0, x1 = x - ancho // 2, x + ancho // 2 - 1
    d.line((x0, 0, x0, h), fill=CONTORNO)
    d.line((x1, 0, x1, h), fill=CONTORNO)
    d.line((x0 + 1, 0, x0 + 1, h), fill=(110, 94, 86))
    d.rectangle((x0 - 4, h - 28, x1 + 4, h - 12), fill=(84, 72, 68), outline=CONTORNO)      # basa
    d.line((x0 - 3, h - 27, x1 + 3, h - 27), fill=(118, 102, 92))
    d.rectangle((x0 - 5, 22, x1 + 5, 32), fill=(84, 72, 68), outline=CONTORNO)              # capitel
    d.rectangle((x0 - 2, 32, x1 + 2, 36), fill=(70, 60, 58), outline=CONTORNO)
    d.line((x0 - 4, 23, x1 + 4, 23), fill=(118, 102, 92))


VIDRIO = [(54, 66, 92), (50, 74, 80), (88, 76, 54), (80, 50, 50), (60, 58, 86), (66, 80, 70)]


def vidriera(img, cx, top, sill, ancho=80, semilla=0):
    """Ventanal gotico de dos lancetas y rosa: panos grandes de color apagado, plomo legible, luna suave."""
    d = ImageDraw.Draw(img)
    r = ancho // 2
    # marco de piedra
    d.rectangle((cx - r - 6, top + r, cx + r + 6, sill + 6), fill=(80, 68, 64), outline=CONTORNO)
    d.pieslice((cx - r - 6, top - 6, cx + r + 6, top + 2 * r + 6), 180, 360, fill=(80, 68, 64), outline=CONTORNO)
    d.rectangle((cx - r, top + r, cx + r, sill), fill=(26, 24, 34))
    d.pieslice((cx - r, top, cx + r, top + 2 * r), 180, 360, fill=(26, 24, 34))
    rng = np.random.default_rng(semilla)
    # dos lancetas
    lw = (ancho - 12) // 2
    for k, lx in enumerate((cx - r + 4, cx + 8)):
        lt = top + r + 6
        d.rectangle((lx, lt + lw // 2, lx + lw, sill - 2), fill=VIDRIO[0])
        d.pieslice((lx, lt, lx + lw, lt + lw), 180, 360, fill=VIDRIO[0])
        for y in range(lt + lw // 2, sill - 2, 14):                       # paños de 14 de alto en dos columnas
            for j in range(2):
                c = VIDRIO[int(rng.integers(len(VIDRIO)))]
                d.rectangle((lx + j * lw // 2, y, lx + (j + 1) * lw // 2, min(y + 14, sill - 2)), fill=c)
        for y in range(lt + lw // 2, sill - 2, 14):                       # plomo
            d.line((lx, y, lx + lw, y), fill=(22, 20, 24))
        d.line((lx + lw // 2, lt + 2, lx + lw // 2, sill - 2), fill=(22, 20, 24))
        d.rectangle((lx, lt + lw // 2, lx + lw, sill - 2), outline=(22, 20, 24))
        d.arc((lx, lt, lx + lw, lt + lw), 180, 360, fill=(22, 20, 24))
    d.rectangle((cx - 2, top + r + 2, cx + 2, sill), fill=(80, 68, 64), outline=CONTORNO)   # mainel
    # rosa
    rr = r // 2 - 2
    d.ellipse((cx - rr, top + 8, cx + rr, top + 8 + 2 * rr), fill=VIDRIO[2], outline=(22, 20, 24))
    for a in range(0, 360, 60):
        x2 = cx + rr * math.cos(math.radians(a))
        y2 = top + 8 + rr + rr * math.sin(math.radians(a))
        d.line((cx, top + 8 + rr, x2, y2), fill=(22, 20, 24))
    d.ellipse((cx - 3, top + 5 + rr, cx + 3, top + 11 + rr), fill=(80, 68, 64))
    # alfeizar
    d.rectangle((cx - r - 10, sill + 2, cx + r + 10, sill + 8), fill=(96, 84, 78), outline=CONTORNO)
    d.line((cx - r - 9, sill + 3, cx + r + 9, sill + 3), fill=(128, 112, 102))
    # luz de luna: los paños de arriba a la izquierda algo mas claros
    a = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    zona = (np.abs(xx - cx) < r) & (yy > top) & (yy < sill)
    brillo = 1 + 0.25 * np.clip(1 - (yy - top) / (sill - top), 0, 1) * (xx < cx)
    a[zona] *= brillo[zona][:, None]
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))


def estandarte(img, cx, top, alto=120, ancho=34):
    d = ImageDraw.Draw(img)
    d.line((cx - ancho // 2 - 4, top - 2, cx + ancho // 2 + 4, top - 2), fill=(40, 30, 24), width=3)
    pts = [(cx - ancho // 2, top), (cx + ancho // 2, top), (cx + ancho // 2, top + alto), (cx, top + alto - 12),
           (cx - ancho // 2, top + alto)]
    d.polygon(pts, fill=(84, 30, 32), outline=CONTORNO)
    d.line((cx - ancho // 2 + 3, top + 2, cx - ancho // 2 + 3, top + alto - 4), fill=(112, 88, 50))
    d.line((cx + ancho // 2 - 3, top + 2, cx + ancho // 2 - 3, top + alto - 4), fill=(112, 88, 50))
    d.ellipse((cx - 9, top + 30, cx + 9, top + 48), outline=(120, 96, 56))          # escudo de la Escuela
    d.line((cx, top + 32, cx, top + 46), fill=(120, 96, 56))
    d.line((cx - 6, top + 39, cx + 6, top + 39), fill=(120, 96, 56))


def arco_ciego(img, x0, x1, top, h):
    d = ImageDraw.Draw(img)
    r = (x1 - x0) // 2
    d.rectangle((x0, top + r, x1, h - 12), outline=(44, 34, 34))
    d.arc((x0, top, x1, top + 2 * r), 180, 360, fill=(44, 34, 34))
    d.rectangle((x0 + 1, top + r, x1 - 1, h - 13), outline=(70, 58, 54))


def mensula_piedra(d, x, y):
    """Menula gotica bajo una repisa: tres hiladas que se estrechan."""
    for k, (a, b) in enumerate(((-7, 7), (-5, 5), (-3, 3))):
        d.rectangle((x + a, y + 4 + k * 5, x + b, y + 8 + k * 5), fill=(92, 80, 74), outline=CONTORNO)
        d.line((x + a + 1, y + 5 + k * 5, x + b - 1, y + 5 + k * 5), fill=(124, 108, 98))


def _gris(im, k=0.4):
    a = np.asarray(im, dtype=np.float32).copy()
    g = a[..., :3].mean(axis=2, keepdims=True)
    a[..., :3] = a[..., :3] * (1 - k) + g * k
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def salon(n="g3_g4"):
    w, h = medidas(n)
    rep = repisas_de(n)
    img = con_filtro(pared_k1(w, h, 0.5))
    paso = 256
    centro = w // 2 // 16 * 16
    pil = [x for x in range(centro - paso // 2 - paso * 3, w + paso, paso) if 0 < x < w]
    # registro alto: ventanales iguales en cada tramo, con el alfeizar a la altura de la repisa que los cruza
    tramos = [(a, b) for a, b in zip([0] + pil, pil + [w])]
    for i, (a, b) in enumerate(tramos):
        cx = (a + b) // 2
        if a < centro < b:
            continue
        if b - a < 150:
            estandarte(img, cx, 60, 160)
            continue
        cruza = [r for r in rep if r[0] < cx < r[1] and r[2] < 260]
        vidriera(img, cx, 40, cruza[0][2] - 8 if cruza else 196, 80, semilla=i)
        arco_ciego(img, cx - 44, cx + 44, 262, h)
        estandarte(img, cx, 286, 110)
    for x in pil:
        pilastra(img, x, w, h)
    # chimenea senorial (C2) en el centro de su tramo, con el tiro hasta arriba; fuego bajo y sin reflejo
    cuerpo = _gris(_oscurece(_pieza("chimenea_C2.png"), 0.8))
    fuego = _pieza("chimenea_C2_fuego.png").crop((0, 0, 38, 41))
    fuego = _oscurece(fuego, 0.55)
    meta = json.loads((PIEZAS / "chimenea.json").read_text(encoding="utf-8"))["C2"]
    ox, oy = centro - cuerpo.width // 2, h - cuerpo.height
    # tiro: un pecho de chimenea de la misma piedra que la pared, hasta la cornisa
    tx0, tx1 = ox + meta["tiro_x"] - 4, ox + meta["tiro_x"] + meta["tiro_ancho"] + 4
    img.paste(piedra_gris(tx1 - tx0, oy + 4, 0.72, desde=tx0 % 64), (tx0, 0))
    d = ImageDraw.Draw(img)
    d.line((tx0, 0, tx0, oy), fill=CONTORNO)
    d.line((tx1 - 1, 0, tx1 - 1, oy), fill=CONTORNO)
    d.line((tx0 + 1, 0, tx0 + 1, oy), fill=(112, 98, 90))
    img.paste(cuerpo, (ox, oy), cuerpo)
    fu = meta["fuego"]
    img.paste(fuego, (ox + fu[0], oy + fu[1]), fuego)
    # menulas bajo cada extremo de las repisas (sobre una pilastra, si cae encima, se apoya en ella)
    d = ImageDraw.Draw(img)
    for x0, x1, y in rep:
        for x in (x0 + 8, x1 - 9):
            mensula_piedra(d, x, y)
    d.rectangle((0, 0, w, 6), fill=(46, 36, 34))                      # cornisa
    d.line((0, 6, w, 6), fill=CONTORNO)
    d.line((0, 5, w, 5), fill=(84, 70, 64))
    img.save(GAME / f"{n}_v2.webp", lossless=True, method=6)
    columna(n, h)
    print("V2 del salon en", GAME.relative_to(ROOT), img.size)


def columna(n, h):
    """Columna de primer plano: la misma piedra del juego, mas estrecha que la de antes; tambores de sillar con sombra
    de cilindro, para que se lea redonda y delante de la pared; basa y capitel."""
    alto = round(h + fh.FRENTE_MAS * 16)
    ancho = 40
    a = np.asarray(piedra_gris(ancho, alto, 0.95), dtype=np.float32)
    x = np.arange(ancho)
    cil = 0.35 + 0.75 * np.sin(np.pi * (x + 0.5) / ancho) ** 0.8
    cil = cil * (1 + 0.18 * (x < ancho * 0.4))                          # luz de luna por la izquierda
    a = a * cil[None, :, None]
    col = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(col)
    for y in range(0, alto, 22):                                         # juntas de los tambores
        d.line((1, y, ancho - 2, y), fill=(26, 20, 20))
    d.line((0, 0, 0, alto), fill=CONTORNO)
    d.line((ancho - 1, 0, ancho - 1, alto), fill=CONTORNO)
    full = Image.new("RGBA", (ancho + 16, alto), (0, 0, 0, 0))
    full.paste(col, (8, 0))
    d = ImageDraw.Draw(full)

    def moldura(y0, y1):
        xs = np.arange(ancho + 16)
        sh = 0.45 + 0.7 * np.sin(np.pi * (xs + 0.5) / (ancho + 16)) ** 0.8
        for xx in xs:
            c = tuple(int(v * sh[xx]) for v in (76, 66, 62))
            d.line((xx, y0, xx, y1), fill=c)
        d.rectangle((0, y0, ancho + 15, y1), outline=CONTORNO)
        d.line((1, y0 + 1, ancho + 14, y0 + 1), fill=(140, 124, 112))

    base = alto - round((fh.FRENTE_MAS - 0.2) * 16) - 2
    moldura(base - 14, base - 4)
    moldura(base - 4, alto - 1)
    moldura(30, 40)
    moldura(40, 46)
    full.save(GAME / f"frente_{n}_v2.webp", lossless=True, method=6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=["maqueta", "gen", "game"])
    ap.add_argument("sala")
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--seed0", type=int, default=300)
    ap.add_argument("--denoise", type=float, default=0.62)
    ap.add_argument("--v1", type=int, default=0)
    a = ap.parse_args()
    if a.orden == "maqueta":
        maqueta(a.sala)
    elif a.orden == "gen":
        gen(a.sala, a.seeds, a.seed0, a.denoise)
    elif a.sala == "g3_g4":
        salon()
    else:
        game(a.sala, a.v1)


if __name__ == "__main__":
    main()
