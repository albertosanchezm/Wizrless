class_name CamaraJuego
extends Node
## Camara del juego con Phantom Camera (addons/phantom_camera). Se activa con Ajustes.camara_fantasma; con false
## vuelve la camara antigua de main.gd (su codigo sigue alli).
## - Una PhantomCamera2D por sala, creada desde las "salas" del nivel. Cada una sigue su propio punto, que esta
##   camara ya deja dentro de los limites de su sala (como hacia la antigua), y al cambiar de sala la camara pasa
##   de una a otra con una transicion corta.
## - Arena: encuadre casi fijo en la fuente, entre Halbert y Devium durante el combate (DeviumFight.focus_x), y un
##   acercamiento breve a Devium al levantarse (acercar()).
## - Dialogos: mientras hay cuadro de dialogo, encuadre suave entre Halbert y quien habla, algo mas bajo para que
##   queden por encima del pergamino. Los bocadillos de combate no mueven la camara.
## - Pixel limpio: los limites de Phantom Camera calculan con el tamano de la ventana, no con el del SubViewport de
##   640x360, asi que no se usan: los limites los pone esta camara. Tras mover Phantom Camera la camara, aqui se
##   ajusta a pixel de juego entero (4 unidades), y las sacudidas tambien van en pixeles enteros.
## Valores: data/camara/camara.tres (CamaraData).

const D: CamaraData = preload("res://data/camara/camara.tres")
const PX := 4.0
const VIEW := Vector2(640, 360) * PX     # lo que ve la camara con zoom 1/4, en unidades de mundo

var main: Node
var host: PhantomCameraHost
var talk_focus: Node2D                   # quien habla en el dialogo abierto (null: solo Halbert)
var _cams := {}                          # nombre -> PhantomCamera2D
var _targets := {}                       # nombre -> Node2D que sigue esa camara
var _limits := {}                        # nombre -> Rect2 (limites de su sala)
var _zoom := {}                          # nombre -> factor de zoom (1 = el de siempre)
var _active := ""
var _look := 0.0
var _focus := Vector2.ZERO
var _region := Rect2()
var _room := ""
var _rise_t := 0.0
var _rise_on: Node2D
var _fresh := {}


func setup(m: Node) -> void:
	main = m
	var cam: Camera2D = main.cam
	cam.position_smoothing_enabled = false
	cam.limit_smoothed = false
	cam.limit_left = -10000000
	cam.limit_top = -10000000
	cam.limit_right = 10000000
	cam.limit_bottom = 10000000
	host = PhantomCameraHost.new()
	cam.add_child(host)
	_focus = main.halbert.position
	# despues de Phantom Camera (que mueve la camara en _physics_process con prioridad 0): ajuste a pixel
	process_physics_priority = 1000
	# antes de que nadie procese la fisica: los puntos que siguen las camaras
	get_tree().physics_frame.connect(_update_targets)
	_update_targets()


func acercar(who: Node2D) -> void:
	## acercamiento breve (Devium al levantarse)
	_rise_on = who
	_rise_t = D.levantarse_tiempo


func _make(n: String, damp: float, tween_t: float, zoom := 1.0) -> void:
	var t := Node2D.new()
	t.name = "camara_" + n
	main.world.add_child(t)
	var p := PhantomCamera2D.new()
	p.name = "pcam_" + n
	p.follow_mode = PhantomCamera2D.FollowMode.SIMPLE
	p.follow_target = t
	p.follow_damping = true
	p.follow_damping_value = Vector2(damp, damp)
	p.zoom = Vector2.ONE / PX * zoom
	p.tween_on_load = false
	var tw := PhantomCameraTween.new()
	tw.duration = tween_t
	tw.transition = PhantomCameraTween.TransitionType.SINE
	tw.ease = PhantomCameraTween.EaseType.EASE_IN_OUT
	p.tween_resource = tw
	main.world.add_child(p)
	_cams[n] = p
	_targets[n] = t
	_zoom[n] = zoom
	_fresh[n] = true


func _place(n: String, at: Vector2) -> void:
	## punto que sigue la camara n, dentro de sus limites; una camara recien creada empieza ya alli
	_targets[n].position = _clamp(n, at)
	if _fresh.has(n):
		_fresh.erase(n)
		_cams[n].global_position = _targets[n].position


func _room_cam(n: String, r: Rect2) -> void:
	if _cams.has(n):
		return
	_limits[n] = main.room_limits(r)
	_make(n, D.suavizado, D.transicion_sala)


func _follow() -> Vector2:
	return _focus + Vector2(_look, -D.altura)


func _clamp(n: String, p: Vector2) -> Vector2:
	var r: Rect2 = _limits.get(n, Rect2())
	if r.size == Vector2.ZERO:
		return p
	var half: Vector2 = VIEW / _zoom.get(n, 1.0) * 0.5
	p.x = r.get_center().x if r.size.x <= half.x * 2.0 else clampf(p.x, r.position.x + half.x, r.end.x - half.x)
	p.y = r.get_center().y if r.size.y <= half.y * 2.0 else clampf(p.y, r.position.y + half.y, r.end.y - half.y)
	return p


func _update_targets() -> void:
	if main.cam_override != Vector2.INF:       # piloto: vista general fija (camara antigua)
		host.process_mode = Node.PROCESS_MODE_DISABLED
		return
	host.process_mode = Node.PROCESS_MODE_INHERIT
	var dt := get_physics_process_delta_time()
	var h: Node2D = main.halbert
	_look = move_toward(_look, h.facing * D.adelanto, D.adelanto_velocidad * dt)
	var dz := D.zona_muerta * 0.5
	_focus.x = clampf(_focus.x, h.position.x - dz.x, h.position.x + dz.x)
	_focus.y = clampf(_focus.y, h.position.y - dz.y, h.position.y + dz.y)
	var want := "sala"
	var lv = main.level
	if lv:
		_room = lv.room_at(h.position)
		_region = lv.region_px(_room)
		_room_cam(_room, _region)
		want = _room
	else:
		_room = "sala"
		_region = Rect2()
		_room_cam("sala", Rect2(Vector2.ZERO, main.room.size_px()))
	for n in _limits:
		if not n in ["arena", "levantarse", "dialogo"]:
			_place(n, _follow())
	if lv and lv.in_arena(h.position):
		if not _cams.has("arena"):
			_make("arena", D.suavizado, D.transicion_arena)
		_limits["arena"] = _limits[_room]
		var a: Rect2 = lv.arena_rect()
		var c := Vector2(lv.feet(lv.data["devium"]).x, a.end.y - VIEW.y * 0.5 + 128.0)
		var fx_: float = lv.fight.focus_x(h.position.x) if lv.fight else NAN
		var x := lerpf(c.x, h.position.x, D.arena_acompanar) if is_nan(fx_) else fx_
		_place("arena", Vector2(x, c.y))
		want = "arena"
	if _rise_t > 0.0 and is_instance_valid(_rise_on):
		_rise_t -= dt
		if not _cams.has("levantarse"):
			_make("levantarse", D.suavizado, D.levantarse_transicion, D.levantarse_zoom)
		_limits["levantarse"] = _limits[_room]
		_place("levantarse", _rise_on.position + Vector2(0, -D.levantarse_altura))
		want = "levantarse"
	if main.dialogue_active:
		if not _cams.has("dialogo"):
			_make("dialogo", D.dialogo_suavizado, D.transicion_dialogo)
		_limits["dialogo"] = _limits[_room]
		var mid := h.position
		if is_instance_valid(talk_focus):
			mid = (h.position + talk_focus.position) * 0.5
		_place("dialogo", mid + Vector2(0, -D.altura + D.dialogo_bajar))
		want = "dialogo"
	else:
		talk_focus = null
	if want != _active:
		for n in _cams:
			var pr := 10 if n == want else 0
			if _cams[n].priority != pr:
				_cams[n].priority = pr
		_active = want


func _physics_process(_delta: float) -> void:
	if main.cam_override != Vector2.INF:
		return
	var cam: Camera2D = main.cam
	cam.global_position = (cam.global_position / PX).round() * PX


func update(delta: float) -> void:
	## desde main._process: sacudidas (en pixeles enteros) y paralaje
	main._shake = maxf(main._shake - D.sacudida_caida * delta, 0.0)
	var s: Vector2 = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * main._shake * D.sacudida
	main.cam.offset = (s / PX).round() * PX
	main.room.update_parallax(main.cam.get_screen_center_position(), VIEW, _region, delta)
