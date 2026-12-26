class_name CamaraJuego
extends Node
## Camara del juego con Phantom Camera (addons/phantom_camera). Se activa con Ajustes.camara_fantasma; con false
## vuelve la camara antigua de main.gd (su codigo sigue alli).
## Cada PhantomCamera2D va pegada (GLUED) a un punto que mueve y suaviza esta camara; Phantom Camera solo hace las
## transiciones entre ellas. (Con el suavizado propio de Phantom Camera, una camara nueva arrancaba desde el origen
## del mundo y la vista daba un barrido de media sala en cada cambio: era el movimiento extrano.)
## - Una camara por sala, creada desde las "salas" del nivel, con los limites de siempre (main.room_limits).
## - Arena: altura fija; en horizontal sigue despacio, con zona muerta amplia, el punto entre Halbert y Devium.
## - Dialogos: si con el encuadre que hay ya se ve a todos por encima del cuadro, no se mueve; si no, un unico
##   movimiento al abrir hacia un encuadre fijo, y otro al cerrar.
## - Pixel limpio: los limites de Phantom Camera calculan con el tamano de la ventana y no se usan; tras moverla
##   Phantom Camera, la camara se ajusta a pixel de juego entero (4 unidades), y las sacudidas tambien.
## Valores: data/camara/camara.tres (CamaraData).

const D: CamaraData = preload("res://data/camara/camara.tres")
const PX := 4.0
const VIEW := Vector2(640, 360) * PX     # lo que ve la camara con zoom 1/4, en unidades de mundo

var main: Node
var host: PhantomCameraHost
var talk_focus: Node2D                   # quien habla en el dialogo abierto (null: solo Halbert)
var _cams := {}                          # nombre -> PhantomCamera2D
var _targets := {}                       # nombre -> Node2D (el punto, ya suavizado y dentro de sus limites)
var _limits := {}                        # nombre -> Rect2
var _active := ""
var _look := 0.0
var _region := Rect2()
var _room := ""
var _talk := ""                          # "" sin dialogo; "dialogo" con encuadre propio; "quieta" sin moverse
var _arena_x := NAN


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
	_look = main.halbert.facing * D.adelanto
	cam.global_position = main.halbert.position + Vector2(_look, -D.altura)
	process_physics_priority = 1000      # despues de Phantom Camera (prioridad 0): ajuste a pixel
	get_tree().physics_frame.connect(_update_targets)   # antes de la fisica de nadie: los puntos
	_update_targets()


func acercar(_who: Node2D) -> void:
	pass   # el centrado sobre Devium al levantarse no quedaba limpio: retirado


func _make(n: String, tween_t: float, at: Vector2) -> void:
	var t := Node2D.new()
	t.name = "camara_" + n
	t.position = at
	main.world.add_child(t)
	var p := PhantomCamera2D.new()
	p.name = "pcam_" + n
	p.follow_mode = PhantomCamera2D.FollowMode.GLUED
	p.follow_target = t
	p.zoom = Vector2.ONE / PX
	p.tween_on_load = false
	var tw := PhantomCameraTween.new()
	tw.duration = tween_t
	tw.transition = PhantomCameraTween.TransitionType.SINE
	tw.ease = PhantomCameraTween.EaseType.EASE_IN_OUT
	p.tween_resource = tw
	p.position = at
	main.world.add_child(p)
	_cams[n] = p
	_targets[n] = t


func _clamp(n: String, p: Vector2, free_bottom := false) -> Vector2:
	var r: Rect2 = _limits.get(n, Rect2())
	if r.size == Vector2.ZERO:
		return p
	var half := VIEW * 0.5
	p.x = r.get_center().x if r.size.x <= VIEW.x else clampf(p.x, r.position.x + half.x, r.end.x - half.x)
	if free_bottom:
		p.y = maxf(p.y, r.position.y + half.y)
	else:
		p.y = r.get_center().y if r.size.y <= VIEW.y else clampf(p.y, r.position.y + half.y, r.end.y - half.y)
	return p


## caja de Halbert (respecto a sus pies) y margen que siempre quedan dentro de la vista, por encima de los limites
## de sala: en un paso entre salas o en una transicion, la camara nunca lo deja fuera ni cortado
const CAJA := Rect2(-48, -240, 96, 248)
const CAJA_MARGEN := 48.0


static func keep_in(center: Vector2, feet: Vector2) -> Vector2:
	var b := Rect2(feet + CAJA.position, CAJA.size).grow(CAJA_MARGEN)
	var half := VIEW * 0.5
	center.x = clampf(center.x, b.end.x - half.x, b.position.x + half.x)
	center.y = clampf(center.y, b.end.y - half.y, b.position.y + half.y)
	return center


func _smooth(n: String, want: Vector2, tau: float, dt: float, snap := false) -> void:
	var t: Node2D = _targets[n]
	var goal := _clamp(n, want)
	t.position = goal if snap or tau <= 0.0 else t.position.lerp(goal, 1.0 - exp(-dt / tau))
	# Halbert dentro, despues del suavizado: entre dos puntos que lo contienen, la transicion tambien lo contiene
	t.position = keep_in(t.position, main.halbert.position)


func view_center(feet: Vector2, facing: float, keep := true) -> Vector2:
	## donde se queda la camara con Halbert quieto en feet (para la comprobacion de encuadre del piloto)
	var lv = main.level
	var c := feet + Vector2(facing * D.adelanto, -D.altura)
	if lv:
		var r: Rect2 = main.room_limits(lv.region_px(lv.room_at(feet)))
		var half := VIEW * 0.5
		c.x = r.get_center().x if r.size.x <= VIEW.x else clampf(c.x, r.position.x + half.x, r.end.x - half.x)
		c.y = r.get_center().y if r.size.y <= VIEW.y else clampf(c.y, r.position.y + half.y, r.end.y - half.y)
	return keep_in(c, feet) if keep else c


func _update_targets() -> void:
	if main.cam_override != Vector2.INF:       # piloto: vista general fija (camara antigua)
		host.process_mode = Node.PROCESS_MODE_DISABLED
		return
	host.process_mode = Node.PROCESS_MODE_INHERIT
	var dt := get_physics_process_delta_time()
	var h: Node2D = main.halbert
	if not main.dialogue_active:
		_look = move_toward(_look, h.facing * D.adelanto, D.adelanto_velocidad * dt)
	var follow: Vector2 = h.position + Vector2(_look, -D.altura)
	var lv = main.level
	var n := "sala"
	if lv:
		n = lv.room_at(h.position)
		_region = lv.region_px(n)
	else:
		_region = Rect2(Vector2.ZERO, main.room.size_px())
	if not _cams.has(n):
		_limits[n] = main.room_limits(_region)
		_make(n, D.transicion_sala, keep_in(_clamp(n, follow), h.position))
	_room = n
	for r in _limits:
		if not r in ["arena", "dialogo"]:
			_smooth(r, follow, D.suavizado, dt)
	var want := n
	if lv and lv.in_arena(h.position):
		_limits["arena"] = _limits[n]
		var a: Rect2 = lv.arena_rect()
		var y := a.end.y - VIEW.y * 0.5 + Room.SUELO_VISTO * Room.TILE
		var fx_: float = lv.fight.focus_x(h.position.x) if lv.fight else NAN
		var x := lerpf(lv.feet(lv.data["devium"]).x, h.position.x, D.arena_acompanar) if is_nan(fx_) else fx_
		if is_nan(_arena_x):
			_arena_x = x
		# zona muerta amplia: solo se mueve cuando el punto se sale de ella, y despacio
		_arena_x = clampf(_arena_x, x - D.arena_zona_muerta * 0.5, x + D.arena_zona_muerta * 0.5)
		if not _cams.has("arena"):
			_make("arena", D.transicion_arena, _clamp("arena", Vector2(_arena_x, y)))
		_smooth("arena", Vector2(_arena_x, y), D.arena_suavizado, dt)
		want = "arena"
	else:
		_arena_x = NAN
	if main.dialogue_active:
		if _talk == "":
			_talk = "quieta" if _all_above_box(_cams[want].global_position) else "dialogo"
			if _talk == "dialogo":
				# encuadre fijo: los dos, con los pies por encima del cuadro. Por abajo no hay limite de sala: lo que
				# queda bajo el suelo lo tapa el propio cuadro
				var mid := h.position
				var feet := h.position.y
				if is_instance_valid(talk_focus):
					mid = (h.position + talk_focus.position) * 0.5
					feet = maxf(feet, talk_focus.position.y)
				_limits["dialogo"] = _limits[n]
				var y := feet + (Dialogo.BOX_H + Dialogo.MARGIN + D.dialogo_margen) * PX - VIEW.y * 0.5
				var at := _clamp("dialogo", Vector2(mid.x, y), true)
				if not _cams.has("dialogo"):
					_make("dialogo", D.transicion_dialogo, at)
				_targets["dialogo"].position = at   # encuadre fijo mientras dura
		if _talk == "dialogo":
			want = "dialogo"
		else:
			want = _active   # quieta: la camara que ya estaba, sin cambiar
	else:
		_talk = ""
		talk_focus = null
	if want != _active:
		for c in _cams:
			var pr := 10 if c == want else 0
			if _cams[c].priority != pr:
				_cams[c].priority = pr
		_active = want


func _all_above_box(center: Vector2) -> bool:
	## con la camara en center, se ve entera a Halbert y a quien habla por encima del cuadro de dialogo
	var box_top: float = center.y + VIEW.y * 0.5 - (Dialogo.BOX_H + Dialogo.MARGIN + 4.0) * PX
	for who in [main.halbert, talk_focus]:
		if who == null or not is_instance_valid(who):
			continue
		var p: Vector2 = who.position
		if p.y > box_top or p.y - 230.0 < center.y - VIEW.y * 0.5:
			return false
		if absf(p.x - center.x) > VIEW.x * 0.5 - 60.0:
			return false
	return true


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
