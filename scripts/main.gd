extends Node2D
## Escena de prueba: sala isometrica 12x12 con Halbert (WASD / stick, Espacio = lanzar), 2 soldados y braseros.
## Todo se monta por codigo. Demo grabable: `-- --demo` sigue un guion fijo y guarda art/capturas/captura.png.
## Prueba de golpes (sin sistema de combate): un lanzamiento cerca de un soldado = hit; al tercero, death.

const ROOM := 12
const PPU := 115.0              # px por unidad del mundo (igual que los sprites)
const SPEED_UNITS := 3.0        # unidades/s (Halbert)
const PATROL_UNITS := 2.2       # unidades/s (soldado patrullando)
# velocidad a la que avanza el pie apoyado en el ciclo walk (medida en Blender, 8 fotogramas a 12 fps):
# speed_scale = velocidad / zancada, para que los pies no patinen sobre el suelo
const STRIDE := {"halbert": 3.16, "soldier": 3.33}
const CAM_ZOOM := 0.6
const HIT_RANGE_UNITS := 3.0    # alcance de la prueba de golpe
const WALL_MARGIN := 0.38       # distancia minima a los muros, en tiles
const CHARS := "res://assets/characters/"
const ENV := "res://assets/environment/claustro/"
const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const WALL_STRIP := 32           # ancho (px) de las tiras de muro para el Y-sort

var floor_layer: TileMapLayer
var world: Node2D
var halbert: AnimatedSprite2D
var soldiers: Array = []          # [{node, mode: "idle"/"patrol", a, b, hits, dead, facing}]
var front_walls: Array = []       # tiras de muro que se aclaran cuando Halbert pasa por detras
var obstacles: Array = []         # columnas (coordenadas de rejilla)
var demo := false
var demo_t := 0.0
var demo_i := 0
var demo_wait := 0.0
var frame := 0
var casting := false
var cast_hit_done := false
var facing := "se"
var shadow_tex: GradientTexture2D

# guion de la demo: ir a (u, v) en coordenadas de rejilla, esperar, lanzar mirando a un soldado
var demo_script := [
	["wait", 0.8], ["goto", Vector2(10.9, 6.0)], ["goto", Vector2(10.9, 10.9)], ["goto", Vector2(6.0, 10.9)],
	["goto", Vector2(4.7, 9.6)], ["wait", 0.3],
	["cast", 0], ["wait", 0.5], ["cast", 0], ["wait", 0.5], ["cast", 0], ["wait", 1.4],
	["goto", Vector2(6.5, 6.5)], ["wait", 1.0],
]


func _ready() -> void:
	demo = "--demo" in OS.get_cmdline_user_args()
	var props: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "iso_props.json"))
	shadow_tex = _make_shadow_tex()
	_build_floor(props)
	world = Node2D.new()
	world.y_sort_enabled = true
	add_child(world)
	_build_cloister()
	for c in [Vector2(1.5, 1.5), Vector2(10.5, 1.5)]:
		var b := _add_prop(props, "brasero", _grid_to_screen(c))
		_add_shadow(b, 62.0, Vector2(0, -6))
	halbert = _make_char("halbert", _grid_to_screen(Vector2(6.5, 6.0)), 70.0)
	halbert.animation_finished.connect(_on_halbert_anim_finished)
	halbert.frame_changed.connect(_on_halbert_frame)
	var s1 := _make_char("soldier", _grid_to_screen(Vector2(3.5, 9.5)), 78.0)
	var s2 := _make_char("soldier", _grid_to_screen(Vector2(9.5, 3.5)), 78.0)
	soldiers = [
		{"node": s1, "mode": "idle", "hits": 0, "dead": false, "facing": "ne"},
		{"node": s2, "mode": "patrol", "a": _grid_to_screen(Vector2(9.5, 3.0)),
			"b": _grid_to_screen(Vector2(9.5, 9.0)), "hits": 0, "dead": false, "facing": "se"},
	]
	for s in soldiers:
		var n: AnimatedSprite2D = s["node"]
		n.animation_finished.connect(_on_soldier_anim_finished.bind(s))
	s1.play("idle_ne")
	var cam := Camera2D.new()
	cam.zoom = Vector2(CAM_ZOOM, CAM_ZOOM)
	# no enseñar el vacio exterior mas alla de un margen alrededor de la sala
	var c0 := _grid_to_screen(Vector2(0, ROOM))
	var c1 := _grid_to_screen(Vector2(ROOM, 0))
	cam.limit_left = int(c0.x - 300)
	cam.limit_right = int(c1.x + 300)
	cam.limit_top = -520
	cam.limit_bottom = int(_grid_to_screen(Vector2(ROOM, ROOM)).y + 260)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 6.0
	halbert.add_child(cam)
	cam.position = Vector2(0, -90)
	_add_mood()


# ---------------------------------------------------------------- rejilla
func _grid_to_screen(g: Vector2) -> Vector2:
	# (u, v) en tiles; la casilla (0,0) ocupa u,v en [0,1) (TILE_LAYOUT_DIAMOND_DOWN, rombo 256x128)
	return Vector2(128.0 + (g.x - g.y) * 128.0, (g.x + g.y) * 64.0)


func _screen_to_grid(p: Vector2) -> Vector2:
	var dx := (p.x - 128.0) / 128.0
	var dy := p.y / 64.0
	return Vector2((dy + dx) * 0.5, (dy - dx) * 0.5)


func _in_room(p: Vector2) -> bool:
	var g := _screen_to_grid(p)
	if not (g.x > WALL_MARGIN and g.y > WALL_MARGIN and g.x < ROOM - WALL_MARGIN and g.y < ROOM - WALL_MARGIN):
		return false
	for o in obstacles:
		if (g - o).length() < 0.4:
			return false
	return true


# ---------------------------------------------------------------- construccion
func _build_floor(props: Dictionary) -> void:
	var fl: Dictionary = props["floor"]
	var period: int = int(fl["period"])
	var ts := TileSet.new()
	ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	ts.tile_size = Vector2i(256, 128)
	var src := TileSetAtlasSource.new()
	src.texture = load(ENV + fl["atlas"])
	src.texture_region_size = Vector2i(256, 128)
	for x in period:
		for y in period:
			src.create_tile(Vector2i(x, y))
	ts.add_source(src, 0)
	floor_layer = TileMapLayer.new()
	floor_layer.tile_set = ts
	floor_layer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST  # sin mezclar con el borde transparente del atlas
	add_child(floor_layer)
	for i in ROOM:
		for j in ROOM:
			floor_layer.set_cell(Vector2i(i, j), 0, Vector2i(i % period, j % period))


func _build_cloister() -> void:
	# cada lado de la sala es un render entero (muro + su sombra + oclusion); se corta en tiras verticales
	# con su propio punto de orden en la linea de la rejilla, asi el Y-sort funciona a lo largo de todo el muro
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "cloister.json"))
	for side in kit["sides"]:
		var d: Dictionary = kit["sides"][side]
		var tex: Texture2D = load(ENV + d["file"])
		var piv := Vector2(d["pivot"][0], d["pivot"][1])
		var a := _grid_to_screen(Vector2(d["start"][0], d["start"][1]))
		var b := _grid_to_screen(Vector2(d["end"][0], d["end"][1]))
		var top_left := a - piv
		var w := int(tex.get_width())
		var x := 0
		while x < w:
			var sw := mini(WALL_STRIP, w - x)
			var cx := top_left.x + x + sw * 0.5
			var t := clampf((cx - a.x) / (b.x - a.x), 0.0, 1.0)
			var line_y := lerpf(a.y, b.y, t)
			var s := Sprite2D.new()
			s.texture = tex
			s.centered = false
			s.region_enabled = true
			s.region_rect = Rect2(x, 0, sw, tex.get_height())
			s.position = Vector2(cx, line_y)
			s.offset = top_left + Vector2(x, 0) - s.position
			world.add_child(s)
			if d["front"]:
				front_walls.append(s)
			x += sw
	# columnas exentas del claustro
	var col: Dictionary = kit["column"]
	var ctex: Texture2D = load(ENV + col["file"])
	for g in [Vector2(4, 4), Vector2(8, 4), Vector2(4, 8), Vector2(8, 8)]:
		var c := Sprite2D.new()
		c.texture = ctex
		c.centered = false
		c.offset = -Vector2(col["pivot"][0], col["pivot"][1])
		c.position = _grid_to_screen(g)
		world.add_child(c)
		obstacles.append(g)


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


func _make_shadow_tex() -> GradientTexture2D:
	var grad := Gradient.new()
	grad.set_color(0, Color(0, 0, 0, 0.55))
	grad.set_color(1, Color(0, 0, 0, 0))
	grad.add_point(0.55, Color(0, 0, 0, 0.35))
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 128
	tex.height = 128
	return tex


func _add_shadow(parent: Node2D, width_px: float, off := Vector2.ZERO) -> void:
	# sombra de contacto: ovalo 2:1 bajo los pies, detras del sprite
	var s := Sprite2D.new()
	s.texture = shadow_tex
	s.scale = Vector2(width_px / 128.0, width_px * 0.5 / 128.0)
	s.position = off
	s.show_behind_parent = true
	parent.add_child(s)


func _make_char(name: String, pos: Vector2, shadow_w: float) -> AnimatedSprite2D:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + name + "/" + name + "_sheets.json"))
	var a := AnimatedSprite2D.new()
	a.sprite_frames = load(CHARS + name + "/" + name + ".tres")
	a.offset = Vector2(meta["godot_offset"][0], meta["godot_offset"][1])
	a.position = pos
	a.play("idle_se")
	world.add_child(a)
	a.set_meta("stride", STRIDE[name])  # la sombra ya viene horneada en el sprite (shadow catcher)
	return a


func _add_mood() -> void:
	var cm := CanvasModulate.new()
	cm.color = Color(0.74, 0.74, 0.8)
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
	for c in [Vector2(1.5, 1.5), Vector2(10.5, 1.5)]:
		var l := PointLight2D.new()
		l.texture = tex
		l.color = Color(1.0, 0.62, 0.45)
		l.energy = 0.4
		l.texture_scale = 1.6
		l.position = _grid_to_screen(c) + Vector2(0, -40)
		add_child(l)


# ---------------------------------------------------------------- logica
func _dir_name(world_v: Vector2) -> String:
	var k := int(round(atan2(world_v.y, world_v.x) / (PI / 4.0))) % 8
	if k < 0:
		k += 8
	return DIRS[k]


func _to_world(screen_v: Vector2) -> Vector2:
	return Vector2(screen_v.x, screen_v.y * 2.0)


func _input_vector(delta: float) -> Vector2:
	var v := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var stick := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if stick.length() > 0.25:
		v = stick
	return v.limit_length(1.0)


func _demo_step(delta: float) -> Dictionary:
	# devuelve {"move": Vector2 mundo, "cast": bool}
	var out := {"move": Vector2.ZERO, "cast": false}
	if demo_i >= demo_script.size():
		return out
	var st: Array = demo_script[demo_i]
	match st[0]:
		"wait":
			demo_wait += delta
			if demo_wait >= st[1]:
				demo_wait = 0.0
				demo_i += 1
		"goto":
			var to := _grid_to_screen(st[1]) - halbert.position
			if to.length() < 6.0:
				demo_i += 1
			else:
				out["move"] = _to_world(to).normalized()
		"cast":
			if not casting:
				var target: AnimatedSprite2D = soldiers[st[1]]["node"]
				facing = _dir_name(_to_world(target.position - halbert.position))
				out["cast"] = true
				demo_i += 1
	return out


func _process(delta: float) -> void:
	demo_t += delta
	frame += 1
	var v: Vector2
	var want_cast := false
	if demo:
		var d := _demo_step(delta)
		v = d["move"]
		want_cast = d["cast"]
	else:
		v = _input_vector(delta)
		want_cast = Input.is_physical_key_pressed(KEY_SPACE)
	if want_cast and not casting:
		casting = true
		cast_hit_done = false
		halbert.play("cast_" + facing)
	if not casting:
		if v.length() > 0.1:
			facing = _dir_name(v)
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
	_fade_front_walls(delta)
	if demo and frame == 440:
		get_viewport().get_texture().get_image().save_png("res://art/capturas/captura.png")


func _fade_front_walls(delta: float) -> void:
	# recorte estilo Diablo: las tiras del muro de primer plano cercanas a Halbert, si el esta detras
	# (su y es menor que la linea del muro), se vuelven casi transparentes con un borde suave
	for w in front_walls:
		var s: Sprite2D = w
		var dx := absf(s.position.x - halbert.position.x)
		# muro frontal bajo: solo tapa a Halbert si sus pies quedan a menos de su altura en pantalla
		var behind := halbert.position.y < s.position.y and s.position.y - halbert.position.y < 190.0
		var k := 0.0
		if behind:
			k = clampf(1.0 - (dx - 110.0) / 90.0, 0.0, 1.0)
		var target := lerpf(1.0, 0.22, k)
		s.modulate.a = move_toward(s.modulate.a, target, delta * 3.0)


func _on_halbert_frame() -> void:
	# el golpe del lanzamiento sale en el fotograma 3 de cast
	if not casting or cast_hit_done or not halbert.animation.begins_with("cast") or halbert.frame < 3:
		return
	cast_hit_done = true
	for s in soldiers:
		if s["dead"]:
			continue
		var n: AnimatedSprite2D = s["node"]
		if _to_world(n.position - halbert.position).length() <= HIT_RANGE_UNITS * PPU:
			s["hits"] += 1
			s["facing"] = _dir_name(_to_world(halbert.position - n.position))
			if s["hits"] >= 3:
				s["dead"] = true
				n.play("death_" + s["facing"])
			else:
				n.play("hit_" + s["facing"])


func _on_halbert_anim_finished() -> void:
	casting = false


func _on_soldier_anim_finished(s: Dictionary) -> void:
	var n: AnimatedSprite2D = s["node"]
	if s["dead"]:
		return  # se queda en el ultimo fotograma de death
	if n.animation.begins_with("hit"):
		n.play("idle_" + s["facing"])


func _patrol(delta: float) -> void:
	for s in soldiers:
		var n: AnimatedSprite2D = s["node"]
		if s["mode"] != "patrol" or s["dead"] or n.animation.begins_with("hit"):
			continue
		var target: Vector2 = s["b"]
		var to := target - n.position
		if to.length() < 4.0:
			s["b"] = s["a"]
			s["a"] = target
			continue
		var wv := _to_world(to).normalized()
		var step := Vector2(wv.x, wv.y * 0.5) * PATROL_UNITS * PPU * delta
		n.position += step if step.length() < to.length() else to
		s["facing"] = _dir_name(wv)
		_play(n, "walk_" + s["facing"])


func _play(a: AnimatedSprite2D, anim: String) -> void:
	# andar: la animacion va a la velocidad real de desplazamiento (pies sin patinar)
	if anim.begins_with("walk"):
		var v := SPEED_UNITS if a == halbert else PATROL_UNITS
		a.speed_scale = v / float(a.get_meta("stride", v))
	else:
		a.speed_scale = 1.0
	if a.animation != anim:
		var f := a.frame
		a.play(anim)
		if anim.begins_with("walk"):
			a.frame = f
