class_name DemoBot
extends RefCounted
## Piloto automatico para grabar el Refectorio (`-- --demo-refectorio`): juega con dos armas como lo haria
## una persona. Se aparta de los avisos (casi siempre: a veces se deja golpear, para que se vea), busca
## Polvora contra los cristalizados y Calcinacion contra el centinela, y mantiene la distancia.
## No hace trampas: usa solo lo que se ve en pantalla (avisos, proyectiles, estados) y las mismas teclas.

var main: Node
var _decide := {}         # enemigo (id de instancia) -> esquiva su ataque en curso
var _tele_seen := {}      # aviso (id de instancia) -> true
var _acolyte_let := false # deja pasar la primera lanza del acolito (para que se vea Cristalizado)
var _strafe := 1.0
var dodge_chance := 0.7   # -- --bot-dodge=0.0 para medir la dificultad sin apartarse
var _strafe_t := 0.0


func _init(m: Node) -> void:
	main = m
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--bot-dodge="):
			dodge_chance = float(a.get_slice("=", 1))


func think(delta: float) -> Dictionary:
	var out := {"move": Vector2.ZERO, "slot": "", "aim": main.aim_point}
	if main.hero.dead:
		return out
	_strafe_t -= delta
	if _strafe_t <= 0.0:
		_strafe_t = randf_range(1.2, 2.4)
		_strafe = -_strafe
	# armas: oleadas 1-2 Sal + Azufre; en la 3 pulsa "2" (Aurum sustituye a la Sal)
	var w: int = main.encounter.index
	if w <= 1 and main.equipped != [&"sal", &"azufre"]:
		main._set_equipped([&"sal", &"azufre"])
	elif w >= 2 and not (&"aurum" in main.equipped):
		main._toggle_weapon(&"aurum")
	var dodge := _danger()
	if dodge != Vector2.ZERO:
		out["move"] = dodge
		return out
	var h: Vector2 = main.halbert.position
	var alive: Array = main.enemies.filter(func(e): return not e.dead)
	if alive.is_empty():
		var c: Vector2 = main.grid_to_screen(Vector2(6.0, 6.0))
		if Iso.dist_units(h, c) > 0.8:
			out["move"] = Iso.to_world(c - h).normalized()
		return out
	alive.sort_custom(func(a, b): return Iso.dist_units(h, a.position) < Iso.dist_units(h, b.position))
	var nearest: Enemy = alive[0]
	var plan := _plan_sal_azufre(alive) if &"sal" in main.equipped else _plan_azufre_aurum(alive)
	var want_d: float = plan.get("range", 4.0)
	if plan.has("slot") and _ready(plan["slot"]) and plan["dist"] <= plan.get("max", 99.0):
		out["slot"] = plan["slot"]
		out["aim"] = plan["aim"]
		return out
	# moverse: acercarse o alejarse del objetivo, rodeandole un poco
	var tgt: Enemy = plan.get("target", nearest)
	var to := Iso.to_world(tgt.position - h) / Iso.PPU
	var d := to.length()
	var mv := Vector2.ZERO
	if d > want_d + 0.4:
		mv = to.normalized()
	elif d < want_d - 0.6:
		mv = -to.normalized()
	mv += Vector2(-to.y, to.x).normalized() * _strafe * 0.5
	# no quedarse rodeado: alejarse del que esta demasiado cerca
	var close := Iso.to_world(nearest.position - h) / Iso.PPU
	if close.length() < 1.6 and nearest != tgt:
		mv -= close.normalized() * 1.2
	# volver hacia el centro si se pega a un muro
	var g: Vector2 = main.screen_to_grid(h)
	if g.x < 2.0 or g.y < 2.0 or g.x > main.ROOM - 2.0 or g.y > main.ROOM - 2.0 or main.near_table(h, 0.7):
		mv += Iso.to_world(main.grid_to_screen(Vector2(6, 6)) - h).normalized() * 0.8
	out["move"] = mv.normalized() if mv.length() > 0.1 else Vector2.ZERO
	return out


func _ready(slot: String) -> bool:
	var a: AttackData = main._slot_attack(slot)
	return a != null and main.cooldowns.get(a.id, 0.0) <= 0.0 and not main.casting


func _dist(e: Enemy) -> float:
	return Iso.dist_units(main.halbert.position, e.position)


func _plan_sal_azufre(alive: Array) -> Dictionary:
	# 1) Polvora: llamarada sobre un cristalizado cercano (mejor si tiene otros cerca)
	var best: Enemy = null
	var best_n := -1
	for e in alive:
		if e.status.has(&"cristalizado") and _dist(e) < 5.0:
			var n := 0
			for o in alive:
				if o != e and Iso.dist_units(o.position, e.position) < 2.5:
					n += 1
			if n > best_n:
				best_n = n
				best = e
	if best != null:
		return {"slot": "b2", "aim": best.position, "dist": _dist(best), "max": 2.9, "range": 2.4, "target": best}
	var nearest: Enemy = alive[0]
	# 2) defensa: muro de escarcha si alguien se le echa encima
	if _dist(nearest) < 1.7 and _ready("p1"):
		return {"slot": "p1", "aim": nearest.position, "dist": 0.0, "range": 4.0}
	# 3) mina en el grupo
	for e in alive:
		var n := 0
		for o in alive:
			if Iso.dist_units(o.position, e.position) < 2.0:
				n += 1
		if n >= 3 and _dist(e) < 6.0 and _ready("p2"):
			return {"slot": "p2", "aim": e.position, "dist": _dist(e), "range": 4.0}
	# 4) lanza de cristal al que no esta cristalizado
	var t: Enemy = nearest
	for e in alive:
		if not e.status.has(&"cristalizado") and e.data.id != &"sentinel":
			t = e
			break
	return {"slot": "b1", "aim": t.position, "dist": _dist(t), "max": 7.5, "range": 4.2, "target": t}


func _plan_azufre_aurum(alive: Array) -> Dictionary:
	# centinela con escudo: iluminarlo (la luz pasa el escudo) y Calcinacion con la llamarada
	for e in alive:
		if e.data.shield and e.shield_up:
			if e.status.has(&"iluminado"):
				return {"slot": "b1", "aim": e.position, "dist": _dist(e), "max": 2.9, "range": 2.3, "target": e}
			return {"slot": "b2", "aim": e.position, "dist": _dist(e), "max": 9.0, "range": 3.4, "target": e}
	var nearest: Enemy = alive[0]
	# lanza solar si hay dos o mas en linea
	for e in alive:
		var dir: Vector2 = Iso.to_world(e.position - main.halbert.position).normalized()
		var n := 0
		for o in alive:
			var rel: Vector2 = Iso.to_world(o.position - main.halbert.position) / Iso.PPU
			if rel.dot(dir) > 0.0 and absf(rel.cross(dir)) < 0.6:
				n += 1
		if n >= 2 and _ready("p2"):
			return {"slot": "p2", "aim": e.position, "dist": _dist(e), "range": 4.0}
	if _dist(nearest) < 2.9:
		return {"slot": "b1", "aim": nearest.position, "dist": _dist(nearest), "max": 2.9, "range": 2.5, "target": nearest}
	return {"slot": "b2", "aim": nearest.position, "dist": _dist(nearest), "max": 9.0, "range": 3.6, "target": nearest}


func _danger() -> Vector2:
	## direccion para salir de un aviso o de un proyectil que viene hacia Halbert
	var h: Vector2 = main.halbert.position
	for t in main.ground_fx.get_children():
		if not (t is Telegraph) or t.modulate.a < 0.95:
			continue
		var src: Enemy = _source_of(t)
		var key: int = t.get_instance_id()
		if not _tele_seen.has(key):
			_tele_seen[key] = true
			var dodge := randf() < dodge_chance
			if src and src.data.id == &"acolyte_sal" and not _acolyte_let:
				_acolyte_let = true
				dodge = false
			if src:
				_decide[src.get_instance_id()] = dodge
		if src and not _decide.get(src.get_instance_id(), true):
			continue
		var rel: Vector2 = Iso.to_world(h - t.position) / Iso.PPU
		if t.shape == &"circle":
			if rel.length() < t.width + 0.5:
				return rel.normalized() if rel.length() > 0.05 else Vector2.RIGHT
		else:
			var along: float = rel.dot(t.dir)
			var off: float = rel.cross(t.dir)
			if along > -0.4 and along < t.length + 0.6 and absf(off) < t.width + 0.55:
				var side := Vector2(-t.dir.y, t.dir.x) * (-signf(off) if absf(off) > 0.02 else _strafe)
				return (side + t.dir * 0.15).normalized()
	for p in main.world.get_children():
		if not (p is Projectile) or not p.hostile or p._done:
			continue
		if p.source and is_instance_valid(p.source) and not _decide.get(p.source.get_instance_id(), true):
			continue
		var rel: Vector2 = Iso.to_world(h - p.position) / Iso.PPU
		var along: float = rel.dot(p.dir)
		var off: float = rel.cross(p.dir)
		if along > 0.0 and along < 3.5 and absf(off) < 0.7:
			return Vector2(-p.dir.y, p.dir.x) * (-signf(off) if absf(off) > 0.02 else _strafe)
	return Vector2.ZERO


func _source_of(t: Telegraph) -> Enemy:
	for e in main.enemies:
		if is_instance_valid(e) and e._tele == t:
			return e
	return null
