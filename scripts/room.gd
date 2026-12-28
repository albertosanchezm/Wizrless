class_name Room
extends Node2D
## Sala lateral montada desde un mapa de texto: '#' piedra (mundo), '=' repisa de madera atravesable desde abajo,
## '.' vacio. La piedra con aire encima usa los tiles de coronacion. Fondo en dos capas de paralaje (muro lejano
## y arqueria) que se mueven con la camara.

const KIT := "res://assets/environment/claustro_px/"
const MUROS := "res://assets/environment/castillo_px/"   # tools/artgen/pixel/muros.py
const PANO := 8              # casillas de lado del paño de piedra (casa consigo mismo)
const Fondos := preload("res://scripts/escuela_fondos.gd")
const SUELO_VISTO := 3.0     # tiles de suelo que ensena la camara bajo cada sala (deja sitio a la barra del jefe)
const TILE := 64

var map: PackedStringArray
var cols := 0
var rows := 0
var tiles: TileMapLayer
var cantos: TileMapLayer     # coronaciones, dinteles y esquinas: sin colision, encima de la piedra
var trabas: Array[TileMapLayer] = []     # piedras que entran en la fabrica de al lado (ver _traba)
var _hondo: Sprite2D         # sombra que crece hacia dentro de la roca (solo en niveles)
var _hondo_img: Image
var materiales: Array = []   # [[Rect2i, material]]: 0 sillar, 1 mamposteria, 2 ladrillo
var _mat := PackedByteArray()
## plataformas pisables del kit (tools/artgen/pixel/plataformas.py): tipo por sala y por repisa; sin datos, las de siempre
const PLATAFORMAS := "res://assets/environment/plataformas/plataformas.png"
var plataformas := {}        # {"tipos": [...], "por_defecto": tipo, "salas": [[Rect2i, tipo]], "repisas": {Vector2i: tipo}}
var fondos_dir := ""         # carpeta de fondos por estancia; "" = los dos planos antiguos
var fondos: Node2D
var salas: Dictionary = {}   # nombre -> Rect2i (niveles)
var exterior := Rect2i()
var _layers: Array = []   # [Sprite2D, factor]
var _meta: Dictionary
var _torches: Array = []  # Sprite2D con 3 fotogramas de llama
var _halos: Array = []
var _t := 0.0
var no_props: Array = []     # Rect2i en tiles donde no se cuelgan antorchas (p. ej. el patio a cielo abierto)
var repeat_bg := false       # fondo repetido en horizontal y apoyado en el suelo de la sala actual (niveles)
var _region := Rect2()       # sala actual en unidades de mundo (la sigue el paralaje, suavizada)


func setup(lines: Array) -> void:
	map = PackedStringArray(lines)
	rows = map.size()
	cols = map[0].length()


func size_px() -> Vector2:
	return Vector2(cols * TILE, rows * TILE)


func _ready() -> void:
	_meta = JSON.parse_string(FileAccess.get_file_as_string(KIT + "side_kit.json"))
	_build_background()
	_build_tiles()
	_build_props()


func _build_tiles() -> void:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)     # mundo
	ts.set_physics_layer_collision_mask(0, 0)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(1, 2)     # atravesable
	ts.set_physics_layer_collision_mask(1, 0)
	var src := TileSetAtlasSource.new()
	src.texture = load(KIT + "tiles.png")
	src.texture_region_size = Vector2i(TILE, TILE)
	ts.add_source(src, 0)  # antes de crear los tiles: si no, no conocen las capas de fisica
	var h := TILE / 2.0
	for i in 8:
		src.create_tile(Vector2i(i, 0))
		var td := src.get_tile_data(Vector2i(i, 0), 0)
		if i < 6:
			td.add_collision_polygon(0)
			td.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
		else:
			# repisa: solo la tabla de arriba, y solo frena desde arriba
			td.add_collision_polygon(1)
			td.set_collision_polygon_points(1, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, -h + 16), Vector2(-h, -h + 16)]))
			td.set_collision_polygon_one_way(1, 0, true)
	# la piedra: tres paños (sillar, mamposteria, ladrillo) de 8x8 casillas; cada casilla coge su trozo
	var muro := TileSetAtlasSource.new()
	muro.texture = load(MUROS + "muros.png")
	muro.texture_region_size = Vector2i(TILE, TILE)
	ts.add_source(muro, 1)
	for y in PANO:
		for x in PANO * 3:
			muro.create_tile(Vector2i(x, y))
			var td := muro.get_tile_data(Vector2i(x, y), 0)
			td.add_collision_polygon(0)
			td.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
	# esquina: solo la colision. La piedra de esquina, con el canto gastado, la dibuja entera la capa de cantos
	var hueca := TileSetAtlasSource.new()
	hueca.texture = ImageTexture.create_from_image(Image.create_empty(TILE, TILE, false, Image.FORMAT_RGBA8))
	hueca.texture_region_size = Vector2i(TILE, TILE)
	ts.add_source(hueca, 3)
	hueca.create_tile(Vector2i.ZERO)
	var te := hueca.get_tile_data(Vector2i.ZERO, 0)
	te.add_collision_polygon(0)
	te.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
	if not plataformas.is_empty():
		var pl := TileSetAtlasSource.new()
		pl.texture = load(PLATAFORMAS)
		pl.texture_region_size = Vector2i(TILE, TILE)
		ts.add_source(pl, 2)
		for ty in plataformas["tipos"].size():
			for tx in 5:
				pl.create_tile(Vector2i(tx, ty))
				var td := pl.get_tile_data(Vector2i(tx, ty), 0)
				td.add_collision_polygon(1)
				td.set_collision_polygon_points(1, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, -h + 16), Vector2(-h, -h + 16)]))
				td.set_collision_polygon_one_way(1, 0, true)
	tiles = TileMapLayer.new()
	tiles.tile_set = ts
	tiles.rendering_quadrant_size = 6     # cada cuadrante se pinta aparte: menos de 16 luces por elemento (ver TROZO)
	add_child(tiles)
	var tc := TileSet.new()
	tc.tile_size = Vector2i(TILE, TILE)
	var canto := TileSetAtlasSource.new()
	canto.texture = load(MUROS + "cantos.png")
	canto.texture_region_size = Vector2i(TILE, TILE)
	tc.add_source(canto, 0)
	for y in 12:
		for x in range(1, 16):
			canto.create_tile(Vector2i(x, y))
	for eje in 2:      # trabas: 0, de los lados; 1, de arriba y de abajo
		var tt := TileSet.new()
		tt.tile_size = Vector2i(TILE, TILE)
		var ta := TileSetAtlasSource.new()
		ta.texture = load(MUROS + "trabas.png")
		ta.texture_region_size = Vector2i(TILE, TILE)
		tt.add_source(ta, 0)
		for y in PANO * 2:
			for x in PANO * 4:
				ta.create_tile(Vector2i(x, y))
		var capa := TileMapLayer.new()
		capa.tile_set = tt
		capa.rendering_quadrant_size = 6
		add_child(capa)
		trabas.append(capa)
	cantos = TileMapLayer.new()
	cantos.tile_set = tc
	cantos.rendering_quadrant_size = 6
	add_child(cantos)
	_mat.resize(cols * rows)
	for m in materiales:
		var r: Rect2i = m[0].grow(3).intersection(Rect2i(0, 0, cols, rows))
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				_mat[y * cols + x] = m[1]
	# niveles: la roca se oscurece hacia dentro, para que las salas se lean
	if repeat_bg:
		_hondo_img = Image.create_empty(cols, rows, false, Image.FORMAT_RGBA8)
		_hondo = Sprite2D.new()
		_hondo.centered = false
		_hondo.scale = Vector2(TILE, TILE)
		_hondo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		add_child(_hondo)
	_paint(Rect2i(0, 0, cols, rows))


func _paint(area: Rect2i) -> void:
	## pone los tiles de esa parte del mapa (toda al empezar; el entorno de un muro falso al caer)
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			var c := map[y][x]
			if c == "#":
				var m := int(_mat[y * cols + x])
				tiles.set_cell(Vector2i(x, y), 1, Vector2i(x % PANO + m * PANO, y % PANO))
				var mask := (1 if _open(x, y - 1) else 0) | (2 if _open(x, y + 1) else 0) \
						| (4 if _open(x - 1, y) else 0) | (8 if _open(x + 1, y) else 0)
				if mask & 3 and mask & 12:
					tiles.set_cell(Vector2i(x, y), 3, Vector2i.ZERO)
				else:
					_traba(x, y, m)
				if mask:
					# los suelos alternan losas sin orden visible; las esquinas, sillar largo y corto
					var v := (x * 7 + y * 3 + (x / 3) * 5) % 4 if mask < 4 else (y % 2) + 2 * ((x + y / 2) % 2)
					cantos.set_cell(Vector2i(x, y), 0, Vector2i(mask, m * 4 + v))
			elif c == "=" and not plataformas.is_empty():
				var izq := x > 0 and map[y][x - 1] == "="
				var der := x < cols - 1 and map[y][x + 1] == "="
				var pieza := (4 if not der else 0) if not izq else (3 if not der else (2 if x % 4 == 2 else 1))
				tiles.set_cell(Vector2i(x, y), 2, Vector2i(pieza, _tipo_plataforma(x, y)))
			elif c == "=":
				var bracket := (x % 3 == 1) and (x > 0 and map[y][x - 1] == "=") and (x < cols - 1 and map[y][x + 1] == "=")
				tiles.set_cell(Vector2i(x, y), 0, Vector2i(7 if bracket else 6, 0))
	if _hondo:
		_shade(area)


static func plataformas_de(carpeta: String, rooms: Dictionary) -> Dictionary:
	## <carpeta>/plataformas.json: {"tipos": [...], "por_defecto": "tablon", "salas": {sala: tipo},
	## "repisas": {"x,y": tipo}} (una repisa por cualquiera de sus casillas)
	if not FileAccess.file_exists(carpeta + "plataformas.json"):
		return {}
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(carpeta + "plataformas.json"))
	var tipos: Array = d["tipos"]
	var out := {"tipos": tipos, "por_defecto": tipos.find(d.get("por_defecto", tipos[0])), "salas": [], "repisas": {}}
	for n in d.get("salas", {}):
		if rooms.has(n):
			out["salas"].append([rooms[n], tipos.find(d["salas"][n])])
	for k in d.get("repisas", {}):
		var xy: PackedStringArray = String(k).split(",")
		out["repisas"][Vector2i(int(xy[0]), int(xy[1]))] = tipos.find(d["repisas"][k])
	return out


func _tipo_plataforma(x: int, y: int) -> int:
	## la repisa entera (sus casillas seguidas) toma el tipo de cualquiera de ellas en "repisas"; si no, el de su sala
	var a := x
	while a > 0 and map[y][a - 1] == "=":
		a -= 1
	var b := x
	while b < cols - 1 and map[y][b + 1] == "=":
		b += 1
	for k in range(a, b + 1):
		if plataformas["repisas"].has(Vector2i(k, y)):
			return plataformas["repisas"][Vector2i(k, y)]
	for s in plataformas["salas"]:
		if (s[0] as Rect2i).has_point(Vector2i(x, y)):
			return s[1]
	return plataformas["por_defecto"]



func _traba(x: int, y: int, m: int) -> void:
	## donde se juntan dos piedras, los sillares (y si no, los ladrillos) que cruzan la junta entran enteros en la
	## otra: las dos fabricas quedan trabadas y no cortadas a plomo. trabas.png: por direccion y casilla del paño
	const RANGO := [2, 0, 1]
	for k in 4:        # la piedra que manda esta a la izquierda, a la derecha, arriba o abajo
		var c: Vector2i = Vector2i(x, y) + [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN][k]
		if c.x < 0 or c.y < 0 or c.x >= cols or c.y >= rows or map[c.y][c.x] != "#":
			continue
		var o := int(_mat[c.y * cols + c.x])
		if RANGO[o] > RANGO[m]:
			trabas[k / 2].set_cell(Vector2i(x, y), 0, Vector2i(x % PANO + k * PANO, y % PANO + (PANO if o == 2 else 0)))


func _borra(area: Rect2i) -> void:
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			for capa in [tiles, cantos] + trabas:
				capa.erase_cell(Vector2i(x, y))


func _open(x: int, y: int) -> bool:
	return x >= 0 and x < cols and y >= 0 and y < rows and map[y][x] != "#"


func _shade(area: Rect2i) -> void:
	## un pixel por casilla, suavizado: nada en la primera hilera junto al aire y casi negro a cuatro de distancia
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			var d := 5
			if map[y][x] != "#":
				d = 0
			else:
				for dy in range(-4, 5):
					for dx in range(-4, 5):
						if maxi(absi(dx), absi(dy)) < d and _open(x + dx, y + dy):
							d = maxi(absi(dx), absi(dy))
			_hondo_img.set_pixel(x, y, Color(0.055, 0.035, 0.05, [0.0, 0.0, 0.42, 0.7, 0.86, 0.93][d]))
	_hondo.texture = ImageTexture.create_from_image(_hondo_img)


func carve(rects: Array, ledges: Array) -> void:
	## abre huecos con el nivel en marcha (muros falsos): [x0, y0, x1, y1] en tiles y repisas [x0, y, x1]
	var area := Rect2i()
	for r in rects:
		for y in range(int(r[1]), int(r[3])):
			for x in range(int(r[0]), int(r[2])):
				set_block(x, y, false)
		var rr := Rect2i(int(r[0]), int(r[1]), int(r[2] - r[0]), int(r[3] - r[1]))
		area = rr if area.size == Vector2i.ZERO else area.merge(rr)
	for r in ledges:
		for x in range(int(r[0]), int(r[2])):
			var row := map[int(r[1])]
			map[int(r[1])] = row.substr(0, x) + "=" + row.substr(x + 1)
	area = area.grow(5).intersection(Rect2i(0, 0, cols, rows))
	_borra(area)
	_paint(area)


func _air(x: int, y: int) -> bool:
	return x >= 0 and x < cols and y >= 0 and y < rows and map[y][x] == "."


## Antorchas con halo de vela y estandartes rojos en el muro del fondo, sobre huecos de aire.
func _build_props() -> void:
	if not _meta.has("torch"):
		return
	var tex_t: Texture2D = load(KIT + String(_meta["torch"]["file"]))
	var tex_b: Texture2D = load(KIT + String(_meta["banner"]["file"]))
	var halo_tex := GradientTexture2D.new()
	var hg := Gradient.new()
	hg.set_color(0, Color8(255, 243, 214, 70))   # luz
	hg.set_color(1, Color8(238, 220, 176, 0))     # vela, a transparente
	halo_tex.gradient = hg
	halo_tex.fill = GradientTexture2D.FILL_RADIAL
	halo_tex.fill_from = Vector2(0.5, 0.5)
	halo_tex.fill_to = Vector2(1.0, 0.5)
	halo_tex.width = 64
	halo_tex.height = 64
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	if Llama.activas() and (FileAccess.file_exists(fondos_dir + "velas.json") or _velas_escena() != ""):
		_build_velas()
		_hang_banners(tex_b)
		return
	var n := 0
	for y in range(2, rows - 3):
		for x in range(1, cols - 1):
			# hueco de pared con tres tiles de aire debajo y suelo despues: a la altura de la cabeza o mas
			if not (_air(x, y) and _air(x, y + 1) and _air(x, y + 2) and map[y + 3][x] != "."):
				continue
			if not (_air(x - 1, y) and _air(x + 1, y)):
				continue
			if no_props.any(func(r: Rect2i): return r.has_point(Vector2i(x, y))):
				continue
			n += 1
			var pos := Vector2(x * TILE + TILE / 2.0, y * TILE + TILE / 2.0)
			if n % 7 == 3:
				var t := Sprite2D.new()
				t.texture = tex_t
				t.hframes = int(_meta["torch"]["frames"])
				t.position = pos
				t.z_index = -12
				add_child(t)
				_torches.append(t)
				var h := Sprite2D.new()
				h.texture = halo_tex
				h.material = add
				h.scale = Vector2(3.5, 3.5)
				h.position = pos + Vector2(0, -24)
				h.z_index = -11
				add_child(h)
				_halos.append(h)


	_hang_banners(tex_b)


## Velas de pared en los sitios declarados (<fondos>/velas.json, tools/artgen/velas_sitios.py): brazo de hierro
## solido (tools/artgen/pixel/velas.py) y la llama de particulas con su luz. Las enciende y apaga Level por salas.
const VELAS := "res://assets/props/velas/"
const LLAMA := preload("res://scenes/fx/llama.tscn")
var velas_nuevas := false     # las luces van con cada llama: main no pone las de antorcha
var _velas_pos: Array = []
var velas: Array = []         # las del grupo Velas de cada sala (NivelEscena._velas); si las hay, mandan ellas


func _velas_escena() -> String:
	## escena de velas anterior a las salas (scenes/velas_<nivel>.tscn): solo si el nivel no trae las suyas
	var p := "res://scenes/velas_%s.tscn" % fondos_dir.trim_suffix("/").get_file().trim_suffix("_hd")
	return p if ResourceLoader.exists(p) else ""


func _build_velas() -> void:
	velas_nuevas = true
	if not velas.is_empty():
		for v in velas:
			_pon_vela(v[3], v[1], v[2], v[0])
		return
	if _velas_escena() != "":
		var raiz: Node = load(_velas_escena()).instantiate()
		for sala in raiz.get_children():
			for v in sala.get_children():
				if v is Vela:
					_pon_vela(v.datos(), v.tipo, (sala.position + v.position) * 4.0, String(sala.name))
		raiz.free()
		return
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(fondos_dir + "velas.json"))
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(VELAS + "velas_kit.json"))["piezas"]
	var k: Dictionary = kit["pared"]
	var tex: Texture2D = load(VELAS + String(k["file"]))
	var mecha := Vector2(k["mechas"][0][0], k["mechas"][0][1])
	for v in d["pared"]:
		# [x, y, lado]: lado -1 / +1, la placa clavada en la roca de ese lado; 0, en la pared o el pilar del fondo
		var pos := Vector2(float(v[0]) * TILE, float(v[1]) * TILE)
		var lado := int(v[2]) if v.size() > 2 else 0
		var sp := Sprite2D.new()
		sp.texture = tex
		sp.centered = false
		sp.flip_h = lado > 0
		var w := float(tex.get_width())
		var x0 := pos.x - w * 0.5 - mecha.x
		if lado < 0:
			x0 = floorf(pos.x / TILE) * TILE
		elif lado > 0:
			x0 = (floorf(pos.x / TILE) + 1.0) * TILE - w
		var foot_y := pos.y - 24.0 - mecha.y
		sp.position = Vector2(x0, foot_y - tex.get_height())
		sp.z_index = -12
		add_child(sp)
		var mx := x0 + (w - (w * 0.5 + mecha.x) if lado > 0 else w * 0.5 + mecha.x)
		_vela_llama(Vector2(mx, foot_y + mecha.y), 1.0, 0.85, 2.2 * 256.0)
		_velas_pos.append(Vector2(mx, foot_y + mecha.y + 24.0))
	# candeleros de pie donde no hay pared: [x, y del suelo]
	var kp: Dictionary = kit["pie"]
	var tp: Texture2D = load(VELAS + String(kp["file"]))
	var mp := Vector2(kp["mechas"][0][0], kp["mechas"][0][1])
	for v in d.get("pie", []):
		var foot := Vector2(float(v[0]) * TILE, float(v[1]) * TILE)
		var sp := Sprite2D.new()
		sp.texture = tp
		sp.centered = false
		sp.position = foot - Vector2(tp.get_width() * 0.5, tp.get_height())
		sp.z_index = -9
		add_child(sp)
		_vela_llama(foot + mp, 1.0, 0.95, 3.0 * 256.0)     # mas alcance: suple a las que colgaban mas arriba
		_velas_pos.append(foot + mp + Vector2(0, 24.0))


func _pon_vela(d: Dictionary, tipo: String, foot: Vector2, sala: String) -> void:
	## la vela tal como se ve en el editor: sprite con su pie en foot y una llama por mecha
	var path := String(d["textura"])
	var p1 := path.trim_suffix(".png") + "_p1.png"
	if path.contains("/castillo/") and Ajustes.ornamentos_p1 and ResourceLoader.exists(p1) and _sala_p1(sala):
		path = p1
	var tex: Texture2D = load(path)
	var sp := Sprite2D.new()
	sp.texture = tex
	sp.centered = false
	sp.flip_h = d["flip"]
	sp.position = foot - Vector2(tex.get_width() * 0.5, tex.get_height())
	sp.z_index = int(d["z"])
	sp.add_to_group("velas_juego")
	add_child(sp)
	if tipo == "pared":          # hollin en la pared, sobre la llama
		var h := Sprite2D.new()
		h.texture = _hollin_tex()
		h.scale = Vector2(40.0, 96.0) / 32.0
		h.position = foot + d["mechas"][0] + Vector2(0, -60)
		h.z_index = int(d["z"]) - 1
		h.add_to_group("velas_juego")
		add_child(h)
	for m in d["mechas"]:
		_vela_llama(foot + m, float(d["llama"]), float(d["energia"]), float(d["radio"]))
		_velas_pos.append(foot + m + Vector2(0, 24.0))


var _hollin: GradientTexture2D


func _hollin_tex() -> GradientTexture2D:
	if _hollin == null:
		var g := Gradient.new()
		g.set_color(0, Color(0, 0, 0, 0.32))
		g.set_color(1, Color(0, 0, 0, 0))
		_hollin = GradientTexture2D.new()
		_hollin.gradient = g
		_hollin.fill = GradientTexture2D.FILL_RADIAL
		_hollin.fill_from = Vector2(0.5, 0.5)
		_hollin.fill_to = Vector2(1.0, 0.5)
		_hollin.width = 32
		_hollin.height = 32
	return _hollin


func _sala_p1(sala: String) -> bool:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(fondos_dir + "fondos.json"))["salas"]
	return meta.has(sala) and Room.Fondos._frontal(fondos_dir, sala, String(meta[sala]["archivo"])).ends_with("_p1")


func _vela_llama(at: Vector2, tamano: float, energia: float, radio: float) -> void:
	var l: Llama = LLAMA.instantiate()
	l.position = at
	l.tamano = tamano
	l.luz_energia = energia
	l.luz_radio = radio
	l.add_to_group("llamas")
	add_child(l)


## Estandartes colgados del dintel de la arqueria (capa media), en huecos alternos entre columnas: se mueven
## con su paralaje, asi que nunca tapan una columna ni una repisa de la sala.
func _hang_banners(tex_b: Texture2D) -> void:
	var mid: Dictionary = _meta.get("mid", {})
	if not mid.has("columns"):
		return
	var host: Sprite2D = null
	for l in _layers:
		if is_equal_approx(float(l[1]), 0.62):
			host = l[0]
	if host == null:
		return
	var cols_: Array = mid["columns"]
	for i in range(cols_.size() - 1):
		if i % 2 == 0:
			continue
		var gap_l: float = cols_[i][1]
		var gap_r: float = cols_[i + 1][0]
		for k in (range(0, 7) if repeat_bg else [0]):
			var b := Sprite2D.new()
			b.texture = tex_b
			b.centered = false
			b.position = Vector2((gap_l + gap_r - tex_b.get_width()) / 2.0 + k * host.texture.get_width(), float(mid["lintel"]))
			b.z_index = 1
			host.add_child(b)


func _process(delta: float) -> void:
	_t += delta
	for i in _torches.size():
		_torches[i].frame = int(_t * 8.0 + i * 1.7) % _torches[i].hframes
		var f := 1.0 + 0.08 * sin(_t * 11.0 + i * 2.3) + 0.05 * sin(_t * 17.0 + i)
		_halos[i].scale = Vector2(6, 6) * f
		_halos[i].modulate.a = 0.75 + 0.25 * sin(_t * 9.0 + i * 1.3)


func _frontales_al_aire() -> void:
	## el fondo frontal (P1) de una sala a cielo abierto va delante del panorama lejano, como iba su foto: el panorama
	## (z -19) se queda detras del muro de frente en vez de taparlo
	if exterior.size == Vector2i.ZERO:
		return
	for p in fondos._planos:
		var spr: Sprite2D = p[0]
		var r: Rect2 = p[1]
		var sala := Rect2i(Vector2i(r.position / Fondos.T), Vector2i(r.size / Fondos.T))
		if spr.z_index == -25 and exterior.intersects(sala):
			spr.z_index = -18


## Godot pinta como mucho 16 luces 2D por elemento (MAX_LIGHTS_PER_ITEM del renderizador, fijo): un fondo de sala
## entero recibia la luz de 20-35 velas y el motor descartaba las que pasaban del limite, distintas segun cuales
## estuvieran encendidas (la luz de una pared cambiaba al acercarse a otra sala). Cada fondo se pinta en trozos de
## TROZO unidades de mundo, en un nodo hermano con su misma posicion, escala, tono y capa; el sprite original
## queda oculto (escuela_fondos.gd le sigue moviendo la region con el parallax) y los trozos copian su region
## cuando cambia.
const TROZO := 384.0            # lado de cada trozo en unidades de mundo (6 casillas)
var _trozos: Array = []          # [sprite original, nodo de los trozos, [[trozo, desplazamiento, tamano], ...], region]


func _trocea_fondos() -> void:
	if OS.get_environment("TROZOS") == "no" or OS.get_environment("LUZ") == "antes":   # comparar: fondos enteros
		return
	var grandes: Array = fondos._planos.map(func(p): return p[0])
	for c in fondos.get_children():
		if c is Sprite2D and c.texture and c.texture.resource_path.ends_with("liso.webp"):
			grandes.append(c)      # la pared lisa de todo el nivel, detras de los fondos
	if _hondo and _hondo.texture:
		grandes.append(_hondo)     # la sombra de la roca, de todo el nivel
	for s: Sprite2D in grandes:
		var tam: Vector2 = s.region_rect.size if s.region_enabled else s.texture.get_size()
		var tr := Vector2.ONE * TROZO / s.scale.x
		if tam.x <= tr.x and tam.y <= tr.y:
			continue
		var caja := Node2D.new()
		caja.position = s.position
		caja.scale = s.scale
		caja.z_index = s.z_index
		caja.modulate = s.modulate
		caja.light_mask = s.light_mask
		s.get_parent().add_child(caja)
		s.get_parent().move_child(caja, s.get_index())
		var lista: Array = []
		var y := 0.0
		while y < tam.y:
			var x := 0.0
			while x < tam.x:
				var t := Sprite2D.new()
				t.texture = s.texture
				t.texture_repeat = s.texture_repeat
				t.texture_filter = s.texture_filter
				t.material = s.material
				t.light_mask = s.light_mask
				t.centered = false
				t.region_enabled = true
				t.position = Vector2(x, y)
				caja.add_child(t)
				lista.append([t, Vector2(x, y), Vector2(minf(tr.x, tam.x - x), minf(tr.y, tam.y - y))])
				x += tr.x
			y += tr.y
		s.visible = false
		_trozos.append([s, caja, lista, Rect2()])
	_sigue_trozos()


func _sigue_trozos() -> void:
	for e in _trozos:
		var s: Sprite2D = e[0]
		var reg: Rect2 = s.region_rect if s.region_enabled else Rect2(Vector2.ZERO, s.texture.get_size())
		var tex_cambia: bool = e[2][0][0].texture != s.texture      # la sombra de la roca se rehace al caer un muro falso
		if reg == e[3] and not tex_cambia:
			continue
		e[3] = reg
		e[1].z_index = s.z_index
		for t in e[2]:
			t[0].region_rect = Rect2(reg.position + t[1], t[2])
			t[0].texture = s.texture


func _build_background() -> void:
	var back := ColorRect.new()
	back.color = Color8(14, 11, 15)  # paleta Castillo: vacio
	back.size = size_px() + Vector2(4000, 4000)
	back.position = Vector2(-2000, -2000)
	back.z_index = -30
	add_child(back)
	if fondos_dir != "":
		fondos = Fondos.new()
		fondos.exterior = exterior
		add_child(fondos)
		fondos.build(fondos_dir, salas, size_px())
		_frontales_al_aire()
		_trocea_fondos()
		return
	for spec in [["far", 0.35, Color(0.5, 0.46, 0.44), -25], ["mid", 0.62, Color(0.74, 0.7, 0.66), -20]]:
		var s := Sprite2D.new()
		s.texture = load(KIT + String(_meta[spec[0]]["file"]))
		s.centered = false
		s.modulate = spec[2]
		s.z_index = spec[3]
		if repeat_bg:
			# repetida en horizontal: el nivel es mucho mas ancho que la imagen
			s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
			s.region_enabled = true
			s.region_rect = Rect2(0, 0, s.texture.get_width() * 7, s.texture.get_height())
		add_child(s)
		_layers.append([s, float(spec[1])])
	# niebla baja entre el fondo y la sala
	var fog := Sprite2D.new()
	var g := Gradient.new()
	g.set_color(0, Color8(26, 20, 24, 0))
	g.set_color(1, Color8(26, 20, 24, 140))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0, 0)
	gt.fill_to = Vector2(0, 1)
	gt.width = 8
	gt.height = 256
	fog.texture = gt
	fog.centered = false
	fog.scale = Vector2(size_px().x / 8.0, size_px().y / 256.0)
	fog.z_index = -15
	add_child(fog)


func update_parallax(cam_center: Vector2, view: Vector2, region := Rect2(), delta := 0.0) -> void:
	## capa con factor f: se desplaza f veces lo que la camara (f < 1: mas lejos). Anclada para que cubra la
	## vista en todo el recorrido de la camara dentro de la sala.
	if fondos:
		fondos.update(cam_center, region, delta)
		_sigue_trozos()
		return
	var lo := view * 0.5
	if repeat_bg and region.size != Vector2.ZERO:
		# nivel: cada sala (region) ancla el fondo; en x empieza en su borde izquierdo (una imagen antes, para
		# cubrir el cambio de sala) y en y apoya la capa en su suelo. Al cambiar de sala se desliza suavemente.
		if _region.size == Vector2.ZERO or delta <= 0.0:
			_region = region
		else:
			var k := 1.0 - exp(-delta * 3.0)
			_region = Rect2(_region.position.lerp(region.position, k), _region.size.lerp(region.size, k))
		var rb := _region.end.y
		for l in _layers:
			var s: Sprite2D = l[0]
			var f: float = l[1]
			var h := s.texture.get_height()
			s.position.x = _region.position.x + (cam_center.x - _region.position.x) * (1.0 - f) + lo.x * f - lo.x \
					- s.texture.get_width()
			s.position.y = cam_center.y * (1.0 - f) + rb - h - (rb - lo.y) * (1.0 - f)
		return
	for l in _layers:
		var s: Sprite2D = l[0]
		var f: float = l[1]
		var origin := lo * f - lo   # en cam = lo (esquina de la sala) la capa empieza en el borde de la vista
		s.position = cam_center * (1.0 - f) + origin


# ---------------------------------------------------------------- consultas
func cell_at(p: Vector2) -> String:
	var x := int(floor(p.x / TILE))
	var y := int(floor(p.y / TILE))
	if x < 0 or y < 0 or x >= cols or y >= rows:
		return "#"
	return map[y][x]


func set_block(x: int, y: int, solid: bool) -> void:
	## puertas de combate: la celda pasa a contar como piedra (proyectiles, pilares, consultas) sin dibujar tile;
	## la colision fisica la pone la propia puerta
	var r := map[y]
	map[y] = r.substr(0, x) + ("#" if solid else ".") + r.substr(x + 1)


func muro(area: Rect2i) -> void:
	## cierra con muro del nivel, dibujado y con sus cantos, un trozo de hueco (el dintel de las puertas); la
	## colision la ponen los propios tiles
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			set_block(x, y, true)
	var a := area.grow(5).intersection(Rect2i(0, 0, cols, rows))
	_borra(a)
	_paint(a)


func torch_positions() -> Array:
	if velas_nuevas:
		return _velas_pos
	return _torches.map(func(t): return t.position)


## repisas de un sentido que no son del mapa (mesas pisables del nivel), en px de mundo
var extra_ledges: Array[Rect2] = []


func one_way_at(p: Vector2) -> bool:
	## repisa atravesable bajo p: tile "=" del mapa o una repisa extra
	if cell_at(p) == "=" and not solid_at(p):
		return true
	return extra_ledges.any(func(r: Rect2): return r.has_point(p))


func solid_at(p: Vector2) -> bool:
	return cell_at(p) == "#"


func surface_below(p: Vector2, max_px := 900.0) -> Variant:
	## primer suelo (piedra o repisa) desde p hacia abajo: punto sobre su cara superior, o null
	var y := p.y
	if solid_at(p):
		# dentro de piedra: subir hasta salir (apuntar a la pared)
		var up := 0
		while solid_at(Vector2(p.x, y)) and up < 4:
			y = floor(y / TILE) * TILE - 1.0
			up += 1
		if solid_at(Vector2(p.x, y)):
			return null
		return Vector2(p.x, floor(y / TILE) * TILE + TILE)
	var start := int(floor(y / TILE))
	for ty in range(start, mini(rows, start + int(max_px / TILE) + 1)):
		var c := map[ty][int(floor(p.x / TILE))] if p.x >= 0 and p.x < cols * TILE else "#"
		if (c == "#" or c == "=") and ty * TILE >= y - 1.0:
			return Vector2(p.x, ty * TILE)
	return null
