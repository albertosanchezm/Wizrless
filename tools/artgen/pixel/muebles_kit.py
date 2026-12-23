"""Lleva el mobiliario aprobado (muebles.py, lamina 1A-5C) al juego.

  python tools/artgen/pixel/muebles.py art/pixel/muebles     # nativas (no se tocan)
  python tools/artgen/pixel/muebles_kit.py                   # x4 + kit para el nivel

Lee las nativas de art/pixel/muebles/ (las de la lamina, tal cual) y las guarda x4 con vecino mas cercano en
assets/props/castillo/, mas muebles_kit.json con el tamano de cada pieza en unidades de mundo. El nivel las coloca
desde data/levels/*.json ("muebles": [[id, x, y], ...], apoyadas en el suelo del tile y): son decorado, sin
colision y detras de los personajes.

Llamas (velas de 2A y 5A, cirio 5B, brasero 5C): tira de 4 fotogramas en la que solo cambian los pixeles de la
llama (el 0 es la nativa tal cual); los puntos de llama van al kit ("luces") para el halo calido del nivel. Para
saber donde estan las llamas se vuelve a dibujar cada pieza con muebles.py anotando las velas que pinta; la imagen
no se toca.
"""
import json
from pathlib import Path

from PIL import Image

import muebles as M

ROOT = Path(__file__).resolve().parents[3]
NAT = ROOT / "art" / "pixel" / "muebles"
OUT = ROOT / "assets" / "props" / "castillo"
UP = 4
NOMBRES = {
    "1A": "Catre de novicio", "1B": "Cama del maestro", "1C": "Litera",
    "2A": "Mesa del refectorio", "2B": "Mesa noble", "2C": "Escritorio",
    "3A": "Estantería de libros", "3B": "Estantería de alquimia", "3C": "Libros prohibidos",
    "4A": "Baúl plano", "4B": "Cofre curvo", "4C": "Arcón tallado",
    "5A": "Candelabro", "5B": "Cirio", "5C": "Brasero",
}


FLAME = [M.RGB[c] for c in ("r", "o2", "m5", "v1", "v2", "v3")]   # de lo mas frio a lo mas caliente
FN = {"1A": M.cama_a, "1B": M.cama_b, "1C": M.cama_c, "2A": M.mesa_a, "2B": M.mesa_b, "2C": M.mesa_c,
      "3A": M.est_a, "3B": M.est_b, "3C": M.est_c, "4A": M.arc_a, "4B": M.arc_b, "4C": M.arc_c,
      "5A": M.luz_a, "5B": M.luz_b, "5C": M.luz_c}
# llamas que no salen de S.vela, en coordenadas de dibujo de muebles.py: (x0, y0, x1, y1) inclusive, tipo de luz
EXTRA = {"5B": [((8, 0, 11, 5), "cirio")], "5C": [((2, 0, 31, 11), "brasero")]}
# mesas que pueden ser repisa en el nivel: fila del canto claro del tablero (en la nativa)
TABLERO = {"2A": 10}


def flames(pid):
    """[(caja en la imagen final, tipo)]: redibuja la pieza anotando velas y el recorte final de S.fin"""
    rec = {"velas": [], "bbox": None}
    vela0, fin0 = M.S.vela, M.S.fin

    def vela(s, x, y, h, w=2):
        cx = x + w // 2 - (0 if w % 2 else 1)
        rec["velas"].append((cx, y - 5, cx + 1, y - 2))
        return vela0(s, x, y, h, w)

    def fin(s):
        out = fin0(s)
        # el recorte de fin: bbox de la imagen con contorno; se rehace igual para saber el desplazamiento
        q = s.im.copy()
        a = s.im.load(); b = q.load(); W_, H_ = s.im.size
        for yy in range(H_):
            for xx in range(W_):
                if a[xx, yy][3] == 0 and any(0 <= xx + i < W_ and 0 <= yy + j < H_ and a[xx + i, yy + j][3]
                                             for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    b[xx, yy] = (1, 1, 1, 255)
        rec["bbox"] = q.getbbox()
        return out

    M.S.vela, M.S.fin = vela, fin
    try:
        FN[pid]()
    finally:
        M.S.vela, M.S.fin = vela0, fin0
    bx, by = rec["bbox"][:2]
    boxes = [(b, "vela") for b in rec["velas"]] + EXTRA.get(pid, [])
    return [((x0 + 1 - bx, y0 + 1 - by, x1 + 1 - bx, y1 + 1 - by), kind) for (x0, y0, x1, y1), kind in boxes]


def flame_frames(im, boxes, n=4):
    """n fotogramas: el 0 es im; en los demas cada pixel de llama sube o baja un tono segun su sitio y el
    fotograma (parpadeo); el brasero ademas toma el color del pixel de abajo o de arriba (lenguas que suben)"""
    frames = [im]
    src = im.load()
    for k in range(1, n):
        f = im.copy()
        p = f.load()
        for (x0, y0, x1, y1), kind in boxes:
            for y in range(max(0, y0), min(im.height, y1 + 1)):
                for x in range(max(0, x0), min(im.width, x1 + 1)):
                    c = src[x, y]
                    if c not in FLAME:
                        continue
                    if kind == "brasero":
                        d = ((x + k * 2 + (x // 3)) % 3) - 1
                        c2 = src[x, min(im.height - 1, max(0, y + d))]
                        if c2 in FLAME:
                            c = c2
                    i = FLAME.index(c)
                    step = (0, 1, 0, -1)[(x * 3 + y + k) % 4]
                    p[x, y] = FLAME[min(len(FLAME) - 1, max(1 if i else 0, i + step))]
        frames.append(f)
    return frames


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kit = {"pixel": UP, "piezas": {}}
    for pid, nombre in NOMBRES.items():
        im = Image.open(NAT / f"{pid}.png").convert("RGBA")
        boxes = flames(pid)
        frames = flame_frames(im, boxes) if boxes else [im]
        assert frames[0].tobytes() == im.tobytes()
        strip = Image.new("RGBA", (im.width * len(frames), im.height))
        for i, f in enumerate(frames):
            strip.paste(f, (i * im.width, 0))
        strip.resize((strip.width * UP, strip.height * UP), Image.NEAREST).save(OUT / f"{pid}.png")
        kit["piezas"][pid] = {"file": f"{pid}.png", "nombre": nombre, "size": [im.width * UP, im.height * UP],
                              "frames": len(frames)}
        if boxes:
            # capa de llama aparte (solo esos pixeles, en todos los fotogramas): el nivel oscurece el mueble para
            # que se lea como fondo y deja la llama con su color
            fl = Image.new("RGBA", strip.size)
            sp, fp = strip.load(), fl.load()
            for i in range(len(frames)):
                for (x0, y0, x1, y1), _k in boxes:
                    for y in range(max(0, y0), min(im.height, y1 + 1)):
                        for x in range(max(0, x0), min(im.width, x1 + 1)):
                            c = sp[i * im.width + x, y]
                            if c in FLAME:
                                fp[i * im.width + x, y] = c
            fl.resize((fl.width * UP, fl.height * UP), Image.NEAREST).save(OUT / f"{pid}_llama.png")
            kit["piezas"][pid]["llama"] = f"{pid}_llama.png"
        if pid in TABLERO:   # tablero: [x0, x1, alto] en unidades de mundo desde el pie
            y = TABLERO[pid]
            xs = [x for x in range(im.width) if im.getpixel((x, y))[3] and im.getpixel((x, y))[:3] == M.RGB["m5"][:3]]
            kit["piezas"][pid]["tablero"] = [round((xs[0] - im.width / 2) * UP), round((xs[-1] + 1 - im.width / 2) * UP),
                                             (im.height - y) * UP]
        if boxes:   # punto de cada llama, en unidades de mundo desde el pie (centro abajo)
            kit["piezas"][pid]["luces"] = [
                [round(((x0 + x1 + 1) / 2 - im.width / 2) * UP), round(((y0 + y1 + 1) / 2 - im.height) * UP), kind]
                for (x0, y0, x1, y1), kind in boxes]
    (OUT / "muebles_kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False), encoding="utf-8")
    print("ok", len(kit["piezas"]), "piezas en", OUT)


if __name__ == "__main__":
    main()
