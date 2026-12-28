"""Pasa una ruta del piloto de casillas del mundo a casillas locales de cada sala: cada paso lleva "sala" (su id) y
sus casillas cuentan desde la esquina de arriba a la izquierda de esa sala. Asi, al mover una sala en
scenes/nivel_escuela.tscn, su tramo de ruta se mueve con ella (EscuelaPilot._a_mundo lo devuelve al mundo).
Lee el sitio de las salas de data/mapa_escuela.json (mapa_escuela.bat). Los pasos que ya llevan "sala" no se tocan.

    python tools/pilotos/ruta_por_salas.py tools/pilotos/ruta_fase1.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
X, Y, XY = ("go", "jump_at"), ("y",), ("at", "p", "dardo", "foto")


def num(v):
    return int(v) if float(v).is_integer() else round(v, 3)


def sala_de(x, y, salas):
    """la sala que contiene la casilla (pies en y), o la mas cercana"""
    def lejos(s):
        x0, y0, x1, y1 = s["rect"]
        return max(x0 - x, 0, x - x1 + 1) ** 2 + max(y0 - y + 1, 0, y - y1) ** 2
    return min(salas, key=lejos)


def convierte(pasos, salas):
    out, ultima, xy = [], None, (0, 0)
    for s in pasos:
        s = dict(s)
        if "sala" not in s and any(k in s for k in X + Y + XY):
            punto = next((s[k] for k in ("at", "foto") if k in s), None)
            if punto is None and "go" in s:
                punto = (s["go"], s.get("y", xy[1]))
            if punto is not None:
                xy = tuple(punto)
                ultima = sala_de(*xy, salas)
            elif ultima is None:
                raise SystemExit(f"paso sin sala conocida: {s}")
            ox, oy = ultima["rect"][:2]
            for k in X:
                if k in s:
                    s[k] = num(s[k] - ox)
            for k in Y:
                if k in s:
                    s[k] = num(s[k] - oy)
            for k in XY:
                if k in s:
                    s[k] = [num(s[k][0] - ox), num(s[k][1] - oy)]
            s = {"sala": ultima["id"], **s}
        out.append(s)
    return out


if __name__ == "__main__":
    f = Path(sys.argv[1])
    salas = [s for s in json.loads((ROOT / "data/mapa_escuela.json").read_text(encoding="utf-8"))["salas"]
             if s["planta"] is not None]
    pasos = convierte(json.loads(f.read_text(encoding="utf-8")), salas)
    f.write_text("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for s in pasos) + "\n]\n", encoding="utf-8", newline="\n")
    print(len(pasos), "pasos ->", f)
