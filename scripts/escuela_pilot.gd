extends LevelPilot
## Piloto de la escuela (-- --demo-nivel en scenes/escuela.tscn): sigue la ruta de RUTA (json de pasos, generado con
## el plano del nivel), rompe los muros falsos, recoge sus objetos, supera la emboscada y llega a la arena. Con
## SHOT_DIR saca capturas. Cura a Halbert al 40 %: comprueba el recorrido, no la dificultad (cuenta esas curas).

var _medida: Array = []
var _heals := 0
var _low := {}
var _leg := 0                 # paso y sitio donde empieza el tramo, para repetirlo si se desvia
var _leg_at := Vector2.ZERO
var _tries := 0
var _drops := 0
var _pelea := 0.0             # s peleando en el paso actual
## null: los altares y las puertas se usan al pasar (recorridos antiguos); el paso {"interact": false/true} lo fija
var interact = null


func _init(m: Node) -> void:
	super(m)
	if OS.get_cmdline_user_args().has("--nivel-mapa"):
		return
	if OS.get_cmdline_user_args().has("--devium-check"):
		_traslada()
		return
	var f := OS.get_environment("RUTA")
	steps = JSON.parse_string(FileAccess.get_file_as_string(f)) if f != "" else [{"wait": 1.0}]
	_a_mundo()
	log_steps = OS.get_environment("LOG_PASOS") != ""


func _a_mundo() -> void:
	## los pasos con "sala" (su id) llevan casillas contadas desde la esquina de esa sala: se pasan a las del mundo
	## con el sitio que tenga la sala en scenes/nivel_escuela.tscn (tools/pilotos/ruta_por_salas.py)
	var esquinas := {}
	for k in main.level.data["salas"]:
		var r: Array = main.level.data["salas"][k]
		esquinas[String(k).get_slice(" ", 0)] = Vector2(r[0], r[1])
	for s in steps:
		if not s.has("sala"):
			continue
		var o: Vector2 = esquinas[s["sala"]]
		for k in ["go", "jump_at"]:
			if s.has(k):
				s[k] = float(s[k]) + o.x
		if s.has("y"):
			s["y"] = float(s["y"]) + o.y
		for k in ["at", "p", "dardo", "foto"]:
			if s.has(k):
				s[k] = [float(s[k][0]) + o.x, float(s[k][1]) + o.y]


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


var _horno := 0               # 0 nada, 1 horneando, 2 hecho


func _hornea(con_velas: bool) -> void:
	## cada sala tal como se ve en el juego (fondos, muros, plataformas, muebles), sin personajes, sin llamas ni luces
	## y a pleno brillo, a 1 pixel de juego por pixel, con una vista aparte que comparte el mundo y una camara en el
	## centro de la sala. Sin velas (la referencia del editor) o con sus solidos (con_velas: comprobar al pixel)
	var tree := main.get_tree()
	var carpeta := "res://tools/velas_ref/" + ("con_velas/" if con_velas else "")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(carpeta))
	var antes: Array = []        # [nodo, propiedad, valor] para dejarlo como estaba
	var pon := func(n: Object, prop: String, v: Variant) -> void:
		antes.append([n, prop, n.get(prop)])
		n.set(prop, v)
	pon.call(main.halbert, "visible", false)
	for e in main.enemies:
		if is_instance_valid(e):
			pon.call(e, "visible", false)
	if main.dialogo:
		pon.call(main.dialogo, "visible", false)
	for n in tree.get_nodes_in_group("llamas"):
		pon.call(n, "visible", false)
	if not con_velas:
		for n in tree.get_nodes_in_group("velas_juego"):
			pon.call(n, "visible", false)
	for n in main.world.find_children("*", "Light2D", true, false):
		pon.call(n, "enabled", false)
	for n in main.world.find_children("*", "CanvasModulate", true, false):
		pon.call(n, "color", Color.WHITE)
	for n in main.world.find_children("*", "Sprite2D", true, false):
		if n.light_mask == 0 and n.z_index > 0:          # columnas de primer plano (escuela_fondos): fuera de la vista
			pon.call(n, "visibility_layer", 1 << 19)
	var ind := {"firma": preload("res://scripts/velas_escuela.gd").firma(), "horneado": int(Time.get_unix_time_from_system()),
			"nivel_px": [main.room.cols * 16, main.room.rows * 16], "salas": {}}
	for n in main.level.rooms:
		var r: Rect2i = main.level.rooms[n]
		var centro := (Vector2(r.position) + Vector2(r.size) * 0.5) * T
		main.halbert.position = centro
		main.halbert.velocity = Vector2.ZERO
		await tree.create_timer(0.25).timeout
		for c in main.enemies:                    # novicios y enemigos que aparezcan al entrar en la sala
			if is_instance_valid(c) and c.visible:
				pon.call(c, "visible", false)
		var vp := SubViewport.new()
		vp.size = r.size * 16
		vp.world_2d = main.view.world_2d
		vp.snap_2d_transforms_to_pixel = true
		vp.snap_2d_vertices_to_pixel = true
		vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
		vp.canvas_cull_mask = 1
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		var cam := Camera2D.new()
		cam.zoom = Vector2(0.25, 0.25)
		cam.position = centro
		vp.add_child(cam)
		main.add_child(vp)
		cam.make_current()
		for k in 3:
			await RenderingServer.frame_post_draw
		var img := vp.get_texture().get_image()
		var archivo := String(n).split(" ")[0] + ".png"
		if con_velas:           # para comprobar al pixel: con los solidos de las velas y sin ellas, sin aclarar
			img.save_png(ProjectSettings.globalize_path(carpeta + archivo))
			for v in tree.get_nodes_in_group("velas_juego"):
				v.visible = false
			for k in 3:
				await RenderingServer.frame_post_draw
			DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(carpeta + "sin/"))
			vp.get_texture().get_image().save_png(ProjectSettings.globalize_path(carpeta + "sin/" + archivo))
			for v in tree.get_nodes_in_group("velas_juego"):
				v.visible = true
		else:
			img.adjust_bcs(1.45, 1.0, 1.0)        # mas claro que en el juego: que se lea sobre que cae cada vela
			img.save_png(ProjectSettings.globalize_path(carpeta + archivo))
		vp.queue_free()
		ind["salas"][n] = {"archivo": archivo, "rect_px": [r.position.x * 16, r.position.y * 16, r.size.x * 16, r.size.y * 16]}
	var f := FileAccess.open(ProjectSettings.globalize_path(carpeta + "indice.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(ind, " "))
	f.close()
	for a in antes:
		if is_instance_valid(a[0]):
			a[0].set(a[1], a[2])
	_log("referencia de velas horneada: %d salas en %s" % [ind["salas"].size(), carpeta])
	_horno = 2


func _enemy_in_sight() -> Enemy:
	## si tras 6 s no lo ha tumbado (a cubierto tras una repisa o un muro), sigue la ruta
	return super() if _pelea < 6.0 else null


var _en_escalera := false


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
		if s.has("escalera"):      # la escalera de caracol, entera: con la derecha se entra y se sigue hasta salir
			move = 1.0
			t += delta
			var h: Node2D = main.halbert
			if h.escalera != null:
				_en_escalera = true
			elif _en_escalera or t > 14.0:
				_log("escalera: %s en %.1f s, %s" % ["OK" if _en_escalera else "FALLO", t, str((h.position / T).snapped(Vector2(0.1, 0.1)))])
				_en_escalera = false
				move = 0.0
				i += 1
				t = 0.0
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
		if s.has("abre"):          # abre un muro falso sin romperlo a golpes (pruebas)
			if main.level.secrets.walls.has(s["abre"]):
				main.level.secrets.open_wall(main.level.secrets.walls[s["abre"]])
			i += 1
			return
		if s.has("hornear_velas"):  # referencia de scenes/velas_escuela.tscn (tools/velas_ref/): ver _hornea
			move = 0.0
			if _horno == 0:
				_horno = 1
				_hornea(bool(s.get("con_velas", false)))
			elif _horno == 2:
				_horno = 0
				i += 1
			return
		if s.has("luces"):         # luces 2D que alcanzan cada fondo de sala (Godot pinta como mucho 15-16 por elemento)
			var luces: Array = []
			for l in main.get_tree().root.find_children("*", "PointLight2D", true, false):
				if l.is_visible_in_tree() and l.texture:
					var rad: float = l.texture.get_width() * 0.5 * l.texture_scale * l.global_scale.x
					luces.append(Rect2(l.global_position - Vector2(rad, rad), Vector2(rad, rad) * 2.0))
			var peor := 0
			for it in main.room.fondos.find_children("*", "Sprite2D", true, false):
				if it.self_modulate.a == 0.0 or not it.visible:
					continue
				var r: Rect2 = it.get_global_transform() * (it.region_rect if it.region_enabled else Rect2(Vector2.ZERO, it.texture.get_size()))
				var n := luces.filter(func(x: Rect2): return x.intersects(r)).size()
				peor = maxi(peor, n)
				if n >= int(s["luces"]):
					_log("luces: %d alcanzan un trozo de fondo en %s %s %s" % [n, main.level.room_at(r.get_center()), str(r), it.texture.resource_path])
			_log("luces: como mucho %d sobre un trozo de fondo" % peor)
			_log("luces: %d en total" % luces.size())
			i += 1
			return
		if s.has("empuja"):       # anda hacia un lado N segundos y apunta donde se queda (puertas, muros)
			t += delta
			move = signf(float(s.get("dir", 1.0)))
			if t > float(s["empuja"]):
				move = 0.0
				_log("empuja: Halbert en %s" % str((main.halbert.position / T).snapped(Vector2(0.01, 0.01))))
				i += 1
				t = 0.0
			return
		if s.has("interact"):
			interact = s["interact"]
			i += 1
			return
		if s.has("abre_puerta"):  # abre esa puerta como si Halbert pulsara interactuar
			for p in main.level.puertas:
				if p.id == s["abre_puerta"]:
					p.abre()
			i += 1
			return
		if s.has("cruce"):         # luz de una zona fija del mundo mientras Halbert cruza: ver _cruce
			move = 0.0
			if _cruce(s, delta):
				i += 1
				t = 0.0
			return
		if s.has("medir"):         # fps y tiempo de fotograma durante N segundos (con --disable-vsync)
			if _medida.is_empty():
				_medida = [Time.get_ticks_usec(), Engine.get_process_frames(), 0.0]
			var dt := float(Time.get_ticks_usec() - int(_medida[0])) / 1e6
			if dt < float(s["medir"]):
				return
			var n := Engine.get_process_frames() - int(_medida[1])
			_log("medida %d fotogramas en %.2f s: %.1f fps, %.2f ms por fotograma" % [n, dt, n / dt, 1000.0 * dt / n])
			_medida = []
			i += 1
			return
		if s.has("mapa"):          # vuelca el mapa de esa zona [x0, y0, x1, y1] (fondos a medida)
			var r: Array = s["mapa"]
			for y in range(int(r[1]), int(r[3]) + 1):
				_log("mapa %d %s" % [y, main.room.map[y].substr(int(r[0]), int(r[2]) - int(r[0]) + 1)])
			for tp in main.room.torch_positions():
				if Rect2(Vector2(r[0], r[1]) * T, Vector2(r[2] - r[0], r[3] - r[1]) * T).has_point(tp):
					_log("antorcha %s" % str(tp / T))
			i += 1
			return
		if s.has("enemigo"):       # un enemigo de prueba: [x, y, tipo] (novice, guard, cat, acolyte)
			main.spawn_enemy(Vector2(float(s["enemigo"][0]) * T + T * 0.5, float(s["enemigo"][1]) * T), true,
					StringName(s["enemigo"][2]))
			i += 1
			return
		if s.has("guardia"):       # un guardia de prueba en esa casilla
			main.spawn_enemy(Vector2(float(s["guardia"][0]) * T + T * 0.5, float(s["guardia"][1]) * T), true, &"guard")
			i += 1
			return
		if s.has("enemigos_check"):
			if _enemigos_check(delta):
				i += 1
				t = 0.0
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


# ---------------------------------------------------------------- enemigos: gravedad y suelos que se abren
var _ec := {}


func _ec_log(e: Enemy, que: String) -> String:
	var room: Room = main.room
	return "%s %s en %s: %s%s" % [que, e.role, str((e.get_meta("spawn", e.position) / T).snapped(Vector2(0.1, 0.1))),
			"cae %.1f casillas hasta %s" % [e.cayo / T, str((e.position / T).snapped(Vector2(0.1, 0.1)))] if e.cayo > 1.0 else "de pie",
			", DENTRO DE PIEDRA" if room.solid_at(e.position + Vector2(0, -20.0)) else ""]


func _enemigos_check(delta: float) -> bool:
	## 1) los enemigos del nivel tras aparecer; 2) los de cada oleada, aparecidos de prueba; 3) un guardia encima de
	## cada muro falso que sea suelo, al abrirlo. Todo al registro del piloto
	var lv = main.level
	t += delta
	if not _ec.has("fase"):
		_ec["fase"] = 0
		for e in main.enemies:
			if is_instance_valid(e) and not (e.data is BossData):
				_log(_ec_log(e, "aparicion"))
				var ai = e.get_node_or_null("IA")
				for m in lv.data.get("muros_falsos", []):
					var r: Array = m["muro"]
					if ai and absf(e.position.y - float(r[1]) * T) < 2.0 and ai.lo < float(r[2]) * T and ai.hi > float(r[0]) * T:
						_log("  su patrulla (%.1f-%.1f) pasa por encima del muro falso %s" % [ai.lo / T, ai.hi / T, m["id"]])
		var prueba := []
		for k in [["oleadas", &"novice"], ["oleadas_guardias", &"guard"], ["oleadas_gatos", &"cat"], ["oleadas_acolitos", &"acolyte"]]:
			for w in lv.data.get(k[0], []):
				for q in w:
					prueba.append(main.spawn_enemy(lv.feet(q), false, k[1]))
		_ec["prueba"] = prueba
		t = 0.0
		return false
	if _ec["fase"] == 0 and t > 1.0:
		for e in _ec["prueba"]:
			if is_instance_valid(e):
				_log(_ec_log(e, "oleada"))
				main.enemies.erase(e)
				e.queue_free()
		_ec["fase"] = 1
		_ec["muros"] = []
		for m in lv.data.get("muros_falsos", []):
			var r: Array = m["muro"]
			# suelo: el muro falso tiene una sala justo encima (sus pies apoyarian en su cara de arriba)
			var top := Vector2((float(r[0]) + float(r[2])) * 0.5 * T, float(r[1]) * T)
			if main.room.solid_at(top + Vector2(0, 4.0)) and not main.room.solid_at(top + Vector2(0, -20.0)):
				var g: Enemy = main.spawn_enemy(top, true, &"guard")
				_ec["muros"].append([m, g])
		t = 0.0
		return false
	if _ec["fase"] == 1 and t > 0.6:
		for mg in _ec["muros"]:
			if lv.secrets.walls.has(mg[0]["id"]):
				lv.secrets.open_wall(lv.secrets.walls[mg[0]["id"]])
		_ec["fase"] = 2
		t = 0.0
		return false
	if _ec["fase"] == 2 and t > 2.0:
		for mg in _ec["muros"]:
			var g: Enemy = mg[1]
			_log("muro falso %s (%s): %s" % [mg[0]["id"], mg[0]["nombre"], _ec_log(g, "guardia encima") if is_instance_valid(g) else "guardia fuera del mundo"])
		if _ec["muros"].is_empty():
			_log("ningun muro falso es suelo")
		return true
	return false


# ---------------------------------------------------------------- luz al cruzar de sala
var _cr := {}


func _cruce(s: Dictionary, delta: float) -> bool:
	## {"cruce": [x0, y0, x1, y1], "zona": [x, y, w, h], "seg": 4, "nombre": "..."} (casillas): Halbert va de un punto
	## a otro en seg segundos y en cada fotograma se mide el brillo medio de la zona del mundo en la imagen del
	## juego. La iluminacion es del mundo: salvo el parpadeo de las velas, no debe cambiar por el cruce
	var c: Array = s["cruce"]
	var a := Vector2(float(c[0]) * T + T * 0.5, float(c[1]) * T)
	var b := Vector2(float(c[2]) * T + T * 0.5, float(c[3]) * T)
	if _cr.is_empty():
		_cr = {"t": -0.6, "v": [], "sala": []}
	_cr["t"] += delta
	var k := clampf(float(_cr["t"]) / float(s.get("seg", 4.0)), 0.0, 1.0)
	main.halbert.position = a.lerp(b, k)
	main.halbert.velocity = Vector2.ZERO
	if float(_cr["t"]) >= 0.0:
		var img: Image = main.view.get_texture().get_image()
		_cr["f"] = int(_cr.get("f", 0)) + 1
		if s.has("fotos") and int(_cr["f"]) % 3 == 0:     # fotogramas para un GIF del cruce
			img.save_png("%s/%s_%04d.png" % [s["fotos"], s.get("nombre", "cruce"), int(_cr["f"])])
		var z: Array = s["zona"]
		var ct: Transform2D = main.view.get_canvas_transform()
		var p0: Vector2 = ct * (Vector2(z[0], z[1]) * T)
		var p1: Vector2 = ct * (Vector2(float(z[0]) + float(z[2]), float(z[1]) + float(z[3])) * T)
		var r := Rect2i(Vector2i(p0.round()), Vector2i((p1 - p0).round()))
		if not Rect2i(Vector2i.ZERO, img.get_size()).encloses(r):
			return float(_cr["t"]) >= float(s.get("seg", 4.0)) + 0.5 and _cruce_fin(s)   # zona fuera de la imagen: no cuenta
		var suma := 0.0
		var n := 0
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var col := img.get_pixel(x, y)
				suma += 0.299 * col.r + 0.587 * col.g + 0.114 * col.b
				n += 1
		_cr["v"].append(255.0 * suma / maxi(n, 1))
		_cr["sala"].append(main.level.room_at(main.halbert.position))
	if k < 1.0 or float(_cr["t"]) < float(s.get("seg", 4.0)) + 0.5:
		return false
	return _cruce_fin(s)


func _cruce_fin(s: Dictionary) -> bool:
	var v: Array = _cr["v"]
	if v.is_empty():
		_log("cruce %s: la zona no se ve" % s.get("nombre", ""))
		_cr = {}
		return true
	var salas: Array = _cr["sala"]
	var cambio := salas.find(salas[-1])
	var antes: Array = v.slice(0, maxi(cambio, 1))
	var despues: Array = v.slice(cambio)
	var media := func(arr: Array) -> float: return arr.reduce(func(x, y): return x + y, 0.0) / maxf(arr.size(), 1.0)
	_log("cruce %s: %s -> %s, brillo de la zona min %.1f max %.1f (variacion %.1f), media antes %.1f despues %.1f, %d fotogramas" % [
		s.get("nombre", ""), salas[0], salas[-1], v.min(), v.max(), v.max() - v.min(), media.call(antes), media.call(despues), v.size()])
	if s.has("volcar"):
		_log("cruce %s valores %s" % [s.get("nombre", ""), str(v.map(func(x): return snappedf(x, 0.1)))])
	_cr = {}
	return true
