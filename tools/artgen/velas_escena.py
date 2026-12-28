"""Reparto de partida de las velas de la escuela en scenes/velas_escuela.tscn, la escena que Alberto edita a mano.

NUNCA sobrescribe esa escena: si ya existe, solo anade las salas que no tenga (--nuevas), y jamas toca una sala que
ya este en ella (revisada o no). La escena manda; este script y velas.json son solo el punto de partida.

  python tools/artgen/velas_escena.py            crea la escena si no existe
  python tools/artgen/velas_escena.py --nuevas   anade a la escena las salas que le falten
  python tools/artgen/velas_escena.py --propuesta A2 A4 ...   solo calcula el reparto de esas salas y lo deja en
      art/velas/pendientes.json (lista para anadir a mano o al cerrar las tandas); no toca la escena

Composicion por sala (en casillas; una vela de pared tiene el pie a 3 casillas sobre su suelo y la llama a ~4):
  - flanqueando cada puerta lateral, chimenea, pizarra y altar;
  - simetricas en los pilares del fondo P1;
  - sobre cada repisa larga (8 casillas o mas);
  - como mucho una cada 7 casillas de ancho (2 a 12 por sala), a 3 casillas o mas unas de otras; si la sala no
    tiene nada de eso, dos a los tercios;
  - con apoyo: pared lisa del fondo P1 o cara de roca del nivel; si no la hay, candelero de pie en el suelo; si
    tampoco, ninguna. Las mesas, escritorios y braseros ya traen su luz (son muebles).
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import velas_sitios as vs  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ESCENA = ROOT / "scenes" / "velas_escuela.tscn"
MECHA_PARED = 6           # unidades de mundo: la llama de la vela de pared, a la derecha del pie
MECHA_PARED_Y = 66
# salas con reparto propio (casillas del punto de la llama, como en velas_sitios.COMPOSICION)
PROPIAS = vs.COMPOSICION


def suelo(esc, tx, ty):
    """primera casilla no de aire bajando desde ty (la cara de arriba del suelo o de la repisa)"""
    for y in range(ty, ty + 40):
        if not esc.aire(tx, y):
            return y
    return None


def anclas(esc, d, nombre, r):
    a, b, c, e = r
    out = []                   # (x, suelo, prioridad, hacia)

    def pon(x, sy, pri, hacia):
        if a + 0.6 <= x <= c - 0.6 and sy is not None and b < sy <= e:
            out.append((x, sy, pri, hacia))

    for p in d["pasos"]:
        px0, py0, px1, py1 = p
        if not (py0 < e and py1 > b) or py1 > e:
            continue
        if px1 == a:
            pon(a + 1.5, py1, 0, "derecha")
        elif px0 == c:
            pon(c - 1.5, py1, 0, "izquierda")
    for it in d.get("piezas", []):
        n = it[0]
        if not (n.startswith("chimenea") or n.startswith("horno") or n.startswith("pizarra")):
            continue
        f = vs.PIEZAS / f"{n}.png"
        if not f.exists() or not (a <= it[1] < c and b < it[2] <= e):
            continue
        w = Image.open(f).size[0] / vs.T
        cx = it[1] + 0.5
        pon(cx - w / 2 - 0.9, it[2], 1, "izquierda")
        pon(cx + w / 2 + 0.9, it[2], 1, "derecha")
    for al in d.get("altares", []):
        if a <= al[0] < c and b < al[1] <= e:
            pon(al[0] + 0.5 - 2.9, al[1], 1, "izquierda")
            pon(al[0] + 0.5 + 2.9, al[1], 1, "derecha")
    for it in d.get("decorado", []):
        if it[0] == "altar" and a <= it[1] < c and b < it[2] <= e:
            pon(it[1] + 0.5 - 2.5, it[2], 1, "izquierda")
            pon(it[1] + 0.5 + 2.5, it[2], 1, "derecha")
    for o in esc.ocup.get(nombre.split(" ")[0], []):
        if o[4] == "pilar":
            cx = (o[0] + o[2]) / 2
            pon(cx, suelo(esc, int(cx), int(e - 2)), 2, "derecha" if cx < (a + c) / 2 else "izquierda")
    for rp in d["repisas"]:
        x0, y, x1 = rp
        if x1 - x0 >= 8 and a <= x0 and x1 <= c and b < y <= e:
            pon((x0 + x1) / 2, y, 3, "derecha")
    return out


def coloca(esc, nombre, x, sy, hacia):
    """vela de pared con su pie a 3 casillas sobre sy, o candelero de pie; None si no hay apoyo"""
    pie_y = sy - 3.0
    punto_y = pie_y - (MECHA_PARED_Y - 24) / vs.T       # el punto de velas_sitios: 24 unidades bajo la llama
    p1 = nombre.split(" ")[0] in esc.ocup
    for dx in (0, 0.5, -0.5, 1, -1, 1.5, -1.5, 2, -2, 3, -3):
        fx = x + dx
        if esc.motivo(fx, punto_y):
            continue
        lado = 0 if p1 else esc.lado(fx, punto_y)
        if lado < 0:
            px = math.floor(fx) * vs.T + 28
            hacia = "derecha"
        elif lado > 0:
            px = (math.floor(fx) + 1) * vs.T - 28
            hacia = "izquierda"
        else:
            px = fx * vs.T - (MECHA_PARED if hacia == "derecha" else -MECHA_PARED)
        return ("pared", round(px / 4), round(pie_y * vs.T / 4), hacia)
    pie = esc.pie_bajo(x, sy - 1)
    if pie:
        return ("pie", round(pie[0] * 16), round(pie[1] * 16), "derecha")
    return None


def reparto(esc, d, nombre, r):
    a, b, c, e = r
    clave = nombre.split(" ")[0]
    if clave in PROPIAS:
        velas = []
        for x, y in PROPIAS[clave]:
            pie_y = y + (MECHA_PARED_Y - 24) / vs.T
            hacia = "izquierda" if x < (a + c) / 2 else "derecha"
            px = x * vs.T - (MECHA_PARED if hacia == "derecha" else -MECHA_PARED)
            velas.append(("pared", round(px / 4), round(pie_y * vs.T / 4), hacia))
        return velas
    tope = max(2, min(12, round((c - a) / 7)))
    cands = sorted(anclas(esc, d, nombre, r), key=lambda q: q[2])
    if len(cands) < 2:
        sy = suelo(esc, int(a + (c - a) / 3), int(e - 2))
        cands += [(a + (c - a) / 3, sy, 4, "izquierda"), (a + 2 * (c - a) / 3, sy, 4, "derecha")]
    velas, sitios = [], []
    for x, sy, _p, hacia in cands:
        if len(velas) >= tope or sy is None:
            break
        if any(abs(x - q[0]) < 3 and abs(sy - q[1]) < 3 for q in sitios):
            continue
        v = coloca(esc, nombre, x, sy, hacia)
        if v:
            velas.append(v)
            sitios.append((x, sy))
    # pocas: completa con las de velas.json de esa sala (ya comprobadas por velas_sitios) que no caigan cerca
    viejas = json.loads(vs.OUT.read_text(encoding="utf-8")) if vs.OUT.exists() else {"pared": [], "pie": []}
    quiero = min(tope, max(2, len([v for v in viejas["pared"] if a <= v[0] < c and b <= v[1] < e])))
    for v in viejas["pared"] + [[p[0], p[1], None] for p in viejas["pie"]]:
        if len(velas) >= quiero:
            break
        x, y, lado = v
        if not (a <= x < c and b <= (y if lado is not None else y - 1) < e):
            continue
        if lado is None:
            cand = ("pie", round(x * 16), round(y * 16), "derecha")
            sx, sy = x, y
        else:
            foot_y = y * vs.T + MECHA_PARED_Y - 24
            if lado < 0:
                px, hacia = math.floor(x) * vs.T + 28, "derecha"
            elif lado > 0:
                px, hacia = (math.floor(x) + 1) * vs.T - 28, "izquierda"
            else:
                px, hacia = x * vs.T - MECHA_PARED, "derecha"
            cand = ("pared", round(px / 4), round(foot_y / 4), hacia)
            sx, sy = x, y + 3.6
        if any(abs(sx - q[0]) < 3 and abs(sy - q[1]) < 3 for q in sitios):
            continue
        velas.append(cand)
        sitios.append((sx, sy))
    return velas


def escena(salas):
    lin = ["[gd_scene load_steps=4 format=3]", "",
           '[ext_resource type="Script" path="res://scripts/velas_escuela.gd" id="1_raiz"]',
           '[ext_resource type="Script" path="res://scripts/velas_sala.gd" id="2_sala"]',
           '[ext_resource type="PackedScene" path="res://scenes/fx/vela.tscn" id="3_vela"]', "",
           '[node name="VelasEscuela" type="Node2D"]', "scale = Vector2(4, 4)", 'script = ExtResource("1_raiz")',
           "metadata/_edit_lock_ = true", ""]
    for nombre, velas in salas:
        lin += [f'[node name="{nombre}" type="Node2D" parent="."]', 'script = ExtResource("2_sala")',
                "metadata/_edit_lock_ = true", ""]
        for k, (tipo, x, y, hacia) in enumerate(velas):
            lin += [f'[node name="Vela {k + 1}" parent="{nombre}" instance=ExtResource("3_vela")]',
                    f"position = Vector2({x}, {y})"]
            if tipo != "pared":
                lin.append(f'tipo = "{tipo}"')
            if hacia != "derecha":
                lin.append(f'mirando = "{hacia}"')
            lin.append("")
    return "\n".join(lin)


def salas_de_la_escena():
    if not ESCENA.exists():
        return []
    return [l.split('"')[1] for l in ESCENA.read_text(encoding="utf-8").splitlines()
            if l.startswith("[node name=") and 'parent="."' in l]


def propuesta(claves):
    """reparto de las salas pedidas a art/velas/pendientes.json, sin tocar la escena: lo que la escena ya tiene se
    lista aparte para comparar; las salas marcadas revisada_por_alberto se saltan"""
    mapa, _ = vs.lee_volcado(vs.INFORME.parent / "volcado.txt")
    d = json.loads(vs.NIVEL.read_text(encoding="utf-8"))
    esc = vs.Escuela(mapa, d)
    txt = ESCENA.read_text(encoding="utf-8") if ESCENA.exists() else ""
    actuales = vs.lee_escena(ESCENA) if ESCENA.exists() else []
    ruta = vs.INFORME.parent / "pendientes.json"
    out = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    for nombre, r in d["salas"].items():
        if nombre.split(" ")[0] not in claves:
            continue
        i = txt.find(f'[node name="{nombre}"')
        if i >= 0 and "revisada_por_alberto = true" in txt[i:txt.find("[node name=", i + 5)]:
            print("  %-28s revisada por Alberto: no se propone nada" % nombre)
            continue
        nuevas = [{"tipo": t, "pos": [x, y], "mirando": h} for t, x, y, h in reparto(esc, d, nombre, r)]
        out[nombre] = {"propuesta": nuevas,
                       "en_la_escena": [{"nodo": v["nodo"], "tipo": v["tipo"], "pos": list(v["pos"])}
                                        for v in actuales if v["sala"] == nombre]}
        print("  %-28s %2d propuestas, %2d en la escena" % (nombre, len(nuevas), len(out[nombre]["en_la_escena"])))
    ruta.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("->", ruta.relative_to(ROOT))


def main():
    if "--propuesta" in sys.argv:
        return propuesta(sys.argv[sys.argv.index("--propuesta") + 1:])
    nuevas = "--nuevas" in sys.argv
    if ESCENA.exists() and not nuevas:
        sys.exit(f"{ESCENA.relative_to(ROOT)} ya existe: no se sobrescribe nunca (--nuevas anade solo las salas que falten)")
    mapa, _ = vs.lee_volcado(vs.INFORME.parent / "volcado.txt")
    d = json.loads(vs.NIVEL.read_text(encoding="utf-8"))
    esc = vs.Escuela(mapa, d)
    ya = set(salas_de_la_escena())
    salas = []
    for nombre, r in d["salas"].items():
        if nombre in ya:
            continue
        salas.append((nombre, reparto(esc, d, nombre, r)))
        print("  %-28s %2d" % (nombre, len(salas[-1][1])))
    if nuevas and ESCENA.exists():
        if salas:                                             # solo los nodos de las salas nuevas, al final
            txt = escena(salas)
            i = txt.rfind("[node name=", 0, txt.find('parent="."'))
            ESCENA.write_text(ESCENA.read_text(encoding="utf-8").rstrip() + "\n\n" + txt[i:], encoding="utf-8")
    else:
        ESCENA.write_text(escena(salas), encoding="utf-8")
    print("velas:", sum(len(v) for _n, v in salas), "en", len(salas), "salas ->", ESCENA.relative_to(ROOT))


if __name__ == "__main__":
    main()
