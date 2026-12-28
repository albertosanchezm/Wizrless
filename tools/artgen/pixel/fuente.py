"""Fuente helada del Patio (arena de Devium): tres variantes en pixel art nativo (16 px por casilla).

  F1  tres tazas superpuestas con cascadas heladas y remate de cristal
  F2  hechicero fundador de piedra, encapuchado y sin rostro, alzando un baculo del que brota el hielo
  F3  aguja gotica con arbotantes y gargolas cuyos chorros se helaron

Jugabilidad: el pilon conserva el bloque solido de siempre (data/levels/descenso_fuente.json, [266,40,274,42]:
8 x 2 casillas = 128 x 32 px) y su cara de arriba es lo unico pisable. Todo lo que crece por encima es decorado
sin colision, detras de los personajes y con menos contraste y brillo, para no confundirse con una plataforma.

Cada variante sale en dos capas que el juego monta juntas (level.gd):
  fuente_<v>_pilon.png  el pilon (128 x 40: 8 px de borde helado por encima de la cara pisable), z 0
  fuente_<v>_alto.png   lo de encima (128 x ALTO, apagado), z -8, con los pies en la cara pisable
y una vista entera sin apagar en art/pixel/fuente/fuente_<v>.png.

Originales en art/pixel/fuente/ (se escriben solo si no existen: se pueden retocar a mano; --rehacer los rehace)
y versiones de juego x4 en assets/environment/claustro_px/ (copiadas de los originales).
Lamina: docs/captures/fuente_variantes.png (la actual y F1-F3 a la misma escala, con Halbert al lado).

python tools/artgen/pixel/fuente.py [--rehacer]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import castle_palette as CP

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "fuente"
GAME = ROOT / "assets" / "environment" / "claustro_px"
W = 128
ALTO = 120             # alto de la parte de encima (px de juego)
RIM = 8                # borde helado sobre la cara pisable (en la capa del pilon)
BASE_H = 32            # pilon: 2 casillas

CON = CP.ramp("contorno")[0]
ST = CP.ramp("piedra")          # 6 tonos, oscuro..claro
MO = CP.ramp("argamasa")
SH = CP.ramp("sombra_profunda")[0]
ICE = [(22, 58, 104), (39, 110, 176), (66, 170, 222), (150, 214, 238), (232, 244, 246)]   # 5 tonos del hielo
SNOW = (226, 230, 236)
NIGHT = np.array((26, 26, 44))


class C:
    """lienzo con una capa de color y otra de "material" para el contorno"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = list(c[:3]) + [255]

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                self.px(x, y, c)

    def hl(self, x0, x1, y, c):
        self.rect(x0, y, x1, y + 1, c)

    def vl(self, x, y0, y1, c):
        self.rect(x, y0, x + 1, y1, c)

    def stone(self, x0, y0, x1, y1, light=3, rows=8, joints=12, seed=0):
        """bloque de piedra tallada: cara en light, arista de luz arriba-izquierda, sombra abajo-derecha,
        hiladas y llagas de argamasa y algo de desgaste"""
        rng = np.random.default_rng(seed)
        self.rect(x0, y0, x1, y1, ST[light])
        self.hl(x0, x1, y0, ST[light + 1])
        self.vl(x0, y0, y1, ST[light + 1])
        self.hl(x0, x1, y1 - 1, ST[light - 2])
        self.vl(x1 - 1, y0, y1, ST[light - 1])
        if rows:
            r = 0
            for y in range(y0 + rows, y1 - 1, rows):
                self.hl(x0 + 1, x1 - 1, y, MO[1])
                off = (joints // 2) * (r % 2)
                for x in (range(x0 + off + joints, x1 - 1, joints) if joints else []):
                    self.vl(x, y - rows + 1, y, MO[1])
                    self.vl(x + 1, y - rows + 1, y, ST[light + 1])
                r += 1
        for _ in range((x1 - x0) * (y1 - y0) // 60):   # desgaste: picaduras
            x, y = rng.integers(x0 + 1, x1 - 1), rng.integers(y0 + 1, y1 - 1)
            self.px(x, y, ST[light - 1])

    def arch(self, cx, y_top, w, h, depth=ST[0]):
        """arquillo gotico hundido: hueco oscuro con arco apuntado y alfeizar"""
        hw = w / 2
        for y in range(int(y_top), int(y_top + h)):
            t = y - y_top
            if t < hw:   # arco apuntado: dos arcos de circulo que se cruzan
                half = hw * np.sqrt(max(0.0, 1 - ((hw - t) / hw) ** 2)) * 0.98
            else:
                half = hw
            x0, x1 = int(round(cx - half)), int(round(cx + half))
            for x in range(x0, x1):
                self.px(x, y, depth if x > x0 else ST[1])
            self.px(x1, y, ST[4])
        self.hl(cx - hw - 1, cx + hw + 1, y_top + h, ST[4])

    def ice_drip(self, x, y, length, thick=1, tone=2):
        """carambano: ancho arriba, punta clara"""
        for i in range(length):
            k = 1 - i / max(1, length)
            wdt = max(1, int(round(thick * k + 0.4)))
            for dx in range(wdt):
                c = ICE[min(4, tone + (1 if dx == 0 else 0))] if i < length - 1 else ICE[4]
                if dx == wdt - 1 and wdt > 1:
                    c = ICE[max(0, tone - 1)]
                self.px(x + dx, y + i, c)

    def ice_curtain(self, x0, x1, y, lengths, seed=0):
        """cortina de agua helada en plena caida: banda irregular con carambanos desiguales"""
        rng = np.random.default_rng(seed)
        for x in range(x0, x1):
            L = int(lengths[0] + (lengths[1] - lengths[0]) * (0.5 + 0.5 * np.sin(x * 0.9 + seed))
                    * rng.uniform(0.5, 1.0))
            for i in range(L):
                t = i / max(1, L)
                c = ICE[3] if (x - x0) % 5 == 1 else (ICE[2] if t < 0.7 else ICE[1])
                if i == L - 1:
                    c = ICE[4]
                self.px(x, y + i, c)
            if rng.random() < 0.25:
                self.px(x, y, ICE[4])

    def snow(self, x0, x1, y, seed=0):
        rng = np.random.default_rng(seed)
        for x in range(x0, x1):
            h = 1 + (rng.random() < 0.4)
            for i in range(h):
                self.px(x, y - i, SNOW if i == h - 1 else ICE[3])

    def outline(self):
        a = self.a
        op = a[..., 3] > 0
        g = np.zeros_like(op)
        g[1:] |= op[:-1]
        g[:-1] |= op[1:]
        g[:, 1:] |= op[:, :-1]
        g[:, :-1] |= op[:, 1:]
        ring = g & ~op
        a[ring] = list(CON) + [255]
        return self

    def image(self):
        return Image.fromarray(self.a.copy(), "RGBA")


def pilon(c, y0, seed=1):
    """pilon tallado: 128 x 32 con molduras, tres arquillos ciegos, pilastras en las esquinas y borde helado"""
    y1 = y0 + BASE_H
    c.stone(0, y0 + 4, W, y1, light=2, rows=0)
    # moldura de arriba (vierteaguas) y zocalo
    c.rect(0, y0, W, y0 + 4, ST[3])
    c.hl(0, W, y0, ST[4])
    c.hl(0, W, y0 + 3, ST[0])
    c.rect(0, y1 - 5, W, y1, ST[1])
    c.hl(0, W, y1 - 5, ST[3])
    # pilastras
    for x in (0, 30, 94, W - 8):
        w = 8 if x in (0, W - 8) else 4
        c.rect(x, y0 + 4, x + w, y1 - 5, ST[3])
        c.vl(x, y0 + 4, y1 - 5, ST[4])
        c.vl(x + w - 1, y0 + 4, y1 - 5, ST[1])
    # arquillos ciegos
    for cx in (19, 64, 109):
        c.arch(cx, y0 + 8, 14 if cx != 64 else 26, 15)
    # desgaste y argamasa en los paneles
    rng = np.random.default_rng(seed)
    for _ in range(40):
        x, y = rng.integers(2, W - 2), rng.integers(y0 + 5, y1 - 6)
        if tuple(c.a[y, x, :3]) == ST[2]:
            c.px(x, y, ST[1])
    # agua helada que rebosa: lamina sobre la cara pisable y cortinas por el frente
    c.rect(4, y0 - 3, W - 4, y0, ICE[2])
    c.hl(6, W - 6, y0 - 3, ICE[4])
    c.hl(4, W - 4, y0 - 1, ICE[1])
    c.snow(2, W - 2, y0 - 4, seed=seed)
    for x, L in ((7, 9), (12, 5), (25, 12), (27, 6), (41, 4), (52, 14), (55, 7), (70, 10), (73, 4), (86, 6),
                 (99, 13), (101, 5), (115, 8), (120, 4)):
        c.ice_drip(x, y0, L, thick=2 if L > 9 else 1)


def taza(c, cx, y, w, seed=0):
    """taza (cuenco) de piedra con moldura y escarcha"""
    hw = w // 2
    for i in range(7):
        k = i / 6
        half = int(hw - k * hw * 0.45)
        c.hl(cx - half, cx + half, y + i, ST[4] if i == 0 else (ST[3] if i < 4 else ST[2]))
        c.px(cx - half, y + i, ST[5] if i < 3 else ST[3])
        c.px(cx + half - 1, y + i, ST[1])
    c.hl(cx - hw, cx + hw, y, ST[5])
    c.snow(cx - hw + 1, cx + hw - 1, y - 1, seed=seed)


def columna(c, cx, y0, y1, w, light=3):
    hw = w // 2
    c.rect(cx - hw, y0, cx + hw, y1, ST[light])
    c.vl(cx - hw, y0, y1, ST[light + 1])
    c.vl(cx - hw + 1, y0, y1, ST[light + 1])
    c.vl(cx + hw - 1, y0, y1, ST[light - 2])
    c.vl(cx + hw - 2, y0, y1, ST[light - 1])
    c.rect(cx - hw - 2, y1 - 3, cx + hw + 2, y1, ST[light])   # basa
    c.hl(cx - hw - 2, cx + hw + 2, y1 - 3, ST[light + 1])
    c.rect(cx - hw - 2, y0, cx + hw + 2, y0 + 3, ST[light])   # capitel
    c.hl(cx - hw - 2, cx + hw + 2, y0 + 2, ST[light - 2])


def cristal(c, cx, y_base, h):
    """remate de cristal de hielo facetado"""
    for i in range(h):
        t = i / h
        half = int(round((1 - abs(t - 0.62) / 0.62) * h * 0.28)) if t < 0.62 else int(round((1 - t) / 0.38 * h * 0.28))
        y = y_base - i
        for x in range(cx - half, cx + half + 1):
            side = x - cx
            c.px(x, y, ICE[4] if side == -1 and t > 0.3 else (ICE[3] if side < 0 else (ICE[2] if side < half else ICE[1])))
    for k in (-1, 1):   # cristales pequenos a los lados
        for i in range(h // 2):
            x = cx + k * (4 + i // 3)
            c.px(x, y_base - i, ICE[3] if k < 0 else ICE[2])
            c.px(x + k, y_base - i, ICE[1])


def f1():
    c = C(W, ALTO + RIM + BASE_H)
    top = ALTO + RIM          # cara pisable
    # columna baja, taza media, columna alta, taza alta y cristal
    columna(c, 64, top - 42, top - 3, 14)
    taza(c, 64, top - 50, 74, seed=3)
    # cascada helada de la taza media, a los lados: el centro queda libre (ahi se sienta Devium y no se pierde)
    c.ice_curtain(30, 50, top - 43, (14, 38), seed=2)
    c.ice_curtain(78, 98, top - 43, (14, 38), seed=9)
    columna(c, 64, top - 80, top - 50, 10)
    taza(c, 64, top - 88, 42, seed=5)
    c.ice_curtain(46, 82, top - 81, (10, 26), seed=7)           # cascada de la taza alta
    cristal(c, 64, top - 89, 26)
    pilon(c, top)
    return c.outline().image()


def f2():
    c = C(W, ALTO + RIM + BASE_H)
    top = ALTO + RIM
    # pedestal con arquillo
    c.stone(46, top - 20, 82, top - 1, light=3, rows=6, joints=9, seed=4)
    c.rect(42, top - 24, 86, top - 20, ST[4])
    c.hl(42, 86, top - 24, ST[5])
    c.hl(42, 86, top - 21, ST[1])
    c.arch(64, top - 17, 10, 12)
    fy = top - 24                 # pies de la estatua
    # tunica acampanada con pliegues verticales; hombros anchos
    for i in range(48):
        y = fy - i
        t = i / 48
        half = int(17 - 7 * t + (2 if t > 0.85 else 0))
        for x in range(64 - half, 64 + half):
            fold = (x - 64 + 50) % 6
            col = ST[3]
            if fold == 0:
                col = ST[2]
            elif fold == 1:
                col = ST[4]
            if x < 64 - half + 2:
                col = ST[4]
            if x > 64 + half - 4:
                col = ST[1] if x > 64 + half - 2 else ST[2]
            c.px(x, y, col)
    sy = fy - 48                  # hombros
    # brazo izquierdo recogido sobre el pecho
    c.rect(52, sy + 14, 66, sy + 19, ST[4])
    c.hl(52, 66, sy + 19, ST[1])
    # capucha alta con la punta caida hacia atras, abertura de la cara en sombra total
    for i in range(24):
        y = sy - i
        half = int(10 - max(0, i - 8) * 0.55)
        if half < 1:
            break
        x0 = 64 - half - int(max(0, i - 14) * 0.6)
        for x in range(x0, 64 + half):
            c.px(x, y, ST[4] if x < x0 + 2 else (ST[1] if x > 64 + half - 3 else ST[3]))
    c.ellipse_dark = None
    for y in range(sy - 15, sy - 2):
        k = (y - (sy - 9)) / 7
        half = int(5.5 * np.sqrt(max(0.0, 1 - k * k)))
        c.hl(66 - half, 66 + half + 1, y, (14, 10, 16))
        c.px(66 - half - 1, y, ST[1])
    # brazo derecho alzado sosteniendo el baculo
    for t in np.linspace(0, 1, 26):
        x = 74 + t * 12
        y = sy + 6 - t * 20
        c.rect(x, y, x + 5, y + 5, ST[3])
        c.px(x, y, ST[4])
        c.px(x + 4, y + 4, ST[1])
    for y in range(int(sy - 34), int(fy - 6)):     # baculo de piedra, grueso
        c.px(88, y, ST[3])
        c.px(89, y, ST[2])
        c.px(90, y, ST[1])
    # el hielo brota de la punta: racimo de cristales y dos chorros helados que caen en cortina
    cristal(c, 89, int(sy - 32), 26)
    for k, x0 in ((-1, 84), (1, 94)):
        for j in range(200):
            i = j * 0.25
            x = x0 + k * (i * 0.32 + i * i * 0.005)
            y = sy - 28 + i * 2.1
            if y > top - 3:
                break
            w = 3 if i < 26 else 2
            for d in range(w):
                c.px(x + d * k, y, ICE[3] if d == 0 else (ICE[2] if d == 1 else ICE[1]))
            if j % 28 == 12:
                c.ice_drip(int(x + k), int(y + 1), 4 + j % 4)
    c.ice_curtain(42, 86, top - 20, (5, 14), seed=11)
    pilon(c, top, seed=2)
    return c.outline().image()


def f3():
    c = C(W, ALTO + RIM + BASE_H)
    top = ALTO + RIM
    # aguja: cuerpo con arquillos, flecha con crochets y florón de hielo
    c.stone(50, top - 52, 78, top - 1, light=3, rows=7, joints=9, seed=6)
    c.arch(64, top - 46, 12, 26)
    for i in range(56):          # flecha
        y = top - 52 - i
        half = int(14 - i * 0.25)
        if half < 1:
            break
        for x in range(64 - half, 64 + half):
            c.px(x, y, ST[4] if x < 64 - half + 2 else (ST[1] if x > 64 + half - 3 else ST[3]))
        if i % 6 == 3:           # crochets
            c.px(64 - half - 1, y, ST[4])
            c.px(64 + half, y, ST[2])
    cristal(c, 64, top - 106, 16)
    # pinaculos y arbotantes hacia las esquinas, con una gargola en cada uno
    for k in (-1, 1):
        px0 = 64 + k * 44
        c.stone(px0 - 5, top - 40, px0 + 5, top - 1, light=3 if k < 0 else 2, rows=6, joints=0, seed=8)
        for i in range(14):
            half = max(0, 5 - i // 3)
            c.hl(px0 - half, px0 + half, top - 41 - i, ST[3] if k < 0 else ST[2])
        for t in np.linspace(0, 1, 40):   # arbotante: arco que sube del pinaculo a la aguja
            x = px0 - k * t * 30
            y = top - 34 - np.sin(t * np.pi * 0.5) * 18
            c.rect(x, y, x + 2, y + 3, ST[3])
            c.px(x, y, ST[4])
        gx, gy = px0 + k * 5, top - 30    # gargola: cabeza que asoma con la boca abierta
        c.rect(min(gx, gx + k * 7), gy, max(gx, gx + k * 7), gy + 5, ST[2])
        c.px(gx + k * 7, gy, ST[4])
        c.px(gx + k * 6, gy + 3, SH)
        # chorro helado en arco hasta el pilon
        for i in range(30):
            x = gx + k * (8 + i * 0.7)
            y = gy + 3 + (i * i) * 0.09
            if y >= top - 2:
                break
            c.px(x, y, ICE[4] if i % 5 == 0 else ICE[3])
            c.px(x, y + 1, ICE[2])
            c.px(x, y + 2, ICE[2])
            c.px(x + k, y + 3, ICE[1])
            if i % 6 == 4:
                c.ice_drip(int(x), int(y + 3), 3 + i % 5)
        c.ice_drip(gx + k * 2, gy + 5, 10, thick=2)
    pilon(c, top, seed=3)
    return c.outline().image()


def actual():
    """la fuente de ahora (assets/environment/claustro_px/fountain.png), a pixel nativo"""
    im = Image.open(GAME / "fountain.png").convert("RGBA")
    return im.resize((im.width // 4, im.height // 4), Image.NEAREST)


def split(im):
    """capas del juego: pilon (con el borde helado) a plena luz y lo de encima apagado"""
    top = im.height - BASE_H
    base = im.crop((0, top - RIM, W, im.height))
    hi = np.asarray(im.crop((0, 0, W, top - RIM)).convert("RGBA")).astype(np.float32)
    rgb = hi[..., :3]
    lum = rgb.mean(axis=2, keepdims=True)
    rgb = lum + (rgb - lum) * 0.55                    # menos saturacion (el hielo no compite con el de Devium)
    rgb = rgb * 0.42 + NIGHT * 0.58                    # mas oscuro y frio: queda detras
    hi[..., :3] = np.clip(rgb, 0, 255)
    alto = Image.fromarray(hi.astype(np.uint8), "RGBA")
    return base, alto


def save(im, p, force):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and not force:
        print("se conserva", p.relative_to(ROOT))
        return Image.open(p).convert("RGBA")
    im.save(p)
    print("escrito", p.relative_to(ROOT))
    return im


def main():
    force = "--rehacer" in sys.argv
    views = {}
    for v, fn in (("F1", f1), ("F2", f2), ("F3", f3)):
        full = save(fn(), ART / f"fuente_{v}.png", force)
        base, alto = split(full)
        base = save(base, ART / f"fuente_{v}_pilon.png", force)
        alto = save(alto, ART / f"fuente_{v}_alto.png", force)
        for name, im in ((f"fuente_{v}_pilon.png", base), (f"fuente_{v}_alto.png", alto)):
            im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(GAME / name)
        views[v] = (full, base, alto)
    # lamina: la actual y F1-F3 a la misma escala, con Halbert al lado y como queda en el juego (capas)
    hal = Image.open(ROOT / "art" / "pixel" / "halbert" / "halbert_idle.png").convert("RGBA").crop((0, 0, 72, 72))
    cur = actual()
    cell_w, cell_h = W + 60, ALTO + RIM + BASE_H + 8
    sheet = Image.new("RGBA", (cell_w * 4 + 8, cell_h * 2 + 8), (30, 30, 48, 255))
    for i, (name, im) in enumerate([("actual", cur)] + [(v, views[v][0]) for v in ("F1", "F2", "F3")]):
        x = 8 + i * cell_w
        sheet.alpha_composite(im, (x, cell_h - im.height))
        sheet.alpha_composite(hal, (x + W - 8, cell_h - 72))
        if name != "actual":
            _, base, alto = views[name]
            y = cell_h * 2 - base.height
            sheet.alpha_composite(alto, (x, y - alto.height + RIM))
            sheet.alpha_composite(base, (x, y))
            sheet.alpha_composite(hal, (x + W - 8, cell_h * 2 - 72))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(ROOT / "docs" / "captures" /
                                                                          "fuente_variantes.png")
    print("lamina docs/captures/fuente_variantes.png")


if __name__ == "__main__":
    main()
