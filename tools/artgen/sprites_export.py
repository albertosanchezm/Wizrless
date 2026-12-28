"""Exporta las hojas de render_iso.py (modo animacion) a Godot y a un GIF de vista previa.

Lee <dir>/<name>_sheets.json (lo escribe render_iso.py) y genera:
  - <name>.tres: SpriteFrames de Godot 4 con animaciones <anim>_<dir> (n, ne, e, se, s, sw, w, nw).
  - <name>_preview.gif: las animaciones seguidas en una direccion (SE por defecto) sobre fondo oscuro.

Uso:
    python tools/artgen/sprites_export.py assets/characters/halbert/halbert_sheets.json \
        --fps idle=12,walk=12,cast=15 --no-loop cast --gif-dir se

Pivote: las celdas no estan centradas en los pies. En un AnimatedSprite2D (centered = true) usa
offset = (ancho/2 - pivote_x, alto/2 - pivote_y); el script lo imprime y lo guarda en el json.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def res_path(p):
    return "res://" + Path(p).resolve().relative_to(ROOT).as_posix()


def write_tres(meta, sheet_dir, fps, no_loop, out):
    cw, ch = meta["cell"]
    ext, subs, anims = [], [], []
    for ai, (an, fname) in enumerate(meta["anims"].items()):
        eid = f"{ai + 1}_{an}"
        ext.append(f'[ext_resource type="Texture2D" path="{res_path(sheet_dir / fname)}" id="{eid}"]')
        for ri, dn in enumerate(meta["rows"]):
            frames = []
            for f in range(meta.get("anim_frames", {}).get(an, meta["frames"])):
                sid = f"AtlasTexture_{an}_{dn}_{f}"
                subs.append(f'[sub_resource type="AtlasTexture" id="{sid}"]\natlas = ExtResource("{eid}")\n'
                            f"region = Rect2({f * cw}, {ri * ch}, {cw}, {ch})")
                frames.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % sid)
            anims.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s_%s",\n"speed": %.1f\n}'
                         % (", ".join(frames), "false" if an in no_loop else "true", an, dn, fps.get(an, 12)))
    body = [f'[gd_resource type="SpriteFrames" load_steps={len(ext) + len(subs) + 1} format=3]', ""]
    body += ext + [""]
    for s in subs:
        body += [s, ""]
    body += ["[resource]", "animations = [" + ", ".join(anims) + "]", ""]
    out.write_text("\n".join(body), encoding="utf-8")


def write_gif(meta, sheet_dir, fps, direction, out, loops=None, bg=(28, 28, 34)):
    cw, ch = meta["cell"]
    ri = meta["rows"].index(direction)
    loops = loops or {"idle": 2, "walk": 3, "cast": 1, "thrust": 1, "hit": 1, "death": 1}
    frames, durs = [], []
    for an, fname in meta["anims"].items():
        sheet = Image.open(sheet_dir / fname).convert("RGBA")
        cells = [sheet.crop((f * cw, ri * ch, (f + 1) * cw, (ri + 1) * ch)) for f in range(meta.get("anim_frames", {}).get(an, meta["frames"]))]
        for _ in range(loops.get(an, 1)):
            for c in cells:
                im = Image.new("RGBA", (cw, ch), bg + (255,))
                im.alpha_composite(c)
                frames.append(im.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT))
                durs.append(round(1000 / fps.get(an, 12)))
        durs[-1] += 250  # pausa entre animaciones
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("meta")
    p.add_argument("--fps", default="idle=12,walk=12,cast=15")
    p.add_argument("--no-loop", default="cast", help="animaciones sin bucle, separadas por comas")
    p.add_argument("--gif-dir", default="se")
    a = p.parse_args()
    meta_path = Path(a.meta).resolve()
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    sheet_dir = meta_path.parent
    fps = {k: float(v) for k, v in (x.split("=") for x in a.fps.split(","))}
    no_loop = {x for x in a.no_loop.split(",") if x}
    cw, ch = meta["cell"]
    px, py = meta["pivot"]
    meta["godot_offset"] = [round(cw / 2 - px, 1), round(ch / 2 - py, 1)]
    meta["fps"] = fps
    meta_path.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    tres = sheet_dir / f"{meta['name']}.tres"
    write_tres(meta, sheet_dir, fps, no_loop, tres)
    gif = sheet_dir / f"{meta['name']}_preview.gif"
    write_gif(meta, sheet_dir, fps, a.gif_dir, gif)
    print(f"{tres.relative_to(ROOT)}  ({len(meta['anims']) * len(meta['rows'])} animaciones)")
    print(f"{gif.relative_to(ROOT)}")
    print(f"AnimatedSprite2D.offset = Vector2{tuple(meta['godot_offset'])}  (pies en el origen del nodo)")


if __name__ == "__main__":
    main()
