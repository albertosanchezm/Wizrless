class_name Enemy
extends Node2D
## Enemigo de prueba (soldado de la Orden): vida, destello y numeros al recibir dano, estados alterados
## (via StatusEffects) y persecucion sencilla de Halbert. Sin ataque propio todavia.

const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const RADIUS := 0.35        # unidades (choque con proyectiles y con otros enemigos)
const STOP_DIST := 1.7      # se detiene a esta distancia de Halbert (sin ataque propio aun)
const BAR_W := 70.0

@export var max_hp := 40.0
@export var speed := 1.5          # unidades/s
@export var aggro := 9.0          # unidades
@export var stride := 3.33        # avance del pie por ciclo walk a velocidad 1 (u/s)

var hp := 40.0
var dead := false
var facing := "se"
var arena: Node                   # target(), can_walk(pos), enemies, fx_parent()
var sprite: AnimatedSprite2D
var status: StatusEffects
var shell: Sprite2D
var frost_fx: CPUParticles2D
var bar: Node2D
var _mat: ShaderMaterial
var _flash := 0.0
var _hurt_t := 0.0
var _bar_shown := false
var _shell_tex: Texture2D
var _shell_pivot := Vector2.ZERO
var ash: AshDissolve


func setup(ar: Node, frames: SpriteFrames, foot_offset: Vector2, pos: Vector2, shell_tex: Texture2D,
		shell_pivot: Vector2) -> void:
	arena = ar
	position = pos
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = frames
	sprite.offset = foot_offset
	_shell_tex = shell_tex
	_shell_pivot = shell_pivot


func _ready() -> void:
	hp = max_hp
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/entity.gdshader")
	sprite.material = _mat
	add_child(sprite)
	sprite.play("idle_" + facing)
	sprite.animation_finished.connect(_on_anim_finished)
	status = StatusEffects.new()
	add_child(status)
	status.applied.connect(_on_status_applied)
	status.expired.connect(_on_status_expired)
	status.root_started.connect(_on_root_started)
	status.root_ended.connect(_on_root_ended)
	# coraza de cristal (inmovilizado)
	shell = Sprite2D.new()
	shell.texture = _shell_tex
	shell.centered = false
	shell.offset = -_shell_pivot
	shell.visible = false
	shell.modulate = Color(1, 1, 1, 0.92)
	add_child(shell)
	# escarcha: brillos que suben del cuerpo mientras dura el estado
	frost_fx = CPUParticles2D.new()
	frost_fx.emitting = false
	frost_fx.amount = 10
	frost_fx.lifetime = 0.9
	frost_fx.position = Iso.height(0.9)
	frost_fx.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	frost_fx.emission_rect_extents = Vector2(34, 80)
	frost_fx.texture = Vfx.radial()
	frost_fx.material = Vfx.additive()
	frost_fx.gravity = Vector2(0, -40)
	frost_fx.initial_velocity_min = 0.0
	frost_fx.initial_velocity_max = 15.0
	frost_fx.scale_amount_min = 0.04
	frost_fx.scale_amount_max = 0.09
	frost_fx.color = Color(0.7, 0.95, 1.0)
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 0))
	f.add_point(0.3, Color(1, 1, 1, 1))
	f.set_color(f.get_point_count() - 1, Color(1, 1, 1, 0))
	frost_fx.color_ramp = f
	add_child(frost_fx)
	ash = AshDissolve.new()
	add_child(ash)
	ash.finished.connect(_vanish)
	bar = _HealthBar.new()
	bar.enemy = self
	bar.position = Vector2(0, -238)
	bar.visible = false
	add_child(bar)


# ---------------------------------------------------------------- dano y estados
func take_hit(attack: AttackData, from_dir: Vector2) -> void:
	if dead:
		return
	hp = maxf(hp - attack.damage, 0.0)
	_flash = 1.0
	_bar_shown = true
	bar.visible = true
	bar.queue_redraw()
	Vfx.float_text(arena.fx_parent(), position + Iso.height(2.1), str(int(attack.damage)), Color(0.8, 0.95, 1.0))
	facing = _dir_name(-from_dir)
	if hp <= 0.0:
		_die()
		return
	if attack.status != null:
		status.apply(attack.status, attack.status_stacks)
	if not status.is_rooted():
		_hurt_t = 0.33
		sprite.speed_scale = 1.0
		sprite.play("hit_" + facing)


func _die() -> void:
	dead = true
	status.clear_all()
	sprite.speed_scale = 1.0
	sprite.play("death_" + facing)
	frost_fx.emitting = false
	var tw := create_tween()
	tw.tween_interval(0.4)
	tw.tween_property(bar, "modulate:a", 0.0, 0.3)


func _on_status_applied(data: StatusData, stacks: int) -> void:
	_mat.set_shader_parameter("tint_color", data.tint)
	_mat.set_shader_parameter("tint_amount", 0.25 + 0.15 * stacks)
	frost_fx.emitting = true
	frost_fx.amount = 6 + 6 * stacks
	bar.queue_redraw()


func _on_status_expired(_data: StatusData) -> void:
	_mat.set_shader_parameter("tint_amount", 0.0)
	frost_fx.emitting = false
	bar.queue_redraw()


func _on_root_started(data: StatusData) -> void:
	_mat.set_shader_parameter("tint_amount", 0.85)
	sprite.speed_scale = 0.0  # congelado en su pose
	shell.visible = true
	shell.scale = Vector2(0.4, 0.2)
	var tw := shell.create_tween()
	tw.tween_property(shell, "scale", Vector2(1.15, 1.15), 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Vfx.shard_burst(arena.fx_parent(), position, 0.5, load("res://assets/vfx/crystal/crystal_shards.png"), 4,
			data.tint, 8, Vector2.ZERO, 0.6)


func _on_root_ended(data: StatusData) -> void:
	# tambien al morir inmovilizado: la coraza estalla primero y despues el cuerpo se hace ceniza
	shell.visible = false
	sprite.speed_scale = 1.0
	Vfx.shard_burst(arena.fx_parent(), position, 0.9, load("res://assets/vfx/crystal/crystal_shards.png"), 4,
			data.tint, 22, Vector2.ZERO, 1.3)


func _on_anim_finished() -> void:
	if dead and sprite.animation.begins_with("death"):
		ash.start(_mat, arena.fx_parent(), position)
		return
	if not dead and sprite.animation.begins_with("hit"):
		sprite.play("idle_" + facing)


# ---------------------------------------------------------------- cenizas
func _vanish() -> void:
	arena.enemies.erase(self)
	queue_free()


# ---------------------------------------------------------------- persecucion
func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 8.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	if dead:
		return
	_hurt_t -= delta
	if status.is_rooted() or _hurt_t > 0.0:
		return
	var t: Vector2 = arena.target()
	var to := Iso.to_world(t - position) / Iso.PPU
	var d := to.length()
	if d > aggro or d < STOP_DIST:
		if d < STOP_DIST:
			facing = _dir_name(to)
		_play("idle_" + facing)
		return
	var v := speed * status.speed_multiplier()
	var want := to.normalized()
	# separacion entre enemigos
	for o in arena.enemies:
		if o == self or o.dead:
			continue
		var away := Iso.to_world(position - o.position) / Iso.PPU
		if away.length() < 1.15 and away.length() > 0.001:
			want += away.normalized() * (1.15 - away.length()) * 2.5
	want = want.normalized()
	# esquivar columnas y muros: probar desvios crecientes
	var chosen := Vector2.ZERO
	for a in [0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8]:
		var cand := want.rotated(a)
		if arena.can_walk(position + Iso.to_screen(cand) * 0.5 * Iso.PPU):
			chosen = cand
			break
	if chosen == Vector2.ZERO:
		_play("idle_" + facing)
		return
	position += Iso.to_screen(chosen) * v * Iso.PPU * delta
	facing = _dir_name(chosen)
	_play("walk_" + facing, v)


func _play(anim: String, move_speed := 0.0) -> void:
	sprite.speed_scale = move_speed / stride if anim.begins_with("walk") else 1.0
	if sprite.animation != anim:
		var fr := sprite.frame
		sprite.play(anim)
		if anim.begins_with("walk"):
			sprite.frame = fr


static func _dir_name(world_v: Vector2) -> String:
	var k := int(round(atan2(world_v.y, world_v.x) / (PI / 4.0))) % 8
	if k < 0:
		k += 8
	return DIRS[k]


class _HealthBar:
	extends Node2D
	## barra de vida sobre la cabeza (solo tras recibir dano) con las acumulaciones de estado como rombos
	var enemy: Enemy

	func _draw() -> void:
		var w := Enemy.BAR_W
		draw_rect(Rect2(-w / 2 - 2, -2, w + 4, 12), Color(0, 0, 0, 0.7))
		var k := enemy.hp / enemy.max_hp
		draw_rect(Rect2(-w / 2, 0, w * k, 8), Color(0.85, 0.18, 0.15))
		var row := 0
		for st in enemy.status.active():
			var d: StatusData = st["data"]
			for i in int(st["stacks"]):
				var c := Vector2(-14 + i * 14, -14 - row * 14)
				var pts := PackedVector2Array([c + Vector2(0, -6), c + Vector2(5, 0), c + Vector2(0, 6), c + Vector2(-5, 0)])
				draw_colored_polygon(pts, d.tint)
			row += 1
