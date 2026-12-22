extends Node2D
## Prueba de alquimia (hito M2) en la sala isometrica. Tres armas, cada una de una rama con un ataque basico y
## uno potente (data/weapons, data/attacks); estados (data/status) y reacciones por tabla (data/reactions).
## Teclas 1/2/3 equipan Sal / Aurum / Azufre (max. 2; la tercera sustituye a la mas antigua).
## 1 arma (100 %): clic izq. basico, clic der. potente. 2 armas (60 % cada una): clic izq./der. basicos de
## arma 1/2, Q/E potentes. Mando: RT/LT basicos, RB/LB potentes. WASD / stick izq. mover; apuntar con el
## cursor (stick der.). R reaparece enemigos, Tab abre el grimorio. Espacio queda libre (esquiva).
## Demos grabables: `-- --demo-alchemy` (alquimia), `-- --demo` (lanza), `-- --demo-ash` (cenizas).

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
const COLUMNS := [Vector2(4, 4), Vector2(8, 4), Vector2(4, 8), Vector2(8, 8)]
const WEAPONS := {
	&"sal": preload("res://data/weapons/frost_staff.tres"),
	&"aurum": preload("res://data/weapons/solar_lens.tres"),
	&"azufre": preload("res://data/weapons/father_ember.tres"),
}
const CRYSTAL := preload("res://data/status/cristalizado.tres")
# enemigos: [rol, rejilla]
const SPAWNS := [
	[&"soldier", Vector2(2.0, 10.3)], [&"soldier", Vector2(10.4, 9.6)], [&"acolyte", Vector2(10.2, 2.2)],
	[&"sentinel", Vector2(1.8, 2.6)], [&"soldier", Vector2(6.2, 10.8)],
]

var floor_layer: TileMapLayer
var world: Node2D
var halbert: AnimatedSprite2D
var cam: Camera2D
var enemies: Array = []           # Enemy
var barriers: Array = []          # FrostWall
var front_walls: Array = []       # tiras de muro que se aclaran cuando Halbert pasa por detras
var obstacles: Array = []         # columnas (coordenadas de rejilla)
var combat: Combat
var hud: CanvasLayer
var equipped: Array = []          # [StringName] ramas equipadas, por orden de equipado
var cooldowns := {}               # id de ataque -> s restantes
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
var cur_attack: AttackData
var aim_dir := Vector2.RIGHT      # mundo, normalizada
var aim_point := Vector2.ZERO     # punto de suelo apuntado (pantalla)
var facing := "se"
var _keys_prev := {}
var _shake := 0.0
var _mode_time := {}              # modo de armas -> s

# guion de demo: ["wait", s] | ["goto", rejilla] | ["equip", [ramas]] | ["use", "b1"/"p1"/"b2"/"p2", objetivo, n]
# | ["respawn"] | ["grimoire", 1/0]; objetivo: nearest, crystal, acolyte, sentinel, cluster
var demo_script := [
	["wait", 1.0], ["fire", 3], ["wait", 0.9], ["fire", 1], ["goto", Vector2(6.0, 7.4)], ["fire", 4], ["wait", 0.3],
	["goto", Vector2(7.2, 6.2)], ["fire", 8], ["wait", 1.0], ["respawn"], ["wait", 2.2],
	["fire", 3], ["goto", Vector2(5.6, 5.4)], ["fire", 6], ["wait", 3.0],
]
var demo_alchemy := [
	["equip", [&"sal"]], ["wait", 1.6],
	["use", "b1", "nearest", 2], ["use", "p1", "cluster", 1], ["wait", 1.4],
	["equip", [&"sal", &"azufre"]], ["wait", 0.5],
	["use", "b1", "nearest", 2], ["use", "b2", "crystal", 1], ["wait", 1.2],
	["use", "p2", "cluster", 1], ["wait", 1.6],
	["equip", [&"azufre", &"aurum"]], ["wait", 0.6],
	["use", "b2", "acolyte", 1], ["wait", 1.0], ["use", "b2", "acolyte", 1], ["wait", 0.8],
	["use", "b2", "sentinel", 1], ["wait", 0.2], ["use", "b1", "sentinel", 1], ["wait", 1.2],
	["use", "b1", "sentinel", 2], ["wait", 0.8],
	["respawn"], ["equip", [&"aurum"]], ["wait", 2.6],
	["use", "b1", "nearest", 3], ["use", "p1", "cluster", 1], ["wait", 1.0], ["use", "b1", "nearest", 3],
	["equip", [&"azufre"]], ["wait", 0.4], ["use", "p1", "cluster", 1], ["wait", 0.6], ["use", "b1", "nearest", 6],
	["wait", 0.6], ["equip", [&"aurum", &"azufre"]], ["wait", 0.5],
	["use", "b1", "sentinel", 1], ["wait", 0.2], ["use", "b2", "sentinel", 1], ["wait", 0.9], ["use", "b2", "sentinel", 3],
	["use", "b1", "acolyte", 2], ["use", "b2", "acolyte", 3],
	["wait", 0.8], ["grimoire", 1], ["wait", 2.8], ["grimoire", 0], ["wait", 0.4],
]


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	demo = "--demo" in args or "--demo-ash" in args or "--demo-alchemy" in args
	if "--demo-ash" in args:
		# demo corta de muertes en cenizas: Halbert quieto, abate a los que llegan
		demo_script = [["wait", 2.2], ["fire", 18], ["wait", 4.0]]
	if "--demo-alchemy" in args:
		demo_script = demo_alchemy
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
	combat = Combat.new()
	combat.arena = self
	add_child(combat)
	cam = Camera2D.new()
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
	hud.main = self
	add_child(hud)
	combat.reaction_triggered.connect(_on_reaction)
	_spawn_enemies()
	_set_equipped([&"sal"])


func _spawn_enemies() -> void:
	for e in enemies:
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	for sp in SPAWNS:
		var e := Enemy.new()
		e.role = sp[0]
		e.setup(self, soldier_frames, soldier_offset, _grid_to_screen(sp[1]), shell_tex, shell_pivot)
		e.stride = STRIDE["soldier"]
		match e.role:
			&"acolyte":
				e.acolyte_status = CRYSTAL
				e.max_hp = 50.0
				e.speed = 1.3
			&"sentinel":
				e.max_hp = 60.0
				e.speed = 1.1
		world.add_child(e)
		enemies.append(e)


# ---------------------------------------------------------------- consultas del combate (arena)
func target() -> Vector2:
	return halbert.position


func fx_parent() -> Node:
	return world


func can_walk(p: Vector2) -> bool:
	if not _in_room(p):
		return false
	for b in barriers:
		if b.blocks(p):
			return false
	return true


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


func power_factor() -> float:
	return 1.0 if equipped.size() <= 1 else 0.6


func weapons_mode() -> String:
	return "%d arma%s" % [equipped.size(), "" if equipped.size() == 1 else "s"]


func weapons_label() -> String:
	return "+".join(equipped.map(func(b): return String(b)))


func shake(amount: float) -> void:
	_shake = maxf(_shake, amount)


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


# ---------------------------------------------------------------- Halbert (fin construccion)
# ---------------------------------------------------------------- armas
func _set_equipped(list: Array) -> void:
	equipped = list.duplicate()
	var ws := []
	var keys := []
	for i in equipped.size():
		ws.append(WEAPONS[equipped[i]])
		if equipped.size() == 1:
			keys.append(["Izq", "Der"])
		else:
			keys.append(["Izq", "Q"] if i == 0 else ["Der", "E"])
	hud.set_weapons(ws, keys)


func _toggle_weapon(b: StringName) -> void:
	var l := equipped.duplicate()
	if b in l:
		l.erase(b)
	else:
		l.append(b)
		if l.size() > 2:
			l.pop_front()  # la tercera sustituye a la mas antigua
	_set_equipped(l)


func _slot_attack(slot: String) -> AttackData:
	## b1/p1/b2/p2 -> ataque segun armas equipadas
	var i := 0 if slot.ends_with("1") else 1
	if i >= equipped.size():
		return null
	var w: WeaponData = WEAPONS[equipped[i]]
	return w.basic if slot.begins_with("b") else w.power


func _wanted_slot() -> String:
	## controles: con 1 arma clic izq./der. = basico/potente; con 2, clic izq./der. = basicos y Q/E = potentes
	var lmb := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.5
	var rmb := Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT) > 0.5
	var q := Input.is_physical_key_pressed(KEY_Q) or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER)
	var e := Input.is_physical_key_pressed(KEY_E) or Input.is_joy_button_pressed(0, JOY_BUTTON_LEFT_SHOULDER)
	if equipped.size() == 1:
		if lmb:
			return "b1"
		if rmb or q:
			return "p1"
		return ""
	if lmb:
		return "b1"
	if rmb:
		return "b2"
	if q:
		return "p1"
	if e:
		return "p2"
	return ""


func _pressed(key: Key) -> bool:
	var down := Input.is_physical_key_pressed(key)
	var was: bool = _keys_prev.get(key, false)
	_keys_prev[key] = down
	return down and not was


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


func _mouse_aim_point() -> Vector2:
	## punto de suelo al que apunta el jugador: el cursor; si esta sobre un enemigo, sus pies (apuntado suave)
	var m := get_global_mouse_position()
	for e in enemies:
		if e.dead:
			continue
		var d: Vector2 = m - e.position
		if absf(d.x) < 50.0 and d.y < 15.0 and d.y > -215.0:
			return e.position
	return m


func _pick_target(kind: String) -> Enemy:
	var best: Enemy = null
	var bd := INF
	for e in enemies:
		if e.dead:
			continue
		var ok := true
		match kind:
			"crystal":
				ok = e.status.has(&"cristalizado") and e.role != &"acolyte"
			"acolyte":
				ok = e.role == &"acolyte"
			"sentinel":
				ok = e.role == &"sentinel"
		if not ok:
			continue
		var d := Iso.dist_units(halbert.position, e.position)
		if kind == "cluster":
			var n := 0
			for o in enemies:
				if not o.dead and Iso.dist_units(e.position, o.position) < 2.5:
					n += 1
			d -= n * 3.0
		if d < bd:
			bd = d
			best = e
	if best == null and kind == "crystal":
		return _pick_target("nearest")
	return best


func _demo_step(delta: float) -> Dictionary:
	# devuelve {"move": Vector2 mundo, "slot": String, "aim": Vector2 pantalla}
	var out := {"move": Vector2.ZERO, "slot": "", "aim": aim_point}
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
		"equip":
			_set_equipped(st[1])
			demo_i += 1
		"respawn":
			_spawn_enemies()
			demo_i += 1
		"grimoire":
			hud.toggle_grimoire(combat.reactions, combat.grimoire, st[1])
			demo_i += 1
		"fire", "use":
			var slot: String = "b1" if st[0] == "fire" else st[1]
			var t := _pick_target("nearest" if st[0] == "fire" else st[2])
			var n: int = st[1] if st[0] == "fire" else st[3]
			var a := _slot_attack(slot)
			if t == null or a == null:
				demo_i += 1
				demo_shots = 0
			elif cooldowns.get(a.id, 0.0) <= 0.0 and not casting:
				out["slot"] = slot
				out["aim"] = t.position
				demo_shots += 1
				if demo_shots >= n:
					demo_shots = 0
					demo_i += 1
	return out


func _process(delta: float) -> void:
	frame += 1
	for k in cooldowns.keys():
		cooldowns[k] = maxf(cooldowns[k] - delta, 0.0)
	hud.update_cooldowns(cooldowns)
	hud.set_soul(combat.soul)
	if equipped.size() > 0:
		var m := weapons_mode()
		_mode_time[m] = _mode_time.get(m, 0.0) + delta
	if _pressed(KEY_R):
		_spawn_enemies()
	if _pressed(KEY_TAB):
		hud.toggle_grimoire(combat.reactions, combat.grimoire)
	if _pressed(KEY_1):
		_toggle_weapon(&"sal")
	if _pressed(KEY_2):
		_toggle_weapon(&"aurum")
	if _pressed(KEY_3):
		_toggle_weapon(&"azufre")
	var v: Vector2
	var slot := ""
	if demo:
		var d := _demo_step(delta)
		v = d["move"]
		slot = d["slot"]
		aim_point = d["aim"]
	else:
		v = _input_vector()
		slot = _wanted_slot()
		var rs := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
		if rs.length() > 0.35:
			aim_point = halbert.position + Iso.to_screen(rs.normalized()) * 4.0 * PPU
		else:
			aim_point = _mouse_aim_point()
	var a := _slot_attack(slot) if slot != "" else null
	if a != null and cooldowns.get(a.id, 0.0) <= 0.0 and not casting:
		# Halbert se planta, se orienta (8 direcciones) y lanza; el ataque sale en su fotograma de golpe
		casting = true
		released = false
		cur_attack = a
		cooldowns[a.id] = a.cooldown
		var w := Iso.to_world(aim_point - halbert.position)
		if w.length() > 1.0:
			aim_dir = w.normalized()
		facing = _dir_name(aim_dir)
		halbert.speed_scale = a.cast_speed
		halbert.play("cast_" + facing)
	# tras soltar, moverse cancela el resto de la animacion (respuesta inmediata)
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
	# temblor de camara
	if _shake > 0.0:
		cam.offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * _shake
		_shake = maxf(_shake - delta * 40.0, 0.0)
	else:
		cam.offset = Vector2.ZERO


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
	if not casting or released or not halbert.animation.begins_with("cast") or halbert.frame < cur_attack.release_frame:
		return
	released = true
	if cur_attack.charge > 0.0:
		# carga: Halbert se queda en la pose de lanzamiento mientras la luz se concentra en el baculo
		halbert.speed_scale = 0.0
		var a := cur_attack
		var g := Vfx.glow_sprite(a.color, 40.0)
		g.position = _staff_point()
		g.top_level = true
		g.z_index = 60
		world.add_child(g)
		var tw := g.create_tween()
		tw.tween_property(g, "scale", g.scale * 3.5, a.charge).set_ease(Tween.EASE_IN)
		tw.tween_callback(g.queue_free)
		tw.tween_callback(func():
			halbert.speed_scale = 1.0
			_release_attack(a))
		return
	_release_attack(cur_attack)


func _staff_point() -> Vector2:
	return halbert.position + Iso.to_screen(aim_dir) * 0.45 * PPU + Iso.height(1.35)


func _release_attack(a: AttackData) -> void:
	combat.soul += a.soul_delta
	var origin := halbert.position + Iso.to_screen(aim_dir) * 0.45 * PPU
	match a.kind:
		&"projectile":
			var p: Node2D = a.projectile_scene.instantiate() if a.projectile_scene else Projectile.new()
			p.setup(a, self, origin, aim_dir)
			world.add_child(p)
		&"beam", &"pierce_beam":
			_beam(a, origin)
		&"cone":
			Vfx.flame_cone(world, origin, a.height - 0.2, aim_dir, a.reach, a.cone_angle, a.color)
			for e in enemies.duplicate():
				if e.dead:
					continue
				var d := Iso.to_world(e.position - halbert.position) / PPU
				if d.length() <= a.reach + Enemy.RADIUS and rad_to_deg(absf(aim_dir.angle_to(d))) <= a.cone_angle * 0.5 + 8.0:
					combat.hit(e, a, halbert.position)
		&"wall":
			var fw := FrostWall.new()
			fw.setup(a, self, halbert.position + Iso.to_screen(aim_dir) * a.wall_distance * PPU, aim_dir)
			barriers.append(fw)
			add_child(fw)
		&"mine":
			var to := Iso.to_world(aim_point - halbert.position) / PPU
			var place := halbert.position + Iso.to_screen(to.limit_length(a.reach)) * PPU
			if not _in_room(place):
				place = halbert.position + Iso.to_screen(aim_dir) * 1.5 * PPU
			var m := EmberMine.new()
			m.setup(a, self, place)
			world.add_child(m)


func _beam(a: AttackData, origin: Vector2) -> void:
	## haz instantaneo: el Rayo se para en el primer enemigo; la Lanza solar atraviesa a todos en linea
	var hits := []
	var end := origin
	var stepv := Iso.to_screen(aim_dir) * 0.1 * PPU
	var t := 0.0
	while t < a.reach:
		end += stepv
		t += 0.1
		if projectile_blocked(end):
			break
		var e := enemy_at(end, a.radius)
		if e != null and not (e in hits):
			hits.append(e)
			if a.kind == &"beam":
				break
	var h := Iso.height(a.height)
	Vfx.beam(world, origin + h, end + h, a.color, 16.0 if a.kind == &"pierce_beam" else 8.0,
			0.35 if a.kind == &"pierce_beam" else 0.16)
	if a.kind == &"pierce_beam":
		shake(5.0)
	for e in hits:
		combat.hit(e, a, origin, {"dir": aim_dir})


func _on_reaction(r: ReactionData, chain: int) -> void:
	hud.show_reaction(r, chain)
	if demo:
		print("demo: reaccion ", r.id, " x", chain + 1, " en el fotograma ", frame)
	shake(6.0 + 3.0 * chain)


func _on_halbert_anim_finished() -> void:
	if halbert.animation.begins_with("cast"):
		casting = false


func _play(a: AnimatedSprite2D, anim: String) -> void:
	# andar: la animacion va a la velocidad real de desplazamiento (pies sin patinar)
	if anim.begins_with("walk"):
		a.speed_scale = SPEED_UNITS / STRIDE["halbert"]
	elif not anim.begins_with("cast"):
		a.speed_scale = 1.0
	if a.animation != anim:
		var f := a.frame
		a.play(anim)
		if anim.begins_with("walk"):
			a.frame = f


func _exit_tree() -> void:
	if demo:
		print("demo: alma ", combat.soul, " tiempo por modo ", _mode_time, " estadisticas ", combat.stats)
