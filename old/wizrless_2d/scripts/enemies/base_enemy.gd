class_name BaseEnemy
extends CharacterBody2D
## Shared base for every enemy and boss (ADR-0011, damage path in ADR-0007).
##
## Owns health, damage reception through [SpellInteractionEngine] and the
## side effects of statuses (speed modifier, burn DOT). Subclasses provide
## AI and override the virtual hooks below.

signal died
signal health_changed(current: int, maximum: int)

## Burn DOT: 1 HP every 0.8 s while BURNING (spell-interaction-engine.md).
const BURN_TICK := 0.8
const BURN_TICK_DAMAGE := 1
const BURN_COLOR := Color(1.0, 0.55, 0.1, 1.0)

## Default damage of a player projectile that does not declare its own.
const DEFAULT_PROJECTILE_DAMAGE := 10
## Default damage of the player melee hitbox.
const MELEE_DAMAGE := 10

## Flash blanco al recibir un golpe (no en ticks de quemadura).
const HIT_FLASH_SHADER := preload("res://assets/shaders/hit_flash.gdshader")
const HIT_FLASH_DURATION := 0.12

@export var max_health: int = 10

var health: int
var is_dead: bool = false
var player: CharacterBody2D = null
## { status: StringName -> expiry time in seconds }. Written only by SpellInteractionEngine.
var active_statuses: Dictionary = {}
## Multiply into velocity: 0.0 frozen/stunned, 0.5 slowed, 1.0 normal.
var speed_modifier: float = 1.0

var burn_timer: Timer

var _flash_material: ShaderMaterial = null
var _flash_tween: Tween = null


func _ready() -> void:
	health = max_health
	player = get_tree().get_first_node_in_group(&"player") as CharacterBody2D
	burn_timer = get_node_or_null(^"BurnTimer") as Timer
	if burn_timer == null:
		burn_timer = Timer.new()
		burn_timer.name = &"BurnTimer"
		add_child(burn_timer)
	burn_timer.wait_time = BURN_TICK
	burn_timer.one_shot = false
	burn_timer.timeout.connect(_on_burn_tick)
	_setup_hit_flash()
	SpellInteractionEngine.status_applied.connect(_on_sie_status_applied)
	SpellInteractionEngine.status_expired.connect(_on_sie_status_expired)


## Applies [param amount] damage of [param element] (&"" for element-free
## sources such as melee, hazards or burn ticks). The hit is resolved by
## [method SpellInteractionEngine.process_hit] before health is reduced.
func take_damage(amount: int, element: StringName = &"", color_override: Color = Color(0, 0, 0, 0)) -> void:
	if is_dead:
		return
	var final := SpellInteractionEngine.process_hit(self, amount, element)
	health = max(0, health - final)
	health_changed.emit(health, max_health)
	if final > 0:
		var color := color_override if color_override.a > 0.0 else _get_damage_color(element)
		DamageNumber.spawn(_get_damage_parent(), final,
				global_position + Vector2(randf_range(-12.0, 12.0), -40.0), color)
		if color_override != BURN_COLOR:
			play_hit_flash()
	_on_damaged(final)
	if health == 0 and not is_dead:
		is_dead = true
		_on_health_depleted()


## Routes a hit coming from the player. Projectiles may expose `damage` and
## `element` properties; defaults keep the current fireball behaviour.
func receive_player_hit(area: Area2D) -> void:
	if area.is_in_group(&"player_hitbox"):
		take_damage(MELEE_DAMAGE)
	elif area.is_in_group(&"player_projectile"):
		var dmg = area.get(&"damage")
		var element = area.get(&"element")
		take_damage(dmg if dmg is int else DEFAULT_PROJECTILE_DAMAGE,
				element if element is StringName else &"fire")
		if area.has_method(&"explode"):
			area.explode()
		else:
			area.queue_free()


## Pone la figura en blanco y la devuelve a su color en HIT_FLASH_DURATION.
func play_hit_flash() -> void:
	if _flash_material == null:
		return
	if _flash_tween and _flash_tween.is_valid():
		_flash_tween.kill()
	_flash_material.set_shader_parameter(&"flash_amount", 1.0)
	_flash_tween = create_tween()
	_flash_tween.tween_method(_set_flash_amount, 1.0, 0.0, HIT_FLASH_DURATION) \
			.set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)


## CanvasItem que recibe el flash. Por defecto el primer AnimatedSprite2D o
## Sprite2D hijo; los subclases pueden sobrescribirlo.
func _get_flash_target() -> CanvasItem:
	for child in get_children():
		if child is AnimatedSprite2D or child is Sprite2D:
			return child
	return null


func _setup_hit_flash() -> void:
	var target := _get_flash_target()
	if target == null or target.material != null:
		return
	_flash_material = ShaderMaterial.new()
	_flash_material.shader = HIT_FLASH_SHADER
	target.material = _flash_material


func _set_flash_amount(value: float) -> void:
	_flash_material.set_shader_parameter(&"flash_amount", value)


## Called after every hit, once health is updated. Override in subclasses.
func _on_damaged(_final_damage: int) -> void:
	pass


## Called once when health reaches 0. Override to dispatch death in the HSM.
func _on_health_depleted() -> void:
	pass


## Called when a status is applied or refreshed on this enemy.
func _on_status_applied(_status: StringName, _duration: float) -> void:
	pass


## Called when a status is removed from this enemy.
func _on_status_expired(_status: StringName) -> void:
	pass


## Node that receives floating damage numbers.
func _get_damage_parent() -> Node:
	return get_parent()


func _get_damage_color(element: StringName) -> Color:
	match element:
		&"fire":
			return BURN_COLOR
		&"ice":
			return Color(0.55, 0.85, 1.0, 1.0)
		_:
			return Color.WHITE


func _on_sie_status_applied(target: BaseEnemy, status: StringName, duration: float) -> void:
	if target != self:
		return
	match status:
		&"frozen", &"stunned":
			speed_modifier = 0.0
		&"slowed":
			speed_modifier = 0.5
		&"burning":
			if burn_timer.is_stopped():
				burn_timer.start()
	_on_status_applied(status, duration)


func _on_sie_status_expired(target: BaseEnemy, status: StringName) -> void:
	if target != self:
		return
	match status:
		&"frozen", &"stunned", &"slowed":
			if not (active_statuses.has(&"frozen") or active_statuses.has(&"stunned")):
				speed_modifier = 0.5 if active_statuses.has(&"slowed") else 1.0
		&"burning":
			burn_timer.stop()
	_on_status_expired(status)


func _on_burn_tick() -> void:
	take_damage(BURN_TICK_DAMAGE, &"", BURN_COLOR)
