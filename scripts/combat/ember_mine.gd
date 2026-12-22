class_name EmberMine
extends Node2D
## Mina de brasa: glifo incandescente en el suelo. Se arma enseguida y explota al contacto o al acabar su vida:
## area `radius`, dano y estado del ataque (cada alcanzado puede reaccionar, p. ej. Polvora).

const TRIGGER := 0.65      # unidades
const ARM := 0.35          # s

var attack: AttackData
var arena: Node
var _t := 0.0
var _done := false
var _glow: Sprite2D
var _light: PointLight2D


func setup(at: AttackData, ar: Node, ground_pos: Vector2) -> void:
	attack = at
	arena = ar
	position = ground_pos


func _ready() -> void:
	z_index = -1  # sobre el suelo, bajo los personajes
	_glow = Vfx.glow_sprite(attack.color, 90.0)
	_glow.scale = Vector2(_glow.scale.x * 1.4, _glow.scale.y * 0.7)
	add_child(_glow)
	var p := CPUParticles2D.new()
	p.amount = 14
	p.lifetime = 0.8
	p.texture = Vfx.radial()
	p.material = Vfx.additive()
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(34, 12)
	p.gravity = Vector2(0, -90)
	p.initial_velocity_max = 20.0
	p.scale_amount_min = 0.04
	p.scale_amount_max = 0.08
	p.color = attack.color.lightened(0.3)
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 1))
	f.set_color(1, Color(1, 1, 1, 0))
	p.color_ramp = f
	add_child(p)
	_light = Vfx.point_light(attack.color, 110.0, 0.8)
	add_child(_light)
	Vfx.fire_burst(arena.fx_parent(), position, 0.5, attack.color, Color(1, 0.8, 0.9), 0.4)


func _draw() -> void:
	# glifo: dos anillos (elipses 2:1) y una estrella de seis puntas
	var pulse := 0.6 + 0.4 * sin(_t * 9.0)
	var col := Color(attack.color.lightened(0.3), 0.55 + 0.4 * pulse)
	for r in [46.0, 34.0]:
		var pts := PackedVector2Array()
		for i in 33:
			var a := TAU * i / 32.0
			pts.append(Vector2(cos(a) * r, sin(a) * r * 0.5))
		draw_polyline(pts, col, 2.5, true)
	for k in 2:
		var tri := PackedVector2Array()
		for i in 4:
			var a := TAU * i / 3.0 + PI * k + _t * 0.8
			tri.append(Vector2(cos(a) * 30.0, sin(a) * 15.0))
		draw_polyline(tri, col, 2.0, true)


func _process(delta: float) -> void:
	if _done:
		return
	_t += delta
	queue_redraw()
	_light.energy = 0.6 + 0.3 * sin(_t * 9.0)
	if _t >= ARM:
		for e in arena.enemies:
			if not e.dead and Iso.dist_units(position, e.position) < TRIGGER + e.data.radius:
				_explode()
				return
	if _t >= attack.lifetime:
		_explode()


func _explode() -> void:
	_done = true
	Vfx.fire_burst(arena.fx_parent(), position, attack.radius, attack.color, Color(1.0, 0.85, 0.95), 1.4)
	arena.shake(8.0)
	arena.combat.area(position, attack.radius, attack)
	queue_free()
