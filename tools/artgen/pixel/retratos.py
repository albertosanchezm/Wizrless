"""Retratos de dialogo (bustos de 72x72 a pixel nativo) de Halbert y Devium.

Dibujados aqui a mano en codigo (formas, 4 tonos por material, luz desde arriba a la izquierda, contorno de 1 px),
no ampliando los sprites. Paletas tomadas de los sprites del juego (Halbert: halbert_idle; Devium de hielo:
art/pixel/devium/devium_hielo_ref.png).

Escribe los PNG editables en art/pixel/retratos/ SOLO si no existen (se pueden retocar a mano: este script no los
sobrescribe; --rehacer los rehace a proposito) y despues los copia tal cual a assets/ui/retratos/, que es lo que lee
el juego (Dialogo.portrait_tex). Tambien una hoja de muestra x4 en docs/captures/retratos_hoja.png.

  halbert_normal.png   Halbert, mirando a la derecha; los ojos van aparte, en blanco: halbert_ojos.png (el juego
                       los tine del color de su alma)
  devium_normal.png    Devium sereno, mirando a la izquierda (intro)
  devium_vencido.png   Devium de rodillas, vencido (decision)

python tools/artgen/pixel/retratos.py [--rehacer]
"""
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "retratos"
GAME = ROOT / "assets" / "ui" / "retratos"
S = 72
LIGHT = np.array([-0.55, -0.83])   # luz desde arriba a la izquierda


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


class Canvas:
    def __init__(self):
        self.mat = np.zeros((S, S), np.int16)   # 0 = vacio
        self.pal = {}                           # material -> 4 tonos (oscuro..claro)
        self.flat = set()                       # materiales sin sombreado (ojos, interior de la capucha)
        self.bias = {}                          # material -> desplazamiento de tono
        self.out = hexc("#0e0a16")

    def material(self, mid, tones, flat=False, bias=0.0):
        self.pal[mid] = [hexc(t) for t in tones]
        if flat:
            self.flat.add(mid)
        self.bias[mid] = bias

    def poly(self, mid, pts):
        im = Image.new("L", (S, S), 0)
        ImageDraw.Draw(im).polygon(pts, fill=255)
        self.mat[np.array(im) > 0] = mid

    def ellipse(self, mid, box):
        im = Image.new("L", (S, S), 0)
        ImageDraw.Draw(im).ellipse(box, fill=255)
        self.mat[np.array(im) > 0] = mid

    def pixels(self, mid, pts):
        for x, y in pts:
            if 0 <= x < S and 0 <= y < S:
                self.mat[y, x] = mid

    def render(self, outline=True):
        img = np.zeros((S, S, 4), np.uint8)
        solid = self.mat > 0
        for mid, tones in self.pal.items():
            m = self.mat == mid
            if not m.any():
                continue
            if mid in self.flat:
                img[m] = tones[-1]
                continue
            # normal aproximada: gradiente de la mascara suavizada (hacia fuera), mas el volumen del conjunto
            soft = ndimage.gaussian_filter(m.astype(float), 2.2)
            whole = ndimage.gaussian_filter(solid.astype(float), 4.0)
            gy, gx = np.gradient(soft * 0.6 + whole * 0.4)
            nx, ny = -gx, -gy
            ln = np.hypot(nx, ny) + 1e-6
            lit = (nx * LIGHT[0] + ny * LIGHT[1]) / ln
            edge = ndimage.distance_transform_edt(m)
            v = 1.6 + lit * 1.3 + self.bias[mid]
            v = np.where(edge <= 1.0, v - 0.9, v)          # el borde de cada pieza, un tono mas oscuro
            idx = np.clip(np.round(v), 0, 3).astype(int)
            for t in range(4):
                img[m & (idx == t)] = tones[t]
        if outline:
            # contorno de 1 px por fuera de la silueta
            grown = ndimage.binary_dilation(solid, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
            ring = grown & ~solid
            img[ring] = self.out
        return Image.fromarray(img, "RGBA").copy()


# ---------------------------------------------------------------- Halbert
H_HOOD = ["#291441", "#3c2468", "#583696", "#754dbf"]
H_CAPE = ["#2d1e33", "#4e2d40", "#6b3557", "#854264"]
H_TRIM = ["#3b2523", "#8a5644", "#a8705a", "#cf8673"]
H_ROBE = ["#1e0f30", "#2e1a4c", "#432a70", "#583696"]


def halbert():
    c = Canvas()
    c.out = hexc("#160313")
    c.material(1, H_CAPE)
    c.material(2, H_ROBE, bias=-0.3)
    c.material(3, H_TRIM, bias=0.2)
    c.material(4, H_HOOD, bias=0.3)
    c.material(5, ["#0d0812"] * 4, flat=True)        # rostro en sombra
    c.material(6, ["#1c1028"] * 4, flat=True)        # borde interior de la capucha
    # capa granate, rota por abajo y por detras
    c.poly(1, [(4, 71), (6, 60), (12, 52), (22, 47), (50, 47), (60, 52), (66, 60), (68, 71),
               (61, 71), (58, 66), (54, 71), (20, 71), (16, 65), (12, 71)])
    # tunica violeta delante (cierre)
    c.poly(2, [(30, 52), (48, 50), (52, 71), (28, 71)])
    # bufanda / ribete de cobre al cuello
    c.poly(3, [(18, 50), (28, 46), (44, 45), (56, 48), (58, 52), (46, 51), (30, 53), (20, 55)])
    c.poly(3, [(44, 52), (49, 51), (52, 62), (48, 64)])          # cae por delante
    # capucha: punta hacia atras y arriba (izquierda), cae sobre los hombros
    c.poly(4, [(12, 42), (9, 31), (10, 20), (12, 11), (15, 3), (20, 4), (28, 4), (43, 4), (52, 9), (57, 18), (59, 29),
               (58, 40), (54, 47), (44, 50), (28, 51), (18, 48)])
    # abertura de la cara, de tres cuartos hacia la derecha
    c.ellipse(6, (33, 15, 59, 45))
    c.ellipse(5, (36, 17, 59, 44))
    c.poly(4, [(58, 13), (61, 24), (60, 40), (57, 46), (56, 30)])   # borde delantero de la capucha
    img = c.render()
    px = img.load()
    # luz en el filo de la capucha (arriba a la izquierda)
    for (x, y) in [(15, 5), (15, 6), (14, 7), (21, 6), (22, 6), (23, 6), (24, 6), (32, 6), (33, 6), (34, 6),
                   (35, 5), (36, 5), (11, 22), (11, 23), (10, 26), (10, 27)]:
        if px[x, y][3]:
            px[x, y] = hexc("#9a76dc")
    eyes = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    e = eyes.load()
    # dos ojos grandes mirando a la derecha (como en el sprite); el lejano algo mas estrecho. La pupila oscura
    # queda en el retrato y fuera de la capa de ojos (que se tine del color del alma)
    for (x0, w) in [(40, 6), (51, 5)]:
        y0 = 26
        for dy in range(5):
            for dx in range(w):
                if (dx in (0, w - 1)) and dy in (0, 4):
                    continue
                if dx >= w - 2 and 1 <= dy <= 3:
                    px[x0 + dx, y0 + dy] = hexc("#0d0812")   # pupila
                    continue
                e[x0 + dx, y0 + dy] = (255, 255, 255, 255)
    return img, eyes


# ---------------------------------------------------------------- Devium de hielo
D_ROBE = ["#1a1e40", "#283264", "#3c508a", "#4e6094"]
D_HOOD = ["#141836", "#222a58", "#34467e", "#4e6094"]
D_ICE = ["#7696ce", "#aaccee", "#d6ecfc", "#f6fcff"]
D_FROST = ["#7e9cc8", "#aaccee", "#c4d4f0", "#eefcff"]
D_BROOCH = ["#461a30", "#68263e", "#923a48", "#b05c60"]


def devium(vencido=False):
    c = Canvas()
    c.out = hexc("#0e0c24")
    dy = 7 if vencido else 0          # vencido: la cabeza cae y los hombros se hunden
    c.material(1, D_ROBE)
    c.material(2, D_HOOD, bias=0.2)
    c.material(3, D_ICE, bias=0.4 if not vencido else -0.2)
    c.material(4, D_FROST, bias=0.3)
    c.material(5, D_BROOCH, bias=0.1 if not vencido else -0.5)
    c.material(6, ["#080716"] * 4, flat=True)     # rostro en sombra
    c.material(7, ["#141230"] * 4, flat=True)
    # hombros y manto (mirando a la izquierda: el lado de la cara es el izquierdo)
    c.poly(1, [(4, 71), (6, 58), (14, 50 + dy // 2), (30, 46 + dy), (52, 46 + dy), (62, 52 + dy // 2), (68, 62),
               (68, 71)])
    # escarcha en los hombros
    c.poly(4, [(10, 55 + dy // 2), (16, 50 + dy // 2), (24, 48 + dy), (22, 53 + dy), (15, 56 + dy // 2)])
    c.poly(4, [(54, 49 + dy), (62, 53 + dy // 2), (64, 58), (58, 56), (55, 53 + dy)])
    # carambanos que cuelgan del borde del manto
    for x in (12, 20, 52, 60):
        c.poly(4, [(x, 56 + dy // 2), (x + 3, 56 + dy // 2), (x + 1, 61 + dy // 2)])
    # cuernos de cristal curvos (detras de la capucha): salen hacia fuera y suben a una punta
    hx = 0 if not vencido else 1
    c.poly(3, [(28 + hx, 15 + dy), (22, 14 + dy), (16, 11 + dy), (12, 6 + dy), (12, 1 + dy), (15, 5 + dy),
               (19, 8 + dy), (24, 10 + dy), (29, 11 + dy)])
    c.poly(3, [(44 - hx, 15 + dy), (50, 14 + dy), (56, 11 + dy), (60, 6 + dy), (60, 1 + dy), (57, 5 + dy),
               (53, 8 + dy), (48, 10 + dy), (43, 11 + dy)])
    # capucha
    c.poly(2, [(16, 26 + dy), (20, 15 + dy), (30, 10 + dy), (42, 10 + dy), (52, 16 + dy), (56, 28 + dy),
               (56, 42 + dy), (50, 50 + dy), (28, 51 + dy), (18, 46 + dy), (15, 36 + dy)])
    # abertura de la cara, de tres cuartos hacia la izquierda
    c.ellipse(7, (15, 21 + dy, 42, 49 + dy))
    c.ellipse(6, (15, 23 + dy, 39, 48 + dy))
    c.poly(2, [(15, 20 + dy), (12, 30 + dy), (13, 42 + dy), (17, 48 + dy), (16, 32 + dy)])
    # escarcha en el borde de la capucha
    c.pixels(4, [(x, 11 + dy + (x % 3 == 0)) for x in range(28, 46)])
    # broche rojo apagado
    c.ellipse(5, (33, 53 + dy, 41, 61 + dy))
    img = c.render()
    px = img.load()
    # ojos blanco-cian: serenos (ovalados) o vencidos (entornados, mas apagados)
    eye = hexc("#d6ecfc") if not vencido else hexc("#96a6d6")
    core = hexc("#f6fcff") if not vencido else hexc("#aaccee")
    for (x0, w) in [(21, 5), (31, 4)]:
        y0 = 32 + dy
        rows = [range(1, w - 1), range(0, w), range(1, w - 1)] if not vencido else [range(0, w), range(1, w - 1)]
        if vencido:
            y0 += 1
        for r, xs in enumerate(rows):
            for dx in xs:
                px[x0 + dx, y0 + r] = eye
        px[x0 + w // 2, y0 + (1 if not vencido else 0)] = core
    # brillo del broche
    px[35, 55 + dy] = hexc("#e08a8e") if not vencido else hexc("#923a48")
    if vencido:
        # grietas en los cuernos: el hielo se apaga
        for (x, y) in [(17, 6), (18, 7), (19, 9), (52, 7), (51, 9), (51, 10)]:
            if px[x, y + dy][3]:
                px[x, y + dy] = hexc("#4e6094")
    return img


def main():
    force = "--rehacer" in sys.argv
    ART.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    h, eyes = halbert()
    made = {
        "halbert_normal.png": h,
        "halbert_ojos.png": eyes,
        "devium_normal.png": devium(False),
        "devium_vencido.png": devium(True),
    }
    for name, im in made.items():
        p = ART / name
        if force or not p.exists():
            im.save(p)
            print("escrito", p.relative_to(ROOT))
        else:
            print("se conserva (retocado a mano o ya hecho)", p.relative_to(ROOT))
    for name in made:
        shutil.copyfile(ART / name, GAME / name)
    # hoja de muestra x4 sobre el pergamino del cuadro
    keys = ["halbert_normal.png", "devium_normal.png", "devium_vencido.png"]
    sheet = Image.new("RGBA", (len(keys) * (S + 8) + 8, S + 16), hexc("#c9ae7c"))
    for i, k in enumerate(keys):
        im = Image.open(ART / k).convert("RGBA")
        if k.startswith("halbert"):
            e = Image.open(ART / "halbert_ojos.png").convert("RGBA")
            tint = Image.new("RGBA", e.size, hexc("#d8d8e0"))
            im.paste(tint, (0, 0), e)
        sheet.alpha_composite(im, (8 + i * (S + 8), 8))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(ROOT / "docs" / "captures" / "retratos.png")


if __name__ == "__main__":
    main()
