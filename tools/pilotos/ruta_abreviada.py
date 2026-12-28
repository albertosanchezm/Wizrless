"""Convierte una ruta abreviada del piloto de la escuela a JSON (tools/pilotos/ruta_fase1.json).

Abreviaturas, separadas por espacios:
  gX,Y      {"go": X, "y": Y}
  lX,Y      {"go": X, "lento": 1, "y": Y}
  jA>X,Y    {"go": X, "jump_at": A, "hold": 0.5, "y": Y}
  a         {"at": [X, Y]} del ultimo destino;  aX,Y  ese at
  d         {"drop": 1}
  sY        {"settle": 0.2, "y": Y}
  {...}     literal JSON

    python tools/pilotos/ruta_abreviada.py ruta.txt [salida.json]

Sale en casillas del mundo; para que siga a las salas al moverlas, pasala luego por ruta_por_salas.py.
"""
import json
import re
import sys


def num(s):
    f = float(s)
    return int(f) if f.is_integer() else f


def convert(text):
    out, last = [], None
    i = 0
    toks = []
    while i < len(text):
        if text[i].isspace():
            i += 1
            continue
        if text[i] == "{":
            depth, j = 0, i
            while True:
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
                if depth == 0:
                    break
            toks.append(text[i:j])
            i = j
            continue
        j = i
        while j < len(text) and not text[j].isspace():
            j += 1
        toks.append(text[i:j])
        i = j
    for t in toks:
        if t.startswith("{"):
            out.append(json.loads(t))
            continue
        m = re.fullmatch(r"([gl])([\d.]+),([\d.]+)", t)
        if m:
            x, y = num(m[2]), num(m[3])
            s = {"go": x, "y": y} if m[1] == "g" else {"go": x, "lento": 1, "y": y}
            out.append(s)
            last = (x, y)
            continue
        m = re.fullmatch(r"j([\d.]+)>([\d.]+),([\d.]+)", t)
        if m:
            x, y = num(m[2]), num(m[3])
            out.append({"go": x, "jump_at": num(m[1]), "hold": 0.5, "y": y})
            last = (x, y)
            continue
        m = re.fullmatch(r"a(?:([\d.]+),([\d.]+))?", t)
        if m:
            at = (num(m[1]), num(m[2])) if m[1] else last
            out.append({"at": [at[0], at[1]]})
            continue
        if t == "d":
            out.append({"drop": 1})
            continue
        m = re.fullmatch(r"s([\d.]+)", t)
        if m:
            out.append({"settle": 0.2, "y": num(m[1])})
            continue
        raise ValueError("abreviatura desconocida: " + t)
    return out


if __name__ == "__main__":
    src = open(sys.argv[1], encoding="utf-8").read()
    dst = sys.argv[2] if len(sys.argv) > 2 else "tools/pilotos/ruta_fase1.json"
    steps = convert(src)
    with open(dst, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for s in steps) + "\n]\n")
    print(len(steps), "pasos ->", dst)
