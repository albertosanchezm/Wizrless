class_name AshDissolve
extends Node
## Muerte en cenizas, reutilizable por cualquier enemigo con el shader comun (shaders/entity.gdshader):
## pausa, carbonizado a gris ceniza, disolucion con ruido y borde de brasa (la sombra horneada se va con el
## cuerpo), copos de ceniza y pavesas que suben con el aire, y una mancha tenue en el suelo que se borra.
## Al acabar emite `finished` (el dueno se libera). Los jefes pueden usar otra variante cambiando los export.

signal finished

@export var delay := 0.6
@export var char_time := 0.3
@export var duration := 1.4
@export var ember_color := Color(1.0, 0.45, 0.12)
@export var flake_color := Color(0.6, 0.58, 0.55)
@export var flakes := 64
@export var embers := 16
## zona de emision (px, semiejes) centrada a `emit_height` unidades sobre el suelo
@export var emit_extents := Vector2(60, 34)
@export var emit_height := 0.4
@export var smudge := true

var _mat: ShaderMaterial


static var _noise: NoiseTexture2D


static func noise() -> NoiseTexture2D:
	if _noise == null:
		var fn := FastNoiseLite.new()
		fn.noise_type = FastNoiseLite.TYPE_SIMPLEX
		fn.frequency = 0.035
		fn.fractal_octaves = 3
		_noise = NoiseTexture2D.new()
		_noise.noise = fn
		_noise.width = 256
		_noise.height = 256
		_noise.seamless = true
	return _noise


func start(mat: ShaderMaterial, fx_parent: Node, ground_pos: Vector2) -> void:
	_mat = mat
	_mat.set_shader_parameter("noise_tex", noise())
	_mat.set_shader_parameter("ember_color", ember_color)
	var tw := create_tween()
	tw.tween_interval(delay)
	tw.tween_method(_set_param.bind("char_amount"), 0.0, 1.0, char_time)
	tw.tween_callback(_particles.bind(fx_parent, ground_pos))
	tw.tween_method(_set_param.bind("dissolve"), 0.0, 1.0, duration).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
	tw.tween_interval(0.1)
	tw.tween_callback(finished.emit)


func _set_param(v: float, param: StringName) -> void:
	_mat.set_shader_parameter(param, v)


func _particles(fx_parent: Node, ground_pos: Vector2) -> void:
	# las particulas viven en el mundo: siguen flotando aunque el cuerpo ya se haya liberado
	var root := Node2D.new()
	root.position = ground_pos
	fx_parent.add_child(root)
	root.add_child(_emitter(flakes, 2.2, flake_color, false))
	root.add_child(_emitter(embers, 1.1, ember_color, true))
	var life := 2.4
	if smudge:
		var s := Sprite2D.new()
		s.texture = Vfx.radial()
		s.modulate = Color(0.07, 0.065, 0.06, 0.0)
		s.scale = Vector2(1.5, 0.75)
		root.add_child(s)
		var tw := s.create_tween()
		tw.tween_property(s, "modulate:a", 0.5, duration)
		tw.tween_interval(2.5)
		tw.tween_property(s, "modulate:a", 0.0, 3.0)
		life = duration + 5.6
	root.get_tree().create_timer(life).timeout.connect(root.queue_free)


func _emitter(n: int, life: float, col: Color, additive: bool) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.amount = n
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.0  # repartidas a lo largo de la disolucion
	p.lifetime_randomness = 0.4
	p.position = Side.height(emit_height)
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = emit_extents
	p.texture = Vfx.radial()
	if additive:
		p.material = Vfx.additive()
	p.direction = Vector2(0.35, -1)
	p.spread = 35.0
	p.gravity = Vector2(26, -28)  # el aire las eleva y las lleva hacia un lado
	p.initial_velocity_min = 15.0
	p.initial_velocity_max = 60.0
	p.scale_amount_min = 0.03 if additive else 0.05
	p.scale_amount_max = 0.06 if additive else 0.12
	p.color = col
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 0))
	f.add_point(0.15, Color(1, 1, 1, 1))
	f.set_color(f.get_point_count() - 1, Color(1, 1, 1, 0))
	p.color_ramp = f
	p.emitting = true
	return p
