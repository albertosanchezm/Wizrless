class_name SaltCrescent
extends Node2D
## Tajo de Sal del guardia: media luna de Sal que sale del suelo donde baja la alabarda y corre a ras de suelo en
## linea recta. Es baja (attack.height unidades): se puede saltar. Se apaga contra la piedra, un pilar de escarcha
## o al final de la plataforma, y al acabar su alcance (attack.reach). La hoja de la alabarda no hace dano: solo
## este tajo. arena = main (room, halbert, hurt_player, barrier_at, fx_parent).

var arena: Node
var atk: EnemyAttackData
var dir := 1.0
var speed := 450.0
var life := 1.0
var hit_h := 80.0          # alto del tajo (px de mundo)
var _arc: Polygon2D
var _glow: Sprite2D
var _t := 0.0


func setup(ar: Node, a: EnemyAttackData, from: Vector2, facing: float) -> void:
	arena = ar
	atk = a
	position = from
	dir = signf(facing)
	speed = a.speed * Side.PPU
	life = a.reach / a.speed
	hit_h = a.height * Side.PPU


func _ready() -> void:
	z_index = 3
	_glow = Vfx.glow_sprite(Color(atk.color, 0.45), hit_h * 1.6)
	_glow.position = Vector2(0, -hit_h * 0.5)
	add_child(_glow)
	_arc = Polygon2D.new()
	_arc.polygon = _crescent(hit_h, 26.0)
	_arc.color = Color(atk.color.lightened(0.35), 0.9)
	_arc.material = Vfx.additive()
	_arc.scale.x = dir
	add_child(_arc)
	var core := Polygon2D.new()
	core.polygon = _crescent(hit_h * 0.8, 10.0)
	core.position = Vector2(dir * 6.0, -hit_h * 0.1)
	core.color = Color(1, 1, 1, 0.85)
	core.material = Vfx.additive()
	core.scale.x = dir
	add_child(core)
	Vfx.shard_burst(arena.fx_parent(), position, 0.0, load(Enemy.SHARDS), 4, atk.color, 8, Vector2(dir, -1), 0.7)


static func _crescent(h: float, thick: float) -> PackedVector2Array:
	## media luna vertical que mira hacia delante (+x), con la base en y = 0
	var pts := PackedVector2Array()
	var n := 12
	for k in n + 1:
		var a := PI * (float(k) / n - 0.5)
		pts.append(Vector2(cos(a) * thick * 1.6, -h * 0.5 + sin(a) * h * 0.5))
	for k in range(n, -1, -1):
		var a := PI * (float(k) / n - 0.5)
		pts.append(Vector2(cos(a) * thick * 0.4 - thick * 0.6, -h * 0.5 + sin(a) * h * 0.42))
	return pts


func _physics_process(delta: float) -> void:
	_t += delta
	life -= delta
	position.x += dir * speed * delta
	_glow.scale = Vector2.ONE * (1.0 + 0.12 * sin(_t * 30.0))
	var ahead := position + Vector2(dir * 20.0, -hit_h * 0.5)
	if life <= 0.0 or arena.room.solid_at(ahead) or arena.barrier_at(ahead) \
			or arena.room.surface_below(position + Vector2(0, -4.0), 70.0) == null:
		_fizzle()
		return
	var h: Node2D = arena.halbert
	var rel: Vector2 = h.position - position
	# Halbert tiene los pies en h.position: le alcanza si esta a su altura y no lo ha saltado
	if absf(rel.x) < 30.0 and rel.y > -hit_h and rel.y < 12.0:
		arena.hurt_player(atk.damage, Vector2(dir, 0))
		arena.bolts["tajo_aciertos"] = int(arena.bolts.get("tajo_aciertos", 0)) + 1
		_fizzle()
	elif absf(rel.x) < 30.0 and rel.y <= -hit_h and not has_meta("jumped"):
		arena.bolts["tajo_saltados"] = int(arena.bolts.get("tajo_saltados", 0)) + 1
		set_meta("jumped", true)


func _fizzle() -> void:
	var f := Vfx.glow_sprite(Color(atk.color, 0.8), hit_h)
	f.position = position + Vector2(0, -hit_h * 0.4)
	arena.fx_parent().add_child(f)
	var tw := f.create_tween()
	tw.tween_property(f, "scale", Vector2(1.6, 1.6), 0.2)
	tw.parallel().tween_property(f, "modulate:a", 0.0, 0.2)
	tw.tween_callback(f.queue_free)
	queue_free()
