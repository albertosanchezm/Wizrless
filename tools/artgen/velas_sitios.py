"""COMPROBADOR de las velas de la escuela: avisa de las que no tienen apoyo; nunca mueve ni escribe ninguna.

Las velas las coloca Alberto a mano en cada sala, scenes/salas/escuela/<id>.tscn (docs/editar_velas.md); esa escena es suya, como sus
dibujos: ningun script la sobrescribe. El reparto de partida salio de tools/artgen/velas_escena.py. Lo de abajo es
la historia de velas.json, que queda solo como punto de partida.

  python tools/artgen/velas_sitios.py        lista las velas sin apoyo en art/velas/informe.txt

Antes: sitios de las velas de pared de la escuela: cada vela anclada a un apoyo valido, nunca flotando.

Antes el juego colgaba una vela cada siete huecos de pared con aire debajo (Room._build_props), y caian sobre
hornacinas, librerias, mapas o arcos pintados. Ahora las declara assets/environment/escuela_hd/velas.json, que sale
de aqui:

  python tools/artgen/velas_sitios.py <volcado>

<volcado>: salida del piloto con el paso {"mapa": [0, 0, 465, 145]} y VELAS=antes (filas del mapa y velas de antes);
se guarda una copia en art/velas/volcado.txt para repetir sin el juego.

Apoyos validos:
  - pared de piedra del nivel: la casilla de al lado (izquierda o derecha) es roca; la placa va clavada en ella
    (lado -1 / +1 en el json);
  - en las salas con fondo P1 (las que tienen art/velas/ocupado/<sala>.json), tambien la pared lisa o un pilar del
    fondo: lo que el generador no ha ocupado con hornacinas, librerias, mapas, ventanas, despensas... (lado 0).
Nunca delante de un mueble, una pieza o un altar del juego (estanterias, pizarra, tapiz, chimenea...), ni en el cielo.

Las que no tienen apoyo se mueven al sitio valido mas cercano de su sala (misma altura mas o menos, a 3 casillas o
mas de otra vela); si no hay, se quitan. En las salas que se quedan con menos velas se anaden en pared hasta
recuperar las que tenian, para que no queden oscuras. Escribe la lista de velas sin apoyo, antes y despues.
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
NIVEL = ROOT / "data" / "levels" / "escuela_fase1.json"
OCUP = ROOT / "art" / "velas" / "ocupado"
OUT = ROOT / "assets" / "environment" / "escuela_hd" / "velas.json"
INFORME = ROOT / "art" / "velas" / "informe.txt"
KIT_MUEBLES = ROOT / "assets" / "props" / "castillo" / "muebles_kit.json"
PIEZAS = ROOT / "assets" / "props" / "escuela"
T = 64
# caja de la vela de pared alrededor de su punto (casillas): placa, brazo, vela y llama
VX, VARR, VABA = 0.45, 1.15, 0.55


def lee_volcado(p):
    filas, velas = {}, []
    for l in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
        if "nivel: mapa " in l:
            y, fila = l.split("nivel: mapa ", 1)[1].split(" ", 1)
            filas[int(y)] = fila.rstrip()
        elif "antorcha (" in l:
            x, y = l.split("antorcha (", 1)[1].rstrip(")").split(",")
            velas.append((float(x), float(y)))
    mapa = [filas[y] for y in sorted(filas)]
    return mapa, velas


def caja_vela(x, y):
    return (x - VX, y - VARR, x + VX, y + VABA)


def corta(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def obstaculos(d):
    """cajas (casillas) de lo que el juego pone delante de la pared: muebles, piezas, decorado y altares"""
    out = []
    kit = json.loads(KIT_MUEBLES.read_text(encoding="utf-8"))["piezas"]
    for it in d.get("muebles", []):
        w, h = kit[it[0]]["size"]
        cx = it[1] + 0.5
        out.append((cx - w / 2 / T, it[2] - h / T, cx + w / 2 / T, it[2], "mueble " + it[0]))
    for it in d.get("piezas", []):
        n = it[0]
        f = PIEZAS / f"{n}.png"
        if not f.exists():
            continue
        w, h = Image.open(f).size
        cx = it[1] + 0.5
        out.append((cx - w / 2 / T, it[2] - h / T, cx + w / 2 / T, it[2], n))
        if n.startswith("horno"):           # tiro de la chimenea hasta el techo
            out.append((cx - 1.2, 0, cx + 1.2, it[2], "tiro de " + n))
    for it in d.get("decorado", []):
        if it[0] in ("altar", "candles", "sealed_door", "fountain"):
            w, h = {"altar": (200, 116), "candles": (64, 64), "sealed_door": (192, 256), "fountain": (400, 300)}[it[0]]
            cx = it[1] + 0.5
            out.append((cx - w / 2 / T, it[2] - h / T, cx + w / 2 / T, it[2], it[0]))
    for a in d.get("altares", []):
        out.append((a[0] - 1.5, a[1] - 2.5, a[0] + 2.5, a[1], "altar de guardado"))
    return out


class Escuela:
    def __init__(self, mapa, d):
        self.m = mapa
        self.d = d
        self.salas = {n: r for n, r in d["salas"].items()}
        self.cielo = self.salas.get(d.get("cielo", ""), None)
        self.obs = obstaculos(d)
        self.ocup = {}
        for f in OCUP.glob("*.json"):
            self.ocup[f.stem] = [tuple(c) for c in json.loads(f.read_text(encoding="utf-8"))]

    def roca(self, x, y):
        if y < 0 or y >= len(self.m) or x < 0 or x >= len(self.m[0]):
            return True
        return self.m[y][x] == "#"

    def aire(self, x, y):
        return not self.roca(x, y) and self.m[y][x] != "="

    def sala(self, x, y):
        for n, (a, b, c, e) in self.salas.items():
            if a <= x < c and b <= y < e:
                return n
        return None

    def clave(self, sala):
        return sala.split(" ")[0] if sala else None

    def lado(self, x, y):
        """-1 roca a la izquierda, +1 a la derecha (en su fila y la de encima), 0 ninguna"""
        tx, ty = int(math.floor(x)), int(math.floor(y))
        if self.roca(tx - 1, ty) and self.roca(tx - 1, ty - 1):
            return -1
        if self.roca(tx + 1, ty) and self.roca(tx + 1, ty - 1):
            return 1
        return 0

    def motivo(self, x, y):
        """None si la vela tiene apoyo valido; si no, por que"""
        tx, ty = int(math.floor(x)), int(math.floor(y))
        if not (self.aire(tx, ty) and self.aire(tx, ty - 1)):
            return "metida en roca o en repisa"
        if self.cielo and self.cielo[0] - 1 <= tx < self.cielo[2] + 1 and self.cielo[1] - 1 <= ty < self.cielo[3] + 1:
            return "en el cielo"
        cv = caja_vela(x, y)
        for o in self.obs:
            if corta(cv, o):
                return "delante de " + o[4]
        s = self.sala(tx, ty)
        k = self.clave(s)
        if k in self.ocup:
            for o in self.ocup[k]:
                if o[4] != "pilar" and corta(cv, o):
                    return "sobre " + o[4] + " del fondo"
            return None
        if self.lado(x, y) == 0:
            return "sin pared: flota sobre el fondo pintado" if s else "fuera de las salas, sin pared"
        return None

    def pie_bajo(self, x, y):
        """(x, y del suelo) para un candelero de pie bajo la vela: suelo o repisa a 4 casillas o menos, aire encima,
        sin mueble ni pieza delante; None si no hay"""
        tx = int(math.floor(x))
        for ty in range(int(math.floor(y)) + 1, int(math.floor(y)) + 5):
            if not self.aire(tx, ty):
                if not self.roca(tx, ty):
                    return None              # una repisa: el candelero estorbaria al saltar
                if not all(self.aire(tx, ty - k) for k in (1, 2, 3)):
                    return None
                caja = (tx + 0.5 - 0.3, ty - 2.9, tx + 0.5 + 0.3, ty)
                if any(corta(caja, o) for o in self.obs):
                    return None
                if self.cielo and self.cielo[0] - 1 <= tx < self.cielo[2] + 1 and self.cielo[1] <= ty < self.cielo[3] + 1:
                    return None
                return (tx + 0.5, ty)
        return None

    def candidatos(self, sala):
        a, b, c, e = self.salas[sala]
        for ty in range(b + 1, e - 1):
            for tx in range(a, c):
                yield tx + 0.5, ty + 0.5


def ajusta_a_pared(esc, x, y):
    """la placa contra la roca: la vela se arrima a la cara de la casilla de roca"""
    l = esc.lado(x, y)
    return (math.floor(x) + 0.3 if l < 0 else math.floor(x) + 0.7 if l > 0 else x), y, l


# salas donde el numero y el sitio de las velas los decide la composicion del fondo, no el recuento de antes:
# (x, y) en casillas del mundo; sustituyen a todas las de la sala (pared y de pie)
COMPOSICION = {
    # gran salon: dos por pilastra extrema, una en las de junto a la chimenea y dos pares flanqueando la campana;
    # los tramos de la tribuna y de los ventanales quedan en sombra
    "G3-G4": [(40.0, 103.5), (40.0, 96.5), (88.0, 103.5), (88.0, 96.5), (56.0, 103.5), (72.0, 103.5),
              (57.5, 102.5), (70.5, 102.5), (57.5, 94.5), (70.5, 94.5)],
}


def lee_escena(p):
    """velas de scenes/velas_escuela.tscn: [(sala, nodo, tipo, mirando, x_px, y_px)] (posicion = pie, en px)"""
    out, cur, salas = [], None, {}
    for l in Path(p).read_text(encoding="utf-8").splitlines():
        if l.startswith("[node name="):
            nombre = l.split('"')[1]
            padre = l.split('parent="')[1].split('"')[0] if 'parent="' in l else None
            if padre == ".":
                salas[nombre] = (0.0, 0.0)
                cur = None
            elif padre and "instance=" in l:
                cur = {"sala": padre, "nodo": nombre, "tipo": "pared", "mirando": "derecha", "pos": (0.0, 0.0)}
                out.append(cur)
            else:
                cur = None
        elif cur is not None and "=" in l:
            k, v = [t.strip() for t in l.split("=", 1)]
            if k == "position":
                a, b = v[v.index("(") + 1:v.index(")")].split(",")
                cur["pos"] = (float(a), float(b))
            elif k in ("tipo", "mirando"):
                cur[k] = v.strip('"')
        elif l.startswith("position") and out == [] and salas:
            pass
    return out


def lee_salas():
    """las velas del juego: el grupo Velas de cada sala (scenes/salas/escuela), con su sitio en scenes/nivel_escuela.tscn"""
    nivel = (ROOT / "scenes" / "nivel_escuela.tscn").read_text(encoding="utf-8")
    ruta = {i: p for p, i in re.findall(r'path="res://(scenes/salas/escuela/[^"]+)" id="([^"]+)"', nivel)}
    out = []
    for i, cuerpo in re.findall(r'\[node name="[^"]*" parent="\."[^\]]*instance=ExtResource\("([^"]+)"\)\]\n([^\[]*)', nivel):
        if i not in ruta:
            continue
        p = ROOT / ruta[i]
        m = re.search(r"^position = Vector2\(([-\d.]+), ([-\d.]+)\)", cuerpo, re.M)
        ox, oy = (float(m[1]) / 4, float(m[2]) / 4) if m else (0.0, 0.0)
        t = p.read_text(encoding="utf-8")
        sala = re.search(r'^id = "(.*)"', t, re.M)[1] + " " + re.search(r'^nombre = "(.*)"', t, re.M)[1]
        out += [{**v, "sala": sala, "pos": (v["pos"][0] + ox, v["pos"][1] + oy)}
                for v in lee_escena(p) if v["sala"] == "Velas"]
    return out


def comprueba(esc, v):
    """None si la vela de la escena tiene apoyo; si no, por que (no la mueve: solo avisa)"""
    x, y = v["pos"][0] / 16, v["pos"][1] / 16                  # pie, en casillas
    if v["tipo"] == "pared":
        fx = x + (6 if v["mirando"] == "derecha" else -6) / T
        return esc.motivo(fx, y - (66 - 24) / T)
    tx, ty = int(math.floor(x)), int(math.floor(y - 0.01))
    if not esc.aire(tx, ty):
        return "metida en roca o en repisa"
    if v["tipo"] == "pie":
        if esc.aire(tx, ty + 1):
            return "candelero de pie sin suelo debajo"
        caja = (x - 0.3, y - 2.9, x + 0.3, y)
        o = next((o for o in esc.obs if corta(caja, o)), None)
        return "delante de " + o[4] if o else None
    if esc.aire(tx, ty + 1) and not any(abs(y - o[1]) < 0.15 and o[0] <= x <= o[2] for o in esc.obs):
        return "sin nada debajo: flota"
    return None


TEX_VELA = {"pared": "assets/props/velas/pared.png", "mesa": "assets/props/velas/mesa.png",
            "pie": "assets/props/velas/pie.png", "candelabro": "assets/props/castillo/5A_solido.png",
            "cirio": "assets/props/castillo/5B_solido.png"}


def tapadas(velas):
    """con el horneado con velas (tools/pilotos/hornear_velas_con_velas.json): las que no se ven enteras en el juego
    (algo del juego delante) o que se han movido despues de hornear. {nodo: porcentaje visible}"""
    import numpy as np
    carpeta = ROOT / "tools" / "velas_ref" / "con_velas"
    if not (carpeta / "indice.json").exists():
        return None
    ind = json.loads((carpeta / "indice.json").read_text(encoding="utf-8"))["salas"]
    out = {}
    for v in velas:
        e = ind.get(v["sala"])
        if not e:
            continue
        con = np.asarray(Image.open(carpeta / e["archivo"]).convert("RGB"), int)
        sin = np.asarray(Image.open(carpeta / "sin" / e["archivo"]).convert("RGB"), int)
        t = np.asarray(Image.open(ROOT / TEX_VELA[v["tipo"]]).convert("RGBA"), int)[1::4, 1::4]
        t = t[:, ::-1] if v["mirando"] == "izquierda" else t
        h, w = t.shape[:2]
        x0, y0 = int(v["pos"][0] - w / 2) - e["rect_px"][0], int(v["pos"][1] - h) - e["rect_px"][1]
        # la parte que cae dentro de la imagen de su sala; un pixel se ve si la vela lo cambia
        a0, b0 = max(0, -x0), max(0, -y0)
        a1, b1 = min(w, con.shape[1] - x0), min(h, con.shape[0] - y0)
        if a1 <= a0 or b1 <= b0:
            out[(v["sala"], v["nodo"])] = 0.0
            continue
        m = t[b0:b1, a0:a1, 3] > 128
        c = con[y0 + b0:y0 + b1, x0 + a0:x0 + a1]
        dif = (np.abs(c - sin[y0 + b0:y0 + b1, x0 + a0:x0 + a1]).max(axis=2) > 3) | \
            (np.abs(c - t[b0:b1, a0:a1, :3]).max(axis=2) < 14)          # cambia el pixel o es el de la vela
        out[(v["sala"], v["nodo"])] = float(dif[m].mean()) if m.any() else 0.0
    return out


def main():
    """COMPROBADOR: lee las velas de scenes/salas/escuela (las que edita Alberto) y avisa de las velas sin apoyo. Nunca mueve,
    quita ni escribe velas: solo art/velas/informe.txt"""
    escena = ROOT / "scenes" / "salas" / "escuela"
    mapa, _ = lee_volcado(INFORME.parent / "volcado.txt")
    d = json.loads(NIVEL.read_text(encoding="utf-8"))
    esc = Escuela(mapa, d)
    velas = lee_salas()
    malas = [(v, comprueba(esc, v)) for v in velas]
    lineas = ["Velas de %s: %d" % (escena.relative_to(ROOT), len(velas)), "", "SIN APOYO (solo aviso, no se toca nada):"]
    lineas += ["  %-28s %-9s %-10s pie (%4d, %4d) px  %s" % (v["sala"], v["nodo"], v["tipo"], v["pos"][0], v["pos"][1], m)
               for v, m in malas if m]
    lineas.append("  total %d de %d" % (sum(1 for _v, m in malas if m), len(velas)))
    tp = tapadas(velas)
    if tp is None:
        lineas += ["", "TAPADAS: sin horneado con velas (tools/pilotos/hornear_velas_con_velas.json)"]
    else:
        lineas += ["", "TAPADAS O MOVIDAS DESDE EL HORNEADO CON VELAS (se ve menos del 90 %):"]
        lineas += ["  %-28s %-9s %3.0f %% visible" % (k[0], k[1], 100 * f) for k, f in tp.items() if f < 0.9]
    lineas += ["", "POR SALA:"]
    for s in d["salas"]:
        n = sum(1 for v in velas if v["sala"] == s)
        lineas.append("  %-28s %2d" % (s, n))
    INFORME.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(l for l in lineas if not l.startswith("  ") or "visible" in l or " px " in l or "total" in l))


if __name__ == "__main__":
    main()
