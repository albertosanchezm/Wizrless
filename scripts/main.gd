extends Node2D
## Escena de prueba: sala isometrica 12x12 con Halbert (WASD / stick), 2 soldados y un brasero.
## Todo se monta por codigo para no depender de recursos serializados a mano.
## Demo grabable: `-- --demo` mueve a Halbert con una ruta fija y guarda capturas/captura.png.

const ROOM := 12
const PPU := 115.0             # px por unidad del mundo (igual que los sprites)
const SPEED_UNITS := 2.2       # unidades/s en el mundo
const CHARS := "res://assets/characters/"
const ENV := "res://assets/environment/claustro/"
const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]  # sector 0 = este, sentido horario en pantalla

var floor_layer: TileMapLayer
var world: Node2D
var halbert: AnimatedSprite2D
var soldiers: Array = []
var demo := false
var demo_t := 0.0
var frame := 0
var casting := false
var facing := "se"

# ruta de la demo: (segundos, direccion en el mundo [x, y] con y hacia el fondo = arriba en pantalla)
var demo_path := [
	[1.0, Vector2.ZERO], [1.6, Vector2(1, 1)], [1.4, Vector2(1, 0)], [1.4, Vector2(1, -1)],
	[1.4, Vector2(0, -1)], [1.4, Vector2(-1, -1)], [1.6, Vector2(-1, 0)], [1.4, Vector2(-1, 1)],
	[1.4, Vector2(0, 1)], [0.6, Vector2.ZERO], [1.2, Vector2(-1, 0)], [1.5, Vector2.ZERO],
]


func _ready() -> void:
	demo = "--demo" in OS.get_cmdline_user_args()
	var props: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "iso_props.json"))
	_build_floor()
	world = Node2D.new()
	world.y_sort_enabled = true
	add_child(world)
	_build_walls(props)
	_add_prop(props, "brasero", _cell(2, 2) + Vector2(0, 0))
	_add_prop(props, "brasero", _cell(9, 2))
	halbert = _make_char("halbert", _cell(6, 7))
	var s1 := _make_char("soldier", _cell(3, 9))
	s1.play("idle_ne")
	var s2 := _make_char("soldier", _cell(8, 4))
	soldiers = [
		{"node": s1, "a": s1.position, "b": s1.position, "t": 0.0},
		{"node": s2, "a": _cell(8, 3), "b": _cell(8, 9), "t": 0.0},
	]
	halbert.animation_finished.connect(func(): casting = false)
	var cam := Camera2D.new()
	cam.zoom = Vector2(0.8, 0.8)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 6.0
	halbert.add_child(cam)
	cam.position = Vector2(0, -100)
	_add_mood()


func _cell(i: int, j: int) -> Vector2:
	return floor_layer.map_to_local(Vector2i(i, j))


func _build_floor() -> void:
	var ts := TileSet.new()
	ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	ts.tile_size = Vector2i(256, 128)
	var src := TileSetAtlasSource.new()
	src.texture = load(ENV + "floor_atlas.png")
	src.texture_region_size = Vector2i(256, 128)
	var n: int = src.texture.get_width() / 256
	for k in n:
		src.create_tile(Vector2i(k, 0))
	ts.add_source(src, 0)
	floor_layer = TileMapLayer.new()
	floor_layer.tile_set = ts
	add_child(floor_layer)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in ROOM:
		for j in ROOM:
			floor_layer.set_cell(Vector2i(i, j), 0, Vector2i(rng.randi() % n, 0))


func _build_walls(props: Dictionary) -> void:
	# muros bajos en los dos lados del fondo (-i y -j); el sprite se elige por la direccion del borde en pantalla
	for k in ROOM:
		_wall_on_edge(props, Vector2i(k, 0), Vector2i(0, -1))
		_wall_on_edge(props, Vector2i(0, k), Vector2i(-1, 0))


func _wall_on_edge(props: Dictionary, c: Vector2i, out: Vector2i) -> void:
	var mid := (floor_layer.map_to_local(c) + floor_layer.map_to_local(c + out)) * 0.5
	var along := Vector2i(out.y, out.x).abs()
	var d := floor_layer.map_to_local(c + along) - floor_layer.map_to_local(c)
	var wall := "wall_u" if d.x * d.y > 0 else "wall_v"
	_add_prop(props, wall, mid)


func _add_prop(props: Dictionary, name: String, pos: Vector2) -> Sprite2D:
	var p: Dictionary = props[name]
	var s := Sprite2D.new()
	var f: String = p["file"]
	s.texture = load(f if f.begins_with("res://") else ENV + f)
	s.centered = false
	s.offset = -Vector2(p["pivot"][0], p["pivot"][1])
	s.position = pos
	world.add_child(s)
	return s


func _make_char(name: String, pos: Vector2) -> AnimatedSprite2D:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + name + "/" + name + "_sheets.json"))
	var a := AnimatedSprite2D.new()
	a.sprite_frames = load(CHARS + name + "/" + name + ".tres")
	a.offset = Vector2(meta["godot_offset"][0], meta["godot_offset"][1])
	a.position = pos
	a.play("idle_se")
	world.add_child(a)
	return a


func _add_mood() -> void:
	# penumbra general + luz calida en los braseros
	var cm := CanvasModulate.new()
	cm.color = Color(0.72, 0.72, 0.78)
	add_child(cm)
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 1))
	grad.set_color(1, Color(1, 1, 1, 0))
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 512
	tex.height = 512
	for c in [_cell(2, 2), _cell(9, 2)]:
		var l := PointLight2D.new()
		l.texture = tex
		l.color = Color(1.0, 0.62, 0.45)
		l.energy = 0.45
		l.texture_scale = 1.4
		l.position = c + Vector2(0, -40)
		add_child(l)


func _dir_name(world_v: Vector2) -> String:
	var ang := atan2(world_v.y, world_v.x)
	var k := int(round(ang / (PI / 4.0))) % 8
	if k < 0:
		k += 8
	return DIRS[k]


func _input_vector() -> Vector2:
	if demo:
		var acc := 0.0
		for step in demo_path:
			acc += step[0]
			if demo_t < acc:
				return (step[1] as Vector2).normalized()
		return Vector2.ZERO
	var v := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var stick := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if stick.length() > 0.25:
		v = stick
	return v.limit_length(1.0)


func _in_room(p: Vector2) -> bool:
	var c := floor_layer.local_to_map(p)
	return c.x >= 0 and c.y >= 0 and c.x < ROOM and c.y < ROOM


func _process(delta: float) -> void:
	demo_t += delta
	frame += 1
	var v := _input_vector()
	var want_cast := Input.is_physical_key_pressed(KEY_SPACE) or (demo and demo_t > 14.2 and demo_t < 14.3)
	if want_cast and not casting:
		casting = true
		halbert.play("cast_" + facing)
	if not casting:
		if v.length() > 0.1:
			facing = _dir_name(v)
			# mundo -> pantalla: el eje vertical se ve a la mitad (2:1)
			var step := Vector2(v.x, v.y * 0.5) * SPEED_UNITS * PPU * delta
			if _in_room(halbert.position + step):
				halbert.position += step
			elif _in_room(halbert.position + Vector2(step.x, 0)):
				halbert.position.x += step.x
			elif _in_room(halbert.position + Vector2(0, step.y)):
				halbert.position.y += step.y
			_play(halbert, "walk_" + facing)
		else:
			_play(halbert, "idle_" + facing)
	_patrol(delta)
	if demo and frame == 150:
		get_viewport().get_texture().get_image().save_png("res://art/capturas/captura.png")


func _patrol(delta: float) -> void:
	var s: Dictionary = soldiers[1]
	var n: AnimatedSprite2D = s["node"]
	var target: Vector2 = s["b"]
	var to := target - n.position
	if to.length() < 4.0:  # llegar a un extremo: invertir la ruta
		s["b"] = s["a"]
		s["a"] = target
		return
	var world_v := Vector2(to.x, to.y * 2.0).normalized()
	var step := Vector2(world_v.x, world_v.y * 0.5) * 1.4 * PPU * delta
	n.position += step if step.length() < to.length() else to
	_play(n, "walk_" + _dir_name(world_v))


func _play(a: AnimatedSprite2D, anim: String) -> void:
	if a.animation != anim:
		var f := a.frame
		a.play(anim)
		if anim.begins_with("walk") and a.animation.begins_with("walk"):
			a.frame = f
