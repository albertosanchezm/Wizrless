extends Node2D
## Prueba de combate en la sala isometrica: Halbert lanza la Lanza de cristal (rama Sal) contra soldados
## que le persiguen. WASD / stick izq. = mover; clic izq. / gatillo der. = lanzar hacia el cursor (stick der.);
## R = reaparecer soldados. Espacio queda libre (esquiva). Demo grabable: `-- --demo` sigue un guion fijo.
## Ataques: data/attacks/*.tres (AttackData); estados: data/status/*.tres (StatusData) via StatusEffects.

const ROOM := 12
const PPU := 115.0              # px por unidad del mundo (igual que los sprites)
const SPEED_UNITS := 3.0        # unidades/s (Halbert)
# velocidad a la que avanza el pie apoyado en el ciclo walk (medida en Blender, 8 fotogramas a 12 fps):
# speed_scale = velocidad / zancada, para que los pies no patinen sobre el suelo
const STRIDE := {"halbert": 3.16, "soldier": 3.33}
const CAM_ZOOM := 0.6
const WALL_MARGIN := 0.38       # distancia minima a los muros, en tiles
const CHARS := "res://assets/characters/"
const ENV := "res://assets/environment/claustro/"
const VFX := "res://assets/vfx/crystal/"
const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const WALL_STRIP := 32           # ancho (px) de las tiras de muro para el Y-sort
const SOLDIER_SPAWNS := [Vector2(2.0, 10.3), Vector2(10.4, 9.6), Vector2(10.2, 2.2), Vector2(1.8, 2.6)]
const COLUMNS := [Vector2(4, 4), Vector2(8, 4), Vector2(4, 8), Vector2(8, 8)]

var floor_layer: TileMapLayer
var world: Node2D
var halbert: AnimatedSprite2D
var enemies: Array = []           # Enemy
var front_walls: Array = []       # tiras de muro que se aclaran cuando Halbert pasa por detras
var obstacles: Array = []         # columnas (coordenadas de rejilla)
var attack: AttackData = preload("res://data/attacks/crystal_lance.tres")
var hud: CanvasLayer
var soldier_frames: SpriteFrames
var soldier_offset: Vector2
var shell_tex: Texture2D
var shell_pivot: Vector2
var demo := false
var demo_i := 0
var demo_wait := 0.0
var demo_shots := 0
var frame := 0
var casting := false
var released := false
var cooldown := 0.0
var aim_dir := Vector2.RIGHT      # mundo, normalizada
var facing := "se"
var r_was_down := false

# guion de la demo: ["wait", s] | ["goto", rejilla] | ["fire", n] (n lanzamientos al soldado vivo mas cercano)
var demo_script := [
	["wait", 1.5], ["fire", 3], ["wait", 0.9], ["fire", 1], ["goto", Vector2(6.0, 7.4)], ["fire", 4], ["wait", 0.3],
	["goto", Vector2(7.2, 6.2)], ["fire", 8], ["wait", 1.0], ["respawn"], ["wait", 2.2],
	["fire", 3], ["goto", Vector2(5.6, 5.4)], ["fire", 6], ["wait", 3.0],
]


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	demo = "--demo" in args or "--demo-ash" in args
	if "--demo-ash" in args:
		# demo corta de muertes en cenizas: Halbert quieto, abate a los que llegan
		demo_script = [["wait", 2.2], ["fire", 18], ["wait", 4.0]]
	seed(7)
	var props: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "iso_props.json"))
	_build_floor(props)
	world = Node2D.new()
	world.y_sort_enabled = true
	add_child(world)
	_build_cloister()
	for c in [Vector2(1.5, 1.5), Vector2(10.5, 1.5)]:
		_add_prop(props, "brasero", _grid_to_screen(c))
	halbert = _make_char("halbert", _grid_to_screen(Vector2(6.5, 6.0)))
	halbert.animation_finished.connect(_on_halbert_anim_finished)
	halbert.frame_changed.connect(_on_halbert_frame)
	var smeta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + "soldier/soldier_sheets.json"))
	soldier_frames = load(CHARS + "soldier/soldier.tres")
	soldier_offset = Vector2(smeta["godot_offset"][0], smeta["godot_offset"][1])
	var vmeta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(VFX + "vfx.json"))
	shell_tex = load(VFX + "crystal_shell.png")
	shell_pivot = Vector2(vmeta["shell"]["pivot"][0], vmeta["shell"]["pivot"][1])
	_spawn_soldiers()
	var cam := Camera2D.new()
	cam.zoom = Vector2(CAM_ZOOM, CAM_ZOOM)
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
	hud = preload("res://scripts/hud.gd").new()
	add_child(hud)
	hud.set_attack(attack)


func _spawn_soldiers() -> void:
	for e in enemies:
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	for g in SOLDIER_SPAWNS:
		var e := Enemy.new()
		e.setup(self, soldier_frames, soldier_offset, _grid_to_screen(g), shell_tex, shell_pivot)
		e.stride = STRIDE["soldier"]
		world.add_child(e)
		enemies.append(e)
		e.aggro = 16.0  # sala pequena: todos acuden
		if demo:
			e.status.root_started.connect(func(_d): print("demo: inmovilizado en el fotograma ", frame))


# ---------------------------------------------------------------- consultas del combate (arena)
func target() -> Vector2:
	return halbert.position


func fx_parent() -> Node:
	return world


func can_walk(p: Vector2) -> bool:
	return _in_room(p)


func projectile_blocked(p: Vector2) -> bool:
	var g := _screen_to_grid(p)
	if g.x < 0.08 or g.y < 0.08 or g.x > ROOM - 0.08 or g.y > ROOM - 0.08:
		return true
	for o in obstacles:
		if (g - o).length() < 0.22:
			return true
	return false


func enemy_at(p: Vector2, radius_units: float) -> Node:
	for e in enemies:
		if not e.dead and Iso.dist_units(p, e.position) < radius_units + Enemy.RADIUS:
			return e
	return null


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


func _make_char(name: String, pos: Vector2) -> AnimatedSprite2D:
	# la sombra ya viene horneada en el sprite (shadow catcher)
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + name + "/" + name + "_sheets.json"))
	var a := AnimatedSprite2D.new()
	a.sprite_frames = load(CHARS + name + "/" + name + ".tres")
	a.offset = Vector2(meta["godot_offset"][0], meta["godot_offset"][1])
	a.position = pos
	a.play("idle_se")
	world.add_child(a)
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


# ---------------------------------------------------------------- Halbert
func _dir_name(world_v: Vector2) -> String:
	var k := int(round(atan2(world_v.y, world_v.x) / (PI / 4.0))) % 8
	if k < 0:
		k += 8
	return DIRS[k]


func _input_vector() -> Vector2:
	var v := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var stick := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if stick.length() > 0.25:
		v = stick
	return v.limit_length(1.0)


func _aim_point() -> Vector2:
	## punto de suelo al que apunta el jugador: el cursor; si esta sobre un soldado, sus pies (apuntado suave)
	var m := get_global_mouse_position()
	for e in enemies:
		if e.dead:
			continue
		var d: Vector2 = m - e.position
		if absf(d.x) < 50.0 and d.y < 15.0 and d.y > -215.0:
			return e.position
	return m


func _wanted_aim() -> Vector2:
	## direccion (mundo) de disparo: stick derecho, o cursor
	var rs := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	if rs.length() > 0.35:
		return rs.normalized()
	var w := Iso.to_world(_aim_point() - halbert.position)
	return w.normalized() if w.length() > 1.0 else aim_dir


func _fire_pressed() -> bool:
	return Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) \
		or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.5 \
		or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER)


func _nearest_enemy() -> Node:
	var best: Node = null
	var bd := INF
	for e in enemies:
		if e.dead:
			continue
		var d := Iso.dist_units(halbert.position, e.position)
		if d < bd:
			bd = d
			best = e
	return best


func _demo_step(delta: float) -> Dictionary:
	# devuelve {"move": Vector2 mundo, "fire": bool, "aim": Vector2 mundo}
	var out := {"move": Vector2.ZERO, "fire": false, "aim": aim_dir}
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
				out["move"] = Iso.to_world(to).normalized()
		"respawn":
			_spawn_soldiers()
			demo_i += 1
		"fire":
			var t := _nearest_enemy()
			if t == null:
				demo_i += 1
			elif cooldown <= 0.0 and not casting:
				out["fire"] = true
				out["aim"] = Iso.to_world(t.position - halbert.position).normalized()
				demo_shots += 1
				if demo_shots >= st[1]:
					demo_shots = 0
					demo_i += 1
	return out


func _process(delta: float) -> void:
	frame += 1
	cooldown = maxf(cooldown - delta, 0.0)
	hud.set_cooldown(cooldown / attack.cooldown)
	var r_down := Input.is_physical_key_pressed(KEY_R)
	if r_down and not r_was_down:
		_spawn_soldiers()
	r_was_down = r_down
	var v: Vector2
	var want_fire := false
	var want_aim := aim_dir
	if demo:
		var d := _demo_step(delta)
		v = d["move"]
		want_fire = d["fire"]
		want_aim = d["aim"]
	else:
		v = _input_vector()
		want_fire = _fire_pressed()
		want_aim = _wanted_aim()
	if want_fire and cooldown <= 0.0 and not casting:
		# Halbert se planta, se orienta (8 direcciones) y lanza; el proyectil sale en el fotograma de golpe
		casting = true
		released = false
		cooldown = attack.cooldown
		aim_dir = want_aim
		facing = _dir_name(aim_dir)
		halbert.speed_scale = 1.0
		halbert.play("cast_" + facing)
	# tras soltar el proyectil, moverse cancela el resto de la animacion (respuesta inmediata)
	if casting and released and v.length() > 0.1:
		casting = false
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
	_fade_front_walls(delta)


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
	if not casting or released or not halbert.animation.begins_with("cast") or halbert.frame < attack.release_frame:
		return
	released = true
	var p: Node2D
	if attack.projectile_scene:
		p = attack.projectile_scene.instantiate()
	else:
		p = Projectile.new()
	var start := halbert.position + Iso.to_screen(aim_dir) * 0.45 * PPU
	p.setup(attack, self, start, aim_dir)
	world.add_child(p)


func _on_halbert_anim_finished() -> void:
	if halbert.animation.begins_with("cast"):
		casting = false


func _play(a: AnimatedSprite2D, anim: String) -> void:
	# andar: la animacion va a la velocidad real de desplazamiento (pies sin patinar)
	a.speed_scale = SPEED_UNITS / STRIDE["halbert"] if anim.begins_with("walk") else 1.0
	if a.animation != anim:
		var f := a.frame
		a.play(anim)
		if anim.begins_with("walk"):
			a.frame = f
