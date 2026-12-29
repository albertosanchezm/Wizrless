@tool
class_name NivelEscena
extends Node2D
## Escena del nivel (scenes/nivel_escuela.tscn): instancia las salas (scenes/salas/escuela/<id>.tscn) en su sitio y guarda,
## como nodos a la vista, lo que es de todo el nivel (pasos entre salas, huecos cerrados, puertas de combate,
## emboscada, cielo abierto, inicio, Devium, disparos de la arena...). Guia: docs/editar_salas.md.
## Es la unica fuente del nivel: el juego monta sus datos con datos() (el mismo diccionario que daba el json, ya
## archivado en data/archivo/) y el interior de cada sala sale de sus capas Muros y Plataformas.
## Ajustes.nivel_escenas = false (o NIVEL=json) vuelve al json archivado.

const ESCENA := "res://scenes/nivel_escuela.tscn"
const JSON_ARCHIVADO := "res://data/archivo/escuela_fase1.json"
const JSON_ANTIGUO := "res://data/levels/escuela_fase1.json"
const T := 64.0
const PuertaFondo := preload("res://scripts/props/puerta_fondo.gd")
const Llave := preload("res://scripts/props/llave.gd")
const Escalera := preload("res://scripts/props/escalera_caracol.gd")
const Mascaron := preload("res://scripts/props/mascaron.gd")
const Vidriera := preload("res://scripts/props/vidriera.gd")
const OLEADAS := ["oleadas", "oleadas_gatos", "oleadas_acolitos", "oleadas_guardias"]

## lo que no es un sitio del nivel: nombre, tamano en casillas, fondos, armas iniciales, piloto, sala del cielo...
@export var generales: Dictionary = {}


static func activo() -> bool:
	return Ajustes.nivel_escenas and OS.get_environment("NIVEL") != "json" and ResourceLoader.exists(ESCENA)


static func num(v: float) -> float:
	return snappedf(v, 0.001)


## los datos del nivel desde la escena (cargandola)
static func cargar() -> Dictionary:
	var raiz: Node = load(ESCENA).instantiate()
	var d := datos(raiz)
	raiz.free()
	return d


static func salas_de(raiz: Node) -> Array[Sala]:
	var out: Array[Sala] = []
	for n in raiz.get_children():
		if n is Sala:
			out.append(n)
	return out


static func datos(raiz: Node) -> Dictionary:
	var d: Dictionary = raiz.generales.duplicate(true) if raiz is NivelEscena else {}
	d["salas"] = {}
	var listas := {}          # clave -> [[orden, valor], ...]
	var dicts := {}           # clave -> {nombre: valor}
	var oleadas := {}         # clave -> [[], [], [], []]
	for k in OLEADAS:
		oleadas[k] = [[], [], [], []]
	var celdas: Array = []
	var velas: Array = []
	var i := 0
	for n in _todos(raiz):
		i += 1
		var orden: int = n.get_meta("orden", 1000000 + i)
		if n is Sala:
			var r: Rect2i = n.rect()
			d["salas"][n.clave()] = [float(r.position.x), float(r.position.y), float(r.end.x), float(r.end.y)]
			celdas.append(_celdas(n))
			velas.append_array(_velas(n))
		elif n is MuebleSala:
			_mete(listas, "muebles", orden, n.valor())
		elif n is PiezaSala:
			_mete(listas, "piezas", orden, n.valor())
		elif n is EnemigoSala:
			if n.oleada < 0:
				_mete(listas, n.lista(), orden, n.valor())
			else:
				oleadas[n.lista()][n.oleada].append([orden, n.valor()])
		elif n is SecretoSala:
			_mete(listas, n.clave, orden, n.valor())
		elif n is Puerta:
			var p: Vector2 = _global(n) / T
			_mete(listas, "puertas", orden, {"id": n.id, "pos": [num(p.x), num(p.y)], "abierta": n.abierta})
		elif n is PuertaFondo:
			_mete(listas, "puertas_fondo", orden, n.datos(_global(n)))
		elif n is Llave:
			_mete(listas, "llaves", orden, n.datos(_global(n)))
		elif n is Escalera:
			_mete(listas, "escaleras", orden, n.datos(_global(n)))
		elif n is Mascaron:
			_mete(listas, "mascarones", orden, n.datos(_global(n)))
		elif n is Vidriera:
			_mete(listas, "vidrieras", orden, n.datos(_global(n)))
		elif n is ZonaNivel and n.oculto:
			continue
		elif n is PuntoNivel or n is ZonaNivel:
			var v: Variant = n.valor()
			if n is ZonaNivel and n.nombre != "":
				if not dicts.has(n.clave):
					dicts[n.clave] = {}
				dicts[n.clave][n.nombre] = v
			elif n.unico:
				d[n.clave] = v
			else:
				_mete(listas, n.clave, orden, v)
	for k in listas:
		var l: Array = listas[k]
		l.sort_custom(func(a, b): return a[0] < b[0])
		d[k] = l.map(func(e): return e[1])
	for k in dicts:
		d[k] = dicts[k]
	for k in oleadas:
		d[k] = oleadas[k].map(func(l):
			l.sort_custom(func(a, b): return a[0] < b[0])
			return l.map(func(e): return e[1]))
	d["_celdas"] = celdas
	d["_velas"] = velas
	return d


static func _mete(listas: Dictionary, k: String, orden: int, v: Variant) -> void:
	if not listas.has(k):
		listas[k] = []
	listas[k].append([orden, v])


static func _todos(n: Node) -> Array:
	## todos los nodos de la escena en orden, sin entrar en las velas (van aparte) ni dentro de las puertas
	var out: Array = []
	for c in n.get_children():
		out.append(c)
		if c is Puerta or c is PuertaFondo or c is Llave or c is Vidriera or c is Mascaron or c is Escalera or c.name == "Velas" or c is EnemigoSala:
			continue
		out.append_array(_todos(c))
	return out


static func _global(n: Node2D) -> Vector2:
	var p := n.position
	var q := n.get_parent()
	while q and not (q is NivelEscena):
		if q is Node2D:
			p = (q as Node2D).transform * p
		q = q.get_parent()
	return p


static func _velas(s: Sala) -> Array:
	## [sala, tipo, pie en unidades de mundo, Vela.datos()] de cada vela del grupo Velas
	var out: Array = []
	var g := s.get_node_or_null("Velas")
	for v in g.get_children() if g else []:
		if v is Vela:
			out.append([s.clave(), v.tipo, s.position + g.transform * v.position, v.datos()])
	return out


static func _celdas(s: Sala) -> Array:
	## [x0, y0, ancho, alto, filas...] de la sala con una casilla de borde: "#" piedra, "=" repisa, "." aire
	var muros := s.get_node_or_null("Muros") as TileMapLayer
	var repisas := s.get_node_or_null("Plataformas") as TileMapLayer
	var o := s.origen() - Vector2i.ONE
	var t := s.tamano + Vector2i(2, 2)
	var out: Array = [o.x, o.y, t.x, t.y]
	for y in t.y:
		var fila := ""
		for x in t.x:
			var c := Vector2i(x - 1, y - 1)
			fila += "#" if muros and muros.get_cell_source_id(c) != -1 else ("=" if repisas and repisas.get_cell_source_id(c) != -1 else ".")
		out.append(fila)
	return out


## pone el interior (y el borde) de cada sala en el mapa; lo llama Level.build_map
static func pon_celdas(g: Array, celdas: Array) -> void:
	for c in celdas:
		var x0: int = c[0]
		var y0: int = c[1]
		for y in int(c[3]):
			var gy := y0 + y
			if gy < 0 or gy >= g.size():
				continue
			var fila: String = c[4 + y]
			var r: String = g[gy]
			var a := maxi(x0, 0)
			var b := mini(x0 + fila.length(), r.length())
			if b > a:
				g[gy] = r.substr(0, a) + fila.substr(a - x0, b - a) + r.substr(b)
