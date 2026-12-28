extends Node2D
## Wizardless lateral — sala de prueba del Claustro (M1 lateral): Halbert corre, salta y apunta en cualquier
## angulo; Lanza de cristal y Muro de escarcha (pilar-plataforma) contra dos novicios quietos.
## El combate (AttackData, estados, reacciones, Alma, grimorio, registro, HUD) es el del proyecto isometrico.
## Demo grabable: -- --demo-lateral (piloto automatico, ver scripts/demo_pilot.gd).
## Pixel art: el mundo se pinta en un SubViewport de 640x360 (filtro nearest, transformaciones ajustadas al pixel)
## que se amplia x3 a 1920x1080; la camara tiene zoom 1/4, asi que 1 pixel de juego = 4 unidades de mundo y los
## sprites (guardados x4) caen en la rejilla. El HUD va fuera, a resolucion completa.

const CHARS := "res://assets/characters/"
const PX_SUFFIX := "_px"
const VFX := "res://assets/vfx/crystal/"
const COLS := 64
const ROWS := 26
const LIFT := 4                # filas de aire anadidas arriba: la vista (22,5 tiles) cabe en la sala
const START := Vector2(300, 1408)
const GAME_RES := Vector2i(640, 360)
const PX := 4.0                # unidades de mundo por pixel de juego
const WEAPONS := {
	&"sal": preload("res://data/weapons/frost_staff.tres"),
	&"aurum": preload("res://data/weapons/solar_lens.tres"),
	&"azufre": preload("res://data/weapons/father_ember.tres"),
	&"novicio": preload("res://data/weapons/novice_magic.tres"),
}
## sala de pruebas: todas las armas; el nivel empieza con las de su "armas_iniciales" y gana el resto jugando
const TEST_WEAPONS := [&"sal", &"aurum", &"azufre", &"novicio"]
const WEAPON_KEYS := [KEY_1, KEY_2, KEY_3, KEY_4]
## ataques ya pasados a lateral; el resto avisa de que falta
const SIDE_KINDS := [&"projectile", &"wall"]
const DUMMIES := [Vector2(1720, 1216), Vector2(2010, 1408)]
const PILLAR_RANGE := 7.0      # unidades: hasta donde se puede hacer brotar el pilar
const LOOK_AHEAD := 170.0      # px de adelanto de la camara hacia donde mira Halbert
var PLAYER_HP := 100.0         # vida maxima; sube con los fragmentos de vida (scripts/level_secrets.gd)
## reglas de la magia (data/player/magia.tres); Ajustes.magia_antigua = los valores de antes, para comparar
## (pilotos: MAGIA_ANTIGUA=1 en el entorno hace lo mismo sin tocar Ajustes)
var MAGIC: MagicData = load("res://data/player/magia_antigua.tres" if Ajustes.magia_antigua \
		or OS.get_environment("MAGIA_ANTIGUA") != "" else "res://data/player/magia.tres")
## escenas de los personajes: se abren y se editan en scenes/characters/. Velocidad de cada animacion, en su
## SpriteFrames: la de "attack" va a juego con el aviso (telegraph + 0,3 s = fotogramas 0-3; el ataque sale en el 4)
const HALBERT := preload("res://scenes/characters/halbert.tscn")
const ENEMIES := {
	&"novice": preload("res://scenes/characters/novicio.tscn"),
	&"guard": preload("res://scenes/characters/guardia.tscn"),
	&"cat": preload("res://scenes/characters/gato.tscn"),
	&"acolyte": preload("res://scenes/characters/acolito.tscn"),
}
const GUARD_DUMMY := Vector2(2560, 1408)   # guardia de la sala de pruebas (sin IA)
const CAT_DUMMY := Vector2(2300, 1408)
const ACOLYTE_DUMMY := Vector2(860, 1024)  # repisa media: el acolito busca sitios altos
const INVULN := 0.9            # s sin recibir dano tras un golpe
const RESPAWN := 2.2           # s de pantalla de muerte antes de reaparecer

var room: Room
var world: Node2D
var view: SubViewport
var halbert: Halbert
var cam: Camera2D
var fx: Node2D
var combat: Combat
var hud: CanvasLayer
var pilot  # DemoPilot o LevelPilot
var enemies: Array = []
var barriers: Array = []
var equipped: Array = []
var owned: Array = []            # armas conseguidas, en orden: la tecla 1 es la primera
var cooldowns := {}
var demo := false
## nivel que monta esta escena (scenes/escuela.tscn: data/levels/escuela_fase1.json); vacio = sala de pruebas
@export_file("*.json") var level_path := ""
var level: Level                # nivel jugable (null en la sala de pruebas)
var player_hp := 100.0
var mana := 100.0                # reserva de magia (barra azul); se llena en _ready con MAGIC.max_mana
var _mana_idle := 0.0            # s desde el ultimo lanzamiento
var exhausted := false           # agotado: no lanza nada hasta recuperar MAGIC.recover_to
var _queued := ""                # pulsacion en los ultimos MAGIC.input_buffer s del enfriamiento
var _queued_t := 0.0
var _held := ""                  # hueco del boton de ataque pulsado; lanza al soltarlo
var _wait_up := false            # tras un bloqueo, espera a que se suelten los botones
var _tip_glow: Sprite2D          # luz de la punta del baculo: apagada tras lanzar, encendida al estar listo
var _tip_ready := true
var _smoke_t := 0.0
var player_dead := false
var _invuln := 0.0
var _dead_t := 0.0
var cam_override := Vector2.INF   # vista general del nivel (piloto): camara fija en ese punto
var bolts := {"lanzados": 0, "aciertos": 0}
var frame := 0
var _pose_check := false        # --pose-check: siempre en postura de disparo
var input_locked := false        # sin ataques (decision del jefe)
var frozen := false              # sin moverse (cierre del nivel, dialogos)
var dialogue_active := false     # hay un dialogo abierto: los enemigos no atacan
var dialogo: Dialogo             # cuadro de dialogo (scenes/ui/dialogo.tscn)
var camara: CamaraJuego          # camara con Phantom Camera (Ajustes.camara_fantasma); null: la antigua
var abilities := {}              # habilidades conseguidas (p. ej. "paso", aun sin implementar)
var _look := 0.0
var _shake := 0.0
var _keys_prev := {}
var _jump_prev := false
var _charging: AttackData = null   # ataque con carga (Descarga): sale al acabar
var _charge_t := 0.0
var _charge_slot := ""
var _charge_fx: Node2D


func _ready() -> void:
	MAGIC.apply_overrides()
	mana = MAGIC.max_mana
	var aura_check := "--aura-check" in OS.get_cmdline_user_args()
	var pose_check := "--pose-check" in OS.get_cmdline_user_args() or aura_check
	_pose_check = pose_check
	var level_demo := "--demo-nivel" in OS.get_cmdline_user_args() or "--nivel-mapa" in OS.get_cmdline_user_args() \
			or "--novicio-check" in OS.get_cmdline_user_args() or "--guardia-check" in OS.get_cmdline_user_args() or "--muebles-check" in OS.get_cmdline_user_args() \
			or "--devium-check" in OS.get_cmdline_user_args()
	demo = "--demo-lateral" in OS.get_cmdline_user_args() or pose_check or level_demo
	seed(int(OS.get_environment("DEV_SEED")) if OS.get_environment("DEV_SEED") != "" else 3)   # pilotos: DEV_SEED=n
	# la escena principal (escuela.tscn) monta el nivel; la sala de pruebas (y sus demos) con -- --sala-prueba
	var test_room := level_path == "" or "--sala-prueba" in OS.get_cmdline_user_args() or (demo and not level_demo)
	if not test_room:
		level = Level.new()
		level.setup(self, Level.load_data(level_path))
	_make_view()
	_make_aura_view()
	room = Room.new()
	if level:
		room.setup(level.map)
		level.configure_room(room)
	else:
		room.setup(build_map())
	world.add_child(room)
	combat = Combat.new()
	combat.arena = self
	world.add_child(combat)
	halbert = HALBERT.instantiate()
	halbert.main = self
	halbert.position = level.checkpoint if level else START
	world.add_child(halbert)
	fx = Node2D.new()
	fx.z_index = 3
	world.add_child(fx)
	cam = Camera2D.new()
	cam.limit_left = 0
	cam.limit_top = 0
	cam.limit_right = int(room.size_px().x)
	cam.limit_bottom = int(room.size_px().y)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 5.0
	cam.zoom = Vector2.ONE / PX
	world.add_child(cam)
	cam.position = halbert.position + Vector2(0, -150)
	if Ajustes.camara_fantasma:
		camara = CamaraJuego.new()
		add_child(camara)
		camara.setup(self)
	_add_mood()
	dialogo = preload("res://scenes/ui/dialogo.tscn").instantiate()
	dialogo.main = self
	dialogo.estado = DialogoEstado.new(self)
	view.add_child(dialogo)   # dentro del SubViewport de 640x360: pixeles de juego enteros
	hud = preload("res://scripts/hud.gd").new()
	hud.main = self
	add_child(hud)
	hud.set_health(100, 100)
	hud.set_wave("Claustro · sala de prueba")
	hud.set_health(player_hp, PLAYER_HP)
	combat.reaction_triggered.connect(func(r, chain): hud.show_reaction(r, chain))
	if level:
		owned = level.data.get("armas_iniciales", ["novicio"]).map(func(b): return StringName(b))
		_set_equipped([owned[0]])
	else:
		owned = TEST_WEAPONS.duplicate()
		_set_equipped([&"sal"])
	if level:
		world.add_child(level)
	else:
		for p in DUMMIES:
			spawn_dummy(p)
		spawn_dummy(GUARD_DUMMY, &"guard")
		spawn_dummy(CAT_DUMMY, &"cat")
		spawn_dummy(ACOLYTE_DUMMY, &"acolyte")
	if level_demo:
		pilot = load(level.data["piloto"]).new(self) if level and level.data.has("piloto") else LevelPilot.new(self)
	elif demo:
		pilot = DemoPilot.new(self)
	if pose_check:
		var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHARS + "halbert/halbert_side.json"))
		pilot.steps = DemoPilot.aura_steps() if aura_check else DemoPilot.pose_steps(m["arm_layer"], m["arm"]["angles"])
		pilot.log_steps = false
		pilot.quit_at_end = true


static func build_map() -> Array:
	## sala de 64 x 26 tiles (las filas del mapa se cuentan sin las LIFT de arriba): '#' piedra, '=' repisa atravesable, '.' aire. Suelo en la fila 18.
	var g := []
	for y in ROWS:
		var row := ""
		for x in COLS:
			var solid := y < 2 or y >= 18 + LIFT or x < 2 or x >= COLS - 2
			row += "#" if solid else "."
		g.append(row)
	var put := func(x0: int, x1: int, y0: int, y1: int, c: String) -> void:
		for y in range(y0 + LIFT, y1 + LIFT + 1):
			var r: String = g[y]
			g[y] = r.substr(0, x0) + c.repeat(x1 - x0 + 1) + r.substr(x1 + 1)
	put.call(2, 5, 10, 10, "#")         # cornisa alta (solo con el pilar)
	put.call(6, 10, 15, 15, "=")        # repisa baja (se pasa por debajo)
	put.call(12, 15, 12, 12, "=")       # repisa media
	put.call(17, 20, 18, 19, ".")       # hueco en el suelo
	put.call(23, 27, 15, 17, "#")       # bloque de piedra
	put.call(29, 33, 12, 12, "=")       # repisa sobre el valle
	put.call(34, 37, 15, 17, "#")       # escalon
	put.call(40, 43, 13, 13, "=")       # escalera de repisas hacia arriba
	put.call(45, 49, 10, 10, "#")
	put.call(51, 54, 7, 7, "=")
	put.call(56, 61, 9, 17, "#")        # torre del fondo
	return g


func _make_view() -> void:
	var box := SubViewportContainer.new()
	box.stretch = true
	box.stretch_shrink = 3
	box.size = Vector2(GAME_RES) * 3.0
	box.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(box)
	view = SubViewport.new()
	view.size = GAME_RES
	view.snap_2d_transforms_to_pixel = true
	view.snap_2d_vertices_to_pixel = true
	view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	view.handle_input_locally = true
	box.add_child(view)
	world = Node2D.new()
	view.add_child(world)


## Resplandor del alma: una segunda vista a 640x360 que comparte el mundo pero solo dibuja la capa de visibilidad
## 2 (las siluetas de Halbert), con la misma transformacion de lienzo que la vista del juego copiada justo antes de
## dibujar (sin retraso). Su textura se desenfoca a resolucion de ventana encima del mundo y debajo del HUD.
var aura_view: SubViewport
var aura_rect: TextureRect
var _glow: ShaderMaterial


func _make_aura_view() -> void:
	view.canvas_cull_mask = 1
	world.visibility_layer = 3
	aura_view = SubViewport.new()
	aura_view.size = GAME_RES
	aura_view.transparent_bg = true
	aura_view.world_2d = view.world_2d
	aura_view.canvas_cull_mask = 2
	aura_view.snap_2d_transforms_to_pixel = true
	aura_view.snap_2d_vertices_to_pixel = true
	aura_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	aura_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(aura_view)
	_glow = ShaderMaterial.new()
	_glow.shader = load("res://shaders/soul_glow.gdshader")
	_glow.set_shader_parameter("sil_lin", aura_view.get_texture())
	_glow.set_shader_parameter("sil_near", aura_view.get_texture())
	_glow.set_shader_parameter("game_res", Vector2(GAME_RES))
	aura_rect = TextureRect.new()
	aura_rect.texture = aura_view.get_texture()
	aura_rect.size = Vector2(GAME_RES) * 3.0
	aura_rect.material = _glow
	aura_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(aura_rect)
	RenderingServer.frame_pre_draw.connect(_sync_aura_view)


func _sync_aura_view() -> void:
	aura_view.canvas_transform = view.canvas_transform
	if halbert:
		_glow.set_shader_parameter("glow_color", halbert.aura_color)
		_glow.set_shader_parameter("alpha", halbert.aura_alpha)
		_glow.set_shader_parameter("radius", halbert.aura_radius)


func _new_enemy(p: Vector2, kind: StringName) -> Enemy:
	## instancia la escena de un tipo de enemigo, sin anadirla aun al mundo
	if kind == &"novice" and Ajustes.acolito_sustituye_novicio:
		kind = &"acolyte"
	var e: Enemy = ENEMIES[kind].instantiate()
	e.setup(self, p)
	return e


func is_power_attack(a: AttackData) -> bool:
	## ataque potente de un arma (los basicos no hacen retroceder a los enemigos con aplomo)
	for w in WEAPONS.values():
		if w.power == a:
			return true
	return false


func spawn_dummy(p: Vector2, kind: StringName = &"novice") -> Enemy:
	var e := _new_enemy(p, kind)
	e.get_node("IA").free()   # quieto
	# maniqui de prueba: aguanta lo bastante para ver la cristalizacion
	e.max_hp = {&"novice": 60.0, &"cat": 40.0, &"acolyte": 90.0}.get(kind, 150.0)
	e.set_meta("spawn", p)
	e.set_meta("kind", kind)
	world.add_child(e)
	enemies.append(e)
	return e


func spawn_enemy(p: Vector2, ai := true, kind: StringName = &"novice") -> Enemy:
	## enemigo del nivel (novicio o guardia), con la IA de su escena
	var e := _new_enemy(p, kind)
	if not ai:
		e.get_node("IA").free()
	e.set_meta("spawn", p)
	world.add_child(e)
	enemies.append(e)
	return e


func on_enemy_gone(e: Enemy) -> void:
	if level:
		return
	## maniquies de prueba: vuelven a los 2,5 s
	var p: Vector2 = e.get_meta("spawn")
	var kind: StringName = e.get_meta("kind", &"novice")
	get_tree().create_timer(2.5).timeout.connect(func(): spawn_dummy(p, kind))


# ---------------------------------------------------------------- vida de Halbert
func hurt_player(amount: float, dir: Vector2) -> void:
	if player_dead or _invuln > 0.0:
		return
	bolts["aciertos"] += 1
	player_hp = maxf(player_hp - amount, 0.0)
	hud.set_health(player_hp, PLAYER_HP)
	_invuln = INVULN
	shake(8.0)
	Vfx.float_text(fx, halbert.position + Side.height(2.3), str(int(round(amount))), Color(1.0, 0.45, 0.4), 40)
	if player_hp <= 0.0:
		player_dead = true
		_dead_t = RESPAWN
		halbert.show_anim("death", 99.0)
		halbert.velocity = Vector2.ZERO
		hud.show_death(true)
		return
	halbert.velocity += Vector2(signf(dir.x) * 380.0, -260.0)
	halbert.show_anim("hit", 0.22)


func heal_player() -> void:
	player_hp = PLAYER_HP
	hud.set_health(player_hp, PLAYER_HP)
	refill_mana()


func refill_mana() -> void:
	mana = MAGIC.max_mana
	exhausted = false
	hud.set_mana(mana, MAGIC.max_mana)


func _respawn() -> void:
	player_dead = false
	heal_player()
	hud.show_death(false)
	halbert.show_anim("idle", 0.0)
	halbert.position = level.checkpoint if level else START
	halbert.velocity = Vector2.ZERO
	_invuln = 1.2
	if level and level.debug_start():
		halbert.facing = 1.0   # depuracion: reaparece mirando a la puerta del patio
	if level:
		level.on_player_died()


# ---------------------------------------------------------------- interfaz para el combate
func fx_parent() -> Node:
	return fx


func target() -> Vector2:
	return halbert.position


func power_factor() -> float:
	return 1.0 if equipped.size() <= 1 else 0.6


func weapons_mode() -> String:
	return "%d arma%s" % [equipped.size(), "" if equipped.size() == 1 else "s"]


func weapons_label() -> String:
	return "+".join(equipped.map(func(b): return String(b)))


func shake(amount: float) -> void:
	_shake = maxf(_shake, amount)


func speed_multiplier() -> float:
	return 1.0


func enemy_at(p: Vector2, radius_units: float) -> Node:
	for e in enemies:
		if not e.dead and e.hit_test(p, radius_units * Side.PPU):
			return e
	return null


func barrier_hit(p: Vector2, dmg: float) -> void:
	## un golpe de Halbert contra un muro rompible (muros de cristal de Devium)
	for b in barriers:
		if b.blocks(p) and b.has_method("take_hit"):
			b.take_hit(dmg)
			return


func ground_grip(p: Vector2) -> float:
	## agarre del suelo bajo Halbert (1 normal; menos sobre el suelo helado de Devium)
	if level and level.fight:
		return level.fight.grip_at(p)
	return 1.0


func pressed_key(key: Key) -> bool:
	return _pressed(key)


func barrier_at(p: Vector2) -> bool:
	for b in barriers:
		if b.blocks(p):
			return true
	return false


# ---------------------------------------------------------------- entrada
func read_input() -> Dictionary:
	if player_dead or frozen:
		return {"move": 0.0, "jump_pressed": false, "jump_held": false, "down": false, "aim": halbert.shoulder_global() + Vector2(halbert.facing, 0)}
	if pilot:
		return pilot.read()
	var move := float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A))
	var sx := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	if absf(sx) > 0.25:
		move = sx
	var jump := Input.is_physical_key_pressed(KEY_SPACE) or Input.is_joy_button_pressed(0, JOY_BUTTON_A)
	var pressed := jump and not _jump_prev
	_jump_prev = jump
	var down := Input.is_physical_key_pressed(KEY_S) or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.6
	var aim := world.get_global_mouse_position()
	var stick := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	if stick.length() > 0.3:
		aim = halbert.shoulder_global() + stick.normalized() * 400.0
	return {"move": clampf(move, -1.0, 1.0), "jump_pressed": pressed, "jump_held": jump, "down": down, "aim": aim}


func _slots_down() -> Array:
	## huecos con el boton pulsado, por prioridad
	if pilot:
		var s: String = pilot.fire_slot() if not (player_dead or input_locked or frozen) else ""
		return [s] if s != "" else []
	var lmb := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.5
	var rmb := Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) or Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT) > 0.5
	var q := Input.is_physical_key_pressed(KEY_Q) or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER)
	var e := Input.is_physical_key_pressed(KEY_E) or Input.is_joy_button_pressed(0, JOY_BUTTON_LEFT_SHOULDER)
	var pairs := [["b1", lmb], ["p1", rmb or q]] if equipped.size() == 1 else [["b1", lmb], ["b2", rmb], ["p1", q], ["p2", e]]
	return pairs.filter(func(p): return p[1]).map(func(p): return p[0])


func _pressed(key: Key) -> bool:
	var down := Input.is_physical_key_pressed(key)
	var was: bool = _keys_prev.get(key, false)
	_keys_prev[key] = down
	return down and not was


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
			l.pop_front()
	_set_equipped(l)


func _slot_attack(slot: String) -> AttackData:
	var i := 0 if slot.ends_with("1") else 1
	if i >= equipped.size():
		return null
	var w: WeaponData = WEAPONS[equipped[i]]
	return w.basic if slot.begins_with("b") else w.power


func grant_weapon(b: StringName, title: String) -> void:
	## arma conseguida (la Sal que concede Devium): queda equipada sola y con su tecla
	if not b in owned:
		owned.append(b)
	_set_equipped([b])
	hud.show_banner("%s  ·  tecla %d" % [title, owned.find(b) + 1], WEAPONS[b].color.lightened(0.3))
	hud.pulse_slots()


func _start_charge(a: AttackData, slot: String) -> void:
	## carga (Descarga): gasta al empezar; el orbe crece en la punta del baculo y espera a que se suelte
	_charging = a
	_charge_slot = slot
	_charge_t = a.charge
	cooldowns[a.id] = a.cooldown
	_spend(a.mana_cost)
	_charge_fx = Vfx.glow_sprite(Color(a.color, 0.9), 70.0)
	_charge_fx.scale = Vector2.ONE * 0.3
	fx.add_child(_charge_fx)


func _update_charge(delta: float) -> void:
	_charge_t -= delta   # si se gira a mitad, la carga sigue y sale dentro del nuevo rango
	var k := 1.0 - clampf(_charge_t / _charging.charge, 0.0, 1.0)
	_charge_fx.position = halbert.staff_tip()
	_charge_fx.scale = Vector2.ONE * (0.3 + 1.1 * k) * (1.0 + 0.08 * sin(frame * 0.9))
	if _charge_t <= 0.0 and pilot == null and _held == _charge_slot:
		cooldowns[_charging.id] = _charging.cooldown   # cargado y sin soltar: el enfriamiento cuenta desde que sale
	elif _charge_t <= 0.0:
		var a := _charging
		_cancel_charge()
		_release_attack(a)


func _cancel_charge() -> void:
	_charging = null
	if is_instance_valid(_charge_fx):
		_charge_fx.queue_free()
	_charge_fx = null


func _spend(cost: float) -> void:
	## gastar corta la recarga; si no queda para el hechizo basico, Halbert se agota
	mana = maxf(mana - cost, 0.0)
	_mana_idle = 0.0
	var basic := _slot_attack("b1")
	if MAGIC.exhaust and not exhausted and (mana <= 0.0 or (basic != null and mana < basic.mana_cost)):
		exhausted = true
		_mana_idle = MAGIC.regen_delay - MAGIC.exhausted_delay   # espera algo mayor antes de recargar
		hud.mana_exhausted()


func _update_mana(delta: float) -> void:
	_mana_idle += delta
	var regen := _mana_idle >= MAGIC.regen_delay and mana < MAGIC.max_mana
	if regen:
		mana = minf(mana + MAGIC.regen * delta, MAGIC.max_mana)
	if exhausted and mana >= MAGIC.recover_to:
		exhausted = false
		hud.mana_recovered()
	var afford := {}
	for e in hud.slots:
		var at: AttackData = e["attack"]
		afford[at.id] = not exhausted and mana >= at.mana_cost
	hud.update_cooldowns(cooldowns, afford)
	hud.set_mana(mana, MAGIC.max_mana, exhausted, MAGIC.recover_to / MAGIC.max_mana, regen)
	_update_tip(delta)


func _update_tip(delta: float) -> void:
	## punta del baculo: se apaga al lanzar y se enciende cuando el basico vuelve a estar listo; agotado, humea
	if not is_instance_valid(_tip_glow):
		_tip_glow = Vfx.glow_sprite(Color(0.8, 0.72, 1.0, 0.0), 50.0)
		fx.add_child(_tip_glow)
	var basic := _slot_attack("b1")
	if basic == null or player_dead:
		_tip_glow.visible = false
		return
	_tip_glow.visible = true
	_tip_glow.position = halbert.staff_tip()
	var ready: bool = not exhausted and cooldowns.get(basic.id, 0.0) <= 0.0 and mana >= basic.mana_cost
	var k := 0.0
	if not exhausted:
		k = 1.0 - clampf(cooldowns.get(basic.id, 0.0) / basic.cooldown, 0.0, 1.0)
	var want := (0.1 + 0.5 * k * k) if not ready else 0.85
	_tip_glow.modulate = Color(basic.color, lerpf(_tip_glow.modulate.a, want, minf(1.0, delta * 20.0)))
	if ready and not _tip_ready:
		var f := Vfx.glow_sprite(Color(basic.color, 0.9), 60.0)   # destello al estar listo
		f.position = _tip_glow.position
		fx.add_child(f)
		var tw := f.create_tween()
		tw.tween_property(f, "modulate:a", 0.0, 0.18)
		tw.tween_callback(f.queue_free)
	_tip_ready = ready
	if exhausted:
		_smoke_t -= delta
		if _smoke_t <= 0.0:
			_smoke_t = 0.12
			_puff(_tip_glow.position, Color(0.55, 0.55, 0.6, 0.75))


func _puff(at: Vector2, col: Color) -> void:
	var p := Vfx.glow_sprite(col, 34.0)
	p.material = null   # humo: mezcla normal, sin brillo
	p.position = at + Vector2(randf_range(-6, 6), 0)
	fx.add_child(p)
	var tw := p.create_tween().set_parallel()
	tw.tween_property(p, "position:y", p.position.y - 60.0, 0.6)
	tw.tween_property(p, "scale", p.scale * 1.8, 0.6)
	tw.tween_property(p, "modulate:a", 0.0, 0.6)
	tw.chain().tween_callback(p.queue_free)


func _fizzle(a: AttackData, no_mana: bool) -> void:
	## pulsar sin poder lanzar: nunca silencio. Sin magia: chispazo gris y sacudida de la barra; en
	## enfriamiento: sacudida del icono
	hud.cast_denied(a.id, no_mana)
	if not no_mana:
		return
	var tip := halbert.staff_tip()
	for i in 5:
		var sp := Vfx.glow_sprite(Color(0.7, 0.68, 0.78, 0.9), 12.0)
		sp.position = tip
		fx.add_child(sp)
		var d := Vector2.from_angle(randf() * TAU) * randf_range(20.0, 50.0)
		var tw := sp.create_tween().set_parallel()
		tw.tween_property(sp, "position", tip + d, 0.18)
		tw.tween_property(sp, "modulate:a", 0.0, 0.18)
		tw.chain().tween_callback(sp.queue_free)
	_puff(tip, Color(0.4, 0.4, 0.45, 0.6))


func _release_attack(a: AttackData) -> bool:
	## devuelve false si no se pudo lanzar (sin enfriamiento)
	match a.kind:
		&"projectile":
			var p := Projectile.new()
			p.setup(a, self, halbert.staff_tip(), halbert.fire_dir())
			fx.add_child(p)
		&"wall":
			var at := halbert.shoulder_global() + halbert.fire_dir() * minf(
					(pilot.aim_point() if pilot else world.get_global_mouse_position()).distance_to(halbert.shoulder_global()),
					PILLAR_RANGE * Side.PPU)
			var base: Variant = room.surface_below(at)
			if base == null:
				return false
			var pl := FrostPillar.new()
			pl.setup(a, self, base)
			pl.z_index = 1
			world.add_child(pl)
			barriers.append(pl)
		_:
			if Ajustes.texto_depuracion:
				Vfx.float_text(fx, halbert.position + Side.height(2.3), "%s: aún no en lateral" % a.display_name,
					Color(0.9, 0.85, 0.7), 24)
			cooldowns[a.id] = 1.0
			return false
	combat.soul += a.soul_delta
	halbert.cast_fx()
	(halbert.get_node("Disparo") as DisparoSonido).lanzar(a)
	var flash := Vfx.glow_sprite(Color(a.color, 0.9), 90.0)
	flash.position = halbert.staff_tip()
	fx.add_child(flash)
	var tw := flash.create_tween()
	tw.tween_property(flash, "modulate:a", 0.0, 0.15)
	tw.tween_callback(flash.queue_free)
	return true


func _update_attack(delta: float) -> void:
	## pulsar pone a Halbert en postura de disparo y soltar lanza. Los ataques con carga (Descarga) cargan desde que
	## se pulsa y salen al soltar, o al acabar la carga si se suelta antes. El piloto suelta en cuanto puede lanzar
	var locked := input_locked or frozen or player_dead
	var down := _slots_down()
	if locked:
		_cancel_charge()
		_queued_t = 0.0
		_held = ""
		_wait_up = pilot == null
	if _wait_up:   # un boton que venia pulsado de un dialogo o de la muerte no lanza al soltarlo
		_wait_up = locked or not down.is_empty()
		down = []
	var released := ""
	var pressed := ""
	if _held != "" and not _held in down:
		released = _held
		_held = ""
	if _held == "" and not down.is_empty():
		_held = down[0]
		pressed = _held
	if _charging:
		_update_charge(delta)
		released = ""
	elif pilot:
		released = ""   # ya lanzo mientras pulsaba
	var fresh := released if released != "" and not _charges(released) else pressed
	var slot := ""
	if released != "" and not _charges(released):
		slot = released
	elif _held != "" and _charging == null and (pilot != null or _charges(_held)):
		slot = _held
	var notice := slot != "" and slot == fresh   # avisa una vez por pulsacion, no cada fotograma
	# soltar justo antes de que acabe el enfriamiento: sale en cuanto este listo
	_queued_t = maxf(_queued_t - delta, 0.0)
	if slot == "" and _queued_t > 0.0 and _charging == null:
		slot = _queued
	# postura de disparo: con un ataque pulsado, cargando o a punto de salir; si no, el baculo va de baston
	halbert.attacking = (_held != "" and _slot_attack(_held) != null) or slot != "" or _charging != null or _pose_check
	var a := _slot_attack(slot) if slot != "" else null
	if a == null:
		return
	var cd: float = cooldowns.get(a.id, 0.0)
	if cd > 0.0:
		if notice and cd <= MAGIC.input_buffer:
			_queued = slot
			_queued_t = cd + 0.05
		elif notice:
			_fizzle(a, false)
	elif not halbert.aim_in_range():
		pass   # cursor demasiado atras: no lanza ni gasta (girarse es cosa del jugador)
	elif exhausted or mana < a.mana_cost:
		if notice:
			_fizzle(a, true)   # sin magia: chispazo fallido y la barra se sacude
	elif a.charge > 0.0:
		_queued_t = 0.0
		_start_charge(a, slot)
	elif _release_attack(a):
		_queued_t = 0.0
		cooldowns[a.id] = a.cooldown
		_spend(a.mana_cost)


func _charges(slot: String) -> bool:
	var a := _slot_attack(slot)
	return a != null and a.charge > 0.0


func _physics_process(delta: float) -> void:
	frame += 1
	if demo and OS.get_cmdline_user_args().has("--trace") and frame % 6 == 0 and frame > int(OS.get_environment("TR0")) and frame < int(OS.get_environment("TR1")):
		print("f", frame, " pos ", halbert.position.round(), " v ", halbert.velocity.round(), " suelo ", halbert.is_on_floor())
	if pilot:
		pilot.step(delta)
	for k in cooldowns.keys():
		cooldowns[k] = maxf(cooldowns[k] - delta, 0.0)
	if not demo:
		for i in WEAPON_KEYS.size():
			if _pressed(WEAPON_KEYS[i]) and i < owned.size():
				_toggle_weapon(owned[i])   # las teclas solo cubren las armas conseguidas
		if _pressed(KEY_R):
			get_tree().root.set_meta("desde_cero", true)   # empieza de nuevo; la partida sigue hasta el proximo altar
			get_tree().reload_current_scene()
			return
		if _pressed(KEY_TAB):
			hud.toggle_grimoire(combat.reactions, combat.grimoire)
		# depuracion del Alma: AvPag / RePag bajan / suben 10, F3 muestra el valor numerico
		if _pressed(KEY_PAGEDOWN):
			combat.soul -= 10.0
		if _pressed(KEY_PAGEUP):
			combat.soul += 10.0
		if _pressed(KEY_F3):
			hud.soul_bar.visible = not hud.soul_bar.visible
	_update_attack(delta)
	_update_mana(delta)
	if _invuln > 0.0:
		_invuln = maxf(_invuln - delta, 0.0)
		halbert.modulate.a = 0.45 if int(_invuln * 14.0) % 2 == 0 and _invuln > 0.0 else 1.0
	if player_dead:
		_dead_t -= delta
		if _dead_t <= 0.0:
			_respawn()
	hud.set_soul(combat.soul)
	halbert.soul = combat.soul


func _process(delta: float) -> void:
	if not demo:   # sin cursor al jugar (apunta el baculo); en los dialogos vuelve, para elegir respuesta
		var want := Input.MOUSE_MODE_VISIBLE if dialogue_active else Input.MOUSE_MODE_HIDDEN
		if Input.mouse_mode != want:
			Input.mouse_mode = want
	if camara and cam_override == Vector2.INF:
		camara.update(delta)   # Phantom Camera (scripts/camara.gd)
		return
	# camara antigua: sigue a Halbert con adelanto hacia donde mira, suavizada, dentro de la sala
	_look = move_toward(_look, halbert.facing * LOOK_AHEAD, 420.0 * delta)
	cam.position = halbert.position + Vector2(_look, -170)
	if cam_override != Vector2.INF:
		cam.position_smoothing_enabled = false
		cam.limit_smoothed = false
		_frame_room(Rect2(Vector2.ZERO, room.size_px()).grow(-Room.TILE * 3))
		cam.position = cam_override
		var n0 := level.room_at(cam_override + Vector2(0, 200))
		room.update_parallax(cam.get_screen_center_position(), Vector2(GAME_RES) * PX, level.region_px(n0), 0.0)
		return
	var region := Rect2()
	if level:
		var n := level.room_at(halbert.position)
		region = level.region_px(n)
		_frame_room(region)
		if level.in_arena(halbert.position):
			# arena: encuadre casi fijo, centrado en la fuente, que solo acompana un poco a Halbert
			var a := level.arena_rect()
			var c := Vector2(level.feet(level.data["devium"]).x, a.end.y - Vector2(GAME_RES).y * PX * 0.5 + Room.SUELO_VISTO * Room.TILE)
			var fx_: float = level.fight.focus_x(halbert.position.x) if level.fight else NAN
			cam.position = Vector2(lerpf(c.x, halbert.position.x, 0.3) if is_nan(fx_) else fx_, c.y)
	room.update_parallax(cam.get_screen_center_position(), Vector2(GAME_RES) * PX, region, delta)
	_shake = maxf(_shake - 40.0 * delta, 0.0)
	cam.offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * _shake


func _frame_room(r: Rect2) -> void:
	## nivel: la camara se queda dentro de la sala actual (con un tile de muro alrededor); si la sala es mas
	## pequena que la vista, la centra. Los limites cambian suavizados al pasar de una sala a otra.
	var g := room_limits(r)
	cam.limit_smoothed = true
	cam.limit_left = int(g.position.x)
	cam.limit_right = int(g.end.x)
	cam.limit_top = int(g.position.y)
	cam.limit_bottom = int(g.end.y)


func room_limits(r: Rect2) -> Rect2:
	## limites de la camara en una sala: la sala con muro alrededor (debajo, Room.SUELO_VISTO tiles de suelo, o hasta
	## la sala que tenga justo debajo, para no ensenarla), y al menos lo que mide la vista
	var view := Vector2(GAME_RES) * PX
	var under := Room.SUELO_VISTO * Room.TILE
	if level:
		for n in level.rooms:
			var o: Rect2 = level.region_px(n)
			if o.position.y >= r.end.y and o.position.x < r.end.x and o.end.x > r.position.x:
				under = minf(under, o.position.y - r.end.y)
	var g := r.grow_individual(Room.TILE * 3, Room.TILE, Room.TILE * 3, under)   # los pasos miden 3 tiles
	if g.size.x < view.x:
		g = Rect2(g.get_center().x - view.x * 0.5, g.position.y, view.x, g.size.y)
	if g.size.y < view.y:
		g = Rect2(g.position.x, g.end.y - view.y, g.size.x, view.y)   # pegada al suelo: sobra techo, no foso
	return g


func _add_mood() -> void:
	var cm := CanvasModulate.new()
	cm.color = level.ambiente() if level else Color(0.86, 0.82, 0.78)  # luz algo calida: paleta Castillo
	world.add_child(cm)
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
	# antorchas en el muro: luz calida y un resplandor
	var lights: Array = room.torch_positions().map(func(t): return t + Vector2(0, -24)) if level else \
			[Vector2(640, 800), Vector2(1216, 690), Vector2(1856, 820), Vector2(2620, 700), Vector2(3330, 330),
			Vector2(3800, 420)].map(func(t): return t + Vector2(0, LIFT * Room.TILE))
	if room.velas_nuevas:
		lights = []                  # cada llama de particulas lleva su luz (scenes/fx/llama.tscn)
	for p: Vector2 in lights:
		var l := PointLight2D.new()
		l.texture = tex
		l.color = Color(1.0, 0.62, 0.42)
		l.energy = 0.75
		l.texture_scale = 2.2
		l.position = p
		if level:
			level.suaviza_luz(l)     # mas suave en las salas con fondo frontal de prueba
		world.add_child(l)
		var g := Vfx.glow_sprite(Color(1.0, 0.55, 0.25, 0.55), 70.0)
		g.position = p
		g.z_index = -5
		world.add_child(g)


func _exit_tree() -> void:
	if demo:
		print("demo: fotograma ", frame, " halbert ", halbert.position, " daño ", combat.stats, " chispas de novicio ", bolts)
