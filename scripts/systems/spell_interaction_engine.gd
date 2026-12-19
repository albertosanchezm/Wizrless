extends Node
## SpellInteractionEngine — autoload (ADR-0001 slot #6, contract in ADR-0007).
##
## Owns the enemy damage interaction path: every elemental hit on a BaseEnemy
## goes through [method process_hit] before health is reduced. The engine is
## pure data + signals: it does not own enemy health, timers or visuals.
## Enemies react to [signal status_applied] / [signal status_expired].

## Emitted when a status + element pair triggers a registry interaction.
## [param interaction_name] is the interaction id (&"steam_burst", &"inferno"...),
## not the incoming element.
signal interaction_triggered(enemy: BaseEnemy, interaction_name: StringName, final_damage: int)
## Emitted whenever a status is applied or refreshed on an enemy.
signal status_applied(enemy: BaseEnemy, status: StringName, duration: float)
## Emitted when a status is removed, by expiry or by an interaction consuming it.
signal status_expired(enemy: BaseEnemy, status: StringName)

## Physics layer 3 (bit value 4): enemy bodies. Used by the Steam Burst AoE query.
const ENEMY_LAYER_MASK := 4

## Wildcard element key used by registry entries that match any element.
const ANY := &"any"

## [active_status, incoming_element] -> effect. Data only: add an interaction
## by adding an entry here, never by editing spell scripts.
const INTERACTION_REGISTRY: Dictionary = {
	[&"frozen",  &"fire"]:    { name = &"steam_burst", dmg_mult = 2.0, aoe_radius = 80.0, removes = true },
	[&"frozen",  &"rupture"]: { name = &"cryoblast",   dmg_mult = 3.0, stun_time = 1.5,   removes = true },
	[&"burning", &"ice"]:     { name = &"extinguish",  dmg_mult = 1.5, slow_frac = 0.5, slow_time = 2.0, removes = true },
	[&"marked",  &"any"]:     { name = &"amplify",     dmg_mult = 1.5,                    removes = true },
	[&"burning", &"fire"]:    { name = &"inferno",     bonus_dmg = 3,  refresh_dur = 4.0, removes = false },
}

## element -> primer status it applies. light, shadow, rupture: no entry.
const STATUS_APPLIERS: Dictionary = {
	&"ice":     { status = &"frozen",  duration = 3.0 },
	&"fire":    { status = &"burning", duration = 4.0 },
	&"conjure": { status = &"marked",  duration = 5.0 },
}

## Recursion guard: secondary hits issued by an interaction (Steam Burst AoE)
## skip the interaction check but still apply primer statuses.
var _processing_interaction: bool = false


## Resolves a hit on [param enemy]. Returns the final damage after any
## interaction multiplier/bonus. An empty [param element] (hazards, melee,
## burn ticks) never triggers interactions nor applies statuses.
func process_hit(enemy: BaseEnemy, base_damage: int, element: StringName) -> int:
	if enemy == null or element == &"":
		return base_damage

	var final_damage := base_damage
	var interaction_name: StringName = &""
	var now := _now()

	if not _processing_interaction:
		_processing_interaction = true
		for status: StringName in enemy.active_statuses.keys():
			var effect: Dictionary = INTERACTION_REGISTRY.get([status, element], {})
			if effect.is_empty():
				effect = INTERACTION_REGISTRY.get([status, ANY], {})
			if effect.is_empty():
				continue
			interaction_name = effect.name
			if effect.get("removes", false):
				_expire_status(enemy, status)
			final_damage = _apply_interaction(enemy, base_damage, effect, now)
			break
		_processing_interaction = false

	_apply_status_if_primer(enemy, element, now)

	if interaction_name != &"":
		interaction_triggered.emit(enemy, interaction_name, final_damage)

	return final_damage


## Returns true if [param enemy] currently has [param status].
func has_status(enemy: BaseEnemy, status: StringName) -> bool:
	return enemy != null and enemy.active_statuses.has(status)


func _process(_delta: float) -> void:
	var now := _now()
	for group: StringName in [&"enemy", &"boss"]:
		for node in get_tree().get_nodes_in_group(group):
			_tick_statuses(node as BaseEnemy, now)


func _tick_statuses(enemy: BaseEnemy, now: float) -> void:
	if enemy == null or enemy.is_dead:
		return
	for status: StringName in enemy.active_statuses.keys():
		if now >= enemy.active_statuses[status]:
			_expire_status(enemy, status)


func _apply_interaction(enemy: BaseEnemy, base_damage: int, effect: Dictionary, now: float) -> int:
	var final_damage := base_damage
	if effect.has("dmg_mult"):
		final_damage = floori(base_damage * float(effect.dmg_mult))
	if effect.has("bonus_dmg"):
		final_damage += int(effect.bonus_dmg)
	if effect.has("stun_time"):
		_apply_status(enemy, &"stunned", float(effect.stun_time))
	if effect.has("slow_frac"):
		_apply_status(enemy, &"slowed", float(effect.get("slow_time", 2.0)))
	if effect.has("refresh_dur"):
		# Inferno: BURNING stays and its duration restarts.
		_apply_status(enemy, &"burning", float(effect.refresh_dur))
	if effect.has("aoe_radius"):
		_steam_burst_aoe(enemy, base_damage, float(effect.aoe_radius))
	return final_damage


func _steam_burst_aoe(primary: BaseEnemy, base_damage: int, radius: float) -> void:
	if not primary.is_inside_tree():
		return
	var shape := CircleShape2D.new()
	shape.radius = radius
	var params := PhysicsShapeQueryParameters2D.new()
	params.shape = shape
	params.transform = Transform2D(0.0, primary.global_position)
	params.collision_mask = ENEMY_LAYER_MASK
	params.exclude = [primary.get_rid()]
	var hits: Array[Dictionary] = primary.get_world_2d().direct_space_state.intersect_shape(params)
	# _processing_interaction is still true here, so these secondary hits
	# cannot chain further interactions (no recursion overflow).
	for hit in hits:
		var target := hit.collider as BaseEnemy
		if target != null and not target.is_dead:
			target.take_damage(base_damage, &"fire")


func _apply_status_if_primer(enemy: BaseEnemy, element: StringName, _now_s: float) -> void:
	var applier: Dictionary = STATUS_APPLIERS.get(element, {})
	if applier.is_empty():
		return
	_apply_status(enemy, applier.status, float(applier.duration))


func _apply_status(enemy: BaseEnemy, status: StringName, duration: float) -> void:
	# Refreshes the expiry; statuses never stack.
	enemy.active_statuses[status] = _now() + duration
	status_applied.emit(enemy, status, duration)


func _expire_status(enemy: BaseEnemy, status: StringName) -> void:
	if not enemy.active_statuses.has(status):
		return
	enemy.active_statuses.erase(status)
	status_expired.emit(enemy, status)


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0
