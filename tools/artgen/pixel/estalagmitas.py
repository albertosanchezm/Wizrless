"""Estalagmitas de hielo de Devium (ataque "estalagmitas"): cuatro formas y la grieta del aviso, en pixel nativo.

Brotan del suelo del patio: anchas en la base, puntiagudas, en el hielo cian de Devium, con contorno de 1 px y la luz
arriba a la izquierda. Altura maxima 2 casillas (32 px de juego): Halbert salta 3,44, siempre se pueden saltar.
No se parecen al muro de cristal (un pilar recto de casi 3 casillas que parte la sala): son bajas, conicas y en
hilera.

  estalagmita_1  pica sola, alta (30 px)
  estalagmita_2  pica doble: una grande y una menor pegada a un lado (26 px)
  estalagmita_3  racimo bajo y ancho de tres puntas (20 px)
  estalagmita_4  pica torcida, con la punta vencida (28 px)
  grieta         aviso en el suelo: grieta oscura con escarcha a los lados (32 x 7 px)

Originales en art/pixel/estalagmitas/ (solo si no existen; --rehacer los rehace) y x4 con vecino mas cercano en
assets/vfx/crystal/ (pies en el borde de abajo, centradas).

python tools/artgen/pixel/estalagmitas.py [--rehacer]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "art" / "pixel" / "estalagmitas"
GAME = ROOT / "assets" / "vfx" / "crystal"
ICE = [(22, 58, 104), (39, 110, 176), (66, 170, 222), (150, 214, 238), (232, 244, 246)]   # hielo de Devium
CON = (14, 22, 44)
W, H = 20, 32


def spike(m, cx, base_w, h, lean=0.0, y0=H):
    """pica conica: mascara con el eje (x del eje por fila) para sombrear por caras"""
    d = ImageDraw.Draw(m)
    tip = (cx + lean * h, y0 - h)
    d.polygon([(cx - base_w / 2, y0), tip, (cx + base_w / 2, y0)], fill=255)
    return (cx, y0, tip)


def shade(mask, spikes, seed):
    """caras: izquierda clara, derecha oscura, arista de luz junto al eje, vetas y destellos"""
    rng = np.random.default_rng(seed)
    a = np.zeros((H, W, 4), np.uint8)
    mk = np.array(mask) > 0
    for y in range(H):
        for x in range(W):
            if not mk[y, x]:
                continue
            # eje de la pica mas cercana en esta fila
            best = None
            for (cx, y0, tip) in spikes:
                if y < tip[1] - 0.5:
                    continue
                k = (y0 - y) / max(y0 - tip[1], 1)
                ax = cx + (tip[0] - cx) * k
                if best is None or abs(x - ax) < abs(x - best):
                    best = ax
            if best is None:
                best = W / 2
            dx = x + 0.5 - best
            if dx < -1.5:
                t = 3
            elif dx < 0:
                t = 4
            elif dx < 1.5:
                t = 2
            else:
                t = 1
            if y > H - 4:                       # base mas oscura, como si saliera del suelo
                t = max(t - 1, 0)
            if rng.random() < 0.06 and t > 1:
                t -= 1                          # vetas
            a[y, x] = list(ICE[t]) + [255]
    # contorno de 1 px
    out = a.copy()
    for y in range(H):
        for x in range(W):
            if a[y, x, 3]:
                continue
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + ox, y + oy
                if 0 <= xx < W and 0 <= yy < H and a[yy, xx, 3]:
                    out[y, x] = list(CON) + [255]
                    break
    # destello en la arista clara
    ys, xs = np.where((out[..., 0] == ICE[4][0]) & (out[..., 3] > 0))
    if len(ys):
        i = rng.integers(len(ys))
        out[ys[i], xs[i]] = [255, 255, 255, 255]
    return out


def forma(n):
    m = Image.new("L", (W, H), 0)
    if n == 1:
        s = [spike(m, 10, 13, 29)]
    elif n == 2:
        s = [spike(m, 9, 12, 25, lean=0.05), spike(m, 14.5, 7, 13, lean=0.15)]
    elif n == 3:
        s = [spike(m, 10, 10, 19), spike(m, 5, 8, 12, lean=-0.2), spike(m, 15, 8, 14, lean=0.18)]
    else:
        s = [spike(m, 9, 13, 27, lean=0.22)]
    return shade(m, s, n)


def grieta():
    gw, gh = 32, 7
    a = np.zeros((gh, gw, 4), np.uint8)
    rng = np.random.default_rng(5)
    # escarcha (cian claro, a trozos) y grieta oscura en zigzag por el centro
    for x in range(1, gw - 1):
        if rng.random() < 0.7:
            for y in (1, gh - 2):
                if rng.random() < 0.55:
                    a[y, x] = list(ICE[3]) + [255]
    y = gh // 2
    for x in range(2, gw - 2):
        y = int(np.clip(y + rng.integers(-1, 2), 2, gh - 3))
        a[y, x] = list(CON) + [255]
        if rng.random() < 0.3:
            a[y + rng.choice([-1, 1]), x] = list(ICE[1]) + [255]
    for x in range(gw // 2 - 3, gw // 2 + 3):          # centro mas abierto, con brillo
        a[gh // 2, x] = list(ICE[4]) + [255]
    return a


def save(arr, name, force):
    ART.mkdir(parents=True, exist_ok=True)
    GAME.mkdir(parents=True, exist_ok=True)
    p = ART / f"{name}.png"
    if force or not p.exists():
        Image.fromarray(arr).save(p)
    im = Image.open(p).convert("RGBA")
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(GAME / f"{name}.png")
    return im


def main():
    force = "--rehacer" in sys.argv
    ims = [save(forma(n), f"estalagmita_{n}", force) for n in (1, 2, 3, 4)]
    g = save(grieta(), "grieta", force)
    # lamina de control
    sheet = Image.new("RGBA", (W * 5 * 6, H * 6 + 12), (40, 38, 52, 255))
    for i, im in enumerate(ims):
        sheet.alpha_composite(im.resize((W * 6, H * 6), Image.NEAREST), (i * W * 6 + 4, 0))
    sheet.alpha_composite(g.resize((g.width * 3, g.height * 3), Image.NEAREST), (4 * W * 6 + 6, H * 6 - 30))
    sheet.save(ART / "lamina.png")
    print("estalagmitas:", [im.size for im in ims], "grieta", g.size)


if __name__ == "__main__":
    main()
