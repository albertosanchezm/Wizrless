class_name EnemyAI
extends Node
## IA comun de los enemigos, reutilizable: percepcion por distancia y linea de vision, estados
## patrulla / persecucion / ataque / huida y direccion de marcha con separacion entre enemigos, sin tapar a
## Halbert en pantalla y rodeando columnas, mesas y muros. No mueve nada: Enemy le pide cada fotograma
## `think()` y aplica el resultado (moverse, encararse, empezar un ataque).

enum State { PATROL, CHASE, ATTACK, FLEE }

var enemy: Node             # Enemy
var data: EnemyData
var state := State.PATROL
var alerted := false
var cooldown := 0.0
var _home := Vector2.ZERO
var _wander := Vector2.ZERO
var _wander_t := 0.0
var _flee_t := 0.0
var _flee_rolled := false
var _strafe := 1.0
var _strafe_t := 0.0
var _side := 0.0            # desvio elegido al rodear un obstaculo (se mantiene un momento)
var _side_t := 0.0
var _los_t := 0.0
var _los := false


func setup(e: Node, d: EnemyData) -> void:
	enemy = e
	data = d
	_home = e.position
	_wander = e.position
	cooldown = randf_range(0.4, 1.2) + (d.attack.cooldown * 0.5 if d.attack else 0.0)
	_strafe = 1.0 if randf() < 0.5 else -1.0


func alert() -> void:
	alerted = true


func has_los(a: Vector2, b: Vector2) -> bool:
	var n := int(ceil(Iso.dist_units(a, b) / 0.25))
	for i in range(1, n):
		var p := a.lerp(b, float(i) / n)
		if enemy.arena.projectile_blocked(p) or enemy.arena.barrier_at(p):
			return false
	return true


func think(delta: float) -> Dictionary:
	## -> {"move": Vector2 (mundo, longitud = fraccion de velocidad), "face": Vector2 (mundo), "attack": bool}
	cooldown -= delta
	_wander_t -= delta
	_strafe_t -= delta
	_side_t -= delta
	_los_t -= delta
	var arena: Node = enemy.arena
	var t: Vector2 = arena.target()
	var to := Iso.to_world(t - enemy.position) / Iso.PPU
	var d := to.length()
	if _los_t <= 0.0:
		_los_t = 0.2
		_los = has_los(enemy.position, t)
	var out := {"move": Vector2.ZERO, "face": to, "attack": false}
	if not arena.player_alive():
		state = State.PATROL
		alerted = false
	# percepcion: le ve si esta cerca y hay linea de vision; una vez alertado le sigue aunque la pierda
	if not alerted and arena.player_alive() and d <= data.aggro and _los:
		alerted = true
		enemy.on_spotted()
	if alerted and d > data.aggro * 1.8:
		alerted = false
	# huida: se tira una vez al bajar del umbral de vida
	if alerted and not _flee_rolled and data.flee_chance > 0.0 and enemy.hp < enemy.max_hp * data.flee_below:
		_flee_rolled = true
		if randf() < data.flee_chance:
			_flee_t = data.flee_time
			enemy.on_flee()
	if _flee_t > 0.0:
		_flee_t -= delta
		state = State.FLEE
		out["move"] = steer(-to.normalized())
		out["face"] = out["move"] if out["move"].length() > 0.01 else to
		return out
	if not alerted:
		state = State.PATROL
		if _wander_t <= 0.0:
			_wander_t = randf_range(2.0, 4.0)
			var g := Vector2(randf_range(-1, 1), randf_range(-1, 1)).normalized() * randf_range(0.0, 2.0)
			_wander = _home + Iso.to_screen(g) * Iso.PPU
		var w := Iso.to_world(_wander - enemy.position) / Iso.PPU
		if w.length() > 0.3:
			out["move"] = steer(w.normalized()) * 0.45
			out["face"] = out["move"]
		else:
			out["face"] = Vector2.ZERO
		return out
	# persecucion y ataque
	var a: EnemyAttackData = data.attack
	if a and cooldown <= 0.0 and _los and d >= a.use_min and d <= a.use_max and arena.player_alive():
		state = State.ATTACK
		cooldown = a.cooldown * randf_range(0.85, 1.25)
		out["attack"] = true
		return out
	state = State.CHASE
	var want := Vector2.ZERO
	if d > data.keep_max or not _los:
		want = to.normalized()
	elif d < data.keep_min:
		want = -to.normalized()
	else:
		# dentro de su banda: rodea a Halbert despacio, cambiando de sentido de vez en cuando
		if _strafe_t <= 0.0:
			_strafe_t = randf_range(1.5, 3.0)
			if randf() < 0.4:
				_strafe = -_strafe
		want = Vector2(-to.y, to.x).normalized() * _strafe * 0.45
	out["move"] = steer(want) if want.length() > 0.01 else _separation() * 0.6
	return out


func _separation() -> Vector2:
	var arena: Node = enemy.arena
	var v := Vector2.ZERO
	for o in arena.enemies:
		if o == enemy or o.dead:
			continue
		var away := Iso.to_world(enemy.position - o.position) / Iso.PPU
		var r: float = data.radius + o.data.radius + 0.5
		if away.length() < r and away.length() > 0.001:
			v += away.normalized() * (r - away.length()) * 2.2
	# no tapar a Halbert: delante de el en pantalla (debajo y cerca) se aparta hacia un lado
	var t: Vector2 = arena.target()
	var rel: Vector2 = enemy.position - t
	if rel.y > 0.0 and rel.y < 130.0 and absf(rel.x) < 80.0:
		v += Vector2(signf(rel.x) if absf(rel.x) > 1.0 else _strafe, 0.6) * 1.2
	return v


func steer(want: Vector2) -> Vector2:
	## direccion de marcha: deseo + separacion; si choca, prueba desvios y se queda con el lado elegido
	var arena: Node = enemy.arena
	var dir := want + _separation()
	if dir.length() < 0.05:
		return Vector2.ZERO
	var mag := minf(dir.length(), 1.0)
	dir = dir.normalized()
	var probe := 0.55
	if _side_t > 0.0:
		var c := dir.rotated(_side)
		if arena.can_walk(enemy.position + Iso.to_screen(c) * probe * Iso.PPU, data.flying):
			return c * mag
	for ang in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5, 2.1, -2.1]:
		var cand := dir.rotated(ang)
		if arena.can_walk(enemy.position + Iso.to_screen(cand) * probe * Iso.PPU, data.flying):
			if ang != 0.0:
				_side = ang
				_side_t = 0.6
			return cand * mag
	return Vector2.ZERO
