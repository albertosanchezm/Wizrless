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
## giro: el brazo y los hechizos solo cubren el semicirculo delantero; para lanzar hacia atras se da la vuelta
const TURN_TIME := 0.1             # s de giro antes de que salga el hechizo
const CAST_LOCK := 0.35            # s tras lanzar mirando a ese lado (si corre al otro, frena en vez de recular)
const BACK_X := -0.12              # histeresis en la vertical: detras solo si aim.x * facing baja de aqui
const IDLE_BACK_X := -0.35         # quieto en el suelo, se gira solo hacia el cursor pasado este margen

var main: Node
var body: AnimatedSprite2D
var arm: Sprite2D
var gravity := 2.0 * JUMP_H / (T_APEX * T_APEX)
var jump_v := 2.0 * JUMP_H / T_APEX
var facing := 1.0
var aim := Vector2.RIGHT           # direccion exacta de apuntado
var aim_angle := 0.0               # grados, -90 abajo .. +90 arriba, respecto a donde mira
var _meta: Dictionary
var _staff := 144.0                # del hombro a la punta del baculo (del json)
var _angles: Array = []
var _arm_anims: Array = []
## Alma visible: aura roja (Legado, alma < 0) o azul (Luz, > 0) alrededor de la silueta y del brazo, ojos del
## mismo color (palidos en neutro); con Legado fuerte, grietas de brasa y sombra desfasada. Ver _update_soul.
var legacy := false                # lo pone el alma (soul < 0); queda por compatibilidad con la demo
var soul := 15.0                   # valor del Alma (combat.soul), lo pone main cada fotograma
## resplandor del alma (sutil, a resolucion de ventana; ver main._make_aura_view y shaders/soul_glow.gdshader)
@export var aura_max_alpha := 0.15  # opacidad a +-100; a +-40 queda en ~0.05
@export var aura_radius := 6.0      # alcance del resplandor en pixeles de juego
var aura_color := Color.WHITE       # lo leen main y el shader del resplandor
var aura_alpha := 0.0
var _aura_body: AnimatedSprite2D
var _aura_arm: Sprite2D
var _aura_mat: ShaderMaterial
var _eyes_mat: ShaderMaterial
var _soul_eyes: AnimatedSprite2D
var _soul_cracks: AnimatedSprite2D
var _shadow: AnimatedSprite2D
var _l_prev := false
var _forced := ""
var _forced_t := 0.0
var _shoulder := Vector2.ZERO
var _coyote := 0.0
var _buffer := 0.0
var _hang := 0.0
var _drop := 0.0
var _was_floor := true
var _landing := 0.0
var _kick := 0.0
var _jump_held := false
var turn_t := 0.0                  # giro en curso (el hechizo pendiente espera a que acabe)
var _cast_lock := 0.0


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
	# hojas del pipeline por piezas (tools/artgen/pixel/halbert_anims.py): SpriteFrames + datos del brazo
	_meta = JSON.parse_string(FileAccess.get_file_as_string(CHARS + "halbert/halbert_side.json"))
	body = AnimatedSprite2D.new()
	body.sprite_frames = load(CHARS + "halbert/halbert.tres")
	body.offset = Vector2(_meta["godot_offset"][0], _meta["godot_offset"][1])
	body.material = _entity_material()
	add_child(body)
	body.play("idle")
	arm = Sprite2D.new()
	arm.texture = load(CHARS + "halbert/" + String(_meta["arm"]["file"]))
	_angles = _meta["arm"]["angles"]
	arm.hframes = _angles.size()  # celdas centradas en el hombro, una por angulo (giradas con RotSprite)
	_staff = float(_meta["arm"]["length"])
	_arm_anims = _meta["arm_layer"]
	var soul: SpriteFrames = load(CHARS + "halbert/halbert_soul.tres")
	_shadow = AnimatedSprite2D.new()
	_shadow.sprite_frames = body.sprite_frames
	_shadow.offset = body.offset
	_shadow.modulate = Color(0.16, 0.04, 0.24, 0.55)
	_shadow.z_index = -2  # detras del aura
	_soul_eyes = AnimatedSprite2D.new()
	_soul_cracks = AnimatedSprite2D.new()
	for l in [_soul_cracks, _soul_eyes]:
		l.sprite_frames = soul
		l.offset = body.offset
		l.z_index = 1
	_eyes_mat = ShaderMaterial.new()
	_eyes_mat.shader = load("res://shaders/soul_eyes.gdshader")
	_soul_eyes.material = _eyes_mat
	for l in [_shadow, _soul_cracks, _soul_eyes]:
		l.visible = false
		add_child(l)
	# aura del alma: siluetas del cuerpo y del brazo que solo ve la vista del resplandor (capa de visibilidad 2)
	visibility_layer = 3
	_aura_mat = ShaderMaterial.new()
	_aura_mat.shader = load("res://shaders/soul_silhouette.gdshader")
	_aura_body = AnimatedSprite2D.new()
	_aura_body.sprite_frames = body.sprite_frames
	_aura_body.offset = body.offset
	_aura_body.material = _aura_mat
	_aura_body.visibility_layer = 2
	add_child(_aura_body)
	move_child(_aura_body, 0)
	arm.material = body.material
	arm.z_index = -1  # el brazo del baculo va por detras del cuerpo (la sombra del Legado, mas atras: -2)
	add_child(arm)
	_aura_arm = Sprite2D.new()
	_aura_arm.texture = arm.texture
	_aura_arm.hframes = arm.hframes
	_aura_arm.material = _aura_mat
	_aura_arm.visibility_layer = 2
	add_child(_aura_arm)
	_shoulder = Vector2(_meta["arm"]["shoulder"][0], _meta["arm"]["shoulder"][1])


func show_anim(anim: String, secs: float) -> void:
	## fuerza una animacion durante secs (vitrina de la demo para habilidades sin mecanica)
	_forced = anim
	_forced_t = secs
	body.play(anim)


## Alma -> aura y ojos. Rojo con alma negativa (Legado), azul con positiva (Luz); intensidad y radio crecen con
## |alma| de 0 a 100 y por debajo de 5 no hay aura. Con Legado fuerte asoman las grietas de brasa y, pasado -50,
## la sombra desfasada; los ojos siempre siguen el alma (palidos en neutro).
const SOUL_RED := Color8(255, 52, 28)
const SOUL_BLUE := Color8(79, 149, 255)        # #4f95ff: entre el violeta de la tunica y el cian de la Sal


func soul_strength() -> float:
	return clampf((absf(soul) - 5.0) / 95.0, 0.0, 1.0)


func _update_soul() -> void:
	var an := String(body.animation)
	var k := soul_strength()
	var neg := soul < 0.0
	legacy = neg
	var col := SOUL_RED if neg else SOUL_BLUE
	var t := Time.get_ticks_msec() * 0.001
	# resplandor casi imperceptible: nada cerca de 0, ~0.05 a +-40 y aura_max_alpha a +-100; respiracion lenta
	aura_color = col
	aura_alpha = aura_max_alpha * smoothstep(0.0, 0.15, k) * pow(k, 1.1) * (0.9 + 0.1 * sin(t * 1.2))
	_aura_body.visible = k > 0.0
	_aura_body.animation = body.animation
	_aura_body.frame = body.frame
	_aura_body.flip_h = body.flip_h
	_eyes_mat.set_shader_parameter("eye_color", col)
	_eyes_mat.set_shader_parameter("strength", k)
	_eyes_mat.set_shader_parameter("pulse", 0.8 + 0.2 * sin(t * 6.0))
	var crack_k := clampf((-soul - 30.0) / 70.0, 0.0, 1.0)
	_shadow.visible = soul < -50.0
	if _shadow.visible:
		# sombra desfasada: el cuerpo, oscuro y medio paso por detras
		_shadow.animation = body.animation
		_shadow.frame = body.frame
		_shadow.flip_h = body.flip_h
		_shadow.position = Vector2(-12.0 * facing, 4.0) + Vector2(sin(t * 4.0) * 4.0, 0)
	for pair in [[_soul_eyes, "_eyes", 1.0], [_soul_cracks, "_cracks", crack_k]]:
		var spr: AnimatedSprite2D = pair[0]
		var name: String = an + String(pair[1])
		spr.visible = float(pair[2]) > 0.0 and spr.sprite_frames.has_animation(name)
		if spr.visible:
			spr.animation = name
			spr.frame = body.frame
			spr.flip_h = body.flip_h
			spr.modulate.a = float(pair[2]) * (0.75 + 0.25 * sin(t * 6.0)) if pair[1] == "_cracks" else 1.0


func _sync_aura_arm() -> void:
	_aura_arm.visible = arm.visible and _aura_body.visible
	_aura_arm.frame = arm.frame
	_aura_arm.flip_h = arm.flip_h
	_aura_arm.position = arm.position


func _entity_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/entity.gdshader")
	return m


func aim_behind() -> bool:
	return aim.x * facing < BACK_X


func turn_around() -> void:
	## giro breve: cambia de lado y aplasta un instante el cuerpo (unos 0,1 s); el hechizo sale al acabar
	facing = -facing
	turn_t = TURN_TIME
	_cast_lock = CAST_LOCK + TURN_TIME
	body.scale.x = 0.55
	var tw := body.create_tween()
	tw.tween_property(body, "scale:x", 1.0, TURN_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


func can_release() -> bool:
	return turn_t <= 0.0


func lock_facing() -> void:
	## al lanzar: sigue mirando a ese lado un momento
	_cast_lock = maxf(_cast_lock, CAST_LOCK)


func fire_dir() -> Vector2:
	## direccion de lanzamiento: la del brazo, siempre en el semicirculo delantero
	var a := deg_to_rad(aim_angle)
	return Vector2(cos(a) * facing, -sin(a))


func shoulder_global() -> Vector2:
	return global_position + Vector2(_shoulder.x * facing, _shoulder.y) + _shoulder_shift()


func staff_tip() -> Vector2:
	## punta del baculo segun el angulo dibujado (el disparo sale de donde se ve)
	var a := deg_to_rad(float(_angles[_arm_index()]))
	return shoulder_global() + Vector2(cos(a) * facing, -sin(a)) * _staff


func _arm_index() -> int:
	var best := 0
	for i in _angles.size():
		if absf(float(_angles[i]) - aim_angle) < absf(float(_angles[best]) - aim_angle):
			best = i
	return best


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
	var move: float = inp["move"]
	# apuntar: solo el semicirculo delantero. Mira hacia donde corre; quieto, se gira hacia el cursor si queda
	# claramente detras; tras lanzar sigue mirando a ese lado un momento (si corre al otro, frena)
	var to: Vector2 = inp["aim"] - shoulder_global()
	if to.length() > 1.0:
		aim = to.normalized()
	turn_t = maxf(turn_t - delta, 0.0)
	_cast_lock = maxf(_cast_lock - delta, 0.0)
	if _cast_lock <= 0.0 and turn_t <= 0.0:
		if absf(move) > 0.01:
			if signf(move) != facing:
				turn_around()
				_cast_lock = 0.0
		elif on_floor and aim.x * facing < IDLE_BACK_X:
			turn_around()
			_cast_lock = 0.0
	var fx := aim.x * facing
	if fx >= BACK_X:
		aim_angle = clampf(rad_to_deg(atan2(-aim.y, maxf(fx, 0.0))), -90.0, 90.0)
	else:
		aim_angle = 90.0 if aim.y < 0.0 else -90.0   # detras: el baculo queda en la vertical hasta girarse
	# horizontal (no camina de espaldas: si corre contra donde mira, frena)
	if _cast_lock > 0.0 and absf(move) > 0.01 and signf(move) != facing:
		move = 0.0
	var target: float = move * RUN * main.speed_multiplier()
	var acc := (ACCEL if on_floor else AIR_ACCEL) if absf(move) > 0.01 else (FRICTION if on_floor else AIR_ACCEL * 0.5)
	if on_floor:
		acc *= main.ground_grip(global_position)   # suelo helado: resbala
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
	return main.room.one_way_at(p)


func cast_fx() -> void:
	## al lanzar: retroceso del brazo, suspension si esta en el aire, pose de lanzar si esta quieto en el suelo
	_kick = 0.09
	if not is_on_floor():
		_hang = HANG
	elif absf(velocity.x) < 40.0 and _landing <= 0.0 and body.sprite_frames.has_animation("cast"):
		body.play("cast")


func _animate(delta: float, move: float) -> void:
	body.flip_h = facing < 0.0
	arm.flip_h = body.flip_h
	_landing = maxf(_landing - delta, 0.0)
	var on_floor := is_on_floor()
	var an := String(body.animation)
	var want := an
	_forced_t = maxf(_forced_t - delta, 0.0)
	if _forced_t > 0.0:
		want = _forced
	elif not on_floor:
		if absf(velocity.y) < 260.0 and an != "fall":
			want = "jump_apex"
		else:
			want = "jump_rise" if velocity.y < 0.0 else "fall"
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
	arm.frame = _arm_index()
	arm.visible = _arm_anims.has(String(body.animation))
	_update_soul()
	_kick = maxf(_kick - delta, 0.0)
	var kick := -aim * 10.0 * (_kick / 0.09)
	arm.position = Vector2(_shoulder.x * facing, _shoulder.y) + _shoulder_shift() + kick
	_sync_aura_arm()
