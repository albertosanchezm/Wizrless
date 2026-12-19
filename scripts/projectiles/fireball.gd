extends Area2D
## Fireball del jugador. Visual en modo partículas: llama de partículas,
## chispas, estela fina Trail2D (GDQuest) y luz. Al impactar instancia
## fireball_impact.tscn (ráfaga de partículas).

const SPEED := 220.0
const IMPACT_SCENE := preload("res://scenes/effects/fireball_impact.tscn")

## Read by BaseEnemy.receive_player_hit (ADR-0007 damage path).
var damage: int = 10
var element: StringName = &"fire"

var direction := Vector2.RIGHT

var _exploded := false


func _ready() -> void:
	# Arranca la estela en la posición de disparo (si no, sale desde el origen).
	($Trail2D as Line2D).points_local.fill(global_position)

	var trail := $Trail as CPUParticles2D
	trail.direction = -direction
	trail.color_ramp = _make_fire_gradient()
	trail.emitting = true

	add_to_group(&"player_projectile")
	$SFX.play()
	$LifeTimer.timeout.connect(queue_free)
	body_entered.connect(_on_body_entered)
	area_entered.connect(_on_area_entered)


func _physics_process(delta: float) -> void:
	position += direction * SPEED * delta


## Destruye la fireball dejando la explosión de impacto en su posición.
func explode() -> void:
	if _exploded:
		return
	_exploded = true
	var host := get_parent()
	if host != null:
		var impact := IMPACT_SCENE.instantiate() as Node2D
		impact.position = (host as Node2D).to_local(global_position) if host is Node2D else global_position
		host.add_child.call_deferred(impact)
	queue_free()


func _on_body_entered(_body: Node2D) -> void:
	explode()


func _on_area_entered(area: Area2D) -> void:
	if area.is_in_group(&"enemy_projectile"):
		explode()


func _make_fire_gradient() -> Gradient:
	var g := Gradient.new()
	g.set_offset(0, 0.0)
	g.set_color(0, Color(1.0, 0.8, 0.2, 1.0))
	g.set_offset(1, 1.0)
	g.set_color(1, Color(0.8, 0.1, 0.0, 0.0))
	return g
