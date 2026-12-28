"""Iconos de ataque del HUD (128x128, fondo transparente) dibujados con PIL: formas luminosas por rama.
La Lanza de cristal y el Muro de escarcha usan renders de Blender (assets/vfx/crystal).

Uso: python tools/artgen/icons_combat.py assets/ui/icons
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 128
SS = 4  # supermuestreo


def canvas():
    return Image.new("RGBA", (S * SS, S * SS), (0, 0, 0, 0))


def glow(img, radius, strength=1.0):
    """capa de brillo: desenfoque del dibujo, sumado debajo"""
    g = img.filter(ImageFilter.GaussianBlur(radius * SS))
    if strength != 1.0:
        r, gch, b, a = g.split()
        a = a.point(lambda v: min(255, int(v * strength)))
        g = Image.merge("RGBA", (r, gch, b, a))
    out = Image.alpha_composite(g, img)
    return out


def finish(img, path):
    img = img.resize((S, S), Image.LANCZOS)
    img.save(path)
    print("icono", path)


def P(x, y):
    return (x * SS, y * SS)


def ray(out):
    gold, white = (255, 196, 70, 255), (255, 250, 225, 255)
    im = canvas()
    d = ImageDraw.Draw(im)
    d.line([P(26, 102), P(108, 20)], fill=gold, width=9 * SS)
    d.line([P(26, 102), P(108, 20)], fill=white, width=3 * SS)
    d.ellipse([P(14, 90), P(38, 114)], fill=gold)
    d.ellipse([P(20, 96), P(32, 108)], fill=white)
    for k in range(8):  # rayos del sol de la lente
        a = k * math.pi / 4
        d.line([P(26 + math.cos(a) * 16, 102 + math.sin(a) * 16), P(26 + math.cos(a) * 24, 102 + math.sin(a) * 24)],
               fill=gold, width=3 * SS)
    finish(glow(im, 5, 1.4), out)


def solar_lance(out):
    gold, white = (255, 190, 60, 255), (255, 252, 235, 255)
    im = canvas()
    d = ImageDraw.Draw(im)
    tip, tail = (112, 16), (18, 110)
    ang = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
    nx, ny = -math.sin(ang), math.cos(ang)
    w = 13
    body = [P(tail[0] + nx * w, tail[1] + ny * w), P(tip[0], tip[1]), P(tail[0] - nx * w, tail[1] - ny * w)]
    d.polygon(body, fill=gold)
    w = 5
    core = [P(tail[0] + nx * w, tail[1] + ny * w), P(tip[0], tip[1]), P(tail[0] - nx * w, tail[1] - ny * w)]
    d.polygon(core, fill=white)
    for t in (0.35, 0.6):
        cx, cy = tail[0] + (tip[0] - tail[0]) * t, tail[1] + (tip[1] - tail[1]) * t
        d.line([P(cx + nx * 22, cy + ny * 22), P(cx - nx * 22, cy - ny * 22)], fill=gold, width=3 * SS)
    finish(glow(im, 6, 1.5), out)


def flare(out):
    mag, hot = (235, 40, 120, 255), (255, 215, 235, 255)
    im = canvas()
    d = ImageDraw.Draw(im)
    o = (24, 104)
    for spread, col, length in ((32, mag, 92), (20, (255, 110, 170, 255), 74), (9, hot, 50)):
        a0 = math.radians(-45 - spread)
        a1 = math.radians(-45 + spread)
        pts = [P(*o)]
        for i in range(13):
            a = a0 + (a1 - a0) * i / 12
            wob = 1.0 + 0.12 * math.sin(i * 2.1)
            pts.append(P(o[0] + math.cos(a) * length * wob, o[1] + math.sin(a) * length * wob))
        d.polygon(pts, fill=col)
    finish(glow(im, 5, 1.3), out)


def ember_mine(out):
    mag, hot = (230, 35, 110, 255), (255, 200, 225, 255)
    im = canvas()
    d = ImageDraw.Draw(im)
    c = (64, 72)
    for r, wdt in ((50, 5), (36, 3)):
        d.ellipse([P(c[0] - r, c[1] - r * 0.55), P(c[0] + r, c[1] + r * 0.55)], outline=mag, width=wdt * SS)
    for k in range(2):
        pts = []
        for i in range(3):
            a = 2 * math.pi * i / 3 + math.pi * k - math.pi / 2
            pts.append(P(c[0] + math.cos(a) * 30, c[1] + math.sin(a) * 17))
        d.polygon(pts, outline=mag, width=3 * SS)
    d.ellipse([P(c[0] - 10, c[1] - 7), P(c[0] + 10, c[1] + 7)], fill=hot)
    # chispa que sube
    d.line([P(64, 60), P(64, 20)], fill=mag, width=4 * SS)
    d.ellipse([P(58, 14), P(70, 26)], fill=hot)
    finish(glow(im, 5, 1.4), out)


def frost_wall(out, shell_png):
    sh = Image.open(shell_png).convert("RGBA")
    sh.thumbnail((118, 118), Image.LANCZOS)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    im.alpha_composite(sh, ((S - sh.width) // 2, (S - sh.height) // 2 + 4))
    im.save(out)
    print("icono", out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "assets/ui/icons"
    os.makedirs(out, exist_ok=True)
    ray(os.path.join(out, "ray.png"))
    solar_lance(os.path.join(out, "solar_lance.png"))
    flare(os.path.join(out, "flare.png"))
    ember_mine(os.path.join(out, "ember_mine.png"))
    frost_wall(os.path.join(out, "frost_wall.png"), "assets/vfx/crystal/crystal_shell.png")


main()
