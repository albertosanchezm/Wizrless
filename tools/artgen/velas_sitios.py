"""Sitios de las velas de pared de la escuela: cada vela anclada a un apoyo valido, nunca flotando.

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
                if corta(cv, o):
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


def main():
    if len(sys.argv) > 1:
        INFORME.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(sys.argv[1], INFORME.parent / "volcado.txt")
    mapa, antes = lee_volcado(INFORME.parent / "volcado.txt")
    d = json.loads(NIVEL.read_text(encoding="utf-8"))
    esc = Escuela(mapa, d)
    lineas = ["Velas de pared: %d antes" % len(antes), "", "SIN APOYO ANTES:"]
    malas = [(v, esc.motivo(*v)) for v in antes]
    for v, m in malas:
        if m:
            lineas.append("  %-26s (%5.1f, %5.1f)  %s" % (esc.sala(int(v[0]), int(v[1])) or "-", v[0], v[1], m))
    lineas.append("  total %d de %d" % (sum(1 for _ in malas if _[1]), len(antes)))
    finales, movidas, quitadas, pies, de_pie = [], [], [], [], []
    for v, m in malas:
        if not m:
            finales.append(ajusta_a_pared(esc, *v))
    def libre(x, y):
        return all(math.hypot(x - f[0], (y - f[1]) * 1.5) >= 3.0 for f in finales)
    for v, m in malas:
        if not m:
            continue
        s = esc.sala(int(v[0]), int(v[1]))
        best = None
        if s:
            for cx, cy in esc.candidatos(s):
                if abs(cy - v[1]) > 2.0 or abs(cx - v[0]) > 9 or esc.motivo(cx, cy) or not libre(cx, cy):
                    continue
                dd = math.hypot(cx - v[0], (cy - v[1]) * 2)
                if best is None or dd < best[0]:
                    best = (dd, cx, cy)
        if best:
            n = ajusta_a_pared(esc, best[1], best[2])
            finales.append(n)
            movidas.append((s, v, n, m))
            continue
        # sin pared cerca: candelero de pie en el suelo (o la repisa) que tenga debajo, si no tapa nada
        pie = esc.pie_bajo(v[0], v[1])
        if pie and all(math.hypot(pie[0] - f[0], pie[1] - f[1]) >= 4.0 for f in pies):
            pies.append(pie)
            de_pie.append((s, v, pie, m))
        else:
            quitadas.append((s, v, m))
    for s, sitios in COMPOSICION.items():
        de_sala = lambda f: (esc.sala(int(f[0]), int(f[1])) or "").split(" ")[0] == s
        finales[:] = [f for f in finales if not de_sala(f)]
        pies[:] = [p for p in pies if not de_sala((p[0], p[1] - 1))]
        finales += [ajusta_a_pared(esc, x, y) for x, y in sitios]
    # salas que se quedan con menos velas: se anaden en pared (o pared lisa del fondo P1) a la altura de la cabeza
    cuenta = lambda lista, s: sum(1 for f in lista if esc.sala(int(f[0]), int(f[1]) - (1 if len(f) == 2 and f in pies else 0)) == s)
    anadidas = []
    for s in esc.salas:
        falta = cuenta(antes, s) - cuenta(finales, s) - cuenta(pies, s)
        if falta <= 0 or s.split(" ")[0] in COMPOSICION:
            continue
        cands = []
        for cx, cy in esc.candidatos(s):
            tx, ty = int(cx), int(cy)
            # a 2-3 casillas sobre un suelo o una repisa
            if not any(not esc.aire(tx, ty + k) for k in (2, 3)) or esc.motivo(cx, cy):
                continue
            cands.append((cx, cy))
        for cx, cy in cands:
            if falta <= 0:
                break
            if all(math.hypot(cx - f[0], (cy - f[1]) * 1.5) >= 5.0 for f in finales):
                n = ajusta_a_pared(esc, cx, cy)
                finales.append(n)
                anadidas.append((s, n))
                falta -= 1
    lineas += ["", "MOVIDAS %d:" % len(movidas)]
    lineas += ["  %-26s (%5.1f, %5.1f) -> (%5.1f, %5.1f)  era: %s" % (s, v[0], v[1], n[0], n[1], m) for s, v, n, m in movidas]
    lineas += ["", "CAMBIADAS POR UN CANDELERO DE PIE %d:" % len(de_pie)]
    lineas += ["  %-26s (%5.1f, %5.1f) -> pie en (%5.1f, %3d)  era: %s" % (s or "-", v[0], v[1], n[0], n[1], m)
               for s, v, n, m in de_pie]
    lineas += ["", "QUITADAS %d:" % len(quitadas)]
    lineas += ["  %-26s (%5.1f, %5.1f)  %s" % (s or "-", v[0], v[1], m) for s, v, m in quitadas]
    lineas += ["", "ANADIDAS EN PARED %d:" % len(anadidas)]
    lineas += ["  %-26s (%5.1f, %5.1f)" % (s, n[0], n[1]) for s, n in anadidas]
    despues = [(f, esc.motivo(f[0], f[1])) for f in finales]
    lineas += ["", "SIN APOYO DESPUES:"]
    lineas += ["  (%5.1f, %5.1f)  %s" % (f[0], f[1], m) for f, m in despues if m]
    lineas.append("  total %d de %d" % (sum(1 for _ in despues if _[1]), len(finales)))
    lineas += ["", "POR SALA (antes -> despues):"]
    for s in esc.salas:
        a, b = cuenta(antes, s), cuenta(finales, s)
        if a or b or cuenta(pies, s):
            lineas.append("  %-26s %2d -> %2d en pared + %d de pie" % (s, a, b, cuenta(pies, s)))
    finales.sort(key=lambda f: (f[1], f[0]))
    OUT.write_text(json.dumps({"pared": [[round(f[0], 2), round(f[1], 2), f[2]] for f in finales],
                               "pie": [[p[0], p[1]] for p in sorted(pies, key=lambda p: (p[1], p[0]))]}, indent=0) + "\n",
                   encoding="utf-8")
    INFORME.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
