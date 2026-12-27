class_name EnemyBolt
extends Node2D
## Proyectil de un enemigo (la Chispa de Sal del novicio): va en linea recta, se apaga contra la piedra o un pilar
## de escarcha y dana a Halbert si le toca. arena = main (room, halbert, hurt_player, barrier_at, fx_parent).

var arena: Node
var atk: EnemyAttackData
var dir := Vector2.RIGHT
var speed := 400.0
var life := 2.5 / 1.1     # alcance de siempre con la velocidad un 10 % mayor (2026-12-27)
var _core: Sprite2D
var _glow: Sprite2D


func setup(ar: Node, a: EnemyAttackData, from: Vector2, d: Vector2) -> void:
	arena = ar
	atk = a
	position = from
	dir = d.normalized()
	speed = a.speed * Side.PPU * 1.6


func _ready() -> void:
	z_index = 3
	_glow = Vfx.glow_sprite(Color(atk.color, 0.55), 70.0)
	add_child(_glow)
	_core = Vfx.glow_sprite(Color(1, 1, 1, 0.95), 22.0)
	add_child(_core)
	var trail := Line2D.new()
	trail.width = 10.0
	trail.default_color = Color(atk.color, 0.5)
	trail.points = PackedVector2Array([Vector2.ZERO, -dir * 46.0])
	trail.material = Vfx.additive()
	add_child(trail)


func _physics_process(delta: float) -> void:
	life -= delta
	position += dir * speed * delta
	_glow.scale = Vector2.ONE * (1.0 + 0.15 * sin(life * 40.0))
	if life <= 0.0 or arena.room.solid_at(position) or arena.barrier_at(position):
		_fizzle()
		return
	var h: Node2D = arena.halbert
	var rel := position - h.position
	if absf(rel.x) < 34.0 and rel.y < 8.0 and rel.y > -170.0:
		arena.hurt_player(atk.damage, dir)
		_fizzle()


func _fizzle() -> void:
	var f := Vfx.glow_sprite(Color(atk.color, 0.8), 60.0)
	f.position = position
	arena.fx_parent().add_child(f)
	var tw := f.create_tween()
	tw.tween_property(f, "scale", Vector2(1.8, 1.8), 0.18)
	tw.parallel().tween_property(f, "modulate:a", 0.0, 0.18)
	tw.tween_callback(f.queue_free)
	queue_free()
