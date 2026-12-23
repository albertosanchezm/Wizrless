"""Kit de pixel art del Wizardless lateral, a partir de los sprites del Wizrless 2D original.

Escala: el arte se dibuja a resolucion de juego (640x360, celdas de personaje de 64x64, tiles de 16x16) y se
guarda tambien ampliado x4 (vecino mas cercano) para Godot, que trabaja en unidades de mundo de 1920x1080 y
pinta el mundo en un SubViewport de 640x360: cada texel x4 cae justo en un pixel de juego.

    python tools/artgen/pixel/pixel_kit.py            # todo
    python tools/artgen/pixel/pixel_kit.py --only halbert,tiles

Salidas: art/pixel/<grupo>/ (nativo, para revisar) y assets/... (x4, lo que carga el juego):
  halbert  -> assets/characters/halbert_px/   cuerpo sin baculo (idle, run, jump, fall, land, hit, death) + brazo
  novice   -> assets/characters/novice_px/    cambio de paleta de Halbert (pardo gris, ojos ambar)
  tiles    -> assets/environment/claustro_px/ tiles.png 8 tiles de 16 px (piedra, coronacion, repisas)
  bg       -> assets/environment/claustro_px/ bg_far (fondo del 2D original) y bg_mid (arqueria pixelizada)
  pillar   -> assets/environment/claustro_px/ crystal_pillar.png
"""
import argparse
import colorsys
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
import palette as P  # noqa: E402

OLD = ROOT / "old" / "wizrless_2d" / "assets" / "sprites"
UP = 4
OUT_C = (22, 3, 19)       # contorno del Halbert original

# colores del Halbert original
ROBE = [(41, 20, 65), (60, 36, 104), (88, 54, 150), (117, 77, 191)]
SKIN = [(138, 86, 68), (207, 134, 115), (250, 190, 162)]
WOOD = [(59, 37, 35), (104, 69, 64), (138, 86, 68)]
KNOB = [(152, 104, 92), (173, 130, 120), (194, 149, 135)]
ICE = [(39, 137, 205), (66, 191, 232), (224, 222, 211)]


def up(im, k=UP):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def save_pair(im, native_dir, asset_dir, name):
    native_dir.mkdir(parents=True, exist_ok=True)
    asset_dir.mkdir(parents=True, exist_ok=True)
    im.save(native_dir / name)
    up(im).save(asset_dir / name)


def strip(frames):
    w, h = frames[0].size
    o = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        o.paste(f, (i * w, 0))
    return o


def outline_fix(a):
    """Pixeles opacos que quedaron en el borde de un corte (sin vecino opaco a un lado) pasan a contorno."""
    h, w, _ = a.shape
    op = a[..., 3] > 0
    out = a.copy()
    for y in range(h):
        for x in range(w):
            if not op[y, x]:
                continue
            edge = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if not (0 <= xx < w and 0 <= yy < h) or not op[yy, xx]:
                    edge = True
            if edge:
                out[y, x, :3] = OUT_C
    return out


# ------------------------------------------------------------------------------------------- Halbert
def old_frames():
    sheet = Image.open(OLD / "player" / "player_idle_run_attack.png").convert("RGBA")
    death = Image.open(OLD / "player" / "death_main.png").convert("RGBA")
    cell = lambda im, c, r: im.crop((c * 64, r * 64, c * 64 + 64, r * 64 + 64))
    return {
        "run": [cell(sheet, i, 0) for i in range(7)],
        "attack": [cell(sheet, i, 1) for i in range(6)],
        "idle": [cell(sheet, i, 2) for i in range(5)],
        "death": [cell(death, i, 0) for i in range(6)],
    }


CUT_X = 46  # a partir de aqui (columna) esta el baculo y la mano que lo sujeta


STAFF_COLS = {(59, 37, 35), (104, 69, 64), (138, 86, 68), (152, 104, 92), (173, 130, 120), (194, 149, 135),
              (55, 37, 34), (30, 20, 20), (13, 20, 20)}


def no_staff(im):
    a = np.array(im)
    # en algunos fotogramas de correr el baculo va pegado al cuerpo: se quitan sus colores (madera y nudo)
    # por encima de la capucha y a la derecha del torso
    for y in range(64):
        for x in range(36, CUT_X):
            if a[y, x, 3] and tuple(a[y, x, :3]) in STAFF_COLS and (y < 30 or x >= 42):
                a[y, x, 3] = 0
    a[:, CUT_X:, 3] = 0
    a[:, CUT_X:, :3] = 0
    # restos del contorno del baculo: contorno suelto que no toca cuerpo
    for _ in range(3):
        b = a.copy()
        for y in range(64):
            for x in range(30, CUT_X):
                if not a[y, x, 3] or tuple(a[y, x, :3]) != OUT_C:
                    continue
                body = False
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < 64 and 0 <= xx < 64 and a[yy, xx, 3] and tuple(a[yy, xx, :3]) != OUT_C:
                            body = True
                if not body:
                    b[y, x, 3] = 0
        a = b
    # el corte deja la manga abierta: la columna del borde pasa a contorno donde haya cuerpo
    col = CUT_X - 1
    for y in range(64):
        if a[y, col, 3] > 0:
            a[y, col, :3] = OUT_C
    return Image.fromarray(a)


def body_rows(a):
    ys = np.flatnonzero(a[..., 3].any(axis=1))
    return ys[0], ys[-1]


def stretch(im, extra, y0=40, y1=52):
    """Estira el cuerpo 'extra' filas (positivas) o lo aplasta (negativas) por la zona del ropaje, sin mover
    los pies: la parte de arriba sube o baja."""
    a = np.array(im)
    rows = list(range(64))
    if extra > 0:
        dup = np.linspace(y0, y1, extra + 2)[1:-1].round().astype(int)
        rows = sorted(rows + list(dup))
        rows = rows[len(rows) - 64:] if len(rows) > 64 else rows
        # quitamos filas vacias de arriba para conservar la altura de la celda
        new = np.stack([a[r] for r in rows])
    else:
        drop = set(np.linspace(y0, y1, -extra + 2)[1:-1].round().astype(int))
        keep = [r for r in rows if r not in drop]
        pad = np.zeros((64 - len(keep), 64, 4), dtype=a.dtype)
        new = np.concatenate([pad, np.stack([a[r] for r in keep])])
    return Image.fromarray(new[-64:])


def flare(im, n, from_y=54):
    """Abre el bajo de la tunica n pixeles por cada lado (caida)."""
    a = np.array(im)
    out = a.copy()
    for y in range(from_y, 64):
        k = int(round(n * (y - from_y + 1) / (64 - from_y)))
        if k <= 0:
            continue
        xs = np.flatnonzero(a[y, :, 3])
        if len(xs) == 0:
            continue
        l, r = xs[0], xs[-1]
        for i in range(1, k + 1):
            if l - i >= 0:
                out[y, l - i] = a[y, l]
            if r + i < 64:
                out[y, r + i] = a[y, r]
        # el contorno se va al nuevo borde
        out[y, l - k if l - k >= 0 else 0, :3] = OUT_C
        out[y, min(63, r + k), :3] = OUT_C
    return Image.fromarray(out)


def shift(im, dx, dy=0):
    o = Image.new("RGBA", im.size)
    o.paste(im, (dx, dy))
    return o


def tuck_hem(im, n):
    """Recoge el bajo de la tunica n filas (salto): se recorta el borde inferior y se cierra con contorno."""
    a = np.array(im)
    _, bot = body_rows(a)
    a[bot - n + 1:, :, 3] = 0
    for x in range(64):
        if a[bot - n, x, 3]:
            a[bot - n, x, :3] = OUT_C
    # baja todo n filas para que los pies (el borde) sigan en la base
    a = np.concatenate([np.zeros((n, 64, 4), dtype=a.dtype), a[:-n]])
    return Image.fromarray(a)


def arm_sprite():
    """Brazo derecho con el baculo, apuntando a la derecha. El hombro esta en (2, 4)."""
    w, h = 30, 11
    a = np.zeros((h, w, 4), dtype=np.uint8)

    def put(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            a[y, x] = list(c) + [255]

    # manga (se ensancha hacia el puño)
    for x in range(0, 8):
        top = 3 if x < 4 else 2
        bot = 6 if x < 4 else 7
        for y in range(top, bot + 1):
            c = ROBE[3] if y == top else ROBE[1] if y == bot else ROBE[2]
            put(x, y, c)
    # mano
    for x, y, c in [(8, 3, SKIN[2]), (9, 3, SKIN[1]), (8, 4, SKIN[1]), (9, 4, SKIN[1]), (10, 4, SKIN[0]),
                    (8, 5, SKIN[1]), (9, 5, SKIN[0]), (8, 6, SKIN[0])]:
        put(x, y, c)
    # vara
    for x in range(10, 23):
        put(x, 4, WOOD[2])
        put(x, 5, WOOD[1])
    put(6, 5, WOOD[1]); put(7, 5, WOOD[1])  # asoma tras el puño
    # nudo del baculo con un cristal de Sal
    knob = ["..ab.", ".abcb", "abcca", ".bcb.", "..ab."]
    m = {"a": KNOB[0], "b": KNOB[1], "c": KNOB[2]}
    for j, row in enumerate(knob):
        for i, ch in enumerate(row):
            if ch in m:
                put(22 + i, 2 + j, m[ch])
    for x, y, c in [(27, 4, ICE[1]), (28, 4, ICE[2]), (27, 3, ICE[0]), (27, 5, ICE[0])]:
        put(x, y, c)
    out = outline_fix_soft(a)
    return Image.fromarray(out), (2, 4), 28


def outline_fix_soft(a):
    """Contorno exterior de 1 px alrededor de lo opaco (agranda la imagen hacia fuera dentro del lienzo)."""
    h, w, _ = a.shape
    op = a[..., 3] > 0
    out = a.copy()
    for y in range(h):
        for x in range(w):
            if op[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and op[yy, xx]:
                    out[y, x] = list(OUT_C) + [255]
                    break
    return out


def build_halbert(native, assets):
    fr = old_frames()
    idle = [no_staff(f) for f in fr["idle"]]
    run = [no_staff(f) for f in fr["run"][:5]]  # en los dos ultimos el baculo va pegado al cuerpo
    base = idle[0]
    anims = {
        "idle": idle,
        "run": run,
        "jump": [tuck_hem(stretch(base, 2), 2), tuck_hem(stretch(base, 3), 3)],
        "fall": [flare(stretch(base, 1), 1), flare(stretch(base, 1), 2)],
        "land": [flare(stretch(base, -4), 2), flare(stretch(base, -2), 1), base],
        "hit": [shift(stretch(base, -1), -2), shift(base, -1)],
        "death": fr["death"],
    }
    out = {"name": "halbert", "faces": "right", "pixel": UP, "cell": [64 * UP, 64 * UP], "frames": {}, "anims": {}}
    a0 = np.array(base)
    top0, _ = body_rows(a0)
    shifts = {}
    for an, frames in anims.items():
        fname = f"halbert_{an}.png"
        save_pair(strip(frames), native, assets, fname)
        out["frames"][an] = len(frames)
        out["anims"][an] = fname
        sh = []
        for f in frames:
            t, _ = body_rows(np.array(f))
            sh.append([0.0, float((t - top0) * UP)])
        shifts[an] = sh
    pivot = (31.0, 64.0)
    out["pivot"] = [pivot[0] * UP, pivot[1] * UP]
    out["godot_offset"] = [(32 - pivot[0]) * UP, (32 - pivot[1]) * UP]
    arm, sh_px, length = arm_sprite()
    save_pair(arm, native, assets, "halbert_arm.png")
    shoulder = (42 - pivot[0], 36 - pivot[1])
    out["arm"] = {"file": "halbert_arm.png", "rotates": True, "angles": [0.0],
                  "pivot": [sh_px[0] * UP, sh_px[1] * UP], "length": length * UP,
                  "shoulder": [shoulder[0] * UP, shoulder[1] * UP], "shoulder_shift": shifts}
    (assets / "halbert_side.json").write_text(json.dumps(out, indent=1))
    return anims, arm


# ------------------------------------------------------------------------------------------- novicio
NOVICE_HUE, NOVICE_SAT = 212, 0.16  # gris azulado: lejos del violeta de Halbert (265) y del cian de la Sal (185)


def recolor_novice(im):
    a = np.array(im).astype(float)
    out = a.copy()
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            r, g, b, al = a[y, x]
            if al == 0:
                continue
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            hd = h * 360
            if 235 <= hd <= 300 and s > 0.2:          # tunica morada -> gris azulado frio (se separa de los muros pardos)
                r2, g2, b2 = colorsys.hls_to_rgb(NOVICE_HUE / 360, min(0.82, l * 1.3 + 0.05), NOVICE_SAT)
                out[y, x, :3] = [r2 * 255, g2 * 255, b2 * 255]
            elif 180 <= hd <= 215 and s > 0.5:        # ojos azules -> ambar apagado
                r2, g2, b2 = colorsys.hls_to_rgb(40 / 360, l, 0.75)
                out[y, x, :3] = [r2 * 255, g2 * 255, b2 * 255]
    return Image.fromarray(out.round().astype(np.uint8))


def build_novice(native, assets):
    fr = old_frames()
    idle = [recolor_novice(f) for f in fr["idle"]]
    base = idle[0]
    anims = {"idle": idle, "hit": [recolor_novice(shift(stretch(fr["idle"][0], -1), 2)), recolor_novice(shift(fr["idle"][0], 1))],
             "death": [recolor_novice(f) for f in fr["death"]],
             "run": [recolor_novice(f) for f in fr["run"]], "attack": [recolor_novice(f) for f in fr["attack"]]}
    out = {"name": "novice", "faces": "right", "pixel": UP, "cell": [64 * UP, 64 * UP], "frames": {}, "anims": {}}
    for an, frames in anims.items():
        fname = f"novice_{an}.png"
        save_pair(strip(frames), native, assets, fname)
        out["frames"][an] = len(frames)
        out["anims"][an] = fname
    pivot = (33.0, 64.0)
    out["pivot"] = [pivot[0] * UP, pivot[1] * UP]
    out["godot_offset"] = [(32 - pivot[0]) * UP, (32 - pivot[1]) * UP]
    (assets / "novice_side.json").write_text(json.dumps(out, indent=1))
    return anims


# ------------------------------------------------------------------------------------------- tiles
def hsl(h, s, l):
    return P.hsl(h, s, l)


STONE = [hsl(215, 12, 16), hsl(215, 10, 24), hsl(218, 8, 33), hsl(220, 6, 42), hsl(220, 6, 52)]
MORTAR = [hsl(215, 12, 13), hsl(38, 10, 30)]
MOSS = [hsl(52, 22, 30), hsl(168, 18, 30)]
PLANK = [hsl(30, 20, 14), hsl(30, 22, 24), hsl(25, 26, 32), hsl(28, 22, 40)]
COPING = [STONE[4], STONE[3], STONE[2], STONE[1]]
CASTLE = None
BG_MID_PAL = [hsl(215, 12, l) for l in (8, 13, 18, 24, 30, 37, 45)] + [hsl(38, 14, l) for l in (30, 42, 55)]
BG_FAR_PAL = None  # None: el fondo del 2D tal cual


def use_castle_palette():
    """Paleta Castillo (castle_palette.py, 28 colores): marrones de castillo medieval, base del nivel de la
    escuela. Sombras hacia el violeta, luces hacia el ocre."""
    global STONE, MORTAR, MOSS, PLANK, COPING, BG_MID_PAL, BG_FAR_PAL, CASTLE
    import castle_palette as CP
    CASTLE = CP
    s, a, r = CP.ramp("piedra"), CP.ramp("argamasa"), CP.ramp("madera")
    STONE = [s[0], s[1], s[1], s[2], s[3]]  # relleno sobrio: el filo claro queda para coronaciones
    MORTAR = [CP.ramp("contorno")[0], a[0]]
    MOSS = CP.ramp("musgo")[1:]
    PLANK = [r[0], r[2], r[3], r[4]]
    COPING = [a[3], a[2], s[3], s[1]]
    BG_MID_PAL = CP.ramp("contorno") + CP.ramp("sombra_profunda") + s[0:4] + a[0:2]
    # fondo lejano sin musgo ni estandarte: con ellos la piedra del 2D se iba al verde
    BG_FAR_PAL = [c for k in ("contorno", "sombra_profunda", "piedra", "madera", "argamasa", "hierro", "oxido", "luz")
                  for c in CP.ramp(k)]


def mossy(a, rng):
    """Juntas bajas con musgo: la junta de abajo y algunas verticales se cubren, y asoma en el pie del sillar."""
    m0, m1 = MOSS[0], MOSS[-1]
    for x in range(16):
        if rng.random() < 0.7:
            a[15, x] = m0 if rng.random() < 0.6 else m1
        if rng.random() < 0.3:
            a[14, x] = m0
        if rng.random() < 0.25:
            a[8, x] = m0
    return a


def stone_tile(rng, top=False):
    a = np.zeros((16, 16, 3), dtype=np.uint8)
    a[:] = MORTAR[0]
    # dos hiladas de sillares de 8 px de alto, juntas alternas
    for row, (y0, off) in enumerate([(0, rng.randint(0, 7)), (8, rng.randint(0, 7))]):
        x = -off
        while x < 16:
            wdt = rng.choice([7, 8, 9, 10])
            base = rng.choice([1, 2, 2, 3])
            for yy in range(y0 + 1, y0 + 8):
                for xx in range(max(0, x + 1), min(16, x + wdt)):
                    c = base
                    if yy == y0 + 1:
                        c = min(4, base + 1)                 # luz arriba
                    elif yy == y0 + 7:
                        c = max(0, base - 1)                 # sombra abajo
                    if rng.random() < 0.08:
                        c = max(0, min(4, c + rng.choice([-1, 1])))
                    a[yy, xx] = STONE[c]
            x += wdt
    # grietas y musgo en juntas
    if rng.random() < 0.5:
        x, y = rng.randint(2, 13), rng.randint(2, 13)
        for _ in range(rng.randint(2, 4)):
            a[y, x] = STONE[0]
            x += rng.choice([-1, 0, 1]); y += 1
            if not (0 <= x < 16 and 0 <= y < 16):
                break
    for _ in range(rng.randint(0, 2)):
        y = rng.choice([0, 8]); x = rng.randint(0, 15)
        a[y, x] = MOSS[rng.randint(0, 1)]
    if top:
        # coronacion: losa de 4 px con borde de luz y algo de musgo
        for x in range(16):
            a[0, x] = COPING[0]
            a[1, x] = COPING[1]
            a[2, x] = COPING[1] if rng.random() > 0.15 else COPING[2]
            a[3, x] = COPING[3]
            a[4, x] = MORTAR[0]
        for _ in range(rng.randint(1, 3)):
            a[0, rng.randint(0, 15)] = MOSS[0]
    return a


def ledge_tile(bracket=False):
    a = np.zeros((16, 16, 4), dtype=np.uint8)
    for x in range(16):
        a[0, x] = list(PLANK[3]) + [255]
        a[1, x] = list(PLANK[2]) + [255]
        a[2, x] = list(PLANK[2] if x % 7 else PLANK[1]) + [255]
        a[3, x] = list(PLANK[1]) + [255]
        a[4, x] = list(PLANK[0]) + [255]
    if bracket:
        # escuadra de madera bajo la tabla
        for i in range(8):
            for x in range(6, 6 + max(1, 8 - i)):
                if x < 16:
                    a[5 + i, x] = list(PLANK[1] if x > 6 else PLANK[0]) + [255]
            a[5 + i, 6] = list(PLANK[0]) + [255]
    return a


def build_tiles(native, assets):
    rng = random.Random(11)
    tiles = []
    for i in range(4):
        tiles.append(np.dstack([stone_tile(rng), np.full((16, 16), 255, np.uint8)]))
    for i in range(2):
        tiles.append(np.dstack([stone_tile(rng, top=True), np.full((16, 16), 255, np.uint8)]))
    tiles += [ledge_tile(False), ledge_tile(True)]
    for i in range(2):  # 8-9: relleno con musgo en las juntas bajas
        tiles.append(np.dstack([mossy(stone_tile(rng), rng), np.full((16, 16), 255, np.uint8)]))
    atlas = Image.fromarray(np.concatenate(tiles, axis=1))
    save_pair(atlas, native, assets, "tiles.png")


# ------------------------------------------------------------------------------------------- fondos y pilar
def quantize(im, pal, thr=110):
    im = im.convert("RGBA")
    px = im.load()
    cache = {}
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < thr:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = P._nearest((r, g, b), pal, cache) + (255,)
    return im


# estandartes pintados en la sala del 2D (x0, y0, x1, y1): los de la paleta Castillo cuelgan de la arqueria
FAR_BANNERS = [(216, 180, 272, 290), (416, 180, 476, 288), (554, 180, 612, 290),
               (764, 180, 822, 292), (898, 180, 958, 290), (1104, 180, 1164, 292)]


def remove_far_banners(im):
    """Tapa cada estandarte con muro del mismo nivel de hiladas, desplazado en horizontal: busca el desplazamiento
    cuyo borde casa mejor con el muro de alrededor y que no pise otro estandarte."""
    a = np.array(im.convert("RGBA")).astype(np.int32)
    out = a.copy()
    w = a.shape[1]
    for (x0, y0, x1, y1) in FAR_BANNERS:
        bw = x1 - x0
        best = None
        for dx in list(range(bw + 4, bw + 90)) + [-d for d in range(bw + 4, bw + 90)]:
            sx0, sx1 = x0 + dx, x1 + dx
            if sx0 < 0 or sx1 > w:
                continue
            if any(sx0 < bx1 and sx1 > bx0 for (bx0, _, bx1, _) in FAR_BANNERS):
                continue
            src = a[y0:y1, sx0:sx1, :3]
            # borde: columna izquierda/derecha y fila de abajo contra los vecinos del hueco
            e = (np.abs(src[:, 0] - a[y0:y1, x0 - 1, :3]).sum() + np.abs(src[:, -1] - a[y0:y1, x1, :3]).sum()
                 + np.abs(src[-1] - a[y1, x0:x1, :3]).sum() + np.abs(src[0] - a[y0 - 1, x0:x1, :3]).sum())
            if best is None or e < best[0]:
                best = (e, dx)
        out[y0:y1, x0:x1] = a[y0:y1, x0 + best[1]:x1 + best[1]]
    return Image.fromarray(out.astype(np.uint8))


def build_bg(native, assets):
    # fondo lejano: la sala de armas del 2D original (arcos, lamparas y estandartes), sin el suelo
    far = Image.open(OLD / "backgrounds" / "room2_arena_bg.png").convert("RGBA")
    far = far.crop((0, 0, far.width, 560))
    far = remove_far_banners(far)
    wide = far  # a pixel de juego 1:1 ya cubre el recorrido del paralaje (1241 px de ancho)
    if BG_FAR_PAL:
        wide = quantize(wide, BG_FAR_PAL)
    save_pair(wide, native, assets, "bg_far.png")
    # plano medio: la arqueria de Blender, reducida a pixel de juego y ajustada a la paleta del mundo
    mid = Image.open(ROOT / "art" / "lateral_pintado" / "environment" / "claustro_side" / "bg_mid.png").convert("RGBA")
    mid = mid.resize((mid.width // UP, mid.height // UP), Image.BOX)
    mid = quantize(mid, BG_MID_PAL)
    save_pair(mid, native, assets, "bg_mid.png")
    return wide.size, mid.size


def build_props(native, assets):
    """Antorcha de pared (3 fotogramas de llama) y estandarte rojo, en la paleta Castillo."""
    CP = CASTLE
    con, iron, rust = CP.ramp("contorno")[0], CP.ramp("hierro"), CP.ramp("oxido")
    wood, light, red, sh = CP.ramp("madera"), CP.ramp("luz"), CP.ramp("estandarte")[0], CP.ramp("sombra_profunda")[0]
    frames = []
    flames = [["..a..", ".aba.", ".abc.", "abcba", ".bcb.", "..c.."],
              ["...a.", "..ab.", ".abc.", ".bcba", ".bcb.", "..c.."],
              [".a...", ".ba..", ".bca.", "abcb.", ".bcb.", "..c.."]]
    fcol = {"a": rust[1], "b": light[0], "c": light[2]}
    for fl in flames:
        a = np.zeros((18, 9, 4), np.uint8)
        put = lambda x, y, c: a.__setitem__((y, x), list(c) + [255])
        for j, row in enumerate(fl):
            for i, ch in enumerate(row):
                if ch in fcol:
                    put(2 + i, j, fcol[ch])
        for y in range(6, 13):                      # mango de madera
            put(4, y, wood[3] if y < 9 else wood[2])
            put(5, y, wood[1])
        for x in range(2, 8):                       # copa de hierro
            put(x, 6, iron[1] if x % 2 else rust[0])
        for y in range(12, 17):                     # soporte a la pared
            put(4, y, iron[1])
        for x in range(2, 7):
            put(x, 16, iron[0])
        put(3, 15, iron[1]); put(5, 15, rust[0])
        frames.append(Image.fromarray(outline_soft(a, con)))
    torch = Image.new("RGBA", (9 * 3, 18))
    for i, f in enumerate(frames):
        torch.paste(f, (i * 9, 0))
    save_pair(torch, native, assets, "torch.png")
    # estandarte: barra de hierro, pano rojo con pliegues y remate en punta, emblema de pergamino
    w, h = 14, 30
    b = np.zeros((h, w, 4), np.uint8)
    put = lambda x, y, c: b.__setitem__((y, x), list(c) + [255])
    for x in range(0, w):
        put(x, 1, iron[1] if 0 < x < w - 1 else rust[1])
    for y in range(2, h):
        depth = y - 22
        for x in range(2, w - 2):
            if depth > 0 and abs(x - (w - 1) / 2) < depth * 0.9 - 0.5:
                continue                              # punta en V
            fold = (x - 2) % 4
            put(x, y, sh if fold == 3 else red)
    for y, x in [(9, 6), (9, 7), (10, 5), (10, 8), (11, 6), (11, 7), (12, 6), (12, 7), (13, 5), (13, 8)]:
        put(x, y, light[0])                           # emblema
    put(5, 11, rust[1]); put(8, 11, rust[1])
    banner = Image.fromarray(outline_soft(b, con))
    save_pair(banner, native, assets, "banner.png")
    return torch.size, banner.size


def outline_soft(a, color):
    h, w, _ = a.shape
    op = a[..., 3] > 0
    out = a.copy()
    for y in range(h):
        for x in range(w):
            if op[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and op[yy, xx]:
                    out[y, x] = list(color) + [255]
                    break
    return out


def build_pillar(native, assets):
    """Pilar de Sal: columna de cristal facetada (Electric Cyan con aristas Fracture White), 22x48."""
    w, h = 22, 48
    ice = [P.hsl(200, 80, 20), P.hsl(196, 90, 32), P.hsl(194, 95, 46), P.hsl(192, 100, 62), P.hsl(190, 100, 76)]
    edge = P.FRACTURE_WHITE
    a = np.zeros((h, w, 4), dtype=np.uint8)
    rng = random.Random(5)
    # tres prismas apretados: central alto, laterales mas bajos
    prisms = [(2, 9, 12), (6, 16, 0), (13, 20, 9)]  # x0, x1, alto de la punta (y donde empieza)
    for x0, x1, top in prisms:
        mid = (x0 + x1) / 2
        for x in range(x0, x1):
            # punta en diagonal hacia el centro del prisma
            tip = top + int(abs(x + 0.5 - mid) * 1.3)
            for y in range(tip, h):
                f = (x - x0) / max(1, x1 - x0 - 1)
                c = 3 if f < 0.35 else 2 if f < 0.7 else 1
                if y > h - 6:
                    c = max(0, c - 1)
                a[y, x] = list(ice[c]) + [255]
            a[tip, x] = list(ice[4]) + [255]
        # arista luminosa
        for y in range(top + 2, h - 3):
            xx = int(mid - 1)
            if rng.random() > 0.12:
                a[y, xx] = list(edge) + [255]
    out = Image.fromarray(outline_fix_soft(a))
    save_pair(out, native, assets, "crystal_pillar.png")
    return out.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="novice,tiles,bg,props,pillar,level,devium")
    ap.add_argument("--palette", default="castle", choices=["castle", "bible"],
                    help="castle: paleta Castillo (marrones, base del nivel); bible: grises frios del art bible")
    args = ap.parse_args()
    if args.palette == "castle":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        use_castle_palette()
    only = set(args.only.split(","))
    nat = ROOT / "art" / "pixel"
    env = ROOT / "assets" / "environment" / "claustro_px"
    if "halbert" in only:
        build_halbert(nat / "halbert", ROOT / "assets" / "characters" / "halbert_px")
    if "novice" in only:
        build_novice(nat / "novice", ROOT / "assets" / "characters" / "novice_px")
    if "tiles" in only:
        build_tiles(nat / "claustro", env)
    kit_path = env / "side_kit.json"
    kit = json.loads(kit_path.read_text()) if kit_path.exists() else {}
    kit.update({"pixel": UP, "tile": 16 * UP, "tiles": {"file": "tiles.png", "fill": [0, 1, 2, 3], "top": [4, 5], "ledge": [6, 7], "moss": [8, 9]}})
    if "bg" in only:
        fs, ms = build_bg(nat / "claustro", env)
        kit["far"] = {"file": "bg_far.png", "size": [fs[0] * UP, fs[1] * UP]}
        kit["mid"] = {"file": "bg_mid.png", "size": [ms[0] * UP, ms[1] * UP]}
    if "mid" in kit:
        # columnas y dintel de la arqueria: los estandartes cuelgan en los huecos, nunca delante de una columna
        al = np.array(Image.open(nat / "claustro" / "bg_mid.png").convert("RGBA"))[..., 3] > 0
        h = al.shape[0]
        solid = [y for y in range(h // 2, h) if al[y].mean() > 0.9]
        lintel = max(y for y in solid if y < solid[0] + 30) if solid else h // 2
        col = al[lintel + 15:h - 30].mean(0) > 0.5
        runs, x = [], 0
        while x < len(col):
            if col[x]:
                s0 = x
                while x < len(col) and col[x]:
                    x += 1
                runs.append([s0 * UP, x * UP])
            x += 1
        kit["mid"]["columns"] = runs
        kit["mid"]["lintel"] = (lintel + 9) * UP   # bajo los capiteles
    if "props" in only and CASTLE:
        ts, bs = build_props(nat / "claustro", env)
        kit["torch"] = {"file": "torch.png", "frames": 3, "size": [ts[0] * UP, ts[1] * UP]}
        kit["banner"] = {"file": "banner.png", "size": [bs[0] * UP, bs[1] * UP]}
    if "level" in only and CASTLE:
        import level_props
        kit["level"] = level_props.build(nat / "claustro", env, save_pair, up)
    if "devium" in only:
        import level_props
        meta = level_props.build_devium(OLD / "bosses" / "boss_devium.png", nat / "devium",
                                        ROOT / "assets" / "characters" / "devium", save_pair)
        (ROOT / "assets" / "characters" / "devium" / "devium_side.json").write_text(json.dumps(meta, indent=1))
    if "pillar" in only:
        ps = build_pillar(nat / "claustro", env)
        kit["pillar"] = {"file": "crystal_pillar.png", "size": [ps[0] * UP, ps[1] * UP],
                         "pivot": [ps[0] * UP / 2, (ps[1] - 1) * UP], "top": 2 * UP}
    env.mkdir(parents=True, exist_ok=True)
    kit_path.write_text(json.dumps(kit, indent=1))
    print("ok")


if __name__ == "__main__":
    main()
