"""Guardia G3 de la Orden (elegido por Alberto el 23-12-2026), pulido y montado con su alabarda corta.

  python tools/artgen/pixel/guard_g3.py [--rehacer-ref]   (--rehacer-ref solo vale mientras el PNG no esta en git)
      -> art/pixel/guardia/guardia_ref_codigo.png  (el dibujo por codigo, se rehace siempre)
         art/pixel/guardia/guardia_ref.png         (solo si no existe: luego es de Alberto y NADIE lo escribe)
         art/pixel/guardia/guardia_ref_x4.png y docs/captures/guardia_G3_pulido.png

Lienzo 72 x 84, nativo y transparente, mirando a la derecha, pies en la fila 83 (cuerpo de 51 px: cima en la
fila 33) y la alabarda vertical en la mano de delante con el regaton en el suelo. Las animaciones
(guard_anims.py) salen de guardia_ref.png, no de este dibujo.

Sobre el G3 de guard.py: puno de cuatro pixeles que rodea el asta, antebrazo negro con contorno propio que se
separa del jubon, sobretunica granate abierta con bajo irregular de tela (y la tunica azul pizarra mas corta en
la abertura), piernas a la vista entre el bajo y las botas, postura abierta y manto que cae en pico detras:
de un vistazo, la alabarda alta y las piernas separadas lo distinguen del novicio (bloque de habito y baston
corto). Capucha del novicio retocado por Alberto en gris verdoso (16 px como Halbert) y sus criterios: borde del
manto en su tono mas oscuro, brillo granate, 4 tonos por tela.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_proportions as cp  # noqa: E402
import guard as g  # noqa: E402
from guard import ACE, CUE, G, G_EDGE, GRA, IRON, NEG, OL, ORO, PIEL, SAL, TUN, VOID, WOOD  # noqa: E402

OUT = g.OUT
REF = OUT / "guardia_ref.png"                 # fuente de verdad (Alberto puede retocarla): solo se crea si falta
CODE = OUT / "guardia_ref_codigo.png"
CAPTURE = g.ROOT / "docs" / "captures" / "guardia_G3_pulido.png"

W, H = 72, 84
OX, OY = 4, 20                                # celda del cuerpo (64x64) dentro del lienzo
SHAFT_X = 53                                  # columna del asta (lienzo)
GRIP_Y = 61                                   # fila del puno (lienzo)
BLADE_TOP = H - 66                            # la alabarda mide 66 px con el regaton en el suelo


class Canvas(g.Px):
    def __init__(self):
        self.a = np.zeros((H, W, 4), np.uint8)
        self.keep_edge = np.zeros((H, W), bool)

    def p(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.a[y, x] = (*c, 255)

    def q(self, x, y, c):
        """en coordenadas de la celda del cuerpo"""
        self.p(x + OX, y + OY, c)

    def qspan(self, y, x0, x1, ramp, back=0.22, front=0.16):
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            self.q(x, y, ramp[1] if t < back else (ramp[3] if t > 1 - front and len(ramp) > 3 else ramp[2]))

    def qget(self, x, y):
        return self.get(x + OX, y + OY)


def ring(a, keep=None, skip=(OL, VOID)):
    """contorno de 1 px alrededor de lo que no es ya contorno; junto a un borde de manto, su tono mas oscuro"""
    o = a[..., 3] > 0
    body = o.copy()
    for c in skip:
        body &= ~np.all(a[..., :3] == c, -1)
    p = np.pad(body, 1)
    r = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~o
    a[r] = (*OL, 255)
    if keep is not None:
        k = np.pad(keep, 1)
        a[(k[1:-1, 2:]) & r] = (*G_EDGE, 255)
    return a


# bajo irregular: cuanto cae cada columna por debajo de la fila 54 (sobretunica) -- tela, no regla
HEM = {19: 1, 20: 2, 21: 2, 22: 1, 23: 2, 24: 3, 25: 2, 26: 1, 27: 2, 28: 2, 29: 1, 30: 0,
       38: 1, 39: 2, 40: 1, 41: 2, 42: 3, 43: 2, 44: 1}


def body(arm=True):
    d = Canvas()
    # --- manto detras: cae en pico hacia atras hasta las pantorrillas, borde en su tono mas oscuro
    for y in range(36, 58):
        x0 = 19 if y < 46 else 17 - (y - 46) // 2
        if y >= 54:
            x0 += (y - 54)                        # el pico: se recoge abajo
        for x in range(x0, 23):
            c = G[1]
            if x == x0 + 1 and y > 40 and y % 4 == 1:
                c = G[0]                          # pliegue
            if y == 57 or (y >= 54 and x == x0):
                c = G[0]
            d.q(x, y, c)
        d.keep_edge[y + OY, x0 + OX] = True
    # --- piernas a la vista (calzas azul pizarra en sombra) y botas negras, pies separados
    legs = {"back": (19, 24), "front": (34, 40)}
    for y in range(54, 59):
        d.qspan(y, legs["back"][0] + 1, legs["back"][1] - 1, [TUN[0], TUN[0], TUN[1], TUN[1]])
        d.qspan(y, legs["front"][0] + 1, legs["front"][1] - 2, TUN)
    for y in range(59, 64):
        x0, x1 = legs["back"]
        for x in range(x0, x1 + 1):
            d.q(x, y, NEG[0] if y == 63 or x == x0 else NEG[1])
        x0, x1 = legs["front"]
        x1 = x1 + 1 if y >= 61 else x1 - 1
        for x in range(x0, x1 + 1):
            c = NEG[1]
            if y == 63:
                c = NEG[0]
            elif y == 59 or (y == 61 and x >= x1 - 1):
                c = NEG[2]                        # luz en la cana y la puntera
            d.q(x, y, c)
    for x in range(legs["back"][0], legs["back"][1] + 1):   # vuelta de la bota de atras
        d.q(x, 59, NEG[1] if x > legs["back"][0] else NEG[0])
    # --- tunica azul pizarra en la abertura (mas corta) y sobretunica granate abierta, bajo irregular
    for y in range(46, 57):
        x1 = 42 + (y - 46) // 4
        o0, o1 = 32 - (y - 46) // 5, 37 + (y - 46) // 4
        for x in range(19, x1 + 1):
            drop = HEM.get(x, 0)
            if o0 <= x <= o1:
                if y > 53:
                    continue                      # la tunica acaba antes: se ven las piernas
                t = (x - o0) / max(1, o1 - o0)
                c = TUN[1] if t < 0.3 else (TUN[3] if t > 0.8 else TUN[2])
                if y == 53:
                    c = TUN[0] if x % 2 else TUN[1]
            else:
                if y > 53 + drop:
                    continue
                c = GRA[1] if x < 23 else GRA[2]
                if x == o0 - 1 or x == o1 + 1:
                    c = GRA[0]
                elif x == o0 - 2 or (x == x1 - 1 and y < 52):
                    c = GRA[3]                    # brillo de Alberto
                if y == 53 + drop:
                    c = GRA[0]                    # dobladillo en sombra
            d.q(x, y, c)
    for y in range(47, 54):                       # pliegues del granate a la espalda
        d.q(24 + (y - 47) // 4, y, GRA[0])
        d.q(28, y, GRA[1])
    # --- jubon de cuero tachonado (pecho y cintura) con bandolera
    for y in range(36, 46):
        x0, x1 = (20, 39) if y < 41 else (20, 40)
        d.qspan(y, x0, x1, CUE)
    for y in range(37, 44, 3):
        for x in range(23 + (y % 2), 39, 4):
            d.q(x, y, ORO[1])
    for i in range(9):                            # bandolera del hombro de delante a la cadera de atras
        d.q(38 - i * 2, 36 + i, CUE[0])
        d.q(37 - i * 2, 36 + i, CUE[0])
        d.q(38 - i * 2, 35 + i, CUE[3]) if i % 3 == 0 else None
    for y in (44, 45):                            # cinturon con hebilla
        for x in range(20, 41):
            d.q(x, y, CUE[1] if y == 45 else CUE[2])
    for x, y, c in ((36, 44, ORO[2]), (37, 44, ORO[1]), (36, 45, ORO[1]), (37, 45, ORO[0])):
        d.q(x, y, c)
    # --- esclavina gris verdosa sobre los hombros
    cap = {29: (20, 40), 30: (19, 41), 31: (18, 42), 32: (18, 42), 33: (18, 42), 34: (18, 41), 35: (18, 37),
           36: (18, 31), 37: (18, 26)}
    for y, (x0, x1) in cap.items():
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            c = G[1] if t < 0.25 else (G[3] if t > 0.78 and y < 34 else G[2])
            if y == 29:
                c = G[0] if x < 36 else G[1]
            d.q(x, y, c)
        d.keep_edge[y + OY, x0 + OX] = True
    for x in range(18, 43):
        col = [y for y in cap if cap[y][0] <= x <= cap[y][1]]
        if col:
            d.q(x, max(col), G[0])
    for i in range(5):
        d.q(25 - i // 2, 31 + i, G[0]); d.q(26 - i // 2, 31 + i, G[3] if i < 2 else G[2])
        d.q(33 - i // 3, 31 + i, G[0])
    for (x, y) in ((35, 30), (35, 31), (34, 32), (34, 33), (33, 34), (33, 35)):   # correa y medallon
        d.q(x, y, CUE[1])
    disc = [".ooo.", "oOOXo", "oOXOo", "oXOOo", ".ooo."]
    col = {"o": ORO[0], "O": ORO[1], "X": ORO[2]}
    for j, row in enumerate(disc):
        for i, ch in enumerate(row):
            if ch != ".":
                d.q(30 + i, 36 + j, col[ch])
    # capucha del novicio de Alberto en gris verdoso (filas 13-28 de su celda)
    ref = np.asarray(Image.open(g.REF).convert("RGBA"))
    for y in range(13, 29):
        for x in range(64):
            if ref[y, x, 3]:
                c = tuple(int(v) for v in ref[y, x, :3])
                d.q(x, y, g.HOOD_MAP.get(c, c))
    a = ring(d.a, d.keep_edge)
    if arm:
        a = with_arm(a)
    return a


def halberd():
    """alabarda corta (pieza aparte), vertical: asta nudosa, regaton, hoja ancha hacia delante con gancho atras y
    el toque turquesa de la Sal en el cubo. Devuelve la imagen del lienzo entero."""
    a = np.zeros((H, W, 4), np.uint8)
    cx, top = SHAFT_X, BLADE_TOP

    def p(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            a[y, x] = (*c, 255)

    for y in range(top + 14, H - 3):
        dx = 1 if ((y - top) // 11) % 3 == 1 else 0
        p(cx - 1 + dx, y, WOOD[1])
        p(cx + dx, y, WOOD[2] if (y - top) % 9 else WOOD[1])
        if (y - top) % 8 == 3:
            p(cx - 2 + dx, y, WOOD[0])
            p(cx + 1 + dx, y, WOOD[1])
    for y in range(H - 3, H):
        p(cx - 1, y, IRON[0])
        p(cx, y, IRON[1])
    for y in range(0, 13):                        # punta y hoja central
        hw = 0 if y == 0 else (1 if y < 3 else 2)
        for x in range(cx - hw, cx + hw + 1):
            p(x, top + y, ACE[3] if x == cx else ACE[2])
        p(cx - hw, top + y, ACE[0])
    for y in range(4, 12):                        # filo ancho hacia delante
        ext = [1, 2, 3, 4, 4, 3, 2, 1][y - 4]
        for x in range(cx + 3, cx + 3 + ext):
            p(x, top + y, ACE[3] if x == cx + 2 + ext else ACE[2])
        p(cx + 3, top + y, ACE[1])
    for y, x in ((6, cx - 3), (7, cx - 3), (7, cx - 4), (8, cx - 4), (8, cx - 5)):   # gancho atras
        p(x, top + y, ACE[1])
    p(cx - 1, top + 13, IRON[0]); p(cx, top + 13, IRON[1]); p(cx + 1, top + 13, IRON[0])
    p(cx - 1, top + 14, SAL[0]); p(cx, top + 14, SAL[2]); p(cx + 1, top + 14, SAL[1])
    return ring(a, skip=(OL,))


def arm_layer():
    """brazo de delante (pieza aparte): cae junto al costado y el antebrazo va hacia delante hasta el puno"""
    a = np.zeros((H, W, 4), np.uint8)

    def p(x, y, c):
        a[y, x] = (*c, 255)
    for y in range(35 + OY, 40 + OY):
        for x in range(36 + OX, 39 + OX):
            p(x, y, NEG[2] if x == 38 + OX else (NEG[0] if x == 36 + OX else NEG[1]))
    for y in (40 + OY, 41 + OY):
        for x in range(37 + OX, SHAFT_X - 1):
            p(x, y, NEG[2] if y == 40 + OY else NEG[1])
    for y in (40 + OY, 41 + OY):                  # brazal de acero
        for x in range(43 + OX, 46 + OX):
            p(x, y, ACE[2] if x < 45 + OX else ACE[3])
    for (x, y, c) in fist():
        p(x, y, c)
    return ring(a, skip=(OL,))


def fist():
    """puno de 4 px que rodea el asta: nudillos claros por delante del asta, pulgar por detras"""
    x, y = SHAFT_X, GRIP_Y
    return [(x - 2, y - 1, PIEL[0]), (x - 1, y - 1, PIEL[1]), (x, y - 1, PIEL[2]), (x + 1, y - 1, PIEL[1]),
            (x - 2, y, PIEL[0]), (x - 1, y, PIEL[1]), (x, y, PIEL[2]), (x + 1, y, PIEL[2]),
            (x - 1, y + 1, PIEL[0]), (x, y + 1, PIEL[1])]


def over(dst, src):
    m = src[..., 3] > 0
    dst = dst.copy()
    dst[m] = src[m]
    return dst


def with_arm(a):
    return a


def assemble():
    b = body()
    hal = halberd()
    arm = arm_layer()
    full = over(over(b, hal), arm)
    return b, hal, arm, full


def sheet(full, body_only):
    hal = cp.first_frame(cp.HALBERT, (80, 72))
    hal = hal.crop(hal.getbbox())
    nov = Image.open(g.REF).convert("RGBA")
    nov = nov.crop(nov.getbbox())
    old = Image.open(OUT / "guardia_G3_con_lanza.png").convert("RGBA")
    items = [("Halbert", hal), ("Novicio", nov), ("G3 antes", old.crop(old.getbbox())),
             ("G3 pulido", full.crop(full.getbbox()))]
    K = 4
    cw = max(i.width for _, i in items) + 14
    Hh = max(i.height for _, i in items) + 22
    small = Image.new("RGBA", (cw * len(items), Hh), (58, 44, 40, 255))
    sil = Image.new("RGBA", small.size, (214, 204, 190, 255))
    for n, (name, im) in enumerate(items):
        x = n * cw + (cw - im.width) // 2
        small.alpha_composite(im, (x, Hh - 4 - im.height))
        s = np.asarray(im).copy()
        s[s[..., 3] > 0] = (20, 16, 18, 255)
        sil.alpha_composite(Image.fromarray(s), (x, Hh - 4 - im.height))
    big = small.resize((small.width * K, Hh * K), Image.NEAREST)
    bs = sil.resize((small.width * K, Hh * K), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for n, (name, _) in enumerate(items):
        d.text((n * cw * K + 8, 6), name, fill=(255, 240, 210))
    out = Image.new("RGB", (big.width, Hh * K * 2 + Hh * 2 + 20), (30, 24, 24))
    out.paste(big.convert("RGB"), (0, 0))
    out.paste(bs.convert("RGB"), (0, Hh * K))
    out.paste(small.convert("RGB"), (6, Hh * K * 2 + 10))
    out.paste(small.resize((small.width * 2, Hh * 2), Image.NEAREST).convert("RGB"),
              (small.width + 20, Hh * K * 2 + 10))
    out.save(CAPTURE)
    print(CAPTURE, out.size)


def main():
    b, hal, arm, full = assemble()
    im = Image.fromarray(full)
    im.save(CODE)
    Image.fromarray(b).save(OUT / "guardia_G3_cuerpo.png")
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", str(REF)], cwd=g.ROOT,
                             capture_output=True).returncode == 0
    if REF.exists() and not ("--rehacer-ref" in sys.argv and not tracked):
        print("guardia_ref.png ya existe: no se toca (es la fuente de verdad)")
    else:
        im.save(REF)
        print("creado", REF)
    im.resize((W * 4, H * 4), Image.NEAREST).save(OUT / "guardia_ref_x4.png")
    # verificador: el cuerpo sin la alabarda ni el brazo de delante (como Halbert), en celda 64x64
    cell = Image.fromarray(b).crop((OX, OY, OX + 64, OY + 64))
    cell.save(OUT / "tmp_zonas" / "g3_cuerpo_celda.png") if (OUT / "tmp_zonas").exists() else None
    cp.report_novice([OUT / "guardia_G3_cuerpo.png"], plantilla=cp.GUARD_JSON)
    sheet(im, b)


if __name__ == "__main__":
    main()
