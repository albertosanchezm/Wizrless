class_name Room
extends Node2D
## Sala lateral montada desde un mapa de texto: '#' piedra (mundo), '=' repisa de madera atravesable desde abajo,
## '.' vacio. La piedra con aire encima usa los tiles de coronacion. Fondo en dos capas de paralaje (muro lejano
## y arqueria) que se mueven con la camara.

const KIT := "res://assets/environment/claustro_px/"
const TILE := 64

var map: PackedStringArray
var cols := 0
var rows := 0
var tiles: TileMapLayer
var _layers: Array = []   # [Sprite2D, factor]
var _meta: Dictionary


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
	tiles = TileMapLayer.new()
	tiles.tile_set = ts
	add_child(tiles)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for y in rows:
		for x in cols:
			var c := map[y][x]
			if c == "#":
				var top := y > 0 and map[y - 1][x] != "#"
				var t := 4 + rng.randi() % 2 if top else rng.randi() % 4
				tiles.set_cell(Vector2i(x, y), 0, Vector2i(t, 0))
			elif c == "=":
				var bracket := (x % 3 == 1) and (x > 0 and map[y][x - 1] == "=") and (x < cols - 1 and map[y][x + 1] == "=")
				tiles.set_cell(Vector2i(x, y), 0, Vector2i(7 if bracket else 6, 0))


func _build_background() -> void:
	var back := ColorRect.new()
	back.color = Color(0.03, 0.035, 0.05)
	back.size = size_px() + Vector2(4000, 4000)
	back.position = Vector2(-2000, -2000)
	back.z_index = -30
	add_child(back)
	for spec in [["far", 0.35, Color(0.42, 0.42, 0.5), -25], ["mid", 0.62, Color(0.62, 0.62, 0.7), -20]]:
		var s := Sprite2D.new()
		s.texture = load(KIT + String(_meta[spec[0]]["file"]))
		s.centered = false
		s.modulate = spec[2]
		s.z_index = spec[3]
		add_child(s)
		_layers.append([s, float(spec[1])])
	# niebla baja entre el fondo y la sala
	var fog := Sprite2D.new()
	var g := Gradient.new()
	g.set_color(0, Color(0.1, 0.12, 0.18, 0.0))
	g.set_color(1, Color(0.1, 0.12, 0.18, 0.55))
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


func update_parallax(cam_center: Vector2, view: Vector2) -> void:
	## capa con factor f: se desplaza f veces lo que la camara (f < 1: mas lejos). Anclada para que cubra la
	## vista en todo el recorrido de la camara dentro de la sala.
	var lo := view * 0.5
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
