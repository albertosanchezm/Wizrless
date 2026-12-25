class_name Projectile
extends Node2D
## Proyectil recto en lateral: sale de la punta del baculo en cualquier angulo. Choca con la piedra (no con las
## repisas atravesables), con los pilares de escarcha y con los enemigos. Mismo AttackData que en isometrica.

var attack: AttackData
var arena: Node          # room, barrier_at(p), enemy_at(p, r_units), combat, fx_parent()
var dir := Vector2.RIGHT
var travelled := 0.0     # unidades
var trail: Line2D
var _done := false


func setup(a: AttackData, ar: Node, from: Vector2, d: Vector2) -> void:
	attack = a
	arena = ar
	position = from
	dir = d.normalized()


func _ready() -> void:
	add_child(Vfx.glow_sprite(Color(attack.color, 0.75), 120.0))
	if attack.projectile_texture:
		var s := Sprite2D.new()
		s.texture = attack.projectile_texture
		var k := attack.projectile_length * Side.PPU / float(s.texture.get_width())
		s.scale = Vector2(k, k)
		s.rotation = dir.angle()
		s.offset = Vector2(-s.texture.get_width() * 0.2, 0)
		add_child(s)
	else:
		add_child(Vfx.glow_sprite(Color(attack.color.lightened(0.5), 1.0), 54.0))
	var core := Vfx.glow_sprite(Color(attack.color.lerp(Color.WHITE, 0.8), 0.9), 46.0 * maxf(attack.radius / 0.22, 1.0))
	core.position = dir * attack.projectile_length * Side.PPU * 0.3
	add_child(core)
	trail = Line2D.new()
	trail.top_level = true
	trail.width = 16.0
	var wc := Curve.new()
	wc.add_point(Vector2(0, 0.0))
	wc.add_point(Vector2(1, 1.0))
	trail.width_curve = wc
	var g := Gradient.new()
	g.set_color(0, Color(attack.color, 0.0))
	g.set_color(1, Color(attack.color.lightened(0.3), 0.8))
	trail.gradient = g
	trail.material = Vfx.additive()
	add_child(trail)
	var sp := CPUParticles2D.new()
	sp.local_coords = false
	sp.amount = 18
	sp.lifetime = 0.3
	sp.texture = Vfx.radial()
	sp.material = Vfx.additive()
	sp.spread = 180.0
	sp.gravity = Vector2(0, 120)
	sp.initial_velocity_min = 10.0
	sp.initial_velocity_max = 50.0
	sp.scale_amount_min = 0.05
	sp.scale_amount_max = 0.11
	sp.color = attack.color.lightened(0.35)
	add_child(sp)
	add_child(Vfx.point_light(attack.color, 150.0, 0.9))


func _process(delta: float) -> void:
	if _done:
		return
	var step_units := attack.speed * delta
	var n := int(ceil(step_units / 0.15))
	for i in n:
		position += dir * (step_units / n) * Side.PPU
		travelled += step_units / n
		var e: Node = arena.enemy_at(position, attack.radius)
		if e != null:
			arena.combat.hit(e, attack, position - dir * Side.PPU, {"dir": dir})
			_explode(1.0)
			return
		# proyectiles enemigos destructibles (dardos de Devium): el dardo de Halbert y el suyo se rompen los dos; la
		# Descarga (pierces_projectiles) rompe todos los que toca y sigue
		var lv = arena.get("level")
		if lv != null and lv.get("fight") != null and lv.fight.has_method("shard_at"):
			# esquirlas de la carga en el suelo: el disparo limpia unas casillas y acaba ahi
			if lv.fight.trail_hit(position, lv.fight.data.charge_trail_clear_pierce if attack.pierces_projectiles
					else lv.fight.data.charge_trail_clear):
				_explode(0.5)
				return
			var l: Node = lv.fight.shard_at(position, attack.radius * Side.PPU)
			if l != null:
				l.destroy_by_player()
				if not attack.pierces_projectiles:
					_explode(0.5)
					return
		if arena.room.solid_at(position) or arena.barrier_at(position):
			if arena.has_method("barrier_hit"):
				arena.barrier_hit(position, attack.damage * arena.power_factor())
			_explode(0.85)
			return
		if travelled >= attack.reach:
			_explode(0.5)
			return
	trail.add_point(global_position)
	while trail.get_point_count() > 9:
		trail.remove_point(0)


func _explode(power: float) -> void:
	_done = true
	if attack.shard_texture:
		Vfx.shard_burst(arena.fx_parent(), position, 0.0, attack.shard_texture, attack.shard_cells,
				attack.color, int(10 * power) + 4, -dir, power)
	else:
		Vfx.fire_burst(arena.fx_parent(), position, 0.4, attack.color, attack.color.lightened(0.6), 0.35 * power)
	queue_free()
