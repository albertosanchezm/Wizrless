class_name Combat
extends Node
## Resolucion de golpes: potencia por armas equipadas, escudos, bonificacion de Iluminado, tabla de
## reacciones alquimicas (estado previo + rama del golpe -> reaccion), Alma, grimorio y registro de pruebas.
## Todo ataque que hace dano pasa por hit() o area().

signal reaction_triggered(r: ReactionData, chain: int)
signal discovered(r: ReactionData)

const LOG_PATH := "user://combat_log.csv"
const REACTIONS_DIR := "res://data/reactions/"

var arena: Node                  # main: target(), enemies, fx_parent(), power_factor(), weapons_label(), shake()
var reactions: Array = []        # ReactionData
var grimoire := {}               # id -> ReactionData (descubiertas)
const SOUL_MIN := -100.0
const SOUL_MAX := 100.0
## Alma de -100 (Legado) a +100 (Luz). Todo cambio pasa por aqui y queda dentro de ese margen.
var soul := 15.0:
	set(v):
		soul = clampf(v, SOUL_MIN, SOUL_MAX)
var stats := {}                  # modo de armas -> {"damage", "hits", "reactions"}
var taken := {}                  # modo de armas -> dano recibido por Halbert
var deaths := 0                  # muertes de Halbert
var _log: FileAccess
var _t0 := 0


func _ready() -> void:
	for f in ResourceLoader.list_directory(REACTIONS_DIR):
		if f.ends_with(".tres"):
			reactions.append(load(REACTIONS_DIR + f))
	reactions.sort_custom(func(a, b): return a.priority > b.priority)
	_t0 = Time.get_ticks_msec()
	var exists := FileAccess.file_exists(LOG_PATH)
	_log = FileAccess.open(LOG_PATH, FileAccess.READ_WRITE if exists else FileAccess.WRITE)
	if _log:
		_log.seek_end()
		if not exists:
			_log.store_line("t,sesion,ataque,rama,objetivo,dano,reaccion,bloqueado,armas")
	# filas de dano recibido: objetivo = halbert, reaccion = de_<enemigo>; sucesos: ataque = muerte / muerte_halbert / oleada


func find_reaction(target: Enemy, branch: StringName) -> ReactionData:
	for r in reactions:
		if r.trigger_branch == branch and target.status.has(r.requires_status):
			return r
	return null


func hit(target: Enemy, attack: AttackData, from_pos: Vector2, opts := {}) -> float:
	## golpe de un ataque sobre un objetivo; devuelve el dano hecho. opts: mult, no_reaction, dir (mundo)
	if target == null or target.dead:
		return 0.0
	var dir: Vector2 = opts.get("dir", Side.to_world(target.position - from_pos).normalized())
	var mult: float = arena.power_factor() * float(opts.get("mult", 1.0))
	var r: ReactionData = null if opts.get("no_reaction", false) else find_reaction(target, attack.branch)
	if target.blocks_from(dir) and not (r != null and r.breaks_shields):
		# el escudo para el dano, no la luz: los estados con bonificacion (Iluminado) pasan
		target.shield_block_fx(dir)
		if attack.status and attack.status.next_hit_bonus > 0.0:
			target.status.apply(attack.status, attack.status_stacks, attack.id, false, -1.0, arena.is_power_attack(attack))
		_record(attack, target, 0.0, null, true)
		return 0.0
	var stacks := 0
	if r != null:
		stacks = target.status.stacks_of(r.requires_status)
		if r.consume_status:
			target.status.remove(r.requires_status)
		mult *= r.multiplier
	else:
		# bonificacion al siguiente golpe (Iluminado): se consume con cualquier golpe posterior
		for id in target.status.ids():
			var d := target.status.get_data(id)
			if d and d.next_hit_bonus > 0.0:
				mult *= 1.0 + d.next_hit_bonus
				target.status.remove(id)
	var dmg := attack.damage * mult
	var col := r.color_b.lerp(r.color_a, 0.3) if r else attack.color.lightened(0.45)
	# aplomo (guardia): solo le hacen retroceder los ataques potentes y las reacciones
	var staggers: bool = not target.data.poise or r != null or arena.is_power_attack(attack)
	target.take_damage(dmg, col, dir, r != null, staggers)
	if not target.dead and attack.knockback > 0.0 and absf(dir.x) > 0.05 and not target is DeviumBoss:
		target.push(Vector2(signf(dir.x) * attack.knockback, 0.0))
	if not target.dead and attack.status:
		target.status.apply(attack.status, attack.status_stacks, attack.id, false, -1.0, arena.is_power_attack(attack))
	_record(attack, target, dmg, r, false)
	if r != null:
		_react(r, target, attack, dir, stacks)
	return dmg


func area(center: Vector2, radius_units: float, attack: AttackData, opts := {}) -> Array:
	## golpe en area (mina, explosion): cada alcanzado pasa por hit() (puede reaccionar)
	var hit_list := []
	for e in arena.enemies.duplicate():
		if not e.dead and Side.dist_units(center, e.position) <= radius_units + e.data.radius:
			hit_list.append(e)
	for e in hit_list:
		var o := opts.duplicate()
		var d := Side.to_world(e.position - center)
		o["dir"] = d.normalized() if d.length() > 1.0 else Vector2.DOWN
		hit(e, attack, center, o)
	return hit_list


func log_tick(target: Enemy, data: StatusData, dmg: float) -> void:
	_write(data.id, data.branch, target, dmg, null, false)
	_stat(dmg, false)


# ---------------------------------------------------------------- reacciones
func _react(r: ReactionData, target: Enemy, attack: AttackData, dir: Vector2, stacks: int, chain := 0) -> void:
	soul += r.soul_delta
	if not grimoire.has(r.id):
		grimoire[r.id] = r
		discovered.emit(r)
	reaction_triggered.emit(r, chain)
	match r.effect:
		&"prism":
			_prism(r, target, attack)
		&"powder":
			_powder(r, target, attack, chain)
		&"calcination":
			_calcination(r, target)


func _prism(r: ReactionData, source: Enemy, attack: AttackData) -> void:
	## el haz se divide en `count` que saltan a los enemigos cercanos (sin nuevas reacciones)
	var others := []
	for e in arena.enemies:
		if e != source and not e.dead and Side.dist_units(source.position, e.position) <= r.radius:
			others.append(e)
	others.sort_custom(func(a, b): return Side.dist_units(source.position, a.position) < Side.dist_units(source.position, b.position))
	var from := source.position + Side.height(1.2)
	var cols := [r.color_a, r.color_b, r.color_a.lerp(r.color_b, 0.5)]
	Vfx.shard_burst(arena.fx_parent(), source.position, 1.2, load(Enemy.SHARDS), 4, r.color_a, 12, Vector2.ZERO, 0.8)
	for i in mini(r.count, others.size()):
		var e: Enemy = others[i]
		Vfx.beam(arena.fx_parent(), from, e.position + Side.height(1.1), cols[i % 3], 9.0, 0.3)
		hit(e, attack, source.position, {"no_reaction": true})


func _powder(r: ReactionData, source: Enemy, attack: AttackData, chain: int) -> void:
	## el cristal estalla en area: dano x multiplicador, empuje e inflamado; los cristalizados cercanos encadenan
	var center := source.position
	Vfx.fire_burst(arena.fx_parent(), center, r.radius, r.color_b, r.color_a.lightened(0.5), 1.2)
	Vfx.shard_burst(arena.fx_parent(), center, 1.0, load(Enemy.SHARDS), 4, r.color_a, 26, Vector2.ZERO, 1.6)
	arena.shake(10.0 + 4.0 * chain)
	var next := []
	for e in arena.enemies.duplicate():
		if e == source or e.dead or Side.dist_units(center, e.position) > r.radius + e.data.radius:
			continue
		var d := Side.to_world(e.position - center)
		var dirw := d.normalized() if d.length() > 1.0 else Vector2.DOWN
		if r.chain and e.status.has(r.requires_status):
			next.append(e)  # encadena: estalla su propio cristal
			continue
		if e.blocks_from(dirw):
			e.shield_block_fx(dirw)
			continue
		var dmg: float = attack.damage * arena.power_factor() * r.multiplier
		e.take_damage(dmg, r.color_b.lightened(0.3), dirw, true)
		_record(attack, e, dmg, r, false)
		if not e.dead:
			if r.apply_status:
				e.status.apply(r.apply_status, 1, r.id)
			if r.push > 0.0:
				e.push(dirw * r.push)
	for e in next:
		var tw := create_tween()
		tw.tween_interval(0.16)
		tw.tween_callback(func():
			if is_instance_valid(e) and not e.dead and e.status.has(r.requires_status):
				var st: int = e.status.stacks_of(r.requires_status)
				e.status.remove(r.requires_status)
				var dmg: float = attack.damage * arena.power_factor() * r.multiplier
				e.take_damage(dmg, r.color_b.lightened(0.3), Vector2.ZERO, true)
				_record(attack, e, dmg, r, false)
				_react(r, e, attack, Vector2.ZERO, st, chain + 1))


func _calcination(r: ReactionData, target: Enemy) -> void:
	## llamarada blanca-dorada sobre un solo objetivo; rompe escudos y barreras
	Vfx.fire_burst(arena.fx_parent(), target.position, 1.1, r.color_a, Color(1, 1, 0.9), 1.0)
	Vfx.flame_cone(arena.fx_parent(), target.position, 0.2, Vector2(0, -1), 1.6, 50.0, r.color_a, 60)
	arena.shake(7.0)
	if r.breaks_shields:
		target.break_shield()


# ---------------------------------------------------------------- registro
func _record(attack: AttackData, target: Enemy, dmg: float, r: ReactionData, blocked: bool) -> void:
	_write(attack.id, attack.branch, target, dmg, r, blocked)
	_stat(dmg, r != null)


func _stat(dmg: float, reacted: bool) -> void:
	var mode: String = arena.weapons_mode()
	var s: Dictionary = stats.get(mode, {"damage": 0.0, "hits": 0, "reactions": 0})
	s["damage"] += dmg
	s["hits"] += 1
	s["reactions"] += int(reacted)
	stats[mode] = s


func _write(id: StringName, branch: StringName, target: Enemy, dmg: float, r: ReactionData, blocked: bool) -> void:
	_row(id, branch, target.role, dmg, r.id if r else "", blocked)


func log_player_hit(attack: AttackData, source: Node, dmg: float) -> void:
	## dano recibido por Halbert: objetivo "halbert", reaccion = quien le golpeo
	_row(attack.id, attack.branch, "halbert", dmg, "de_" + String(source.role) if source else "", false)
	var mode: String = arena.weapons_mode()
	taken[mode] = taken.get(mode, 0.0) + dmg


func log_event(kind: String, who: StringName, value: float) -> void:
	## sucesos: muerte de un enemigo, muerte de Halbert, oleada
	_row(kind, "", who, value, "", false)
	if kind == "muerte_halbert":
		deaths += 1


func _row(id, branch, target, dmg: float, extra, blocked: bool) -> void:
	if _log == null:
		return
	var t := (Time.get_ticks_msec() - _t0) / 1000.0
	_log.store_line("%.2f,%d,%s,%s,%s,%.1f,%s,%s,%s" % [t, _t0, id, branch, target, dmg, extra,
			"1" if blocked else "0", arena.weapons_label()])
	_log.flush()
