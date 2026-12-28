"""Cuadros de la galeria de maestros (A6): hechiceros de la escuela al oleo, reducidos al pixel del fondo.

  python tools/artgen/retratos_a6.py gen [quien ...] [--seeds N] [--seed0 S]   -> art/retratos_a6/raw/<quien>_<seed>.png

Modelo: FLUX.2 [klein] base 4B por ComfyUI en 127.0.0.1:8000, como tools/artgen/retratos_hd.py. No se sobrescribe
ningun original: si existe, se salta. cuelga() reduce los elegidos, les retoca a mano ojos y atributos y les dibuja el
marco. El fondo lee solo art/retratos_a6/ (fondo_p1.a6), no necesita ComfyUI.
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import retratos_hd as hd  # noqa: E402

OUT = ROOT / "art" / "retratos_a6"

ESTILO = ("Old master oil painting portrait of an imaginary wizard, 17th century baroque chiaroscuro, solemn gaze, "
          "strong warm studio light from the upper left on the face, large clearly readable face with strong simple "
          "shapes, plain very dark umber background, aged varnish, fine craquelure, muted earthy colours, "
          "the painting fills the whole image edge to edge, no frame, no border, no text, no signature. ")

QUIEN = {
    "fundador": ("Chest-up portrait, facing the viewer frontally: a majestic very old woman, founder of a school of alchemy, long "
                  "loose silver white hair, a tall burgundy velvet mitre-like headdress with gold trim, burgundy "
                  "robe with a wide gold collar and a round gold medallion, holding up a large clear salt crystal "
                  "in one hand in front of her chest. "),
    "mercurio": ("Tight head and shoulders portrait, three-quarter view facing right: a gaunt middle aged man with a "
                 "shaved bald head, pointed black goatee and thick black eyebrows, grey-blue high collared robe with "
                 "silver clasps, holding a glass flask of shining liquid mercury near his chest. "),
    "oro": ("Tight head and shoulders portrait, three-quarter view facing left: a stout jovial but solemn old man with "
            "a huge bushy ginger-grey beard, a flat wide burgundy velvet beret, golden brown robe with fur collar, "
            "holding a gold ingot near his chest. "),
    "azufre": ("Tight head and shoulders portrait, almost profile facing left: a young dark skinned woman with "
               "black hair in a high braided crown bun, gold earring, dark burgundy robe with a gold medallion, "
               "a small contained yellow flame floating above her open palm lighting her chin. "),
    "alambique": ("Tight head and shoulders portrait, three-quarter view facing right: a mature woman with a white "
                  "linen coif and round spectacles, grey-blue robe, strong nose, holding a small copper alembic. "),
    "brightum": ("Turn this pixel art character into an old master oil painting, chest-up portrait of the same "
                 "character, facing the viewer. Keep his design: ragged black hood and black robe with grey-teal "
                 "trim, the face hidden in total black shadow, only two pale cyan eyes, "
                 "a dark staff with a cruel curved head behind his shoulder, wisps of pale teal magic at one hand. "),
}
REF = {"brightum": ROOT / "assets" / "characters" / "Brightum.png"}


def grafo(texto, seed, ref=None, w=832, h=1088):
    g = hd.graph(ref or "", texto, seed, steps=28)
    if ref is None:
        for k in ("4", "5", "6", "8", "10"):
            del g[k]
        g["11"]["inputs"].update(positive=["7", 0], negative=["9", 0])
    for k in ("14", "15"):
        g[k]["inputs"].update(width=w, height=h)
    g["18"]["inputs"]["filename_prefix"] = "retratos_a6/tmp"
    return g


def referencia(quien):
    """el dibujo de Alberto ampliado sin tocar sus colores; el original solo se lee"""
    im = Image.open(REF[quien]).convert("RGBA")
    im = im.crop(im.getbbox())
    im = im.resize((im.width * 10, im.height * 10), Image.NEAREST)
    fondo = Image.new("RGBA", (832, 1088), (70, 58, 50, 255))
    fondo.alpha_composite(im, ((832 - im.width) // 2, (1088 - im.height) // 2))
    p = OUT / "refs" / f"{quien}_ref.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        fondo.convert("RGB").save(p)
    return hd.upload_image(hd.SERVER, p)


def gen(quienes, seeds, seed0):
    for q in quienes:
        ref = referencia(q) if q in REF else None
        for s in range(seed0, seed0 + seeds):
            p = OUT / "raw" / f"{q}_{s}.png"
            if p.exists():
                print("ya existe", p.name)
                continue
            out, t = hd.queue_and_wait(hd.SERVER, grafo(QUIEN[q] + ESTILO, s, ref), timeout=900)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(hd.fetch(out, "18"))
            print(f"{p.relative_to(ROOT)} {t:.0f}s", flush=True)


# ------------------------------------------------------------------------------------------------ al pixel del fondo
CONTORNO = (18, 13, 15)
# oro envejecido: sombras violaceas, brillos ocres (por debajo del borde pisable)
ORO = np.array([(22, 15, 23), (40, 27, 36), (62, 42, 40), (88, 62, 40), (114, 84, 46), (138, 106, 58), (160, 128, 74)],
               dtype=np.float32)

# quien: (original, centro u, centro v, ancho y alto del lienzo, modelo de marco, recorte (cx, cy, ancho) en 0-1, luz)
CUADROS = {
    "brightum": ("brightum_101", 70, 82, 54, 72, "ovalo", (0.50, 0.42, 0.92), 0.92),
    "alambique": ("alambique_100", 176, 82, 54, 72, "hojas", (0.52, 0.46, 0.92), 0.57),
    "fundador": ("fundador_102", 288, 82, 72, 94, "honor", (0.50, 0.50, 1.00), 0.70),
    "azufre": ("azufre_101", 400, 82, 54, 72, "hojas", (0.44, 0.42, 0.84), 0.92),
    "oro": ("oro_101", 506, 82, 54, 72, "ovalo", (0.46, 0.44, 0.88), 0.74),
}

def _alambique(im):
    """la jarra de cobre pasa a alambique: cabeza de cebolla y pico que baja a la izquierda"""
    d = ImageDraw.Draw(im)
    osc, med, luz, bri = (38, 20, 16), (78, 42, 24), (118, 70, 38), (156, 108, 64)
    d.line((40, 47, 32, 55), fill=osc, width=3)
    d.line((40, 46, 32, 54), fill=luz)
    d.ellipse((39, 42, 49, 53), fill=med, outline=osc)
    d.line((42, 45, 41, 49), fill=bri)
    d.line((43, 44, 44, 44), fill=luz)
    d.point((44, 41), fill=luz)
    d.line((40, 53, 48, 53), fill=luz)



def _brightum(im):
    """lo que tiene el dibujo de Alberto y el oleo perdio: joya azul engastada en plata en la capucha, ojos sesgados
    y la sonrisa de dientes"""
    d = ImageDraw.Draw(im)
    plata, plata_osc = (142, 142, 140), (78, 80, 82)
    d.polygon([(28, 12), (31, 16), (31, 20), (28, 24), (25, 20), (25, 16)], fill=plata_osc, outline=(14, 12, 16))
    d.line((26, 16, 26, 20), fill=plata)
    d.line((27, 14, 28, 13), fill=plata)
    d.rectangle((27, 15, 29, 21), fill=(34, 92, 146))
    d.line((29, 16, 29, 21), fill=(20, 50, 92))
    d.line((27, 16, 27, 18), fill=(96, 164, 200))
    d.point((28, 22), fill=(20, 50, 92))
    ojo, ojo_osc = (118, 176, 166), (62, 112, 106)
    d.rectangle((23, 27, 34, 29), fill=(8, 6, 10))
    d.line((23, 27, 24, 27), fill=ojo_osc)
    d.line((24, 28, 26, 28), fill=ojo)
    d.line((25, 29, 26, 29), fill=ojo_osc)
    d.line((33, 27, 34, 27), fill=ojo_osc)
    d.line((31, 28, 33, 28), fill=ojo)
    d.line((31, 29, 32, 29), fill=ojo_osc)
    hueso, medio, encia = (156, 146, 142), (108, 98, 98), (54, 46, 50)
    for x, y in ((22, 32), (23, 33), (35, 32), (34, 33)):          # comisuras
        d.point((x, y), fill=medio)
    for x, y, n in ((24, 34, 2), (26, 35, 3), (28, 35, 4), (30, 35, 4), (32, 35, 2), (33, 34, 2)):
        d.line((x, y, x, y + n - 1), fill=hueso)
        d.point((x, y + n - 1), fill=medio)
    for x, y in ((25, 35), (27, 36), (29, 36), (31, 36)):
        d.line((x, y, x, y + 1), fill=encia)


def _fundador(im):
    """capucha granate de la Orden con ribete dorado y diadema, en lugar del tocado alto (parecia una mitra)"""
    a = np.asarray(im).copy()
    lum = a.astype(np.float32).mean(axis=2)
    H, W = lum.shape
    yy, xx = np.mgrid[0:H, 0:W]
    pelo = np.zeros((H, W), bool)                                  # pelo y cara: dentro del arco de la frente
    pelo[25:, :] = lum[25:, :] > 62
    pelo &= ~((yy < 35) & (np.hypot((xx - 35.5) / 11.5, (yy - 36) / 11.0) > 1.0))
    fuera = (yy < 35) & (xx > 19) & (xx < 52) & ~pelo & (np.hypot((xx - 35.5) / 10.5, (yy - 36) / 10.0) > 1.0)
    k = np.clip((xx - 18) / 36.0, 0, 1)[..., None]                 # el fondo del cuadro, de un lado al otro
    a[fuera] = (a[:, 18:19] * (1 - k) + a[:, 54:55] * k).astype(np.uint8)[fuera]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(34, 10), (40, 11), (47, 17), (52, 27), (55, 40), (58, 52), (63, 63), (50, 66), (22, 66),
                               (7, 63), (12, 52), (16, 40), (19, 27), (25, 16)], fill=255)
    m = np.asarray(m) > 0
    cara = np.hypot((xx - 35.5) / 10.5, (yy - 43) / 17.0) <= 1
    cap = m & ~pelo & ~cara & ((lum < 52) | (yy < 35)) & (yy < 64)
    cap &= ~((xx >= 51) & (xx <= 58) & (yy >= 55))                 # el cristal de sal queda delante
    tonos = np.array([(26, 9, 16), (44, 12, 20), (68, 18, 26), (92, 28, 32), (116, 44, 42)])
    v = 2.6 - (xx - 24) / 13.0 - np.clip(yy - 30, 0, 40) / 34.0
    v += 0.8 * np.sin((np.hypot(xx - 36, (yy - 40) * 0.8)) * 0.9 + xx * 0.12)          # pliegues
    a[cap] = tonos[np.clip(np.round(v), 0, 4).astype(int)][cap]
    v = np.pad(m, 1)
    canto = cap & ~(v[:-2, 1:-1] & v[1:-1, :-2] & v[1:-1, 2:])
    a[canto] = (24, 10, 16)
    r = np.hypot((xx - 35.5) / 12.5, (yy - 36) / 13.0)            # ribete de la abertura
    rib = cap & (yy < 37) & (r > 0.93) & (r < 1.07)
    a[rib] = np.where((xx < 38)[rib][:, None], (146, 108, 40), (96, 64, 28))
    im.paste(Image.fromarray(a))
    d = ImageDraw.Draw(im)
    for x in range(26, 46):                                        # diadema sobre la frente
        y = 31 - round(2.4 * math.sqrt(max(0, 1 - ((x - 35.5) / 10.5) ** 2)))
        claro = x < 39
        d.point((x, y), fill=(170, 130, 58) if claro else (112, 78, 34))
        d.point((x, y + 1), fill=(122, 86, 36) if claro else (78, 50, 26))
        d.point((x, y + 2), fill=(86, 52, 32) if claro else (44, 24, 20))
    d.rectangle((33, 26, 37, 31), fill=(156, 118, 52), outline=(84, 54, 28))
    d.rectangle((34, 27, 36, 30), fill=(112, 26, 36))
    d.line((34, 27, 34, 28), fill=(178, 84, 80))


# retoques a mano sobre el lienzo ya reducido
RETOQUES = {"alambique": _alambique, "brightum": _brightum, "fundador": _fundador}


def lienzo(quien):
    """el oleo reducido: recorte sobre la cara, media por area, un poco de filo y pocos colores planos"""
    from PIL import ImageFilter
    raw, _u, _v, w, h, _m, (cx, cy, an), luz = CUADROS[quien]
    im = Image.open(OUT / "raw" / f"{raw}.png").convert("RGB")
    W, H = im.size
    bw = an * W
    bh = bw * h / w
    x0 = min(max(cx * W - bw / 2, 8), W - bw - 8) if bw < W - 16 else (W - bw) / 2
    y0 = min(max(cy * H - bh / 2, 8), max(8, H - bh - 8))
    im = im.resize((w, h), Image.BOX, box=(max(0, x0), y0, min(W, x0 + bw), min(H, y0 + bh)))
    im = im.filter(ImageFilter.UnsharpMask(1.0, 70, 0))
    a = np.asarray(im, dtype=np.float32)
    a = (a / 255.0) ** 0.86 * 255.0 * luz
    if quien == "brightum":                                        # su verde azulado, apagado para el fondo
        g = a.mean(axis=2, keepdims=True)
        frio = np.clip((a[..., 1:2] - a[..., 0:1]) / 40.0, 0, 1)
        a = a * (1 - 0.25 * frio) + g * 0.05 * frio
    a = a + np.array([9, 6, 8])                                    # barniz: el negro no llega a cero
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    im = im.quantize(26, method=Image.MEDIANCUT, dither=Image.NONE, kmeans=3).convert("RGB")
    if quien in RETOQUES:
        RETOQUES[quien](im)
    return im


# ------------------------------------------------------------------------------------------------ marcos
def _sd(xx, yy, w, h, forma):
    """distancia (positiva hacia fuera) al borde del lienzo, y recorrido a lo largo del marco desde el centro de lado"""
    if forma == "ovalo":
        a, b = w / 2, h / 2
        k = np.hypot(xx / a, yy / b)
        g = np.hypot(xx / a ** 2, yy / b ** 2) + 1e-6
        d = (k - 1) * k / g
        ang = np.arctan2(yy / b, xx / a)
        return d, np.abs(np.abs(ang) - math.pi / 2) * (a + b) / 2, np.minimum(1, k)
    dx, dy = np.abs(xx) - w / 2, np.abs(yy) - h / 2
    return np.maximum(dx, dy), np.where(dx > dy, np.abs(yy), np.abs(xx)), None


def marco(w, h, modelo):
    """marco tallado: relieve (molduras, hojas de acanto, rocalla y copete) iluminado desde arriba a la izquierda y
    llevado a la rampa de oro. Devuelve RGBA con el hueco del lienzo transparente y el margen que sobresale"""
    ancho = {"honor": 13, "hojas": 9, "ovalo": 9}[modelo]
    m = ancho + 16
    W, H = w + 2 * m, h + 2 * m
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xx, yy = xx + 0.5 - W / 2, yy + 0.5 - H / 2
    d, t, _ = _sd(xx, yy, w, h, "ovalo" if modelo == "ovalo" else "caja")
    z = np.full((H, W), -1.0, np.float32)
    dentro = (d > 0) & (d <= ancho)
    f = d / ancho
    # molduras: filete interior, canal, toro con hojas y canto exterior
    perfil = np.interp(f, [0, 0.10, 0.20, 0.30, 0.60, 0.84, 0.90, 1.0], [0.6, 1.5, 0.4, 1.2, 3.0, 1.6, 0.8, 1.4])
    paso = 7.0 if modelo == "honor" else 6.0
    fase = (t + (f - 0.55) * ancho * 0.9) % paso / paso               # hojas inclinadas hacia las esquinas
    hoja = np.abs(np.sin(fase * math.pi)) * np.clip(1 - np.abs(f - 0.57) / 0.30, 0, 1)
    if modelo == "ovalo":                                              # sarta de perlas en vez de hojas
        hoja = np.abs(np.sin(t * math.pi / 4)) * np.clip(1 - np.abs(f - 0.57) / 0.2, 0, 1) * 1.1
    z[dentro] = (perfil + 1.6 * hoja)[dentro]

    def concha(cx, cy, r, ang0, abre, n):
        """rocalla: abanico de n gallones"""
        dx, dy = xx - cx, yy - cy
        rr = np.hypot(dx, dy)
        an = (np.arctan2(dy, dx) - ang0 + math.pi) % (2 * math.pi) - math.pi
        onda = np.abs(np.cos(an / abre * n * math.pi / 2))
        borde = r * (0.84 + 0.16 * onda)
        mk = (rr <= borde) & (np.abs(an) <= abre)
        zz = 2.2 + 2.0 * onda * np.clip(rr / r, 0.2, 1) + 1.2 * (1 - rr / r)
        z[mk] = zz[mk]

    def voluta(cx, cy, r, s):
        dx, dy = (xx - cx) * s, yy - cy
        rr = np.hypot(dx, dy)
        mk = rr <= r
        zz = 2.4 + 1.5 * np.sin(rr * 1.9 - np.arctan2(dy, dx))
        z[mk] = zz[mk]

    a, b = w / 2 + ancho * 0.55, h / 2 + ancho * 0.55
    if modelo == "ovalo":
        concha(0, -b + 1, 9, -math.pi / 2, 1.5, 5)
        voluta(-9, -b + 2, 3.6, 1)
        voluta(9, -b + 2, 3.6, -1)
        concha(0, b - 1, 7, math.pi / 2, 1.4, 5)
        for s in (-1, 1):
            concha(s * (a - 1), 0, 5.5, 0 if s > 0 else math.pi, 1.3, 3)
    else:
        r = 13 if modelo == "honor" else 9
        for sx in (-1, 1):
            for sy in (-1, 1):
                concha(sx * (a - r * 0.42), sy * (b - r * 0.42), r, math.atan2(sy, sx), 1.25, 5)
        if modelo == "honor":
            for s in (-1, 1):
                voluta(s * 23, -b - 1, 4.2, s)
                voluta(s * 15, -b - 5, 4.8, -s)
                concha(s * a, 0, 7, 0 if s > 0 else math.pi, 1.3, 5)
            concha(0, -b + 1, 16, -math.pi / 2, 1.45, 9)
            concha(0, b - 1, 9, math.pi / 2, 1.4, 5)
        else:
            concha(0, -b + 1, 8, -math.pi / 2, 1.4, 5)
            concha(0, b - 1, 6, math.pi / 2, 1.4, 3)
    hueco = d <= 0
    z[hueco] = -1
    solido = z >= 0
    zz = np.where(solido, z, 0)
    gy, gx = np.gradient(zz)
    luz = 2.6 + 1.7 * (gx * 0.7 + gy * 0.9) + 0.5 * (zz - 2.4)
    luz = luz - 0.9 * yy / (H / 2)                                     # algo mas oscuro abajo
    idx = np.clip(np.round(luz), 0, len(ORO) - 1).astype(int)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = ORO[idx]
    out[..., 3] = solido * 255
    ve = np.pad(solido, 1)
    borde = solido & ~(ve[:-2, 1:-1] & ve[2:, 1:-1] & ve[1:-1, :-2] & ve[1:-1, 2:])
    out[borde, :3] = CONTORNO
    return Image.fromarray(out), m, hueco


def emblema(d, cx, top):
    """el escudo de la Escuela (fondo_frontal.escudo) a tamano de copete"""
    pts = [(cx - 6, top), (cx + 6, top), (cx + 6, top + 8), (cx, top + 14), (cx - 6, top + 8)]
    d.polygon(pts, fill=(54, 50, 76), outline=CONTORNO)
    d.polygon([(cx + 1, top + 1), (cx + 5, top + 1), (cx + 5, top + 7), (cx + 1, top + 12)], fill=(92, 40, 42))
    d.line((cx - 3, top + 6, cx + 3, top + 6), fill=(158, 150, 132))
    d.line((cx, top + 3, cx, top + 9), fill=(158, 150, 132))


def cuelga(img):
    """cuelga los cuadros en la pared (img, pixel nativo de la sala); devuelve las cajas ocupadas"""
    from PIL import ImageFilter
    cajas = []
    for quien, (_r, u, v, w, h, modelo, _c, _l) in CUADROS.items():
        fr, m, hueco = marco(w, h, modelo)
        W, H = fr.size
        x0, y0 = u - W // 2, v - H // 2
        cuadro = Image.new("RGBA", (W, H))
        li = lienzo(quien)
        # sombra del marco sobre el lienzo: arriba y a la izquierda
        a = np.asarray(li, dtype=np.float32).copy()
        k = np.ones((h, w), np.float32)
        hh = np.pad(hueco[m:m + h, m:m + w], 3)
        for n, f in ((3, 0.8), (2, 0.72), (1, 0.55)):
            k[~hh[3 - n:3 - n + h, 3 - n:3 - n + w]] = f
        a *= k[..., None]
        capa = np.zeros((H, W, 4), np.uint8)
        capa[m:m + h, m:m + w, :3] = a.clip(0, 255)
        capa[..., 3] = hueco * 255
        cuadro.alpha_composite(Image.fromarray(capa))
        cuadro.alpha_composite(fr)
        alfa = np.asarray(cuadro)[..., 3]
        # cadena desde una escarpia bajo la cornisa hasta el marco
        arriba = y0 + int(np.where(alfa[:, W // 2] > 0)[0][0])
        d = ImageDraw.Draw(img)
        if arriba > 22:
            for s in (-1, 1):
                sx = u + s * (w // 2 - 8)
                col = np.where(alfa[:, min(W - 1, sx - x0)] > 0)[0]
                fin = y0 + int(col[0]) + 1
                n = max(1, fin - 16)
                for i in range(n + 1):
                    x = round(u + (sx - u) * i / n)
                    d.point((x, 16 + i), fill=(96, 74, 48) if i % 3 else (44, 32, 32))
                    d.point((x + 1, 16 + i), fill=(26, 18, 20))
            d.rectangle((u - 2, 13, u + 2, 17), fill=(112, 86, 50), outline=CONTORNO)
        # sombra en la pared: contacto y caida abajo a la derecha
        som = Image.new("L", img.size, 0)
        som.paste(Image.fromarray(alfa), (x0 + 3, y0 + 5))
        som = np.asarray(som.filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 255.0
        b = np.asarray(img, dtype=np.float32) * (1 - 0.62 * som[..., None])
        img.paste(Image.fromarray(b.clip(0, 255).astype(np.uint8)))
        img.paste(cuadro.convert("RGB"), (x0, y0), Image.fromarray(alfa))
        d = ImageDraw.Draw(img)
        if modelo == "honor":
            emblema(d, u, arriba + 2)
        # placa de laton, con rayas en vez de letras
        abajo = y0 + int(np.where(alfa[:, W // 2] > 0)[0][-1])
        pw = 15 if modelo == "honor" else 11
        d.rectangle((u - pw, abajo + 2, u + pw, abajo + 9), fill=(92, 70, 42), outline=CONTORNO)
        d.line((u - pw + 1, abajo + 3, u + pw - 1, abajo + 3), fill=(132, 104, 60))
        d.line((u - pw + 5, abajo + 5, u + pw - 5, abajo + 5), fill=(48, 34, 30))
        d.line((u - pw + 7, abajo + 7, u + pw - 8, abajo + 7), fill=(48, 34, 30))
        ys, xs = np.where(alfa > 0)
        cajas.append((x0 + xs.min(), min(13, arriba), x0 + xs.max(), abajo + 10))
    return cajas


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("orden", choices=["gen"])
    a.add_argument("quien", nargs="*")
    a.add_argument("--seeds", type=int, default=3)
    a.add_argument("--seed0", type=int, default=100)
    o = a.parse_args()
    gen(o.quien or list(QUIEN), o.seeds, o.seed0)
