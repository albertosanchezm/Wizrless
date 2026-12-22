class_name Hero
extends Node
## Vida de Halbert: dano recibido, destello y numeros rojos, invulnerabilidad breve tras cada golpe, golpe
## fuerte que interrumpe (animacion hit), estados alterados (Cristalizado del acolito, sin inmovilizarle mas
## de lo que permita el ataque) y muerte. Va de hijo del AnimatedSprite2D de Halbert; main lee hurt / dead /
## status para moverle y le pide `take_hit()` cuando un ataque enemigo le alcanza.

signal damaged(amount: float, attack: AttackData)
signal died
signal statuses_changed

const INVULN := 0.5
const SHARDS := "res://assets/vfx/crystal/crystal_shards.png"

var max_hp := 100.0
var hp := 100.0
var dead := false
var invuln := 0.0
var hurt := 0.0                 # s que dura la interrupcion de un golpe fuerte
var arena: Node
var sprite: AnimatedSprite2D
var status: StatusEffects
var shell: Sprite2D
var _mat: ShaderMaterial
var _flash := 0.0
var _fx := {}


func setup(ar: Node, spr: AnimatedSprite2D, shell_tex: Texture2D, shell_pivot: Vector2) -> void:
	arena = ar
	sprite = spr
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/entity.gdshader")
	sprite.material = _mat
	status = StatusEffects.new()
	add_child(status)
	status.applied.connect(func(d, stacks):
		_retint()
		var p: CPUParticles2D = _fx.get(d.id)
		if p == null:
			p = Vfx.status_particles(d)
			_fx[d.id] = p
			sprite.add_child(p)
		p.emitting = true
		p.amount = 6 + 6 * stacks
		statuses_changed.emit())
	status.expired.connect(func(d):
		if _fx.has(d.id):
			_fx[d.id].emitting = false
		_retint()
		statuses_changed.emit())
	status.root_started.connect(func(d):
		_retint()
		shell.visible = true
		shell.scale = Vector2(0.4, 0.2)
		var tw := shell.create_tween()
		tw.tween_property(shell, "scale", Vector2(1.1, 1.1), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Vfx.shard_burst(arena.fx_parent(), sprite.position, 0.5, load(SHARDS), 4, d.tint, 8, Vector2.ZERO, 0.6))
	status.root_ended.connect(func(d):
		shell.visible = false
		Vfx.shard_burst(arena.fx_parent(), sprite.position, 0.9, load(SHARDS), 4, d.tint, 16, Vector2.ZERO, 1.0))
	shell = Sprite2D.new()
	shell.texture = shell_tex
	shell.centered = false
	shell.offset = -shell_pivot
	shell.visible = false
	shell.modulate = Color(1, 1, 1, 0.9)
	sprite.add_child(shell)


func reset() -> void:
	hp = max_hp
	dead = false
	invuln = 0.0
	hurt = 0.0
	status.clear_all()
	_flash = 0.0
	_mat.set_shader_parameter("flash", 0.0)
	_mat.set_shader_parameter("dissolve", 0.0)
	_retint()


func rooted() -> bool:
	return status.is_rooted()


func speed_multiplier() -> float:
	return status.speed_multiplier()


func take_hit(attack: EnemyAttackData, source: Node, dir: Vector2) -> bool:
	## devuelve false si no le hizo nada (muerto o invulnerable)
	if dead or invuln > 0.0:
		return false
	var dmg := attack.damage
	hp = maxf(hp - dmg, 0.0)
	invuln = INVULN
	_flash = 1.0
	Vfx.float_text(arena.fx_parent(), sprite.position + Iso.height(2.1), str(int(round(dmg))),
			Color(1.0, 0.25, 0.2), 46 if attack.heavy else 38)
	arena.combat.log_player_hit(attack, source, dmg)
	arena.shake(5.0 if attack.heavy else 2.5)
	damaged.emit(dmg, attack)
	if hp <= 0.0:
		dead = true
		status.clear_all()
		sprite.speed_scale = 1.0
		sprite.play("death_" + sprite.animation.get_slice("_", 1))
		arena.combat.log_event("muerte_halbert", source.role if source else &"", 0.0)
		died.emit()
		return true
	if attack.status:
		status.apply(attack.status, attack.status_stacks, attack.id, false, attack.max_root_on_player)
	if attack.heavy and not status.is_rooted():
		hurt = 0.35
		sprite.speed_scale = 1.0
		sprite.play("hit_" + sprite.animation.get_slice("_", 1))
	return true


func _retint() -> void:
	var ids := status.ids()
	if ids.is_empty():
		_mat.set_shader_parameter("tint_amount", 0.0)
		return
	var d := status.get_data(ids[-1])
	_mat.set_shader_parameter("tint_color", d.tint)
	_mat.set_shader_parameter("tint_amount", 0.8 if status.is_rooted() else 0.2 + 0.12 * status.stacks_of(d.id))


func _process(delta: float) -> void:
	invuln -= delta
	hurt -= delta
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 7.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	# parpadeo suave mientras es invulnerable
	sprite.self_modulate.a = 0.75 if invuln > 0.0 and int(invuln * 20.0) % 2 == 0 and not dead else 1.0
	if status.is_rooted():
		sprite.speed_scale = 0.0
