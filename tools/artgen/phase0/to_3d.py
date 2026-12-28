"""Imagen -> modelo 3D texturizado (.glb) con Pixal3D o TRELLIS.2 (nodos nativos de ComfyUI >= 0.49).

Usa el workflow oficial "Pixal3D & TRELLIS.2: Image to Model" exportado a formato API en
tools/artgen/workflows/api_pixal3d.json y api_trellis2.json. Necesita la ComfyUI aparte de D:\\ComfyUI_trellis
(puerto 8189); ComfyUI Desktop 0.19.3 no tiene estos nodos.

Uso:
    python tools/artgen/phase0/to_3d.py art/phase0/pintado_halbert_adulto_v3_raw.png \
        --name halbert_v3 --model pixal3d
Salida: art/source/phase0/<name>_<model>.glb
"""
import argparse
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "comfyui"))
import sprite_gen as sg  # noqa: E402

WF = ROOT / "tools" / "artgen" / "workflows"
OUT = ROOT / "art" / "source" / "phase0"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("--name", required=True)
    p.add_argument("--model", choices=["pixal3d", "trellis2"], default="pixal3d")
    p.add_argument("--seed", type=int, default=None, help="semilla para todas las etapas")
    p.add_argument("--server", default="http://127.0.0.1:8189")
    p.add_argument("--comfy-out", default="D:/ComfyUI_trellis/output")
    a = p.parse_args()

    g = json.loads((WF / f"api_{a.model}.json").read_text(encoding="utf-8"))
    img_name = sg.upload_image(a.server, a.image)
    for nid, n in g.items():
        ct = n["class_type"]
        if ct == "LoadImage":
            n["inputs"]["image"] = img_name
        elif ct == "Save3DAdvanced":
            n["inputs"]["filename_prefix"] = f"3d/{a.name}_{a.model}"
        elif ct == "KSampler" and a.seed is not None:
            n["inputs"]["seed"] = a.seed + int(nid)
    t0 = time.time()
    outputs, secs = sg.queue_and_wait(a.server, g, timeout=1800)
    OUT.mkdir(parents=True, exist_ok=True)
    found = []
    for node_out in outputs.values():
        for key in ("3d", "result", "images", "model_file"):
            for item in node_out.get(key, []) if isinstance(node_out.get(key), list) else []:
                if isinstance(item, dict) and str(item.get("filename", "")).lower().endswith((".glb", ".gltf", ".obj")):
                    found.append(item)
                elif isinstance(item, str) and item.lower().endswith((".glb", ".gltf", ".obj")):
                    found.append({"filename": item, "subfolder": "", "type": "output"})
    if not found:  # plan B: lo mas reciente con el prefijo en la carpeta de salida
        cands = sorted(Path(a.comfy_out, "3d").glob(f"{a.name}_{a.model}*.glb"), key=lambda f: f.stat().st_mtime)
        if not cands:
            sys.exit(f"No encuentro el .glb. Salidas: {json.dumps(outputs)[:1500]}")
        src = cands[-1]
    else:
        it = found[-1]
        fn = it["filename"]
        src = Path(a.comfy_out, it.get("subfolder", ""), fn)
        if not src.exists():
            q = urllib.parse.urlencode({"filename": fn, "subfolder": it.get("subfolder", ""), "type": it.get("type", "output")})
            tmp = OUT / Path(fn).name
            tmp.write_bytes(urllib.request.urlopen(f"{a.server}/view?{q}").read())
            src = tmp
    dest = OUT / f"{a.name}_{a.model}.glb"
    shutil.copyfile(src, dest)
    print(f"{dest.relative_to(ROOT)} ({dest.stat().st_size // 1024} KB) en {secs:.0f}s")


if __name__ == "__main__":
    main()
