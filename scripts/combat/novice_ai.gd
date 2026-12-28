class_name NoviceAI
extends Node
## IA lateral del novicio (nodo IA de su escena, hijo del Enemy). Patrulla su plataforma sin caerse de ella; si ve a Halbert (a menos
## de data.aggro unidades, con linea de vision y dentro de la pantalla) se gira, guarda la distancia de
## data.keep_min..keep_max sin salir de su plataforma y lanza su ataque (data.attack) con aviso: el gesto y un
## brillo creciente en la mano durante attack.telegraph + 0,3 s, sin lineas que marquen hacia donde va (norma de
## Alberto para todos los enemigos, salvo que el diga lo contrario). Nunca ataca desde
## fuera de pantalla. Lo usa main en el nivel; la sala de pruebas sigue con maniquies.
## El guardia usa la misma IA con un ataque `crescent`: alza la alabarda (brilla la hoja) y al bajarla suelta un Tajo de Sal a ras de suelo hacia donde mira.

const SCREEN_MARGIN := 24.0    # px de mundo: el novicio tiene que estar entero dentro de la vista
const LOSE_TIME := 2.5         # s sin ver a Halbert antes de volver a patrullar

var e: Enemy                   # el enemigo que lleva: su nodo padre
var lo := 0.0                  # limites de la plataforma (x de mundo de los pies)
var hi := 0.0
var state := "patrol"
var dir := 1.0
var cd := 1.2
var _t := 0.0
var _pause := 0.0
var _lost := 0.0
var _barked := false
var _orb: Sprite2D
var _aim := Vector2.RIGHT


func _ready() -> void:
	e = get_parent()
	_bounds()
	dir = -1.0 if randf() < 0.5 else 1.0
	cd = randf_range(0.8, 1.6)


func _bounds() -> void:
	## tramo de suelo que pisa ahora (lo, hi: donde pueden ir sus pies sin asomarse al borde). Se recalcula cada
	## fotograma: un muro falso que se abre o una caida a otra altura cambian su suelo
	var room: Room = e.arena.room
	var ty := clampi(int(round(e.position.y / Room.TILE)), 1, room.rows - 1)       # fila del suelo que pisa
	var tx := int(floor(e.position.x / Room.TILE))
	var walk := func(x: int) -> bool:
		var below := room.map[ty][x] if x >= 0 and x < room.cols else "#"
		var at := room.map[ty - 1][x] if x >= 0 and x < room.cols else "#"
		return (below == "#" or below == "=") and at != "#"
	var x0 := tx
	while walk.call(x0 - 1):
		x0 -= 1
	var x1 := tx
	while walk.call(x1 + 1):
		x1 += 1
	lo = minf(x0 * Room.TILE + 28.0, e.position.x)
	hi = maxf((x1 + 1) * Room.TILE - 28.0, e.position.x)


func _halbert_center() -> Vector2:
	return e.arena.halbert.position + Vector2(0, -100)


func _hand() -> Vector2:
	return e.position + Vector2(e.cast_tip.x * e.facing, e.cast_tip.y)


func on_screen() -> bool:
	var cam: Camera2D = e.arena.cam
	var half: Vector2 = Vector2(e.arena.GAME_RES) * float(e.arena.PX) * 0.5
	var c := cam.get_screen_center_position()
	var r := Rect2(c - half, half * 2.0).grow(-SCREEN_MARGIN)
	return r.has_point(e.position + Vector2(0, -8)) and r.has_point(e.position + Vector2(0, -150))


func sees_halbert() -> bool:
	if e.arena.player_dead:
		return false
	var a := e.center()
	var b := _halbert_center()
	if Side.dist_units(a, b) > e.data.aggro:
		return false
	if not on_screen():
		return false
	var n := int(a.distance_to(b) / 24.0)
	for i in range(1, n):
		if e.arena.room.solid_at(a.lerp(b, float(i) / n)):
			return false
	return true


func _play(an: String) -> void:
	if e.sprite.animation == "hit" and e.sprite.is_playing():
		return
	if e.sprite.animation != an:
		e.sprite.play(an)


func _face(f: float) -> void:
	if f != 0.0:
		e.facing = signf(f)
		e.sprite.flip_h = e.facing < 0.0


func _walk(v: float, delta: float) -> bool:
	## avanza v px/s sin salir de la plataforma; devuelve false si ha llegado al borde
	var nx := clampf(e.position.x + v * delta, lo, hi)
	var moved := absf(nx - e.position.x) > 0.01
	e.position.x = nx
	return moved


func _ronda(v: float, delta: float) -> bool:
	## como _walk, pero patrullando: no se aleja de su sitio mas casillas de las de su campo `patrulla` (0 = toda la
	## plataforma). Si persiguiendo a Halbert acabo mas lejos, vuelve andando
	var n := int(e.get_meta("patrulla", 0))
	if n > 0:
		var d: float = e.position.x - (e.get_meta("spawn") as Vector2).x
		if d * signf(v) >= n * Room.TILE:
			return false
	return _walk(v, delta)


func _process(delta: float) -> void:
	if e.dead:
		_clear_tele()
		set_process(false)
		return
	if e.falling:                 # cayendo: ni anda ni ataca
		_cancel_tele()
		return
	_bounds()
	if e.arena.dialogue_active:   # dialogo abierto: nadie ataca, y el aviso en curso se cancela (al cerrarse,
		_cancel_tele()            # vuelve a empezar desde "engage": seguir en "tele" sin su brillo fallaba)
		_play("idle")
		return
	if e.status.is_rooted() or (e.sprite.animation == "hit" and e.sprite.is_playing()):
		if state == "tele":
			var k := "interrumpidos_" + String(e.data.id)    # aviso cortado (informe de los pilotos)
			e.arena.bolts[k] = int(e.arena.bolts.get(k, 0)) + 1
		_cancel_tele()
		return
	var sees := sees_halbert()
	var spd := e.data.speed * Side.PPU
	match state:
		"patrol":
			if sees:
				state = "engage"
				_lost = 0.0
				if not _barked and e.data.barks_see.size() > 0:
					_barked = true
					Vfx.speech_bubble(e.arena.fx_parent(), e.position + Side.height(2.4),
							e.data.barks_see[randi() % e.data.barks_see.size()])
				return
			if _pause > 0.0:
				_pause -= delta
				_play("idle")
				return
			_face(dir)
			if not _ronda(dir * spd * 0.45, delta):
				dir = -dir
				_pause = randf_range(0.6, 1.4)
			_play("run")
		"engage":
			var hx: float = e.arena.halbert.position.x
			_face(hx - e.position.x)
			_lost = 0.0 if sees else _lost + delta
			if _lost > LOSE_TIME:
				state = "patrol"
				return
			var d := absf(hx - e.position.x) / Side.PPU
			var v := 0.0
			if d < e.data.keep_min:
				v = -e.facing * spd * 0.7
			elif d > e.data.keep_max + 1.0:
				v = e.facing * spd * 0.7
			if v != 0.0 and _walk(v, delta):
				_play("run")
			else:
				_play("idle")
			cd -= delta
			if cd <= 0.0 and sees:
				_start_tele()
		"tele":
			_t -= delta
			if _t > 0.15:
				_aim = (_halbert_center() - _hand()).normalized()   # sigue apuntando hasta 0,15 s antes
				_face(_aim.x)
			var k := 1.0 - _t / (e.data.attack.telegraph + 0.3)
			_orb.position = _hand()
			_orb.scale = Vector2.ONE * (0.4 + 1.1 * k)
			_orb.modulate.a = 0.5 + 0.5 * k
			if _t <= 0.0:
				_fire()


func _start_tele() -> void:
	state = "tele"
	_t = e.data.attack.telegraph + 0.3
	_aim = (_halbert_center() - _hand()).normalized()
	e.sprite.play("attack")
	e.sprite.speed_scale = 1.0
	_orb = Vfx.glow_sprite(Color(e.data.attack.color, 0.9), 46.0)
	_orb.z_index = 3
	e.arena.fx_parent().add_child(_orb)


func _crescent() -> bool:
	return e.data.attack.kind == &"crescent"


func _slash_point() -> Vector2:
	return e.position + Vector2(e.slash_from.x * e.facing, 0.0)


func _fire() -> void:
	if OS.get_environment("AI_TRACE") != "":
		print(e.data.id, " ataca desde ", (e.position / 64.0).snapped(Vector2(0.1, 0.1)))
	if _crescent():
		e.arena.bolts["tajos"] = int(e.arena.bolts.get("tajos", 0)) + 1
		var c := SaltCrescent.new()
		c.setup(e.arena, e.data.attack, _slash_point(), e.facing)
		e.arena.fx_parent().add_child(c)
		e.arena.shake(5.0)
	else:
		e.arena.bolts["lanzados"] += 1
		var b := EnemyBolt.new()
		b.setup(e.arena, e.data.attack, _hand(), _aim)
		e.arena.fx_parent().add_child(b)
	_clear_tele()
	state = "engage"
	cd = e.data.attack.cooldown + randf_range(0.2, 1.0)


func _cancel_tele() -> void:
	## aviso cortado (golpe, raices, dialogo): fuera el brillo, y de vuelta a "engage" con algo de espera
	_clear_tele()
	if state == "tele":
		state = "engage"
		cd = 0.8


func _clear_tele() -> void:
	if is_instance_valid(_orb):
		_orb.queue_free()
	_orb = null
