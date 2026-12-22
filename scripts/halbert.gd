class_name Halbert
extends CharacterBody2D
## Halbert en lateral: correr, salto variable con coyote time y buffer, bajar de repisas atravesables, apuntar
## en cualquier angulo (el cuerpo mira hacia donde apunta y el brazo con el baculo, una pieza de pixel art aparte,
## gira hasta el angulo exacto; al pintarse en el SubViewport de 640x360 gira sobre la rejilla de pixeles) y lanzar
## andando o en el aire (breve suspension al lanzar en el aire).
## La entrada llega de main.read_input() (teclado/raton/mando o el piloto de la demo).

const CHARS := "res://assets/characters/"
const RUN := 470.0                 # px/s
const ACCEL := 4200.0
const AIR_ACCEL := 2800.0
const FRICTION := 5600.0
const JUMP_H := 230.0              # px (3,6 tiles)
const T_APEX := 0.40               # s hasta lo alto del salto
const FALL_MULT := 1.45            # cae mas rapido de lo que sube
const CUT := 0.45                  # soltar el salto corta la subida
const MAX_FALL := 1500.0
const COYOTE := 0.1
const BUFFER := 0.1
const HANG := 0.15                 # suspension al lanzar en el aire
const DROP_TIME := 0.25            # bajar de una repisa: sin chocar con las atravesables

var main: Node
var body: AnimatedSprite2D
var arm: Sprite2D
var gravity := 2.0 * JUMP_H / (T_APEX * T_APEX)
var jump_v := 2.0 * JUMP_H / T_APEX
var facing := 1.0
var aim := Vector2.RIGHT           # direccion exacta de apuntado
var aim_angle := 0.0               # grados, -90 abajo .. +90 arriba, respecto a donde mira
var _meta: Dictionary
var _staff := 112.0                # del hombro a la punta del baculo (del json)
var _shoulder := Vector2.ZERO
var _coyote := 0.0
var _buffer := 0.0
var _hang := 0.0
var _drop := 0.0
var _was_floor := true
var _landing := 0.0
var _kick := 0.0
var _jump_held := false


func _ready() -> void:
	collision_layer = 4
	collision_mask = 1 | 2
	floor_snap_length = 8.0
	var shape := CollisionShape2D.new()
	var cap := CapsuleShape2D.new()
	cap.radius = 24.0
	cap.height = 176.0
	shape.shape = cap
	shape.position = Vector2(0, -88)
	add_child(shape)
	var ch := SideFrames.load_char(CHARS + "halbert_px/", "halbert",
			{"idle": 5.0, "run": 10.0, "jump": 8.0, "fall": 8.0, "land": 18.0, "hit": 12.0, "death": 6.0})
	_meta = ch["meta"]
	body = AnimatedSprite2D.new()
	body.sprite_frames = ch["frames"]
	body.offset = ch["offset"]
	body.material = _entity_material()
	add_child(body)
	body.play("idle")
	arm = Sprite2D.new()
	arm.texture = ch["arm_tex"]
	arm.centered = false
	arm.offset = -Vector2(_meta["arm"]["pivot"][0], _meta["arm"]["pivot"][1])
	_staff = float(_meta["arm"]["length"])
	arm.material = body.material
	add_child(arm)
	_shoulder = Vector2(_meta["arm"]["shoulder"][0], _meta["arm"]["shoulder"][1])


func _entity_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/entity.gdshader")
	return m


func shoulder_global() -> Vector2:
	return global_position + Vector2(_shoulder.x * facing, _shoulder.y) + _shoulder_shift()


func staff_tip() -> Vector2:
	return shoulder_global() + aim * _staff


func _shoulder_shift() -> Vector2:
	var sh: Dictionary = _meta["arm"]["shoulder_shift"]
	var an := String(body.animation)
	if not sh.has(an):
		return Vector2.ZERO
	var l: Array = sh[an]
	var v: Array = l[clampi(body.frame, 0, l.size() - 1)]
	return Vector2(float(v[0]) * facing, float(v[1]))


func _physics_process(delta: float) -> void:
	var inp: Dictionary = main.read_input()
	var on_floor := is_on_floor()
	# apuntar: el cuerpo se gira hacia el punto apuntado
	var to: Vector2 = inp["aim"] - shoulder_global()
	if absf(to.x) > 6.0:
		facing = signf(to.x)
	if to.length() > 1.0:
		aim = to.normalized()
	aim_angle = clampf(rad_to_deg(atan2(-aim.y, absf(aim.x))), -90.0, 90.0)
	# horizontal
	var move: float = inp["move"]
	var target: float = move * RUN * main.speed_multiplier()
	var acc := (ACCEL if on_floor else AIR_ACCEL) if absf(move) > 0.01 else (FRICTION if on_floor else AIR_ACCEL * 0.5)
	velocity.x = move_toward(velocity.x, target, acc * delta)
	# salto: coyote time y buffer
	_coyote = COYOTE if on_floor else maxf(_coyote - delta, 0.0)
	_buffer = BUFFER if inp["jump_pressed"] else maxf(_buffer - delta, 0.0)
	if _buffer > 0.0 and inp["down"] and on_floor and _on_one_way():
		_drop = DROP_TIME  # bajar de la repisa
		_buffer = 0.0
		position.y += 2.0
	elif _buffer > 0.0 and _coyote > 0.0:
		velocity.y = -jump_v
		_buffer = 0.0
		_coyote = 0.0
		_jump_held = true
	if not inp["jump_held"] and _jump_held and velocity.y < 0.0:
		velocity.y *= CUT  # salto variable
		_jump_held = false
	if velocity.y >= 0.0:
		_jump_held = false
	# gravedad (suspension breve al lanzar en el aire)
	if _hang > 0.0:
		_hang -= delta
		velocity.y = minf(velocity.y, 0.0) * 0.5
	else:
		var g := gravity * (FALL_MULT if velocity.y > 0.0 else 1.0)
		velocity.y = minf(velocity.y + g * delta, MAX_FALL)
	_drop = maxf(_drop - delta, 0.0)
	set_collision_mask_value(2, _drop <= 0.0)
	move_and_slide()
	var now_floor := is_on_floor()
	if now_floor and not _was_floor and velocity.y >= 0.0:
		_landing = 0.16
	_was_floor = now_floor
	_animate(delta, move)


func _on_one_way() -> bool:
	var p := global_position + Vector2(0, 4)
	return main.room.cell_at(p) == "=" and not main.room.solid_at(p)


func cast_fx() -> void:
	## al lanzar: retroceso del brazo, suspension si esta en el aire, pose de lanzar si esta quieto en el suelo
	_kick = 0.09
	if not is_on_floor():
		_hang = HANG
	elif absf(velocity.x) < 40.0 and _landing <= 0.0 and body.sprite_frames.has_animation("cast"):
		body.play("cast")


func _animate(delta: float, move: float) -> void:
	body.flip_h = facing < 0.0
	arm.flip_v = body.flip_h  # el brazo gira hasta la direccion exacta; mirando a la izquierda va del reves
	_landing = maxf(_landing - delta, 0.0)
	var on_floor := is_on_floor()
	var an := String(body.animation)
	var want := an
	if not on_floor:
		want = "jump" if velocity.y < 0.0 else "fall"
	elif _landing > 0.0:
		want = "land"
	elif absf(velocity.x) > 40.0:
		want = "run"
	elif an == "cast" and body.is_playing():
		want = "cast"
	else:
		want = "idle"
	if want != an:
		body.play(want)
	if want == "run":
		# correr hacia atras (apuntando al otro lado): la animacion va al reves
		var back := signf(velocity.x) != facing
		body.speed_scale = (-1.0 if back else 1.0) * clampf(absf(velocity.x) / RUN, 0.5, 1.0)
	else:
		body.speed_scale = 1.0
	arm.rotation = aim.angle()
	arm.visible = an != "death"
	_kick = maxf(_kick - delta, 0.0)
	var kick := -aim * 10.0 * (_kick / 0.09)
	arm.position = Vector2(_shoulder.x * facing, _shoulder.y) + _shoulder_shift() + kick
