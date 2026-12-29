@tool
extends Node2D
## Escalera de caracol (scenes/props/escalera_caracol.tscn; dibujo: tools/artgen/pixel/escalera_caracol.py). La
## posicion es el centro del eje a la altura del piso de ARRIBA; baja `casillas` casillas hasta el suelo.
## Halbert la anda: media vuelta por delante del eje y media por detras. Se entra por la izquierda, arriba o abajo, y
## el sentido (bajar o subir) se mantiene mientras no se suelte la tecla, aunque la escalera de la vuelta. S y W (o la
## cruceta) tambien bajan y suben. Se puede saltar desde ella y, al caer, se pisa la vuelta de debajo.
## Sin class_name a proposito: asi no hace falta que el editor la registre antes de jugar.

const Asa := preload("res://scripts/salas/asa.gd")
const DIBUJO := "res://assets/props/escuela/escalera_%d_%s.png"
const T := 64.0
const RADIO := 332.0          # por donde pisa Halbert
const FUERA := 384.0          # hasta donde llega el hueco
const INCL := 0.14            # como en el dibujo
const GIRO_MAX := 2.4         # rad/s: en los lados la vuelta no es un latigazo
const Z_DETRAS := -6          # Halbert, en la media vuelta del fondo

## alto en casillas; tiene que haber dibujo de ese alto
@export var casillas := 21
@export var vueltas := 2

var level: Node
var phi := 0.0                # angulo andado desde arriba (0 = izquierda, primero por delante)
var _sentido := 0.0           # 1 baja, -1 sube
var _tecla := 0.0
var _vel := 0.0               # px/s sobre la escalera
var _corr := Vector2.ZERO     # para que al entrar no pegue un salto
var _ultimo := Vector2.INF
var _y_antes := 0.0
var _suelta := 0.0


func _ready() -> void:
	for n in ["Detras", "Delante"]:
		get_node(n).texture = load(DIBUJO % [casillas, n.to_lower()])
	if Engine.is_editor_hint():
		Asa.pon(self, Rect2(-FUERA, -208, FUERA * 2.0, casillas * T + 208.0))
		return
	# rellano: del borde del piso de arriba al primer peldano
	var b := StaticBody2D.new()
	b.collision_layer = 2
	b.collision_mask = 0
	var c := CollisionShape2D.new()
	var f := RectangleShape2D.new()
	f.size = Vector2(FUERA - RADIO + 24.0, 16)
	c.shape = f
	c.position = Vector2(-FUERA + f.size.x * 0.5, 8)
	c.one_way_collision = true
	b.add_child(c)
	add_child(b)


func datos(centro: Vector2) -> Dictionary:
	return {"pos": [snappedf(centro.x / T, 0.001), snappedf(centro.y / T, 0.001)], "casillas": casillas, "vueltas": vueltas}


func _fin() -> float:
	return TAU * vueltas


func punto(a: float) -> Vector2:
	## pies de Halbert en el angulo a
	return position + Vector2(-RADIO * cos(a), casillas * T * a / _fin() + RADIO * sin(a) * INCL)


func _physics_process(delta: float) -> void:
	if Engine.is_editor_hint() or level == null:
		return
	var h: Node2D = level.main.halbert
	_suelta = maxf(_suelta - delta, 0.0)
	if h.escalera == null and h.z_index == Z_DETRAS and (h.is_on_floor() or absf(h.position.x - position.x) > FUERA):
		h.z_index = 0          # salto desde detras: sigue detras hasta que pisa
	if h.escalera == null and not level.main.player_dead:
		_mira_si_entra(h)
	_y_antes = h.position.y


func _mira_si_entra(h: Node2D) -> void:
	var p := h.position - position
	if absf(p.x) > FUERA or p.y < -8.0 or p.y > casillas * T + 8.0:
		return
	if h.is_on_floor():
		# andando hacia dentro: por el rellano de arriba o por el primer peldano de abajo
		if _suelta <= 0.0 and h.velocity.x > 20.0 and p.x >= -RADIO - 6.0 and p.x < -RADIO + 40.0:
			if absf(p.y) < 8.0:
				_entra(h, 0.0, 1.0)
			elif absf(p.y - casillas * T) < 8.0:
				_entra(h, _fin(), -1.0)
		return
	if h.velocity.y < 0.0 or _suelta > 0.0:
		return
	# cayendo: la primera vuelta que cruzan los pies
	var a0 := acos(clampf(-p.x / RADIO, -1.0, 1.0))
	for k in vueltas:
		for a in [a0 + TAU * k, TAU - a0 + TAU * k]:
			var y: float = punto(a).y
			if _y_antes <= y + 1.0 and h.position.y >= y and a > 0.05 and a < _fin() - 0.05:
				_entra(h, a, 0.0)
				return


func _entra(h: Node2D, a: float, sentido: float) -> void:
	phi = a
	_sentido = sentido
	_tecla = signf(h.velocity.x) if sentido != 0.0 else 0.0
	_vel = absf(h.velocity.x) if sentido != 0.0 else 0.0
	_corr = h.position - punto(a)
	_ultimo = h.position
	h.velocity = Vector2.ZERO
	h.escalera = self
	h.z_index = Z_DETRAS if sin(phi) < 0.0 else 0


## la llama Halbert cada fotograma mientras esta en la escalera, en lugar de su propio movimiento. Devuelve false si
## la deja (entonces sigue su fisica de siempre)
func anda(h: Node2D, inp: Dictionary, delta: float) -> bool:
	if h.position.distance_to(_ultimo) > 100.0:      # lo han llevado a otro sitio (muerte, puerta)
		_deja(h)
		return false
	var move: float = 0.0 if h.attacking else inp["move"]
	var v := 0.0
	if not level.main.pilot and not level.main.frozen and not h.attacking:
		if Input.is_physical_key_pressed(KEY_W) or Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_UP):
			v = -1.0
	if inp["down"] and not h.attacking:
		v = 1.0
	if inp["jump_pressed"]:
		var baja: bool = inp["down"]
		_deja(h)
		_suelta = 0.25 if baja else 0.05
		h.velocity = Vector2(move * h.RUN, 0.0 if baja else -h.jump_v)
		return false
	if v != 0.0:
		_sentido = v
		_tecla = 0.0
	elif absf(move) > 0.01:
		if signf(move) != _tecla:           # tecla nueva: hacia donde va la escalera en este punto
			_tecla = signf(move)
			var s := sin(phi)
			if absf(s) > 0.3 or _sentido == 0.0:
				_sentido = _tecla * (1.0 if s >= 0.0 else -1.0)
	else:
		_tecla = 0.0
	var quiere: float = maxf(absf(move), absf(v)) * h.RUN * level.main.speed_multiplier()
	_vel = move_toward(_vel, quiere, h.ACCEL * delta)
	var paso := Vector2(RADIO * sin(phi), casillas * T / _fin() + RADIO * cos(phi) * INCL).length()
	phi += _sentido * minf(_vel / paso, GIRO_MAX) * delta
	_corr = _corr.move_toward(Vector2.ZERO, 500.0 * delta)
	if phi <= 0.0 or phi >= _fin():
		var arriba := phi <= 0.0
		h.position = punto(0.0 if arriba else _fin()) + Vector2(-2, -1)
		_deja(h)
		_suelta = 0.3
		h.facing = -1.0
		h.velocity = Vector2(-_vel, 0)
		return false
	var antes := h.position
	h.position = punto(phi) + _corr
	_ultimo = h.position
	h.velocity = Vector2.ZERO
	h.z_index = Z_DETRAS if sin(phi) < 0.0 else 0
	if _vel > 20.0:
		var dx := h.position.x - antes.x
		if absf(dx) > 0.5:
			h.facing = signf(dx)
	h.paso_escalera = _vel
	return true


func _deja(h: Node2D) -> void:
	h.escalera = null
	_sentido = 0.0
	_tecla = 0.0
