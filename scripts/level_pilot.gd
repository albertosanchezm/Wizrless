class_name LevelPilot
extends RefCounted
## Piloto automatico del nivel (-- --demo-nivel): mide el salto real de Halbert, recorre el nivel de la celda a la
## arena por una ruta de pasos en tiles y lucha solo: si un novicio vivo esta en pantalla y a la vista, se para y
## le dispara la Lanza de cristal. Comprueba la alcoba secreta (el salto normal no llega; con el Muro de escarcha
## como plataforma si), sube y baja la escalera rota (ida y vuelta) y saca una captura por sala (SHOT_DIR).
## Misma interfaz que DemoPilot: step(), read(), fire_slot(), aim_point().

const T := 64.0

var main: Node
var steps: Array = []
var i := 0
var t := 0.0
var move := 0.0
var jump_held := false
var down := false
var aim := Vector2.ZERO
var log_steps := true
var quit_at_end := true
var report := {}
var _press := false
var _fire := ""
var _fighting: Enemy
var _min_y := INF
var _x0 := 0.0
var _jumped := false
var _air_seen := false
var _shot_dir := ""


func _init(m: Node) -> void:
	main = m
	_shot_dir = OS.get_environment("SHOT_DIR")
	steps = [
		{"wait": 0.6},
		{"snap": "nivel_1_celda"},
		# salto real: en vertical (alto) y corriendo (hueco), en la celda
		{"go": 8.0},
		{"measure": "alto", "hold": 0.6},
		{"go": 6.0},
		{"measure": "hueco", "from": 6.0, "jump_at": 11.0, "hold": 0.6},
		{"go": 31.5},
		{"go": 41.0},
		{"wait": 6.0},                                     # sin disparar: deja que el novicio ataque
		{"snap": "nivel_2_corredor"},
		{"go": 58.0, "jump_at": 53.3, "hold": 0.4},      # bloque del corredor
		{"go": 66.0},
		{"go": 104.0},
		{"go": 112.0},
		{"go": 118.0},                                     # baja a la repisa 23 de la escalera
		{"snap": "nivel_3_escalera", "ahead": 250.0},
		{"go": 128.0, "jump_at": 120.6, "hold": 0.35},     # a la repisa 26
		# alcoba secreta, 1: salto normal desde el borde de la repisa 26 (no debe llegar)
		{"go": 133.8},
		{"secret_try": "normal", "go": 140.0, "jump_at": 133.9, "hold": 0.6},
		{"settle": 1.0},
		# vuelta arriba por la escalera rota (ida y vuelta)
		{"go": 125.0},
		{"go": 121.0, "jump_at": 124.2, "hold": 0.45},     # suelo 38 -> repisa 35
		{"go": 111.0, "jump_at": 116.3, "hold": 0.45},     # repisa 35 -> repisa 32
		{"go": 118.0, "jump_at": 111.6, "hold": 0.45},     # repisa 32 -> repisa 29
		{"go": 127.0, "jump_at": 121.6, "hold": 0.45},     # repisa 29 -> repisa 26
		# alcoba secreta, 2: Muro de escarcha sobre la repisa como plataforma
		{"go": 132.6},
		{"pillar": Vector2(134.6 * T, 26 * T - 20.0)},
		{"wait": 0.2},
		{"go": 134.6, "jump_at": 133.0, "hold": 0.45, "air_ok": true},
		{"settle": 0.15},
		{"secret_try": "pilar", "go": 140.0, "jump_at": 134.4, "hold": 0.6},
		{"settle": 0.3},
		{"go": 143.0},
		{"snap": "nivel_3b_alcoba", "ahead": -200.0},
		{"go": 130.0},                                     # se deja caer a la repisa 26
		{"go": 136.0},                                     # y al suelo 38
		{"go": 141.5},
		{"go": 146.0},                                     # entra en el refectorio: puertas y oleadas
		{"clear": 40.0},
		{"snap": "nivel_4_refectorio", "ahead": 300.0},
		{"go": 199.0},
		{"go": 210.0},
		{"go": 214.0},                                     # altar
		{"wait": 0.8},
		{"snap": "nivel_5_capilla", "ahead": 100.0},
		{"go": 222.0},
		{"die": true},                                     # muerte de prueba: debe reaparecer en el altar
		{"go": 237.0},
		{"go": 252.0},                                     # entra en la arena
		{"wait": 1.0},
		{"snap": "nivel_6_patio_arena"},
		{"wait": 3.2},                                     # la puerta se vuelve a abrir (sin combate)
		{"gate_open": 238},
		{"go": 243.6, "jump_at": 247.5, "hold": 0.4},      # vuelta de la arena a la capilla
		{"go": 239.0, "jump_at": 243.4, "hold": 0.4},
		{"go": 228.0},
		{"wait": 0.5},
	]
	if OS.get_cmdline_user_args().has("--nivel-mapa"):
		steps = overview_steps(main)
	if OS.get_cmdline_user_args().has("--muebles-check"):
		# mobiliario: Halbert junto a las piezas de cada sala, con los enemigos que haya, y una captura por sala
		steps = [{"wait": 0.4}, {"tp": Vector2(11.5, 20)}, {"wait": 0.8}, {"snap": "muebles_celda"},
				{"tp": Vector2(44.0, 20)}, {"wait": 1.2}, {"snap": "muebles_corredor"},
				{"tp": Vector2(86.5, 20)}, {"wait": 1.2}, {"snap": "muebles_corredor_2"},
				{"tp": Vector2(166.0, 38)}, {"wait": 1.0}, {"snap": "muebles_refectorio"},
				{"tp": Vector2(208.0, 38)}, {"wait": 1.0}, {"snap": "muebles_capilla"},
				# la mesa 2A del refectorio es repisa: cae sobre el tablero y baja con abajo + salto
				{"tp": Vector2(170.0, 35)}, {"wait": 1.0}, {"probe": "sobre_la_mesa"}, {"snap": "muebles_mesa"},
				{"drop": true}, {"wait": 0.8}, {"probe": "tras_bajar"}]
	if OS.get_cmdline_user_args().has("--guardia-check"):
		# guardia: foto con Halbert y un novicio, estados y muerte, el tajo saltado y sin saltar, y tiempo de caida
		steps = [{"wait": 0.3}, {"guard_check": "fila"}, {"wait": 1.2}, {"snap": "gua_a"},
				{"guard_check": "aviso"}, {"wait": 0.6}, {"snap": "gua_b"},
				{"guard_check": "estados"}, {"wait": 0.5}, {"snap": "gua_c"},
				{"guard_check": "coraza"}, {"wait": 0.25}, {"snap": "gua_d"},
				{"guard_check": "muerte"}, {"wait": 0.5}, {"snap": "gua_e"}, {"wait": 1.0}, {"snap": "gua_f"},
				{"guard_check": "duelo"}, {"duel": "salta", "time": 9.0}, {"snap": "gua_g"},
				{"guard_check": "duelo"}, {"duel": "quieto", "time": 7.0},
				{"guard_check": "duelo"}, {"duel": "mata", "time": 25.0},
				{"guard_check": "duelo"}, {"duel": "potente", "time": 25.0},
				{"guard_check": "duelo"}, {"duel": "pausado", "time": 40.0},
				{"guard_check": "duelo"}, {"duel": "corta", "time": 40.0}]
		# reaccion: las de ahora (Calcinacion, Polvora, Prisma) piden Aurum o Azufre, que aun no estan en lateral
		# (main.SIDE_KINDS); el modo "reaccion" queda listo para cuando lo esten
	if OS.get_cmdline_user_args().has("--novicio-check"):
		steps = [{"wait": 0.3}, {"novice_check": "fila"}, {"wait": 1.2}, {"snap": "nov_a"},
				{"novice_check": "estados"}, {"wait": 0.5}, {"snap": "nov_b"},
				{"novice_check": "coraza"}, {"wait": 0.25}, {"snap": "nov_c"},
				{"novice_check": "muerte"}, {"wait": 0.45}, {"snap": "nov_d"}, {"wait": 0.9}, {"snap": "nov_e"}]


var _check: Array = []


var _duel: Enemy
var _seen_crescents := {}
var _jump_t := -1.0


func _guard_check(kind: String) -> void:
	var h: Halbert = main.halbert
	match kind:
		"fila":
			for e in main.enemies.duplicate():
				main.enemies.erase(e)
				e.queue_free()
			h.position = Vector2(41.5 * T, 20.0 * T)
			aim = h.position + Vector2(800, -60)
			var n: Enemy = main.spawn_enemy(Vector2(43.9 * T, 20.0 * T), false)
			n.facing = -1.0
			var g: Enemy = main.spawn_enemy(Vector2(46.6 * T, 20.0 * T), false, &"guard")
			g.facing = -1.0
			_check = [n, g]
		"aviso":
			_check[1].sprite.play("attack")
		"estados":
			_check[1].status.apply(load("res://data/status/iluminado.tres"), 1)
			_check[0].status.apply(load("res://data/status/inflamado.tres"), 2)
		"coraza":
			_check[1].status.apply(load("res://data/status/cristalizado.tres"), 3)
		"muerte":
			_check[1].status.clear_all()
			_check[1].take_damage(999.0, Color.WHITE, Vector2.RIGHT)
		"duelo":
			for e in main.enemies.duplicate():
				main.enemies.erase(e)
				e.queue_free()
			h.position = Vector2(43.0 * T, 20.0 * T)
			_duel = main.spawn_enemy(Vector2(49.0 * T, 20.0 * T), true, &"guard")
			_duel.facing = -1.0
			_seen_crescents.clear()


func _duel_step(s: Dictionary, delta: float) -> bool:
	## salta: salta cada tajo que se le acerca; quieto: no salta (debe recibirlo); mata: Lanza de cristal (golpe
	## basico) hasta que cae; potente: Muro de escarcha (el potente de la Sal) bajo el guardia en cuanto esta listo y
## Lanza de cristal entre medias; reaccion:
	## Rayo (iluminado) y Llamarada (azufre) alternos -> Calcinacion, acercandose para que la llamarada llegue.
	## En las tres de matar tambien salta los tajos.
	var h: Halbert = main.halbert
	move = 0.0
	aim = _duel.center() if is_instance_valid(_duel) else h.position + Vector2(300, -100)
	var mode := String(s["duel"])
	var incoming := false
	if mode != "quieto":
		for c in main.fx.get_children():
			if c is SaltCrescent:
				var dx: float = (h.position.x - c.position.x) * c.dir
				if dx > 0.0 and dx < 260.0:
					incoming = true
					if OS.get_environment("DUEL_TRACE") != "":
						print("tajo dx ", int(dx), " suelo ", h.is_on_floor(), " h ", h.position.round(), " c ", c.position.round())
				if dx > 0.0 and dx < 110.0 and h.is_on_floor():
					_press = true
					jump_held = true
					_jump_t = t
				if c.has_meta("jumped") and not _seen_crescents.has(c.get_instance_id()):
					_seen_crescents[c.get_instance_id()] = true
	if t - _jump_t > 0.4:
		jump_held = false
	var kill := mode in ["mata", "potente", "reaccion", "pausado", "corta"]
	var alive := is_instance_valid(_duel) and not _duel.dead
	if kill and alive and not incoming:
		var odd: bool = int(main.frame) % 2 == 1
		match mode:
			"mata":
				_fire = "b1"
			"pausado":   # una Lanza cada 1,5 s: la cristalizacion se le pasa y puede atacar
				_fire = "b1" if fmod(t, 1.5) < 0.1 else ""
			"corta":     # como pausado, y el Muro de escarcha bajo el guardia en cuanto alza la alabarda
				_fire = "b1" if fmod(t, 1.5) < 0.1 else ""
				if _duel.sprite.animation == "attack" and main.cooldowns.get(&"frost_wall", 0.0) <= 0.0:
					_fire = "p1"
					aim = Vector2(_duel.position.x, _duel.position.y - 20.0)
			"potente":
				var ready: bool = main.cooldowns.get(&"frost_wall", 0.0) <= 0.0
				_fire = "p1" if ready else "b1"
				if ready:
					aim = Vector2(_duel.position.x, _duel.position.y - 20.0)
			"reaccion":
				_fire = "b2" if int(t / 0.7) % 2 == 1 else "b1"   # rafagas: rayo (ilumina) y llamarada (azufre)
				var dx: float = _duel.position.x - h.position.x
				if absf(dx) > 2.9 * Side.PPU and h.is_on_floor():
					move = signf(dx)
	var over: bool = t >= float(s["time"]) or (kill and not alive)
	if over:
		var tag := "duelo_" + mode
		var falls: Array = main.bolts.get("caida_guard_s", [])
		report[tag] = {"vida_guardia": (int(_duel.hp) if is_instance_valid(_duel) else 0),
				"golpes": main.combat.stats.duplicate(true), "cae_en_s": (falls[-1] if kill and not alive and falls.size() > 0 else "no cae"),"tajos": main.bolts.get("tajos", 0), "aciertos_tajo": main.bolts.get("tajo_aciertos", 0), "interrumpidos": main.bolts.get("interrumpidos_guard", 0),
				"saltados": main.bolts.get("tajo_saltados", 0), "vida_halbert": int(main.player_hp),
				"caida_guardia_s": main.bolts.get("caida_guard_s", [])}
		_log("%s: %s" % [tag, str(report[tag])])
		for k in ["tajos", "tajo_aciertos", "tajo_saltados", "interrumpidos_guard"]:
			main.bolts[k] = 0
		main.heal_player()
	return over


func _novice_check(kind: String) -> void:
	## comprobacion visual del novicio: fila de novicios sin IA junto a Halbert, con estados y muerte
	var h: Halbert = main.halbert
	match kind:
		"fila":
			for e in main.enemies.duplicate():
				main.enemies.erase(e)
				e.queue_free()
			h.position = Vector2(41.5 * T, 20.0 * T)
			aim = h.position + Vector2(800, -60)
			for k in 4:
				var e: Enemy = main.spawn_enemy(Vector2((44.5 + k * 2.6) * T, 20.0 * T), false)
				e.facing = -1.0
				_check.append(e)
		"estados":
			_check[1].status.apply(load("res://data/status/cristalizado.tres"), 2)
			_check[2].status.apply(load("res://data/status/iluminado.tres"), 1)
			_check[3].status.apply(load("res://data/status/inflamado.tres"), 2)
			_check[0].sprite.play("attack")
		"coraza":
			_check[1].status.apply(load("res://data/status/cristalizado.tres"), 1)
		"muerte":
			_check[0].take_damage(999.0, Color.WHITE, Vector2.RIGHT)


static func overview_steps(m: Node) -> Array:
	## vista general: recorre el nivel con la camara en rejilla y guarda la vista del juego (640 x 360) de cada
	## casilla; tools/artgen/pixel/level_overview.py las une
	var st: Array = [{"wait": 0.5}]
	var size: Vector2 = m.level.size_px()
	var view: Vector2 = Vector2(m.GAME_RES) * float(m.PX)
	var y: float = view.y * 0.5
	while y < size.y + view.y * 0.5:
		var x: float = view.x * 0.5
		while x < size.x + view.x * 0.5:
			st.append({"cam": Vector2(minf(x, size.x - view.x * 0.5), minf(y, size.y - view.y * 0.5))})
			x += view.x
		y += view.y
	return st


func aim_point() -> Vector2:
	return aim


func fire_slot() -> String:
	return _fire


func read() -> Dictionary:
	var p := _press
	_press = false
	return {"move": move, "jump_pressed": p, "jump_held": jump_held, "down": down, "aim": aim}


func _log(msg: String) -> void:
	print("piloto nivel: ", msg)


func _enemy_in_sight() -> Enemy:
	var h: Halbert = main.halbert
	var best: Enemy = null
	var bd := INF
	for e in main.enemies:
		if e.dead or not is_instance_valid(e):
			continue
		var ai: NoviceAI = null
		for c in e.get_children():
			if c is NoviceAI:
				ai = c
		if ai == null or not ai.on_screen():
			continue
		var a: Vector2 = h.shoulder_global()
		var b: Vector2 = e.center()
		if Side.dist_units(a, b) > 9.0:
			continue
		var blocked := false
		var n := int(a.distance_to(b) / 24.0)
		for k in range(1, n):
			if main.room.solid_at(a.lerp(b, float(k) / n)):
				blocked = true
				break
		if blocked:
			continue
		var d := a.distance_to(b)
		if d < bd:
			bd = d
			best = e
	return best


var _fps: Array = []


func step(delta: float) -> void:
	_fire = ""
	if int(main.frame) % 60 == 0 and main.frame > 120:
		_fps.append(Engine.get_frames_per_second())
		report["fps"] = "min %d, media %d" % [int(_fps.min()), int(_fps.reduce(func(a, b): return a + b, 0.0) / _fps.size())]
	var h: Halbert = main.halbert
	if i >= steps.size():
		move = 0.0
		if quit_at_end:
			_log("fin, informe " + str(report))
			main.get_tree().quit()
		return
	var s: Dictionary = steps[i]
	t += delta
	if s.has("die"):
		move = 0.0
		if t <= delta * 1.5:
			main.hurt_player(999.0, Vector2.RIGHT)
		if not main.player_dead and t > 0.5:
			var at: Vector2 = (h.position / T).snapped(Vector2(0.1, 0.1))
			report["reaparicion"] = "en %s (altar en %s)" % [str(at), str(main.level.data["altar"])]
			i += 1
			t = 0.0
		return
	if main.player_dead:
		move = 0.0
		return
	if t > float(s.get("hold", 0.4)) and (_jumped or s.has("measure")):
		jump_held = false
	# lucha automatica: solo en pasos de andar, en el suelo y sin salto en curso
	var walking := s.has("go") and not _jumped and not s.has("secret_try")
	if walking or s.has("clear"):
		var e := _enemy_in_sight()
		if e and h.is_on_floor():
			move = 0.0
			aim = e.center()
			_fire = "b1"
			return
	if not h.is_on_floor():
		_min_y = minf(_min_y, h.position.y)
	var done := false
	if s.has("novice_check"):
		_novice_check(String(s["novice_check"]))
		i += 1
		t = 0.0
		return
	if s.has("equip"):
		main._set_equipped(s["equip"])
		main.cooldowns.clear()
		i += 1
		t = 0.0
		return
	if s.has("probe"):
		report[String(s["probe"])] = "pies a %.1f px del suelo (fila 38), en suelo: %s" % [38 * T - h.position.y, h.is_on_floor()]
		_log("%s: %s" % [s["probe"], report[String(s["probe"])]])
		i += 1
		t = 0.0
		return
	if s.has("drop"):
		if OS.get_environment("DUEL_TRACE") != "":
			print("drop t ", t, " suelo ", h.is_on_floor(), " repisa ", main.room.one_way_at(h.global_position + Vector2(0, 4)), " pos ", h.global_position)
		down = true
		_press = t <= delta * 1.5    # un solo toque: si se repite, el coyote time lo convierte en salto
		jump_held = _press
		if t > 0.1:
			down = false
			jump_held = false
			i += 1
			t = 0.0
		return
	if s.has("tp"):
		h.position = Vector2(s["tp"].x * T + T * 0.5, s["tp"].y * T)
		h.velocity = Vector2.ZERO
		i += 1
		t = 0.0
		return
	if s.has("guard_check"):
		_guard_check(String(s["guard_check"]))
		i += 1
		t = 0.0
		return
	if s.has("duel"):
		if _duel_step(s, delta):
			i += 1
			t = 0.0
		return
	if s.has("cam"):
		move = 0.0
		main.cam_override = s["cam"]
		if t > delta * 4.5:
			var c: Vector2 = main.cam.get_screen_center_position()
			var img: Image = main.view.get_texture().get_image()
			DirAccess.make_dir_recursive_absolute(_shot_dir)
			img.save_png(_shot_dir.path_join("vista_%d_%d.png" % [int(c.x), int(c.y)]))
			done = true
	elif s.has("wait"):
		move = 0.0
		done = t >= float(s["wait"])
	elif s.has("settle"):
		move = 0.0
		done = h.is_on_floor() and t >= float(s["settle"])
	elif s.has("snap"):
		move = 0.0
		if t > delta * 2.5:
			_snap(String(s["snap"]), float(s.get("ahead", 0.0)))
			done = true
	elif s.has("clear"):
		# busca al novicio de oleada mas cercano hasta que no quede ninguno (o pase el tiempo)
		move = 0.0
		var near: Enemy = null
		for e in main.level.wave_enemies:
			if is_instance_valid(e) and not e.dead and (near == null or absf(e.position.x - h.position.x) < absf(near.position.x - h.position.x)):
				near = e
		if near and absf(near.position.x - h.position.x) > 4.0 * T:
			move = signf(near.position.x - h.position.x)
		aim = h.shoulder_global() + Vector2(h.facing * 300.0, 0)
		done = (main.level.waves_state == 3 and t > 0.5) or t > float(s["clear"])
		if int(t * 60.0) % 300 == 0:
			_log("oleada %d: %s" % [main.level.waves_state, str(main.level.wave_enemies.filter(func(e): return is_instance_valid(e)).map(func(e): return [(e.position / T).snapped(Vector2(0.1, 0.1)), e.hp, e.dead]))])
		if done:
			report["oleadas"] = "despejadas en %.1f s" % t if main.level.waves_state == 3 else "SIN despejar"
	elif s.has("gate_open"):
		done = not main.level.gates[int(s["gate_open"])].closed
		report["puerta_arena_reabierta"] = done
		if t > 2.0:
			done = true
	elif s.has("pillar"):
		move = 0.0
		aim = s["pillar"]
		if t > 0.1 and t < 0.3:
			_fire = "p1"
		done = t > 0.45
		if done:
			report["pilar"] = main.barriers.size() > 0
	elif s.has("measure"):
		done = _measure(s, delta)
	elif s.has("go"):
		var gx := float(s["go"]) * T + T * 0.5
		var dx := gx - h.position.x
		move = clampf(dx / 40.0, -1.0, 1.0)
		if s.has("jump_at") and not _jumped:
			var ja := float(s["jump_at"]) * T + T * 0.5
			if (move > 0.0 and h.position.x >= ja) or (move < 0.0 and h.position.x <= ja) or absf(dx) < 6.0:
				_press = true
				jump_held = true
				_jumped = true
				_min_y = h.position.y
				_x0 = h.position.x
				t = 0.0
		if _jumped and not h.is_on_floor():
			_air_seen = true
		var landed := h.is_on_floor() and (not _jumped or (_air_seen and t > 0.1))
		done = absf(dx) < 10.0 and landed
		if s.has("secret_try") and _jumped and _air_seen and h.is_on_floor() and t > 0.1:
			done = true
		if t > 12.0:
			_log("paso %d atascado en %s" % [i, str(h.position.round())])
			done = true
		if done:
			move = 0.0
			if s.has("secret_try"):
				var floor_y := 20.0 * T
				var tile := Vector2i(int(h.position.x / T), int(round(h.position.y / T)))
				var inside := tile.x >= 137 and tile.y == 20
				report["alcoba_" + String(s["secret_try"])] = "%s (pies mas altos a %.2f tiles; suelo de la alcoba a 20; aterriza en %s)" % [
						"LLEGA" if inside else "no llega", _min_y / T, str(tile)]
				_log("alcoba con salto %s: %s" % [s["secret_try"], report["alcoba_" + String(s["secret_try"])]])
				var _u := floor_y
	if done:
		if log_steps:
			_log("paso %d %s hecho en f%d, halbert %s, vida %d" % [i, str(s.keys()), main.frame, str((h.position / T).snapped(Vector2(0.1, 0.1))), int(main.player_hp)])
		i += 1
		t = 0.0
		_jumped = false
		_air_seen = false
		jump_held = false


func _measure(s: Dictionary, delta: float) -> bool:
	var h: Halbert = main.halbert
	if s["measure"] == "alto":
		if t <= delta * 1.5:
			_press = true
			jump_held = true
			_min_y = h.position.y
			_x0 = h.position.y
		_min_y = minf(_min_y, h.position.y)
		if t > 0.2 and h.is_on_floor():
			report["salto_alto_tiles"] = snappedf((_x0 - _min_y) / T, 0.01)
			_log("salto en vertical: %.2f tiles" % report["salto_alto_tiles"])
			return true
		return false
	# hueco: corre desde 'from', salta en jump_at y mide de despegue a aterrizaje al mismo nivel
	var ja := float(s["jump_at"]) * T + T * 0.5
	if not _jumped:
		move = 1.0
		if h.position.x >= ja and h.is_on_floor():
			_press = true
			jump_held = true
			_jumped = true
			_x0 = h.position.x
			t = 0.0
		return false
	if not h.is_on_floor():
		_air_seen = true
	if _air_seen and h.is_on_floor():
		report["salto_hueco_tiles"] = snappedf((h.position.x - _x0) / T, 0.01)
		_log("salto corriendo: %.2f tiles de despegue a aterrizaje" % report["salto_hueco_tiles"])
		move = 0.0
		return true
	return false


func _snap(name: String, ahead: float) -> void:
	if _shot_dir == "":
		return
	var img: Image = main.get_viewport().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(_shot_dir)
	img.save_png(_shot_dir.path_join(name + ".png"))
	_log("captura " + name)
	var _a := ahead
