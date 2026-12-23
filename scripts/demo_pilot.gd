class_name DemoPilot
extends RefCounted
## Piloto automatico de la demo lateral (-- --demo-lateral): recorre la sala con una lista fija de pasos para
## grabar el clip (correr, saltar entre repisas, disparar en varios angulos tambien en el aire, hacer brotar un
## pilar de escarcha y subirse a el). Entrega a Halbert la misma entrada que el teclado y el raton.

var main: Node
var steps: Array = []
var i := 0
var t := 0.0                 # s en el paso actual
var move := 0.0
var jump_held := false
var _jump_pressed := false
var down := false
var aim := Vector2.ZERO
var _aim_set := false
var _fire := ""
var _fired := 0
var log_steps := true
var quit_at_end := false


func _init(m: Node) -> void:
	main = m
	steps = [
		{"wait": 0.5},
		{"go": 545},
		{"jump": 0.4},                                           # atraviesa la repisa baja desde abajo
		{"floor": true},
		{"go": 525},
		{"aim": Vector2(440, 1156)},
		{"fire": "p1", "at": "aim", "n": 1},                     # pilar de escarcha sobre la repisa
		{"wait": 0.15},
		{"go": 440, "jump_at": 505, "hold": 0.4},                # se sube al pilar
		{"floor": true},
		{"wait": 0.15},
		{"go": 230, "jump_at": 460, "hold": 0.45},               # y de alli a la cornisa alta
		{"floor": true},
		{"wait": 0.3},
		{"aim": Vector2(1000, 586)},
		{"fire": "b1", "at": "aim", "n": 1},                     # hacia arriba
		{"aim": Vector2(1100, 1406)},
		{"fire": "b1", "at": "aim", "n": 1},                     # hacia abajo
		{"legacy": true},
		{"aim": Vector2(330, 300)},
		{"fire": "b1", "at": "aim", "n": 1},                     # casi vertical, a la derecha
		{"aim": Vector2(120, 300)},
		{"fire": "b1", "at": "aim", "n": 1},                     # casi vertical, a la izquierda
		{"legacy": false},
		{"go": 690},
		{"floor": true},
		{"show": "cast_heavy", "secs": 0.7},
		{"show": "dash_frost", "secs": 0.35},
		{"show": "dash_shadow", "secs": 0.35},
		{"show": "double_jump", "secs": 0.3},
		{"show": "glide", "secs": 0.6},
		{"show": "dive", "secs": 0.45},
		{"show": "grapple_throw", "secs": 0.3},
		{"show": "grapple_hang", "secs": 0.9},
		{"show": "swim", "secs": 0.9},
		{"show": "interact", "secs": 0.4},
		{"show": "pickup", "secs": 0.4},
		{"show": "kneel_in", "secs": 0.5},
		{"show": "kneel_loop", "secs": 0.8},
		{"show": "kneel_out", "secs": 0.4},
		{"legacy": true},
		{"go": 840, "jump_at": 680, "hold": 0.4},                # a la repisa media
		{"fire": "b1", "at": "e0", "n": 1, "air": true},         # disparo en el aire
		{"floor": true},
		{"go": 1000},
		{"fire": "b1", "at": "e0", "n": 3},
		{"go": 1420, "jump_at": 1005, "hold": 0.4},              # salta el hueco
		{"fire": "b1", "at": "e1", "n": 1, "air": true},
		{"floor": true},
		{"go": 1530, "jump_at": 1425, "hold": 0.3},              # sube al bloque
		{"floor": true},
		{"fire": "b1", "at": "e0", "n": 3},
		{"wait": 0.4},
		{"fire": "b1", "at": "e1", "n": 3},                      # hacia abajo, al valle
		{"go": 1980, "jump_at": 1770, "hold": 0.45},             # a la repisa del valle
		{"floor": true},
		{"fire": "b1", "at": "e1", "n": 2},                      # casi en vertical
		{"wait": 0.3},
		{"go": 2420},
		{"floor": true},
		{"go": 2650, "jump_at": 2405, "hold": 0.4},              # escalera de repisas
		{"floor": true},
		{"go": 2960, "jump_at": 2770, "hold": 0.45},
		{"fire": "b1", "at": "e1", "n": 1, "air": true},
		{"floor": true},
		{"go": 3380, "jump_at": 3150, "hold": 0.45},
		{"floor": true},
		{"aim": Vector2(3000, 406)},
		{"fire": "b1", "at": "aim", "n": 1},
		{"go": 3720},
		{"floor": true},
		{"aim": Vector2(3100, 1456)},
		{"fire": "b1", "at": "aim", "n": 1},
		{"wait": 1.2},
	]


## -- --pose-check: cada animacion con brazo, mirando a ambos lados, en los 13 angulos, con las capas del alma;
## guarda un recorte por pose en la carpeta de POSE_DIR (por defecto user://poses).
static func pose_steps(anims: Array, angles: Array) -> Array:
	var st: Array = [{"wait": 0.6}, {"soul": -100.0}]
	for an in anims:
		for side in [1.0, -1.0]:
			for ang in angles:
				st.append({"aim_ang": ang, "side": side, "show": an, "secs": 0.12})
				st.append({"aim_ang": ang, "side": side, "snap": "%s_%s_%d" % [an, "d" if side > 0 else "i", ang]})
	return st


## -- --aura-check: Halbert quieto apuntando al frente con el Alma en -100, -40, 0, +40 y +100.
static func aura_steps() -> Array:
	var st: Array = [{"wait": 0.6}]
	for v in [-100, -40, 0, 40, 100]:
		st.append({"soul": float(v)})
		st.append({"aim_ang": 15, "side": 1.0, "show": "idle", "secs": 0.4})
		st.append({"aim_ang": 15, "side": 1.0, "snap": "aura_%d" % v})
	# a +100, con un proyectil de Sal recien lanzado al lado para comparar el azul con el cian
	st.append({"aim_ang": 15, "side": 1.0, "fire": "b1", "at": "aim", "n": 1})
	st.append({"aim_ang": 15, "side": 1.0, "snap": "aura_100_sal"})
	return st


func _snap(name: String) -> void:
	var img: Image = main.get_viewport().get_texture().get_image()
	var h: Halbert = main.halbert
	var k := img.get_width() / 640.0
	var p: Vector2 = h.get_global_transform_with_canvas().origin * k
	var r := Rect2i(int(p.x - 70 * k), int(p.y - 80 * k), int(140 * k), int(100 * k))
	r = r.intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	var dir := OS.get_environment("POSE_DIR")
	if dir == "":
		dir = OS.get_user_data_dir() + "/poses"
	DirAccess.make_dir_recursive_absolute(dir)
	img.get_region(r).save_png(dir + "/" + name + ".png")


func aim_point() -> Vector2:
	return aim


func fire_slot() -> String:
	return _fire


func read() -> Dictionary:
	var p := _jump_pressed
	_jump_pressed = false
	if not _aim_set:
		var h: Halbert = main.halbert
		var f := signf(move) if absf(move) > 0.01 else h.facing
		aim = h.shoulder_global() + Vector2(f * 400.0, 0)
	return {"move": move, "jump_pressed": p, "jump_held": jump_held, "down": down, "aim": aim}


func _press_jump() -> void:
	_jump_pressed = true
	jump_held = true


func _target(s: Dictionary) -> Vector2:
	var at: String = s.get("at", "aim")
	if at.begins_with("e"):
		var e: Enemy = _dummy(int(at.substr(1)))
		if e:
			return e.center()
	return aim


func _dummy(k: int) -> Enemy:
	for e in main.enemies:
		if not e.dead and e.get_meta("spawn") == main.DUMMIES[k]:
			return e
	return null


func step(delta: float) -> void:
	_fire = ""
	if i >= steps.size():
		move = 0.0
		if quit_at_end:
			main.get_tree().quit()
		return
	var s: Dictionary = steps[i]
	var h: Halbert = main.halbert
	t += delta
	var done := false
	if t > float(s.get("hold", 0.0)):
		jump_held = false
	if s.has("wait"):
		move = 0.0
		done = t >= float(s["wait"])
	elif s.has("snap"):
		# comprobacion de poses: recorte de la pantalla alrededor de Halbert
		move = 0.0
		if t > delta * 2.5:
			_snap(String(s["snap"]))
			done = true
	elif s.has("legacy"):
		# lado del Legado: el aura, los ojos y las grietas salen del signo del Alma
		main.combat.soul = -70.0 if s["legacy"] else 15.0
		done = true
	elif s.has("soul"):
		main.combat.soul = float(s["soul"])
		done = true
	elif s.has("weapon"):
		main._toggle_weapon(StringName(s["weapon"]))
		done = true
	if s.has("aim_ang"):
		var a := deg_to_rad(float(s["aim_ang"]))
		aim = h.shoulder_global() + Vector2(cos(a) * float(s.get("side", 1.0)), -sin(a)) * 600.0
		_aim_set = true
	if s.has("wait") or s.has("snap") or s.has("legacy") or s.has("weapon") or s.has("soul"):
		pass
	elif s.has("show"):
		# vitrina: animaciones de habilidades que aun no tienen mecanica
		move = 0.0
		if t <= delta * 1.5:
			h.show_anim(s["show"], float(s.get("secs", 0.6)))
		done = t >= float(s.get("secs", 0.6))
	elif s.has("aim"):
		aim = s["aim"]
		_aim_set = true
		done = true
	elif s.has("jump"):
		if t <= delta * 1.5:
			_press_jump()
		jump_held = t < float(s["jump"])
		done = t >= float(s["jump"])
	elif s.has("floor"):
		done = h.is_on_floor() and t > 0.05
		if t > 3.0:
			done = true
	elif s.has("go"):
		var dx: float = float(s["go"]) - h.position.x
		move = clampf(dx / 40.0, -1.0, 1.0)
		if s.has("jump_at") and not s.has("_jumped"):
			var ja: float = s["jump_at"]
			if (move > 0.0 and h.position.x >= ja) or (move < 0.0 and h.position.x <= ja):
				_press_jump()
				s["_jumped"] = true
				t = 0.0
		if s.has("_jumped") and t <= float(s.get("hold", 0.4)):
			jump_held = true
		done = absf(dx) < 10.0 and (h.is_on_floor() or s.has("_jumped"))
		if done:
			move = 0.0
	elif s.has("fire"):
		var tgt := _target(s)
		aim = tgt
		_aim_set = true
		move = 0.0 if not s.get("air", false) else move
		if t > 0.12:
			_fire = s["fire"]
		if t > 0.12 + 0.62 * float(s["n"]) - 0.5:
			done = true
	if done:
		if log_steps:
			print("piloto: paso %d %s hecho en f%d, halbert %s" % [i, str(s.keys()), main.frame, h.position.round()])
		if s.has("fire"):
			_aim_set = false
		i += 1
		t = 0.0
