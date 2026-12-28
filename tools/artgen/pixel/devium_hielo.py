"""Devium de hielo: recoloreado por materiales de TODAS sus animaciones, con escarcha y carambanos.

  python tools/artgen/pixel/devium_hielo.py

Parte de las hojas nativas de Devium (art/pixel/devium/devium_<anim>.png, que salen de devium_anims.py: las 6
del sprite original del 2D y las 5 hechas por piezas) y no las modifica. Conserva silueta, cuernos, tamano y pose;
cambia los materiales (4 tonos cada uno, contorno de 1 px frio):
  habito y capucha  -> azules de noche          cuernos   -> cristal translucido (cian a casi blanco)
  forro de la capa  -> su rojo, apagado (acento) broche    -> rojo apagado (acento)
  ojos              -> blanco-cian brillante    cuello    -> escarcha plateada
  baculo            -> madera helada            manos     -> piel palida azulada con sombra violeta fria
Encima, escarcha anclada a rasgos del dibujo (no a posiciones fijas), asi que sigue al cuerpo en cada fotograma:
carambanos bajo el cuello (hombros), escarcha en el bajo del habito y en las mangas junto a las manos. La fase 2
lleva mas hielo (bajo mas alto, mangas mas cubiertas, carambanos mas largos y puntas de cristal en los cuernos).

Referencia: art/pixel/devium/devium_hielo_ref.png (fotograma quieto, nativo). Este script la crea si no existe y
NUNCA la sobrescribe; si existe, toma de ella la paleta (por cada color original, el color que lleva en la
referencia la mayoria de sus pixeles), asi que retocar los colores de la referencia y volver a lanzar el script
aplica el retoque a todas las animaciones.

Salida: assets/characters/devium_hielo/ y assets/characters/devium_hielo2/ (x4 + <nombre>_side.json, mismas celdas
y pivote que el original), art/pixel/devium/hielo/ (nativas y gif) y docs/captures/devium_de_hielo.png (+ .gif; devium_hielo.png es la captura del suelo helado).
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC_NAT = ROOT / "art" / "pixel" / "devium"
SRC_OUT = ROOT / "assets" / "characters" / "devium"
REF = SRC_NAT / "devium_hielo_ref.png"
NAT = SRC_NAT / "hielo"
CAP = ROOT / "docs" / "captures"
HALBERT = ROOT / "assets" / "characters" / "halbert"
UP = 4
CW, CH = 80, 64

# ---------------------------------------------------------------- paleta por materiales
OUTLINE = (14, 12, 36)
ROBE = [(26, 30, 64), (40, 50, 100), (60, 80, 138), (96, 124, 182)]           # azules de noche
HORN = [(78, 128, 196), (128, 192, 236), (188, 232, 252), (240, 252, 255)]     # cristal
RED = [(70, 26, 48), (104, 38, 62), (146, 58, 72), (176, 92, 96)]              # rojo apagado (acento)
EYE = [(150, 226, 255), (238, 252, 255)]
FROST = [(118, 150, 206), (170, 204, 238), (214, 236, 252), (246, 252, 255)]   # escarcha / cuello
STAFF = [(48, 52, 96), (78, 96, 148), (126, 156, 200), (188, 214, 240)]        # madera helada
SKIN = [(92, 92, 156), (150, 166, 214), (196, 212, 240), (226, 236, 252)]      # piel palida, sombra violeta fria

MAP = {
    (22, 3, 19): OUTLINE,
    # habito y capucha (de mas oscuro a mas claro)
    (45, 30, 51): ROBE[0], (41, 20, 65): ROBE[0], (13, 20, 20): OUTLINE, (0, 0, 0): OUTLINE,
    (54, 8, 46): ROBE[0], (54, 7, 45): ROBE[0], (53, 7, 45): ROBE[0], (54, 8, 45): ROBE[0],
    (29, 0, 0): ROBE[0], (30, 0, 0): ROBE[0], (30, 20, 20): ROBE[0],
    (60, 34, 54): ROBE[1], (60, 34, 55): ROBE[1], (59, 33, 54): ROBE[1], (60, 33, 54): ROBE[1],
    (61, 43, 64): ROBE[1], (60, 34, 55): ROBE[1], (61, 43, 64): ROBE[1], (38, 23, 38): ROBE[0],
    (85, 62, 66): ROBE[2], (84, 61, 65): ROBE[2], (85, 61, 66): ROBE[2], (85, 61, 65): ROBE[2],
    (75, 52, 63): ROBE[2], (78, 45, 64): ROBE[1], (61, 43, 64): ROBE[1],
    (114, 94, 98): ROBE[3], (95, 95, 110): ROBE[2], (123, 131, 130): ROBE[3],
    # cuernos
    (76, 50, 80): HORN[0], (93, 70, 96): HORN[1], (117, 98, 118): HORN[2],
    # forro rojo de la capa
    (124, 18, 43): RED[0], (189, 39, 9): RED[2], (133, 66, 100): RED[1],
    # cuello de hueso -> escarcha
    (143, 108, 86): FROST[0], (169, 164, 141): FROST[1], (165, 154, 141): FROST[1],
    (219, 207, 177): FROST[2], (224, 222, 211): FROST[2], (247, 225, 180): FROST[3],
    # baculo
    (55, 37, 34): STAFF[0], (104, 69, 64): STAFF[1], (152, 104, 92): STAFF[2],
    (173, 130, 120): STAFF[2], (194, 149, 135): STAFF[3],
    # manos (y la calavera del cinto)
    (138, 86, 68): SKIN[0], (161, 136, 151): SKIN[1], (206, 202, 201): SKIN[2],
}
EYE_SRC = {(155, 14, 62), (212, 30, 60), (248, 64, 27)}   # ojos y broche comparten rojos: se separan por forma
BROOCH = {(155, 14, 62): RED[1], (212, 30, 60): RED[2], (248, 64, 27): RED[3]}
EYES = {(155, 14, 62): EYE[0], (212, 30, 60): EYE[1], (248, 64, 27): EYE[1]}
COLLAR_SRC = {(143, 108, 86), (169, 164, 141), (165, 154, 141), (219, 207, 177), (224, 222, 211), (247, 225, 180)}
HAND_SRC = {(138, 86, 68), (161, 136, 151), (206, 202, 201)}
HORN_SRC = {(76, 50, 80), (93, 70, 96), (117, 98, 118)}
ROBE_OUT = set(ROBE)

ANIMS = ["idle", "sit", "sit_talk", "float", "cast", "summon", "rise", "charge", "stunned", "kneel", "hit"]
LEVELS = {1: {"hem": [2, 1, 3, 1, 2, 1], "sleeve": 1, "drip": 1, "horn_tips": 0},
          2: {"hem": [4, 2, 5, 3, 4, 2], "sleeve": 3, "drip": 2, "horn_tips": 1}}


def _load_ref_palette():
    """paleta retocada a mano: por cada color original, el color mayoritario en la referencia"""
    if not REF.exists():
        return
    src = np.asarray(Image.open(SRC_NAT / "devium_idle.png").convert("RGBA"))[:, :CW]
    ref = np.asarray(Image.open(REF).convert("RGBA"))
    if ref.shape[:2] != src.shape[:2]:
        print("aviso: la referencia no mide %dx%d; uso la paleta del script" % (CW, CH))
        return
    votes = defaultdict(Counter)
    for y in range(CH):
        for x in range(CW):
            if src[y, x, 3] and ref[y, x, 3]:
                votes[tuple(int(v) for v in src[y, x, :3])][tuple(int(v) for v in ref[y, x, :3])] += 1
    for k, c in votes.items():
        if k in MAP and k not in EYE_SRC:
            MAP[k] = c.most_common(1)[0][0]


def _components(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                st, comp = [(y, x)], []
                seen[y, x] = True
                while st:
                    cy, cx = st.pop()
                    comp.append((cy, cx))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            st.append((ny, nx))
                out.append(comp)
    return out


def ice_frame(a: np.ndarray, level: int) -> np.ndarray:
    L = LEVELS[level]
    h, w = a.shape[:2]
    src = [[tuple(int(v) for v in a[y, x, :3]) if a[y, x, 3] else None for x in range(w)] for y in range(h)]
    o = a.copy()
    # materiales
    for y in range(h):
        for x in range(w):
            c = src[y][x]
            if c is not None and c in MAP:
                o[y, x, :3] = MAP[c]
    # ojos / broche: componentes pequenos sin el naranja del broche = ojos
    red = np.array([[src[y][x] in EYE_SRC for x in range(w)] for y in range(h)])
    for comp in _components(red):
        brooch = len(comp) > 6 or any(src[y][x] == (248, 64, 27) for y, x in comp)
        for y, x in comp:
            o[y, x, :3] = (BROOCH if brooch else EYES)[src[y][x]]
    is_robe = lambda y, x: 0 <= y < h and 0 <= x < w and a[y, x, 3] and tuple(o[y, x, :3]) in ROBE_OUT
    opaque = a[:, :, 3] > 0
    # escarcha en el bajo: en cada columna, unas filas sobre el contorno inferior (dibujo dentado)
    for x in range(w):
        ys = np.nonzero(opaque[:, x])[0]
        if len(ys) == 0:
            continue
        yb = ys.max()
        if yb < h - 8:
            continue   # solo el bajo que llega al suelo
        n = L["hem"][x % len(L["hem"])]
        for k in range(1, n + 1):
            y = yb - k
            if is_robe(y, x):
                o[y, x, :3] = FROST[2] if k == 1 else FROST[1] if k < n else FROST[0]
    # mangas: habito junto a las manos se cubre de escarcha
    hand = np.array([[src[y][x] in HAND_SRC for x in range(w)] for y in range(h)])
    hy, hx = np.nonzero(hand)
    r = L["sleeve"]
    for y in range(h):
        for x in range(w):
            if is_robe(y, x) and len(hy):
                d = np.max(np.stack([np.abs(hy - y), np.abs(hx - x)]), axis=0).min()
                if 0 < d <= r:
                    o[y, x, :3] = FROST[2] if d <= 1 else FROST[1] if d <= r - 1 else FROST[0]
    # hombros: carambanos que cuelgan del cuello sobre el habito (cada 2 columnas)
    collar = np.array([[src[y][x] in COLLAR_SRC for x in range(w)] for y in range(h)])
    for y in range(h - 1, -1, -1):
        for x in range(w):
            if collar[y, x] and not collar[min(y + 1, h - 1), x] and x % 2 == 0:
                ln = L["drip"] + (1 if x % 4 == 0 else 0)
                for k in range(1, ln + 1):
                    if is_robe(y + k, x):
                        o[y + k, x, :3] = FROST[3] if k == 1 else FROST[2]
    # cuernos: brillo interior (cristal) y, en la fase 2, puntas que crecen
    horn = np.array([[src[y][x] in HORN_SRC for x in range(w)] for y in range(h)])
    for comp in _components(horn):
        top = min(comp)
        ty, tx = top
        if L["horn_tips"] and ty >= 2:
            for k in range(1, L["horn_tips"] + 2):
                if ty - k >= 0 and not a[ty - k, tx, 3]:
                    o[ty - k, tx] = (*HORN[3 if k == 1 else 2], 255)
            if ty - L["horn_tips"] - 2 >= 0:
                o[ty - L["horn_tips"] - 2, tx] = (*OUTLINE, 255)
            for dx in (-1, 1):
                if 0 <= tx + dx < w and not a[ty - 1, tx + dx, 3] and not o[ty - 1, tx + dx, 3]:
                    o[ty - 1, tx + dx] = (*OUTLINE, 255)
        # translucido: los pixeles de cuerno algo transparentes salvo el brillo
        for y, x in comp:
            if tuple(o[y, x, :3]) in (HORN[0], HORN[1]):
                o[y, x, 3] = 225
    # contorno: los pixeles del borde siguen siendo el contorno frio
    return o


def strip(frames):
    return Image.fromarray(np.concatenate(frames, axis=1))


def upx(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def frames_of(an):
    im = np.asarray(Image.open(SRC_NAT / f"devium_{an}.png").convert("RGBA"))
    n = im.shape[1] // CW
    return [im[:, i * CW:(i + 1) * CW].copy() for i in range(n)]


def gif(frames, path, fps=7, k=4):
    ims = []
    for f in frames:
        bg = Image.new("RGBA", (CW * k, CH * k), (46, 38, 44, 255))
        im = upx(Image.fromarray(f), k)
        bg.alpha_composite(im)
        ims.append(bg.convert("P", palette=Image.ADAPTIVE))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0, disposal=2)


def main():
    _load_ref_palette()
    NAT.mkdir(parents=True, exist_ok=True)
    meta = json.loads((SRC_OUT / "devium_side.json").read_text())
    out_frames = {1: {}, 2: {}}
    for lvl, name in ((1, "devium_hielo"), (2, "devium_hielo2")):
        out = ROOT / "assets" / "characters" / name
        out.mkdir(parents=True, exist_ok=True)
        m = dict(meta)
        m["name"] = name
        m["anims"] = {}
        for an in ANIMS:
            fr = [ice_frame(f, lvl) for f in frames_of(an)]
            out_frames[lvl][an] = fr
            im = strip(fr)
            im.save(NAT / f"{name}_{an}.png")
            upx(im, UP).save(out / f"{name}_{an}.png")
            m["anims"][an] = f"{name}_{an}.png"
            if lvl == 1:
                gif(fr, NAT / f"{name}_{an}.gif")
        (out / f"{name}_side.json").write_text(json.dumps(m, indent=1))
    if not REF.exists():
        Image.fromarray(out_frames[1]["idle"][0]).save(REF)
        upx(Image.open(REF), 4).save(SRC_NAT / "devium_hielo_ref_x4.png")
        print("referencia creada:", REF)
    sheet(out_frames)
    print("ok devium de hielo:", {an: len(f) for an, f in out_frames[1].items()})


def sheet(out_frames):
    """hoja de diseno: original, hielo y fase 2 a x4 y a tamano real junto a Halbert; tira de animaciones"""
    CAP.mkdir(parents=True, exist_ok=True)
    k = 4
    orig = frames_of("idle")[0]
    trio = [orig, out_frames[1]["idle"][0], out_frames[2]["idle"][0]]
    bgc = (46, 38, 44, 255)
    maxn = max(len(out_frames[1][an]) for an in ANIMS)
    W = max(3 * CW * k + 4 * 24, 110 + 2 * maxn * CW * 2 + 20 + 24)
    hal_meta = json.loads((HALBERT / "halbert_side.json").read_text())
    hal = Image.open(HALBERT / hal_meta["anims"]["idle"]).convert("RGBA")
    hcell = hal_meta["cell"]
    hal = hal.crop((0, 0, hcell[0], hcell[1]))
    hal = hal.resize((hal.width // 4, hal.height // 4), Image.NEAREST)   # a pixeles de juego
    row_anims = ANIMS
    strip_h = len(row_anims) * (CH * 2 + 6)
    H = 40 + CH * k + 40 + 200 + 30 + strip_h + 20
    img = Image.new("RGBA", (W, H), bgc)
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    for i, (f, t) in enumerate(zip(trio, ["original", "hielo", "hielo, fase 2"])):
        x = 24 + i * (CW * k + 24)
        d.text((x, 12), t, fill=(235, 225, 210, 255))
        img.alpha_composite(upx(Image.fromarray(f), k), (x, 36))
    # tamano real x2 (pixeles de juego) junto a Halbert, pies en la misma linea
    y0 = 40 + CH * k + 40
    d.text((24, y0 - 24), "a escala junto a Halbert (x2)", fill=(235, 225, 210, 255))
    base = y0 + 180
    x = 24
    for f in [np.asarray(hal)] + trio:
        im = upx(Image.fromarray(f), 2)
        img.alpha_composite(im, (x, base - im.height))
        x += im.width + 30
    # animaciones de hielo (fase 1 arriba, fase 2 debajo) a x2
    y = y0 + 230
    d.text((24, y - 20), "animaciones: hielo y fase 2 (x2)", fill=(235, 225, 210, 255))
    for an in row_anims:
        x = 24
        d.text((x, y + 4), an, fill=(200, 200, 220, 255))
        x = 110
        for f in out_frames[1][an]:
            img.alpha_composite(upx(Image.fromarray(f), 2), (x, y))
            x += CW * 2
        x += 20
        for f in out_frames[2][an]:
            img.alpha_composite(upx(Image.fromarray(f), 2), (x, y))
            x += CW * 2
        y += CH * 2 + 6
    if img.width < x:
        pass
    img.save(CAP / "devium_de_hielo.png")
    # gif de todas las animaciones seguidas (fase 1)
    seq = [f for an in ANIMS for f in out_frames[1][an] for _ in (0, 1)]
    gif(seq, CAP / "devium_de_hielo.gif", fps=8)


if __name__ == "__main__":
    main()
