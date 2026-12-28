class_name CatAI
extends NoviceAI
## IA del gato malvado (hoja de Alberto): patrulla andando su plataforma sin caerse; al ver a Halbert corre hacia
## el, se agazapa (aviso, data.attack.telegraph) y se abalanza en un arco corto; si queda pegado, da un zarpazo
## (el arco blanco de su hoja). Tras cada ataque se queda quieto un momento para poder darle. Es la excepcion a
## la regla de que los enemigos atacan con magia: su ataque es de zarpa, como lo dibujo Alberto.

const POUNCE_RANGE := 3.0      # unidades: desde aqui se abalanza
const POUNCE_LEN := 2.6        # unidades que cubre el salto como mucho
const POUNCE_TIME := 0.45
const POUNCE_H := 70.0         # px de mundo de alto del arco
const CLAW_HIT_AT := 0.28      # s del zarpazo en que golpea (fotograma 4 de 6 a 14 fps)
const RECOVER := 0.9           # s quieto tras atacar

var _from := 0.0
var _to := 0.0
var _hit_done := false


func _process(delta: float) -> void:
	if e.dead:
		e.sprite.position.y = 0.0
		set_process(false)
		return
	if e.falling:                 # cayendo: ni anda ni ataca
		e.en_salto = false
		return
	if state != "pounce":
		_bounds()
	if e.arena.dialogue_active:   # dialogo abierto: nadie ataca
		return
	if e.status.is_rooted() or (e.sprite.animation == "hit" and e.sprite.is_playing()):
		e.sprite.position.y = 0.0
		e.en_salto = false
		if state in ["crouch", "pounce", "claw"]:
			state = "recover"
			_t = RECOVER
		return
	var sees := sees_halbert()
	var hx: float = e.arena.halbert.position.x
	var d := absf(hx - e.position.x) / Side.PPU
	var spd := e.data.speed * Side.PPU
	cd = maxf(cd - delta, 0.0)
	match state:
		"patrol":
			if sees:
				state = "engage"
				_lost = 0.0
				return
			if _pause > 0.0:
				_pause -= delta
				_play("idle")
				return
			_face(dir)
			if not _ronda(dir * spd * 0.3, delta):
				dir = -dir
				_pause = randf_range(0.8, 1.6)
			_play("walk")
		"engage":
			_face(hx - e.position.x)
			_lost = 0.0 if sees else _lost + delta
			if _lost > LOSE_TIME:
				state = "patrol"
				return
			if cd <= 0.0 and sees and d <= 1.0:
				_start_claw()
			elif cd <= 0.0 and sees and d <= POUNCE_RANGE:
				state = "crouch"
				_t = e.data.attack.telegraph
				_play("crouch")
			elif d > 0.8 and _walk(e.facing * spd, delta):
				_play("run")
			else:
				_play("idle")
		"crouch":
			_face(hx - e.position.x)
			_play("crouch")
			_t -= delta
			if _t <= 0.0:
				state = "pounce"
				_t = 0.0
				_hit_done = false
				_from = e.position.x
				_to = clampf(_from + clampf(hx - _from, -POUNCE_LEN * Side.PPU, POUNCE_LEN * Side.PPU), lo, hi)
				e.sprite.play("pounce")
				e.en_salto = true
				e.sprite.speed_scale = 0.0   # el fotograma lo marca el arco
		"pounce":
			_t += delta
			var k := clampf(_t / POUNCE_TIME, 0.0, 1.0)
			e.position.x = lerpf(_from, _to, k)
			e.sprite.position.y = -sin(PI * k) * POUNCE_H
			e.sprite.frame = mini(int(k * 3.0), 2)
			_try_hit(60.0)
			if k >= 1.0:
				e.sprite.position.y = 0.0
				e.en_salto = false
				if absf(hx - e.position.x) / Side.PPU <= 1.0 and not _hit_done:
					_start_claw()
				else:
					_recover()
		"claw":
			_t += delta
			if _t >= CLAW_HIT_AT and not _hit_done:
				_try_hit(e.data.attack.reach * Side.PPU, true)
				_hit_done = true
			if _t >= 0.45:
				_recover()
		"recover":
			_play("idle")
			_t -= delta
			if _t <= 0.0:
				state = "engage"


func _start_claw() -> void:
	state = "claw"
	_t = 0.0
	_hit_done = false
	e.sprite.play("attack")
	e.sprite.speed_scale = 1.0


func _recover() -> void:
	e.sprite.speed_scale = 1.0
	state = "recover"
	_t = RECOVER
	cd = e.data.attack.cooldown


func _try_hit(reach_px: float, front := false) -> void:
	## dana a Halbert si esta al alcance (por delante, en el zarpazo), una vez por ataque
	if _hit_done or e.arena.player_dead:
		return
	var h: Node2D = e.arena.halbert
	var rel: Vector2 = h.position - (e.position + Vector2(0, e.sprite.position.y))
	if front and signf(rel.x) != e.facing and absf(rel.x) > 10.0:
		return
	if absf(rel.x) <= reach_px + 24.0 and rel.y > -60.0 and rel.y < 170.0:
		_hit_done = true
		e.arena.hurt_player(e.data.attack.damage, Vector2(e.facing, 0))
