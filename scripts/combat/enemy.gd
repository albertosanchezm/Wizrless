class_name Enemy
extends Node2D
## Enemigo de la Orden en lateral: vida, golpes, estados alterados con su coraza de cristal, escudo frontal y muerte
## en cenizas. Cada tipo es una escena de scenes/characters/ heredada de enemigo.tscn, con sus nodos a la vista:
##   Sprite       animaciones (SpriteFrames .tres de assets/characters/)
##   Cuerpo/Caja  rectangulo donde recibe los golpes (de ahi salen body_h y radius)
##   PuntaVarita  de donde sale su magia; Tajo: de donde nace el tajo del guardia (mirando a la derecha)
##   IA           su conducta (NoviceAI, CatAI); sin ese nodo se queda quieto
## Vida, velocidad, ataque... siguen en `data` (data/enemies/*.tres).
## Interfaz que usa Combat: dead, role, data, status, blocks_from, shield_block_fx, break_shield, take_damage, push.

const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"

@export var data: EnemyData

var role: StringName
var body_h := 1.95            # alto del cuerpo (unidades): el de Cuerpo/Caja
var radius := 0.35            # medio ancho del cuerpo (unidades): el de Cuerpo/Caja
var cast_tip := Vector2(46, -128)   # de los pies a la punta de la varita al lanzar, mirando a la derecha (mundo)
var slash_from := Vector2(120, 0)   # de los pies al punto del suelo donde nace el tajo del guardia (mundo)
var max_hp := 40.0
var hp := 40.0
var dead := false
var facing := -1.0
var arena: Node
var shield_up := false
@onready var sprite: AnimatedSprite2D = $Sprite
@onready var status: StatusEffects = $Estados
@onready var shell: Sprite2D = $Coraza
@onready var ash: AshDissolve = $Cenizas
@onready var bar: EnemyBar = $Barra
var _mat: ShaderMaterial
var _flash := 0.0
var _push_v := 0.0
var _fx := {}
var _order := []
var _first_hit_f := -1      # fotograma de fisica (60/s) del primer golpe
# gravedad: los pies (position) se apoyan en la cara de arriba de una casilla "#" o una repisa "=", como Halbert. Sin
# suelo debajo (se abre un muro falso, le empujan a un hueco) cae con la gravedad de Halbert y aterriza
const CAIDA_MAX := 2600.0   # px/s
const GRAVEDAD := 2.0 * Halbert.JUMP_H / (Halbert.T_APEX * Halbert.T_APEX)
var falling := false
var en_salto := false       # el gato en su arco: la IA lleva la altura, sin gravedad
var cayo := 0.0             # px de la ultima caida (las oleadas no esperan a quien cae fuera de su sala)
var _vy := 0.0
var _y0 := 0.0


func setup(ar: Node, pos: Vector2) -> void:
	## al crear la escena, antes de anadirla al mundo
	arena = ar
	role = data.id
	max_hp = data.max_hp
	position = pos
	var box: CollisionShape2D = $Cuerpo/Caja
	var size := (box.shape as RectangleShape2D).size
	body_h = (size.y * 0.5 - box.position.y) / Side.PPU
	radius = size.x * 0.5 / Side.PPU
	if has_node("PuntaVarita"):
		cast_tip = $PuntaVarita.position
	if has_node("Tajo"):
		slash_from = $Tajo.position


func _ready() -> void:
	hp = max_hp
	_mat = sprite.material     # propio de cada uno (local a la escena)
	if data.rim_light > 0.0:
		_mat.set_shader_parameter("rim_amount", data.rim_light)
		_mat.set_shader_parameter("rim_color", data.rim_color)
	sprite.flip_h = facing < 0.0
	sprite.play("idle")
	sprite.frame = randi() % sprite.sprite_frames.get_frame_count("idle")
	sprite.animation_finished.connect(_on_anim_finished)
	status.root_resist = data.root_resist
	status.root_immunity = data.root_immunity
	status.stack_caps = data.status_caps
	status.applied.connect(_on_status_applied)
	status.expired.connect(_on_status_expired)
	status.root_started.connect(_on_root_started)
	status.root_ended.connect(_on_root_ended)
	status.ticked.connect(_on_status_ticked)
	ash.finished.connect(_vanish)
	bar.enemy = self
	bar.visible = false        # barra y rotulo solo tras el primer golpe o estado: asi los rotulos no se pisan en grupo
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
	var hw := radius * Side.PPU + r_px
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


func supported(p: Vector2) -> bool:
	## hay suelo bajo unos pies en p: piedra o repisa justo debajo
	var room: Room = arena.room
	var below := p + Vector2(0, 4.0)
	return room.solid_at(below) or room.one_way_at(below)


func can_stand(p: Vector2) -> bool:
	## se puede estar de pie en p: suelo debajo y sin piedra a la altura del cuerpo
	var room: Room = arena.room
	return supported(p) and not room.solid_at(p + Vector2(0, -20.0)) and not room.solid_at(p + Vector2(0, -body_h * Side.PPU * 0.5))


func _gravity(delta: float) -> void:
	if data is BossData or en_salto:
		return
	var room: Room = arena.room
	if not falling:
		if supported(position):
			return
		falling = true
		_vy = 0.0
		_y0 = position.y
		if sprite.sprite_frames.has_animation("hit"):
			sprite.play("hit")      # pose de caida: no tienen una propia
			sprite.pause()
	_vy = minf(_vy + GRAVEDAD * delta, CAIDA_MAX)
	var ny := position.y + _vy * delta
	# aterriza en la primera cara superior de suelo o repisa que cruce
	var ty := int(floor(position.y / Room.TILE)) + 1
	while float(ty) * Room.TILE <= ny:
		var top := Vector2(position.x, float(ty) * Room.TILE)
		if ty >= room.rows:
			break
		if supported(top - Vector2(0, 4.0)) and not room.solid_at(top - Vector2(0, 8.0)):
			position.y = top.y
			falling = false
			cayo = position.y - _y0
			_vy = 0.0
			sprite.play("idle")
			_push_v = 0.0
			return
		ty += 1
	position.y = ny
	if position.y > room.rows * Room.TILE + 400.0:
		# fuera del mundo: desaparece (cuenta como caido para oleadas y emboscadas)
		cayo = position.y - _y0
		hp = 0.0
		if not dead:
			_die()


func _process(delta: float) -> void:
	if not dead:
		_gravity(delta)
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 6.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	if absf(_push_v) > 1.0:
		var step := _push_v * delta
		var ahead := position + Vector2(signf(step) * (radius * Side.PPU + 4.0), -20.0)
		# un empujon puede echarle por un borde: la gravedad hace el resto
		if not arena.room.solid_at(ahead) and not arena.room.solid_at(ahead + Vector2(0, -body_h * Side.PPU * 0.5)):
			position.x += step
		_push_v = move_toward(_push_v, 0.0, 600.0 * delta)
