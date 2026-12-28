class_name DeviumBoss
extends Enemy
## Cuerpo de Devium en el combate: un Enemy (golpes, estados, coraza de cristal al quedar inmovil) que no muere:
## al llegar a 0 cae de rodillas y avisa (defeated). La barra va en el HUD, no sobre la cabeza. La conducta la
## lleva DeviumFight. Escena: scenes/characters/devium.tscn.

signal defeated
signal damaged(amount: float)

## en la fase 2 el hielo le crece: mismas animaciones con otro dibujo
@export var phase2_frames: SpriteFrames

var invulnerable := true
var damage_mult := 1.0


func _ready() -> void:
	super._ready()
	bar.visible = false
	sprite.play("sit")


func take_damage(amount: float, color: Color, hit_dir: Vector2, big := false, _stagger := true) -> void:
	## aplomo total: los golpes no le interrumpen; aturdido recibe mas (damage_mult)
	if dead or invulnerable or hp <= 0.0:
		return
	amount *= damage_mult
	hp = maxf(hp - amount, 0.0)
	_flash = 1.0
	if _first_hit_f < 0:
		_first_hit_f = arena.frame
	Vfx.float_text(arena.fx_parent(), position + Side.height(body_h + 0.1), str(int(round(amount))), color,
			52 if big or damage_mult > 1.0 else 38)
	damaged.emit(amount)
	if hp <= 0.0:
		invulnerable = true
		status.clear_all()
		defeated.emit()


func _on_anim_finished() -> void:
	## los de un solo pase vuelven a quieto; la pelea decide el resto
	if sprite.animation in ["cast", "summon", "hit"]:
		sprite.play("idle")


func _process(delta: float) -> void:
	super._process(delta)
	bar.visible = false
	sprite.flip_h = facing < 0.0
