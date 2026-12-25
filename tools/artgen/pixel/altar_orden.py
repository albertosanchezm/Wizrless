"""Altar de la Orden (punto de guardado normal): dormido, encendido, roto y la animacion de rotura.
Usa las piezas de altar.py. Uso: python altar_orden.py SALIDA"""
import sys
from altar import *
CAL  = [hx(c) for c in ("3a2626", "5c4a36", "7d6a50", "a08e70", "ccaa80", "eedcb0")]     # piedra clara de la Escuela
LINO = [hx(c) for c in ("5c4a36", "a08e70", "c2ae88", "d9c294", "eedcb0", "fff3d6")]
CERA, LUZ_ = hx("eedcb0"), hx("fff3d6")
CX = 56

def disco(on, t, clavos, grieta=0, brasa=0):
    """disco de los Siete Fundadores, con los clavos encendidos que se pidan"""
    s = Altar(); cy = 53
    s.eli(CX - 21, cy - 21, CX + 21, cy + 21, CAL, vol=5, grano=.03, seed=3)
    s.eli(CX - 15, cy - 15, CX + 15, cy + 15, CAL, vol=2, base=-.22, seed=4)
    for a in range(0, 360, 3): s.px(CX + 9 * math.cos(math.radians(a)), cy + 9 * math.sin(math.radians(a)), ORO[4 if on else 2])
    s.eli(CX - 3, cy - 3, CX + 3, cy + 3, ORO, vol=3, base=.05 if on else -.1)
    for k in range(7):
        a = math.radians(-90 + k * 360 / 7); x, y = round(CX + 18 * math.cos(a)), round(cy + 18 * math.sin(a))
        viva = k < clavos
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): s.px(x + dx, y + dy, (LUZ_ if dx == 0 or dy == 0 else ORO[4]) if viva else (ORO[2] if dx == dy == 0 else CAL[0]))
        if viva and math.sin(t * 6.28 + k * 2) > .2: s.px(x, y - 2, ORO[5])
    if grieta:
        g = [(CX + 3, cy - 22), (CX - 1, cy - 14), (CX + 4, cy - 7), (CX - 2, cy), (CX + 3, cy + 8), (CX - 1, cy + 15), (CX + 2, cy + 22)]
        n = max(2, math.ceil(len(g) * grieta)); s.linea(g[:n], BRASA[4 if brasa else 0]); s.linea([(x + 1, y) for x, y in g[:n]], BRASA[2] if brasa else K)
    return s

def vela(s, x, y, h, viva, t):
    for j in range(h):
        for i in range(3): s.px(x + i, y - j, CERA if i == 2 else hx("d9c294") if i else hx("a08e70"))
    for j in range(h):
        s.px(x - 1, y - j, K); s.px(x + 3, y - j, K)
    if viva:
        o = 1 if math.sin(t * 6.28 + x) > .3 else 0
        for j, c in ((1, ORO[4]), (2, LUZ_), (3, LUZ_), (4, ORO[5])): s.px(x + 1 + (o if j == 4 else 0), y - h - j + 1, c)
        s.px(x + 2, y - h - 1, ORO[5])
    else: s.px(x + 1, y - h, K)

def cuerpo(s, viva, t, roto=False, velas=True):
    s.rect(CX - 36, 108, CX + 36, GY, CAL, vol=3, base=-.12, grano=.05, seed=2)
    s.rect(CX - 27, 82, CX + 27, 107, CAL, vol=6, base=-.12, grano=.04, seed=6)
    for q in (1, -1):
        s.rect(CX + q * 23 - 3, 82, CX + q * 23 + 3, 107, CAL, vol=3, base=-.02)
    s.rect(CX - 32, 76, CX + 32, 81, CAL, vol=2, base=.02, grano=.03, seed=9)
    pano = [(CX - 13, 76), (CX + 13, 76), (CX + 13, 99), (CX, 104), (CX - 13, 99)]
    if roto: pano = [(CX - 13, 76), (CX + 13, 76), (CX + 13, 86), (CX + 8, 91), (CX + 5, 87), (CX + 1, 97), (CX - 4, 93), (CX - 8, 102), (CX - 13, 98)]
    s.poly(pano, LINO, vol=3, base=-.05 if viva else -.2)
    s.linea([(CX - 11, 77), (CX - 11, 97)], ORO[3])
    if not roto:
        s.linea([(CX + 11, 77), (CX + 11, 97)], ORO[3])
        for a in range(0, 360, 12): s.px(CX + 5 * math.cos(math.radians(a)), 88 + 5 * math.sin(math.radians(a)), ORO[3])
        s.px(CX, 88, ORO[3])
    if velas:
        for x, h in ((-30, 9), (-25, 6), (22, 6), (27, 9)): vela(s, CX + x, 75, h, viva, t)

def entero(on, t=0, clavos=None, grieta=0, brasa=0, dx=0):
    s = disco(on, t, 7 * on if clavos is None else clavos, grieta, brasa)
    if dx: s.c = np.roll(s.c, dx, 1)
    cuerpo(s, bool(on), t); return s.img()

def mitad(im, lado):
    a = np.array(im); cy = 53; g = [(3, -22), (-1, -14), (4, -7), (-2, 0), (3, 8), (-1, 15), (2, 22)]
    for y in range(H):
        d = max(-22, min(22, y - cy)); x = CX + np.interp(d, [p[1] for p in g], [p[0] for p in g])
        xs = np.arange(W); a[y, (xs > x) if lado < 0 else (xs <= x), 3] = 0
    return Image.fromarray(a, "RGBA")

def roto(u=1.0, t=0, humo=False):
    """u: caida de la mitad derecha, de 0 a 1"""
    d = disco(0, 0, 0).img(); iz, de = mitad(d, -1), mitad(d, 1)
    fondo = Image.new("RGBA", (W, H)); fondo.alpha_composite(iz.rotate(5 * min(1, u * 2), resample=0, center=(CX, 74)))
    s = Altar(); s.c = np.array(fondo); cuerpo(s, False, 0, roto=u > .3, velas=False)
    for x, h in ((-30, 9), (-25, 4)): vela(s, CX + x, 75, h, False, 0)
    if u <= .4:
        for x, h in ((22, 6), (27, 9)): vela(s, CX + x, 75, h, False, 0)
    out = s.img(); v = u * u
    r = de.rotate(-68 * v, resample=0, center=(CX + 8, 60)); out.alpha_composite(Image.new("RGBA", (W, H)))
    capa = Image.new("RGBA", (W, H)); capa.paste(r, (round(18 * u), round(41 * v)), r)
    a = np.array(capa); a[GY + 1:, :, 3] = 0; out.alpha_composite(Image.fromarray(a, "RGBA"))
    s = Altar(); s.c = np.array(out)
    if u >= 1:
        for x, w, h in ((-34, 5, 3), (4, 6, 4), (17, 4, 3)): s.poly([(CX + x, GY), (CX + x + 1, GY - h), (CX + x + w - 1, GY - h + 1), (CX + x + w, GY)], CAL, vol=2, base=-.1)
        c = BRASA[3] if humo else BRASA[1]
        s.linea([(CX - 4, 76), (CX - 1, 82), (CX - 5, 88), (CX, 95), (CX - 3, 101), (CX + 1, 107)], K); s.linea([(CX - 3, 76), (CX, 82), (CX - 4, 88), (CX + 1, 95), (CX - 2, 101), (CX + 2, 107)], c)
    return s.img()

def rompe(i, n=18):
    """prende, tiembla, una grieta de brasa lo parte, y la mitad del disco cae"""
    if i < 4: return entero(1, i / 8, clavos=(i + 1) * 2 - 1)
    if i < 9: return entero(1, i / 8, clavos=7 if i % 2 else 3, grieta=(i - 3) / 5, brasa=1, dx=(-1, 1)[i % 2])
    if i == 9: return entero(0, 0, clavos=0, grieta=1, brasa=1)
    u = min(1, (i - 9) / 5); im = roto(u, humo=i < 17); s = Altar(); s.c = np.array(im); R = random.Random(9)
    for k in range(38):
        a, v = R.uniform(-2.9, -.2), R.uniform(8, 38); p = (i - 9) / 8; x, y = CX + math.cos(a) * v * p * 1.5, 56 + math.sin(a) * v * p + 62 * p * p
        if y < GY: s.px(x, y, R.choice((CAL[3], CAL[2], CAL[4], BRASA[3])))
    return s.img()

if __name__ == "__main__":
    out = sys.argv[1] + "/orden"; os.makedirs(out, exist_ok=True)
    tira([entero(0)]).save(out + "/altar_orden_dormido.png"); tira([entero(1, i / 8) for i in range(8)]).save(out + "/altar_orden_encendido.png")
    tira([rompe(i) for i in range(18)]).save(out + "/altar_orden_rompe.png"); tira([roto()]).save(out + "/altar_orden_roto.png")
