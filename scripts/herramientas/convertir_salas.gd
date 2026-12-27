extends SceneTree
## Conversion de una vez: pasa salas del json (data/levels/escuela_fase1.json) a escenas (scenes/salas/<id>.tscn) y
## las anade a scenes/nivel_escuela.tscn. No sobrescribe una sala que ya tenga escena (son de Alberto).
##   Godot --headless --path . --script res://scripts/herramientas/convertir_salas.gd -- N1 [N2 ...]
## Copia el estado actual tal cual: interior de muros y repisas, muebles, puertas, velas (de scenes/velas_escuela.tscn,
## en su posicion exacta) y salidas (pasos y huecos cerrados del borde, con la sala de destino).

const JSON_NIVEL := "res://data/levels/escuela_fase1.json"
const SALAS := "res://scenes/salas/"
const TILESET := "res://assets/salas/salas_tileset.tres"
const T := 64.0


func _init() -> void:
	var ids := OS.get_cmdline_user_args()
	var d: Dictionary = Level.load_data(JSON_NIVEL)
	var map: Array = Level.build_map(d)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SALAS))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TILESET.get_base_dir()))
	var ts := _tileset()
	var velas: Node = load("res://scenes/velas_escuela.tscn").instantiate()
	var nivel: Node
	if ResourceLoader.exists(NivelEscena.ESCENA):
		nivel = load(NivelEscena.ESCENA).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	else:
		nivel = NivelEscena.new()
		nivel.name = "NivelEscuela"
	for id in ids:
		var clave := ""
		for k in d["salas"]:
			if String(k).get_slice(" ", 0) == id:
				clave = k
		if clave == "":
			push_error("no hay sala %s" % id)
			continue
		var ruta := SALAS + id + ".tscn"
		if ResourceLoader.exists(ruta):
			print("convertir_salas: %s ya tiene escena, no se toca" % id)
		else:
			var s := _sala(d, map, clave, ts, velas)
			var ps := PackedScene.new()
			ps.pack(s)
			ResourceSaver.save(ps, ruta)
			s.free()
			print("convertir_salas: %s -> %s" % [clave, ruta])
		if nivel.get_node_or_null(id) == null:
			var inst: Node = load(ruta).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
			inst.name = id
			nivel.add_child(inst)
			inst.owner = nivel
	var pn := PackedScene.new()
	pn.pack(nivel)
	ResourceSaver.save(pn, NivelEscena.ESCENA)
	velas.free()
	nivel.free()
	quit()


func _tileset() -> TileSet:
	if ResourceLoader.exists(TILESET):
		return load(TILESET)
	# solo para ver y pintar en el editor: piedra (fuente 0) y repisa (fuente 1); el juego pinta las suyas
	var ts := TileSet.new()
	ts.tile_size = Vector2i(64, 64)
	var piedra := TileSetAtlasSource.new()
	piedra.texture = load(Room.MUROS + "muros.png")
	piedra.texture_region_size = Vector2i(64, 64)
	ts.add_source(piedra, 0)
	piedra.create_tile(Vector2i(0, 0))
	var repisa := TileSetAtlasSource.new()
	repisa.texture = load(Room.KIT + "tiles.png")
	repisa.texture_region_size = Vector2i(64, 64)
	ts.add_source(repisa, 1)
	repisa.create_tile(Vector2i(6, 0))
	ResourceSaver.save(ts, TILESET)
	return load(TILESET)


func _sala(d: Dictionary, map: Array, clave: String, ts: TileSet, velas: Node) -> Sala:
	var r: Array = d["salas"][clave]
	var x0 := int(r[0])
	var y0 := int(r[1])
	var x1 := int(r[2])
	var y1 := int(r[3])
	var s := Sala.new()
	s.name = clave.get_slice(" ", 0)
	s.id = clave.get_slice(" ", 0)
	s.nombre = clave.substr(s.id.length() + 1)
	s.tamano = Vector2i(x1 - x0, y1 - y0)
	s.position = Vector2(x0, y0) * T
	s.tipo = "exterior" if clave == d.get("cielo", "") else "interior"
	s.planta = _planta(y1)
	# guia del fondo (solo editor)
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/environment/escuela_hd/fondos.json"))
	if meta["salas"].has(clave):
		var arch := String(meta["salas"][clave]["archivo"])
		for f in ["res://assets/environment/escuela_hd/%s_p1.webp" % arch, "res://assets/environment/escuela_hd/%s.webp" % arch]:
			if ResourceLoader.exists(f):
				var fondo := Sprite2D.new()
				fondo.name = "Fondo"
				fondo.texture = load(f)
				fondo.centered = false
				fondo.scale = Vector2(4, 4)
				fondo.z_index = -30
				fondo.modulate = Color(1, 1, 1, 0.85)
				fondo.editor_description = "Guia: el dibujo de la sala. El juego pinta el suyo; esto no se usa al jugar."
				_pon(s, fondo)
				break
	var muros := TileMapLayer.new()
	muros.name = "Muros"
	muros.tile_set = ts
	var plat := TileMapLayer.new()
	plat.name = "Plataformas"
	plat.tile_set = ts
	_pon(s, muros)
	_pon(s, plat)
	for y in range(y0, y1):
		for x in range(x0, x1):
			var c := String(map[y][x])
			if c == "#":
				muros.set_cell(Vector2i(x - x0, y - y0), 0, Vector2i(0, 0))
			elif c == "=":
				plat.set_cell(Vector2i(x - x0, y - y0), 1, Vector2i(6, 0))
	var dentro := func(px: float, py: float) -> bool:
		return px >= x0 and px <= x1 and py >= y0 and py <= y1
	var g_muebles := _grupo(s, "Muebles")
	for m in d.get("muebles", []):
		if float(m[1]) >= x0 and float(m[1]) < x1 and float(m[2]) >= y0 and float(m[2]) <= y1:
			var n := MuebleSala.new()
			n.name = String(m[0])
			n.pieza = String(m[0])
			var opts: Dictionary = m[3] if m.size() > 3 else {}
			n.volteado = bool(opts.get("flip", false))
			n.repisa = bool(opts.get("repisa", false))
			n.position = Vector2(float(m[1]) * T + T * 0.5, float(m[2]) * T) - s.position
			_pon(g_muebles, n, s)
	for g in ["Piezas", "Enemigos", "Altares", "Secretos", "Emboscada"]:
		_grupo(s, g)
	var g_puertas := _grupo(s, "Puertas")
	for p in d.get("puertas", []):
		if dentro.call(float(p["pos"][0]), float(p["pos"][1])):
			var n: Puerta = load("res://scenes/props/puerta.tscn").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
			n.name = String(p["id"])
			n.id = String(p["id"])
			n.abierta = bool(p.get("abierta", false))
			n.position = Vector2(float(p["pos"][0]), float(p["pos"][1])) * T - s.position
			_pon(g_puertas, n, s)
	# velas: copia exacta de las de scenes/velas_escuela.tscn (pixeles de juego, escala 4)
	var g_velas := _grupo(s, "Velas")
	g_velas.scale = Vector2(4, 4)
	g_velas.position = -s.position
	var vs := velas.get_node_or_null(clave)
	if vs:
		for v in vs.get_children():
			if v is Vela:
				var n: Node2D = load("res://scenes/fx/vela.tscn").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
				n.name = v.name
				n.position = vs.position + v.position
				for prop in ["tipo", "mirando", "tamano", "luz", "alcance", "intensidad"]:
					n.set(prop, v.get(prop))
				_pon(g_velas, n, s)
	var g_salidas := _grupo(s, "Salidas")
	var huecos: Array = []
	for p in d["pasos"]:
		huecos.append([p, "paso"])
	for k in d.get("cerrados", {}):
		huecos.append([d["cerrados"][k], "cerrado"])
	for h in huecos:
		var p: Array = h[0]
		var lado := ""
		if int(p[0]) == x1 and int(p[1]) < y1 and int(p[3]) > y0:
			lado = "derecha"
		elif int(p[2]) == x0 and int(p[1]) < y1 and int(p[3]) > y0:
			lado = "izquierda"
		elif int(p[3]) == y0 and int(p[0]) < x1 and int(p[2]) > x0:
			lado = "arriba"
		elif int(p[1]) == y1 and int(p[0]) < x1 and int(p[2]) > x0:
			lado = "abajo"
		if lado == "":
			continue
		var n := SalidaSala.new()
		n.name = "Salida " + lado
		n.lado = lado
		n.position = Vector2(float(p[0]) - x0, float(p[1]) - y0) * T
		n.tamano = Vector2i(int(p[2]) - int(p[0]), int(p[3]) - int(p[1]))
		n.clase = h[1]
		for q in d.get("puertas", []):
			if Rect2i(int(p[0]), int(p[1]), n.tamano.x + 1, n.tamano.y + 1).has_point(Vector2i(int(q["pos"][0]), int(q["pos"][1]) - 1)):
				n.clase = "puerta"
		n.destino = _destino(d, clave, p, lado)
		_pon(g_salidas, n, s)
	return s


func _destino(d: Dictionary, desde: String, p: Array, lado: String) -> String:
	## la sala que toca el otro extremo del hueco
	var otra := Rect2i(int(p[0]), int(p[1]), int(p[2]) - int(p[0]), int(p[3]) - int(p[1])).grow(1)
	for k in d["salas"]:
		if k == desde:
			continue
		var r: Array = d["salas"][k]
		var rr := Rect2i(int(r[0]), int(r[1]), int(r[2]) - int(r[0]), int(r[3]) - int(r[1]))
		if rr.intersects(otra):
			return k
	return ""


func _planta(suelo: int) -> int:
	## la planta por la altura del suelo: la de la entrada (suelo 28) es la 0; cada ~14 casillas, una
	return int(round((28 - suelo) / 14.0))


func _grupo(s: Node, nombre: String) -> Node2D:
	var g := Node2D.new()
	g.name = nombre
	_pon(s, g)
	return g


func _pon(padre: Node, n: Node, raiz: Node = null) -> void:
	padre.add_child(n)
	n.owner = raiz if raiz else padre
