class_name FrostPillar
extends StaticBody2D
## Muro de escarcha en lateral: un pilar de cristal brota del suelo donde se apunta. Es pared y plataforma
## mientras dura (attack.lifetime), para los proyectiles, cristaliza a quien lo toca y al acabar estalla
## haciendo dano alrededor. Mismo AttackData (frost_wall) que el muro isometrico.

const KIT := "res://assets/environment/claustro_px/"
const W := 72.0              # ancho de la caja (px)
const RISE := 0.18           # s en brotar
const TOUCH := 0.45          # unidades de distancia para cristalizar por contacto
const TOUCH_EVERY := 0.7

var attack: AttackData
var arena: Node
var height := 171.0          # alto (px) hasta la repisa de arriba
var sprite: Sprite2D
var _shape: RectangleShape2D
var _col: CollisionShape2D
var _t := 0.0
var _touch := {}
var _done := false


func setup(a: AttackData, ar: Node, base: Vector2) -> void:
	attack = a
	arena = ar
	position = base


func _ready() -> void:
	collision_layer = 1
	collision_mask = 0
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KIT + "side_kit.json"))["pillar"]
	height = float(meta["pivot"][1]) - float(meta["top"])
	sprite = Sprite2D.new()
	sprite.texture = load(KIT + String(meta["file"]))
	sprite.centered = false
	sprite.offset = -Vector2(meta["pivot"][0], meta["pivot"][1])
	sprite.scale = Vector2(1.0, 0.05)
	add_child(sprite)
	_shape = RectangleShape2D.new()
	_shape.size = Vector2(W, 4.0)
	_col = CollisionShape2D.new()
	_col.shape = _shape
	_col.position = Vector2(0, -2.0)
	add_child(_col)
	var li := Vfx.point_light(attack.color, 260.0, 0.8)
	li.position = Vector2(0, -height * 0.6)
	add_child(li)
	Vfx.shard_burst(arena.fx_parent(), position, 0.0, attack.shard_texture, attack.shard_cells, attack.color, 12,
			Vector2(0, -1), 0.9)
	arena.shake(4.0)


func blocks(p: Vector2) -> bool:
	if _done:
		return false
	var rel := p - position
	var h := height * sprite.scale.y
	return absf(rel.x) <= W * 0.5 + 4.0 and rel.y <= 2.0 and rel.y >= -h - 6.0


func _dist_units(p: Vector2) -> float:
	## distancia de un punto a la caja del pilar
	var h := height * sprite.scale.y
	var q := Vector2(clampf(p.x, position.x - W * 0.5, position.x + W * 0.5), clampf(p.y, position.y - h, position.y))
	return p.distance_to(q) / Side.PPU


func _physics_process(delta: float) -> void:
	if _done:
		return
	_t += delta
	var k := clampf(_t / RISE, 0.0, 1.0)
	var s := 0.05 + 0.95 * (1.0 - pow(1.0 - k, 3.0))
	sprite.scale = Vector2(1.0, s)
	_shape.size = Vector2(W, maxf(height * s, 4.0))
	_col.position = Vector2(0, -_shape.size.y * 0.5)
	for e in arena.enemies:
		if e.dead:
			continue
		var cd: float = _touch.get(e, 0.0) - delta
		if _dist_units(e.center()) < TOUCH + e.data.radius and cd <= 0.0:
			e.status.apply(attack.status, 1, attack.id, false, -1.0, arena.is_power_attack(attack))
			cd = TOUCH_EVERY
		_touch[e] = cd
	if _t >= attack.lifetime:
		_explode()
	elif _t >= attack.lifetime - 0.6:
		sprite.modulate.a = 0.55 + 0.45 * absf(sin(_t * 22.0))  # aviso: va a estallar


func _explode() -> void:
	_done = true
	for i in 3:
		Vfx.shard_burst(arena.fx_parent(), position + Vector2(0, -height * (0.2 + 0.3 * i)), 0.0, attack.shard_texture,
				attack.shard_cells, attack.color, 10, Vector2.ZERO, 1.1)
	arena.shake(5.0)
	for e in arena.enemies.duplicate():
		if not e.dead and _dist_units(e.center()) < 1.1:
			arena.combat.hit(e, attack, position + Vector2(0, -height * 0.5))
	arena.barriers.erase(self)
	queue_free()
