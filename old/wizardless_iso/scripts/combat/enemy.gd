class_name Enemy
extends Node2D
## Enemigo de la Orden (antiguos companeros de Halbert). El tipo es un EnemyData (data/enemies/): aspecto,
## vida, distancia de combate, ataque magico con aviso, huida, frases, escudo frontal, estado permanente.
## La conducta la decide EnemyAI (componente comun); aqui se aplica: andar, encararse, lanzar el ataque
## (aviso -> soltar), recibir dano y estados, empuje, bocadillos y muerte en cenizas.

const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const BAR_W := 70.0
const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"

var data: EnemyData
var role: StringName              # = data.id (registro, demo)
var max_hp := 40.0
var hp := 40.0
var dead := false
var facing := "se"
var arena: Node                   # main
var sprite: AnimatedSprite2D
var status: StatusEffects
var ai: EnemyAI
var shell: Sprite2D
var bar: Node2D
var shield: Node2D               # solo si data.shield
var shield_up := false
var ash: AshDissolve
var _mat: ShaderMaterial
var _flash := 0.0
var _hurt_t := 0.0
var _push_t := 0.0
var _renew_t := 0.0
var _shell_tex: Texture2D
var _shell_pivot := Vector2.ZERO
var _fx := {}                    # id de estado -> CPUParticles2D
var _order := []                 # ids de estado por orden de aplicacion (el ultimo tine)
var _foot_offset := Vector2.ZERO
var _bob := 0.0
var _bubble_t := 0.0
# ataque en curso
var _atk_t := -1.0               # aviso restante (s); < 0 = sin ataque
var _atk_dir := Vector2.RIGHT
var _atk_point := Vector2.ZERO
var _atk_hold := false
var _tele: Telegraph
var _hand_glow: Sprite2D
var _dash_t := 0.0
var _spawn_t := 0.0


func setup(ar: Node, d: EnemyData, frames: SpriteFrames, foot_offset: Vector2, pos: Vector2, shell_tex: Texture2D,
		shell_pivot: Vector2) -> void:
	arena = ar
	data = d
	role = d.id
	max_hp = d.max_hp
	position = pos
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = frames
	_foot_offset = foot_offset
	sprite.offset = foot_offset
	sprite.scale = Vector2.ONE * d.sprite_scale
	sprite.self_modulate = d.tint
	_shell_tex = shell_tex
	_shell_pivot = shell_pivot


func _ready() -> void:
	hp = max_hp
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/entity.gdshader")
	sprite.material = _mat
	if data.flying:
		add_child(_GroundShadow.new())
	add_child(sprite)
	sprite.play("idle_" + facing)
	sprite.frame = randi() % maxi(sprite.sprite_frames.get_frame_count(sprite.animation), 1)
	sprite.animation_finished.connect(_on_anim_finished)
	sprite.frame_changed.connect(_on_frame)
	status = StatusEffects.new()
	add_child(status)
	status.applied.connect(_on_status_applied)
	status.expired.connect(_on_status_expired)
	status.root_started.connect(_on_root_started)
	status.root_ended.connect(_on_root_ended)
	status.ticked.connect(_on_status_ticked)
	ai = EnemyAI.new()
	ai.setup(self, data)
	add_child(ai)
	shell = Sprite2D.new()
	shell.texture = _shell_tex
	shell.centered = false
	shell.offset = -_shell_pivot
	shell.visible = false
	shell.modulate = Color(1, 1, 1, 0.92)
	shell.scale = Vector2.ONE * data.sprite_scale
	add_child(shell)
	ash = AshDissolve.new()
	add_child(ash)
	ash.finished.connect(_vanish)
	bar = _HealthBar.new()
	bar.enemy = self
	bar.position = Vector2(0, -238 * data.sprite_scale - data.float_height * Iso.HEIGHT_PX)
	add_child(bar)
	if data.shield:
		shield = _Shield.new()
		shield.enemy = self
		add_child(shield)
		shield_up = true
	if data.permanent_status:
		status.apply(data.permanent_status, 1, data.id, true)
	# aparicion: brota de un destello en el suelo
	_spawn_t = 0.5
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.45)
	var g := Vfx.glow_sprite(Color(data.label_color, 0.6), 220.0)
	g.position = position + Iso.height(0.6)
	arena.fx_parent().add_child(g)
	var tg := g.create_tween()
	tg.tween_property(g, "modulate:a", 0.0, 0.6)
	tg.tween_callback(g.queue_free)


# ---------------------------------------------------------------- dano y estados
func blocks_from(hit_dir: Vector2) -> bool:
	## escudo frontal: para lo que llega por delante (hit_dir = direccion de avance del golpe, mundo)
	if not shield_up or dead:
		return false
	var front := Iso.to_world(arena.target() - position).normalized()
	return (-hit_dir.normalized()).dot(front) > 0.15


func shield_block_fx(_hit_dir: Vector2) -> void:
	shield.pulse()
	if shield.can_say():
		Vfx.float_text(arena.fx_parent(), position + Iso.height(2.1), "bloqueado", Color(0.85, 0.8, 1.0), 26)


func break_shield() -> void:
	if not shield_up:
		return
	shield_up = false
	shield.shatter()


func take_damage(amount: float, color: Color, hit_dir: Vector2, big := false, stagger := true) -> void:
	if dead:
		return
	ai.alert()
	hp = maxf(hp - amount, 0.0)
	_flash = 1.0
	bar.queue_redraw()
	Vfx.float_text(arena.fx_parent(), position + Iso.height(2.1 * data.sprite_scale + data.float_height),
			str(int(round(amount))), color, 52 if big else 38)
	if hp <= 0.0:
		_die()
		return
	if data.barks_hurt.size() > 0 and hp < max_hp * 0.5 and randf() < 0.25:
		say(data.barks_hurt[randi() % data.barks_hurt.size()])
	# durante el aviso de un ataque no se le interrumpe: el ataque sale igual
	if stagger and _atk_t < 0.0 and not status.is_rooted() and _push_t <= 0.0:
		if hit_dir.length() > 0.01 and not data.shield:
			facing = _dir_name(-hit_dir)
		_hurt_t = 0.33
		sprite.speed_scale = 1.0
		if sprite.sprite_frames.has_animation("hit_" + facing):
			sprite.play("hit_" + facing)


func push(world_vec_units: Vector2) -> void:
	## empuje sobre el suelo, sin atravesar muros ni columnas
	if dead or status.is_rooted():
		return
	var to := position
	var step := Iso.to_screen(world_vec_units) / 8.0 * Iso.PPU
	for i in 8:
		if arena.can_walk(to + step, data.flying):
			to += step
	_push_t = 0.25
	var tw := create_tween()
	tw.tween_property(self, "position", to, 0.25).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


func _die() -> void:
	dead = true
	_cancel_attack()
	status.clear_all()
	if shield_up:
		break_shield()
	arena.combat.log_event("muerte", data.id, max_hp)
	sprite.speed_scale = 1.0
	if sprite.sprite_frames.has_animation("death_" + facing):
		sprite.play("death_" + facing)
	else:
		ash.start(_mat, arena.fx_parent(), position)
	var tw := create_tween()
	tw.tween_interval(0.4)
	tw.tween_property(bar, "modulate:a", 0.0, 0.3)


func _on_status_ticked(d: StatusData, dmg: float) -> void:
	take_damage(dmg, d.tint.lightened(0.2), Vector2.ZERO, false, false)
	arena.combat.log_tick(self, d, dmg)


func _on_status_applied(d: StatusData, stacks: int) -> void:
	_order.erase(d.id)
	_order.append(d.id)
	_retint()
	var p: CPUParticles2D = _fx.get(d.id)
	if p == null:
		p = Vfx.status_particles(d, data.sprite_scale, data.float_height)
		_fx[d.id] = p
		add_child(p)
	p.emitting = true
	p.amount = 6 + 6 * stacks
	bar.queue_redraw()


func _on_status_expired(d: StatusData) -> void:
	_order.erase(d.id)
	_retint()
	if _fx.has(d.id):
		_fx[d.id].emitting = false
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


func _on_root_started(d: StatusData) -> void:
	_cancel_attack()
	_retint()
	sprite.speed_scale = 0.0  # congelado en su pose
	shell.visible = true
	shell.position = Iso.height(data.float_height)
	shell.scale = Vector2(0.4, 0.2) * data.sprite_scale
	var tw := shell.create_tween()
	tw.tween_property(shell, "scale", Vector2(1.15, 1.15) * data.sprite_scale, 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Vfx.shard_burst(arena.fx_parent(), position, 0.5, load(SHARDS), 4, d.tint, 8, Vector2.ZERO, 0.6)


func _on_root_ended(d: StatusData) -> void:
	# tambien al morir inmovilizado: la coraza estalla primero y despues el cuerpo se hace ceniza
	shell.visible = false
	sprite.speed_scale = 1.0
	Vfx.shard_burst(arena.fx_parent(), position, 0.9, load(SHARDS), 4, d.tint, 22, Vector2.ZERO, 1.3)


func _on_anim_finished() -> void:
	if dead and sprite.animation.begins_with("death"):
		ash.start(_mat, arena.fx_parent(), position)
		return
	if not dead and _atk_t < 0.0 and not sprite.animation.begins_with("walk") \
			and not sprite.animation.begins_with("idle"):
		sprite.play("idle_" + facing)


func _vanish() -> void:
	arena.enemies.erase(self)
	queue_free()


# ---------------------------------------------------------------- frases
func on_spotted() -> void:
	if data.barks_see.size() > 0 and randf() < 0.7:
		say(data.barks_see[randi() % data.barks_see.size()])


func on_flee() -> void:
	if data.barks_flee.size() > 0:
		say(data.barks_flee[randi() % data.barks_flee.size()])


func say(text: String) -> void:
	if _bubble_t > 0.0 or dead:
		return
	_bubble_t = 2.6
	Vfx.speech_bubble(self, Iso.height(2.35 * data.sprite_scale + data.float_height) + Vector2(0, -40), text, 2.4)


# ---------------------------------------------------------------- ataque (aviso -> soltar)
func _begin_attack() -> void:
	var a: EnemyAttackData = data.attack
	var t: Vector2 = arena.target()
	_atk_dir = Iso.to_world(t - position).normalized()
	facing = _dir_name(_atk_dir)
	_atk_t = a.telegraph
	_atk_hold = false
	var anim := String(a.anim) + "_" + facing
	if not sprite.sprite_frames.has_animation(anim):
		anim = "idle_" + facing
	sprite.play(anim)
	var fps := sprite.sprite_frames.get_animation_speed(anim)
	# la animacion llega a su fotograma de soltar justo al acabar el aviso
	sprite.speed_scale = clampf(float(a.release_frame) / maxf(fps * a.telegraph, 0.01), 0.2, 2.0)
	var col := a.color
	match a.telegraph_shape:
		&"line":
			var start := position + Iso.to_screen(_atk_dir) * 0.3 * Iso.PPU
			var reach := _clear_length(start, _atk_dir, a.reach)
			_tele = Telegraph.make(arena.ground_fx, start, &"line", _atk_dir, reach, a.width, col, a.telegraph)
		&"circle":
			var dist := minf(Iso.dist_units(position, t), a.reach)
			_atk_point = position + Iso.to_screen(_atk_dir) * dist * Iso.PPU
			_tele = Telegraph.make(arena.ground_fx, _atk_point, &"circle", _atk_dir, 0.0, a.radius, col, a.telegraph)
	# brillo en el lanzador: crece durante el aviso
	_hand_glow = Vfx.glow_sprite(Color(col, 0.9), 40.0)
	_hand_glow.position = Iso.height(a.height * data.sprite_scale + data.float_height) + Iso.to_screen(_atk_dir) * 0.3 * Iso.PPU
	add_child(_hand_glow)
	var tw := _hand_glow.create_tween()
	tw.tween_property(_hand_glow, "scale", _hand_glow.scale * (3.2 if a.telegraph_shape == &"glow" else 2.2), a.telegraph)
	if a.telegraph_shape == &"glow" or data.flying:
		_mat.set_shader_parameter("tint_color", col.lightened(0.4))
		var tt := create_tween()
		tt.tween_method(func(v): _mat.set_shader_parameter("tint_amount", v), 0.0, 0.9, a.telegraph)


func _cancel_attack() -> void:
	_atk_t = -1.0
	_dash_t = 0.0
	if is_instance_valid(_tele):
		_tele.queue_free()
	if is_instance_valid(_hand_glow):
		_hand_glow.queue_free()


func _on_frame() -> void:
	if _atk_t > 0.0 and not _atk_hold and sprite.frame >= data.attack.release_frame - 1 \
			and not sprite.animation.begins_with("idle"):
		_atk_hold = true
		sprite.speed_scale = 0.0  # sostiene la pose hasta que acaba el aviso


func _release_attack() -> void:
	var a: EnemyAttackData = data.attack
	_atk_t = -1.0
	sprite.speed_scale = 1.2
	if is_instance_valid(_tele):
		_tele.fire()
	if is_instance_valid(_hand_glow):
		_hand_glow.queue_free()
	_retint()
	var origin := position + Iso.to_screen(_atk_dir) * 0.4 * Iso.PPU
	match a.kind:
		&"projectile":
			var p := Projectile.new()
			p.hostile = true
			p.source = self
			p.setup(a, arena, origin, _atk_dir)
			arena.fx_parent().add_child(p)
		&"wave":
			var start := position + Iso.to_screen(_atk_dir) * 0.3 * Iso.PPU
			var reach := _clear_length(start, _atk_dir, a.reach)
			var end := start + Iso.to_screen(_atk_dir) * reach * Iso.PPU
			var h := Iso.height(0.5)
			Vfx.beam(arena.fx_parent(), start + h, end + h, a.color, 30.0, 0.3)
			Vfx.beam(arena.fx_parent(), start, end, a.color.lightened(0.3), 16.0, 0.25)
			arena.shake(4.0)
			var hp_pos: Vector2 = arena.target()
			var rel := Iso.to_world(hp_pos - start) / Iso.PPU
			var along := rel.dot(_atk_dir)
			var off := absf(rel.cross(_atk_dir))
			if along >= -0.2 and along <= reach + 0.2 and off <= a.width + 0.3:
				arena.hurt_player(a, self, _atk_dir)
		&"burst":
			# se lanza al punto marcado (sin atravesar muros) y estalla
			var to := position
			var step := (_atk_point - position) / 10.0
			for i in 10:
				if arena.can_walk(to + step, data.flying):
					to += step
				else:
					break
			_dash_t = 0.25
			var tw := create_tween()
			tw.tween_property(self, "position", to, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.tween_callback(func(): _burst(a))


func _burst(a: EnemyAttackData) -> void:
	if dead:
		return
	Vfx.fire_burst(arena.fx_parent(), position, a.radius, a.color, a.color.lightened(0.6), 0.6)
	arena.shake(2.5)
	if Iso.dist_units(position, arena.target()) <= a.radius + 0.25:
		arena.hurt_player(a, self, _atk_dir)


func _clear_length(start: Vector2, dir: Vector2, reach: float) -> float:
	## alcance hasta el primer muro, columna o muro de escarcha
	var d := 0.0
	while d < reach:
		var p := start + Iso.to_screen(dir) * (d + 0.1) * Iso.PPU
		if arena.projectile_blocked(p) or arena.barrier_at(p):
			break
		d += 0.1
	return d


# ---------------------------------------------------------------- conducta
func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 8.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	_bubble_t -= delta
	if data.flying and not dead:
		# vuelo: balanceo suave
		_bob += delta
		var y := -data.float_height * Iso.HEIGHT_PX + sin(_bob * 3.2) * 7.0
		sprite.offset = _foot_offset + Vector2(0, y / data.sprite_scale)
	if dead:
		return
	if data.permanent_status and not status.has(data.permanent_status.id):
		_renew_t += delta
		if _renew_t > 2.0:  # vuelve a cubrirse con su estado
			_renew_t = 0.0
			status.apply(data.permanent_status, 1, data.id, true)
	_hurt_t -= delta
	_push_t -= delta
	_dash_t -= delta
	_spawn_t -= delta
	if shield:
		shield.queue_redraw()
	if status.is_rooted() or _push_t > 0.0 or _dash_t > 0.0 or _spawn_t > 0.0:
		return
	if _atk_t >= 0.0:
		_atk_t -= delta * (0.5 + 0.5 * status.speed_multiplier())  # ralentizado, tambien carga mas despacio
		if _atk_t <= 0.0:
			_release_attack()
		return
	if _hurt_t > 0.0:
		return
	var plan := ai.think(delta)
	if plan["attack"]:
		_begin_attack()
		return
	var mv: Vector2 = plan["move"]
	var v := data.speed * status.speed_multiplier() * mv.length()
	if v > 0.01:
		position += Iso.to_screen(mv.normalized()) * v * Iso.PPU * delta
	var face: Vector2 = plan["face"]
	if data.shield and ai.alerted:
		face = Iso.to_world(arena.target() - position)  # el centinela siempre encara a Halbert
	if face.length() > 0.01:
		facing = _dir_name(face)
	if v > 0.01:
		_play("walk_" + facing, v)
	else:
		_play("idle_" + facing)


func _play(anim: String, move_speed := 0.0) -> void:
	if status.is_rooted():
		sprite.speed_scale = 0.0
		return
	if not sprite.sprite_frames.has_animation(anim):
		anim = "idle_" + facing
	sprite.speed_scale = move_speed / data.stride if anim.begins_with("walk") else 1.0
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


class _GroundShadow:
	extends Node2D
	## sombra de contacto de las criaturas que flotan (su sprite no la trae horneada)
	func _draw() -> void:
		var pts := PackedVector2Array()
		for i in 24:
			var a := TAU * i / 24.0
			pts.append(Vector2(cos(a) * 30.0, sin(a) * 15.0))
		draw_colored_polygon(pts, Color(0, 0, 0, 0.28))


class _HealthBar:
	extends Node2D
	## barra de vida sobre la cabeza con las acumulaciones de estado como rombos y el nombre del tipo
	var enemy: Enemy

	func _draw() -> void:
		var w := Enemy.BAR_W * (0.7 if enemy.data.max_hp < 20.0 else 1.0)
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
		if enemy.data.show_label:
			var font := ThemeDB.fallback_font
			draw_string_outline(font, Vector2(-150, 30), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 22, 6,
					Color(0, 0, 0, 0.8))
			draw_string(font, Vector2(-150, 30), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 22,
					enemy.data.label_color)


class _Shield:
	extends Node2D
	## escudo magico frontal: cortina curva delante del centinela, orientada hacia Halbert
	var enemy: Enemy
	var _pulse := 0.0
	var _alpha := 1.0
	var _say_t := 0.0

	func pulse() -> void:
		_pulse = 1.0

	func can_say() -> bool:
		## "bloqueado" como mucho una vez cada 0,8 s (la Llamarada golpea muy seguido)
		if _say_t > 0.0:
			return false
		_say_t = 0.8
		return true

	func shatter() -> void:
		Vfx.shard_burst(enemy.arena.fx_parent(), enemy.position, 1.0, load(Enemy.SHARDS), 4,
				Color(0.95, 0.85, 1.0), 20, Vector2.ZERO, 1.2)
		var tw := create_tween()
		tw.tween_property(self, "_alpha", 0.0, 0.35)
		tw.tween_callback(queue_free)

	func _process(delta: float) -> void:
		_pulse = maxf(_pulse - delta * 4.0, 0.0)
		_say_t -= delta
		queue_redraw()

	func _draw() -> void:
		var front := Iso.to_world(enemy.arena.target() - enemy.position).normalized()
		var base := front.angle()
		# delante (hacia camara) se dibuja sobre el cuerpo; detras, debajo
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
