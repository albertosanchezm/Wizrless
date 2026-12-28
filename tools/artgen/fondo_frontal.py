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
    # sin el grano de la trama: el color de la piedra, suavizado, y encima las juntas de los sillares
    liso = np.asarray(v1.convert("RGB").filter(ImageFilter.GaussianBlur(6)), dtype=np.float32)
    a[zona] = liso[zona] * t[zona, None] * 1.12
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


PIEDRA = (88, 76, 70)
PIEDRA_LUZ = (122, 106, 96)
PIEDRA_SOMBRA = (52, 42, 40)
MADERA = (52, 34, 24)
MADERA_LUZ = (74, 50, 34)


def _caja(d, box, fill, luz=None, sombra=None):
    """Rectangulo con contorno, luz arriba e izquierda y sombra abajo: el bloque basico de todo lo tallado."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=fill, outline=CONTORNO)
    if luz:
        d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=luz)
        d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=luz)
    if sombra:
        d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=sombra)


def escudo(d, cx, top, ancho=30, alto=36):
    """Escudo de la Escuela: campo partido azul y rojo apagados, estrella de plata vieja, borde dorado sucio."""
    r = ancho // 2
    pts = [(cx - r, top), (cx + r, top), (cx + r, top + alto * 0.55), (cx, top + alto), (cx - r, top + alto * 0.55)]
    d.polygon(pts, fill=(60, 56, 82), outline=CONTORNO)
    d.polygon([(cx, top), (cx + r, top), (cx + r, top + alto * 0.55), (cx, top + alto)], fill=(84, 40, 40))
    d.line(pts + [pts[0]], fill=(126, 104, 62))
    cy = top + alto * 0.42
    for k in range(4):
        ang = math.radians(45 * k)
        d.line((cx - 7 * math.cos(ang), cy - 7 * math.sin(ang), cx + 7 * math.cos(ang), cy + 7 * math.sin(ang)),
               fill=(150, 146, 136))


def chimenea_monumental(img, cx, h, repisa_y, banda_y):
    """Chimenea propia del salon: hogar entre columnillas, friso con tres paneles, la repisa del juego hace de
    repisa de la chimenea; campana de sillares hasta la cornisa con un escudo grande. Fuego bajo y contenido."""
    d = ImageDraw.Draw(img)
    x0, x1 = cx - 88, cx + 88
    # campana: se estrecha hasta la cornisa, de la piedra gris del juego
    camp = piedra_gris(180, repisa_y, 0.98, desde=(cx - 90) % 64)
    mask = Image.new("L", camp.size, 0)
    ImageDraw.Draw(mask).polygon([(10, repisa_y), (170, repisa_y), (140, 6), (40, 6)], fill=255)
    img.paste(camp, (cx - 90, 0), mask)
    d.line((cx - 80, repisa_y, cx - 50, 6), fill=CONTORNO)
    d.line((cx + 80, repisa_y, cx + 50, 6), fill=CONTORNO)
    d.line((cx - 79, repisa_y, cx - 49, 6), fill=PIEDRA_LUZ)
    # moldura donde la cruza la repisa alta (parece una imposta de la campana)
    a = 50 + 30 * banda_y / repisa_y
    _caja(d, (cx - a - 4, banda_y + 6, cx + a + 4, banda_y + 12), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)
    # escudo grande con remate, entre la imposta y la repisa
    sy = banda_y + 24
    _caja(d, (cx - 26, sy - 4, cx + 26, sy + 54), PIEDRA_SOMBRA, None, None)            # cartela
    escudo(d, cx, sy, 40, 48)
    d.polygon([(cx - 14, sy - 4), (cx - 8, sy - 14), (cx, sy - 8), (cx + 8, sy - 14), (cx + 14, sy - 4)],
              fill=(118, 98, 60), outline=CONTORNO)                                     # corona
    # remate alto de la campana: florones en relieve
    for y in range(40, banda_y - 10, 44):
        d.ellipse((cx - 6, y, cx + 6, y + 12), fill=PIEDRA, outline=CONTORNO)
        d.ellipse((cx - 2, y + 4, cx + 2, y + 8), fill=PIEDRA_LUZ)
    # repisa de piedra (sobre ella va la de madera del juego) y friso con tres paneles
    _caja(d, (x0 - 6, repisa_y + 6, x1 + 6, repisa_y + 14), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)
    _caja(d, (x0, repisa_y + 14, x1, repisa_y + 52), (80, 68, 64), PIEDRA_LUZ, PIEDRA_SOMBRA)
    for k in range(3):
        px = x0 + 10 + k * 54
        _caja(d, (px, repisa_y + 20, px + 48, repisa_y + 46), PIEDRA_SOMBRA)
        d.arc((px + 12, repisa_y + 22, px + 36, repisa_y + 46), 200, 340, fill=PIEDRA_LUZ)   # hoja tallada
        d.line((px + 24, repisa_y + 26, px + 24, repisa_y + 42), fill=PIEDRA)
    # columnillas a los lados del hogar, con basa y capitel
    for jx in (x0 + 2, x1 - 22):
        _caja(d, (jx, repisa_y + 52, jx + 20, h - 12), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)
        _caja(d, (jx + 5, repisa_y + 60, jx + 15, h - 22), (98, 86, 80), PIEDRA_LUZ)
        _caja(d, (jx - 2, repisa_y + 52, jx + 22, repisa_y + 60), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)
        _caja(d, (jx - 2, h - 22, jx + 22, h - 12), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)
    # boca del hogar: arco rebajado, negro de hollin, ladrillo refractario al fondo
    bx0, bx1, by0 = x0 + 22, x1 - 22, repisa_y + 52
    d.rectangle((bx0, by0, bx1, h - 12), fill=(16, 11, 11))
    d.pieslice((bx0, by0 - 10, bx1, by0 + 22), 0, 180, fill=(80, 68, 64))
    d.arc((bx0, by0 - 10, bx1, by0 + 22), 0, 180, fill=CONTORNO)
    for y in range(by0 + 30, h - 14, 6):
        for x in range(bx0 + 6 + (y // 6 % 2) * 6, bx1 - 6, 12):
            d.rectangle((x, y, x + 10, y + 4), fill=(30, 18, 16))
    # fuego bajo: brasas y tres llamas pequenas en los morillos
    d.rectangle((bx0 + 14, h - 20, bx1 - 14, h - 13), fill=(44, 22, 16))
    for x in range(bx0 + 16, bx1 - 16, 4):
        d.point((x, h - 15 - (x * 7) % 3), fill=(150, 64, 28))
    for fx, fh_ in ((cx - 16, 12), (cx, 18), (cx + 15, 10)):
        d.polygon([(fx - 5, h - 18), (fx + 5, h - 18), (fx + 1, h - 18 - fh_), (fx - 2, h - 18 - fh_ * 0.6)],
                  fill=(160, 72, 30))
        d.polygon([(fx - 2, h - 18), (fx + 2, h - 18), (fx, h - 18 - fh_ * 0.55)], fill=(196, 132, 60))
    for mx in (bx0 + 12, bx1 - 16):                                                    # morillos
        d.rectangle((mx, h - 24, mx + 4, h - 13), fill=(30, 26, 28))
    # hogar de piedra al pie
    _caja(d, (x0 - 8, h - 12, x1 + 8, h - 6), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)


TAPICES = ["caza", "arbol", "leon", "rombos"]


def tapiz(img, cx, top, ancho, alto, dibujo):
    """Tapiz de lana apagada, colgado de una barra, con cenefa; cada tramo con su dibujo."""
    d = ImageDraw.Draw(img)
    x0, x1 = cx - ancho // 2, cx + ancho // 2
    d.line((x0 - 6, top - 3, x1 + 6, top - 3), fill=(36, 28, 24), width=3)
    d.ellipse((x0 - 9, top - 6, x0 - 3, top), fill=(110, 90, 56))
    d.ellipse((x1 + 3, top - 6, x1 + 9, top), fill=(110, 90, 56))
    fondo = {"caza": (52, 60, 52), "arbol": (70, 40, 38), "leon": (46, 48, 72), "rombos": (72, 58, 40)}[dibujo]
    d.rectangle((x0, top, x1, top + alto), fill=(96, 78, 48), outline=CONTORNO)                 # cenefa
    d.rectangle((x0 + 4, top + 4, x1 - 4, top + alto - 4), fill=fondo)
    for x in range(x0 + 2, x1 - 1, 4):
        d.line((x, top + alto, x, top + alto + 3), fill=(96, 78, 48))                           # flecos
    ix0, iy0, ix1, iy1 = x0 + 4, top + 4, x1 - 4, top + alto - 4
    cxx, cyy = (ix0 + ix1) // 2, (iy0 + iy1) // 2
    claro = tuple(min(255, int(v * 1.7)) for v in fondo)
    oscuro = tuple(int(v * 0.6) for v in fondo)
    if dibujo == "caza":          # ciervo y arboles
        for tx in (ix0 + 8, ix1 - 8):
            d.polygon([(tx, iy0 + 12), (tx - 7, iy1 - 14), (tx + 7, iy1 - 14)], fill=oscuro)
        d.rectangle((cxx - 10, cyy, cxx + 8, cyy + 8), fill=(112, 92, 60))
        d.rectangle((cxx + 6, cyy - 8, cxx + 10, cyy + 2), fill=(112, 92, 60))
        for lx in (cxx - 9, cxx - 4, cxx + 2, cxx + 7):
            d.line((lx, cyy + 8, lx, cyy + 16), fill=(112, 92, 60))
        d.line((cxx + 8, cyy - 8, cxx + 4, cyy - 16), fill=(112, 92, 60))
        d.line((cxx + 10, cyy - 8, cxx + 14, cyy - 16), fill=(112, 92, 60))
    elif dibujo == "arbol":       # arbol de la vida
        d.rectangle((cxx - 2, cyy - 6, cxx + 2, iy1 - 8), fill=(110, 86, 52))
        for k, rr in enumerate((18, 14, 10)):
            d.ellipse((cxx - rr, cyy - 30 + k * 12 - rr // 2, cxx + rr, cyy - 30 + k * 12 + rr // 2), fill=claro)
        for k in range(5):
            d.point((ix0 + 6 + k * (ix1 - ix0 - 12) // 4, iy1 - 4), fill=claro)
    elif dibujo == "leon":        # leon rampante
        d.polygon([(cxx - 6, iy1 - 10), (cxx - 10, cyy), (cxx - 4, cyy - 16), (cxx + 6, cyy - 20), (cxx + 10, cyy - 10),
                   (cxx + 4, cyy - 4), (cxx + 8, iy1 - 10)], fill=(130, 104, 58))
        d.line((cxx + 6, cyy - 6, cxx + 16, cyy - 14), fill=(130, 104, 58), width=2)
    else:                         # rombos
        for yy in range(iy0 + 6, iy1 - 4, 14):
            for xx in range(ix0 + 7, ix1 - 4, 14):
                d.polygon([(xx, yy - 6), (xx + 6, yy), (xx, yy + 6), (xx - 6, yy)], fill=claro if (xx + yy) % 28 else oscuro)


def hornacina(img, cx, h, ancho=40, alto=68):
    """Hornacina con estatua de un maestro antiguo, de piedra, en la parte baja."""
    d = ImageDraw.Draw(img)
    y1, y0 = h - 14, h - 14 - alto
    r = ancho // 2
    d.rectangle((cx - r - 5, y0 + r - 5, cx + r + 5, y1), fill=PIEDRA, outline=CONTORNO)
    d.pieslice((cx - r - 5, y0 - 5, cx + r + 5, y0 + 2 * r + 5), 180, 360, fill=PIEDRA, outline=CONTORNO)
    d.rectangle((cx - r, y0 + r, cx + r, y1), fill=(30, 24, 26))
    d.pieslice((cx - r, y0, cx + r, y0 + 2 * r), 180, 360, fill=(30, 24, 26))
    # estatua: tunica, capucha, baculo
    sc = (104, 98, 94)
    so = (70, 64, 62)
    d.polygon([(cx - 9, y1 - 6), (cx + 9, y1 - 6), (cx + 6, y0 + 26), (cx - 6, y0 + 26)], fill=sc, outline=CONTORNO)
    d.ellipse((cx - 6, y0 + 14, cx + 6, y0 + 28), fill=sc, outline=CONTORNO)
    d.ellipse((cx - 3, y0 + 18, cx + 3, y0 + 26), fill=so)
    d.line((cx - 2, y0 + 32, cx - 2, y1 - 8), fill=so)
    d.line((cx + 11, y0 + 16, cx + 11, y1 - 6), fill=so, width=2)
    d.ellipse((cx + 8, y0 + 12, cx + 14, y0 + 18), fill=so)
    _caja(d, (cx - 12, y1 - 6, cx + 12, y1), PIEDRA, PIEDRA_LUZ, PIEDRA_SOMBRA)            # peana


def aparador_largo(img, cx, h, ancho=136):
    """Aparador largo de roble con puertas talladas y la vajilla de plata encima, contra un friso de madera."""
    d = ImageDraw.Draw(img)
    x0, x1 = cx - ancho // 2, cx + ancho // 2
    y0 = h - 50
    _caja(d, (x0, y0, x1, h - 16), MADERA, MADERA_LUZ, (32, 20, 14))
    for k in range(4):
        px = x0 + 6 + k * (ancho - 12) // 4
        _caja(d, (px, y0 + 6, px + (ancho - 12) // 4 - 4, h - 22), (44, 28, 20), None, None)
        d.ellipse((px + 10, y0 + 14, px + 18, y0 + 22), outline=MADERA_LUZ)
    for lx in (x0 + 2, x1 - 6):
        d.rectangle((lx, h - 16, lx + 4, h - 12), fill=(30, 20, 14))
    for k, x in enumerate(range(x0 + 12, x1 - 10, 22)):                    # vajilla, a contraluz, sin brillo
        if k % 2:
            d.rectangle((x - 3, y0 - 12, x + 3, y0), fill=(86, 84, 84), outline=CONTORNO)
            d.rectangle((x - 1, y0 - 15, x + 1, y0 - 12), fill=(86, 84, 84))
        else:
            d.ellipse((x - 8, y0 - 18, x + 8, y0 - 1), fill=(80, 78, 80), outline=CONTORNO)
            d.ellipse((x - 4, y0 - 14, x + 4, y0 - 5), outline=(100, 98, 98))


def friso_madera(img, x0, x1, h, alto=64):
    """Friso de madera tallada (arrimadero) a la altura del pecho; sin borde claro arriba: no se lee como repisa."""
    d = ImageDraw.Draw(img)
    y0 = h - 12 - alto
    d.rectangle((x0, y0, x1, h - 12), fill=(40, 27, 20), outline=CONTORNO)
    for x in range(x0 + 4, x1 - 20, 24):
        _caja(d, (x, y0 + 6, x + 20, h - 18), (46, 31, 22))
        d.line((x + 10, y0 + 10, x + 10, h - 22), fill=(56, 38, 27))           # pliegue de lino
        d.arc((x + 4, y0 + 8, x + 16, y0 + 20), 180, 360, fill=(56, 38, 27))


def arcos_ciegos(img, cx, h, n=3, ancho=30, alto=70):
    d = ImageDraw.Draw(img)
    x0 = cx - n * (ancho + 6) // 2
    for k in range(n):
        ax = x0 + k * (ancho + 6)
        y0 = h - 14 - alto
        r = ancho // 2
        d.rectangle((ax, y0 + r, ax + ancho, h - 14), fill=(42, 32, 32), outline=CONTORNO)
        d.pieslice((ax, y0, ax + ancho, y0 + 2 * r), 180, 360, fill=(42, 32, 32), outline=CONTORNO)
        d.arc((ax + 1, y0 + 1, ax + ancho - 1, y0 + 2 * r - 1), 180, 270, fill=PIEDRA_LUZ)
        _caja(d, (ax - 3, h - 14 - alto + r - 3, ax + 3, h - 14), PIEDRA, PIEDRA_LUZ)
    _caja(d, (x0 + n * (ancho + 6) - 6, h - 14 - alto + ancho // 2 - 3, x0 + n * (ancho + 6), h - 14), PIEDRA,
          PIEDRA_LUZ)


def salon(n="g3_g4"):
    w, h = medidas(n)
    rep = repisas_de(n)
    img = con_filtro(pared_k1(w, h, 0.5))
    paso = 256
    centro = w // 2 // 16 * 16
    pil = [x for x in range(centro - paso // 2 - paso * 3, w + paso, paso) if 0 < x < w]
    tramos = [(a, b) for a, b in zip([0] + pil, pil + [w])]
    # la camara, con Halbert en el suelo, ve de y 170 hacia abajo: los ventanales arrancan a media altura y caben
    # enteros en el encuadre; entre dos ventanales hay menos de una pantalla, asi que siempre se ve al menos uno
    v_top, v_sill = 212, 376
    bajos = ["hornacina", "aparador", "arcos", "hornacina"]
    k = 0
    for i, (a, b) in enumerate(tramos):
        cx = (a + b) // 2
        if a < centro < b:
            continue
        tapiz(img, cx, 26, 64, 104, TAPICES[k % 4])
        vidriera(img, cx, v_top, v_sill, 80, semilla=i)
        if bajos[k] == "aparador":
            friso_madera(img, a + 22, b - 22, h)
            aparador_largo(img, cx, h)
        elif bajos[k] == "arcos":
            arcos_ciegos(img, cx, h)
        else:
            hornacina(img, cx, h)
        k += 1
    for x in pil:
        pilastra(img, x, w, h)
    # chimenea monumental: la repisa de madera del centro le hace de repisa; la alta cruza la campana
    medio = [r for r in rep if r[0] <= centro <= r[1]]
    repisa_y = max(r[2] for r in medio)
    banda_y = min(r[2] for r in medio)
    chimenea_monumental(img, centro, h, repisa_y, banda_y)
    d = ImageDraw.Draw(img)
    for x0, x1, y in rep:
        for x in (x0 + 8, x1 - 9):
            if not (centro - 92 < x < centro + 92 and y >= repisa_y):     # la repisa de la chimenea apoya en ella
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

    W = ancho + 16
    xs = np.arange(W)

    def anillo(y0, y1, ancho_px, base=(140, 126, 114), luz=True):
        """Moldura redonda (toro) o recta, centrada, con sombra de cilindro."""
        x0 = (W - ancho_px) // 2
        sh = 0.45 + 0.7 * np.sin(np.pi * (np.arange(ancho_px) + 0.5) / ancho_px) ** 0.8
        for i in range(ancho_px):
            for y in range(y0, y1 + 1):
                t = (y - y0) / max(1, y1 - y0)
                curva = 1.0 + (0.25 * math.sin(math.pi * t) if luz else 0) - 0.25 * t
                d.point((x0 + i, y), fill=tuple(int(v * sh[i] * curva) for v in base))
        d.rectangle((x0, y0, x0 + ancho_px - 1, y1), outline=CONTORNO)

    suelo = alto - 4        # pisa el borde de abajo del suelo que se ve (Room.SUELO_VISTO): el plano mas cercano
    anillo(suelo - 10, suelo, W, (124, 112, 102), False)        # plinto cuadrado
    anillo(suelo - 16, suelo - 10, W - 4)                    # toro inferior
    anillo(suelo - 20, suelo - 16, W - 12, (78, 68, 64), False)   # escocia
    anillo(suelo - 25, suelo - 20, W - 8)                    # toro superior
    anillo(suelo - 28, suelo - 25, ancho + 2, (70, 62, 58), False)  # filete
    d.rectangle((0, suelo + 1, W - 1, alto - 1), fill=(0, 0, 0, 0))   # nada por debajo del suelo
    anillo(30, 36, W - 2, (84, 74, 70))                      # capitel: abaco y collarino
    anillo(36, 42, W - 8)
    anillo(42, 45, ancho + 2, (70, 62, 58), False)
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
