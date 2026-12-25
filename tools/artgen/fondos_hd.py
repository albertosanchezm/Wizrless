"""Fondos realistas de la escuela, uno por estancia, generados como imagen (no pixel art).

Modelo: FLUX.2 [klein] base 4B (Apache-2.0) con Qwen3-4B y el VAE de FLUX.2, en ComfyUI Desktop (127.0.0.1:8000),
el mismo montaje que tools/artgen/retratos_hd.py.

  python tools/artgen/fondos_hd.py gen [--solo n1,g3_g4] [--seeds 2] [--seed0 100]
        genera art/fondos_escuela/raw/<nombre>_<seed>.png (si el archivo existe, se lo salta)
  python tools/artgen/fondos_hd.py cut <raw.png>
        recorta el fondo liso de una columna (InSPyReNet) en art/fondos_escuela/cut/
  python tools/artgen/fondos_hd.py game
        lleva las semillas elegidas (ELEGIDOS) a assets/environment/escuela_hd/
"""
import argparse
import json
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
from sprite_gen import queue_and_wait, upload_image  # noqa: E402

SERVER = "http://127.0.0.1:8000"
OUT = ROOT / "art" / "fondos_escuela"
GAME = ROOT / "assets" / "environment" / "escuela_hd"

LUGAR = "in a medieval gothic castle that houses an old school of sorcery, at night. "
FOTO = ("Photorealistic cinematic film still, real aged materials, worn stone, fine surface detail. Straight-on frontal "
        "view with the camera perpendicular to the back wall, level horizon, no tilt, the back wall parallel to the "
        "image and filling it from the left edge to the right edge, only a thin strip of floor at the very bottom. "
        "Low-key lighting, dim and moody, deep soft shadows, muted dark brown stone, restrained warm candlelight and "
        "faint cold moonlight, slight haze. Empty, no people, no animals, no text, no frame.")

# nombre: (ancho, alto en pixeles, descripcion). La proporcion es la de la sala con su margen de parallax.
SALAS = {
    "patio": (2304, 976, "Wide night panorama seen from the back courtyard of a huge medieval gothic castle in winter: "
              "a large full moon behind torn clouds in a deep blue starry sky, distant snowy mountains, and along the "
              "lower third the far wing of the castle with towers, steep roofs, buttresses and a few small lit "
              "windows. Photorealistic cinematic film still, matte painting quality, frontal view, level horizon, cold "
              "blue moonlight, dim and moody, light mist at the foot of the walls. No people, no text."),
    "t2": (2048, 720, "The arcade of a romanesque gothic cloister gallery at night, a long row of identical pointed "
           "stone arches on slender twin columns, dark vaulted corridor behind them with a couple of weak lanterns, "
           "straight horizontal stone cornice along the top, cold moonlight on the stone, light snow on the ledges. "),
    "t1": (2048, 720, "A tall old stone garden wall of a castle kitchen garden at night, covered with ivy and bare "
           "climbing vines, straight horizontal coping along the top, a small wooden greenhouse and tool shed "
           "leaning against it, espaliered fruit trees, wicker baskets, cold moonlight, light snow. "),
    "n1": (1600, 768, "A small austere stone prison-like cell of a novice " + LUGAR + "Rough rubble masonry wall, one "
           "tiny barred window with moonlight falling in, a straw mattress, a wooden stool, chains, a candle stub. "),
    "n2": (2560, 528, "A long dormitory corridor " + LUGAR + "A row of low heavy oak doors with iron bands set in thick "
           "stone walls, shallow vault ribs between them, small wall niches with candles. "),
    "n3": (1984, 688, "A grand gallery " + LUGAR + "A row of very tall gothic tracery windows with leaded glass, moonlight "
           "streaming through them onto the stone, a starry night outside, stone benches under the windows. "),
    "n4": (2304, 432, "A low common dormitory of novices " + LUGAR + "A row of simple wooden beds with grey wool blankets "
           "against the wall, small chests, timber beams, tiny high windows. "),
    "n5": (1984, 608, "A monastic lavatorium " + LUGAR + "A long carved stone washing trough with bronze taps under blind "
           "arches, wet stone, hanging linen towels, copper jugs, moonlight reflections of water on the wall. "),
    "n6": (1920, 624, "A study room " + LUGAR + "Rows of oak reading desks against the wall, tall shelves crowded with old "
           "leather books and scrolls, candles, inkwells, a narrow pointed window. "),
    "a1": (1920, 640, "An old classroom for young apprentices " + LUGAR + "A large blackboard with faint chalk circles, "
           "wooden benches and small desks, an abacus, hanging parchment charts, shelves. "),
    "a2_a3": (2816, 496, "A vast lecture hall " + LUGAR + "Long rows of tiered dark oak choir stalls along the wall, high "
              "pointed windows between stone pilasters, tall crimson banners, iron candle chandeliers, a carved "
              "lectern. "),
    "a4": (1920, 624, "A classroom of runes " + LUGAR + "Huge standing stone slabs with carved runes glowing very faintly "
           "violet, leaning against a rough masonry wall, chisels on a workbench, candles on the floor. "),
    "a5": (1920, 624, "A spell practice hall " + LUGAR + "Scorched and cracked stone wall, straw training dummies, round "
           "wooden targets with burn marks, racks of wooden staffs, sandbags, iron braziers. "),
    "a6": (1920, 640, "A gallery of masters " + LUGAR + "A long wall of dark wood panelling with large gilt-framed dark oil "
           "paintings of landscapes and castles, velvet drapes, candelabra, marble pedestals with urns. "),
    "g1": (2048, 544, "An upper gallery overlooking a great hall " + LUGAR + "A stone balustrade in front of deep pointed "
           "arches, tapestries, warm light of a huge hall rising from below. "),
    "g2": (2048, 544, "An antechamber " + LUGAR + "Monumental carved double oak doors under a pointed stone portal, suits "
           "of armour in niches, crimson tapestries on both sides, wall candles. "),
    "g3_g4": (2432, 768, "An enormous great banquet hall " + LUGAR + "Immensely high back wall with giant stained glass "
              "gothic windows, stone clustered pilasters, long crimson banners, a monumental fireplace with embers, "
              "hammerbeam timber roof lost in darkness, iron chandeliers with candles, long oak tables. "),
    "k1": (1920, 592, "A servants' dining room " + LUGAR + "Long plain wooden tables and benches, whitewashed stone wall "
           "stained by smoke, hanging pewter mugs and plates, a small hearth, onions and herbs hanging. "),
    "k2": (1792, 960, "A huge castle kitchen " + LUGAR + "Very high brick wall with two gigantic arched brick fireplaces "
           "with glowing embers and hanging cauldrons, rows of copper pans, a tall brick chimney, hooks and chains, "
           "work tables with vegetables. "),
    "k3": (2048, 528, "A bakery " + LUGAR + "A row of old brick bread ovens with arched mouths glowing orange, firewood "
           "stacks, long wooden peels, loaves of bread, flour sacks. "),
    "k4": (1920, 592, "A castle pantry " + LUGAR + "Deep wooden shelves full of clay jars, cheeses, sacks and baskets against "
           "a brick wall, hanging hams and garlic strings, barrels, one lantern. "),
    "s1": (1920, 672, "A vast underground wine cellar " + LUGAR + "Low brick and stone barrel vaults, rows of enormous oak "
           "wine casks, damp rubble masonry, cobwebs, one weak lantern. "),
    "s2": (1824, 704, "An underground cart tunnel " + LUGAR + "Rough hewn rock and rubble masonry wall with heavy timber "
           "props, iron rings, an old abandoned wooden cart, puddles, cold light coming from the far right side. "),
    "liso": (1024, 1024, "Close flat texture of an old dark castle wall of large weathered stone blocks, evenly lit, "
             "uniform, no objects, no openings. "),
    "col_piedra": (576, 1728, "@A single tall gothic clustered stone column of a castle hall, with moulded base at the "
                   "bottom and carved capital at the top, perfectly vertical and centred, full height visible."),
    "col_ladrillo": (576, 1728, "@A single tall thick square medieval pillar of worn bricks with stone corners, stone "
                     "base at the bottom and simple stone capital at the top, perfectly vertical and centred, full "
                     "height visible."),
}
# semilla elegida de cada imagen
ELEGIDOS = {
    "patio": 100, "t2": 100, "t1": 101, "n1": 100, "n2": 100, "n3": 100, "n4": 101, "n5": 101, "n6": 100, "a1": 100,
    "a2_a3": 101, "a4": 100, "a5": 100, "a6": 101, "g1": 100, "g2": 100, "g3_g4": 101, "k1": 101, "k2": 101,
    "k3": 101, "k4": 101, "s1": 100, "s2": 100, "liso": 100, "col_piedra": 101, "col_ladrillo": 101,
}
# parte que se quita por arriba y por abajo (en t1 y t2, justo por la cornisa: encima va el cielo; el resto, bandas negras)
RECORTE = {"t1": (0.105, 0), "t2": (0.04, 0), "s2": (0, 0.115), "k2": (0, 0.03), "n4": (0, 0.085), "k4": (0, 0.05),
           "g3_g4": (0, 0.015), "liso": (0, 0.16)}
LUZ = 46            # luminancia media a la que se aclara cada interior (0-255): el modelo los da casi negros
LUZ_DE = {"patio": 48, "t2": 50, "t1": 50, "a6": 40, "k2": 36, "g3_g4": 40, "n5": 40}
# sala del nivel: (imagen, material de sus muros en castillo_px/muros.png, columna de primer plano)
NIVEL = {
    "N1 Celda": ("n1", "mamposteria"),
    "N2 Corredor de celdas": ("n2", "sillar"),
    "N3 Galería de los ventanales": ("n3", "sillar"),
    "N4 Dormitorio común": ("n4", "sillar"),
    "N5 Lavatorio": ("n5", "sillar"),
    "N6 Sala de estudio": ("n6", "sillar"),
    "A1 Primeras letras": ("a1", "sillar"),
    "A2-A3 Aula magna": ("a2_a3", "sillar", "col_piedra"),
    "A4 Aula de runas": ("a4", "mamposteria"),
    "A5 Sala de prácticas": ("a5", "sillar"),
    "A6 Galería de maestros": ("a6", "sillar"),
    "G1 Galería alta": ("g1", "sillar"),
    "G2 Antesala": ("g2", "sillar"),
    "G3-G4 Gran salón": ("g3_g4", "sillar", "col_piedra"),
    "K1 Comedor de servicio": ("k1", "sillar"),
    "K2 Cocina grande": ("k2", "ladrillo", "col_ladrillo"),
    "K3 Hornos": ("k3", "ladrillo"),
    "K4 Despensa": ("k4", "ladrillo"),
    "S1 Bodega": ("s1", "mamposteria", "col_ladrillo"),
    "S2 Túnel de carros": ("s2", "mamposteria"),
    "T1 Huerto": ("t1", "sillar"),
    "T2 Claustro": ("t2", "sillar"),
}


def prompt_de(nombre):
    t = SALAS[nombre][2]
    if nombre == "patio":
        return t
    if t.startswith("@"):
        return t[1:] + (" Photorealistic studio photograph, real aged stone, dramatic side light, straight-on frontal "
                        "view, isolated on a plain flat white background, no floor, no shadow, no text.")
    return t + FOTO


def graph(prompt, seed, w, h, steps=32, cfg=4.0):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-base-4b.safetensors",
                                                     "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["2", 0]}},
        "11": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["7", 0], "negative": ["9", 0],
                                                     "cfg": cfg}},
        "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "13": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "14": {"class_type": "Flux2Scheduler", "inputs": {"steps": steps, "width": w, "height": h}},
        "15": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "16": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["11", 0],
                                                                 "sampler": ["13", 0], "sigmas": ["14", 0],
                                                                 "latent_image": ["15", 0]}},
        "17": {"class_type": "VAEDecode", "inputs": {"samples": ["16", 0], "vae": ["3", 0]}},
        "18": {"class_type": "SaveImage", "inputs": {"images": ["17", 0], "filename_prefix": "fondos_hd/tmp"}},
    }


def fetch(outputs, node):
    img = outputs[node]["images"][0]
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
    return urllib.request.urlopen(f"{SERVER}/view?{q}").read()


def gen(solo, seeds, seed0):
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    for s in range(seed0, seed0 + seeds):
        for n in solo or SALAS:
            p = OUT / "raw" / f"{n}_{s}.png"
            if p.exists():
                print("ya existe", p.name)
                continue
            w, h, _ = SALAS[n]
            out, t = queue_and_wait(SERVER, graph(prompt_de(n), s, w, h), timeout=1800)
            p.write_bytes(fetch(out, "18"))
            print(f"{p.name} {t:.0f}s", flush=True)


def cut(raw):
    raw = Path(raw)
    dst = OUT / "cut" / raw.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    g = {
        "1": {"class_type": "LoadImage", "inputs": {"image": upload_image(SERVER, raw)}},
        "2": {"class_type": "RMBG", "inputs": {"image": ["1", 0], "model": "INSPYRENET", "sensitivity": 1.0,
                                               "process_res": 1024, "mask_blur": 0, "mask_offset": 0,
                                               "invert_output": False, "refine_foreground": False,
                                               "unload_model": True, "background": "Alpha",
                                               "background_color": "#222222"}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["2", 0], "filename_prefix": "fondos_hd/cut"}},
    }
    out, _ = queue_and_wait(SERVER, g, timeout=600)
    dst.write_bytes(fetch(out, "3"))
    print("escrito", dst.relative_to(ROOT))


def aclara(im, objetivo):
    """Gamma que lleva la luminancia media al objetivo; conserva las llamas y las ventanas, que ya son claras."""
    g = 1.0
    gris = im.convert("L")
    while g > 0.5 and ImageStat.Stat(gris.point([255 * (i / 255) ** g for i in range(256)])).mean[0] < objetivo:
        g -= 0.02
    return im.point([255 * (i / 255) ** g for i in range(256)] * 3)


def repetible(im):
    """Muro liso: luz igualada (se divide por su propia version borrosa) y en espejo, para que se repita sin costura."""
    a = np.asarray(im, dtype=np.float32)
    luz = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(90)), dtype=np.float32)[..., None]
    im = Image.fromarray(np.clip(a / np.maximum(luz, 1) * 60, 0, 255).astype(np.uint8))
    m = Image.new("RGB", (im.width * 2, im.height * 2))
    for i, t in enumerate((im, ImageOps.mirror(im), ImageOps.flip(im), ImageOps.flip(ImageOps.mirror(im)))):
        m.paste(t, (i % 2 * im.width, i // 2 * im.height))
    return m


def game():
    GAME.mkdir(parents=True, exist_ok=True)
    for n, s in ELEGIDOS.items():
        columna = n.startswith("col_")
        im = Image.open(OUT / ("cut" if columna else "raw") / f"{n}_{s}.png")
        if columna:
            im = im.convert("RGBA")
            im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
        else:
            im = im.convert("RGB")
            arriba, abajo = RECORTE.get(n, (0, 0))
            im = im.crop((0, int(im.height * arriba), im.width, int(im.height * (1 - abajo))))
            im = repetible(im) if n == "liso" else aclara(im, LUZ_DE.get(n, LUZ))
        im.save(GAME / f"{n}.webp", quality=90, method=6)
    salas = {n: dict(zip(("archivo", "material", "frente"), v)) for n, v in NIVEL.items()}
    (GAME / "fondos.json").write_text(json.dumps({"salas": salas}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=["gen", "cut", "game"])
    ap.add_argument("archivo", nargs="?")
    ap.add_argument("--solo", default="")
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--seed0", type=int, default=100)
    a = ap.parse_args()
    if a.orden == "gen":
        gen([x for x in a.solo.split(",") if x], a.seeds, a.seed0)
    elif a.orden == "cut":
        cut(a.archivo)
    else:
        game()


if __name__ == "__main__":
    main()
