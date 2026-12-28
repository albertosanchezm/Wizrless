class_name CamaraJuego
extends Node
## Camara del juego con Phantom Camera (addons/phantom_camera). Se activa con Ajustes.camara_fantasma; con false
## vuelve la camara antigua de main.gd (su codigo sigue alli).
## Cada PhantomCamera2D va pegada (GLUED) a un punto que mueve y suaviza esta camara; Phantom Camera solo hace las
## transiciones entre ellas. (Con el suavizado propio de Phantom Camera, una camara nueva arrancaba desde el origen
## del mundo y la vista daba un barrido de media sala en cada cambio: era el movimiento extrano.)
## - Seguimiento continuo (por defecto, D.seguimiento_continuo; CAMARA=salas en el entorno vuelve a lo de antes): una
##   sola camara "sala" que sigue a Halbert con zona muerta y un muelle sin rebases; los limites de las salas comunicadas
##   se mezclan segun la distancia, asi que cruzar una frontera no dispara barridos. Ver _continuo.
## - Antes (seguimiento_continuo = false): una camara por sala, con los limites de siempre (main.room_limits).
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
# seguimiento continuo (_continua): un punto en subpixel con velocidad, sin camara por sala
var _pos := Vector2.INF
var _vel := Vector2.ZERO
var _vmax := Vector2.ZERO
var _goal_prev := Vector2.INF
var _goal_vel := Vector2.ZERO
var _focus := Vector2.INF
var _vecinos := {}                       # sala -> [[sala vecina, Rect2 del paso que las une]]
var _log: FileAccess
var _continua := D.seguimiento_continuo     # CAMARA=salas en el entorno: la camara por sala (comparar)


func setup(m: Node) -> void:
	main = m
	if OS.get_environment("CAMARA") != "":
		_continua = OS.get_environment("CAMARA") != "salas"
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
	if _continua:
		var r0 := _room
		_room = lv.room_at(feet) if lv else _room
		var g := _mezcla(feet + Vector2(facing * D.adelanto_continuo, -D.altura), feet)
		_room = r0
		return _keep_in_m(g, feet, D.margen_halbert) if keep else g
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
		if _continua:
			_look = move_toward(_look, h.facing * D.adelanto_continuo, D.adelanto_continuo_velocidad * dt)
		else:
			_look = move_toward(_look, h.facing * D.adelanto, D.adelanto_velocidad * dt)
	var follow: Vector2 = h.position + Vector2(_look, -D.altura)
	var lv = main.level
	var n := "sala"
	if lv:
		n = lv.room_at(h.position)
		_region = lv.region_px(n)
	else:
		_region = Rect2(Vector2.ZERO, main.room.size_px())
	if not _limits.has(n):
		_limits[n] = main.room_limits(_region)
	_room = n
	var want := n
	if _continua:
		want = "sala"
		_continuo(dt)
	else:
		if not _cams.has(n):
			_make(n, D.transicion_sala, keep_in(_clamp(n, follow), h.position))
		for r in _limits:
			if _cams.has(r) and not r in ["arena", "dialogo", "sala"]:
				_smooth(r, follow, D.suavizado, dt)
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
		if _continua:
			want = "sala"   # el muelle lleva la camara al encuadre de la arena: sin barrido al entrar ni al salir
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
			want = "sala" if _continua else "dialogo"   # continuo: el muelle lleva al encuadre del dialogo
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


# ---------------------------------------------------------------- seguimiento continuo
## Un solo punto que sigue a Halbert: su destino depende de la posicion de Halbert de forma continua (zona muerta,
## altura que solo cambia al aterrizar, limites de las salas comunicadas mezclados segun la distancia), y lo alcanza
## con un muelle criticamente amortiguado con velocidad y aceleracion limitadas, que frena a tiempo: no rebasa ni
## vuelve atras. Asi cruzar una frontera no dispara ningun barrido.

func _continuo(dt: float) -> void:
	var h: Node2D = main.halbert
	var feet: Vector2 = h.position
	var fx: float = feet.x + _look
	var fy: float = feet.y - D.altura
	if _focus == Vector2.INF:
		_focus = Vector2(fx, fy)
	_focus.x = clampf(_focus.x, fx - D.zona_muerta, fx + D.zona_muerta)
	if h.is_on_floor():
		_focus.y = fy
	else:
		_focus.y = clampf(_focus.y, fy - D.banda_bajada, fy + D.banda_subida)
	var goal := _keep_in_m(_mezcla(_focus, feet), feet, D.margen_halbert)
	if _cams.has("arena") and main.level and main.level.in_arena(feet):
		goal = _targets["arena"].position   # encuadre de la arena (del cuadro anterior), igual que antes
	var base_v: float = D.velocidad_max
	if _talk == "dialogo" and _targets.has("dialogo"):
		goal = _targets["dialogo"].position   # encuadre fijo del dialogo, por el muelle y algo mas rapido
		base_v = D.dialogo_velocidad_max
	if not _cams.has("sala"):
		_make("sala", D.transicion_sala, goal)
	# primer cuadro, reaparicion o teletransporte: corte, sin barrido
	if _pos == Vector2.INF or absf(goal.x - _pos.x) > VIEW.x or absf(goal.y - _pos.y) > VIEW.y:
		_pos = goal
		_vel = Vector2.ZERO
		_goal_prev = Vector2.INF
		_goal_vel = Vector2.ZERO
	var hv: Vector2 = h.velocity
	var omega := 2.0 / maxf(D.respuesta, 0.05)
	# velocidad del destino (filtrada): el muelle la sigue sin quedarse atras cuando Halbert corre o cae
	var gv := Vector2.ZERO if _goal_prev == Vector2.INF else (goal - _goal_prev) / maxf(dt, 0.001)
	_goal_prev = goal
	_goal_vel = _goal_vel.lerp(gv, 1.0 - exp(-dt / 0.08))
	for a in 2:
		var d: float = goal[a] - _pos[a]
		# caidas largas: si Halbert se acerca al borde de la vista, la velocidad maxima sube hasta la suya; y vuelve a
		# bajar al ritmo de la aceleracion maxima (sin frenazo al aterrizar)
		var lejos := absf(feet[a] - (VIEW[a] * 0.12 if a == 1 else 0.0) - _pos[a]) > VIEW[a] * 0.15
		var quiere := maxf(base_v, absf(hv[a]) * 1.05) if lejos else base_v
		_vmax[a] = maxf(quiere, _vmax[a] - D.aceleracion_max * dt)
		var vmax: float = _vmax[a]
		var amax: float = D.aceleracion_max * vmax / D.velocidad_max
		var vg: float = clampf(_goal_vel[a], -vmax, vmax)
		var acc := clampf(omega * omega * d + 2.0 * omega * (vg - _vel[a]), -amax, amax)
		var v: float = clampf(_vel[a] + acc * dt, -vmax, vmax)
		# frena a tiempo: respecto al destino, nunca mas rapido de lo que permite alcanzarlo sin pasarse
		var stop := sqrt(2.0 * amax * absf(d)) + amax * dt
		if signf(v - vg) == signf(d):
			v = vg + clampf(v - vg, -stop, stop)
		var np: float = _pos[a] + v * dt
		if d != 0.0 and signf(goal[a] - np) != signf(d):
			np = goal[a]   # llega: se queda en el destino, sin pasarse
			v = vg
		_pos[a] = np
		_vel[a] = v
	# red de seguridad: Halbert nunca fuera de la vista (con margen 0; el destino ya lo tiene con margen)
	var safe := _keep_in_hard(_pos, feet)
	if safe != _pos:
		_pos = safe
	_targets["sala"].position = _pos


func _keep_in_hard(center: Vector2, feet: Vector2) -> Vector2:
	return _keep_in_m(center, feet, 0.0)


static func _keep_in_m(center: Vector2, feet: Vector2, margen: float) -> Vector2:
	var b := Rect2(feet + CAJA.position, CAJA.size).grow(margen)
	var half := VIEW * 0.5
	center.x = clampf(center.x, b.end.x - half.x, b.position.x + half.x)
	center.y = clampf(center.y, b.end.y - half.y, b.position.y + half.y)
	return center


func _mezcla(f: Vector2, feet: Vector2) -> Vector2:
	## el encuadre de cada sala cercana y comunicada, pesado por la distancia (por los pasos que llevan a ella)
	var lv = main.level
	if not lv:
		return _clamp_sala(_room, f)
	if _vecinos.is_empty():
		_hacer_vecinos()
	var p := feet + Vector2(0, -32)
	# distancia por el grafo: la mayor distancia a los pasos del camino (cota baja del camino real), y nunca menos
	# que la distancia a la propia sala
	var dist := {_room: 0.0}
	var cola := [_room]
	while not cola.is_empty():
		var n: String = cola.pop_front()
		for e in _vecinos.get(n, []):
			var m: String = e[0]
			var dm := maxf(dist[n], _dist_rect(p, e[1]))
			if dm < D.mezcla and dm < dist.get(m, INF):
				dist[m] = dm
				cola.append(m)
	var sum := Vector2.ZERO
	var ws := 0.0
	for n in dist:
		var d := maxf(dist[n], _dist_rect(p, lv.region_px(n)))
		var w := 1.0 - smoothstep(0.0, D.mezcla, d)
		w *= w   # cae deprisa: la sala donde esta Halbert manda, las vecinas solo cerca de la frontera
		if w <= 0.0:
			continue
		sum += _clamp_sala(n, f) * w
		ws += w
	return sum / ws if ws > 0.0 else _clamp_sala(_room, f)


func _clamp_sala(n: String, f: Vector2) -> Vector2:
	## como _clamp, pero una sala estrecha (pozo, paso) no se encuadra entera en ese eje: va centrada en Halbert
	if not _limits.has(n):
		_limits[n] = main.room_limits(main.level.region_px(n)) if main.level else main.room_limits(_region)
	var r: Rect2 = _limits[n]
	var reg: Rect2 = main.level.region_px(n) if main.level else _region
	var half := VIEW * 0.5
	var c := f
	for a in 2:
		if reg.size[a] < VIEW[a] * D.estrecha:
			continue
		c[a] = r.get_center()[a] if r.size[a] <= VIEW[a] else clampf(f[a], r.position[a] + half[a], r.end[a] - half[a])
	return c


static func _dist_rect(p: Vector2, r: Rect2) -> float:
	var dx := maxf(maxf(r.position.x - p.x, p.x - r.end.x), 0.0)
	var dy := maxf(maxf(r.position.y - p.y, p.y - r.end.y), 0.0)
	return sqrt(dx * dx + dy * dy)


func _hacer_vecinos() -> void:
	## dos salas estan comunicadas si un paso del nivel toca las dos (o si se tocan entre ellas)
	var lv = main.level
	var T := float(Room.TILE)
	var pasos: Array[Rect2] = []
	for q in lv.data.get("pasos", []):
		pasos.append(Rect2(float(q[0]) * T, float(q[1]) * T, float(q[2] - q[0]) * T, float(q[3] - q[1]) * T))
	for n in lv.rooms:
		_vecinos[n] = []
	for n in lv.rooms:
		var a: Rect2 = lv.region_px(n).grow(T)
		for m in lv.rooms:
			if m == n:
				continue
			var b: Rect2 = lv.region_px(m).grow(T)
			for q in pasos:
				if q.intersects(a) and q.intersects(b):
					_vecinos[n].append([m, q])
			if a.grow(-T * 0.5).intersects(b.grow(-T * 0.5)):
				_vecinos[n].append([m, lv.region_px(m)])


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
	if OS.get_environment("CAM_LOG") != "":   # medida: camara y Halbert por fotograma
		if _log == null:
			_log = FileAccess.open(OS.get_environment("CAM_LOG"), FileAccess.WRITE)
		var h: Node2D = main.halbert
		_log.store_line("%d %.2f %.2f %.2f %.2f %s %s" % [main.frame, cam.global_position.x, cam.global_position.y, h.position.x, h.position.y, _active, _room])
		_log.flush()


func update(delta: float) -> void:
	## desde main._process: sacudidas (en pixeles enteros) y paralaje
	main._shake = maxf(main._shake - D.sacudida_caida * delta, 0.0)
	var s: Vector2 = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * main._shake * D.sacudida
	main.cam.offset = (s / PX).round() * PX
	main.room.update_parallax(main.cam.get_screen_center_position(), VIEW, _region, delta)
