"""Motor del pipeline de animacion por piezas (cutout) para pixel art.

A partir de UN sprite de referencia (una celda) se recortan piezas con poligonos (capucha, manto, torso, falda,
capa, brazo...), se montan en una jerarquia de huesos 2D y cada fotograma se compone transformando las piezas
(traslacion, giro, escala y una deformacion por filas para telas: cizalla, vuelo y recogido). Los giros se hacen
al estilo RotSprite (Scale2x tres veces y muestreo al vecino mas cercano), asi que no aparecen colores nuevos.
Despues: paleta exacta de la referencia, contorno de 1 px donde el corte lo perdio, limpieza de pixeles sueltos y
metricas de consistencia (silueta frente al fotograma anterior y colores frente a la referencia).

El rig (piezas y huesos) va en un json; las animaciones son listas de poses (ver halbert_anims.py).
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# ------------------------------------------------------------------------------------------ RotSprite
def _pack(a):
    return (a[..., 0].astype(np.uint32) << 24) | (a[..., 1].astype(np.uint32) << 16) | \
           (a[..., 2].astype(np.uint32) << 8) | a[..., 3].astype(np.uint32)


def _unpack(p):
    return np.stack([(p >> 24) & 255, (p >> 16) & 255, (p >> 8) & 255, p & 255], -1).astype(np.uint8)


def scale2x(p):
    """Scale2x (EPX) sobre una imagen empaquetada en uint32."""
    P = np.pad(p, 1, mode="edge")
    B, D, E, F, H = P[:-2, 1:-1], P[1:-1, :-2], P[1:-1, 1:-1], P[1:-1, 2:], P[2:, 1:-1]
    h, w = p.shape
    o = np.empty((h * 2, w * 2), dtype=p.dtype)
    o[0::2, 0::2] = np.where((D == B) & (B != H) & (D != F), D, E)
    o[0::2, 1::2] = np.where((B == F) & (B != D) & (F != H), F, E)
    o[1::2, 0::2] = np.where((D == H) & (D != B) & (H != F), D, E)
    o[1::2, 1::2] = np.where((H == F) & (D != H) & (B != F), F, E)
    return o


UPK = 8  # factor de ampliacion para girar (3 pasadas de Scale2x)


def upscale8(a):
    p = _pack(a)
    for _ in range(3):
        p = scale2x(p)
    return p


# ------------------------------------------------------------------------------------------ afines
def T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def R(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)  # y hacia abajo: + = horario


def S(sx, sy):
    return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], float)


def local(pivot, dx=0.0, dy=0.0, rot=0.0, sx=1.0, sy=1.0):
    px, py = pivot
    return T(px + dx, py + dy) @ R(rot) @ S(sx, sy) @ T(-px, -py)


# ------------------------------------------------------------------------------------------ rig
class Rig:
    """Piezas recortadas de la referencia y su jerarquia.

    rig json:
      cell: [w, h]                 tamano de celda (el de la referencia)
      out_cell: [w, h]             tamano de celda de salida (puede ser mayor, mismo pivote de pies)
      feet: [x, y]                 pivote en los pies (referencia)
      outline: [r, g, b]           color de contorno
      parts: [{name, parent, pivot, z, poly: [[x,y],...] (o rect), warp: {y0, cx, hw} opcional}]
        las piezas se reclaman en el orden de la lista: un pixel pertenece a la primera que lo contiene.
    """

    def __init__(self, ref: Image.Image, spec: dict, extra_layers: dict | None = None):
        self.spec = spec
        self.ref = np.array(ref.convert("RGBA"))
        self.cell = tuple(spec["cell"])
        self.out = tuple(spec.get("out_cell", spec["cell"]))
        self.off = ((self.out[0] - self.cell[0]) // 2, self.out[1] - self.cell[1])  # pies alineados abajo
        self.outline = tuple(spec["outline"])
        self.palette = sorted({tuple(c) for c in self.ref[self.ref[..., 3] > 0][:, :3].tolist()})
        self.parts = {}
        claimed = np.zeros(self.ref.shape[:2], bool)
        h, w = self.ref.shape[:2]
        for p in spec["parts"]:
            m = Image.new("L", (w, h), 0)
            d = ImageDraw.Draw(m)
            if "rect" in p:
                x0, y0, x1, y1 = p["rect"]
                d.rectangle([x0, y0, x1, y1], fill=255)
            else:
                d.polygon([tuple(v) for v in p["poly"]], fill=255)
            mask = (np.array(m) > 0) & ~claimed & (self.ref[..., 3] > 0)
            claimed |= mask
            img = self.ref.copy()
            img[~mask] = 0
            self.parts[p["name"]] = {**p, "mask": mask, "img": img}
        # capas extra (ojos encendidos, grietas): imagen del mismo tamano que la referencia, se reparten igual
        self.layers = {}
        for lname, limg in (extra_layers or {}).items():
            la = np.array(limg.convert("RGBA"))
            self.layers[lname] = {n: np.where(pp["mask"][..., None], la, 0).astype(np.uint8) for n, pp in self.parts.items()}
        self._up = {}

    def up(self, name, layer=None):
        key = (name, layer)
        if key not in self._up:
            img = self.parts[name]["img"] if layer is None else self.layers[layer][name]
            self._up[key] = upscale8(img)
        return self._up[key]

    def world(self, name, pose):
        """Matriz de la pieza (referencia -> celda de salida) con la de sus padres."""
        p = self.parts[name]
        tr = pose.get(name, {})
        M = local(p["pivot"], tr.get("dx", 0), tr.get("dy", 0), tr.get("rot", 0), tr.get("sx", 1), tr.get("sy", 1))
        parent = p.get("parent")
        if parent:
            return self.world(parent, pose) @ M
        root = pose.get("_root", {})
        piv = root.get("pivot", self.spec["feet"])
        Mr = local(piv, root.get("dx", 0), root.get("dy", 0), root.get("rot", 0), root.get("sx", 1), root.get("sy", 1))
        return T(*self.off) @ Mr @ M

    def render(self, pose, layer=None, hide=()):
        """Compone un fotograma. pose: {pieza: {dx, dy, rot, sx, sy, shear, flare, tuck}, _root: {...},
        _feet: [[x, y], ...] (botas sueltas), _hide: [piezas]}."""
        W, H = self.out
        out = np.zeros((H, W), np.uint32)
        ys, xs = np.mgrid[0:H, 0:W]
        pts = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5, np.ones(W * H)])
        hidden = set(hide) | set(pose.get("_hide", []))
        order = sorted(self.parts.values(), key=lambda p: (pose.get(p["name"], {}).get("z", p["z"])))
        for p in order:
            name = p["name"]
            if name in hidden:
                continue
            M = self.world(name, pose)
            src = np.linalg.inv(M) @ pts
            u, v = src[0], src[1]
            w = p.get("warp")
            tr = pose.get(name, {})
            if w and any(tr.get(k, 0) for k in ("shear", "flare", "tuck")):
                y0, cx, hw = w["y0"], w["cx"], w["hw"]
                length = w.get("len", self.cell[1] - y0)
                tuck = tr.get("tuck", 0.0)
                vv = np.where(v > y0, y0 + (v - y0) / max(0.2, 1 - tuck), v)
                t = np.clip((vv - y0) / length, 0, 1) * (vv > y0)
                s = 1 + tr.get("flare", 0.0) * t / hw
                u = cx + (u - cx - tr.get("shear", 0.0) * t) / s
                v = vv
            up = self.up(name, layer)
            uh, uw = up.shape
            iu = np.floor(u * UPK).astype(int)
            iv = np.floor(v * UPK).astype(int)
            ok = (iu >= 0) & (iu < uw) & (iv >= 0) & (iv < uh)
            col = np.zeros(W * H, np.uint32)
            col[ok] = up[iv[ok], iu[ok]]
            col = col.reshape(H, W)
            opaque = (col & 255) > 0
            out[opaque] = col[opaque]
        img = _unpack(out)
        if layer is None:
            for fx, fy in pose.get("_feet", []):
                self._boot(img, int(round(fx + self.off[0])), int(round(fy + self.off[1])))
        return img

    def _boot(self, a, x, y):
        """Bota de 3x2 bajo la tunica (los pies no existen en la referencia)."""
        dark, mid = (38, 23, 38), (61, 43, 64)
        for dx, dy, c in [(0, 0, mid), (1, 0, mid), (2, 0, dark), (0, 1, dark), (1, 1, dark), (2, 1, dark), (3, 1, dark)]:
            xx, yy = x + dx, y + dy
            if 0 <= xx < a.shape[1] and 0 <= yy < a.shape[0] and a[yy, xx, 3] == 0:
                a[yy, xx] = list(c) + [255]


# ------------------------------------------------------------------------------------------ postproceso
def _shift(m, dx, dy):
    """Desplaza una mascara sin dar la vuelta por los bordes (np.roll la daria)."""
    o = np.zeros_like(m)
    h, w = m.shape
    o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return o


def to_palette(a, pal):
    pal_a = np.array(pal, float)
    op = a[..., 3] > 0
    cols = a[op][:, :3].astype(float)
    if len(cols):
        d = 2 * (cols[:, None, 0] - pal_a[None, :, 0]) ** 2 + 4 * (cols[:, None, 1] - pal_a[None, :, 1]) ** 2 + \
            3 * (cols[:, None, 2] - pal_a[None, :, 2]) ** 2
        a[op, :3] = pal_a[d.argmin(1)].astype(np.uint8)
    a[..., 3] = np.where(op, 255, 0)
    return a


def add_outline(a, color):
    """Contorno de 1 px fuera de lo opaco donde el vecino no es ya contorno (bordes de corte y giros)."""
    op = a[..., 3] > 0
    is_ol = op & np.all(a[..., :3] == color, -1)
    body = op & ~is_ol
    need = np.zeros_like(op)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        need |= _shift(body, dx, dy)
    need &= ~op
    a[need] = list(color) + [255]
    return a


def _outside(op):
    """Transparente que llega al borde de la celda sin cruzar nada opaco (4 vecinos): el exterior de la figura."""
    free = np.pad(~op, 1, constant_values=True)
    out = np.zeros_like(free)
    out[0, :] = out[-1, :] = out[:, 0] = out[:, -1] = True
    while True:
        grown = out.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            grown |= _shift(out, dx, dy)
        grown &= free
        if (grown == out).all():
            return out[1:-1, 1:-1]
        out = grown


def clean(a, color):
    """Quita pixeles sueltos (sin vecinos opacos) y contorno que no toca cuerpo. El negro encerrado dentro de la
    figura (la cara bajo la capucha, del mismo color que el contorno) no es contorno huerfano: se conserva."""
    src = a.copy()
    op = a[..., 3] > 0
    n4 = sum(_shift(op, dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    a[op & (n4 == 0)] = 0
    op = a[..., 3] > 0
    is_ol = op & np.all(a[..., :3] == color, -1)
    body = op & ~is_ol
    n8 = sum(_shift(body, dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
    a[is_ol & (n8 == 0)] = 0
    op = a[..., 3] > 0
    keep = ~op & (src[..., 3] > 0) & ~_outside(op)
    a[keep] = src[keep]
    return a


def post(a, rig):
    a = to_palette(a, rig.palette)
    a = clean(a, rig.outline)
    a = add_outline(a, rig.outline)
    return a


def metrics(frames, ref):
    """Por fotograma: IoU de silueta con el anterior (y con el primero en el primero) y distancia de histograma
    de colores con la referencia (0 = misma proporcion de colores)."""
    def hist(a):
        op = a[..., 3] > 0
        cols = [tuple(c) for c in a[op][:, :3].tolist()]
        hst = {}
        for c in cols:
            hst[c] = hst.get(c, 0) + 1
        n = max(1, len(cols))
        return {k: v / n for k, v in hst.items()}

    href = hist(ref)
    out = []
    prev = None
    for f in frames:
        op = f[..., 3] > 0
        if prev is None:
            iou = 1.0
        else:
            pv = prev[..., 3] > 0
            iou = float((op & pv).sum() / max(1, (op | pv).sum()))
        hf = hist(f)
        keys = set(hf) | set(href)
        dist = 0.5 * sum(abs(hf.get(k, 0) - href.get(k, 0)) for k in keys)
        out.append({"iou_prev": round(iou, 3), "color_dist": round(dist, 3), "pixels": int(op.sum())})
        prev = f
    return out


# ------------------------------------------------------------------------------------------ salida
def strip(frames):
    h, w = frames[0].shape[:2]
    o = np.zeros((h, w * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):
        o[:, i * w:(i + 1) * w] = f
    return Image.fromarray(o)


def upx(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def gif(frames, path, fps, k=4, bg=(46, 46, 58)):
    ims = []
    for f in frames:
        b = Image.new("RGBA", (f.shape[1], f.shape[0]), bg + (255,))
        b.alpha_composite(Image.fromarray(f))
        ims.append(upx(b.convert("RGB"), k))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0)


def contact_sheet(anims, path, k=3, bg=(46, 46, 58)):
    """anims: [(nombre, [frames])]."""
    from PIL import ImageFont
    h, w = anims[0][1][0].shape[:2]
    cols = max(len(fr) for _, fr in anims)
    lab = 110
    sheet = Image.new("RGB", (lab + cols * w * k, len(anims) * (h * k + 4)), bg)
    d = ImageDraw.Draw(sheet)
    for j, (name, fr) in enumerate(anims):
        y = j * (h * k + 4)
        d.text((6, y + h * k // 2 - 6), f"{name} ({len(fr)})", fill=(230, 230, 230))
        for i, f in enumerate(fr):
            sheet.paste(upx(Image.fromarray(f), k), (lab + i * w * k, y), upx(Image.fromarray(f), k))
    sheet.save(path)


def write_tres(path, res_dir, anims, cell, fps):
    """SpriteFrames de Godot 4 (texto) con una hoja por animacion. anims: [(nombre, n, loop)]."""
    lines = []
    subs = []
    ext = []
    anim_entries = []
    sid = 0
    for i, (name, n, loop) in enumerate(anims):
        eid = f"{i + 1}_{name}"
        ext.append(f'[ext_resource type="Texture2D" path="{res_dir}/halbert_{name}.png" id="{eid}"]')
        frames = []
        for f in range(n):
            sid += 1
            subs.append(f'[sub_resource type="AtlasTexture" id="at_{sid}"]\natlas = ExtResource("{eid}")\n'
                        f'region = Rect2({f * cell[0]}, 0, {cell[0]}, {cell[1]})')
            frames.append('{"duration": 1.0, "texture": SubResource("at_%d")}' % sid)
        anim_entries.append('{"frames": [%s], "loop": %s, "name": &"%s", "speed": %.1f}'
                            % (", ".join(frames), "true" if loop else "false", name, fps.get(name, 10.0)))
    lines.append(f'[gd_resource type="SpriteFrames" load_steps={len(ext) + len(subs) + 1} format=3]\n')
    lines += [e + "\n" for e in ext]
    lines += [s + "\n" for s in subs]
    lines.append("[resource]\nanimations = [" + ", ".join(anim_entries) + "]\n")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
