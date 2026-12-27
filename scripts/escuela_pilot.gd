extends LevelPilot
## Piloto de la escuela (-- --demo-nivel en scenes/escuela.tscn): sigue la ruta de RUTA (json de pasos, generado con
## el plano del nivel), rompe los muros falsos, recoge sus objetos, supera la emboscada y llega a la arena. Con
## SHOT_DIR saca capturas. Cura a Halbert al 40 %: comprueba el recorrido, no la dificultad (cuenta esas curas).

var _heals := 0
var _low := {}
var _leg := 0                 # paso y sitio donde empieza el tramo, para repetirlo si se desvia
var _leg_at := Vector2.ZERO
var _tries := 0
var _drops := 0
var _pelea := 0.0             # s peleando en el paso actual


func _init(m: Node) -> void:
	super(m)
	if OS.get_cmdline_user_args().has("--nivel-mapa"):
		return
	if OS.get_cmdline_user_args().has("--devium-check"):
		_traslada()
		return
	var f := OS.get_environment("RUTA")
	steps = JSON.parse_string(FileAccess.get_file_as_string(f)) if f != "" else [{"wait": 1.0}]
	log_steps = OS.get_environment("LOG_PASOS") != ""


func _traslada() -> void:
	## los pasos del combate con Devium (level_pilot.gd) estan en las casillas del nivel retirado, cuya arena era igual:
	## Devium en 270 y suelo en 42. Se llevan a la de la escuela
	var dx := float(main.level.data["devium"][0]) - 270.0
	var dy := float(main.level.data["devium"][1]) - 42.0
	for s in steps:
		for k in ["go", "jump_at"]:
			if s.has(k):
				s[k] = float(s[k]) + dx
		if s.has("tp"):
			s["tp"] = Vector2(s["tp"].x + dx, s["tp"].y + dy)


func _enemy_in_sight() -> Enemy:
	## si tras 6 s no lo ha tumbado (a cubierto tras una repisa o un muro), sigue la ruta
	return super() if _pelea < 6.0 else null


func step(delta: float) -> void:
	if main.dialogo and main.dialogo.is_open() and not (i < steps.size() and steps[i].has("boss")):   # las frases avanzan solas; la ruta espera
		move = 0.0
		return
	if main.player_hp < main.PLAYER_HP * 0.4 and not main.player_dead and i < steps.size():
		_heals += 1
		var r: String = main.level.room_at(main.halbert.position)
		_low[r] = int(_low.get(r, 0)) + 1
		main.heal_player()
	if i < steps.size():
		var s: Dictionary = steps[i]
		if s.has("at"):
			var want := Vector2(s["at"][0] * T + T * 0.5, s["at"][1] * T)
			var ok: bool = main.halbert.position.distance_to(want) < 40.0
			_log("%s%s %s en f%d %s vida %d" % ["OK" if ok else "FALLO", " (intento %d)" % (_tries + 1) if _tries > 0 else "", str(s["at"]), main.frame, main.level.room_at(main.halbert.position), int(main.player_hp)])
			if not ok and _tries < 5:
				_retry_leg()
				return
			if not ok:
				main.halbert.position = want
				main.halbert.velocity = Vector2.ZERO
			i += 1
			t = 0.0
			_leg = i
			_leg_at = want
			_tries = 0
			return
		if s.has("foto"):          # salta al sitio, deja asentarse la camara y sigue
			if t == 0.0:
				main.halbert.position = Vector2(s["foto"][0] * T + T * 0.5, s["foto"][1] * T)
				main.halbert.velocity = Vector2.ZERO
			t += delta
			move = 0.0
			if t > float(s.get("espera", 1.0)):
				i += 1
				t = 0.0
			return
		if s.has("die"):
			move = 0.0
			if t == 0.0:
				main.hurt_player(999.0, Vector2.RIGHT)
			t += delta
			if not main.player_dead and t > 0.5:
				i += 1
				t = 0.0
			return
		if s.has("estado"):        # oleadas, cierres y vida en este momento
			var g := {}
			for x in main.level.gates:
				g[x] = main.level.gates[x].closed
			_log("estado %s: final %s, oleadas %d, cierres %s, en %s, vida %d de %d" % [s["estado"], main.level.finished, main.level.waves_state, str(g), str((main.halbert.position / T).snapped(Vector2(0.1, 0.1))), int(main.player_hp), int(main.PLAYER_HP)])
			i += 1
			return
		if s.has("sin_enemigos"):  # medidas de camara: nadie que distraiga la ruta
			for e in main.enemies.duplicate():
				if is_instance_valid(e) and e.get_children().any(func(c): return c is NoviceAI):
					main.enemies.erase(e)
					e.queue_free()
			i += 1
			return
		if s.has("fin"):
			_log("curas de ayuda %d %s, objetos %s" % [_heals, str(_low), str(main.level.secrets.found)])
			i += 1
			return
		if s.has("rompe") or s.has("dardo"):
			t += delta
			move = 0.0
			var p: Array = s.get("p", s.get("dardo"))
			aim = Vector2(p[0], p[1]) * T
			if absf(aim.x - main.halbert.position.x) > 20.0 and signf(aim.x - main.halbert.position.x) != main.halbert.facing:
				move = 0.3 * signf(aim.x - main.halbert.position.x)
			_fire = ("p1" if s.has("rompe") else "b1") if t > 0.3 and fmod(t, 0.4) < 0.2 else ""
			var ya: bool = s.has("rompe") and not main.level.secrets.walls.has(s["rompe"])
			if ya or t > (15.0 if s.has("rompe") else 0.8):
				_log("muro %s: %s" % [s.get("rompe", "dardo"), "cae" if ya else "sigue en pie"])
				_fire = ""
				i += 1
				t = 0.0
			return
	if i < steps.size() and steps[i].has("go") and _enemy_in_sight():
		t = maxf(t - delta, 0.0)   # el tiempo de pelea no cuenta como atasco
		_pelea += delta
	var before := i
	var pre: Dictionary = steps[i] if i < steps.size() else {}
	super(delta)
	if pre.has("lento"):
		var v: float = [0.45, 0.7, 0.3, 1.0, 0.55, 0.2][_tries]
		move = clampf(move, -v, v)
	if i != before:
		_pelea = 0.0
	if i != before and pre.has("y") and main.halbert.is_on_floor() and main.halbert.position.y < float(pre["y"]) * T - 20.0 and _drops < 6:
		steps.insert(i, {"settle": 0.25, "y": pre["y"]})   # se ha quedado en una repisa de paso: se deja caer
		steps.insert(i, {"drop": 1})
		_drops += 1
		return
	if i != before:
		_drops = 0
	if i != before and pre.has("y") and absf(main.halbert.position.y - float(pre["y"]) * T) > 20.0:
		if OS.get_environment("LOG_PASOS") != "":
			_log("desvio en el paso %d %s: esta en %s" % [before, str(pre), str((main.halbert.position / T).snapped(Vector2(0.1, 0.1)))])
		if _tries < 5:
			_retry_leg()


func _retry_leg() -> void:
	_tries += 1
	i = _leg
	t = 0.0
	_jumped = false
	jump_held = false
	if _leg_at != Vector2.ZERO:
		main.halbert.position = _leg_at
		main.halbert.velocity = Vector2.ZERO
