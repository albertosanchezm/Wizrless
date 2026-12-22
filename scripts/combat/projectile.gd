class_name Projectile
extends Node2D
## Proyectil recto generico que vuela a la altura del ataque sobre su punto de suelo (position).
## El Y-sort del mundo lo ordena por su punto de suelo. El "arena" responde a las consultas de choque.
## hostile = lo lanza un enemigo: golpea a Halbert y lo para el Muro de escarcha.

var attack: AttackData
var arena: Node          # projectile_blocked(pos) -> bool, enemy_at(pos, radius_units) -> Node, fx_parent() -> Node
var dir := Vector2.RIGHT # direccion en el suelo (mundo, normalizada)
var travelled := 0.0     # unidades
var body: Node2D
var trail: Line2D
var light: PointLight2D
var _done := false
var hostile := false
var source: Node         # enemigo que lo lanzo (si hostile)


func setup(a: AttackData, ar: Node, ground_pos: Vector2, world_dir: Vector2) -> void:
	attack = a
	arena = ar
	position = ground_pos
	dir = world_dir.normalized()


func _ready() -> void:
	var sdir := Iso.to_screen(dir)
	body = Node2D.new()
	body.position = Iso.height(attack.height)
	add_child(body)
	# halo
	body.add_child(Vfx.glow_sprite(Color(attack.color, 0.75), 120.0))
	# la lanza, girada en pantalla y escorzada segun lo que se aleje en profundidad
	if attack.projectile_texture == null:
		# chispa sin forma: un nucleo brillante
		var c := Vfx.glow_sprite(Color(attack.color.lightened(0.5), 1.0), 54.0)
		body.add_child(c)
	var s := Sprite2D.new()
	s.texture = attack.projectile_texture if attack.projectile_texture else Vfx.radial()
	var len_px := attack.projectile_length * Iso.PPU * sdir.length()
	var k := len_px / float(s.texture.get_width())
	s.scale = Vector2(k, attack.projectile_length * Iso.PPU / float(s.texture.get_width()))
	s.rotation = sdir.angle()
	s.offset = Vector2(-s.texture.get_width() * 0.2, 0)  # la punta adelantada respecto al centro
	if attack.projectile_texture:
		body.add_child(s)
	var core := Vfx.glow_sprite(Color(0.85, 0.97, 1.0, 0.9), 46.0)
	core.position = sdir.normalized() * len_px * 0.3
	body.add_child(core)
	# estela: cinta aditiva con los ultimos puntos (coordenadas globales)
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
	trail.joint_mode = Line2D.LINE_JOINT_ROUND
	add_child(trail)
	# brillos que se desprenden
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
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 1))
	f.set_color(1, Color(1, 1, 1, 0))
	sp.color_ramp = f
	body.add_child(sp)
	# luz cian pequena sobre el suelo
	light = Vfx.point_light(attack.color, 150.0, 0.9)
	add_child(light)


func _process(delta: float) -> void:
	if _done:
		return
	var step_units := attack.speed * delta
	var n := int(ceil(step_units / 0.15))  # subpasos: no atravesar a nadie
	for i in n:
		position += Iso.to_screen(dir) * (step_units / n) * Iso.PPU
		travelled += step_units / n
		if hostile:
			if arena.player_hit_at(position, attack.radius):
				arena.hurt_player(attack, source, dir)
				_explode(1.0)
				return
			if arena.barrier_at(position):
				_explode(0.9)
				return
		else:
			var e: Node = arena.enemy_at(position, attack.radius)
			if e != null:
				arena.combat.hit(e, attack, position - Iso.to_screen(dir) * Iso.PPU, {"dir": dir})
				_explode(1.0)
				return
		if arena.projectile_blocked(position):
			_explode(0.85)
			return
		if travelled >= attack.reach:
			_explode(0.5)
			return
	trail.add_point(body.global_position)
	while trail.get_point_count() > 9:
		trail.remove_point(0)


func _explode(power: float) -> void:
	_done = true
	if attack.shard_texture:
		Vfx.shard_burst(arena.fx_parent(), position, attack.height, attack.shard_texture, attack.shard_cells,
				attack.color, int(10 * power) + 4, -Iso.to_screen(dir), power)
	else:
		Vfx.fire_burst(arena.fx_parent(), position, 0.4, attack.color, attack.color.lightened(0.6), 0.35 * power)
	queue_free()
