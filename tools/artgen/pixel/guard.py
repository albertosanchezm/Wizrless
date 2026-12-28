"""Guardia de la Orden (referencia 2 de Alberto, con lanza en lugar de vara), dibujado a mano en codigo.

  python tools/artgen/pixel/guard.py
      -> art/pixel/guardia/guardia_G{1,2,3}.png (cuerpo sin el brazo de delante, celda 64x64, pies en la fila 63,
         es lo que mide el verificador), _brazo.png y _lanza.png (piezas aparte, como el brazo de Halbert),
         _con_lanza.png (montado) y _x4; docs/captures/guardia_variantes.png

La capucha sale de los pixeles del novicio retocado por Alberto (art/pixel/novicio_c/novicio_c_ref.png, filas
13-28: 16x22 como Halbert), recoloreada a gris verdoso; conserva su abertura, sus ojos y su nuca con borde negro.
El cuerpo se dibuja aqui siguiendo sus criterios: 4 tonos por tela con luz de frente y arriba, pliegues de 1 px,
contorno de 1 px salvo en los bordes del manto, que llevan su tono mas oscuro, y brillo en la tela granate.
- esclavina gris verdosa que cae sobre los hombros (la capucha), manto detras hasta las pantorrillas
- tunica azul pizarra bajo una sobretunica granate abierta por delante, cinturon, medallon dorado redondo con
  correa
- brazos negros, mano clara que agarra la lanza, botas negras con los pies separados
- lanza aparte: asta nudosa mas alta que el guardia, regaton de hierro, hoja de acero y un toque turquesa (su foco)
G1: fiel a la referencia. G2: mas armadura (hombrera, peto y grebas de acero). G3: jubon de cuero tachonado, brazal
y lanza de hoja ancha con gancho (alabarda corta), postura mas abierta.
(guard_gen.py genero bases con Flux; reducidas a 51 px salian embarradas y se descartaron como cuerpo.)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import check_proportions as cp  # noqa: E402

REF = ROOT / "art" / "pixel" / "novicio_c" / "novicio_c_ref.png"     # de Alberto: solo se lee
OUT = ROOT / "art" / "pixel" / "guardia"
SHEET = ROOT / "docs" / "captures" / "guardia_variantes.png"

OL = (22, 3, 19)
VOID = (12, 8, 16)
EYE = (236, 244, 240)
G = [(38, 50, 46), (62, 82, 72), (94, 118, 102), (138, 162, 140)]        # capucha y manto gris verdoso
G_EDGE = (24, 34, 32)                                                    # borde selectivo del manto
TUN = [(30, 34, 54), (50, 60, 90), (76, 90, 126), (110, 126, 164)]       # tunica azul pizarra
GRA = [(55, 4, 15), (98, 26, 42), (132, 40, 52), (129, 69, 82)]          # granate (oscuro y brillo de Alberto)
ORO = [(110, 74, 30), (170, 122, 50), (222, 178, 88)]
CUE = [(46, 30, 28), (78, 50, 38), (116, 78, 52), (150, 108, 72)]
NEG = [(30, 28, 36), (48, 46, 58), (70, 68, 84)]                         # brazos y botas
PIEL = [(150, 112, 92), (206, 170, 142), (236, 212, 186)]
ACE = [(66, 74, 88), (108, 118, 134), (160, 170, 186), (218, 224, 232)]
SAL = [(52, 140, 170), (120, 214, 236), (214, 248, 252)]
WOOD = [(52, 34, 26), (88, 58, 38), (124, 86, 54)]
IRON = [(52, 54, 64), (96, 100, 112)]

HAND = (44, 41)                                   # donde el puno de delante agarra el asta (celda)
FIST = [(43, 40, PIEL[1]), (44, 40, PIEL[2]), (45, 40, PIEL[2]), (46, 40, PIEL[1]), (43, 41, PIEL[0]),
        (44, 41, PIEL[1]), (45, 41, PIEL[2]), (46, 41, PIEL[1]), (44, 42, PIEL[0]), (45, 42, PIEL[0])]

# rampa del habito del novicio -> gris verdoso (la capucha de Alberto)
HOOD_MAP = {(40, 46, 78): G[0], (68, 82, 122): G[1], (106, 126, 170): G[2], (154, 174, 212): G[3]}


class Px:
    def __init__(self):
        self.a = np.zeros((64, 64, 4), np.uint8)
        self.keep_edge = np.zeros((64, 64), bool)     # pixeles de borde que no llevan contorno (manto)

    def p(self, x, y, c):
        if 0 <= x < 64 and 0 <= y < 64:
            self.a[y, x] = (*c, 255)

    def span(self, y, x0, x1, ramp, back=0.22, front=0.16):
        """fila de tela con volumen: espalda en sombra, frente con luz"""
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            self.p(x, y, ramp[1] if t < back else (ramp[3] if t > 1 - front and len(ramp) > 3 else ramp[2]))

    def get(self, x, y):
        return tuple(int(v) for v in self.a[y, x, :3]) if self.a[y, x, 3] else None


def hood(d):
    ref = np.asarray(Image.open(REF).convert("RGBA"))
    for y in range(13, 29):
        for x in range(64):
            if ref[y, x, 3]:
                c = tuple(int(v) for v in ref[y, x, :3])
                d.p(x, y, HOOD_MAP.get(c, c))


def draw(kind, arm=True):
    d = Px()
    wide = kind == "G3"
    # --- manto detras (de la esclavina a las pantorrillas), mas ancho abajo, dobladillo irregular
    for y in range(36, 58):
        x0 = 19 if y < 47 else (18 - (y - 47) // 2)
        x1 = 22 if y < 47 else 21
        for x in range(x0, x1 + 1):
            d.p(x, y, G[0] if x == x0 + 1 and y > 40 and y % 5 == 0 else G[1])
        d.keep_edge[y, x0] = True
    for x in (14, 17, 20):
        d.a[57, x] = 0
    # --- pierna y bota de atras
    bx = (18, 24) if wide else (20, 26)
    for y in range(55, 59):
        d.span(y, bx[0] + 1, bx[1] - 1, TUN[:3] + [TUN[2]])
    for y in range(59, 64):
        for x in range(bx[0], bx[1] + 1):
            d.p(x, y, NEG[0] if y == 63 or x == bx[0] else NEG[1])
    # --- pierna y bota de delante
    fx = (34, 41) if wide else (32, 39)
    for y in range(55, 59):
        d.span(y, fx[0] + 1, fx[1] - 2, TUN)
    for y in range(59, 64):
        x1 = fx[1] if y >= 61 else fx[1] - 2
        for x in range(fx[0], x1 + 1):
            c = NEG[1]
            if y == 63:
                c = NEG[0]
            elif y == 59 or (y == 61 and x >= x1 - 1):
                c = NEG[2]                         # luz en la cana y la puntera
            d.p(x, y, c)
    if kind == "G2":                              # grebas de acero
        for y in (59, 60):
            for x in range(bx[0], bx[1] + 1):
                d.p(x, y, ACE[0] if x == bx[0] else ACE[1])
            for x in range(fx[0], fx[1]):
                d.p(x, y, ACE[3] if x >= fx[1] - 2 else ACE[2])
    # --- sobretunica granate abierta por delante (como la referencia): granate a la espalda y en el borde
    # delantero, la tunica azul pizarra a la vista en la abertura
    for y in range(46, 57):
        x1 = 42 + (y - 46) // 6
        o0, o1 = 32 - (y - 46) // 5, 37 + (y - 46) // 4        # abertura, se abre hacia abajo
        for x in range(19, x1 + 1):
            if o0 <= x <= o1:
                t = (x - o0) / max(1, o1 - o0)
                c = TUN[1] if t < 0.3 else (TUN[3] if t > 0.8 else TUN[2])
            else:
                c = GRA[1] if x < 23 else GRA[2]
                if x == o0 - 1 or x == o1 + 1:
                    c = GRA[0]                      # canto de la abertura en sombra
                elif x == o0 - 2 or (x == x1 - 1 and y < 54):
                    c = GRA[3]                      # brillo de Alberto
            d.p(x, y, c)
    for y in range(47, 56):                       # pliegues del granate a la espalda
        d.p(24 + (y - 47) // 4, y, GRA[0])
        d.p(28, y, GRA[1])
    for x in range(19, 46):                       # bajo en sombra
        if d.get(x, 56) in GRA:
            d.p(x, 56, GRA[0])
    # --- torso (pecho y cintura)
    for y in range(36, 46):
        x0, x1 = (20, 39) if y < 41 else (20, 40)
        if kind == "G3":
            d.span(y, x0, x1, CUE)
        else:
            d.span(y, x0, x1, TUN)
    if kind != "G3":                              # sombra bajo la esclavina y pliegues verticales de la tunica
        for x in range(20, 40):
            d.p(x, 36, TUN[0])
        for y in range(37, 44):
            d.p(25, y, TUN[1]); d.p(26, y, TUN[3] if y < 41 else TUN[2])
            if y > 38:
                d.p(31, y, TUN[1])
    if kind == "G3":                              # tachuelas y bandolera
        for y in range(37, 44, 3):
            for x in range(23 + (y % 2), 40, 4):
                d.p(x, y, ORO[1])
        for i in range(9):
            d.p(38 - i * 2, 36 + i, CUE[0]); d.p(37 - i * 2, 36 + i, CUE[0])
    if kind == "G2":                              # peto de acero
        for y in range(36, 44):
            x0, x1 = 24 + (1 if y > 41 else 0), 39 - (1 if y > 41 else 0)
            for x in range(x0, x1 + 1):
                t = (x - x0) / (x1 - x0)
                d.p(x, y, ACE[1] if t < 0.3 else (ACE[3] if t > 0.75 and y < 40 else ACE[2]))
            d.p(x0, y, ACE[0])
    # cinturon con hebilla
    for y in (44, 45):
        for x in range(20, 41):
            d.p(x, y, CUE[1] if y == 45 else CUE[2])
    for x, y, c in ((36, 44, ORO[2]), (37, 44, ORO[1]), (36, 45, ORO[1]), (37, 45, ORO[0])):
        d.p(x, y, c)
    # --- esclavina: la capucha cae sobre los hombros (ancho 27), atras baja mas que delante
    cap = {29: (20, 40), 30: (19, 41), 31: (18, 42), 32: (18, 42), 33: (18, 42), 34: (18, 41), 35: (18, 37),
           36: (18, 31), 37: (18, 26)}
    for y, (x0, x1) in cap.items():
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            c = G[1] if t < 0.25 else (G[3] if t > 0.78 and y < 34 else G[2])
            if y == 29:
                c = G[0] if x < 36 else G[1]       # sombra de la capucha
            d.p(x, y, c)
        d.keep_edge[y, x0] = True
    for x in range(18, 43):                       # dobladillo: ultima fila de cada columna en sombra
        col = [y for y in cap if cap[y][0] <= x <= cap[y][1]]
        if col:
            d.p(x, max(col), G[0])
    for i in range(5):                            # pliegues de la esclavina (1 px, luz al lado)
        d.p(25 - i // 2, 31 + i, G[0]); d.p(26 - i // 2, 31 + i, G[3] if i < 2 else G[2])
        d.p(33 - i // 3, 31 + i, G[0])
    # medallon redondo con correa
    for (x, y) in ((35, 30), (35, 31), (34, 32), (34, 33), (33, 34), (33, 35)):
        d.p(x, y, CUE[1])
    disc = [".ooo.", "oOOXo", "oOXOo", "oXOOo", ".ooo."]
    col = {"o": ORO[0], "O": ORO[1], "X": ORO[2]}
    cx, cy = 32, 38
    for j, row in enumerate(disc):
        for i, ch in enumerate(row):
            if ch != ".":
                d.p(cx - 2 + i, cy - 2 + j, col[ch])
    if kind == "G2":                              # hombrera de acero sobre el hombro de delante
        pa = {29: (36, 39), 30: (35, 41), 31: (34, 42), 32: (34, 42), 33: (34, 41), 34: (35, 40)}
        for y, (x0, x1) in pa.items():
            for x in range(x0, x1 + 1):
                t = (x - x0) / max(1, x1 - x0)
                d.p(x, y, ACE[0] if y == 34 or t < 0.15 else (ACE[3] if t > 0.6 and y < 33 else ACE[2]))
        for x in range(35, 41):
            d.p(x, 32, ACE[1]) if x % 2 else None
    # --- brazo de delante (negro) hasta la mano que agarra la lanza
    for y in (range(35, 40) if arm else ()):      # brazo: cae junto al costado
        for x in range(36, 39):
            d.p(x, y, NEG[2] if x == 38 else (NEG[0] if x == 36 else NEG[1]))
    for y in ((40, 41) if arm else ()):           # antebrazo hacia delante, hasta el puno
        for x in range(36, 43):
            d.p(x, y, NEG[2] if y == 40 else NEG[1])
    if kind == "G3" and arm:                      # brazal
        for y in (40, 41):
            for x in range(39, 42):
                d.p(x, y, ACE[2] if x < 41 else ACE[3])
    for (x, y, c) in (FIST if arm else ()):
        d.p(x, y, c)
    hood(d)
    # --- contorno de 1 px; los bordes del manto llevan su tono mas oscuro (criterio de Alberto)
    o = d.a[..., 3] > 0
    body = o & ~np.all(d.a[..., :3] == OL, -1) & ~np.all(d.a[..., :3] == VOID, -1)
    p = np.pad(body, 1)
    ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~o
    near_keep = np.zeros_like(o)
    k = np.pad(d.keep_edge, 1)
    near_keep = (k[1:-1, 2:]) & ring              # pixel a la izquierda de un borde de manto
    a = d.a
    a[ring] = (*OL, 255)
    a[near_keep] = (*G_EDGE, 255)
    return Image.fromarray(a)


def spear(kind, length):
    """lanza vertical (pieza aparte): asta en la columna 5"""
    W = 11
    a = np.zeros((length, W, 4), np.uint8)
    cx = 5

    def p(x, y, c):
        if 0 <= x < W and 0 <= y < length:
            a[y, x] = (*c, 255)

    blade_h = 12 if kind != "G3" else 13
    for y in range(blade_h + 1, length - 3):     # asta nudosa: 2 px, luz a la derecha, nudos y ondulacion
        dx = 1 if (y // 11) % 3 == 1 else 0
        p(cx - 1 + dx, y, WOOD[1])
        p(cx + dx, y, WOOD[2] if y % 9 else WOOD[1])
        if y % 8 == 3:
            p(cx - 2 + dx, y, WOOD[0])
            p(cx + 1 + dx, y, WOOD[1])
    for y in range(length - 3, length):           # regaton
        p(cx - 1, y, IRON[0])
        p(cx, y, IRON[1])
    if kind != "G3":                              # hoja de laurel con nervio claro
        prof = [0, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 0]
        for y, hw in enumerate(prof):
            for x in range(cx - hw, cx + hw + 1):
                p(x, y, ACE[1] if x < cx else (ACE[2] if x > cx else ACE[3]))
            p(cx - hw, y, ACE[0])
    else:                                         # hoja ancha con filo hacia delante y gancho atras
        for y in range(0, 13):
            hw = 0 if y == 0 else (1 if y < 3 else 2)
            for x in range(cx - hw, cx + hw + 1):
                p(x, y, ACE[3] if x == cx else ACE[2])
            p(cx - hw, y, ACE[0])
        for y in range(4, 12):
            ext = [1, 2, 3, 3, 3, 3, 2, 1][y - 4]
            for x in range(cx + 3, cx + 3 + ext):
                p(x, y, ACE[2] if x < cx + 2 + ext else ACE[3])
        for y, x in ((6, cx - 3), (7, cx - 3), (7, cx - 4), (8, cx - 4)):
            p(x, y, ACE[1])
    yb = blade_h                                  # cubo de hierro con el toque turquesa
    p(cx - 1, yb, IRON[0]); p(cx, yb, IRON[1]); p(cx + 1, yb, IRON[0])
    p(cx - 1, yb + 1, SAL[0]); p(cx, yb + 1, SAL[2])
    o = a[..., 3] > 0
    pp = np.pad(o, 1)
    ring = (pp[:-2, 1:-1] | pp[2:, 1:-1] | pp[1:-1, :-2] | pp[1:-1, 2:]) & ~o
    a[ring] = (*OL, 255)
    return Image.fromarray(a), cx




def with_spear(body, spr, cx):
    """lanza delante del cuerpo, regaton en el suelo; la mano se repinta encima del asta"""
    top = 64 - spr.height
    pad_top = max(0, -top)
    out = Image.new("RGBA", (64 + 6, 64 + pad_top))
    out.alpha_composite(body, (0, pad_top))
    out.alpha_composite(spr, (HAND[0] - cx, pad_top + top))
    a = np.asarray(out).copy()
    for (x, y, c) in FIST:
        a[y + pad_top, x] = (*c, 255)
    for y in (40, 41):                            # contorno del puno por delante del asta
        a[y + pad_top, 47] = (*OL, 255)
    for x in (43, 44, 45, 46):
        a[39 + pad_top, x] = (*OL, 255)
    return Image.fromarray(a)


def sheet(items):
    hal = cp.first_frame(cp.HALBERT, (80, 72))
    hal = hal.crop(hal.getbbox())
    nov = Image.open(REF).convert("RGBA")
    nov = nov.crop(nov.getbbox())
    rows = [("Halbert", hal), ("Novicio C", nov)] + items
    K, gap, top, foot = 4, 16, 18, 8
    cw = max(f.width for _, f in rows) + gap
    Hh = max(f.height for _, f in rows) + top + foot
    Wd = cw * len(rows)
    mid = Image.open(ROOT / "assets" / "environment" / "claustro_px" / "bg_mid.png").convert("RGBA")
    wall = mid.resize((mid.width // 4, mid.height // 4), Image.NEAREST)
    small = Image.new("RGBA", (Wd, Hh), (58, 44, 40, 255))
    for x in range(0, Wd, wall.width):
        small.alpha_composite(wall, (x - 60, Hh - foot - wall.height + 120))
    small = Image.blend(small, Image.new("RGBA", small.size, (40, 30, 28, 255)), 0.25)
    sil = Image.new("RGBA", (Wd, Hh), (214, 204, 190, 255))
    floor = Hh - foot
    for i, (n, f) in enumerate(rows):
        x = i * cw + (cw - f.width) // 2
        small.alpha_composite(f, (x, floor - f.height))
        a = np.asarray(f).copy()
        a[a[..., 3] > 0] = (20, 16, 18, 255)
        sil.alpha_composite(Image.fromarray(a), (x, floor - f.height))
    big = small.resize((Wd * K, Hh * K), Image.NEAREST)
    bsil = sil.resize((Wd * K, Hh * K), Image.NEAREST)
    lines = [("cima 51", floor - 51), ("capucha 16", floor - 51 + 16), ("pecho", floor - 51 + 21),
             ("cintura", floor - 51 + 28), ("bajo", floor - 51 + 34), ("pies", floor)]
    for img, col in ((big, (250, 220, 160)), (bsil, (120, 80, 20))):
        d = ImageDraw.Draw(img)
        for txt, yy in lines:
            d.line([(0, yy * K), (Wd * K, yy * K)], fill=(240, 190, 90), width=1)
            d.text((4, yy * K - 12), txt, fill=col)
    d = ImageDraw.Draw(big)
    for i, (n, f) in enumerate(rows):
        d.text((i * cw * K + 50, 4), n, fill=(255, 245, 220))
    out = Image.new("RGB", (Wd * K, Hh * K * 2 + Hh * 2 + 30), (30, 24, 24))
    out.paste(big.convert("RGB"), (0, 0))
    out.paste(bsil.convert("RGB"), (0, Hh * K))
    ImageDraw.Draw(out).text((6, Hh * K * 2 + 4), "tamano real y x2:", fill=(230, 220, 200))
    out.paste(small.convert("RGB"), (6, Hh * K * 2 + 22))
    out.paste(small.resize((Wd * 2, Hh * 2), Image.NEAREST).convert("RGB"), (Wd + 20, Hh * K * 2 + 22))
    out.save(SHEET)
    print(SHEET, out.size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for name in ("G1", "G2", "G3"):
        # como Halbert: el brazo de delante (con el puno que agarra la lanza) es una pieza aparte y no se mide
        body = draw(name, arm=False)
        body.save(OUT / f"guardia_{name}.png")
        whole = draw(name, arm=True)
        wa, ba = np.asarray(whole).copy(), np.asarray(body)
        wa[(wa == ba).all(-1)] = 0
        Image.fromarray(wa).save(OUT / f"guardia_{name}_brazo.png")
        spr, cx = spear(name, 66)
        spr.save(OUT / f"guardia_{name}_lanza.png")
        full = with_spear(whole, spr, cx)
        full = full.crop(full.getbbox())
        full.save(OUT / f"guardia_{name}_con_lanza.png")
        full.resize((full.width * 4, full.height * 4), Image.NEAREST).save(OUT / f"guardia_{name}_x4.png")
        cp.report_novice([OUT / f"guardia_{name}.png"], plantilla=cp.GUARD_JSON)
        items.append((name, full))
    sheet(items)


if __name__ == "__main__":
    main()
