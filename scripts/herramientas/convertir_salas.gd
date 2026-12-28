extends SceneTree
## Conversion de una vez del nivel de la escuela: del json archivado (data/archivo/escuela_fase1.json) a escenas.
##   Godot --headless --path . --script res://scripts/herramientas/convertir_salas.gd [-- N1 N2 ...]
## - Una escena por sala (scenes/salas/escuela/<id>.tscn) con su interior y una casilla de borde pintados en Muros y
##   Plataformas (con el material de la sala), sus muebles, piezas, puertas, enemigos (y oleadas), altares,
##   curaciones, pistas, decorado, dialogos, secretos, salidas y una copia oculta de sus velas.
## - scenes/nivel_escuela.tscn: las salas en su sitio y lo que es de todo el nivel como nodos.
## No sobrescribe una sala que ya tenga escena, ni la escena del nivel si ya existe (son de Alberto): solo crea lo que
## falta. Cada sitio va a la sala que lo contiene (o a la mas cercana). Guarda el orden del json (meta "orden").

const SALAS := "res://scenes/salas/escuela/"
const TILESET := "res://assets/salas/salas_tileset.tres"
const T := 64.0
const PANO := 8
## de todo el nivel (nodos de scenes/nivel_escuela.tscn); lo demas va a su sala
const DEL_NIVEL := ["pasos", "cerrados", "cielo_abierto", "puertas_combate", "emboscada", "puerta_arena", "disparo_arena",
		"disparo_salon", "inicio", "inicio_en_arena", "cierres", "solido_fuente", "grieta", "cerradas_al_empezar",
		"repisas_patio", "devium"]
const GENERALES := ["nombre", "tamano", "fondos", "armas_iniciales", "piloto", "cielo", "cielo_suelo"]

var d: Dictionary
var rects := {}            # clave -> Rect2i
var mats := []             # [Rect2i, material]
var salas := {}            # clave -> Sala
var orden := 0


func _init() -> void:
	var pedidas := OS.get_cmdline_user_args()
	d = JSON.parse_string(FileAccess.get_file_as_string(NivelEscena.JSON_ARCHIVADO))
	for k in d["salas"]:
		var r: Array = d["salas"][k]
		rects[k] = Rect2i(int(r[0]), int(r[1]), int(r[2]) - int(r[0]), int(r[3]) - int(r[1]))
	mats = Room.Fondos.materiales("res://assets/environment/escuela_hd/", rects)
	# el mapa sin lo que depende de los ajustes (pilon de la fuente, repisas del patio): eso se pone despues
	var base := d.duplicate(true)
	base.erase("solido_fuente")
	base.erase("repisas_patio")
	var map: Array = Level.build_map(base)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SALAS))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TILESET.get_base_dir()))
	var ts := _tileset()
	var velas: Node = load("res://scenes/velas_escuela.tscn").instantiate()
	for k in d["salas"]:
		var s := _sala(k, map, ts, velas)
		salas[k] = s
	_reparte()
	var nivel := NivelEscena.new()
	nivel.name = "NivelEscuela"
	for g in GENERALES:
		if d.has(g):
			nivel.generales[g] = d[g]
	for k in d["salas"]:
		var id := String(k).get_slice(" ", 0)
		var ruta := SALAS + id + ".tscn"
		if (pedidas.is_empty() or id in pedidas) and not ResourceLoader.exists(ruta):
			var ps := PackedScene.new()
			ps.pack(salas[k])
			ResourceSaver.save(ps, ruta)
			print("convertir_salas: %s -> %s" % [k, ruta])
		elif ResourceLoader.exists(ruta):
			print("convertir_salas: %s ya tiene escena, no se toca" % id)
	_nivel(nivel)
	if ResourceLoader.exists(NivelEscena.ESCENA):
		print("convertir_salas: %s ya existe, no se toca" % NivelEscena.ESCENA)
	else:
		for k in d["salas"]:
			var id := String(k).get_slice(" ", 0)
			if ResourceLoader.exists(SALAS + id + ".tscn"):
				var inst: Node = load(SALAS + id + ".tscn").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
				inst.name = id
				inst.position = Vector2(rects[k].position) * T      # la raiz de la sala va en (0, 0): su sitio, aqui
				inst.set_meta("_edit_lock_", true)
				nivel.add_child(inst)
				nivel.move_child(inst, salas.keys().find(k))
				inst.owner = nivel
		var pn := PackedScene.new()
		pn.pack(nivel)
		ResourceSaver.save(pn, NivelEscena.ESCENA)
		print("convertir_salas: -> %s" % NivelEscena.ESCENA)
	for s in salas.values():
		s.free()
	nivel.free()
	velas.free()
	quit()


# ------------------------------------------------------------------------------------------------ tileset
func _tileset() -> TileSet:
	if ResourceLoader.exists(TILESET):
		return load(TILESET)
	## para ver y pintar en el editor: la piedra del juego (fuente 0: paños de sillar, mamposteria y ladrillo de
	## 8x8 casillas, como Room) y las repisas (fuente 1). Sin fisica: el juego pone la suya
	var ts := TileSet.new()
	ts.tile_size = Vector2i(64, 64)
	var piedra := TileSetAtlasSource.new()
	piedra.texture = load(Room.MUROS + "muros.png")
	piedra.texture_region_size = Vector2i(64, 64)
	ts.add_source(piedra, 0)
	for y in PANO:
		for x in PANO * 3:
			piedra.create_tile(Vector2i(x, y))
	var repisa := TileSetAtlasSource.new()
	repisa.texture = load(Room.PLATAFORMAS)
	repisa.texture_region_size = Vector2i(64, 64)
	ts.add_source(repisa, 1)
	for y in repisa.texture.get_height() / 64:
		for x in 5:
			repisa.create_tile(Vector2i(x, y))
	ResourceSaver.save(ts, TILESET)
	return load(TILESET)


func _material(x: int, y: int) -> int:
	var m := 0
	for e in mats:
		if (e[0] as Rect2i).grow(3).has_point(Vector2i(x, y)):
			m = int(e[1])
	return m


# ------------------------------------------------------------------------------------------------ sala
func _sala(clave: String, map: Array, ts: TileSet, velas: Node) -> Sala:
	var r: Rect2i = rects[clave]
	var s := Sala.new()
	s.id = clave.get_slice(" ", 0)
	s.name = s.id
	s.nombre = clave.substr(s.id.length() + 1)
	s.tamano = r.size
	s.tipo = "exterior" if clave == d.get("cielo", "") else "interior"
	s.planta = int(round((28 - r.end.y) / 14.0))
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/environment/escuela_hd/fondos.json"))
	if meta["salas"].has(clave):
		var arch := String(meta["salas"][clave]["archivo"])
		s.parallax = bool(meta["salas"][clave].get("parallax", false))
		for f in ["res://assets/environment/escuela_hd/%s_p1.webp" % arch, "res://assets/environment/escuela_hd/%s.webp" % arch]:
			if ResourceLoader.exists(f):
				var fondo := Sprite2D.new()
				fondo.name = "Fondo"
				fondo.texture = load(f)
				fondo.centered = false
				fondo.scale = Vector2(4, 4)
				fondo.position = (Vector2(r.size) * T - Vector2(fondo.texture.get_size()) * 4.0) * 0.5
				fondo.z_index = -30
				fondo.set_meta("_edit_lock_", true)
				fondo.editor_description = "Guia: el dibujo de la sala. El juego pinta el suyo; esto no se usa al jugar."
				_pon(s, fondo, s)
				break
	var muros := TileMapLayer.new()
	muros.name = "Muros"
	muros.tile_set = ts
	var plat := TileMapLayer.new()
	plat.name = "Plataformas"
	plat.tile_set = ts
	# bloqueados: no se arrastran ni se llevan los clics, y se pintan igual al elegirlos en el arbol
	muros.set_meta("_edit_lock_", true)
	plat.set_meta("_edit_lock_", true)
	_pon(s, muros, s)
	_pon(s, plat, s)
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			if y < 0 or y >= map.size() or x < 0 or x >= String(map[0]).length():
				continue
			var c := String(map[y][x])
			var local := Vector2i(x, y) - r.position
			if c == "#":
				muros.set_cell(local, 0, Vector2i(x % PANO + _material(x, y) * PANO, y % PANO))
			elif c == "=":
				var izq: bool = map[y][x - 1] == "="
				var der: bool = map[y][x + 1] == "="
				var pieza := (4 if not der else 0) if not izq else (3 if not der else (2 if x % 4 == 2 else 1))
				plat.set_cell(local, 1, Vector2i(pieza, 0))
	for g in ["Muebles", "Piezas", "Puertas", "Enemigos", "Altares", "Secretos", "Dialogos", "Decorado", "Salidas", "Emboscada"]:
		_pon(s, _grupo(g), s)
	# velas: copia de las de scenes/velas_escuela.tscn, oculta y bloqueada mientras el juego lea esa escena
	var g_velas := _grupo("Velas")
	g_velas.scale = Vector2(4, 4)
	g_velas.visible = false
	g_velas.editor_description = "Copia. Las velas se editan aun en scenes/velas_escuela.tscn."
	_pon(s, g_velas, s)
	var vs := velas.get_node_or_null(clave)
	if vs:
		for v in vs.get_children():
			if v is Vela:
				var n: Node2D = load("res://scenes/fx/vela.tscn").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
				n.name = v.name
				n.position = vs.position + v.position - Vector2(r.position) * T / 4.0
				for prop in ["tipo", "mirando", "tamano", "luz", "alcance", "intensidad"]:
					n.set(prop, v.get(prop))
				n.set_meta("_edit_lock_", true)
				_pon(g_velas, n, s)
	_salidas(s, clave)
	return s


func _salidas(s: Sala, clave: String) -> void:
	var r: Rect2i = rects[clave]
	var huecos: Array = []
	for p in d["pasos"]:
		huecos.append([p, "paso"])
	for k in d.get("cerrados", {}):
		huecos.append([d["cerrados"][k], "cerrado"])
	for h in huecos:
		var p: Array = h[0]
		var q := Rect2i(int(p[0]), int(p[1]), int(p[2]) - int(p[0]), int(p[3]) - int(p[1]))
		var lado := ""
		if q.position.x == r.end.x and q.position.y < r.end.y and q.end.y > r.position.y:
			lado = "derecha"
		elif q.end.x == r.position.x and q.position.y < r.end.y and q.end.y > r.position.y:
			lado = "izquierda"
		elif q.end.y == r.position.y and q.position.x < r.end.x and q.end.x > r.position.x:
			lado = "arriba"
		elif q.position.y == r.end.y and q.position.x < r.end.x and q.end.x > r.position.x:
			lado = "abajo"
		if lado == "":
			continue
		var n := SalidaSala.new()
		n.name = "Salida %s %d" % [lado, s.get_node("Salidas").get_child_count() + 1]
		n.lado = lado
		n.position = Vector2(q.position - r.position) * T
		n.tamano = q.size
		n.clase = h[1]
		for pu in d.get("puertas", []):
			if q.grow(1).has_point(Vector2i(int(pu["pos"][0]), int(pu["pos"][1]) - 1)):
				n.clase = "puerta"
		var otra := q.grow(1)
		for k in rects:
			if k != clave and (rects[k] as Rect2i).intersects(otra):
				n.destino = k
		n.set_meta("_edit_group_", true)
		_pon(s.get_node("Salidas"), n, s)


# ------------------------------------------------------------------------------------------------ reparto
func _duena(x: float, y: float) -> String:
	## la sala que contiene la casilla (con su suelo), o la mas cercana
	var mejor := ""
	var dist := INF
	for k in rects:
		var r: Rect2i = rects[k]
		if x >= r.position.x and x < r.end.x and y >= r.position.y and y <= r.end.y:
			return k
		var dx := maxf(maxf(r.position.x - x, x - r.end.x), 0.0)
		var dy := maxf(maxf(r.position.y - y, y - r.end.y), 0.0)
		if dx * dx + dy * dy < dist:
			dist = dx * dx + dy * dy
			mejor = k
	return mejor


func _local(k: String, global: Vector2) -> Vector2:
	return global - Vector2(rects[k].position) * T


func _pie(x: float, y: float) -> Vector2:
	return Vector2(x * T + T * 0.5, y * T)


func _reparte() -> void:
	for m in d.get("muebles", []):
		var k := _duena(float(m[1]), float(m[2]))
		var n := MuebleSala.new()
		n.pieza = String(m[0])
		var opts: Dictionary = m[3] if m.size() > 3 else {}
		n.volteado = bool(opts.get("flip", false))
		n.repisa = bool(opts.get("repisa", false))
		_en(k, "Muebles", n, _pie(m[1], m[2]), String(m[0]))
	for m in d.get("piezas", []):
		var k := _duena(float(m[1]), float(m[2]))
		var n := PiezaSala.new()
		n.pieza = String(m[0])
		if m.size() > 3:
			n.opciones = m[3]
		_en(k, "Piezas", n, _pie(m[1], m[2]), String(m[0]))
	for p in d.get("puertas", []):
		var k := _duena(float(p["pos"][0]) - 0.5, float(p["pos"][1]))
		var n: Puerta = load("res://scenes/props/puerta.tscn").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
		n.id = String(p["id"])
		n.abierta = bool(p.get("abierta", false))
		_en(k, "Puertas", n, Vector2(float(p["pos"][0]), float(p["pos"][1])) * T, String(p["id"]))
	for tipo in EnemigoSala.LISTAS:
		var listas: Array = EnemigoSala.LISTAS[tipo]
		for e in d.get(listas[0], []):
			_enemigo(tipo, -1, e)
		var ol: Array = d.get(listas[1], [])
		for i in ol.size():
			for e in ol[i]:
				_enemigo(tipo, i, e)
	for clave in ["altares", "curaciones", "pistas_escarcha"]:
		for e in d.get(clave, []):
			var n := PuntoNivel.new()
			n.clave = clave
			_en(_duena(e[0], e[1]), "Altares" if clave == "altares" else "Decorado", n, _pie(e[0], e[1]), clave.trim_suffix("s"))
	for e in d.get("altares_padre", []):
		var n := PuntoNivel.new()
		n.clave = "altares_padre"
		n.forma = "dict"
		n.campos = e.duplicate(true)
		n.campos.erase("pos")
		_en(_duena(e["pos"][0], e["pos"][1]), "Altares", n, _pie(e["pos"][0], e["pos"][1]), "altar " + String(e["id"]))
	for e in d.get("decorado", []):
		var n := PuntoNivel.new()
		n.clave = "decorado"
		n.prefijo = [e[0]]
		n.sufijo = e.slice(3)
		_en(_duena(e[1], e[2]), "Decorado", n, _pie(e[1], e[2]), String(e[0]))
	for e in d.get("dialogos", []):
		var z: Array = e["zona"]
		var n := ZonaNivel.new()
		n.clave = "dialogos"
		n.forma = "dict_xywh"
		n.campo = "zona"
		n.campos = e.duplicate(true)
		n.campos.erase("zona")
		n.tamano = Vector2i(int(z[2]), int(z[3]))
		_en(_duena(z[0] + z[2] * 0.5, z[1] + z[3]), "Dialogos", n, Vector2(z[0], z[1]) * T, String(e["titulo"]))
	for clave in ["muros_falsos", "zonas_secretas"]:
		for e in d.get(clave, []):
			var n := SecretoSala.new()
			n.clave = clave
			var o := _origen_secreto(e)
			n.datos = SecretoSala.mueve(e, -o)
			var c: Vector2 = o
			for kk in ["muro", "barrera", "paso", "sala"]:
				if e.has(kk):
					c = Vector2((e[kk][0] + e[kk][2]) * 0.5, e[kk][3])
					break
			_en(_duena(c.x, c.y), "Secretos", n, o * T, String(e["id"]))
	# solidos y repisas: los que caen en el interior o el borde de una sala ya estan en sus Muros y Plataformas
	for clave in ["solidos", "repisas"]:
		for e in d.get(clave, []):
			var q := Rect2i(int(e[0]), int(e[1]), int(e[2]) - int(e[0]), (int(e[3]) if clave == "solidos" else int(e[1]) + 1) - int(e[1]))
			var dentro := false
			for k in rects:
				if (rects[k] as Rect2i).grow(1).encloses(q):
					dentro = true
			if not dentro:
				var n := ZonaNivel.new()
				n.clave = clave
				n.forma = "rect" if clave == "solidos" else "repisa"
				n.tamano = q.size
				_nivel_pendiente.append([n, Vector2(q.position) * T, clave])


func _origen_secreto(e: Dictionary) -> Vector2:
	## la esquina de arriba a la izquierda de todo lo del secreto
	var xs: Array = []
	var ys: Array = []
	for k in SecretoSala.RECTS:
		if e.has(k):
			xs.append(float(e[k][0]))
			ys.append(float(e[k][1]))
	if e.has("objeto"):
		xs.append(float(e["objeto"][0]))
		ys.append(float(e["objeto"][1]))
	for a in e.get("repisas", []):
		xs.append(float(a[0]))
		ys.append(float(a[1]))
	return Vector2(xs.min(), ys.min())


func _enemigo(tipo: String, oleada: int, e: Array) -> void:
	var n := EnemigoSala.new()
	n.tipo = tipo
	n.oleada = oleada
	_en(_duena(e[0], e[1]), "Enemigos", n, _pie(e[0], e[1]), tipo + ("" if oleada < 0 else " oleada %d" % (oleada + 1)))


func _en(k: String, grupo: String, n: Node2D, global: Vector2, nombre: String) -> void:
	orden += 1
	n.set_meta("orden", orden)
	n.position = _local(k, global)
	n.set_meta("_edit_group_", true)
	var g: Node = salas[k].get_node(grupo)
	n.name = _libre(g, nombre)
	_pon(g, n, salas[k])


func _libre(g: Node, nombre: String) -> String:
	var b := nombre.validate_node_name()
	var n := b
	var i := 2
	while g.has_node(n):
		n = "%s %d" % [b, i]
		i += 1
	return n


# ------------------------------------------------------------------------------------------------ nivel
var _nivel_pendiente: Array = []


func _nivel(nivel: NivelEscena) -> void:
	var grupos := {}
	for g in ["Pasos", "Cerrados", "Cierres", "Combate", "Inicio", "Arena", "Solidos", "Repisas"]:
		var n := _grupo(g)
		_pon(nivel, n, nivel)
		grupos[g] = n
	for p in d["pasos"]:
		_zona(grupos["Pasos"], "pasos", p, "paso")
	for k in d.get("cerrados", {}):
		var z := _zona(grupos["Cerrados"], "cerrados", d["cerrados"][k], k)
		z.nombre = k
	for c in d.get("cierres", []):
		var n := ZonaNivel.new()
		n.clave = "cierres"
		n.forma = "columna"
		n.prefijo = [c[0]]
		n.tamano = Vector2i(1, int(c[3]) - int(c[2]))
		_pon_n(grupos["Cierres"], n, Vector2(c[1], c[2]) * T, "cierre " + String(c[0]))
	for c in d.get("puertas_combate", []):
		var n := ZonaNivel.new()
		n.clave = "puertas_combate"
		n.forma = "columna"
		n.tamano = Vector2i(1, int(c[2]) - int(c[1]))
		_pon_n(grupos["Combate"], n, Vector2(c[0], c[1]) * T, "puerta de combate %d" % int(c[0]))
	if d.has("emboscada"):
		var e: Dictionary = d["emboscada"]
		var z := _zona(grupos["Combate"], "emboscada", e["zona"], "emboscada")
		z.forma = "dict_rect"
		z.unico = true
		z.campo = "zona"
		z.campos = e.duplicate(true)
		z.campos.erase("zona")
	for x in d.get("cerradas_al_empezar", []):
		_x(grupos["Combate"], "cerradas_al_empezar", x, 106 if x > 300 else 106, false, "cerrada al empezar")
	for k in ["cielo_abierto", "grieta", "solido_fuente"]:
		if d.has(k):
			_zona(grupos["Arena"], k, d[k], k).unico = true
	for e in d.get("repisas_patio", []):
		var n := ZonaNivel.new()
		n.clave = "repisas_patio"
		n.forma = "repisa"
		n.tamano = Vector2i(int(e[2]) - int(e[0]), 1)
		_pon_n(grupos["Arena"], n, Vector2(e[0], e[1]) * T, "repisa del patio")
	for k in ["inicio", "inicio_en_arena"]:
		if d.has(k):
			var n := PuntoNivel.new()
			n.clave = k
			n.unico = true
			_pon_n(grupos["Inicio"], n, _pie(d[k][0], d[k][1]), k)
	if d.has("devium"):
		var n := PuntoNivel.new()
		n.clave = "devium"
		n.unico = true
		_pon_n(grupos["Arena"], n, _pie(d["devium"][0], d["devium"][1]), "devium")
	for k in ["puerta_arena", "disparo_arena", "disparo_salon"]:
		if d.has(k):
			_x(grupos["Arena"] if k != "disparo_salon" else grupos["Combate"], k, d[k], 76 if k == "disparo_salon" else 106, true, k)
	for e in _nivel_pendiente:
		_pon_n(grupos["Solidos" if e[2] == "solidos" else "Repisas"], e[0], e[1], e[2])


func _zona(g: Node, clave: String, r: Array, nombre: String) -> ZonaNivel:
	var n := ZonaNivel.new()
	n.clave = clave
	n.tamano = Vector2i(int(r[2]) - int(r[0]), int(r[3]) - int(r[1]))
	_pon_n(g, n, Vector2(r[0], r[1]) * T, nombre)
	return n


func _x(g: Node, clave: String, x: float, y_vista: float, unico: bool, nombre: String) -> void:
	var n := PuntoNivel.new()
	n.clave = clave
	n.forma = "x"
	n.unico = unico
	_pon_n(g, n, _pie(x, y_vista), nombre)


func _pon_n(g: Node, n: Node2D, pos: Vector2, nombre: String) -> void:
	orden += 1
	n.set_meta("orden", orden)
	n.position = pos
	n.set_meta("_edit_group_", true)
	n.name = _libre(g, nombre)
	_pon(g, n, g.owner if g.owner else g)


func _grupo(nombre: String) -> Node2D:
	var g := Node2D.new()
	g.name = nombre
	g.set_meta("_edit_lock_", true)
	return g


func _pon(padre: Node, n: Node, raiz: Node) -> void:
	padre.add_child(n)
	n.owner = raiz
