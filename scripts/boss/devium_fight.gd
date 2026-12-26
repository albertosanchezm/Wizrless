class_name DeviumFight
extends Node2D
## Combate con Devium en el Patio de la Fuente (MVP 1 pasado a lateral). Todo es magia de Sal, nada cuerpo a cuerpo.
## Antes: sentado en la fuente, unas frases (se saltan con Intro y no se repiten al reintentar) y se levanta.
## Fase 1, Duda (100-60 %): lanzas en abanico, deslizamiento lateral y estalagmitas bajo Halbert.
## Fase 2, Conviccion (60-0 %): suelo helado, estalagmitas y carga (aturdido al chocar con la pared; deja un
## rastro de esquirlas detras). Los muros de cristal y las estatuas de cristal siguen en el codigo, fuera de los pesos.
## Reglas: un ataque cada vez, cada uno con su aviso; las estatuas no disparan durante las lanzas ni la carga;
## nunca el mismo ataque mas de max_repeat veces seguidas. Al final cae de rodillas y Halbert decide manteniendo
## pulsado: Perdonar (Q) o Rematar (E); se abre la grieta y al cruzarla acaba el nivel.
## Valores en data/bosses/devium.tres (BossData).

signal finished(choice: String)

enum {WAIT, INTRO, RISE, FIGHT, SHIFT, DEFEATED, DECIDED, ENDED}
const DATA := "res://data/bosses/devium.tres"
const LANCE_TEX := "res://assets/vfx/crystal/crystal_lance.png"
const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"
const FPS := {"idle": 5.0, "sit": 4.0, "sit_talk": 5.0, "float": 7.0, "cast": 10.0, "summon": 7.0, "rise": 6.0,
		"charge": 10.0, "stunned": 6.0, "kneel": 3.0, "hit": 10.0}
const ICE_COLOR := Color(0.55, 0.85, 1.0)
## Devium de hielo (tools/artgen/pixel/devium_hielo.py); en la fase 2 el hielo le crece (devium_hielo2)
const ICE_CHAR := "res://assets/characters/devium_hielo/"
const ICE_CHAR2 := "res://assets/characters/devium_hielo2/"
const AURA_COLD := Color(0.42, 0.55, 1.0, 0.35)
const T := 64.0
## nombre de cada ataque en el informe
const NAMES := {"lances": "lanzas", "slide": "deslizar", "walls": "muros", "ice": "hielo", "statues": "estatuas",
		"charge": "carga", "stalag": "estalagmitas"}
const STALAG_TEX := "res://assets/vfx/crystal/estalagmita_%d.png"
const CRACK_TEX := "res://assets/vfx/crystal/grieta.png"

var level: Level
var main: Node
var data: BossData
var boss: DeviumBoss
var state := WAIT
var phase := 1
var intro_seen := false
## frases y decision de Devium (Dialogue Manager); los pilotos siguen con los textos de BossData
var DIALOGO: DialogueResource:   # load (no preload): el importador .dialogue es del addon
	get:
		return load("res://data/dialogos/devium.dialogue")
var _asked := false
var choice := ""
var crack_open := false
var seat := Vector2.ZERO          # pies de Devium sentado en la fuente
var floor_y := 0.0
var x_min := 0.0
var x_max := 0.0
var fight_time := 0.0              # s de combate (sin intro ni decision)
var stats := {}                    # ataque -> {"usos", "aciertos", "dano"}
var damage_taken := 0.0
var walls: Array = []
var statues: Array = []
var stalags: Array = []
var lances: Array = []
var ice_t := 0.0                   # s que le quedan al suelo helado
var threat_lock := false           # lanzas o carga en curso: las estatuas esperan
var _t := 0.0
var _gap := 0.0
var _act := ""
var _act_t := 0.0
var _history: Array = []
var _ice_cd := 0.0
var _ice_warn := 0.0
var _talk: Node2D                  # bocadillos de la intro (se borran al saltarla)
var _line := 0
var _next_line := 0.0              # intro: cuando sale la siguiente frase
var _tele: Array = []              # avisos dibujados del ataque en curso
var _dirs: Array = []
var _slide_to := 0.0
var _charge_dir := 1.0
var _charge_hit := false
var _stun := 0.0
var _hold := {"spare": 0.0, "kill": 0.0}
var _rise_len := 0.9
var _aura: Sprite2D
var _frames1: SpriteFrames
var _frames2: SpriteFrames
var _breath: CPUParticles2D
var _breath_t := 0.0
var _brng := RandomNumberGenerator.new()   # el aliento no toca el azar del combate (pilotos)
var _mist: CPUParticles2D
var _ice_layer: Node2D
var _ice_tiles: Array[Sprite2D] = []
var _crack: Line2D
var _crack_glow: Sprite2D
var _shards: Texture2D


func setup(l: Level) -> void:
	level = l
	main = l.main
	data = load(DATA)


func _ready() -> void:
	_shards = load(SHARDS)
	var arena := level.arena_rect()
	floor_y = arena.end.y
	x_min = arena.position.x + 0.9 * T        # los escalones quedan fuera, al otro lado del muro y su puerta
	x_max = arena.end.x - 0.9 * T
	_plats.clear()
	for r in level.data.get("repisas_patio", []):
		_plats.append(Vector2(float(r[0]) * T, float(r[2]) * T))
	seat = level.feet(level.data["devium"])
	if Level.fountain_ornamental():
		# fuente rococo sin colision: sentado en el borde de la pila (posicion de guion); al levantarse baja al suelo
		seat.y = floor_y - Level.fountain_rim_px() * 4.0
	_talk = Node2D.new()
	_talk.z_index = 50
	add_child(_talk)
	_ice_layer = Node2D.new()
	_ice_layer.z_index = 1
	_ice_layer.modulate.a = 0.0
	add_child(_ice_layer)
	_build_ice()
	_build_crack()
	_spawn_boss()


func _spawn_boss() -> void:
	var ch := SideFrames.load_char(ICE_CHAR, "devium_hielo", FPS)
	_frames1 = ch["frames"]
	_frames2 = SideFrames.load_char(ICE_CHAR2, "devium_hielo2", FPS)["frames"]
	for an in ["rise", "cast", "summon", "hit"]:
		_frames2.set_animation_loop(an, false)
	boss = DeviumBoss.new()
	boss.setup(main, data, ch, seat, main.shell_tex, main.shell_pivot)
	boss.facing = -1.0
	boss.z_index = 1
	main.world.add_child(boss)
	main.enemies.append(boss)
	boss.defeated.connect(_on_defeated)
	_aura = Vfx.glow_sprite(AURA_COLD, 320.0)
	_aura.position = Vector2(0, -110)
	_aura.z_index = -1
	boss.add_child(_aura)
	_mist = CPUParticles2D.new()
	_mist.amount = 26
	_mist.lifetime = 1.6
	_mist.texture = Vfx.radial()
	_mist.material = Vfx.additive()
	_mist.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	_mist.emission_rect_extents = Vector2(70, 20)
	_mist.position = Vector2(0, -20)
	_mist.direction = Vector2(0, -1)
	_mist.spread = 25.0
	_mist.gravity = Vector2.ZERO
	_mist.initial_velocity_min = 40.0
	_mist.initial_velocity_max = 90.0
	_mist.scale_amount_min = 0.08
	_mist.scale_amount_max = 0.16
	_mist.color = Color(ICE_COLOR, 0.55)
	_mist.emitting = false
	boss.add_child(_mist)
	# aliento frio: bocanadas cortas delante de la capucha
	_breath = CPUParticles2D.new()
	_breath.amount = 10
	_breath.lifetime = 0.9
	_breath.one_shot = true
	_breath.explosiveness = 0.6
	_breath.texture = Vfx.radial()
	_breath.material = Vfx.additive()
	_breath.direction = Vector2(1, -0.15)
	_breath.spread = 18.0
	_breath.gravity = Vector2(0, -10)
	_breath.initial_velocity_min = 30.0
	_breath.initial_velocity_max = 60.0
	_breath.damping_min = 30.0
	_breath.damping_max = 50.0
	_breath.scale_amount_min = 0.06
	_breath.scale_amount_max = 0.12
	_breath.color = Color(0.8, 0.92, 1.0, 0.35)
	_breath.emitting = false
	_breath.z_index = 1
	boss.add_child(_breath)


# ---------------------------------------------------------------- consultas
func active() -> bool:
	return state in [INTRO, RISE, FIGHT, SHIFT, DEFEATED]


func grip_at(p: Vector2) -> float:
	## agarre del suelo para Halbert: el hielo solo cubre el suelo del patio (las repisas, a salvo); el rastro de la
	## carga, solo sus tramos
	if absf(p.y - floor_y) < 6.0:
		if ice_t > 0.0 and p.x > x_min - 0.9 * T and p.x >= _ice_lo and p.x <= _ice_hi:
			return data.ice_grip
	return 1.0


# ---------------------------------------------------------------- hielo del suelo (rastro y suelo helado)
## hoja de tools/artgen/pixel/hielo_suelo.py: 0-3 tramos, 4-7 agrietados, 8/9 extremos izq/der, 10/11 agrietados
const ICE_TEX := "res://assets/vfx/crystal/hielo_suelo.png"
const TRAIL_CELL := 64.0           # una casilla
var _trail := {}                   # casilla -> s que le quedan
var _trail_spr := {}               # casilla -> Sprite2D


func _ice_tile(c: int, parent: Node) -> Sprite2D:
	## una casilla de hielo sobre el suelo, casilla c (x = c * 64); el suelo cae en la fila 5 del cuadro (20 u)
	var s := Sprite2D.new()
	s.texture = load(ICE_TEX)
	s.hframes = 12
	s.centered = false
	s.position = Vector2(c * TRAIL_CELL, floor_y - 20.0)
	s.set_meta("v", posmod(c * 7 + 3, 4))
	s.frame = s.get_meta("v")
	parent.add_child(s)
	return s


static func ice_frame(v: int, left_end: bool, right_end: bool, cracked: bool) -> int:
	if left_end and not right_end:
		return 10 if cracked else 8
	if right_end and not left_end:
		return 11 if cracked else 9
	return v + (4 if cracked else 0)


# rastro de la carga: alfombra de esquirlas de hielo clavadas en el suelo recorrido (antes, suelo helado: la textura
# sigue en ICE_TEX). Asoman con aviso (escarcha que cruje) y no danan hasta que da tiempo a subir a una repisa o
# abrir hueco a disparos; luego danan al pisarlas. Se rompen con los disparos de Halbert, sin explotar
const ESQ_TEX := "res://assets/vfx/crystal/esquirlas_suelo.png"
var _armed := {}                   # casilla -> s que le quedan de aviso (0 = ya dana)


func trail_warn_for(c: int) -> float:
	## aviso de una casilla: data.charge_trail_warn como minimo, o lo que se tarda en subir a la repisa del patio mas
	## cercana desde ahi (medido con el salto y la carrera reales, tambien sobre hielo: tools/.../alcance), +0,15 s
	var x := (c + 0.5) * TRAIL_CELL
	var d := INF
	for r in _plats:
		d = minf(d, maxf(maxf(r.x - x, x - r.y), 0.0))
	if d == INF:
		return data.charge_trail_warn
	d /= T
	var t := 0.52 + maxf(d - 3.0, 0.0) * 0.17 + (0.2 if d > 3.25 else 0.0)
	return maxf(data.charge_trail_warn, t + 0.15)


var _plats: Array[Vector2] = []    # repisas del patio (x0, x1), en px de mundo


func _freeze_trail(from_x: float, to_x: float) -> void:
	## esquirlas en el suelo que recorre la carga, apareciendo a su paso; un tramo que ya tiene renueva su tiempo
	var a := int(floor(minf(from_x, to_x) / TRAIL_CELL))
	var b := int(floor(maxf(from_x, to_x) / TRAIL_CELL))
	for c in range(a, b + 1):
		var fresh := not _trail.has(c)
		_trail[c] = data.charge_trail_time
		if fresh:
			_armed[c] = trail_warn_for(c)
			var spr := Sprite2D.new()
			spr.texture = load(ESQ_TEX)
			spr.hframes = 12
			spr.centered = false
			spr.offset = Vector2(0, -32.0)      # el suelo en la fila de abajo
			spr.position = Vector2(c * TRAIL_CELL, floor_y + 4.0)
			spr.set_meta("v", posmod(c * 5 + 1, 4))
			spr.frame = spr.get_meta("v")
			spr.z_index = 1
			spr.scale = Vector2(1.0, 0.25)
			spr.modulate = Color(1.0, 1.0, 1.0, 0.6)
			add_child(spr)
			_trail_spr[c] = spr
			Vfx.shard_burst(main.fx_parent(), Vector2((c + 0.5) * TRAIL_CELL, floor_y), 0.0, _shards, 4, ICE_COLOR, 3,
					Vector2(0, -1), 0.35)


func trail_hit(p: Vector2, cells: int) -> bool:
	## un disparo de Halbert que da en las esquirlas (son bajas: solo al apuntar al suelo) limpia cells casillas
	## alrededor; el hueco es seguro hasta que vuelva a cargar por ahi. Sin explosion ni dano
	if p.y < floor_y - 26.0 or p.y > floor_y + 40.0:      # al apuntar a los pies el disparo nace ya dentro del suelo
		return false
	var c := int(floor(p.x / TRAIL_CELL))
	if not _trail.has(c):
		return false

	var lo := c - (cells - 1) / 2
	if cells % 2 == 0 and fmod(p.x, TRAIL_CELL) < TRAIL_CELL * 0.5:
		lo -= 1
	for k in range(lo, lo + cells):
		if _trail.has(k):
			var spr: Sprite2D = _trail_spr[k]
			Vfx.shard_burst(main.fx_parent(), Vector2((k + 0.5) * TRAIL_CELL, floor_y), 0.0, _shards, 4,
					Color(0.55, 1.0, 1.0), 4, Vector2(0, -1), 0.45)
			spr.queue_free()
			_trail.erase(k)
			_trail_spr.erase(k)
			_armed.erase(k)
			_stat("esquirlas", "rotas")
	return true


func _update_trail(delta: float) -> void:
	for c in _trail.keys():
		var left: float = _trail[c] - delta
		if left <= 0.0:
			_trail.erase(c)
			_armed.erase(c)
			_trail_spr[c].queue_free()
			_trail_spr.erase(c)
		else:
			_trail[c] = left
	var h: Node2D = main.halbert
	var hc := int(floor(h.position.x / TRAIL_CELL))
	var on_floor: bool = h.is_on_floor() and absf(h.position.y - floor_y) < 8.0
	for c in _trail.keys():
		var spr: Sprite2D = _trail_spr[c]
		var left: float = _trail[c]
		var w: float = _armed.get(c, 0.0)
		if w > 0.0:
			# asoman: escarcha que cruje y crece, todavia sin dano
			w -= delta
			_armed[c] = maxf(w, 0.0)
			var k := 1.0 - clampf(w / 0.8, 0.0, 1.0)
			spr.scale.y = 0.25 + 0.45 * k
			spr.modulate = Color(1.3, 1.3, 1.4, 0.55 + 0.25 * absf(sin(_t * 22.0 + c)))
			if randf() < delta * 6.0:
				Vfx.shard_burst(main.fx_parent(), Vector2((c + randf()) * TRAIL_CELL, floor_y), 0.0, _shards, 4,
						ICE_COLOR, 1, Vector2(0, -1), 0.25)
			if w <= 0.0:
				spr.scale.y = 1.0
				spr.modulate = Color.WHITE
		# el ultimo segundo se agrietan y se deshacen
		spr.frame = ice_frame(spr.get_meta("v"), not _trail.has(c - 1), not _trail.has(c + 1), left < 1.0)
		if left < 1.0:
			spr.modulate.a = clampf(left * 1.6, 0.0, 1.0)
	# dano al pisarlas (casilla armada bajo los pies, +-12 de ancho del cuerpo); empujon pequeno hacia arriba
	if on_floor and state == FIGHT:
		for c in [hc, int(floor((h.position.x - 12.0) / TRAIL_CELL)), int(floor((h.position.x + 12.0) / TRAIL_CELL))]:
			if _trail.has(c) and _armed.get(c, 0.0) <= 0.0 and _trail[c] > 0.15:
				hurt("esquirlas", data.charge_trail_damage, Vector2(0.0, -1.0))
				break


func _clear_trail() -> void:
	for r in _trail_spr.values():
		r.queue_free()
	_trail.clear()
	_trail_spr.clear()
	_armed.clear()


func focus_x(hx: float) -> float:
	## camara del patio: entre Halbert y Devium, sin perder a Halbert de vista
	if not active() or not is_instance_valid(boss):
		return NAN
	var mid := (hx + boss.position.x) * 0.5
	return clampf(mid, hx - 1000.0, hx + 1000.0)


func ground_y(x: float) -> float:
	var s: Variant = main.room.surface_below(Vector2(x, floor_y - 2.0 * T - 1.0), 4.0 * T)
	return floor_y if s == null else s.y


func _stat(kind: String, key: String, v := 1.0) -> void:
	if not stats.has(kind):
		stats[kind] = {"usos": 0, "aciertos": 0, "dano": 0.0}
	stats[kind][key] = stats[kind].get(key, 0) + v


var _blast_hit := {}               # grupos de estalagmitas cuya explosion ya ha danado a Halbert
var _grace := {}                   # grupo -> Vector2(lo, hi): brotaron con Halbert dentro; no le danan al tocarlas
                                   # hasta que sale de su tramo (el golpe al brotar ya conto)


func stalag_grace(st: Node2D, feet: Vector2) -> bool:
	if not _grace.has(st.group):
		return false
	var span: Vector2 = _grace[st.group]
	if feet.x > span.x and feet.x < span.y:
		return true
	_grace.erase(st.group)
	return false


func _grace_start(group: int, feet: Vector2) -> void:
	## al brotar un grupo: si Halbert queda dentro de su tramo, no le danan al tocarlas mientras sale
	if _grace.has(group):
		return
	var xs := stalags.filter(func(o): return is_instance_valid(o) and o.group == group).map(func(o): return o.position.x)
	if xs.is_empty():
		return
	var lo: float = xs.min() - 64.0   # mas que el alcance del contacto: perdona hasta que esta del todo fuera
	var hi: float = xs.max() + 64.0
	if feet.x > lo and feet.x < hi and floor_y - feet.y < 130.0:
		_grace[group] = Vector2(lo, hi)


func stalag_push(st: Node2D, feet: Vector2) -> Vector2:
	## empujon al tocar una estalagmita: hacia fuera, nunca hacia otra en pie (entonces solo hacia arriba)
	var sx := signf(feet.x - st.position.x)
	if sx == 0.0:
		sx = -signf(boss.position.x - feet.x) if boss.position.x != feet.x else 1.0
	for o in stalags:
		if o != st and is_instance_valid(o) and o._up and signf(o.position.x - feet.x) == sx \
				and absf(o.position.x - feet.x) < 1.6 * T:
			return Vector2(0.0, -1.0)
	return Vector2(sx, -0.6)


func shard_at(p: Vector2, r := 0.0) -> Node:
	## dardo destructible de Devium que choca con un proyectil de Halbert (radio r) en p: toda la esquirla, de la
	## punta a la cola, con algo de margen para que apuntar a uno que viene de frente sea fiable
	for l in lances:
		if not is_instance_valid(l) or not l.destructible:
			continue
		var tail: Vector2 = l.position - l.dir * 60.0 * l.size
		var seg: Vector2 = l.position - tail
		var k := clampf((p - tail).dot(seg) / maxf(seg.length_squared(), 1.0), 0.0, 1.0)
		if p.distance_to(tail + seg * k) < 20.0 * l.size + r * 0.6:
			return l
	return null


func hurt(kind: String, dmg: float, dir: Vector2) -> void:
	var before: float = main.player_hp
	main.hurt_player(dmg, dir)
	if main.player_hp < before:
		if OS.get_environment("DEV_TRAZA") != "":
			var h: Node2D = main.halbert
			print("golpe %.2f: %s %d | halbert x %.0f y %.0f v (%.0f, %.0f) | act '%s' t %.2f | picas %s" % [fight_time, kind,
					int(dmg), h.position.x, floor_y - h.position.y, h.velocity.x, h.velocity.y, _act, _act_t,
					str(stalags.map(func(o): return "%.0f%s%.1f" % [o.position.x, "^" if o._up else "~", o.life_left()]))])
		_stat(kind, "aciertos")
		_stat(kind, "dano", before - main.player_hp)
		damage_taken += before - main.player_hp


# ---------------------------------------------------------------- arranque, muerte y reinicio
func on_arena_entered() -> void:
	if state != WAIT:
		return
	if intro_seen:
		_start_rise(false)
		return
	intro_seen = true
	state = INTRO
	_t = 0.0
	_line = -1
	_next_line = 0.0
	boss.sprite.play("sit_talk")
	# la intro va en el cuadro de dialogo (tambien con pilotos); al cerrarlo Devium se levanta. No se repite.
	main.dialogo.start(DIALOGO, "intro", [], true, boss, "Devium")
	main.dialogo.finished.connect(func(_c): _start_rise(true), CONNECT_ONE_SHOT)


func reset() -> void:
	## Halbert ha muerto: el jefe vuelve a la fuente con la vida llena (la intro no se repite)
	if state in [DECIDED, ENDED] or boss == null:
		return
	_clear_field()
	for c in _talk.get_children():
		c.queue_free()
	main.hud.show_hint("")
	main.hud.hide_boss()
	main.hud.show_decision(false)
	main.input_locked = false
	phase = 1
	_act = ""
	_history.clear()
	boss.hp = boss.max_hp
	# si un golpe en vuelo le derribo despues de morir Halbert, vuelve al combate (no queda fuera de el)
	boss.dead = false
	boss.status.clear_all()
	boss.invulnerable = true
	boss.damage_mult = 1.0
	boss.position = seat
	boss.facing = -1.0
	boss.sprite.self_modulate = data.tint
	boss.sprite.position = Vector2.ZERO
	_set_frames(_frames1)
	boss.sprite.play("sit")
	_aura.modulate = Color.WHITE
	_mist.emitting = false
	state = WAIT


func restore(k: String) -> void:
	## partida guardada con Devium ya vencido: sin jefe y con la grieta abierta
	choice = k
	state = DECIDED
	intro_seen = true
	crack_open = true
	_clear_trail()
	_remove_boss()


func restart_for_test() -> void:
	## pilotos: combate nuevo tras una decision (vuelve Devium a la fuente; la intro ya vista no se repite)
	_clear_field()
	if not is_instance_valid(boss) or boss.dead:
		if is_instance_valid(boss):
			main.enemies.erase(boss)
			boss.queue_free()
		_spawn_boss()
	state = WAIT
	reset()
	boss.modulate.a = 1.0
	crack_open = false
	_crack.width = 6.0
	_crack.default_color = Color(0.45, 0.75, 1.0, 0.55)
	_crack_glow.modulate.a = 0.0
	choice = ""
	fight_time = 0.0
	stats.clear()
	damage_taken = 0.0
	_ice_cd = 0.0
	main.input_locked = false
	level.arena_closed = false
	level.boss_fight_active = false


func _clear_field() -> void:
	for w in walls:
		if is_instance_valid(w):
			w.shatter()
	walls.clear()
	for s in statues:
		if is_instance_valid(s) and not s.dead:
			main.enemies.erase(s)
			s.queue_free()
	statues.clear()
	for st in stalags.duplicate():
		if is_instance_valid(st):
			st.shatter()
	stalags.clear()
	for l in lances:
		if is_instance_valid(l):
			l.queue_free()
	lances.clear()
	_clear_tele()
	ice_t = 0.0
	_ice_warn = 0.0
	_clear_trail()
	threat_lock = false
	if boss:
		boss.shell.visible = false


func _start_rise(with_line: bool) -> void:
	state = RISE
	_t = 0.0
	for c in _talk.get_children():
		c.queue_free()
	main.hud.show_hint("")
	boss.sprite.play("rise")
	if main.camara:
		main.camara.acercar(boss)   # acercamiento breve al levantarse
	_rise_len = 0.9
	if with_line and data.rise_line != "":
		_rise_len = data.read_time(data.rise_line) + 0.3
		_say_cue("levantarse", data.rise_line, 3.0)


## frase de Devium: bocadillo sobre el, el tiempo de leerla (BossData.read_time) y con letra mayor
func _say(text: String, above: float) -> float:
	var life := data.read_time(text)
	Vfx.speech_bubble(_talk, boss.position + Side.height(above), text, life, data.line_font)
	return life


func _say_cue(cue: String, _fallback: String, above: float) -> void:
	## frase corta en pleno combate: bocadillo con el texto de devium.dialogue (no para el juego)
	_say(await Dialogo.line_text(DIALOGO, cue, [main.dialogo.estado]), above)


func _skip_pressed() -> bool:
	return main.pilot.skip_intro() if main.pilot else (main.pressed_key(KEY_ENTER) or main.pressed_key(KEY_KP_ENTER))


# ---------------------------------------------------------------- bucle
var paused := false                # pilotos: el combate espera


func _physics_process(delta: float) -> void:
	if paused:
		return
	_t += delta
	_update_breath(delta)
	_update_ice(delta)
	_update_trail(delta)
	_update_crack(delta)
	if state == DECIDED:
		# tras la decision (rematado, Devium ya no existe): cruzar la grieta acaba el nivel
		if crack_open and main.halbert.position.x > level.feet(level.data["grieta"]).x - T * 1.6:
			state = ENDED
			finished.emit(choice)
			level.on_level_finished(choice)
		return
	if not is_instance_valid(boss):
		return
	match state:
		INTRO:
			_intro(delta)
		RISE:
			# la frase al levantarse tambien se salta (no con la misma pulsacion que cerro la intro)
			if _rise_len > 0.9 and _t > 0.3 and _skip_pressed():
				_rise_len = 0.9
				for c in _talk.get_children():
					c.queue_free()
			# del borde de la fuente al suelo, flotando, mientras se levanta (sin salto brusco)
			var gy := ground_y(boss.position.x)
			if boss.position.y < gy:
				var k := clampf((_t - 0.15) / maxf(minf(_rise_len, 1.2) - 0.15, 0.1), 0.0, 1.0)
				boss.position.y = lerpf(seat.y, gy, k * k * (3.0 - 2.0 * k))
			if _t > _rise_len:
				boss.position.y = gy
				state = FIGHT
				boss.invulnerable = false
				boss.sprite.play("idle")
				_gap = 0.6
				main.hud.show_boss(data.display_name, data.phase2_at)
		FIGHT:
			fight_time += delta
			_fight(delta)
		SHIFT:
			fight_time += delta
			if _t > data.phase_shift_time:
				state = FIGHT
				boss.invulnerable = false
				_gap = 0.4
		DEFEATED:
			_decide(delta)
	if state in [FIGHT, SHIFT, RISE]:
		main.hud.set_boss(boss.hp / boss.max_hp)
		_hover()


func _intro(_delta: float) -> void:
	pass   # la intro la lleva el cuadro de dialogo (on_arena_entered); un unico camino, pilotos incluidos


func _hover() -> void:
	if boss.sprite.animation in ["sit", "sit_talk", "kneel", "rise", "stunned"]:
		boss.sprite.position.y = 0.0
	else:
		boss.sprite.position.y = -10.0 + sin(_t * 2.6) * 5.0


func _face_halbert() -> void:
	var dx: float = main.halbert.position.x - boss.position.x
	if absf(dx) > 8.0:
		boss.facing = signf(dx)


# ---------------------------------------------------------------- combate
func _fight(delta: float) -> void:
	if phase == 1 and boss.hp <= boss.max_hp * data.phase2_at:
		_phase_shift()
		return
	if boss.status.is_rooted():
		return              # inmovil: todo espera (la coraza de cristal ya lo muestra)
	if _act == "":
		_face_halbert()
		boss.position.y = ground_y(boss.position.x)
		_gap -= delta
		if _gap <= 0.0:
			_start(_pick())
		return
	_act_t += delta
	match _act:
		"lances":
			_do_lances()
		"slide":
			_do_slide(delta)
		"walls":
			_do_walls()
		"ice":
			_do_ice()
		"statues":
			_do_statues()
		"stalag":
			_do_stalag()
		"charge":
			_do_charge(delta)


func halbert_up() -> bool:
	return floor_y - main.halbert.position.y > 1.5 * T and main.halbert.is_on_floor()


func _pick() -> String:
	var w: Dictionary = data.weights_phase1 if phase == 1 else data.weights_phase2
	var opts := {}
	for k in w:
		if _history.size() >= data.max_repeat and _history.slice(-data.max_repeat).all(func(a): return a == k):
			continue
		if k == "walls" and not walls.is_empty():
			continue
		if k == "statues" and statues.any(func(s): return is_instance_valid(s) and not s.dead):
			continue
		# sin acumularse: hasta que se deshagan las de la hilera anterior
		if k == "stalag" and not stalags.is_empty():
			continue
		if k == "ice" and (_ice_cd > 0.0 or ice_t > 0.0):
			continue
		if k == "slide" and _history.size() > 0 and _history[-1] == "slide":
			continue
		# Halbert en una repisa: estalagmitas y carga no le llegan; que no sea un refugio perfecto (mas dardos)
		if halbert_up() and k in ["stalag", "charge", "slide"]:
			continue
		# la carga solo de lejos: si Halbert esta encima no hay tiempo de leer el aviso
		if k == "charge" and absf(main.halbert.position.x - boss.position.x) < 5.0 * T:
			continue
		opts[k] = float(w[k]) * (2.0 if halbert_up() and k == "lances" else 1.0)
	var total := 0.0
	for k in opts:
		total += opts[k]
	var r := randf() * total
	for k in opts:
		r -= opts[k]
		if r <= 0.0:
			return k
	return "lances"


func _start(kind: String) -> void:
	_act = kind
	_act_t = 0.0
	_history.append(kind)
	if _history.size() > 6:
		_history.pop_front()
	_stat(NAMES[kind], "veces")
	match kind:
		"lances":
			threat_lock = true
			_face_halbert()
			boss.sprite.play("cast")
			var tip := _tip()
			var aim: Vector2 = (main.halbert.position + Side.height(1.0) - tip).normalized()
			_dirs.clear()
			var n := data.lance_count if phase == 1 else data.lance_count_phase2
			for i in n:
				var a := deg_to_rad(data.lance_spread_deg) * (i - (n - 1) * 0.5)
				_dirs.append(aim.rotated(a))
			# sin lineas de trayectoria: el aviso es el gesto de lanzar y el brillo del baculo, que crece y late
			# hasta el disparo, con una punta de hielo formandose en cada direccion
			var g := Vfx.glow_sprite(Color(ICE_COLOR, 0.9), 120.0)
			g.position = tip
			g.set_meta("crece", g.scale)
			g.scale *= 0.35
			add_child(g)
			_tele.append(g)
			for d in _dirs:
				var shard := Vfx.glow_sprite(Color(0.85, 0.97, 1.0, 0.0), 44.0)
				shard.position = tip + d * 96.0
				shard.set_meta("crece", shard.scale)
				shard.scale *= 0.35
				add_child(shard)
				_tele.append(shard)
		"slide":
			_slide_to = _slide_target()
			boss.sprite.play("float")
			boss.facing = signf(_slide_to - boss.position.x)
		"walls":
			boss.sprite.play("summon")
			for x in _wall_spots():
				var c := _floor_mark(x, ICE_COLOR, 110.0)
				c.set_meta("x", x)
		"ice":
			boss.sprite.play("summon")
			_ice_warn = data.ice_telegraph
			_pick_ice_span()
			_mist.emitting = true
		"stalag":
			# clava el baculo (el golpe al suelo de "summon") y la hilera brota desde el hacia Halbert
			_face_halbert()
			boss.sprite.play("summon")
			_stalag_end = data.stalag_warn
			_stalag_group += 1
			var spots := _stalag_spots()
			for i in spots.size():
				var x: float = spots[i]
				var st := Stalagmite.new()
				st.fight = self
				st.group = _stalag_group
				st.delay = 0.0           # todas a la vez, stalag_warn s despues de marcarse
				# las de los extremos, la forma mas baja (3): el grupo en pie se salta mejor
				st.form = 3 if (i == 0 or i == spots.size() - 1) and spots.size() > 2 else [1, 2, 4][randi() % 3]
				st.position = Vector2(x, ground_y(x))
				main.world.add_child(st)
				stalags.append(st)
			_chain_plan(spots)
		"statues":
			boss.sprite.play("summon")
			for x in _statue_spots():
				var c := _floor_mark(x, Color(0.75, 0.9, 1.0), 70.0)
				c.set_meta("x", x)
		"charge":
			threat_lock = true
			_charge_dir = signf(main.halbert.position.x - boss.position.x)
			if _charge_dir == 0.0:
				_charge_dir = 1.0 if boss.position.x < (x_min + x_max) * 0.5 else -1.0
			boss.facing = _charge_dir
			_charge_hit = false
			_stun = 0.0
			boss.sprite.play("charge")
			boss.shell.visible = true
			boss.shell.scale = Vector2(0.3, 0.2)
			boss.shell.create_tween().tween_property(boss.shell, "scale", Vector2(1.05, 0.95), data.charge_telegraph)
			# flecha en el suelo hacia donde va a cruzar
			var end := x_max if _charge_dir > 0.0 else x_min
			var l := Line2D.new()
			l.points = PackedVector2Array([Vector2(boss.position.x, floor_y - 6.0), Vector2(end, floor_y - 6.0)])
			l.width = 16.0
			l.default_color = Color(1.0, 0.45, 0.4, 0.0)
			l.material = Vfx.additive()
			l.z_index = 3
			add_child(l)
			_tele.append(l)
			main.shake(3.0)


func _end_act() -> void:
	_act = ""
	_clear_tele()
	threat_lock = false
	var g: Vector2 = data.gap_phase1 if phase == 1 else data.gap_phase2
	_gap = randf_range(g.x, g.y)
	if boss.sprite.animation != "idle":
		boss.sprite.play("idle")


func _clear_tele() -> void:
	for n in _tele:
		if is_instance_valid(n):
			n.queue_free()
	_tele.clear()


func _tip() -> Vector2:
	return boss.position + Vector2(boss.cast_tip.x * boss.facing, boss.cast_tip.y) + boss.sprite.position


func _pulse_tele(k: float) -> void:
	for n in _tele:
		if n is Line2D:
			n.default_color.a = 0.25 + 0.55 * k * (0.6 + 0.4 * sin(_act_t * 30.0))
		elif n is Node2D and n.has_meta("crece"):
			n.scale = n.get_meta("crece") * (0.35 + 0.95 * k)
			n.modulate.a = (0.35 + 0.65 * k) * (0.75 + 0.25 * sin(_act_t * 30.0))


# lanzas en abanico: aviso de 0,7 s (gesto y brillo del baculo, sin lineas) y luego las lanzas
func _do_lances() -> void:
	if _act_t < data.lance_telegraph:
		_pulse_tele(_act_t / data.lance_telegraph)
		return
	if not _dirs.is_empty():
		var tip := _tip()
		for d in _dirs:
			_fire(tip, d, data.lance_speed, data.lance_damage, "lanzas")
		_dirs.clear()
		_clear_tele()
		main.shake(2.0)
	if _act_t > data.lance_telegraph + 0.35:
		_end_act()


func _fire(from: Vector2, d: Vector2, speed_u: float, dmg: float, kind: String, scale := 1.0) -> void:
	var l := Lance.new()
	l.fight = self
	l.position = from
	l.dir = d.normalized()
	l.speed = speed_u * Side.PPU
	l.damage = dmg
	l.kind = kind
	l.size = scale
	l.destructible = data.lance_destructible and kind in ["lanzas", "encadenado"]
	main.fx_parent().add_child(l)
	lances.append(l)
	_stat(kind, "usos")


# deslizamiento: se recoloca sobre escarcha, sin hacer dano
func _slide_target() -> float:
	var hx: float = main.halbert.position.x
	var best := boss.position.x
	var best_s := -INF
	for i in 14:
		var x := randf_range(x_min, x_max)
		var d := absf(x - boss.position.x) / T
		if d < data.slide_tiles.x or d > data.slide_tiles.y:
			continue
		if _wall_between(boss.position.x, x):
			continue
		var s := minf(absf(x - hx) / T, 12.0) + randf() * 2.0
		if absf(x - hx) < 5.0 * T:
			s -= 20.0
		if s > best_s:
			best_s = s
			best = x
	return best


func _wall_between(a: float, b: float) -> bool:
	for w in walls:
		if is_instance_valid(w) and w.position.x > minf(a, b) - 60.0 and w.position.x < maxf(a, b) + 60.0:
			return true
	return false


func _do_slide(delta: float) -> void:
	var sp: float = data.slide_speed * Side.PPU * maxf(boss.status.speed_multiplier(), 0.4)
	var x := move_toward(boss.position.x, _slide_to, sp * delta)
	boss.position = Vector2(x, ground_y(x))
	if int(_act_t * 30.0) % 2 == 0:
		var f := Vfx.glow_sprite(Color(ICE_COLOR, 0.55), 80.0)
		f.position = Vector2(x, boss.position.y - 8.0)
		f.scale = Vector2(1.6, 0.4)
		main.fx_parent().add_child(f)
		var tw := f.create_tween()
		tw.tween_property(f, "modulate:a", 0.0, 0.8)
		tw.tween_callback(f.queue_free)
	if is_equal_approx(x, _slide_to) or _act_t > 2.5:
		_end_act()


# muros de cristal: dos pilares que parten la sala (se rompen a golpes y sirven de plataforma)
func _wall_spots() -> Array:
	var out := []
	var hx: float = main.halbert.position.x
	for k in data.wall_count:
		var x := lerpf(x_min, x_max, float(k + 1) / float(data.wall_count + 1))
		x = floor(x / T) * T + T * 0.5
		var tries := 0
		while tries < 8 and (absf(x - hx) < 1.8 * T or absf(x - boss.position.x) < 1.6 * T or _on_fountain(x)):
			x += (2.0 * T) * (1.0 if x > hx else -1.0)
			tries += 1
		out.append(clampf(x, x_min + T, x_max - T))
	return out


func _on_fountain(x: float) -> bool:
	return ground_y(x) < floor_y - 4.0


func _floor_mark(x: float, col: Color, w: float) -> Sprite2D:
	var g := Vfx.glow_sprite(Color(col, 0.0), w)
	g.position = Vector2(x, ground_y(x) - 6.0)
	g.scale = Vector2(1.8, 0.45)
	g.z_index = 3
	add_child(g)
	_tele.append(g)
	return g


func _do_walls() -> void:
	if _act_t < data.wall_telegraph:
		for n in _tele:
			n.modulate.a = 0.4 + 0.6 * absf(sin(_act_t * 18.0))
		return
	if not _tele.is_empty():
		for n in _tele:
			var x: float = n.get_meta("x")
			# nunca encima de Halbert: si se ha puesto ahi, el muro no sale
			if absf(main.halbert.position.x - x) < 1.2 * T and main.halbert.position.y > floor_y - 3.0 * T:
				continue
			var w := CrystalWall.new()
			w.fight = self
			w.hp = data.wall_hp
			w.lifetime = data.wall_lifetime
			w.position = Vector2(x, ground_y(x))
			w.z_index = 1
			main.world.add_child(w)
			main.barriers.append(w)
			walls.append(w)
			_stat("muros", "usos")
		_clear_tele()
	if _act_t > data.wall_telegraph + 0.4:
		_end_act()


# suelo helado: aviso de 1 s y el suelo del patio resbala unos 6 s
func _do_ice() -> void:
	if _act_t > data.ice_telegraph + 0.2:
		_end_act()


func _update_ice(delta: float) -> void:
	_ice_cd = maxf(_ice_cd - delta, 0.0)
	if _ice_warn > 0.0:
		_ice_warn -= delta
		_ice_layer.modulate.a = 0.25 + 0.4 * absf(sin(_t * 14.0))
		_ice_crack(false)
		if _ice_warn <= 0.0:
			ice_t = data.ice_time
			_ice_cd = data.ice_cooldown
			_mist.emitting = phase == 2
			_stat("hielo", "usos")
			main.shake(3.0)
	elif ice_t > 0.0:
		ice_t -= delta
		# el ultimo segundo se agrieta y se va deshaciendo
		_ice_crack(ice_t < 1.0)
		_ice_layer.modulate.a = 1.0 if ice_t > 1.0 else clampf(ice_t * 1.6, 0.0, 1.0)
		if ice_t <= 0.0:
			_ice_layer.modulate.a = 0.0
	else:
		_ice_layer.modulate.a = 0.0


func _build_ice(lo := -INF, hi := INF) -> void:
	## capa de hielo sobre el suelo del patio (entre lo y hi), casilla a casilla con la textura del rastro; sin la
	## fuente (si es solida): se ve (y resbala) solo donde hay suelo
	for n in _ice_layer.get_children():
		n.queue_free()
	_ice_tiles.clear()
	var a := int(floor(maxf(x_min - 0.9 * T, lo) / TRAIL_CELL))
	var b := int(floor(minf(x_max + T, hi) / TRAIL_CELL))
	var cells := []
	for c in range(a, b + 1):
		if not _on_fountain_static((c + 0.5) * TRAIL_CELL):
			cells.append(c)
	for c in cells:
		var spr := _ice_tile(c, _ice_layer)
		spr.set_meta("l", not cells.has(c - 1))
		spr.set_meta("r", not cells.has(c + 1))
		spr.frame = ice_frame(spr.get_meta("v"), spr.get_meta("l"), spr.get_meta("r"), false)
		_ice_tiles.append(spr)


var _ice_lo := -INF
var _ice_hi := INF
var trail_on_ice := 0.0            # casilla-segundos de rastro sobre suelo ya helado / en total (medida)
var trail_total := 0.0


func _pick_ice_span() -> void:
	## suelo helado: solo una parte del patio (ice_fraction; 1 = todo), pegada al lado donde esta Halbert. Si ese
	## lado ya esta muy helado por un rastro reciente de la carga, el otro, para que el rastro siga contando
	var a := x_min - 0.9 * T
	var b := x_max + T
	var w := (b - a) * clampf(data.ice_fraction, 0.0, 1.0)
	if w >= b - a - 1.0:
		_ice_lo = -INF
		_ice_hi = INF
	else:
		var left: bool = main.halbert.position.x < (a + b) * 0.5
		if _trail_cover(a, a + w) > 0.5 and left or _trail_cover(b - w, b) > 0.5 and not left:
			left = not left
		_ice_lo = a if left else b - w
		_ice_hi = _ice_lo + w
	_build_ice(_ice_lo, _ice_hi)


func _trail_cover(lo: float, hi: float) -> float:
	## parte de [lo, hi] cubierta por rastro al que le quedan mas de 3 s
	var n := 0
	var tot := 0
	for c in range(int(floor(lo / TRAIL_CELL)), int(floor(hi / TRAIL_CELL)) + 1):
		tot += 1
		if _trail.get(c, 0.0) > 3.0:
			n += 1
	return float(n) / maxf(tot, 1.0)


func _ice_crack(on: bool) -> void:
	for spr in _ice_tiles:
		spr.frame = ice_frame(spr.get_meta("v"), spr.get_meta("l"), spr.get_meta("r"), on)


func _on_fountain_static(x: float) -> bool:
	return main.room.solid_at(Vector2(x, floor_y - 8.0))


# estalagmitas: hilera desde Devium hacia Halbert (fase 2: a los dos lados), una tras otra, cada una con su grieta
var _stalag_end := 0.0


func _stalag_spots() -> Array:
	## grupo centrado donde esta Halbert ahora (fijo: no le persigue). Lo que cae fuera del patio o encima de una
	## estalagmita que sigue en pie no sale. Junto a la pared del fondo no deja un hueco estrecho (le encerraria
	## contra la pared y la explosion): si el hueco no deja salir del radio, el grupo se arrima a la pared
	var hx: float = main.halbert.position.x
	var n := data.stalag_count_phase1 if phase == 1 else data.stalag_count_phase2
	var sp := (data.stalag_spacing if phase == 1 else data.stalag_spacing_phase2) * T
	var wall_r := x_max + 0.9 * T
	var lim_r := x_max - 0.3 * T
	var right_end := hx + (n - 1) * 0.5 * sp
	var pocket := wall_r - right_end
	var shift := 0.0
	if pocket > 0.0 and pocket < data.stalag_blast_radius * T + 64.0:
		shift = lim_r - right_end         # sin hueco: la del extremo, pegada a la pared
	var left_end := hx - (n - 1) * 0.5 * sp
	pocket = left_end - (x_min - 0.9 * T)
	if pocket > 0.0 and pocket < data.stalag_blast_radius * T + 64.0:
		shift = x_min + 0.3 * T - left_end         # lo mismo junto al muro de la entrada
	var out := []
	for i in n:
		var x: float = hx + shift + (float(i) - (n - 1) * 0.5) * sp
		if x < x_min + 0.3 * T - 1.0 or x > lim_r + 1.0:
			continue
		if walls.any(func(w): return is_instance_valid(w) and absf(w.position.x - x) < 1.2 * T):
			continue
		if stalags.any(func(o): return is_instance_valid(o) and absf(o.position.x - x) < sp * 0.8):
			continue
		if out.size() < data.stalag_max:
			out.append(x)
	return out


# dardos encadenados (fase 2): tras marcar las estalagmitas, Devium lanza hacia los dos bordes del grupo, para que
# lleguen cuando Halbert sale (saltarlos al salir es la respuesta); no siempre, para que no sea mecanico
var _stalag_group := 0
var _chain_t := -1.0
var _chain_dirs: Array = []


func _chain_plan(spots: Array) -> void:
	_chain_t = -1.0
	_chain_dirs.clear()
	if phase != 2 or spots.size() < 2 or randf() > data.stalag_chain_chance:
		return
	_face_halbert()
	var tip := _tip()
	var speed := data.lance_speed * Side.PPU
	var far := 0.0
	# solo el borde del lado de Devium (y un poco mas alla): un dardo hacia el otro borde cruzaria el grupo a la
	# altura del cuerpo antes de que Halbert pueda salir. Salir por el lado lejano queda siempre libre
	var toward := signf(boss.position.x - main.halbert.position.x)
	var near := float(spots.max()) + 0.9 * T if toward > 0.0 else float(spots.min()) - 0.9 * T
	for x in [near, near + toward * 1.5 * T]:
		if x < x_min - 0.5 * T or x > x_max + 0.5 * T:
			continue
		var target := Vector2(x, floor_y) + Side.height(1.0)
		var d := target - tip
		if signf(d.x) != boss.facing and absf(d.x) > 0.5 * T:
			continue                      # detras de Devium: no lanza hacia atras
		if d.length() > 12.0 * T:
			continue                      # muy lejos: llegaria tarde y sin sentido
		# cada dardo sale a su momento: que llegue a su borde hacia stalag_chain_arrive; nunca antes de 0,45 s
		# (gesto legible) ni tan tarde que venga cuando Halbert ya esta lejos
		_chain_dirs.append([clampf(data.stalag_chain_arrive - d.length() / speed, 0.45, 0.95), d.normalized()])
		far = maxf(far, d.length())
	if _chain_dirs.is_empty():
		return
	_chain_dirs.sort_custom(func(p, q): return p[0] < q[0])
	_chain_t = _chain_dirs[0][0]
	if OS.get_environment("DEV_TRAZA") != "":
		print("encadenado %.2f: disparos a %s s, lejos %.0f" % [fight_time, str(_chain_dirs.map(func(c): return snappedf(c[0], 0.01))), far])
	boss.sprite.play("cast")
	var g := Vfx.glow_sprite(Color(ICE_COLOR, 0.9), 120.0)
	g.position = tip
	g.set_meta("crece", g.scale)
	g.scale *= 0.35
	add_child(g)
	_tele.append(g)


func _do_stalag() -> void:
	if _chain_t > 0.0:
		if _act_t < _chain_t:
			_pulse_tele(_act_t / _chain_t)
		else:
			var tip := _tip()
			_fire(tip, _chain_dirs[0][1], data.lance_speed, data.lance_damage, "encadenado")
			_chain_dirs.pop_front()
			main.shake(1.5)
			if _chain_dirs.is_empty():
				_chain_t = -1.0
				_clear_tele()
			else:
				_chain_t = _chain_dirs[0][0]
	if _act_t > _stalag_end + 0.35:
		_end_act()


# estatuas de cristal: tres novicios de cristal, poca vida, disparan despacio
func _statue_spots() -> Array:
	var hx: float = main.halbert.position.x
	var cands := []
	var x := x_min + T
	while x < x_max - T * 0.5:
		if not _on_fountain(x) and absf(x - hx) > 4.0 * T and absf(x - boss.position.x) > 1.5 * T:
			cands.append(x)
		x += T * 3.0
	cands.shuffle()
	return cands.slice(0, data.statue_count)


func _do_statues() -> void:
	if _act_t < 0.8:
		for n in _tele:
			n.modulate.a = 0.4 + 0.6 * absf(sin(_act_t * 16.0))
		return
	if not _tele.is_empty():
		var look: Array = main.enemy_look(&"novice")
		var sd: EnemyData = load("res://data/enemies/ice_statue.tres")
		var i := 0
		for n in _tele:
			var x: float = n.get_meta("x")
			var e := Enemy.new()
			e.setup(main, sd, look[1], Vector2(x, ground_y(x)), main.shell_tex, main.shell_pivot)
			e.max_hp = data.statue_hp
			e.z_index = 1
			e.add_child(StatueAI.new(self, e, i))
			main.world.add_child(e)
			main.enemies.append(e)
			statues.append(e)
			_stat("estatuas", "invocadas")
			i += 1
		_clear_tele()
	if _act_t > 1.1:
		_end_act()


# carga: aviso de 0,9 s envuelto en cristal; cruza el patio a ras de suelo y se aturde contra la pared
func _do_charge(delta: float) -> void:
	if _act_t < data.charge_telegraph:
		_pulse_tele(_act_t / data.charge_telegraph)
		return
	if _stun > 0.0:
		_stun -= delta
		if _stun <= 0.0:
			boss.damage_mult = 1.0
			_end_act()
		return
	if not _tele.is_empty():
		_clear_tele()
		_stat("carga", "usos")
	var sp: float = data.charge_speed * Side.PPU * maxf(boss.status.speed_multiplier(), 0.5)
	var x := boss.position.x + _charge_dir * sp * delta
	var limit := x_max if _charge_dir > 0.0 else x_min
	var hit_wall := (_charge_dir > 0.0 and x >= limit) or (_charge_dir < 0.0 and x <= limit)
	var pillar: Node = null
	for b in main.barriers.duplicate():
		if b.blocks(Vector2(x + _charge_dir * 50.0, ground_y(x) - 40.0)):
			if b is Stalagmite:
				b.shatter()       # la carga las destroza sin frenarse
			else:
				pillar = b
	x = clampf(x, x_min, x_max)
	_freeze_trail(boss.position.x, x)
	boss.position = Vector2(x, ground_y(x))
	# golpe: Halbert por debajo de lo alto del bloque de cristal
	var h: Node2D = main.halbert
	var top := boss.position.y - data.charge_height * Side.PPU
	if not _charge_hit and absf(h.position.x - x) < 80.0 and h.position.y > top and h.position.y < boss.position.y + 12.0:
		_charge_hit = true
		if OS.get_environment("DEV_TRACE") != "":
			print("carga golpea: dx %d, pies %.0f sobre el suelo, v %s, suelo %s" % [h.position.x - x,
					boss.position.y - h.position.y, str(h.velocity.round()), h.is_on_floor()])
		hurt("carga", data.charge_damage, Vector2(_charge_dir, 0))
	if hit_wall or pillar != null:
		if pillar != null:
			if pillar.has_method("shatter"):
				pillar.shatter()
			elif pillar.has_method("_explode"):
				pillar._explode()
		_stun = data.stun_time
		boss.damage_mult = data.stun_damage_mult
		boss.shell.visible = false
		boss.sprite.play("stunned")
		threat_lock = false
		main.shake(12.0)
		Vfx.shard_burst(main.fx_parent(), boss.position, 0.8, _shards, 4, ICE_COLOR, 26, Vector2(-_charge_dir, -0.5), 1.4)
		if Ajustes.texto_avisos_combate:
			Vfx.float_text(main.fx_parent(), boss.position + Side.height(3.0), "¡aturdido!", Color(1.0, 0.9, 0.6), 34)


func _set_frames(f: SpriteFrames) -> void:
	if boss.sprite.sprite_frames == f:
		return
	var an := boss.sprite.animation
	var fr := boss.sprite.frame
	boss.sprite.sprite_frames = f
	if f.has_animation(an):
		boss.sprite.animation = an
		boss.sprite.frame = mini(fr, f.get_frame_count(an) - 1)


func _update_breath(delta: float) -> void:
	## bocanada fria cada ~2 s (mas a menudo en la fase 2) delante de la capucha
	if not is_instance_valid(boss) or boss.dead:
		return
	_breath.position = Vector2(26.0 * boss.facing, -168.0) + boss.sprite.position
	_breath.direction = Vector2(boss.facing, -0.15)
	_breath_t -= delta
	if _breath_t <= 0.0:
		_breath_t = _brng.randf_range(1.6, 2.4) if phase == 1 else _brng.randf_range(0.9, 1.4)
		_breath.restart()
		_breath.emitting = true


func _phase_shift() -> void:
	phase = 2
	state = SHIFT
	_t = 0.0
	_act = ""
	_clear_tele()
	threat_lock = false
	boss.shell.visible = false
	boss.invulnerable = true
	boss.damage_mult = 1.0
	for w in walls:
		if is_instance_valid(w):
			w.shatter()
	walls.clear()
	for st in stalags.duplicate():
		if is_instance_valid(st):
			st.shatter()
	stalags.clear()
	_set_frames(_frames2)   # el hielo le crece
	boss.sprite.play("summon")
	boss.sprite.self_modulate = Color(0.92, 0.97, 1.0)
	var tw := _aura.create_tween()
	tw.tween_property(_aura, "modulate", Color(0.45, 0.82, 1.0, 0.75), 0.8)
	_mist.emitting = true
	main.shake(9.0)
	Vfx.shard_burst(main.fx_parent(), boss.position, 1.2, _shards, 4, ICE_COLOR, 30, Vector2.ZERO, 1.5)
	main.hud.show_banner("%s · %s" % [data.display_name, data.phase2_name], ICE_COLOR.lightened(0.3))
	_say_cue("fase_2", data.phase2_line, 3.0)


# ---------------------------------------------------------------- final
func _on_defeated() -> void:
	state = DEFEATED
	_t = 0.0
	_act = ""
	_clear_field()
	boss.damage_mult = 1.0
	boss.sprite.position = Vector2.ZERO
	boss.position.y = ground_y(boss.position.x)
	boss.sprite.play("kneel")
	# fuera del combate: los golpes que aun vuelan le atraviesan (no vuelven a cristalizarle) y sin el tinte de
	# la escarcha, para que se le vea a el
	boss.dead = true
	boss.status.clear_all()
	for p in boss._fx.values():
		p.emitting = false
	boss._mat.set_shader_parameter("tint_amount", 0.0)
	boss.shell.visible = false
	_mist.emitting = false
	_aura.create_tween().tween_property(_aura, "modulate:a", 0.15, 1.0)
	main.hud.set_boss(0.0)
	main.input_locked = true
	main.shake(6.0)
	_hold = {"spare": 0.0, "kill": 0.0}
	_asked = false


func _decide(_delta: float) -> void:
	if _t < 1.2:
		return
	# perdonar o rematar: dos opciones del cuadro de dialogo que hay que mantener 1 s; el dialogo cambia el alma
	# (tambien con pilotos: el cuadro elige con su decide_key())
	if not _asked:
		_asked = true
		main.dialogo.start(DIALOGO, "decision", [], false, boss, "Devium")
		main.dialogo.finished.connect(_on_decision, CONNECT_ONE_SHOT)


func _on_decision(_cue: String) -> void:
	var k: String = main.dialogo.estado.eleccion
	if k == "":
		_asked = false   # se cerro sin elegir: se vuelve a preguntar
		return
	_choose(k, false)


func _choose(k: String, with_soul := true) -> void:
	choice = k
	state = DECIDED
	main.hud.show_decision(false)
	main.hud.hide_boss()
	var h: Node2D = main.halbert
	if k == "spare":
		if with_soul:
			main.combat.soul += data.spare_soul
		var line: String = await Dialogo.line_text(DIALOGO, "perdonado", [main.dialogo.estado])
		Vfx.speech_bubble(main.fx_parent(), boss.position + Side.height(2.2), line, data.read_time(line), data.line_font)
		var tw := boss.create_tween()
		tw.tween_interval(2.2)
		tw.tween_callback(func(): boss.sprite.play("float"))
		tw.tween_property(boss, "modulate:a", 0.0, 1.4)
		tw.tween_callback(_remove_boss)
		get_tree().create_timer(3.8).timeout.connect(_open_crack)
	else:
		if with_soul:
			main.combat.soul += data.kill_soul
		var kline: String = await Dialogo.line_text(DIALOGO, "rematado", [main.dialogo.estado])
		# Halbert absorbe su escarcha: la luz fria va de Devium a Halbert y la pantalla se oscurece
		for i in 14:
			var g := Vfx.glow_sprite(Color(ICE_COLOR, 0.85), 40.0)
			g.position = boss.position + Side.height(randf_range(0.6, 2.2)) + Vector2(randf_range(-40, 40), 0)
			main.fx_parent().add_child(g)
			var tw := g.create_tween()
			tw.tween_interval(i * 0.07)
			tw.tween_property(g, "position", h.position + Side.height(1.2), 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.tween_callback(g.queue_free)
		main.hud.darken(0.6, 0.8, 2.4)
		get_tree().create_timer(1.1).timeout.connect(func(): main.hud.show_center_text(kline, data.read_time(kline)))
		get_tree().create_timer(1.0).timeout.connect(func():
			boss.dead = true
			boss.ash.start(boss._mat, main.fx_parent(), boss.position))
		get_tree().create_timer(3.6).timeout.connect(_open_crack)
		get_tree().create_timer(4.4).timeout.connect(func(): level.altar_set.mala_accion("rematar_devium"))
	main.abilities["paso"] = true          # registro interno: Paso, aun sin implementar ni anunciar
	_grant_sal()
	level.gates[238].open()                # la puerta del patio queda abierta: se puede volver con el hielo
	print("devium: decision ", k, ", alma ", main.combat.soul, ", Sal concedida")


func _grant_sal() -> void:
	## perdone o remate, la escarcha de Devium pasa al baculo de Halbert: Halbert gana la Sal
	var h: Halbert = main.halbert
	for i in 18:
		var g := Vfx.glow_sprite(Color(ICE_COLOR, 0.9), 34.0)
		g.position = boss.position + Side.height(randf_range(0.8, 2.4)) + Vector2(randf_range(-50, 50), 0)
		main.fx_parent().add_child(g)
		var tw := g.create_tween()
		tw.tween_interval(0.5 + i * 0.05)
		tw.tween_method(func(f: float): g.position = g.position.lerp(h.staff_tip(), f), 0.0, 1.0, 0.6) \
				.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tw.tween_callback(g.queue_free)
	var t := get_tree().create_timer(1.6)
	t.timeout.connect(func():
		var flash := Vfx.glow_sprite(Color(ICE_COLOR.lightened(0.4), 1.0), 150.0)
		flash.position = h.staff_tip()
		main.fx_parent().add_child(flash)
		var tw := flash.create_tween()
		tw.tween_property(flash, "modulate:a", 0.0, 0.8)
		tw.tween_callback(flash.queue_free)
		main.grant_weapon(&"sal", "Sal: el hielo de Devium"))


func _remove_boss() -> void:
	main.enemies.erase(boss)
	boss.queue_free()


func _open_crack() -> void:
	crack_open = true
	main.input_locked = false
	main.hud.show_banner("La grieta se abre", ICE_COLOR.lightened(0.3))
	main.shake(6.0)


func _build_crack() -> void:
	var c: Array = level.data["grieta"]
	var x := float(c[0]) * T - 6.0
	_crack = Line2D.new()
	_crack.points = PackedVector2Array([Vector2(x, c[1] * T), Vector2(x - 14, (c[1] + 1.4) * T),
			Vector2(x + 6, (c[1] + 2.6) * T), Vector2(x - 8, (c[1] + 3.8) * T), Vector2(x, c[3] * T)])
	_crack.width = 6.0
	_crack.default_color = Color(0.45, 0.75, 1.0, 0.55)
	_crack.material = Vfx.additive()
	_crack.z_index = 1
	add_child(_crack)
	_crack_glow = Vfx.glow_sprite(Color(0.55, 0.85, 1.0, 0.0), 260.0)
	_crack_glow.position = Vector2(x - 10, (c[1] + c[3]) * 0.5 * T)
	_crack_glow.scale = Vector2(0.6, 1.6)
	add_child(_crack_glow)


func _update_crack(delta: float) -> void:
	if crack_open:
		_crack.width = move_toward(_crack.width, 34.0, 40.0 * delta)
		_crack.default_color = Color(0.75, 0.92, 1.0, 0.9)
		_crack_glow.modulate.a = 0.8 + 0.2 * sin(_t * 4.0)


# ================================================================ piezas
class Lance:
	extends Node2D
	## lanza de hielo (y el disparo lento de las estatuas): recta; la paran la piedra, la fuente y los muros
	var fight: DeviumFight
	var dir := Vector2.RIGHT
	var speed := 600.0
	var damage := 10.0
	var kind := "lanzas"
	var size := 1.0
	var destructible := false
	var life := 3.2

	func _ready() -> void:
		z_index = 3
		var s := Sprite2D.new()
		s.texture = load(DeviumFight.LANCE_TEX)
		var k := 120.0 * size / float(s.texture.get_width())
		s.scale = Vector2(k, k)
		s.rotation = dir.angle()
		add_child(s)
		add_child(Vfx.glow_sprite(Color(DeviumFight.ICE_COLOR, 0.6), 80.0 * size))
		var tr := Line2D.new()
		tr.width = 8.0 * size
		tr.default_color = Color(DeviumFight.ICE_COLOR, 0.45)
		tr.points = PackedVector2Array([Vector2.ZERO, -dir * 60.0 * size])
		tr.material = Vfx.additive()
		add_child(tr)

	func _physics_process(delta: float) -> void:
		life -= delta
		position += dir * speed * delta
		var m: Node = fight.main
		if life <= 0.0 or m.room.solid_at(position) or m.barrier_at(position):
			_fizzle()
			return
		var rel: Vector2 = position - m.halbert.position
		if absf(rel.x) < 34.0 and rel.y < 8.0 and rel.y > -170.0:
			fight.hurt(kind, damage, dir)
			_fizzle()

	func destroy_by_player() -> void:
		## roto por Halbert: estallido corto de esquirlas cian, sin dano (mas pequeno que la explosion de los pinchos)
		fight._stat(kind, "destruidas")
		var m: Node = fight.main
		Vfx.shard_burst(m.fx_parent(), position, 0.0, fight._shards, 4, Color(0.55, 1.0, 1.0), 7, Vector2.ZERO, 0.6)
		var pop := Vfx.glow_sprite(Color(0.55, 1.0, 1.0, 0.6), 70.0)
		pop.position = position
		m.fx_parent().add_child(pop)
		var tw := pop.create_tween()
		tw.tween_property(pop, "scale", pop.scale * 1.8, 0.12)
		tw.parallel().tween_property(pop, "modulate:a", 0.0, 0.12)
		tw.tween_callback(pop.queue_free)
		fight.lances.erase(self)
		queue_free()

	func _fizzle() -> void:
		Vfx.shard_burst(fight.main.fx_parent(), position, 0.0, fight._shards, 4, DeviumFight.ICE_COLOR, 6, -dir, 0.5)
		fight.lances.erase(self)
		queue_free()


class CrystalWall:
	extends StaticBody2D
	## muro de cristal de Devium: brota del suelo, es pared y plataforma, para las lanzas de los dos y se rompe a
	## golpes (Projectile llama a take_hit) o al acabar su tiempo
	const W := 72.0
	var fight: DeviumFight
	var hp := 24.0
	var lifetime := 14.0
	var height := 171.0
	var sprite: Sprite2D
	var _shape: RectangleShape2D
	var _col: CollisionShape2D
	var _t := 0.0
	var _done := false

	func _ready() -> void:
		collision_layer = 1
		collision_mask = 0
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FrostPillar.KIT + "side_kit.json"))["pillar"]
		height = float(meta["pivot"][1]) - float(meta["top"])
		sprite = Sprite2D.new()
		sprite.texture = load(FrostPillar.KIT + String(meta["file"]))
		sprite.centered = false
		sprite.offset = -Vector2(meta["pivot"][0], meta["pivot"][1])
		sprite.scale = Vector2(1.0, 0.05)
		sprite.self_modulate = Color(0.8, 0.92, 1.0)
		add_child(sprite)
		_shape = RectangleShape2D.new()
		_shape.size = Vector2(W, 4.0)
		_col = CollisionShape2D.new()
		_col.shape = _shape
		add_child(_col)
		var li := Vfx.point_light(DeviumFight.ICE_COLOR, 220.0, 0.6)
		li.position = Vector2(0, -height * 0.6)
		add_child(li)
		Vfx.shard_burst(fight.main.fx_parent(), position, 0.0, fight._shards, 4, DeviumFight.ICE_COLOR, 12, Vector2(0, -1), 0.9)
		fight.main.shake(4.0)

	func blocks(p: Vector2) -> bool:
		if _done:
			return false
		var rel := p - position
		var h := height * sprite.scale.y
		return absf(rel.x) <= W * 0.5 + 4.0 and rel.y <= 2.0 and rel.y >= -h - 6.0

	func take_hit(dmg: float) -> void:
		if _done:
			return
		hp -= dmg
		sprite.modulate = Color(1.6, 1.6, 1.8)
		create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.15)
		if hp <= 0.0:
			fight._stat("muros", "rotos")
			shatter()

	func _physics_process(delta: float) -> void:
		if _done:
			return
		_t += delta
		var k := clampf(_t / 0.2, 0.0, 1.0)
		var s := 0.05 + 0.95 * (1.0 - pow(1.0 - k, 3.0))
		sprite.scale = Vector2(1.0, s)
		_shape.size = Vector2(W, maxf(height * s, 4.0))
		_col.position = Vector2(0, -_shape.size.y * 0.5)
		if _t > lifetime - 0.8:
			sprite.modulate.a = 0.55 + 0.45 * absf(sin(_t * 22.0))
		if _t > lifetime:
			shatter()

	func shatter() -> void:
		if _done:
			return
		_done = true
		var m: Node = fight.main
		for i in 3:
			Vfx.shard_burst(m.fx_parent(), position + Vector2(0, -height * (0.2 + 0.3 * i)), 0.0, fight._shards, 4,
					DeviumFight.ICE_COLOR, 10, Vector2.ZERO, 1.0)
		m.barriers.erase(self)
		fight.walls.erase(self)
		queue_free()


class Stalagmite:
	extends Node2D
	## estalagmita de hielo: grieta y escarcha en el suelo (aviso), brota de golpe (dana al salir), en pie dana al
	## tocarla (lados y arriba: no sirve de escalon), para dardos de los dos, se rompe con uno o dos impactos de
	## Halbert o con la carga sin explotar, y al acabar su tiempo explota en esquirlas (aviso con el radio marcado)
	var fight: DeviumFight
	var form := 1
	var group := 0
	var delay := 0.0
	var hp := 15.0
	var height := 120.0
	var half := 26.0
	var sprite: Sprite2D
	var _mark: Sprite2D
	var _glow: Sprite2D
	var _shade: Sprite2D
	var _ring: Line2D
	var _crack: Sprite2D
	var _t := 0.0
	var _up := false
	var _done := false

	func _ready() -> void:
		z_index = 1
		hp = fight.data.stalag_hp
		var tex: Texture2D = load(DeviumFight.STALAG_TEX % form)
		var img := tex.get_image()
		var used := img.get_used_rect()
		height = float(img.get_height() - used.position.y)
		half = float(used.size.x) * 0.5 * 0.8
		sprite = Sprite2D.new()
		sprite.texture = tex
		sprite.centered = false
		sprite.offset = -Vector2(tex.get_width() * 0.5, tex.get_height())
		sprite.visible = false
		add_child(sprite)
		# aviso: grieta con escarcha y un brillo frio en el suelo, que late mas deprisa al acercarse
		_mark = Sprite2D.new()
		_mark.texture = load(DeviumFight.CRACK_TEX)
		_mark.position = Vector2(0, -10)
		_mark.scale = Vector2(1.25, 1.25)
		_mark.z_index = 3
		_mark.modulate.a = 0.0
		add_child(_mark)
		# sombra oscura bajo la grieta: se lee tambien sobre el suelo helado (blanco)
		_shade = Sprite2D.new()
		_shade.texture = Vfx.radial()
		_shade.modulate = Color(0.04, 0.08, 0.2, 0.0)
		_shade.position = Vector2(0, -8)
		_shade.scale = Vector2(88.0, 22.0) / Vfx.radial().get_size()
		_shade.z_index = 2
		add_child(_shade)
		_glow = Vfx.glow_sprite(Color(DeviumFight.ICE_COLOR, 0.0), 120.0)
		_glow.position = Vector2(0, -10)
		_glow.scale = Vector2(1.4, 0.55)
		_glow.z_index = 3
		add_child(_glow)
		# aviso de la explosion: cupula con el radio real y grieta sobre la pica
		_ring = Line2D.new()
		var r := blast_radius()
		var pts := PackedVector2Array()
		for i in 25:
			var a := PI + PI * i / 24.0
			pts.append(Vector2(cos(a) * r, sin(a) * r))
		_ring.points = pts
		_ring.width = 3.0
		_ring.default_color = Color(0.85, 0.97, 1.0, 0.0)
		_ring.material = Vfx.additive()
		_ring.z_index = 3
		add_child(_ring)
		_crack = Sprite2D.new()
		_crack.texture = load(DeviumFight.CRACK_TEX)
		_crack.rotation = PI * 0.5
		_crack.position = Vector2(0, -height * 0.45)
		_crack.scale = Vector2(height / 140.0, 0.8)
		_crack.modulate.a = 0.0
		_crack.z_index = 2
		add_child(_crack)

	func blast_radius() -> float:
		return fight.data.stalag_blast_radius * DeviumFight.T

	func warn_left() -> float:
		## s hasta que brota (negativo: ya ha brotado)
		return delay + fight.data.stalag_warn - _t

	func life_left() -> float:
		## s hasta que explota (solo en pie)
		return fight.data.stalag_life + warn_left()

	func contact_half() -> float:
		return half * fight.data.stalag_contact_scale

	func touches(feet: Vector2, body_half := 14.0) -> bool:
		## Halbert (pies en feet, cuerpo hacia arriba) toca la pica: perfil triangular algo menor que el dibujo
		if not _up or _done:
			return false
		var fh := position.y - feet.y        # altura de los pies sobre la base
		if fh >= height * 0.92 or fh < -20.0:
			return false
		return absf(feet.x - position.x) <= contact_half() * (1.0 - maxf(fh, 0.0) / height) + body_half

	func blocks(p: Vector2) -> bool:
		if not _up or _done:
			return false
		var rel := p - position
		if rel.y > 2.0 or rel.y < -height:
			return false
		return absf(rel.x) <= half * (1.0 - (-rel.y) / height) + 6.0

	func take_hit(dmg: float) -> void:
		if not _up or _done:
			return
		hp -= dmg
		sprite.modulate = Color(1.7, 1.7, 1.9)
		create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.12)
		if hp <= 0.0:
			fight._stat("estalagmitas", "rotas")
			shatter()                    # rota a disparos: se deshace sin explotar

	func _physics_process(delta: float) -> void:
		if _done:
			return
		_t += delta
		var h: Node2D = fight.main.halbert
		var w := warn_left()
		if not _up:
			if _t < delay:
				return
			var k := clampf(1.0 - w / fight.data.stalag_warn, 0.0, 1.0)
			_mark.modulate.a = 0.35 + 0.65 * k
			_shade.modulate.a = 0.35 + 0.45 * k
			_mark.scale = Vector2(1.25, 1.25) * (1.0 + 0.35 * k)
			_glow.modulate.a = (0.4 + 0.6 * k) * (0.7 + 0.3 * absf(sin(_t * (10.0 + 18.0 * k))))
			if int(_t * 20.0) % 3 == 0 and randf() < 0.5:   # escarcha que salta de la grieta
				var f := Vfx.glow_sprite(Color(0.85, 0.97, 1.0, 0.7), 14.0)
				f.position = position + Vector2(randf_range(-half, half), -8.0)
				fight.main.fx_parent().add_child(f)
				var tw := f.create_tween()
				tw.tween_property(f, "position:y", f.position.y - randf_range(16.0, 40.0), 0.4)
				tw.parallel().tween_property(f, "modulate:a", 0.0, 0.4)
				tw.tween_callback(f.queue_free)
			if w <= 0.0:
				_rise(h)
			return
		# brota de golpe
		var r := clampf((-w) / 0.08, 0.0, 1.0)
		sprite.scale = Vector2(1.0 + 0.15 * (1.0 - r), 0.1 + 0.9 * r)
		# en pie: dana al tocarla (el golpe al brotar ya cuenta: la invulnerabilidad de Halbert evita el doble)
		if r >= 1.0 and touches(h.position) and not fight.stalag_grace(self, h.position):
			fight.hurt("estalagmitas", fight.data.stalag_contact_damage, fight.stalag_push(self, h.position))
		var left := life_left()
		var bw: float = fight.data.stalag_blast_warn
		if left < bw:
			# aviso de la explosion: vibra, se agrieta, brilla y marca el radio
			var k := 1.0 - left / bw
			sprite.position.x = sin(_t * 70.0) * (1.0 + 2.0 * k)
			sprite.modulate = Color(1.0 + 0.8 * k, 1.0 + 0.8 * k, 1.0 + 0.6 * k)
			_crack.modulate.a = 0.4 + 0.6 * k
			_ring.default_color.a = (0.3 + 0.5 * k) * (0.7 + 0.3 * absf(sin(_t * 26.0)))
			_glow.position = Vector2(0, -height * 0.4)
			_glow.scale = Vector2(0.9, 1.1) * (0.6 + 0.4 * k)
			_glow.modulate.a = 0.12 + 0.28 * k
		if left <= 0.0:
			explode(h)

	func _rise(h: Node2D) -> void:
		_up = true
		sprite.visible = true
		sprite.scale = Vector2(1.15, 0.1)
		_mark.visible = false
		_shade.visible = false
		_glow.modulate.a = 0.0
		fight.main.barriers.append(self)
		fight._grace_start(group, h.position)
		fight._stat("estalagmitas", "usos")
		fight.main.shake(2.5)
		Vfx.shard_burst(fight.main.fx_parent(), position, 0.0, fight._shards, 4, DeviumFight.ICE_COLOR, 8, Vector2(0, -1), 0.8)
		# dana al salir: Halbert encima de la grieta y por debajo de lo alto de la pica
		var rel: Vector2 = h.position - position
		if absf(rel.x) < half + 22.0 and rel.y > -height * 0.6 and rel.y < 14.0:
			fight.hurt("estalagmitas", fight.data.stalag_damage, fight.stalag_push(self, h.position))

	func explode(h: Node2D) -> void:
		## estallido corto en esquirlas: dana a Halbert si esta en el radio (un grupo, una vez por explosion)
		var m: Node = fight.main
		var c := position + Vector2(0, -height * 0.35)
		for i in 2:
			Vfx.shard_burst(m.fx_parent(), position + Vector2(0, -height * (0.2 + 0.4 * i)), 0.0, fight._shards, 4,
					DeviumFight.ICE_COLOR, 6, Vector2.ZERO, 1.0)
		var flash := Vfx.glow_sprite(Color(DeviumFight.ICE_COLOR, 0.18), blast_radius() * 1.2)
		flash.position = c
		m.fx_parent().add_child(flash)
		var tw := flash.create_tween()
		tw.tween_property(flash, "modulate:a", 0.0, 0.15)
		tw.tween_callback(flash.queue_free)
		m.shake(1.5)
		var rel: Vector2 = h.position - position
		var feet_h := -rel.y
		if absf(rel.x) < blast_radius() + 14.0 and feet_h < blast_radius() and feet_h > -30.0 \
				and not fight._blast_hit.has(group):
			fight._blast_hit[group] = true
			fight.hurt("estallido", fight.data.stalag_blast_damage, fight.stalag_push(self, h.position))
		fight._stat("estallido", "usos")
		_done = true
		m.barriers.erase(self)
		fight.stalags.erase(self)
		queue_free()

	func shatter() -> void:
		if _done:
			return
		_done = true
		var m: Node = fight.main
		if _up:
			for i in 2:
				Vfx.shard_burst(m.fx_parent(), position + Vector2(0, -height * (0.25 + 0.4 * i)), 0.0, fight._shards, 4,
						DeviumFight.ICE_COLOR, 7, Vector2.ZERO, 0.8)
		m.barriers.erase(self)
		fight.stalags.erase(self)
		queue_free()


class StatueAI:
	extends Node
	## estatua de cristal: nace cristalizada (coraza y quieta), mira a Halbert y dispara despacio con aviso
	var fight: DeviumFight
	var e: Enemy
	var _t := 0.0
	var _warn := -1.0
	var _glow: Sprite2D
	var _set := false

	func _init(f: DeviumFight, en: Enemy, i: int) -> void:
		fight = f
		e = en
		_t = -0.9 * i          # escalonadas

	func _physics_process(delta: float) -> void:
		if e.dead:
			return
		if not _set:
			_set = true
			e.shell.visible = true
			e.shell.scale = Vector2(0.78, 1.0)
			e.sprite.speed_scale = 0.0
			_glow = Vfx.glow_sprite(Color(DeviumFight.ICE_COLOR, 0.0), 70.0)
			_glow.position = Side.height(1.5)
			e.add_child(_glow)
		var h: Node2D = fight.main.halbert
		e.facing = signf(h.position.x - e.position.x)
		e.sprite.flip_h = e.facing < 0.0
		if fight.threat_lock or fight.state != DeviumFight.FIGHT:
			_warn = -1.0
			_glow.modulate.a = 0.0
			return
		if _warn >= 0.0:
			_warn += delta
			_glow.modulate.a = 0.5 + 0.5 * absf(sin(_warn * 20.0))
			if _warn >= fight.data.statue_telegraph:
				_warn = -1.0
				_glow.modulate.a = 0.0
				var from := e.position + Side.height(1.5)
				fight._fire(from, h.position + Side.height(1.0) - from, fight.data.statue_bolt_speed,
						fight.data.statue_damage, "estatuas", 0.6)
			return
		_t += delta
		if _t >= fight.data.statue_fire_every:
			_t = 0.0
			_warn = 0.0
