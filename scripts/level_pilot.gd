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
		{"go": 252.0},                                     # entra en la arena: Devium
		{"wait": 1.0},
		{"snap": "nivel_6_patio_arena"},
		{"boss": "bueno", "decide": "spare", "time": 420.0, "skip": true},
		{"go": 298.6, "jump_at": 264.6, "hold": 0.5},                                     # cruza la grieta: cierre del nivel
		{"wait": 2.5},
		{"snap": "nivel_7_cierre"},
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
	if OS.get_cmdline_user_args().has("--devium-check"):
		# combate con Devium: intro, tres duelos (bueno, normal con una muerte y reintento, torpe), los dos finales,
		# un toque suelto que no decide, nadie atrapado entre muros y el cierre del nivel
		steps = [{"wait": 0.3}, {"tp": Vector2(214.0, 38)}, {"wait": 0.5}, {"tp": Vector2(236.0, 38)}, {"go": 252.0},
				{"wait": 1.6},
				{"snap": "devium_intro"}, {"intro_wait": true},
				{"boss": "bueno", "decide": "spare", "tap": true, "soul_at_decide": 100.0, "time": 420.0},
				{"boss_restart": true}, {"walls_test": true},
				{"soul_limits": true}, {"soul": 100.0}, {"wait": 0.6}, {"snap": "devium_alma_max"},
				{"soul": -100.0}, {"wait": 0.6}, {"snap": "devium_alma_min"}, {"soul": 15.0},
				{"boss_restart": true}, {"boss": "torpe", "decide": "spare", "time": 330.0},
				{"boss_restart": true}, {"boss": "normal", "decide": "kill", "die_at": 14.0, "soul_at_decide": -100.0,
				"time": 520.0},
				{"go": 298.6, "jump_at": 264.6, "hold": 0.5}, {"wait": 2.5}, {"snap": "devium_cierre"}]
		if OS.get_environment("DEV_ROMPER") != "":   # romper dardos de Devium con Dardo (b1) y Descarga (p1)
			steps = steps.slice(0, 8) + [{"esquirlas": "b1"}, {"esquirlas": "p1"}, {"romper": "b1", "n": 3},
					{"romper": "b1", "n": 4}, {"romper": "p1", "n": 3}, {"romper": "p1", "n": 4}]
		if OS.get_environment("DEV_SOLO") != "":   # un solo duelo (ajustes): DEV_SOLO=normal
			steps = steps.slice(0, 8) + [{"boss": OS.get_environment("DEV_SOLO"), "decide": "spare", "time": 400.0}]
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


# ================================================================ Devium
const SKILL := {"bueno": {"react": 0.1, "dodge": 1.0, "fire": 1.0, "pre": true},
		"normal": {"react": 0.3, "dodge": 0.7, "fire": 0.7, "pre": true},
		"torpe": {"react": 0.45, "dodge": 0.3, "fire": 0.55, "pre": false}}
var _skip := false
var _decide := ""
var _rolls := {}
var _snapped := {}
var _deaths := 0
var _was_dead := false
var _died_forced := false
var _boss_t := 0.0
var _clip := -1
var _soul0 := 0.0
var _decided_t := -1.0
var _tap_done := false
var _intro_seen_again := false
var _stuck_t := 0.0
var _retry := {}


func skip_intro() -> bool:
	var k := _skip
	return k


func decide_key() -> String:
	return _decide


func _roll(id: int, p: float) -> bool:
	if not _rolls.has(id):
		_rolls[id] = randf() < p
	return _rolls[id]


func _boss_snap(tag: String) -> void:
	if not _snapped.has(tag):
		_snapped[tag] = true
		_snap(tag, 0.0)


func _boss_step(s: Dictionary, delta: float) -> bool:
	var f: DeviumFight = main.level.fight
	var h: Halbert = main.halbert
	var mode := String(s["boss"])
	var sk: Dictionary = SKILL[mode]
	_skip = bool(s.get("skip", false))
	_boss_t += delta
	move = 0.0
	_decide = ""
	if int(_boss_t * 60.0) % 600 == 0:
		_log("t %.0f: estado %d fase %d jefe %d, halbert %d, muertes %d, ataque %s, combate %.1f s" % [_boss_t, f.state,
				f.phase, int(f.boss.hp) if is_instance_valid(f.boss) else -1, int(main.player_hp), _deaths, f._act, f.fight_time])
	if main.player_dead:
		if not _was_dead:
			_was_dead = true
			_deaths += 1
			_log("muere %d a %.1f s de combate: jefe %d, golpes %s" % [_deaths, f.fight_time, int(f.boss.hp),
					str(f.stats.keys().map(func(k): return [k, int(f.stats[k]["aciertos"]), int(f.stats[k]["dano"])]))])
		return false
	if _was_dead:
		# reaparece en el altar: vuelve andando a la arena
		if h.position.x < 250.0 * T:
			move = 1.0
			_unstick(h)
			if f.state == DeviumFight.INTRO:
				_intro_seen_again = true
			return false
		_was_dead = false
		_retry = {"vida_jefe_al_volver": int(f.boss.hp), "vida_max": int(f.boss.max_hp), "fase": f.phase,
				"intro_repetida": f.state == DeviumFight.INTRO or _intro_seen_again}
		_log("reintento: " + str(_retry))
	if s.has("die_at") and not _died_forced and f.fight_time > float(s["die_at"]):
		_died_forced = true
		_log("muerte forzada a %.1f s de combate (jefe a %d)" % [f.fight_time, int(f.boss.hp)])
		main.hurt_player(999.0, Vector2.RIGHT)
		return false
	# capturas de cada ataque (la primera vez), del cambio de fase y de la decision
	if f.state == DeviumFight.FIGHT and f._act != "":
		var tags := {"lances": 0.45, "walls": 0.4, "ice": 0.6, "statues": 0.5, "charge": 0.6, "slide": 0.25, "stalag": 1.25}
		if f._act_t > tags.get(f._act, 0.5) and f._act_t < tags.get(f._act, 0.5) + delta * 1.5:
			_boss_snap("devium_" + {"lances": "lanzas", "walls": "muros", "ice": "hielo", "statues": "estatuas",
					"charge": "carga", "slide": "deslizar", "stalag": "estalagmitas"}[f._act])
		if f._act == "charge" and f._stun > 0.0 and f._stun < f.data.stun_time - 0.3:
			_boss_snap("devium_aturdido")
		if f._act == "charge" and _clip < 0 and mode == "bueno" and OS.get_environment("DEV_CLIP") == "":
			_clip = 0
		# DEV_CLIP=<ataque>: clip de 4 s de ese ataque en la fase 2 (SHOT_DIR/clip)
		if OS.get_environment("DEV_CLIP") == f._act and _clip < 0 and f.phase == 2:
			_clip = 0
	if f.state == DeviumFight.FIGHT and f.phase == 1 and f.boss.hp < f.boss.max_hp * 0.85:
		_boss_snap("devium_fase1")
	if f.state == DeviumFight.SHIFT and f._t > 0.7:
		_boss_snap("devium_fase2")
	if f.state == DeviumFight.FIGHT and f.phase == 2 and f.ice_t > 2.0 and f.statues.size() > 0:
		_boss_snap("devium_fase2_campo")
	if _clip >= 0 and _clip < (int(OS.get_environment("DEV_CLIP_LEN")) if OS.get_environment("DEV_CLIP_LEN") != "" else 240):
		if _clip % 3 == 0 and _shot_dir != "":
			var img: Image = main.get_viewport().get_texture().get_image()
			img.resize(640, 360, Image.INTERPOLATE_NEAREST)
			DirAccess.make_dir_recursive_absolute(_shot_dir.path_join("clip"))
			img.save_png(_shot_dir.path_join("clip/%03d.png" % (_clip / 3)))
		_clip += 1
	# decision
	if f.state == DeviumFight.DEFEATED:
		if f._t > 1.6:
			_boss_snap("devium_decision")
		if f._t > 1.3:
			if s.get("tap", false) and not _tap_done:
				_decide = String(s["decide"]) if f._t < 1.6 else ""
				if f._t > 2.4:
					_tap_done = true
					report["toque_suelto"] = "no decide nada (sigue de rodillas)" if f.state == DeviumFight.DEFEATED else "DECIDE"
			else:
				if _soul0 == 0.0:
					if s.has("soul_at_decide"):   # decidir en el extremo: el alma no pasa de -100 / +100
						main.combat.soul = float(s["soul_at_decide"])
					_soul0 = main.combat.soul
				_decide = String(s["decide"])
		return false
	if f.state in [DeviumFight.DECIDED, DeviumFight.ENDED]:
		if _decided_t < 0.0:
			_decided_t = _boss_t
			var st := {}
			for k in f.stats:
				var v: Dictionary = f.stats[k]
				var esq := "-" if v.get("usos", 0) == 0 else "%d %%" % int(round(100.0 * (1.0 - float(v["aciertos"]) / float(v["usos"]))))
				st[k] = {"veces": int(v.get("veces", 0)), "usos": int(v["usos"]), "aciertos": int(v["aciertos"]),
						"dano": int(v["dano"]), "esquivadas": esq, "rotas": int(v.get("destruidas", 0))}
			report["duelo_" + mode] = {"duracion_s": snappedf(f.fight_time, 0.1), "dano_recibido": int(f.damage_taken),
					"muertes": _deaths, "vida_halbert_al_final": int(main.player_hp), "ataques": st, "rastro_sobre_hielo": "%d %%" % roundi(100.0 * f.trail_on_ice / maxf(f.trail_total, 0.001)),
					"magia_media": "%d %%" % roundi(100.0 * _mana_sum / maxf(_mana_t, 0.001)),
					"decision": f.choice, "alma": "%+.0f (de %.0f a %.0f)" % [main.combat.soul - _soul0, _soul0, main.combat.soul],
					"reintento": _retry, "en_la_arena": h.position.x > 246.0 * T, "paso": main.abilities.get("paso", false)}
			_log("duelo %s: %s" % [mode, str(report["duelo_" + mode])])
		if _boss_t - _decided_t > 1.6:
			_boss_snap("devium_" + ("perdonar" if f.choice == "spare" else "rematar") )
		return f.crack_open and _boss_t - _decided_t > 2.0
	if f.state != DeviumFight.FIGHT and f.state != DeviumFight.SHIFT:
		return _boss_t > float(s["time"])
	if _boss_t > float(s["time"]):
		report["duelo_" + mode] = "NO TERMINA en %.0f s (jefe a %d)" % [_boss_t, int(f.boss.hp)]
		return true
	_boss_fight(f, h, sk, delta)
	return false


func _unstick(h: Halbert) -> void:
	## andando contra algo (un muro de cristal, un escalon): salta
	if absf(move) > 0.1 and h.is_on_floor() and absf(h.velocity.x) < 20.0:
		_stuck_t += 1.0 / 60.0
		if _stuck_t > 0.15:
			_press = true
			jump_held = true
			_jump_t = t
			_stuck_t = 0.0
	else:
		_stuck_t = 0.0
	if t - _jump_t > 0.45:
		jump_held = false


var _tr_hp := -1.0
var _tr_hit_t := 0.0


func _trace(f: DeviumFight, h: Halbert) -> void:
	## DEV_TRAZA=1: cada 0,5 s el estado de Devium, la magia, posiciones y el ultimo dano al jefe
	var b: DeviumBoss = f.boss
	if b.hp != _tr_hp:
		_tr_hp = b.hp
		_tr_hit_t = f.fight_time
	if int(_boss_t * 60.0) % 30 != 0:
		return
	var st := f.statues.filter(func(e): return is_instance_valid(e) and not e.dead)
	_log("traza %.1f: jefe %d inv %s act '%s' t %.1f stun %.1f x %.1f y %.1f | halbert x %.1f y %.1f vida %d mira %+d jefe %s | magia %d agotado %s descansa %s fuego '%s' | estatuas %d | ultimo dano al jefe hace %.1f s" % [
			f.fight_time, int(b.hp), b.invulnerable, f._act, f._act_t, f._stun, b.position.x / T, b.position.y / T,
			h.position.x / T, h.position.y / T, int(main.player_hp), int(h.facing),
			"delante" if signf(b.position.x - h.position.x) == h.facing else "DETRAS", int(main.mana), main.exhausted, _resting, _fire,
			st.size(), f.fight_time - _tr_hit_t])


var _mana_sum := 0.0
var _mana_t := 0.0


func _boss_fight(f: DeviumFight, h: Halbert, sk: Dictionary, _delta: float) -> void:
	var b: DeviumBoss = f.boss
	_mana_sum += main.mana / main.MAGIC.max_mana * _delta
	_mana_t += _delta
	if OS.get_environment("DEV_TRAZA") != "":
		_trace(f, h)
	var body := h.position + Side.height(0.9)
	var jump := false
	var dodge := 0.0
	# lanzas (y disparos de estatua) en vuelo
	for l in f.lances:
		if not is_instance_valid(l) or DeviumFight.Lance.LIFE - l.life < float(sk["react"]):
			continue
		var rel: Vector2 = body - l.position
		var along: float = rel.dot(l.dir)
		var tta: float = along / l.speed
		if along < 0.0 or tta > 0.7:
			continue
		var perp: Vector2 = rel - l.dir * along
		if perp.length() > 80.0 or not _roll(l.get_instance_id(), float(sk["dodge"])):
			continue
		if absf(l.dir.y) < 0.5:
			# casi horizontal: saltar justo antes (lo alto del salto dura ~0,5 s)
			if tta < 0.32:
				jump = true
		else:
			dodge = signf(perp.x) if absf(perp.x) > 4.0 else -signf(l.dir.x)
	# aviso de lanzas: salir de las lineas antes de que salgan
	if sk["pre"] and f._act == "lances" and not f._dirs.is_empty() and f._act_t > float(sk["react"]) \
			and _roll(f.get_instance_id() * 7 + int(f.fight_time), float(sk["dodge"])):
		var tip := f._tip()
		var danger := func(p: Vector2) -> bool:
			for d in f._dirs:
				var r: Vector2 = p - tip
				var al: float = r.dot(d)
				if al > 0.0 and (r - d * al).length() < 70.0:
					return true
			return false
		if danger.call(body):
			for sgn in [1.0, -1.0]:
				var q := body + Vector2(sgn * 220.0, 0)
				if q.x > f.x_min and q.x < f.x_max and not danger.call(q):
					dodge = sgn
					break
			if dodge == 0.0 and f._act_t > f.data.lance_telegraph - 0.12:
				jump = true
	# estalagmitas: ver la grieta bajo los pies y salir del grupo por el lado mas corto (o saltar si no da tiempo)
	var pend := f.stalags.filter(func(o): return is_instance_valid(o) and not o._up and o.warn_left() > 0.0)
	if not pend.is_empty():
		var lo: float = pend.map(func(o): return o.position.x).min() - 60.0
		var hi: float = pend.map(func(o): return o.position.x).max() + 60.0
		var wl: float = pend[0].warn_left()
		var inside := h.position.x > lo and h.position.x < hi
		if inside and wl < f.data.stalag_warn - float(sk["react"]) and _roll(pend[0].get_instance_id(), float(sk["dodge"])):
			var go := -1.0 if h.position.x - lo < hi - h.position.x else 1.0
			if (go < 0.0 and lo < f.x_min - 8.0 * T) or (go > 0.0 and hi > f.x_max + 0.5 * T):
				go = -go
			if wl < 0.22:
				jump = true
			dodge = go
	# estalagmitas en pie: la explosion (salir del radio, o saltar si ya no da tiempo)
	var stand := f.stalags.filter(func(o): return is_instance_valid(o) and o._up and not o._done)
	var avoid_x := []
	for o in stand:
		avoid_x.append(o.position.x)
	if not stand.is_empty():
		var bw: float = f.data.stalag_blast_warn
		var rad: float = f.data.stalag_blast_radius * T + 40.0
		var lo2: float = avoid_x.min()
		var hi2: float = avoid_x.max()
		for o in stand:
			var ll: float = o.life_left()
			if ll < bw + 0.15 - float(sk["react"]) * 0.5 and absf(h.position.x - o.position.x) < rad \
					and _roll(o.get_instance_id() * 3, float(sk["dodge"])):
				if ll < 0.25:
					jump = true
				var go2 := -1.0 if h.position.x - lo2 < hi2 - h.position.x else 1.0
				if (go2 < 0.0 and lo2 < f.x_min - 7.5 * T) or (go2 > 0.0 and hi2 > f.x_max):
					go2 = -go2
				dodge = go2
				break
	# carga: saltar cuando se acerca
	if f._act == "charge" and f._act_t >= f.data.charge_telegraph and f._stun <= 0.0:
		var ahead: float = (h.position.x - b.position.x) * f._charge_dir
		# salta cuando el bloque va a tocarle en 0,1-0,25 s (lo alto del salto dura ~0,55 s)
		# (a la velocidad real: Cristalizado le frena)
		var lead: float = (ahead - 80.0) / (f.data.charge_speed * Side.PPU * maxf(b.status.speed_multiplier(), 0.5))
		if ahead > 0.0 and lead < 0.25 and lead > -0.05 and _roll(f.get_instance_id() * 13 + int(f.fight_time / 3.0), float(sk["dodge"])):
			jump = true
	# colocacion: entre 4 y 8 tiles de Devium, dentro del patio
	var dx: float = b.position.x - h.position.x
	var dist := absf(dx) / T
	var charging: bool = f._act == "charge" and f._stun <= 0.0
	if charging:
		move = 0.0      # quieto y saltar en el momento: huir en la misma direccion alarga el contacto
	elif dodge != 0.0:
		move = dodge
	elif dist < 4.0:
		move = -signf(dx)
		if (move < 0.0 and h.position.x < f.x_min + T) or (move > 0.0 and h.position.x > f.x_max - T):
			move = signf(dx)
	elif dist > 8.0:
		move = signf(dx)
	# dentro de un grupo que brota (le perdona mientras sale): salir por el lado mas corto
	if not stand.is_empty() and dodge == 0.0:
		var lo3: float = avoid_x.min() - 30.0
		var hi3: float = avoid_x.max() + 30.0
		if h.position.x > lo3 and h.position.x < hi3:
			move = -1.0 if h.position.x - lo3 < hi3 - h.position.x else 1.0
			dodge = move
	# no andar contra una estalagmita en pie (dana al tocarla): parar delante
	if move != 0.0 and dodge == 0.0:
		for o in stand:
			var ddx: float = o.position.x - h.position.x
			if signf(ddx) == move and absf(ddx) < o.contact_half() + 40.0 and h.position.y > o.position.y - 40.0:
				move = 0.0
				break
	# disparo: estatuas primero (bueno y normal), luego Devium; Muro de escarcha bajo Devium aturdido (bueno).
	# Solo lo que esta al alcance del Dardo; si el blanco queda a la espalda, se gira (un paso hacia el):
	# con el brazo limitado al semicirculo delantero, apuntar atras no lanza nada
	var reach: float = 9.5 * Side.PPU
	var dart: AttackData = main._slot_attack("b1")
	if dart:
		reach = dart.reach * Side.PPU * 0.95
	var tgt: Node2D = b
	if sk["pre"]:
		for e in f.statues:
			if is_instance_valid(e) and not e.dead and absf(e.position.x - h.position.x) < reach \
					and (tgt == b or absf(e.position.x - h.position.x) < absf(tgt.position.x - h.position.x)):
				tgt = e
	var tdx: float = tgt.position.x - h.position.x
	if not charging and dodge == 0.0 and absf(tdx) > 8.0 and signf(tdx) != h.facing:
		move = signf(tdx)
		# girarse sin dar el paso contra una estalagmita en pie
		for o in stand:
			var ddx2: float = o.position.x - h.position.x
			if signf(ddx2) == move and absf(ddx2) < o.contact_half() + 40.0:
				move = 0.0
				h.facing = signf(tdx)
				break
	if jump and h.is_on_floor():
		_press = true
		jump_held = true
		_jump_t = t
	_unstick(h)
	aim = tgt.center() if tgt.has_method("center") else tgt.position
	if fmod(_boss_t, 1.0) < float(sk["fire"]) and absf(tdx) < reach and signf(tdx) == h.facing:
		_fire = "b1"     # rafagas: dispara esa fraccion de cada segundo
	if sk["dodge"] >= 1.0 and f._stun > 0.0 and main.cooldowns.get(&"frost_wall", 0.0) <= 0.0:
		_fire = "p1"
		aim = Vector2(b.position.x, b.position.y - 20.0)
	_trail_escape(f, h, sk)


func _trail_escape(f: DeviumFight, h: Halbert, sk: Dictionary) -> void:
	## esquirlas de la carga bajo los pies: subir a la repisa si queda cerca (o sin magia), si no abrir hueco a
	## disparos hacia el suelo; no andar hacia esquirlas; en la repisa, quedarse mientras quede rastro
	if f._trail.is_empty() or f.state != DeviumFight.FIGHT:
		_plat_goal = Vector2.ZERO
		return
	var hc := int(floor(h.position.x / DeviumFight.TRAIL_CELL))
	var on_floor: bool = h.is_on_floor() and absf(h.position.y - f.floor_y) < 8.0
	var up: bool = f.floor_y - h.position.y > 1.5 * T
	if up and h.is_on_floor():
		# a salvo en la repisa: se queda mientras haya esquirlas armadas debajo o cerca, mirando a Devium
		var below := false
		for c in f._trail:
			var cx: float = (c + 0.5) * DeviumFight.TRAIL_CELL
			if absf(cx - h.position.x) < 4.0 * T:
				below = true
				break
		if below:
			move = 0.0
			var tdx: float = f.boss.position.x - h.position.x
			if absf(tdx) > 8.0:
				h.facing = signf(tdx)
			return
		_plat_goal = Vector2.ZERO
		return
	var under: bool = f._trail.has(hc)
	var near_plat := Vector2.ZERO
	var pd := INF
	for r in f._plats:
		var dd := maxf(maxf(r.x - h.position.x, h.position.x - r.y), 0.0)
		if dd < pd:
			pd = dd
			near_plat = r
	if not under and on_floor:
		# no meterse en las esquirlas
		var nc := int(floor((h.position.x + move * 40.0) / DeviumFight.TRAIL_CELL))
		if move != 0.0 and f._trail.has(nc):
			move = 0.0
		return
	if _plat_goal != Vector2.ZERO or pd < 2.5 * T or main.mana < 32.0 or main.exhausted or _resting:
		if _plat_goal == Vector2.ZERO:
			_plat_goal = near_plat
		var cx := (_plat_goal.x + _plat_goal.y) * 0.5
		var inside := h.position.x > _plat_goal.x + 10.0 and h.position.x < _plat_goal.y - 10.0
		move = 0.0 if inside and not on_floor and h.velocity.y > 0.0 else signf(cx - h.position.x)
		if on_floor and (inside or absf(h.position.x - clampf(h.position.x, _plat_goal.x, _plat_goal.y)) < 1.2 * T):
			_press = true
		jump_held = not on_floor or _press     # salto entero (soltarlo lo corta y no llega a la repisa)
		return
	# abrir hueco: Dardo al suelo delante de los pies
	if on_floor:
		move = 0.0
		aim = Vector2(h.position.x + h.facing * 24.0, f.floor_y + 2.0)
		_fire = "b1"


var _plat_goal := Vector2.ZERO


var _rt := {}


func _romper_test(s: Dictionary, delta: float) -> bool:
	## abanico de n dardos de Devium hacia Halbert, quieto; dispara el ataque del hueco s["romper"] al dardo mas
	## cercano mientras quede alguno. Mide cuantos rompe, la magia que gasta y los golpes que recibe
	var f: DeviumFight = main.level.fight
	var h: Halbert = main.halbert
	var slot: String = s["romper"]
	var n: int = s["n"]
	var tag := "romper_%s_%d" % ["dardo" if slot == "b1" else "descarga", n]
	if t <= delta * 1.5:
		f.paused = true
		for l in f.lances.duplicate():
			l.queue_free()
		f.lances.clear()
		main.heal_player()
		main.cooldowns.clear()
		h.position = Vector2(256.0 * T, 42.0 * T)
		h.velocity = Vector2.ZERO
		h.facing = 1.0
		_rt = {"hp0": main.player_hp, "mana": main.mana, "spent": 0.0, "rotas0": int(f.stats.get("lanzas", {}).get("destruidas", 0)),
				"shots": 0}
		return false
	move = 0.0
	_fire = ""
	_rt["spent"] += maxf(float(_rt["mana"]) - main.mana, 0.0)
	_rt["mana"] = main.mana
	if t > 0.4 and not _rt.has("fired"):
		var tip := Vector2(264.0 * T, 42.0 * T) + Side.height(2.0)
		var aim0: Vector2 = (h.position + Side.height(1.0) - tip).normalized()
		for k in n:
			f._fire(tip, aim0.rotated(deg_to_rad(f.data.lance_spread_deg) * (k - (n - 1) * 0.5)), f.data.lance_speed,
					f.data.lance_damage, "lanzas")
		_rt["fired"] = t
	if _rt.has("fired"):
		var live := f.lances.filter(func(o): return is_instance_valid(o))
		if not live.is_empty():
			var best: Node2D = live[0]
			for o in live:
				if o.position.distance_to(h.position) < best.position.distance_to(h.position):
					best = o
			aim = best.position + best.dir * best.speed * 0.08
			_fire = slot
		if _shot_dir != "" and int(t / delta) % 3 == 0:
			var img: Image = main.get_viewport().get_texture().get_image()
			img.resize(640, 360, Image.INTERPOLATE_NEAREST)
			DirAccess.make_dir_recursive_absolute(_shot_dir.path_join(tag))
			img.save_png(_shot_dir.path_join(tag).path_join("%03d.png" % int(t / delta)))
		if t > float(_rt["fired"]) + 2.2:
			var rotas := int(f.stats.get("lanzas", {}).get("destruidas", 0)) - int(_rt["rotas0"])
			report[tag] = {"rotos": "%d de %d" % [rotas, n], "magia_gastada": int(_rt["spent"]),
					"dano_recibido": int(float(_rt["hp0"]) - main.player_hp)}
			_log("%s: %s" % [tag, str(report[tag])])
			f.paused = false
			return true
	return false


func _encuadre_check() -> void:
	## para cada casilla donde Halbert puede estar (de pie en suelo o repisa, y hasta 3 casillas por encima en el
	## salto), mirando a los dos lados: cabe entera su caja en la vista? Sin y con keep_in (la camara de ahora).
	## Fuera de toda sala (pasos), la camara es la de la sala de la que viene: se prueban todas las vecinas
	var lv = main.level
	var cam: CamaraJuego = main.get("camara")
	if lv == null or cam == null:
		_log("encuadre: sin nivel o sin camara fantasma")
		return
	var map: Array = main.room.map
	var fallos := [0, 0]
	var total := 0
	var donde := {}
	var saved: String = lv._room_name
	for y in range(1, map.size() - 1):
		var row: String = map[y]
		for x in range(1, row.length() - 1):
			if row[x] == "#" or not (map[y + 1][x] == "#" or map[y + 1][x] == "="):
				continue
			for k in 4:
				var ty := y - k
				if ty < 0 or map[ty][x] == "#":
					break
				var feet := Vector2(x * T + T * 0.5, (y + 1 - k) * T)
				var tile := Vector2i(x, ty)
				var vecinas := []
				for n in lv.rooms:
					if lv.rooms[n].grow(1).has_point(tile):
						vecinas = [n]
						break
				if vecinas.is_empty():
					for n in lv.rooms:
						if lv.rooms[n].grow(5).has_point(tile):
							vecinas.append(n)
				total += 1
				for keep in [false, true]:
					var bad := false
					for n in vecinas:
						lv._room_name = n
						for f in [-1.0, 1.0]:
							var c: Vector2 = cam.view_center(feet, f, keep)
							var v := Rect2(c - CamaraJuego.VIEW * 0.5, CamaraJuego.VIEW)
							if not v.encloses(Rect2(feet + CamaraJuego.CAJA.position, CamaraJuego.CAJA.size)):
								bad = true
					if bad:
						fallos[1 if keep else 0] += 1
						if not keep:
							var key: String = vecinas[0] if vecinas.size() == 1 else "paso entre " + ", ".join(vecinas)
							donde[key] = donde.get(key, 0) + 1
	lv._room_name = saved
	report["encuadre"] = {"casillas": total, "fallaban_antes": fallos[0], "fallan_ahora": fallos[1], "donde_antes": donde}
	_log("encuadre: %s" % JSON.stringify(report["encuadre"]))


func _esquirlas_test(s: Dictionary, delta: float) -> bool:
	## Halbert quieto sobre un rastro de esquirlas ya armado: un disparo al suelo delante; cuenta casillas limpias
	var f: DeviumFight = main.level.fight
	var h: Halbert = main.halbert
	var slot: String = s["esquirlas"]
	var tag := "esquirlas_%s" % ("dardo" if slot == "b1" else "descarga")
	if t <= delta * 1.5:
		f.paused = true
		main.heal_player()
		main.cooldowns.clear()
		if slot == "b1":
			main.cooldowns[&"descarga"] = 9.0     # si no, _magic_gate cambia el Dardo por la Descarga
		h.position = Vector2(266.0 * T, f.floor_y)
		h.velocity = Vector2.ZERO
		h.facing = 1.0
		f._clear_trail()
		f._freeze_trail(h.position.x - 6.0 * T, h.position.x + 6.0 * T)
		for c in f._armed:
			f._armed[c] = 99.0          # sin dano durante la prueba
		_rt = {"n0": f._trail.size(), "shot": false}
		return false
	move = 0.0
	_fire = ""
	if t > 0.3 and not _rt["shot"]:
		aim = Vector2(h.position.x + 1.5 * T, f.floor_y + 2.0)
		_fire = slot
		if main.cooldowns.get(main._slot_attack(slot).id, 0.0) > 0.0:
			_rt["shot"] = true
	if _shot_dir != "" and int(t / delta) % 3 == 0:
		var img: Image = main.get_viewport().get_texture().get_image()
		img.resize(640, 360, Image.INTERPOLATE_NEAREST)
		DirAccess.make_dir_recursive_absolute(_shot_dir.path_join(tag))
		img.save_png(_shot_dir.path_join(tag).path_join("%03d.png" % int(t / delta)))
	if t > 2.0:
		report[tag] = "%d casillas limpias de %d" % [int(_rt["n0"]) - f._trail.size(), int(_rt["n0"])]
		_log("%s: %s" % [tag, report[tag]])
		f._clear_trail()
		f.paused = false
		return true
	return false


func _walls_test(delta: float) -> bool:
	## dos muros de cristal con Halbert entre ellos: tiene que poder salir hacia los dos lados (saltandolos)
	var f: DeviumFight = main.level.fight
	var h: Halbert = main.halbert
	if t <= delta * 1.5:
		f.paused = true
		h.position = Vector2(258.5 * T, 42.0 * T)
		h.velocity = Vector2.ZERO
		for x in [255.5, 262.5]:
			var w := DeviumFight.CrystalWall.new()
			w.fight = f
			w.lifetime = 99.0
			w.position = Vector2(x * T, 42.0 * T)
			main.world.add_child(w)
			main.barriers.append(w)
			f.walls.append(w)
		_snapped.erase("devium_muros_entre")
		return false
	if t > 0.5 and t < 0.6:
		_boss_snap("devium_muros_entre")
	var goal: float = 250.5 * T if t < 6.0 else 266.0 * T
	if t >= 6.0 and not report.has("muros_izquierda"):
		report["muros_izquierda"] = "sale (x %.1f)" % (h.position.x / T) if h.position.x < 254.0 * T else "ATRAPADO en x %.1f" % (h.position.x / T)
		h.position = Vector2(258.5 * T, 42.0 * T)
		h.velocity = Vector2.ZERO
	move = 0.0 if absf(goal - h.position.x) < 20.0 else signf(goal - h.position.x)
	_unstick(h)
	if t >= 12.0:
		report["muros_derecha"] = "sale (x %.1f)" % (h.position.x / T) if h.position.x > 264.0 * T else "ATRAPADO en x %.1f" % (h.position.x / T)
		_log("muros: %s / %s" % [report["muros_izquierda"], report["muros_derecha"]])
		for w in f.walls.duplicate():
			w.shatter()
		f.paused = false
		return true
	return false


func aim_point() -> Vector2:
	return aim


func fire_slot() -> String:
	return _magic_gate(_fire)


var _resting := false


func _magic_gate(want: String) -> String:
	## como jugaria alguien que mira la barra: rafagas, y al bajar de 30 deja de disparar hasta tener 90 (salvo
	## con Devium aturdido, que es cuando compensa vaciarla); la Descarga cuando esta lista y sobra magia.
	## Con los valores antiguos (sin agotado) dispara sin mirar, como antes
	if want == "" or not main.MAGIC.exhaust:
		return want
	if main.exhausted:
		return ""
	var stunned := false
	if main.level and main.level.fight and main.level.fight.state == DeviumFight.FIGHT:
		stunned = main.level.fight._stun > 0.0
	if _resting and not stunned:
		if main.mana < 90.0:
			return ""
		_resting = false
	if main.mana < 30.0 and not stunned:
		_resting = true
		return ""
	var p1: AttackData = main._slot_attack("p1")
	if want == "b1" and p1 and p1.id == &"descarga" and main.cooldowns.get(p1.id, 0.0) <= 0.0 \
			and main.mana >= p1.mana_cost + 10.0:
		return "p1"
	return want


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
	if s.has("boss"):          # el duelo lleva su propia muerte y reintento
		if _boss_step(s, delta):
			_boss_t = 0.0
			_deaths = 0
			_died_forced = false
			_clip = -1 if _clip < 0 else 999
			_soul0 = 0.0
			_decided_t = -1.0
			_retry = {}
			_intro_seen_again = false
			_decide = ""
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
		var tp: Vector2 = s["tp"] if s["tp"] is Vector2 else Vector2(s["tp"][0], s["tp"][1])   # rutas en json: [x, y]
		h.position = Vector2(tp.x * T + T * 0.5, tp.y * T)
		h.velocity = Vector2.ZERO
		i += 1
		t = 0.0
		return
	if s.has("guard_check"):
		_guard_check(String(s["guard_check"]))
		i += 1
		t = 0.0
		return
	if s.has("intro_wait"):
		var f: DeviumFight = main.level.fight
		if f.state == DeviumFight.INTRO and t > 4.5:
			_boss_snap("devium_intro_frase")
		if f.state == DeviumFight.RISE:
			_boss_snap("devium_levanta")
		if f.state == DeviumFight.FIGHT or t > 20.0:
			report["intro"] = "%.1f s hasta el combate" % t
			i += 1
			t = 0.0
		return
	if s.has("soul_limits"):
		# el alma se queda en -100..+100 aunque se le sume de mas; capturas de Halbert en los dos extremos
		var c = main.combat
		c.soul = 250.0
		var hi: float = c.soul
		c.soul = -250.0
		var lo: float = c.soul
		c.soul = -100.0
		c.soul -= 15.0
		var lo2: float = c.soul
		report["alma_limites"] = "+250 -> %+.0f, -250 -> %+.0f, -100 - 15 -> %+.0f" % [hi, lo, lo2]
		_log("alma: " + String(report["alma_limites"]))
		i += 1
		t = 0.0
		return
	if s.has("soul"):
		main.combat.soul = float(s["soul"])
		i += 1
		t = 0.0
		return
	if s.has("boss_restart"):
		main.level.fight.restart_for_test()
		main.heal_player()
		main.cooldowns.clear()
		i += 1
		t = 0.0
		return
	if s.has("encuadre"):
		_encuadre_check()
		i += 1
		t = 0.0
		return
	if s.has("esquirlas"):
		if _esquirlas_test(s, delta):
			i += 1
			t = 0.0
		return
	if s.has("romper"):
		if _romper_test(s, delta):
			i += 1
			t = 0.0
		return
	if s.has("walls_test"):
		if _walls_test(delta):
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
