class_name FrostWall
extends Node
## Muro de escarcha: muro corto de cristal perpendicular al apuntado. Bloquea a los enemigos (arena.can_walk
## consulta blocks()), cristaliza a quien lo toca y estalla al acabar su vida haciendo dano alrededor.

const TOUCH := 0.75        # unidades: distancia a la que "toca"
const TOUCH_EVERY := 0.7   # s entre cristalizaciones por contacto a un mismo enemigo

var attack: AttackData
var arena: Node
var a := Vector2.ZERO      # extremos en pantalla (suelo)
var b := Vector2.ZERO
var pieces: Array = []
var _t := 0.0
var _touch := {}           # enemigo -> tiempo hasta el siguiente contacto
var _done := false


func setup(at: AttackData, ar: Node, center: Vector2, aim_world: Vector2) -> void:
	attack = at
	arena = ar
	var perp := Vector2(-aim_world.y, aim_world.x).normalized()
	a = center + Iso.to_screen(perp) * attack.wall_length * 0.5 * Iso.PPU
	b = center - Iso.to_screen(perp) * attack.wall_length * 0.5 * Iso.PPU


func _ready() -> void:
	var tex: Texture2D = load("res://assets/vfx/crystal/crystal_shell.png")
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/vfx/crystal/vfx.json"))
	var piv := Vector2(meta["shell"]["pivot"][0], meta["shell"]["pivot"][1])
	var n := 5
	for i in n:
		var s := Sprite2D.new()
		s.texture = tex
		s.centered = false
		s.offset = -piv
		s.position = a.lerp(b, (i + 0.5) / n)
		s.flip_h = i % 2 == 1
		s.scale = Vector2(1.0, 0.05)
		s.modulate = Color(0.85, 0.97, 1.0, 0.95)
		arena.fx_parent().add_child(s)  # cada trozo con su propio punto de orden (Y-sort)
		pieces.append(s)
		var tw := s.create_tween()
		tw.tween_interval(0.04 * i)
		tw.tween_property(s, "scale", Vector2(1.0, 1.05 + 0.15 * sin(i * 2.3)), 0.16) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Vfx.shard_burst(arena.fx_parent(), s.position, 0.2, attack.shard_texture, attack.shard_cells, attack.color,
				5, Vector2(0, -1), 0.5)
	var li := Vfx.point_light(attack.color, 260.0, 0.7)
	li.position = (a + b) * 0.5
	arena.fx_parent().add_child(li)
	pieces.append(li)


func dist_units(p: Vector2) -> float:
	var wa := Iso.to_world(a)
	var wb := Iso.to_world(b)
	var wp := Iso.to_world(p)
	var t := clampf((wp - wa).dot(wb - wa) / maxf((wb - wa).length_squared(), 1.0), 0.0, 1.0)
	return (wp - wa.lerp(wb, t)).length() / Iso.PPU


func blocks(p: Vector2) -> bool:
	return not _done and dist_units(p) < 0.42


func _process(delta: float) -> void:
	if _done:
		return
	_t += delta
	for e in arena.enemies:
		if e.dead:
			continue
		var cd: float = _touch.get(e, 0.0) - delta
		if dist_units(e.position) < TOUCH and cd <= 0.0:
			e.status.apply(attack.status, 1, attack.id)
			cd = TOUCH_EVERY
		_touch[e] = cd
	if _t >= attack.lifetime:
		_explode()


func _explode() -> void:
	_done = true
	for s in pieces:
		if s is Sprite2D:
			Vfx.shard_burst(arena.fx_parent(), s.position, 0.7, attack.shard_texture, attack.shard_cells, attack.color,
					10, Vector2.ZERO, 1.1)
		s.queue_free()
	arena.shake(5.0)
	for e in arena.enemies.duplicate():
		if not e.dead and dist_units(e.position) < 1.1:
			arena.combat.hit(e, attack, a.lerp(b, 0.5))
	arena.barriers.erase(self)
	queue_free()
