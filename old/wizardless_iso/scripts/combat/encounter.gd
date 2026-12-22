class_name Encounter
extends Node
## Encuentro por oleadas: cada oleada es una lista [[id de enemigo, cantidad], ...]; la siguiente llega al
## limpiar la anterior. Los enemigos aparecen junto a los muros, lejos de Halbert. Avisa al HUD y al registro.

signal wave_started(index: int, total: int)
signal cleared

var arena: Node
var waves: Array = []
var index := -1
var running := false
var _wait := 0.0


func start(w: Array) -> void:
	waves = w
	index = -1
	running = true
	_wait = 1.2


func stop() -> void:
	running = false


func _process(delta: float) -> void:
	if not running or not arena.player_alive():
		return
	var alive := 0
	for e in arena.enemies:
		if not e.dead:
			alive += 1
	if alive > 0:
		_wait = 1.4  # pausa breve tras caer el ultimo
		return
	_wait -= delta
	if _wait > 0.0:
		return
	if index + 1 >= waves.size():
		running = false
		arena.combat.log_event("encuentro_limpio", &"refectorio", index + 1)
		cleared.emit()
		return
	index += 1
	_spawn(waves[index])
	arena.combat.log_event("oleada", StringName("oleada_%d" % (index + 1)), index + 1)
	wave_started.emit(index, waves.size())


func _spawn(list: Array) -> void:
	var taken: Array = []
	for entry in list:
		for i in int(entry[1]):
			var p: Vector2 = _spawn_point(taken)
			taken.append(p)
			arena.spawn_enemy(entry[0], p)


func _spawn_point(taken: Array) -> Vector2:
	## junto a los muros (anillo exterior de la sala), a 5 u o mas de Halbert y separado de los demas
	var room: int = arena.ROOM
	var best := Vector2.ZERO
	var best_score := -INF
	for k in 40:
		var side := randi() % 4
		var t := randf_range(1.2, room - 1.2)
		var g := Vector2(t, 1.0) if side == 0 else (Vector2(t, room - 1.0) if side == 1 else \
				(Vector2(1.0, t) if side == 2 else Vector2(room - 1.0, t)))
		var p: Vector2 = arena.grid_to_screen(g)
		if not arena.can_walk(p):
			continue
		var d := Iso.dist_units(p, arena.target())
		var sep := 99.0
		for q in taken:
			sep = minf(sep, Iso.dist_units(p, q))
		var score := minf(d, 9.0) + minf(sep, 2.0) * 2.0 + randf() * 0.5
		if d < 5.0:
			score -= 20.0
		if score > best_score:
			best_score = score
			best = p
	return best
