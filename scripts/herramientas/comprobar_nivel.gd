extends SceneTree
## Comprueba que la escuela se puede recorrer, leyendo las escenas (scenes/nivel_escuela.tscn). Solo lee: no escribe
## nada. Doble clic en comprobar_escuela.bat, o:
##   Godot --headless --path . --script res://scripts/herramientas/comprobar_nivel.gd
## Sale con 0 si todo esta bien. Reglas:
## - se pisa una casilla con 4 libres (ella y las 3 de encima) y piedra o repisa debajo
## - Halbert, sin poderes, sube 3 casillas y cruza huecos de 4; nadie flota y a todos se llega; toda repisa se alcanza
## - se vuelve al inicio desde los altares y desde Devium
## - con los muros falsos en pie no se alcanza ningun secreto; abiertos, F1-F5 si (y se vuelve) y ninguna zona Z
## - cada llave se alcanza sin abrir ninguna puerta que la pida; con las llaves, las puertas de fondo dan a Z1
## - los poderes abren lo suyo: subir 6 = Z3; hueco 9 y la barrera de Z2 = Z2 y Z4; la barrera de Z5 = Z5;
##   subir 10 = ademas Z6

const Volcar := preload("res://scripts/herramientas/volcar_nivel.gd")
const ALTO := 4                  # casillas libres que necesita Halbert
const SUBE := 3
const HUECO := 4

var d: Dictionary
var ancho := 0
var alto := 0
var enlaces := {}                # casilla -> casilla: puertas de fondo que se pueden cruzar
var salas := {}                  # clave -> Rect2i
var fallos: Array[String] = []
var bien: Array[String] = []


func _init() -> void:
	var t0 := Time.get_ticks_msec()
	var raiz: Node = load(NivelEscena.ESCENA).instantiate()
	d = NivelEscena.datos(raiz)
	var avisos: Array = []
	Volcar.mapa_de(raiz, d, avisos)
	raiz.free()
	for a in avisos:
		fallos.append("Salidas. " + a)
	if avisos.is_empty():
		bien.append("cada salida casa con la de la sala vecina")
	for k in d["salas"]:
		var r: Array = d["salas"][k]
		salas[k] = Rect2i(r[0], r[1], r[2] - r[0], r[3] - r[1])
	var cerrado := _mapa([], [])
	var inicio := _casilla(d["inicio"])
	if not _se_pisa(cerrado, inicio):
		_falla("El inicio", d["inicio"], "no esta sobre un suelo con %d casillas libres encima" % ALTO)
		_fin(t0)
		return
	_abre_puertas([])
	var base := _alcance(cerrado, inicio, SUBE, HUECO)
	_nadie_flota(cerrado, base)
	_repisas(cerrado, base)
	_vueltas(cerrado, inicio)
	# secretos
	var ids_f: Array = d.get("muros_falsos", []).map(func(s): return s["id"])
	_secretos("con los muros falsos en pie y sin poderes", base, [])
	var abierto := _mapa(ids_f, [])
	var con_f := _alcance(abierto, inicio, SUBE, HUECO)
	_secretos("con los muros falsos abiertos y sin poderes", con_f, ["F1", "F2", "F3", "F4", "F5"])
	var n := fallos.size()
	for s in d.get("muros_falsos", []):
		var c := _casilla(s["objeto"])
		if con_f.has(c) and not _alcance(abierto, c, SUBE, HUECO, inicio).has(inicio):
			_falla("Muro falso %s «%s»" % [s["id"], s["nombre"]], s["objeto"], "se entra, pero no se puede volver al inicio")
	if fallos.size() == n:
		bien.append("de los muros falsos se vuelve al inicio")
	_secretos("subiendo 6 casillas (Hielo o Ascenso)", _alcance(cerrado, inicio, 6, HUECO), ["Z3"])
	_llaves(cerrado, inicio, base)
	_secretos("cruzando 9 casillas y con la barrera de Z2 abierta (Paso)", _alcance(_mapa([], ["Z2"]), inicio, SUBE, 9), ["Z2", "Z4"])
	_secretos("con la barrera de Z5 abierta (Apertura)", _alcance(_mapa([], ["Z5"]), inicio, SUBE, HUECO), ["Z5"])
	_secretos("subiendo 10 casillas (Mano)", _alcance(cerrado, inicio, 10, HUECO), ["Z6"], true)
	_fin(t0)


func _abre_puertas(llaves: Array) -> void:
	## enlaces de las puertas de fondo sin llave o con una de estas
	enlaces.clear()
	var sitio := {}
	for p in d.get("puertas_fondo", []):
		sitio[p["id"]] = _casilla([float(p["pos"][0]) - 0.5, p["pos"][1]])
	for p in d.get("puertas_fondo", []):
		if not sitio.has(p["destino"]):
			_falla("Puerta de fondo «%s»" % p["id"], p["pos"], "su destino «%s» no existe" % p["destino"])
		elif p["llave"] == "" or p["llave"] in llaves:
			enlaces[sitio[p["id"]]] = sitio[p["destino"]]


func _llaves(m: Array[PackedByteArray], inicio: Vector2i, base: Dictionary) -> void:
	## se cogen las llaves que se alcanzan, se abren sus puertas y se repite
	var n := fallos.size()
	var tengo: Array = []
	var llega := base
	var mas := true
	while mas:
		mas = false
		for l in d.get("llaves", []):
			if not l["id"] in tengo and llega.has(_casilla([float(l["pos"][0]) - 0.5, l["pos"][1]])):
				tengo.append(l["id"])
				mas = true
		_abre_puertas(tengo)
		llega = _alcance(m, inicio, SUBE, HUECO)
	for l in d.get("llaves", []):
		if not l["id"] in tengo:
			_falla("Llave «%s»" % l["id"], l["pos"], "no se puede llegar hasta ella")
	for p in d.get("puertas_fondo", []):
		var c := _casilla([float(p["pos"][0]) - 0.5, p["pos"][1]])
		if p["llave"] != "" and not d.get("llaves", []).any(func(l): return l["id"] == p["llave"]):
			_falla("Puerta de fondo «%s»" % p["id"], p["pos"], "pide la llave «%s», que no está en el nivel" % p["llave"])
		elif not llega.has(c):
			_falla("Puerta de fondo «%s»" % p["id"], p["pos"], "no se puede llegar hasta ella")
		elif not _alcance(m, c, SUBE, HUECO, inicio).has(inicio):
			_falla("Puerta de fondo «%s»" % p["id"], p["pos"], "desde ahí no se puede volver al inicio")
	if fallos.size() == n:
		bien.append("se llega a las %d llaves y a las %d puertas de fondo, y se vuelve" % [tengo.size(), d.get("puertas_fondo", []).size()])
	_secretos("con las llaves", llega, ["Z1"])
	_abre_puertas([])


func _fin(t0: int) -> void:
	print("")
	for b in bien:
		print("  bien:  " + b)
	for f in fallos:
		print("  FALLO: " + f)
	print("")
	print("TODO BIEN" if fallos.is_empty() else "HAY %d FALLOS" % fallos.size(), " (%.1f s)" % ((Time.get_ticks_msec() - t0) / 1000.0))
	quit(0 if fallos.is_empty() else 1)


# ------------------------------------------------------------------------------------------------ mensajes
func _donde(p: Array) -> String:
	## "sala N2 Corredor de celdas, casilla 9, 12": contada desde la esquina de arriba a la izquierda de la sala (0, 0),
	## que es como la da el editor (posicion entre 64); la fila es la que ocupan los pies
	var c := _casilla(p)
	var mejor := ""
	var dist := INF
	for k in salas:
		var r: Rect2i = salas[k]
		var q := Vector2(c).clamp(Vector2(r.position), Vector2(r.end - Vector2i.ONE))
		if q.distance_to(Vector2(c)) < dist:
			dist = q.distance_to(Vector2(c))
			mejor = k
	var o: Vector2i = c - (salas[mejor] as Rect2i).position
	return "sala %s%s, casilla %d, %d" % [mejor, "" if dist == 0.0 else " (fuera de ella)", o.x, o.y]


func _falla(que: String, p: Array, por: String) -> void:
	fallos.append("%s (%s): %s" % [que, _donde(p), por])


# ------------------------------------------------------------------------------------------------ mapa
static func _casilla(p: Array) -> Vector2i:
	## casilla que ocupan los pies de algo cuyo pie esta en [x, y] (y = fila del suelo)
	return Vector2i(int(floor(float(p[0]) + 0.5)), int(ceil(float(p[1]))) - 1)


func _mapa(muros_abiertos: Array, barreras_abiertas: Array) -> Array[PackedByteArray]:
	## 0 aire, 1 piedra, 2 repisa; con los cierres, las puertas y los secretos como estan al jugar
	var filas: Array = Level.build_map(d)
	alto = filas.size()
	ancho = String(filas[0]).length()
	var m: Array[PackedByteArray] = []
	for f: String in filas:
		var b := PackedByteArray()
		b.resize(ancho)
		for x in ancho:
			b[x] = 1 if f[x] == "#" else (2 if f[x] == "=" else 0)
		m.append(b)
	for s in d.get("muros_falsos", []):
		if s["id"] in muros_abiertos:
			_pon(m, s["sala"], 0)
			_pon(m, s["muro"], 0)
			for r in s.get("repisas", []):
				_pon(m, [r[0], r[1], r[2], r[1] + 1], 2)
	for z in d.get("zonas_secretas", []):
		if z.has("barrera"):
			var abierta: bool = z["id"] in barreras_abiertas
			if abierta and z["poder"] == "Apertura":      # hasta entonces, maciza
				_pon(m, z["sala"], 0)
				_pon(m, z["barrera"], 0)
				for r in z.get("repisas", []):
					_pon(m, [r[0], r[1], r[2], r[1] + 1], 2)
			elif not abierta:
				_pon(m, z["barrera"], 1)
	for e in d.get("escaleras", []):           # escalera de caracol: para el recorrido, una repisa cada 3 casillas
		var x := int(roundf(float(e["pos"][0])))
		var y0 := int(e["pos"][1])
		for y in range(y0 + 3, y0 + int(e["casillas"]), 3):
			_pon(m, [x - 6, y, x + 6, y + 1], 2)
	for it in d.get("muebles", []):            # muebles que se pisan (Repisa), si su tablero cae a casilla exacta
		var k: Dictionary = MuebleSala.kit().get(String(it[0]), {})
		if it.size() < 4 or not it[3].get("repisa", false) or not k.has("tablero"):
			continue
		var y := float(it[2]) - float(k["tablero"][2]) / 64.0
		if absf(y - roundf(y)) < 0.01:
			var cx := float(it[1]) + 0.5
			_pon(m, [ceili(cx + float(k["tablero"][0]) / 64.0 - 0.5), roundi(y),
					floori(cx + float(k["tablero"][1]) / 64.0 + 0.5), roundi(y) + 1], 2)
	for c in d.get("cierres", []):
		_pon(m, [c[1], c[2], c[1] + 1, c[3]], 1)
	for p in d.get("puertas", []):             # la hoja se abre; el timpano de encima es piedra
		_pon(m, [p["pos"][0], p["pos"][1] - 5, p["pos"][0] + 3, p["pos"][1] - 4], 1)
	return m


func _pon(m: Array[PackedByteArray], r: Array, v: int) -> void:
	for y in range(maxi(int(r[1]), 0), mini(int(r[3]), alto)):
		for x in range(maxi(int(r[0]), 0), mini(int(r[2]), ancho)):
			m[y][x] = v


func _cabe(m: Array[PackedByteArray], x: int, y: int) -> bool:
	if x < 0 or x >= ancho or y - ALTO + 1 < 0 or y >= alto:
		return false
	for i in ALTO:
		if m[y - i][x] == 1:
			return false
	return true


func _se_pisa(m: Array[PackedByteArray], c: Vector2i) -> bool:
	return _cabe(m, c.x, c.y) and c.y + 1 < alto and m[c.y + 1][c.x] != 0


func _alcance(m: Array[PackedByteArray], desde: Vector2i, sube: int, hueco: int, hasta := Vector2i(-1, -1)) -> Dictionary:
	## casillas que se pisan partiendo de `desde`. En el aire, el estado es (casilla, lo que queda por subir, lo que
	## queda por avanzar); al caer ya no se sube. Con `hasta`, para al llegar
	var pisadas := {}
	if not _se_pisa(m, desde):
		return pisadas
	var ns := sube + 1
	var nh := hueco + 2
	var cabe := PackedByteArray()      # 1 cabe, 2 cabe y se pisa
	cabe.resize(ancho * alto)
	for y in alto:
		for x in ancho:
			if m[y][x] != 1 and _cabe(m, x, y):
				cabe[y * ancho + x] = 2 if y + 1 < alto and m[y + 1][x] != 0 else 1
	var visto := PackedByteArray()
	visto.resize(ancho * alto * ns * nh)
	var suelo: Array[int] = [desde.y * ancho + desde.x]
	pisadas[desde] = true
	var pila: Array[int] = []
	while not suelo.is_empty():
		var g: int = suelo.pop_back()
		if hasta.x >= 0 and pisadas.has(hasta):
			return pisadas
		pila.append((g * ns + sube) * nh + hueco + 1)          # salto, y tambien andar y dejarse caer
		var gy := g / ancho
		var otra: Vector2i = enlaces.get(Vector2i(g % ancho, gy), Vector2i(-1, -1))
		if otra.x >= 0 and not pisadas.has(otra) and _se_pisa(m, otra):
			pisadas[otra] = true
			suelo.append(otra.y * ancho + otra.x)
		if gy + 1 < alto and m[gy + 1][g % ancho] == 2 and cabe[g + ancho] > 0:
			pila.append((g + ancho) * ns * nh + hueco + 1)     # abajo desde una repisa
		while not pila.is_empty():
			var e: int = pila.pop_back()
			if visto[e]:
				continue
			visto[e] = 1
			var h := e % nh
			var s := (e / nh) % ns
			var c := e / nh / ns
			if cabe[c] == 2 and not (s == sube and c == g):
				var v := Vector2i(c % ancho, c / ancho)
				if not pisadas.has(v):
					pisadas[v] = true
					suelo.append(c)
			if s > 0 and c >= ancho and cabe[c - ancho] > 0:
				pila.append(((c - ancho) * ns + s - 1) * nh + h)
			if h > 0:
				for dx in [-1, 1]:
					if cabe[c + dx] > 0:
						pila.append(((c + dx) * ns + 0) * nh + h - 1)
						if s > 0:
							pila.append(((c + dx) * ns + s) * nh + h - 1)
			if cabe[c] == 1 and c + ancho < cabe.size() and cabe[c + ancho] > 0:
				pila.append((c + ancho) * ns * nh + h)
	return pisadas


# ------------------------------------------------------------------------------------------------ comprobaciones
func _gente() -> Array:
	## [que, [x, y]] de todo lo que tiene que estar de pie en un sitio al que se llegue
	var out: Array = []
	for tipo in EnemigoSala.LISTAS:
		for p in d.get(EnemigoSala.LISTAS[tipo][0], []):
			out.append([tipo.capitalize(), p])
		var ol: Array = d.get(EnemigoSala.LISTAS[tipo][1], [])
		for i in ol.size():
			for p in ol[i]:
				out.append(["%s de la oleada %d" % [tipo.capitalize(), i + 1], p])
	for p in d.get("altares", []):
		out.append(["Altar", p])
	for a in d.get("altares_padre", []):
		out.append(["Altar «%s»" % a["id"], a["pos"]])
	for p in d.get("curaciones", []):
		out.append(["Curación", p])
	out.append(["Devium", d["devium"]])
	return out


func _nadie_flota(m: Array[PackedByteArray], base: Dictionary) -> void:
	var n := fallos.size()
	var g := _gente()
	for e in g:
		var c := _casilla(e[1])
		if c.x < 0 or c.x >= ancho or c.y < 0 or c.y + 1 >= alto:
			_falla(e[0], e[1], "está fuera del nivel")
		elif m[c.y][c.x] == 1:
			_falla(e[0], e[1], "está metido en la piedra")
		elif m[c.y + 1][c.x] == 0 or absf(float(e[1][1]) - roundf(float(e[1][1]))) > 0.01:
			_falla(e[0], e[1], "flota: no tiene suelo justo debajo")
		elif not base.has(c):
			_falla(e[0], e[1], "no se puede llegar hasta ahí desde el inicio")
	if fallos.size() == n:
		bien.append("nadie flota y se llega a todos (%d entre enemigos, oleadas, altares, curaciones y Devium)" % g.size())


func _repisas(m: Array[PackedByteArray], base: Dictionary) -> void:
	var n := fallos.size()
	var total := 0
	var de_zona := {}
	for z in d.get("zonas_secretas", []):
		for r in z.get("repisas", []):
			for x in range(int(r[0]), int(r[2])):
				de_zona[Vector2i(x, int(r[1]))] = true
	for y in range(1, alto):
		var x := 0
		while x < ancho:
			if m[y][x] != 2 or de_zona.has(Vector2i(x, y)):
				x += 1
				continue
			var x0 := x
			var llega := false
			while x < ancho and m[y][x] == 2:
				llega = llega or base.has(Vector2i(x, y - 1))
				x += 1
			total += 1
			if not llega:
				fallos.append("Plataforma de %d casillas (%s): no se puede subir a ella" % [x - x0, _donde([x0, y + 1])])
	if fallos.size() == n:
		bien.append("se llega a las %d plataformas" % total)


func _vueltas(m: Array[PackedByteArray], inicio: Vector2i) -> void:
	var n := fallos.size()
	for e in _gente():
		if String(e[0]).begins_with("Altar") or e[0] == "Devium":
			if not _alcance(m, _casilla(e[1]), SUBE, HUECO, inicio).has(inicio):
				_falla(e[0], e[1], "desde ahí no se puede volver al inicio")
	if fallos.size() == n:
		bien.append("se vuelve al inicio desde todos los altares y desde Devium")


func _secretos(caso: String, llega: Dictionary, esperados: Array, al_menos := false) -> void:
	var n := fallos.size()
	for s in d.get("muros_falsos", []) + d.get("zonas_secretas", []):
		var si := llega.has(_casilla(s["objeto"]))
		var debe: bool = s["id"] in esperados
		var que := "%s «%s»" % [s["id"], s["nombre"]]
		if debe and not si:
			_falla(que, s["objeto"], "no se llega a su premio %s, y debería" % caso)
		elif si and not debe and not al_menos:
			_falla(que, s["objeto"], "se llega a su premio %s, y no debería" % caso)
	if fallos.size() == n:
		bien.append("%s: %s" % [caso, "ningún secreto" if esperados.is_empty() else ("se llega a " + ", ".join(esperados))])
