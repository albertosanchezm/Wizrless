class_name Enemy
extends Node2D
## Enemigo de prueba (soldado de la Orden y variantes): vida, destello y numeros al recibir dano, estados
## alterados (StatusEffects) con su respuesta visual, empuje, muerte en cenizas y persecucion sencilla.
## Variantes (`role`): soldier; acolyte (acolito de Sal: llega cristalizado y el estado se le renueva);
## sentinel (centinela: escudo magico frontal que para el dano por delante, no la luz, hasta que lo rompe
## una reaccion que rompa escudos o se le ataca por la espalda). Sin ataque propio todavia.

const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const RADIUS := 0.35        # unidades (choque con proyectiles y con otros enemigos)
const STOP_DIST := 1.7      # se detiene a esta distancia de Halbert (sin ataque propio aun)
const BAR_W := 70.0
const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"

@export var role: StringName = &"soldier"
@export var max_hp := 40.0
@export var speed := 1.5          # unidades/s
@export var aggro := 16.0         # unidades
@export var stride := 3.33        # avance del pie por ciclo walk a velocidad 1 (u/s)

var hp := 40.0
var dead := false
var facing := "se"
var arena: Node                   # target(), can_walk(pos), enemies, fx_parent()
var sprite: AnimatedSprite2D
var status: StatusEffects
var shell: Sprite2D
var bar: Node2D
var shield: Node2D               # solo centinela
var shield_up := false
var ash: AshDissolve
var acolyte_status: StatusData   # estado que el acolito lleva siempre
var _mat: ShaderMaterial
var _flash := 0.0
var _hurt_t := 0.0
var _push_t := 0.0
var _renew_t := 0.0
var _shell_tex: Texture2D
var _shell_pivot := Vector2.ZERO
var _fx := {}                    # id de estado -> CPUParticles2D
var _order := []                 # ids de estado por orden de aplicacion (el ultimo tine)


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
	status.ticked.connect(_on_status_ticked)
	shell = Sprite2D.new()
	shell.texture = _shell_tex
	shell.centered = false
	shell.offset = -_shell_pivot
	shell.visible = false
	shell.modulate = Color(1, 1, 1, 0.92)
	add_child(shell)
	ash = AshDissolve.new()
	add_child(ash)
	ash.finished.connect(_vanish)
	bar = _HealthBar.new()
	bar.enemy = self
	bar.position = Vector2(0, -238)
	bar.visible = role != &"soldier"
	add_child(bar)
	if role == &"sentinel":
		shield = _Shield.new()
		shield.enemy = self
		add_child(shield)
		shield_up = true
	if role == &"acolyte" and acolyte_status:
		status.apply(acolyte_status, 1, &"acolito", true)


# ---------------------------------------------------------------- dano y estados
func blocks_from(hit_dir: Vector2) -> bool:
	## escudo frontal: para lo que llega por delante (hit_dir = direccion de avance del golpe, mundo)
	if not shield_up or dead:
		return false
	var front := Iso.to_world(arena.target() - position).normalized()
	return (-hit_dir.normalized()).dot(front) > 0.15


func shield_block_fx(hit_dir: Vector2) -> void:
	shield.pulse()
	Vfx.float_text(arena.fx_parent(), position + Iso.height(2.1), "bloqueado", Color(0.85, 0.8, 1.0), 26)


func break_shield() -> void:
	if not shield_up:
		return
	shield_up = false
	shield.shatter()


func take_damage(amount: float, color: Color, hit_dir: Vector2, big := false, stagger := true) -> void:
	if dead:
		return
	hp = maxf(hp - amount, 0.0)
	_flash = 1.0
	bar.visible = true
	bar.queue_redraw()
	Vfx.float_text(arena.fx_parent(), position + Iso.height(2.1), str(int(round(amount))), color, 52 if big else 38)
	if hit_dir.length() > 0.01:
		facing = _dir_name(-hit_dir)
	if hp <= 0.0:
		_die()
		return
	if stagger and not status.is_rooted() and _push_t <= 0.0:
		_hurt_t = 0.33
		sprite.speed_scale = 1.0
		sprite.play("hit_" + facing)


func push(world_vec_units: Vector2) -> void:
	## empuje sobre el suelo, sin atravesar muros ni columnas
	if dead or status.is_rooted():
		return
	var to := position
	var step := Iso.to_screen(world_vec_units) / 8.0 * Iso.PPU
	for i in 8:
		if arena.can_walk(to + step):
			to += step
	_push_t = 0.25
	var tw := create_tween()
	tw.tween_property(self, "position", to, 0.25).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


func _die() -> void:
	dead = true
	status.clear_all()
	if shield_up:
		break_shield()
	sprite.speed_scale = 1.0
	sprite.play("death_" + facing)
	var tw := create_tween()
	tw.tween_interval(0.4)
	tw.tween_property(bar, "modulate:a", 0.0, 0.3)


func _on_status_ticked(data: StatusData, dmg: float) -> void:
	take_damage(dmg, data.tint.lightened(0.2), Vector2.ZERO, false, false)
	arena.combat.log_tick(self, data, dmg)


func _on_status_applied(data: StatusData, stacks: int) -> void:
	_order.erase(data.id)
	_order.append(data.id)
	_retint()
	var p: CPUParticles2D = _fx.get(data.id)
	if p == null:
		p = _status_particles(data)
		_fx[data.id] = p
		add_child(p)
	p.emitting = true
	p.amount = 6 + 6 * stacks
	bar.queue_redraw()


func _on_status_expired(data: StatusData) -> void:
	_order.erase(data.id)
	_retint()
	if _fx.has(data.id):
		_fx[data.id].emitting = false
	bar.queue_redraw()


func _retint() -> void:
	if _order.is_empty():
		_mat.set_shader_parameter("tint_amount", 0.0)
		return
	var id: StringName = _order[-1]
	var d := status.get_data(id)
	if d == null:
		return
	_mat.set_shader_parameter("tint_color", d.tint)
	_mat.set_shader_parameter("tint_amount", 0.85 if status.is_rooted() else 0.22 + 0.13 * status.stacks_of(id))


func _status_particles(d: StatusData) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.emitting = false
	p.lifetime = 0.9
	p.position = Iso.height(0.9)
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(34, 80)
	p.texture = Vfx.radial()
	p.material = Vfx.additive()
	p.gravity = Vector2(0, -40)
	p.initial_velocity_min = 0.0
	p.initial_velocity_max = 15.0
	p.scale_amount_min = 0.04
	p.scale_amount_max = 0.09
	p.color = d.tint.lightened(0.35)
	match d.particles:
		&"fire":
			# lenguas de fuego que suben rapido y se apagan
			p.lifetime = 0.55
			p.emission_rect_extents = Vector2(30, 70)
			p.gravity = Vector2(0, -260)
			p.initial_velocity_max = 40.0
			p.scale_amount_min = 0.1
			p.scale_amount_max = 0.22
			var sc := Curve.new()
			sc.add_point(Vector2(0, 1))
			sc.add_point(Vector2(1, 0.2))
			p.scale_amount_curve = sc
			p.color = d.tint
		&"light":
			p.lifetime = 0.6
			p.gravity = Vector2.ZERO
			p.emission_rect_extents = Vector2(40, 90)
			p.scale_amount_min = 0.05
			p.scale_amount_max = 0.12
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 0))
	f.add_point(0.25, Color(1, 1, 1, 1))
	f.set_color(f.get_point_count() - 1, Color(1, 1, 1, 0))
	p.color_ramp = f
	return p


func _on_root_started(data: StatusData) -> void:
	_retint()
	sprite.speed_scale = 0.0  # congelado en su pose
	shell.visible = true
	shell.scale = Vector2(0.4, 0.2)
	var tw := shell.create_tween()
	tw.tween_property(shell, "scale", Vector2(1.15, 1.15), 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Vfx.shard_burst(arena.fx_parent(), position, 0.5, load(SHARDS), 4, data.tint, 8, Vector2.ZERO, 0.6)


func _on_root_ended(data: StatusData) -> void:
	# tambien al morir inmovilizado: la coraza estalla primero y despues el cuerpo se hace ceniza
	shell.visible = false
	sprite.speed_scale = 1.0
	Vfx.shard_burst(arena.fx_parent(), position, 0.9, load(SHARDS), 4, data.tint, 22, Vector2.ZERO, 1.3)


func _on_anim_finished() -> void:
	if dead and sprite.animation.begins_with("death"):
		ash.start(_mat, arena.fx_parent(), position)
		return
	if not dead and sprite.animation.begins_with("hit"):
		sprite.play("idle_" + facing)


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
	if role == &"acolyte" and acolyte_status and not status.has(acolyte_status.id):
		_renew_t += delta
		if _renew_t > 2.0:  # el acolito vuelve a cristalizarse
			_renew_t = 0.0
			status.apply(acolyte_status, 1, &"acolito", true)
	_hurt_t -= delta
	_push_t -= delta
	if shield:
		shield.queue_redraw()
	if status.is_rooted() or _hurt_t > 0.0 or _push_t > 0.0:
		return
	var t: Vector2 = arena.target()
	var to := Iso.to_world(t - position) / Iso.PPU
	var d := to.length()
	if d > aggro or d < STOP_DIST:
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
	# esquivar columnas, muros y barreras: probar desvios crecientes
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
	facing = _dir_name(to if role == &"sentinel" else chosen)  # el centinela siempre encara a Halbert
	_play("walk_" + facing, v)


func _play(anim: String, move_speed := 0.0) -> void:
	sprite.speed_scale = move_speed / stride if anim.begins_with("walk") else 1.0
	if status.is_rooted():
		sprite.speed_scale = 0.0
		return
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
	## barra de vida sobre la cabeza con las acumulaciones de estado como rombos; nombre de las variantes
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
		if enemy.role != &"soldier":
			var label := "Acólito de Sal" if enemy.role == &"acolyte" else "Centinela"
			var font := ThemeDB.fallback_font
			draw_string_outline(font, Vector2(-150, 30), label, HORIZONTAL_ALIGNMENT_CENTER, 300, 22, 6,
					Color(0, 0, 0, 0.8))
			draw_string(font, Vector2(-150, 30), label, HORIZONTAL_ALIGNMENT_CENTER, 300, 22,
					Color(0.85, 0.95, 1.0) if enemy.role == &"acolyte" else Color(0.9, 0.85, 1.0))


class _Shield:
	extends Node2D
	## escudo magico frontal: cortina curva delante del centinela, orientada hacia Halbert
	var enemy: Enemy
	var _pulse := 0.0
	var _broken := false
	var _alpha := 1.0

	func pulse() -> void:
		_pulse = 1.0

	func shatter() -> void:
		_broken = true
		Vfx.shard_burst(enemy.arena.fx_parent(), enemy.position, 1.0, load(Enemy.SHARDS), 4,
				Color(0.95, 0.85, 1.0), 20, Vector2.ZERO, 1.2)
		var tw := create_tween()
		tw.tween_property(self, "_alpha", 0.0, 0.35)
		tw.tween_callback(queue_free)

	func _process(delta: float) -> void:
		_pulse = maxf(_pulse - delta * 4.0, 0.0)
		queue_redraw()

	func _draw() -> void:
		var front := Iso.to_world(enemy.arena.target() - enemy.position).normalized()
		var base := front.angle()
		# delante (hacia camara) se dibuja sobre el cuerpo; detras, debajo
		show_behind_parent = false
		z_index = 1 if front.y > 0.0 else -1
		var n := 14
		var rx := 72.0
		var h := 2.0 * Iso.HEIGHT_PX
		var col := Color(0.8, 0.7, 1.0, (0.16 + 0.3 * _pulse) * _alpha)
		var edge := Color(0.95, 0.9, 1.0, (0.55 + 0.45 * _pulse) * _alpha)
		var bottom := PackedVector2Array()
		var top := PackedVector2Array()
		for i in n + 1:
			var a := base + deg_to_rad(-70.0 + 140.0 * i / n)
			var p := Iso.to_screen(Vector2(cos(a), sin(a)) * rx)
			bottom.append(p + Vector2(0, -4))
			top.append(p + Vector2(0, -h * (0.82 + 0.1 * sin(PI * i / n))))
		for i in n:
			var quad := PackedVector2Array([bottom[i], bottom[i + 1], top[i + 1], top[i]])
			draw_colored_polygon(quad, col)
		draw_polyline(top, edge, 3.0, true)
		draw_polyline(bottom, Color(edge, edge.a * 0.6), 2.0, true)
		draw_line(bottom[0], top[0], edge, 2.0, true)
		draw_line(bottom[n], top[n], edge, 2.0, true)
