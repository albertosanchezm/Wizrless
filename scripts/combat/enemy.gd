class_name Enemy
extends Node2D
## Enemigo de la Orden en lateral. Por ahora (M1 lateral) solo el cuerpo: vida, golpes, estados alterados con su
## coraza de cristal, escudo frontal y muerte en cenizas; la IA de plataformas llega en el siguiente hito.
## Interfaz que usa Combat: dead, role, data, status, blocks_from, shield_block_fx, break_shield, take_damage, push.

const BAR_W := 70.0
const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"
const BODY_H := 1.95          # alto del cuerpo por defecto (unidades) para los golpes

var data: EnemyData
var role: StringName
var body_h := BODY_H          # alto del cuerpo (unidades): del json del sprite ("height") si lo trae
var cast_tip := Vector2(46, -128)   # de los pies a la punta de la varita al lanzar, mirando a la derecha (mundo)
var slash_from := Vector2(120, 0)   # de los pies al punto del suelo donde nace el tajo del guardia (mundo)
var max_hp := 40.0
var hp := 40.0
var dead := false
var facing := -1.0
var arena: Node
var sprite: AnimatedSprite2D
var status: StatusEffects
var shell: Sprite2D
var bar: Node2D
var shield_up := false
var ash: AshDissolve
var _mat: ShaderMaterial
var _flash := 0.0
var _push_v := 0.0
var _fx := {}
var _order := []
var _shell_tex: Texture2D
var _shell_pivot := Vector2.ZERO
var _first_hit_f := -1      # fotograma de fisica (60/s) del primer golpe


func setup(ar: Node, d: EnemyData, ch: Dictionary, pos: Vector2, shell_tex: Texture2D, shell_pivot: Vector2) -> void:
	arena = ar
	data = d
	role = d.id
	max_hp = d.max_hp
	position = pos
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = ch["frames"]
	sprite.offset = ch["offset"]
	sprite.self_modulate = d.tint
	var meta: Dictionary = ch.get("meta", {})
	if meta.has("height"):
		body_h = float(meta["height"]) / Side.PPU
	if meta.has("cast_tip"):
		cast_tip = Vector2(meta["cast_tip"][0], meta["cast_tip"][1])
	if meta.has("slash_from"):
		slash_from = Vector2(meta["slash_from"][0], meta["slash_from"][1])
	_shell_tex = shell_tex
	_shell_pivot = shell_pivot


func _ready() -> void:
	hp = max_hp
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/entity.gdshader")
	sprite.material = _mat
	if data.rim_light > 0.0:
		_mat.set_shader_parameter("rim_amount", data.rim_light)
		_mat.set_shader_parameter("rim_color", data.rim_color)
	sprite.flip_h = facing < 0.0
	add_child(sprite)
	sprite.play("idle")
	sprite.frame = randi() % sprite.sprite_frames.get_frame_count("idle")
	sprite.animation_finished.connect(_on_anim_finished)
	status = StatusEffects.new()
	status.root_resist = data.root_resist
	status.root_immunity = data.root_immunity
	status.stack_caps = data.status_caps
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
	ash.emit_height = 0.9
	ash.emit_extents = Vector2(34, 70)
	ash.smudge = false
	add_child(ash)
	ash.finished.connect(_vanish)
	bar = _HealthBar.new()
	bar.enemy = self
	bar.position = Side.height(body_h + 0.35)
	bar.visible = false        # barra y rotulo solo tras el primer golpe o estado: asi los rotulos no se pisan en grupo
	add_child(bar)
	shield_up = data.shield
	if data.permanent_status:
		status.apply(data.permanent_status, 1, data.id, true)
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, 0.4)


func center() -> Vector2:
	return position + Side.height(body_h * 0.5)


func hit_test(p: Vector2, r_px: float) -> bool:
	## caja del cuerpo (pies en el origen) ampliada con el radio del golpe
	var rel := p - position
	var hw := data.radius * Side.PPU + r_px
	return absf(rel.x) <= hw and rel.y <= r_px and rel.y >= -body_h * Side.PPU - r_px


# ---------------------------------------------------------------- dano y estados
func blocks_from(hit_dir: Vector2) -> bool:
	## escudo frontal: para lo que llega por delante (hit_dir = hacia donde avanza el golpe)
	if not shield_up or dead:
		return false
	return signf(hit_dir.x) == -facing


func shield_block_fx(_hit_dir: Vector2) -> void:
	if Ajustes.texto_avisos_combate:
		Vfx.float_text(arena.fx_parent(), position + Side.height(body_h + 0.2), "bloqueado", Color(0.85, 0.8, 1.0), 26)


func break_shield() -> void:
	shield_up = false


func take_damage(amount: float, color: Color, hit_dir: Vector2, big := false, stagger := true) -> void:
	if dead:
		return
	hp = maxf(hp - amount, 0.0)
	_flash = 1.0
	if _first_hit_f < 0:
		_first_hit_f = arena.frame
	bar.visible = true
	bar.queue_redraw()
	Vfx.float_text(arena.fx_parent(), position + Side.height(body_h + 0.1), str(int(round(amount))), color, 52 if big else 38)
	if hp <= 0.0:
		_die()
		return
	if stagger and not status.is_rooted():
		sprite.speed_scale = 1.0
		sprite.play("hit")
		if absf(hit_dir.x) > 0.1:
			_push_v = signf(hit_dir.x) * 60.0


func push(world_vec_units: Vector2) -> void:
	if dead or status.is_rooted():
		return
	_push_v = world_vec_units.x * Side.PPU * 2.0


func _die() -> void:
	dead = true
	# tiempo de juego del primer golpe a la caida (informe de los pilotos)
	var key := "caida_%s_s" % data.id
	var l: Array = arena.bolts.get(key, [])
	l.append(snappedf((arena.frame - _first_hit_f) / 60.0, 0.1))
	arena.bolts[key] = l
	status.clear_all()
	arena.combat.log_event("muerte", data.id, max_hp)
	sprite.speed_scale = 1.0
	sprite.play("death")
	create_tween().tween_property(bar, "modulate:a", 0.0, 0.3)


func _on_status_ticked(d: StatusData, dmg: float) -> void:
	take_damage(dmg, d.tint.lightened(0.2), Vector2.ZERO, false, false)
	arena.combat.log_tick(self, d, dmg)


func _on_status_applied(d: StatusData, stacks: int) -> void:
	_order.erase(d.id)
	_order.append(d.id)
	_retint()
	var p: CPUParticles2D = _fx.get(d.id)
	if p == null:
		p = Vfx.status_particles(d, 1.0, 0.0)
		_fx[d.id] = p
		add_child(p)
	p.emitting = true
	p.amount = 6 + 6 * stacks
	bar.visible = true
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
	var d := status.get_data(_order[-1])
	if d == null:
		return
	_mat.set_shader_parameter("tint_color", d.tint)
	_mat.set_shader_parameter("tint_floor", d.tint_floor)
	_mat.set_shader_parameter("tint_gain", d.tint_gain)
	var amount := 0.85 if status.is_rooted() else d.tint_min + 0.13 * status.stacks_of(d.id)
	_mat.set_shader_parameter("tint_amount", amount * data.status_tint_scale)


func _on_root_started(d: StatusData) -> void:
	_retint()
	sprite.speed_scale = 0.0
	shell.visible = true
	shell.scale = Vector2(0.35, 0.2)
	var tw := shell.create_tween()
	tw.tween_property(shell, "scale", Vector2(0.78, 1.0), 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Vfx.shard_burst(arena.fx_parent(), position, 0.5, load(SHARDS), 4, d.tint, 8, Vector2.ZERO, 0.6)


func _on_root_ended(d: StatusData) -> void:
	shell.visible = false
	sprite.speed_scale = 1.0
	Vfx.shard_burst(arena.fx_parent(), position, 0.9, load(SHARDS), 4, d.tint, 22, Vector2.ZERO, 1.3)


func _on_anim_finished() -> void:
	if dead and sprite.animation == "death":
		if data.death_ash:
			ash.start(_mat, arena.fx_parent(), position)
		else:
			var tw := create_tween()   # su muerte ya se deshace en polvo: solo se apaga lo que quede
			tw.tween_property(self, "modulate:a", 0.0, 0.3)
			tw.tween_callback(_vanish)
		return
	if not dead and sprite.animation != "idle":
		sprite.play("idle")


func _vanish() -> void:
	arena.enemies.erase(self)
	arena.on_enemy_gone(self)
	queue_free()


func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 6.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	if absf(_push_v) > 1.0:
		var step := _push_v * delta
		var ahead := position + Vector2(signf(step) * (data.radius * Side.PPU + 4.0), -20.0)
		if not arena.room.solid_at(ahead) and arena.room.surface_below(position + Vector2(step, -4.0), 12.0) != null:
			position.x += step
		_push_v = move_toward(_push_v, 0.0, 600.0 * delta)


class _HealthBar:
	extends Node2D
	var enemy: Enemy

	func _draw() -> void:
		var w := Enemy.BAR_W
		draw_rect(Rect2(-w / 2 - 2, -2, w + 4, 12), Color(0, 0, 0, 0.7))
		draw_rect(Rect2(-w / 2, 0, w * enemy.hp / enemy.max_hp, 8), Color(0.85, 0.18, 0.15))
		var row := 0
		for st in enemy.status.active():
			var d: StatusData = st["data"]
			for i in int(st["stacks"]):
				var c := Vector2(-14 + i * 14, -14 - row * 14)
				draw_colored_polygon(PackedVector2Array([c + Vector2(0, -6), c + Vector2(5, 0), c + Vector2(0, 6),
						c + Vector2(-5, 0)]), d.tint)
			row += 1
		if enemy.data.show_label and Ajustes.mostrar_nombres:
			var font := ThemeDB.fallback_font
			draw_string_outline(font, Vector2(-150, 4), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 40, 8,
					Color(0, 0, 0, 0.8))
			draw_string(font, Vector2(-150, 4), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 40,
					enemy.data.label_color)
