class_name Repaso
extends Node
## Modo repaso (Ajustes.repaso): recorrer el nivel sala por sala para revisarlas. Lo crea el nivel (Level.setup).
## - Halbert empieza en la celda N1; la partida guardada (user://partida.json) ni se lee ni se escribe.
## - Teclas: N sala siguiente, B sala anterior (en el orden del recorrido, RUTA), J quita / pone a los enemigos
##   (empiezan quitados; Devium se queda), K guarda una captura en docs/captures/repaso/<sala>.png.
## - Al saltar, Halbert aparece en suelo firme junto a la entrada de la sala (la que viene de la anterior) y la camara
##   corta, sin barrido. Halbert no muere. Nombre de la sala en pequeno abajo a la derecha, solo en este modo.
## - Sin enemigos no salta la emboscada del gran salon (sus puertas no se cierran). Secretos y puertas, como en el juego.
## REPASO=1 en el entorno lo activa en los recorridos del piloto (--demo-nivel); REPASO_PRUEBA=1 salta las 23 salas
## solo, con una captura de cada una.

const RUTA := ["N1", "N2", "N3", "N4", "N5", "N6", "A1", "A2-A3", "A4", "A5", "A6", "G1", "G2", "G3-G4", "K1", "K2",
		"K3", "K4", "S1", "S2", "T1", "T2", "T3-T4"]
const CAPTURAS := "res://docs/captures/repaso/"

var main: Node
var level: Level
var _salas: Array[String] = []          # nombre completo de cada sala de RUTA ("N3 Galería de los ventanales")
var _sitios := {}                       # sala -> pies de Halbert al llegar
var _i := 0
var _enemigos := true                   # visibles
var _quitados: Array = []               # [enemigo, padre]
var _rotulo: Label
var _prev := {}
var _prueba := -1.0


static func activo() -> bool:
	var args := OS.get_cmdline_user_args()
	return Ajustes.repaso and (not args.has("--demo-nivel") or OS.get_environment("REPASO") != "")


func _init(lv: Level) -> void:
	level = lv
	main = lv.main
	name = "Repaso"
	for corto in RUTA:
		for n in level.rooms:
			if String(n).get_slice(" ", 0) == corto:
				_salas.append(n)
	level.waves_state = 3                # sin enemigos no hay emboscada


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var capa := CanvasLayer.new()
	capa.layer = 50
	add_child(capa)
	_rotulo = Label.new()
	_rotulo.add_theme_font_size_override("font_size", 16)
	_rotulo.add_theme_color_override("font_color", Color(1, 1, 1, 0.75))
	_rotulo.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_rotulo.add_theme_constant_override("outline_size", 4)
	_rotulo.anchor_left = 1.0         # abajo a la derecha, lejos de las barras y los iconos
	_rotulo.anchor_right = 1.0
	_rotulo.anchor_top = 1.0
	_rotulo.anchor_bottom = 1.0
	_rotulo.offset_left = -420.0
	_rotulo.offset_right = -14.0
	_rotulo.offset_top = -34.0
	_rotulo.offset_bottom = -10.0
	_rotulo.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	capa.add_child(_rotulo)
	_enemigos_visibles.call_deferred(false)
	if OS.get_environment("REPASO_PRUEBA") != "":
		_prueba = 0.0


func _physics_process(delta: float) -> void:
	# invulnerable sin parpadeo: main._invuln por encima de 0 (no le hace dano nada) y en el tramo en que el
	# parpadeo de main.gd deja a Halbert opaco (int(_invuln * 14) impar)
	main._invuln = 1.5 / 14.0
	if not _enemigos:
		for e in main.enemies.duplicate():
			if is_instance_valid(e) and not (e.data is BossData):
				_quita(e)
	if _prueba >= 0.0:
		_prueba += delta
		if _prueba > 1.6:
			_captura()
			_prueba = 0.0
			if _i + 1 >= _salas.size():
				_prueba = -1.0
				main.get_tree().quit()
			else:
				_salta(_i + 1)
	_rotulo.text = level.room_at(main.halbert.position)
	if _pulsada(KEY_N):
		_salta(mini(_sala_actual() + 1, _salas.size() - 1))
	if _pulsada(KEY_B):
		_salta(maxi(_sala_actual() - 1, 0))
	if _pulsada(KEY_J):
		_enemigos_visibles(not _enemigos)
	if _pulsada(KEY_K):
		_captura()


func _pulsada(k: Key) -> bool:
	var d := Input.is_physical_key_pressed(k)
	var antes: bool = _prev.get(k, false)
	_prev[k] = d
	return d and not antes


func _sala_actual() -> int:
	## la sala donde esta Halbert (si esta en una de la ruta), o la ultima a la que salto
	var n := level.room_at(main.halbert.position)
	var k := _salas.find(n)
	if k < 0 and n.begins_with("S2b"):
		k = _salas.find(_salas.filter(func(s): return s.begins_with("S2 "))[0])
	return k if k >= 0 else _i


# ---------------------------------------------------------------- saltos
func _salta(k: int) -> void:
	_i = k
	var n: String = _salas[k]
	if not _sitios.has(n):
		_sitios[n] = _sitio(k)
	var h: Node2D = main.halbert
	h.position = _sitios[n]
	h.velocity = Vector2.ZERO
	var r: Rect2i = level.rooms[n]
	h.facing = 1.0 if h.position.x < (r.position.x + r.size.x * 0.5) * Level.T else -1.0
	# la camara corta (sin barrido): el muelle de camara.gd salta cuando el destino queda a mas de una vista; aqui
	# se le fuerza, y el paralaje de los fondos se recoloca de golpe
	if main.camara:
		main.camara._pos = Vector2.INF
		main.camara._focus = Vector2.INF
		main.camara._look = h.facing * CamaraJuego.D.adelanto_continuo
	main.room._region = Rect2()
	level._llamas_t = 0.0


func _sitio(k: int) -> Vector2:
	## pies de Halbert al llegar a la sala k: en suelo firme, a dos casillas de la entrada que viene de la sala
	## anterior de la ruta (N1: el inicio del nivel)
	var n: String = _salas[k]
	if k == 0:
		return level.feet(level.data["inicio"])
	var r: Rect2i = level.rooms[n]
	var antes: Rect2i = level.rooms[_salas[k - 1]]
	var puertas: Array = []
	for p in level.data["pasos"]:
		var pr := Rect2i(int(p[0]), int(p[1]), int(p[2]) - int(p[0]), int(p[3]) - int(p[1]))
		if pr.grow(1).intersects(r):
			puertas.append(pr)
	var hacia := antes.get_center()
	puertas.sort_custom(func(a: Rect2i, b: Rect2i): return a.get_center().distance_to(hacia) < b.get_center().distance_to(hacia))
	var T := Level.T
	if puertas.is_empty():
		return _suelo(Vector2((r.position.x + r.size.x * 0.5) * T, r.position.y * T + T), r)
	var d: Rect2i = puertas[0]
	# columnas candidatas dentro de la sala, de la mas cercana a la puerta a la mas lejana
	var xs: Array[int] = []
	if d.end.x <= r.position.x + 1:          # puerta a la izquierda
		for x in range(r.position.x + 1, r.end.x - 1):
			xs.append(x)
	elif d.position.x >= r.end.x - 1:        # a la derecha
		for x in range(r.end.x - 2, r.position.x, -1):
			xs.append(x)
	else:                                    # arriba o abajo (un hueco): a un lado del hueco
		for dx in range(2, r.size.x):
			for x in [d.position.x - dx, d.end.x - 1 + dx]:
				if x > r.position.x and x < r.end.x - 1:
					xs.append(x)
	var y0 := float(maxi(d.position.y, r.position.y)) * T
	for x in xs.slice(1):
		var p := _suelo(Vector2(x * T + T * 0.5, y0), r)
		if p != Vector2.INF and absf(p.y - float(d.end.y) * T) <= 6.0 * T:
			return p
	return _suelo(Vector2((r.position.x + r.size.x * 0.5) * T, r.position.y * T + T), r)


func _suelo(p: Vector2, r: Rect2i) -> Vector2:
	## primer suelo bajo p dentro de la sala, con sitio para Halbert encima (tres casillas libres) y suelo tambien
	## a los lados (no al borde de un hueco)
	var T := Level.T
	var room: Room = main.room
	var y := p.y
	while y < float(r.end.y) * T + T:
		var s = room.surface_below(Vector2(p.x, y), float(r.end.y) * T + T - y)
		if s == null:
			return Vector2.INF
		var ok := true
		for dy in [1, 2, 3]:
			for dx in [-T * 0.4, T * 0.4]:
				if room.solid_at(s + Vector2(dx, -dy * T + T * 0.5)):
					ok = false
		for dx in [-T, T]:
			var c = room.surface_below(s + Vector2(dx, -T * 0.5), T)
			if c == null or absf(c.y - s.y) > 1.0:
				ok = false
		if ok:
			return s
		y = (floorf(maxf(s.y, y) / T) + 1.0) * T + 1.0     # siempre hacia abajo (surface_below sube si empieza en piedra)
	return Vector2.INF


# ---------------------------------------------------------------- enemigos
func _quita(e: Node) -> void:
	main.enemies.erase(e)
	var padre := e.get_parent()
	if padre:
		padre.remove_child(e)
	_quitados.append([e, padre])


func _enemigos_visibles(si: bool) -> void:
	_enemigos = si
	if not si:
		for e in main.enemies.duplicate():
			if is_instance_valid(e) and not (e.data is BossData):
				_quita(e)
		return
	for q in _quitados:
		if is_instance_valid(q[0]) and q[1]:
			q[1].add_child(q[0])
			main.enemies.append(q[0])
	_quitados.clear()


# ---------------------------------------------------------------- capturas
func _captura() -> void:
	var dir := ProjectSettings.globalize_path(CAPTURAS)
	DirAccess.make_dir_recursive_absolute(dir)
	var img := get_viewport().get_texture().get_image()
	var n := level.room_at(main.halbert.position)
	var f := dir + n.validate_filename().replace(" ", "_") + ".png"
	img.save_png(f)
	print("repaso: captura ", f)
