extends Node2D
## Prueba de combate (hito M3): el Refectorio. Halbert con vida contra los cuatro tipos de enemigo de la Orden
## (novicio, acolito de Sal, familiar, centinela; data/enemies) en tres oleadas. Todos los ataques son magicos
## y avisan antes (linea, circulo o brillo): sin esquiva, se evitan moviendose. Armas y reacciones del M2.
## Teclas 1/2/3 equipan Sal / Aurum / Azufre (max. 2; la tercera sustituye a la mas antigua).
## 1 arma (100 %): clic izq. basico, clic der. potente. 2 armas (60 % cada una): clic izq./der. basicos de
## arma 1/2, Q/E potentes. Mando: RT/LT basicos, RB/LB potentes. WASD / stick izq. mover; apuntar con el
## cursor (stick der.). R reinicia el encuentro, Tab abre el grimorio. Espacio queda libre (esquiva).
## Demo grabable: `-- --demo-refectorio` (piloto automatico, scripts/combat/demo_bot.gd).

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
const ENEMY_TYPES := {
	&"novice": preload("res://data/enemies/novice.tres"),
	&"acolyte_sal": preload("res://data/enemies/acolyte_sal.tres"),
	&"familiar": preload("res://data/enemies/familiar.tres"),
	&"sentinel": preload("res://data/enemies/sentinel.tres"),
}
# Refectorio: oleadas [[tipo, cantidad], ...]
const WAVES := [
	[[&"novice", 3]],
	[[&"acolyte_sal", 2], [&"familiar", 4]],
	[[&"sentinel", 1], [&"novice", 2], [&"familiar", 3]],
]
const START := Vector2(6.5, 6.0)
# mesas largas del refectorio (rectangulos en la rejilla: se rodean al andar; los hechizos pasan por encima)
const TABLES := [Rect2(3.0, 2.3, 6.0, 0.62), Rect2(3.0, 9.1, 6.0, 0.62)]

var floor_layer: TileMapLayer
var world: Node2D
var halbert: AnimatedSprite2D
var hero: Hero
var ground_fx: Node2D             # avisos en el suelo, bajo los personajes
var encounter: Encounter
var bot: DemoBot
var cam: Camera2D
var enemies: Array = []           # Enemy
var barriers: Array = []          # FrostWall
var front_walls: Array = []       # tiras de muro que se aclaran cuando Halbert pasa por detras
var obstacles: Array = []         # columnas (coordenadas de rejilla)
var combat: Combat
var hud: CanvasLayer
var equipped: Array = []          # [StringName] ramas equipadas, por orden de equipado
var cooldowns := {}               # id de ataque -> s restantes
var _frames := {}                 # sprite_id -> [SpriteFrames, offset de los pies]
var shell_tex: Texture2D
var shell_pivot: Vector2
var demo := false
var _dead_t := 0.0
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

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	demo = "--demo-refectorio" in args
	seed(11)
	for a in args:
		if a.begins_with("--seed="):
			seed(int(a.get_slice("=", 1)))
	var props: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ENV + "iso_props.json"))
	_build_floor(props)
	ground_fx = Node2D.new()
	add_child(ground_fx)
	world = Node2D.new()
	world.y_sort_enabled = true
	add_child(world)
	_build_cloister()
	for c in [Vector2(1.5, 1.5), Vector2(10.5, 1.5)]:
		_add_prop(props, "brasero", grid_to_screen(c))
	_build_tables(props)
	halbert = _make_char("halbert", grid_to_screen(START))
	halbert.animation_finished.connect(_on_halbert_anim_finished)
	halbert.frame_changed.connect(_on_halbert_frame)
	var vmeta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(VFX + "vfx.json"))
	shell_tex = load(VFX + "crystal_shell.png")
	shell_pivot = Vector2(vmeta["shell"]["pivot"][0], vmeta["shell"]["pivot"][1])
	combat = Combat.new()
	combat.arena = self
	add_child(combat)
	hero = Hero.new()
	halbert.add_child(hero)
	hero.setup(self, halbert, shell_tex, shell_pivot)
	cam = Camera2D.new()
	cam.zoom = Vector2(CAM_ZOOM, CAM_ZOOM)
	var c0 := grid_to_screen(Vector2(0, ROOM))
	var c1 := grid_to_screen(Vector2(ROOM, 0))
	cam.limit_left = int(c0.x - 300)
	cam.limit_right = int(c1.x + 300)
	cam.limit_top = -520
	cam.limit_bottom = int(grid_to_screen(Vector2(ROOM, ROOM)).y + 260)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 6.0
	halbert.add_child(cam)
	cam.position = Vector2(0, -90)
	_add_mood()
	hud = preload("res://scripts/hud.gd").new()
	hud.main = self
	add_child(hud)
	combat.reaction_triggered.connect(_on_reaction)
	hero.damaged.connect(func(_a, _b): hud.set_health(hero.hp, hero.max_hp))
	hero.statuses_changed.connect(func(): hud.set_player_status(hero.status.active()))
	hero.died.connect(_on_hero_died)
	encounter = Encounter.new()
	encounter.arena = self
	add_child(encounter)
	encounter.wave_started.connect(func(i, n):
		hud.show_banner("Oleada %d de %d" % [i + 1, n], Color(0.95, 0.85, 0.65))
		hud.set_wave("Refectorio · oleada %d / %d" % [i + 1, n]))
	encounter.cleared.connect(func():
		if demo:
			print("demo: refectorio despejado en %.1f s, vida %d" % [frame / 30.0, int(hero.hp)])
		hud.show_banner("Refectorio despejado", Color(0.8, 0.95, 0.85))
		hud.set_wave("Refectorio · despejado"))
	if demo:
		bot = DemoBot.new(self)
	_set_equipped([&"sal", &"azufre"])
	_restart()


func _restart() -> void:
	## sala reiniciada: sin enemigos ni hechizos, Halbert en el punto de inicio con toda la vida
	for e in enemies:
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	for b in barriers:
		if is_instance_valid(b):
			b.queue_free()
	barriers.clear()
	for c in world.get_children():
		if c is Projectile or c is EmberMine:
			c.queue_free()
	for c in ground_fx.get_children():
		c.queue_free()
	halbert.position = grid_to_screen(START)
	hero.reset()
	casting = false
	facing = "se"
	halbert.speed_scale = 1.0
	halbert.play("idle_se")
	hud.set_health(hero.hp, hero.max_hp)
	hud.set_player_status([])
	hud.show_death(false)
	encounter.start(WAVES)


func near_table(p: Vector2, margin_tiles: float) -> bool:
	var g := screen_to_grid(p)
	for t: Rect2 in TABLES:
		if t.grow(margin_tiles).has_point(g):
			return true
	return false


func spawn_enemy(id: StringName, pos: Vector2, alerted := true) -> Enemy:
	var d: EnemyData = ENEMY_TYPES[id]
	var fr: Array = _frames_for(d.sprite_id)
	var e := Enemy.new()
	e.setup(self, d, fr[0], fr[1], pos, shell_tex, shell_pivot)
	world.add_child(e)
	enemies.append(e)
	if alerted:
		e.ai.alert()  # emboscada: los de las oleadas ya saben donde esta Halbert
	return e


func _frames_for(sprite_id: String) -> Array:
	if not _frames.has(sprite_id):
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + sprite_id + "/" + sprite_id + "_sheets.json"))
		_frames[sprite_id] = [load(CHARS + sprite_id + "/" + sprite_id + ".tres"),
				Vector2(meta["godot_offset"][0], meta["godot_offset"][1])]
	return _frames[sprite_id]


func _on_hero_died() -> void:
	casting = false
	_dead_t = 2.0
	hud.show_death(true)
	shake(8.0)


# ---------------------------------------------------------------- consultas del combate (arena)
func target() -> Vector2:
	return halbert.position


func fx_parent() -> Node:
	return world


func can_walk(p: Vector2, flying := false) -> bool:
	## los que vuelan pasan por encima de las mesas (no de columnas ni muros)
	if not _in_room(p, flying):
		return false
	for b in barriers:
		if b.blocks(p):
			return false
	return true


func projectile_blocked(p: Vector2) -> bool:
	var g := screen_to_grid(p)
	if g.x < 0.08 or g.y < 0.08 or g.x > ROOM - 0.08 or g.y > ROOM - 0.08:
		return true
	for o in obstacles:
		if (g - o).length() < 0.22:
			return true
	return false


func enemy_at(p: Vector2, radius_units: float) -> Node:
	for e in enemies:
		if not e.dead and Iso.dist_units(p, e.position) < radius_units + e.data.radius:
			return e
	return null


func barrier_at(p: Vector2) -> bool:
	for b in barriers:
		if b.blocks(p):
			return true
	return false


func player_alive() -> bool:
	return not hero.dead


func player_hit_at(p: Vector2, radius_units: float) -> bool:
	return not hero.dead and Iso.dist_units(p, halbert.position) < radius_units + 0.3


func hurt_player(attack: EnemyAttackData, source: Node, dir: Vector2) -> void:
	if hero.take_hit(attack, source, dir) and (hero.hurt > 0.0 or hero.dead or hero.rooted()):
		casting = false  # un golpe fuerte interrumpe el lanzamiento


func power_factor() -> float:
	return 1.0 if equipped.size() <= 1 else 0.6


func weapons_mode() -> String:
	return "%d arma%s" % [equipped.size(), "" if equipped.size() == 1 else "s"]


func weapons_label() -> String:
	return "+".join(equipped.map(func(b): return String(b)))


func shake(amount: float) -> void:
	_shake = maxf(_shake, amount)


# ---------------------------------------------------------------- rejilla
func grid_to_screen(g: Vector2) -> Vector2:
	# (u, v) en tiles; la casilla (0,0) ocupa u,v en [0,1) (TILE_LAYOUT_DIAMOND_DOWN, rombo 256x128)
	return Vector2(128.0 + (g.x - g.y) * 128.0, (g.x + g.y) * 64.0)


func screen_to_grid(p: Vector2) -> Vector2:
	var dx := (p.x - 128.0) / 128.0
	var dy := p.y / 64.0
	return Vector2((dy + dx) * 0.5, (dy - dx) * 0.5)


func _in_room(p: Vector2, over_tables := false) -> bool:
	var g := screen_to_grid(p)
	if not (g.x > WALL_MARGIN and g.y > WALL_MARGIN and g.x < ROOM - WALL_MARGIN and g.y < ROOM - WALL_MARGIN):
		return false
	for o in obstacles:
		if (g - o).length() < 0.4:
			return false
	if over_tables:
		return true
	for t: Rect2 in TABLES:
		if t.grow(0.22).has_point(g):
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
		var a := grid_to_screen(Vector2(d["start"][0], d["start"][1]))
		var b := grid_to_screen(Vector2(d["end"][0], d["end"][1]))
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
		c.position = grid_to_screen(g)
		world.add_child(c)
		obstacles.append(g)


func _build_tables(_props: Dictionary) -> void:
	## mesas largas del refectorio: render de Blender (refectory_table.png, tools/artgen/blender/refectory_kit.py)
	## partido en tiras con su punto de orden, como los muros; si aun no existe, un bloque provisional
	var path := ENV + "refectory.json"
	if FileAccess.file_exists(path):
		var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		var tex: Texture2D = load(ENV + kit["table"]["file"])
		var piv := Vector2(kit["table"]["pivot"][0], kit["table"]["pivot"][1])
		for r: Rect2 in TABLES:
			# el pivote es el centro del tablero en el suelo; se ordena por tiras a lo largo de la mesa
			var center := grid_to_screen(r.get_center())
			var a := grid_to_screen(Vector2(r.position.x, r.get_center().y))
			var b := grid_to_screen(Vector2(r.end.x, r.get_center().y))
			var top_left := center - piv
			var w := int(tex.get_width())
			var x := 0
			while x < w:
				var sw := mini(WALL_STRIP, w - x)
				var cx := top_left.x + x + sw * 0.5
				var t := clampf((cx - a.x) / (b.x - a.x), 0.0, 1.0)
				var s := Sprite2D.new()
				s.texture = tex
				s.centered = false
				s.region_enabled = true
				s.region_rect = Rect2(x, 0, sw, tex.get_height())
				s.position = Vector2(cx, lerpf(a.y, b.y, t) + 30.0)
				s.offset = top_left + Vector2(x, 0) - s.position
				world.add_child(s)
				x += sw
		return
	for r: Rect2 in TABLES:
		var poly := Polygon2D.new()
		var g0 := r.position
		var pts := PackedVector2Array([grid_to_screen(g0), grid_to_screen(Vector2(r.end.x, g0.y)),
				grid_to_screen(r.end), grid_to_screen(Vector2(g0.x, r.end.y))])
		for i in pts.size():
			pts[i] += Iso.height(0.75)
		poly.polygon = pts
		poly.color = Color(0.35, 0.24, 0.16)
		poly.position = Vector2.ZERO
		var holder := Node2D.new()
		holder.position = grid_to_screen(r.get_center())
		poly.position = -holder.position
		holder.add_child(poly)
		world.add_child(holder)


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
		l.position = grid_to_screen(c) + Vector2(0, -40)
		add_child(l)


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
		_restart()
	if _pressed(KEY_TAB):
		hud.toggle_grimoire(combat.reactions, combat.grimoire)
	if _pressed(KEY_1):
		_toggle_weapon(&"sal")
	if _pressed(KEY_2):
		_toggle_weapon(&"aurum")
	if _pressed(KEY_3):
		_toggle_weapon(&"azufre")
	_fade_front_walls(delta)
	_update_shake(delta)
	if hero.dead:
		# Halbert ha caido: a los 2 s reaparece en el inicio con la sala reiniciada (aun no hay altares)
		_dead_t -= delta
		if _dead_t <= 0.0:
			_restart()
		return
	var v: Vector2
	var slot := ""
	if demo:
		var d := bot.think(delta)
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
	if hero.rooted() or hero.hurt > 0.0:
		return  # encerrado en cristal o encajando un golpe fuerte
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
		halbert.speed_scale = a.cast_speed * (0.6 + 0.4 * hero.speed_multiplier())
		halbert.play("cast_" + facing)
	# tras soltar, moverse cancela el resto de la animacion (respuesta inmediata)
	if casting and released and v.length() > 0.1:
		casting = false
	if not casting:
		if v.length() > 0.1:
			facing = _dir_name(v)
			var sp := SPEED_UNITS * hero.speed_multiplier()
			var step := Vector2(v.x, v.y * 0.5) * sp * PPU * delta
			if _in_room(halbert.position + step):
				halbert.position += step
			elif _in_room(halbert.position + Vector2(step.x, 0)):
				halbert.position.x += step.x
			elif _in_room(halbert.position + Vector2(0, step.y)):
				halbert.position.y += step.y
			_play(halbert, "walk_" + facing, sp)
		else:
			_play(halbert, "idle_" + facing)


func _update_shake(delta: float) -> void:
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
				if d.length() <= a.reach + e.data.radius and rad_to_deg(absf(aim_dir.angle_to(d))) <= a.cone_angle * 0.5 + 8.0:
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
	elif halbert.animation.begins_with("hit") and not hero.dead:
		halbert.play("idle_" + facing)


func _play(a: AnimatedSprite2D, anim: String, move_speed := SPEED_UNITS) -> void:
	# andar: la animacion va a la velocidad real de desplazamiento (pies sin patinar)
	if anim.begins_with("walk"):
		a.speed_scale = move_speed / STRIDE["halbert"]
	elif not anim.begins_with("cast"):
		a.speed_scale = 1.0
	if a.animation != anim:
		var f := a.frame
		a.play(anim)
		if anim.begins_with("walk"):
			a.frame = f


func _exit_tree() -> void:
	if demo:
		for e in enemies:
			if not e.dead:
				print("demo: queda ", e.role, " en ", screen_to_grid(e.position), " estado ", e.ai.state, " alerta ", e.ai.alerted,
						" vida ", e.hp)
		print("demo: halbert en ", screen_to_grid(halbert.position))
		print("demo: oleada ", encounter.index + 1, " vida ", hero.hp, " muertes ", combat.deaths, " recibido ",
				combat.taken, " tiempo por modo ", _mode_time, " estadisticas ", combat.stats)
