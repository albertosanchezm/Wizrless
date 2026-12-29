class_name Level
extends Node2D
## Nivel lateral montado desde datos (data/levels/*.json): salas, pasos, alcoba secreta, solidos y repisas forman
## el mapa de texto de Room; encima, decorado, novicios, oleadas con puertas de combate, curacion de un uso, altar
## (cura y fija la reaparicion), puerta sellada y la arena del jefe con el combate con Devium (DeviumFight).
## Coordenadas del json en tiles de 16 px de juego (64 unidades de mundo); un punto [x, y] es el tile x y el suelo
## y (los pies quedan en y * 64).
## El nivel del juego es escuela_fase1.json (scenes/escuela.tscn, la escena principal): varios altares y curaciones,
## "emboscada", muros falsos y zonas secretas (scripts/level_secrets.gd).

signal boss_fight_started
signal level_finished(choice: String)
signal arena_entered

const T := 64.0
const PROPS := "res://assets/props/castillo/"
const KIT := "res://assets/environment/claustro_px/"
const Secrets := preload("res://scripts/level_secrets.gd")
const Altars := preload("res://scripts/level_altars.gd")
const Objeto := preload("res://scripts/props/objeto.gd")
const PIEZAS := "res://assets/props/escuela/"
const DEVIUM := "res://assets/characters/devium/"

var main: Node
var data: Dictionary
var map: Array = []
var rooms := {}                    # nombre -> Rect2i en tiles
var gates := {}                    # x -> Gate
var checkpoint := Vector2.ZERO
var waves_state := 0               # 0 sin empezar, 1 en curso, 3 hecho
var wave := 0                      # oleada en curso, desde 0
var wave_enemies: Array = []
var boss_fight_active := false
var arena_closed := false
var fight: DeviumFight
var finished := false
var secrets: Node2D
var altar_set: Node2D               # altares normales y del padre, y la partida guardada (scripts/level_altars.gd)
var _heals: Array = []             # curaciones de un uso que quedan: [Sprite2D, y de reposo]
var _kit: Dictionary
var _candles: Array = []
var _flames: Array = []    # muebles con llama animada (tiras de 4 fotogramas)
var _halos: Array = []     # halos de esas llamas
var _halo: GradientTexture2D
## tono del mobiliario en el nivel (modulacion): algo mas oscuro que los personajes para que se lea como fondo.
## Las llamas van en su propia capa, sin oscurecer
const MUEBLES_TONO := Color(0.7, 0.66, 0.7)
## halo y luz por tipo de llama: [escala del halo, opacidad, radio de la luz, energia]. Las velas, suaves
const FLAME_LIGHT := {"vela": [1.6, 0.45, 440.0, 0.3], "cirio": [2.4, 0.6, 440.0, 0.4],
		"brasero": [6.0, 1.0, 380.0, 0.4]}
var _t := 0.0
var _room_name := ""


static func load_data(path: String) -> Dictionary:
	## la escuela sale de sus escenas (scenes/nivel_escuela.tscn, NivelEscena); el json esta archivado en
	## data/archivo/ y solo se lee con Ajustes.nivel_escenas = false o NIVEL=json
	if path == NivelEscena.JSON_ANTIGUO or path == NivelEscena.JSON_ARCHIVADO:
		if NivelEscena.activo():
			return NivelEscena.cargar()
		path = NivelEscena.JSON_ARCHIVADO     # el de data/levels/ es el volcado de las escenas para los generadores
	return JSON.parse_string(FileAccess.get_file_as_string(path))


static func build_map(d: Dictionary) -> Array:
	var w := int(d["tamano"][0])
	var h := int(d["tamano"][1])
	var g := []
	for y in h:
		g.append("#".repeat(w))
	var put := func(x0: int, y0: int, x1: int, y1: int, c: String) -> void:
		for y in range(maxi(y0, 0), mini(y1, h)):
			var r: String = g[y]
			g[y] = r.substr(0, x0) + c.repeat(x1 - x0) + r.substr(x1)
	for r in d["salas"].values():
		put.call(r[0], r[1], r[2], r[3], ".")
	for r in d["pasos"]:
		put.call(r[0], r[1], r[2], r[3], ".")
	if d.has("secreto"):
		var s: Array = d["secreto"]
		put.call(s[0], s[1], s[2], s[3], ".")
	Secrets.carve_map(d, put)
	if d.has("cielo_abierto"):
		var c: Array = d["cielo_abierto"]
		put.call(c[0], c[1], c[2], c[3], ".")
	for r in d.get("solidos", []):
		put.call(r[0], r[1], r[2], r[3], "#")
	for r in d.get("repisas", []):
		put.call(r[0], r[1], r[2], r[1] + 1, "=")
	# interior y borde de cada sala, tal como esta pintado en su escena (Muros y Plataformas)
	if d.has("_celdas"):
		NivelEscena.pon_celdas(g, d["_celdas"])
	# pilon de la fuente: solido con la antigua y F1-F3; las rococo (R1-R3) son solo decorado y el patio queda llano
	if d.has("solido_fuente") and not fountain_ornamental():
		var f: Array = d["solido_fuente"]
		put.call(f[0], f[1], f[2], f[3], "#")
	# repisas del patio: de madera solo sin variante de piedra (las de piedra las monta _build_patio_platforms)
	if d.has("repisas_patio") and Ajustes.patio_plataformas == "":
		for r in d["repisas_patio"]:
			put.call(r[0], r[1], r[2], r[1] + 1, "=")
	return g


static func fountain_ornamental() -> bool:
	return Ajustes.fuente_variante.begins_with("R")


static func fountain_rim_px() -> float:
	## alto (px de juego) del borde de la pila rococo sobre el suelo: ahi se sienta Devium en la intro
	var meta: Variant = JSON.parse_string(FileAccess.get_file_as_string(KIT + "fuente_%s.json" % Ajustes.fuente_variante))
	return float(meta["borde"]) if meta is Dictionary else 28.0


static func feet(p: Array) -> Vector2:
	return Vector2(float(p[0]) * T + T * 0.5, float(p[1]) * T)


func setup(m: Node, d: Dictionary) -> void:
	main = m
	data = d
	map = build_map(d)
	for n in d["salas"]:
		var r: Array = d["salas"][n]
		rooms[n] = Rect2i(r[0], r[1], r[2] - r[0], r[3] - r[1])
	Secrets.add_rooms(d, rooms)
	checkpoint = feet(d["inicio"])
	if debug_start():
		# depuracion del combate con Devium: inicio ante la arena, sin la emboscada y sin los enemigos de al lado
		checkpoint = feet(d["inicio_en_arena"])
		waves_state = 3
		for k in ["novicios", "gatos", "acolitos", "guardias"]:
			d[k] = d.get(k, []).filter(func(p): return float(p[0]) < float(arena_gate()) - 40.0)
	altar_set = Altars.new()
	altar_set.setup(self)              # con partida guardada, cambia el inicio
	if Repaso.activo():
		main.add_child.call_deferred(Repaso.new(self))    # repaso de las salas (Ajustes.repaso)


func debug_start() -> bool:
	## inicio junto a la arena (Ajustes.inicio_en_arena o "-- --arena"), en el punto "inicio_en_arena" del json. Los recorridos del
	## piloto (--demo-nivel) empiezan siempre en la celda, con todos los enemigos
	var args := OS.get_cmdline_user_args()
	return (Ajustes.inicio_en_arena or args.has("--arena")) and data.has("inicio_en_arena") \
			and not args.has("--demo-nivel")


func arena_gate() -> int:
	return int(data.get("puerta_arena", 238))


## emboscada: zona que la dispara [x0, y0, x1, y1] y puertas que se cierran; sin "emboscada" en los datos, el
## refectorio de Descenso a la Fuente
func ambush() -> Dictionary:
	return data.get("emboscada", {"zona": [data.get("disparo_refectorio", 143), 24, 200, 42], "puertas": [140, 200]})


func altars() -> Array:
	return data["altares"] if data.has("altares") else [data["altar"]]


func configure_room(room: Room) -> void:
	room.repeat_bg = true
	var sky: Rect2i = rooms[data["cielo"]]
	if data.has("cielo_abierto"):
		var c: Array = data["cielo_abierto"]
		sky = sky.merge(Rect2i(c[0], c[1], c[2] - c[0], c[3] - c[1]))
	room.no_props = [sky.grow(1)]
	if data.has("fondos"):
		room.fondos_dir = "res://assets/environment/%s/" % data["fondos"]
		room.salas = rooms
		room.velas = data.get("_velas", [])
		room.exterior = sky
		room.materiales = Room.Fondos.materiales(room.fondos_dir, rooms)
		room.plataformas = Room.plataformas_de(room.fondos_dir, rooms)
	if data.has("secreto"):
		room.no_props.append(_rect_i(data["secreto"]))


func _rect_i(r: Array) -> Rect2i:
	return Rect2i(r[0], r[1], r[2] - r[0], r[3] - r[1])


func _ready() -> void:
	_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT + "side_kit.json"))["level"]
	main.MAGIC = main.MAGIC.duplicate()   # los fragmentos de magia suben el maximo solo en esta partida
	secrets = Secrets.new()
	secrets.setup(self)
	_build_sky()
	_build_decor()
	_build_muebles()
	_build_piezas()
	if data.has("fondos"):
		_build_puertas()            # antes que los marcos: cada puerta pone su dintel y las jambas llegan hasta el
		var marcos := EscuelaMarcos.new()
		add_child(marcos)
		marcos.build(self)
	else:
		_build_puertas()
	_build_patio_platforms()
	for g in data["puertas_combate"]:
		var gate := Gate.new()
		gate.setup(self, int(g[0]), int(g[1]), int(g[2]))
		add_child(gate)
		gates[int(g[0])] = gate
	gates[238] = gates[arena_gate()]   # el combate con Devium la pide por su numero en Descenso a la Fuente
	_close_initial()
	add_child(secrets)
	_build_heal()
	_build_frost_hint()
	fight = DeviumFight.new()
	fight.setup(self)
	add_child(fight)
	for p in data["novicios"]:
		_enemigo(p, &"novice")
	for p in data.get("guardias", []):
		_enemigo(p, &"guard")
	for p in data.get("gatos", []):
		_enemigo(p, &"cat")
	for p in data.get("acolitos", []):
		_enemigo(p, &"acolyte")
	add_child(altar_set)


# ---------------------------------------------------------------- decorado
func _sprite(piece: String, foot: Vector2, z := -8) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(KIT + String(_kit[piece]["file"]))
	s.centered = false
	var fr := int(_kit[piece].get("frames", 1))
	s.hframes = fr
	var w := s.texture.get_width() / fr
	s.position = foot - Vector2(w * 0.5, s.texture.get_height())
	s.z_index = z
	add_child(s)
	return s


func _build_decor() -> void:
	for it in data["decorado"]:
		var piece: String = it[0]
		if piece == "altar":
			continue                   # los monta altar_set
		var foot := Vector2(float(it[1]) * T + T * 0.5, float(it[2]) * T)
		var z := -8
		if piece == "table_legs":
			# caballetes bajo los tableros del refectorio: llegan del suelo a la repisa
			z = -1
		elif piece == "fountain":
			z = 0
			foot.x = float(it[1]) * T
			if fountain_ornamental():
				_fountain_rococo(foot)
				continue
			if Ajustes.fuente_variante != "":
				_fountain_new(foot)
				continue
		elif piece == "broken_stair":
			z = -9
		if piece == "candles" and Llama.activas():
			_cirios_altar(foot)
			continue
		var s := _sprite(piece, foot, z)
		if piece == "candles":
			_candles.append(s)
			var l := Vfx.point_light(Color(1.0, 0.7, 0.4), 260.0, 0.6)
			l.position = foot + Vector2(0, -40)
			add_child(l)
		elif piece == "sealed_door":
			var l := Vfx.point_light(Color(0.35, 0.65, 1.0), 300.0, 0.4)   # luz azul tenue del sello
			l.position = foot + Vector2(0, -90)
			add_child(l)
			var g := Vfx.glow_sprite(Color(0.4, 0.75, 1.0, 0.22), 110.0)
			g.position = foot + Vector2(0, -84)
			g.z_index = -7
			add_child(g)
			g.set_meta("pulse", true)
			_candles.append(g)
		elif piece == "fountain":
			var l := Vfx.point_light(Color(0.55, 0.8, 1.0), 520.0, 0.45)
			l.position = foot + Vector2(0, -160)
			add_child(l)


func _fountain_rococo(foot: Vector2) -> void:
	## fuente rococo (tools/artgen/pixel/fuente_rococo.py): toda decorado, sin colision, detras de personajes y
	## proyectiles (z -8) y ya apagada en el png; el agua se anima en bucle (tira de fotogramas). Sin la luz azul
	## de la fuente helada (daba el tono rosado a la piedra)
	var v := Ajustes.fuente_variante
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KIT + "fuente_%s.json" % v))
	var s := Sprite2D.new()
	s.texture = load(KIT + "fuente_%s.png" % v)
	s.hframes = int(meta["frames"])
	s.centered = false
	var w := s.texture.get_width() / s.hframes
	s.position = foot - Vector2(w * 0.5, s.texture.get_height())
	s.z_index = -8
	add_child(s)
	var t := Timer.new()
	t.wait_time = 1.0 / float(meta.get("fps", 6))
	t.autostart = true
	add_child(t)
	t.timeout.connect(func(): s.frame = (s.frame + 1) % s.hframes)


func _fountain_new(foot: Vector2) -> void:
	## fuente nueva (tools/artgen/pixel/fuente.py, variante Ajustes.fuente_variante): el pilon cubre el mismo
	## bloque solido que la antigua (z 0); lo de encima es decorado apagado, sin colision y detras (z -8)
	var v := Ajustes.fuente_variante
	var pilon := Sprite2D.new()
	pilon.texture = load(KIT + "fuente_%s_pilon.png" % v)
	pilon.centered = false
	pilon.position = foot - Vector2(pilon.texture.get_width() * 0.5, pilon.texture.get_height())
	pilon.z_index = 0
	add_child(pilon)
	var alto := Sprite2D.new()
	alto.texture = load(KIT + "fuente_%s_alto.png" % v)
	alto.centered = false
	alto.position = pilon.position - Vector2(0, alto.texture.get_height())
	alto.z_index = -8
	add_child(alto)
	var l := Vfx.point_light(Color(0.55, 0.8, 1.0), 520.0, 0.45)
	l.position = foot + Vector2(0, -160)
	add_child(l)
	# destellos ocasionales en el hielo: puntos claros de las dos capas
	var pts: Array = []
	for spr in [pilon, alto]:
		var img: Image = spr.texture.get_image()
		for y in range(0, img.get_height(), 4):
			for x in range(0, img.get_width(), 4):
				var c := img.get_pixel(x, y)
				if c.a > 0.9 and c.b > 0.85 and c.g > 0.8:
					pts.append(spr.position + Vector2(x, y))
	if pts.is_empty():
		return
	var t := Timer.new()
	t.wait_time = 0.7
	t.autostart = true
	add_child(t)
	t.timeout.connect(func():
		t.wait_time = randf_range(0.6, 1.8)
		var g := Vfx.glow_sprite(Color(0.85, 0.97, 1.0, 0.0), 26.0)
		g.position = pts[randi() % pts.size()]
		g.z_index = -7
		add_child(g)
		var tw := g.create_tween()
		tw.tween_property(g, "modulate:a", 0.75, 0.15)
		tw.tween_property(g, "modulate:a", 0.0, 0.45)
		tw.tween_callback(g.queue_free))


func _build_muebles() -> void:
	## mobiliario del castillo (tools/artgen/pixel/muebles.py, lamina 1A-5C): "muebles": [[id, x, y, {flip}], ...]
	## con los pies en el suelo del tile y, centrado en x. Decorado: sin colision y detras de los personajes.
	if not data.has("muebles"):
		return
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PROPS + "muebles_kit.json"))["piezas"]
	for it in data["muebles"]:
		var k: Dictionary = kit[String(it[0])]
		var foot := Vector2(float(it[1]) * T + T * 0.5, float(it[2]) * T)
		var opts: Dictionary = it[3] if it.size() > 3 else {}
		var s := Sprite2D.new()
		var solido := Llama.activas() and k.has("luces") and ResourceLoader.exists(PROPS + String(it[0]) + "_solido.png")
		var dibujo := String(it[0]) + "_solido.png" if solido else String(k["file"])
		var p1 := sala_p1(foot) and ResourceLoader.exists(PROPS + dibujo.trim_suffix(".png") + "_p1.png")
		if p1:
			dibujo = dibujo.trim_suffix(".png") + "_p1.png"
		s.texture = load(PROPS + dibujo)
		s.centered = false
		s.hframes = 1 if solido else int(k.get("frames", 1))
		var w := float(k["size"][0])
		s.position = foot - Vector2(w * 0.5, float(k["size"][1]))
		s.flip_h = bool(opts.get("flip", false))
		s.z_index = -8
		s.modulate = ORNAMENTO_TONO_P1 if p1 else MUEBLES_TONO
		if p1:
			s.modulate = ORNAMENTO_TONO_SALA.get(_sala_de(foot), {}).get(String(it[0]), s.modulate)
		add_child(s)
		if p1:
			_sombra(s, foot, not bool(k.get("colgante", false)))
		var hid: String = secrets.hidden_id(foot)
		if hid != "":
			secrets.hide_until_open(hid, s)
		if s.hframes > 1:
			_flames.append(s)
		if k.has("llama") and not solido:
			var fl := Sprite2D.new()
			fl.texture = load(PROPS + String(k["llama"]))
			fl.centered = false
			fl.hframes = s.hframes
			fl.position = s.position
			fl.flip_h = s.flip_h
			fl.z_index = -8
			add_child(fl)
			if hid != "":
				secrets.hide_until_open(hid, fl)
			_flames.append(fl)
		if bool(opts.get("repisa", false)) and k.has("tablero"):
			_table_ledge(foot, k["tablero"])
		# llamas: halo calido como el de las antorchas (mas suave en las velas) y una luz
		for l in k.get("luces", []):
			var kind := String(l[2])
			var at := foot + Vector2(float(l[0]) * (-1.0 if s.flip_h else 1.0), float(l[1]))
			var cfg: Array = FLAME_LIGHT[kind]
			if solido:
				if kind == "brasero":       # lenguas sobre las brasas: tres llamas en el ancho del cuenco
					for dx in [-40.0, -22.0, -8.0, 8.0, 22.0, 40.0]:
						var ll := _llama(at + Vector2(dx, MECHA[kind] + absf(dx) * 0.12),
								LLAMA_TAMANO[kind] * (1.0 - absf(dx) / 90.0), cfg[3] / 6.0, cfg[2], hid)
						ll.modulate = Color(1.0, 0.78, 0.55)     # fuego de brasas: mas anaranjado que una vela
				else:
					_llama(at + Vector2(0, MECHA[kind]), LLAMA_TAMANO[kind], cfg[3], cfg[2], hid)
				continue
			var h := Sprite2D.new()
			h.texture = _halo_tex()
			h.material = Vfx.additive()
			h.position = at
			h.z_index = -7
			h.set_meta("base", cfg[0])
			h.set_meta("alpha", cfg[1])
			add_child(h)
			_halos.append(h)
			var pl := Vfx.point_light(Color(1.0, 0.66, 0.4), cfg[2], cfg[3])
			pl.position = at
			suaviza_luz(pl)
			add_child(pl)


## llamas de particulas (scenes/fx/llama.tscn) en lugar de las pintadas: la mecha queda bajo el centro de la llama
## pintada (MECHA, unidades de mundo), tamano por tipo; se encienden por salas (_llamas_por_sala)
const LLAMA := preload("res://scenes/fx/llama.tscn")
const MECHA := {"vela": 8.0, "cirio": 12.0, "brasero": 18.0}
const LLAMA_TAMANO := {"vela": 0.8, "cirio": 1.3, "brasero": 1.6}
var _llamas: Array = []          # [Llama, sala]
var _llamas_t := 0.0


## ornamentos en las salas con fondo P1 (Ajustes.ornamentos_p1; ORNAMENTOS=antes los deja como estaban): su version
## _p1 (tools/artgen/pixel/ornamentos_p1.py, roble pardo), un tono de plano intermedio y sombra de contacto
const ORNAMENTO_TONO_P1 := Color(0.84, 0.8, 0.8)
## retoque de tono por sala y pieza: las mesas nobles del gran salon, de madera oscura, por encima de su pared en gris
const ORNAMENTO_TONO_SALA := {"G3-G4 Gran salón": {"2B": Color(1.08, 1.02, 1.0)}}
var _salas_p1: Dictionary = {}


func sala_p1(p: Vector2) -> bool:
	if not Ajustes.ornamentos_p1 or OS.get_environment("ORNAMENTOS") == "antes" or not data.has("fondos"):
		return false
	if _salas_p1.is_empty():
		var dir := "res://assets/environment/%s/" % data["fondos"]
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "fondos.json"))
		for n in meta["salas"]:
			_salas_p1[n] = Room.Fondos._frontal(dir, n, String(meta["salas"][n]["archivo"])).ends_with("_p1")
	return _salas_p1.get(_sala_de(p), false)


func _sala_de(p: Vector2) -> String:
	var t := Vector2i(int(floor(p.x / T)), int(floor((p.y - 8.0) / T)))
	for n in rooms:
		if rooms[n].has_point(t):
			return n
	return ""


func _sombra(s: Sprite2D, foot: Vector2, en_suelo := true) -> void:
	## sombra de contacto: la silueta oscura un pixel a la derecha y arriba (sobre la pared) y una mancha en el pie
	var sh := Sprite2D.new()
	sh.texture = s.texture
	sh.centered = false
	sh.hframes = s.hframes
	sh.flip_h = s.flip_h
	sh.position = s.position + Vector2(4, -4)
	sh.modulate = Color(0, 0, 0, 0.32)
	sh.z_index = s.z_index - 1
	add_child(sh)
	if not en_suelo:
		return
	var w := s.texture.get_width() / float(s.hframes)
	var pie := Sprite2D.new()
	pie.texture = _halo_tex()
	pie.modulate = Color(0, 0, 0, 0.9)
	pie.scale = Vector2(w * 1.05 / 64.0, 0.35)
	pie.position = foot + Vector2(0, -3)
	pie.z_index = s.z_index - 1
	add_child(pie)


func _llama(at: Vector2, tamano: float, energia: float, radio: float, oculta := "") -> Llama:
	var l: Llama = LLAMA.instantiate()
	l.position = at
	l.tamano = tamano
	l.luz_energia = energia
	l.luz_radio = radio
	l.add_to_group("llamas")
	add_child(l)
	var luz: PointLight2D = l.get_node("Luz")
	suaviza_luz(luz)
	l.luz_energia = luz.energy
	if oculta != "":
		secrets.hide_until_open(oculta, l)
	return l


func _cirios_altar(foot: Vector2) -> void:
	## tres cirios en su bandeja (tools/artgen/pixel/velas.py, sin llama pintada) y una llama en cada mecha
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Room.VELAS + "velas_kit.json"))["piezas"]
	var k: Dictionary = kit["altar"]
	var s := Sprite2D.new()
	s.texture = load(Room.VELAS + String(k["file"]))
	s.centered = false
	s.position = foot - Vector2(s.texture.get_width() * 0.5, s.texture.get_height())
	s.z_index = -8
	s.modulate = MUEBLES_TONO
	add_child(s)
	for m in k["mechas"]:
		_llama(foot + Vector2(float(m[0]), float(m[1])), 0.75, 0.6 / 3.0, 260.0)


func _llamas_por_sala(delta: float) -> void:
	## la luz es del mundo, no de la sala de Halbert: una llama arde igual se mire desde donde se mire. Por
	## rendimiento solo emiten las que estan cerca de lo que ve la camara, con un margen de su alcance mas media
	## pantalla: se encienden (preprocesadas, ya ardiendo) mucho antes de entrar en la imagen y nunca a la vista
	if _llamas.is_empty():
		for n in get_tree().get_nodes_in_group("llamas"):
			_llamas.append([n, room_at(n.global_position)])
		for e in _llamas:
			if e[0].get_parent() == main.room:
				var luz: PointLight2D = e[0].get_node("Luz")
				suaviza_luz(luz)
				e[0].luz_energia = luz.energy
	_llamas_t -= delta
	if _llamas_t > 0.0:
		return
	_llamas_t = 0.1
	if OS.get_environment("LUZ") == "antes":     # comparar: como antes, solo la sala de Halbert y las que la tocan
		var cur := room_at(main.halbert.position)
		var rc: Rect2i = rooms.get(cur, Rect2i())
		for e in _llamas:
			var rs: Rect2i = rooms.get(e[1], Rect2i())
			e[0].activa(e[1] == cur or rs.grow(2).intersects(rc))
		return
	var vista: Rect2 = main.view.get_canvas_transform().affine_inverse() * Rect2(Vector2.ZERO, Vector2(main.view.size))
	var cerca := vista.grow_individual(vista.size.x * 0.5, vista.size.y * 0.5, vista.size.x * 0.5, vista.size.y * 0.5)
	for e in _llamas:
		var l: Llama = e[0]
		var alcance := 2.0 * l.luz_radio + 64.0
		e[0].activa(cerca.grow(alcance).has_point(l.global_position))


func _build_piezas() -> void:
	## piezas de la escuela (tools/artgen/pixel/escuela_piezas.py): "piezas": [[nombre, x, y], ...], decorado con
	## los pies en el suelo del tile y
	for it in data.get("piezas", []):
		if String(it[0]).begins_with("horno") and chimenea_variante() != "":
			_chimenea(it, it[0] == "horno")
			continue
		var s := Sprite2D.new()
		var foot := Vector2(float(it[1]) * T + T * 0.5, float(it[2]) * T)
		var dib := _pieza_dibujo(String(it[0]), int(it[1]), int(it[2]))
		var p1 := sala_p1(foot) and ResourceLoader.exists(PIEZAS + dib + "_p1.png")
		s.texture = load(PIEZAS + dib + ("_p1" if p1 else "") + ".png")
		s.centered = false
		var solid: bool = it[0] == "tonel" and main.room.solid_at(foot + Vector2(0, -T))   # apilados: son la escalera
		if it[0] == "tonel" and solid:
			foot.x -= T * 0.5
		s.position = foot - Vector2(s.texture.get_width() * 0.5, s.texture.get_height())
		s.z_index = 0 if solid else -8
		s.modulate = ORNAMENTO_TONO_P1 if p1 else MUEBLES_TONO
		add_child(s)
		if p1 and not solid:
			_sombra(s, foot)
		if it.size() > 3 and it[3] is Dictionary and it[3].has("oculta"):
			secrets.hide_until_open(String(it[3]["oculta"]), s)   # se ve al abrir su muro falso (el cenicero de F4)
		if it[0] == "horno":
			var l := Vfx.point_light(Color(1.0, 0.6, 0.35), 380.0, 0.6)
			l.position = foot + Vector2(0, -70)
			add_child(l)
		if it[0] == "boca_tunel":
			# luz calida que sale del tunel por la boca
			var lb := Vfx.point_light(Color(1.0, 0.68, 0.42), 520.0, 0.55)
			lb.position = foot + Vector2(-4.0 * T, -2.0 * T)
			add_child(lb)
		if it[0] == "farol":
			if Llama.activas():
				# la vela de dentro del farol con la llama de particulas (y su luz), como las velas de las salas
				_llama(foot + Vector2(0, -222), 0.55, 0.7, 520.0)
			else:
				var lf := Vfx.point_light(Color(1.0, 0.74, 0.45), 520.0, 0.7)
				lf.position = foot + Vector2(0, -230)
				add_child(lf)


func _pieza_dibujo(n: String, x: int, y: int) -> String:
	## el dibujo nuevo de la pieza (<n>_v2.png; donde se repite, tambien _v2_b y _v2_c, alternados por sitio)
	## salvo que este en Ajustes.piezas_antiguas; si no lo hay, el antiguo
	if n in Ajustes.piezas_antiguas or OS.get_environment("PIEZAS_ANTIGUAS") != "" \
			or not ResourceLoader.exists(PIEZAS + n + "_v2.png"):
		return n
	var vs: Array[String] = [n + "_v2"]
	for suf in ["_b", "_c"]:
		if ResourceLoader.exists(PIEZAS + n + "_v2" + suf + ".png"):
			vs.append(n + "_v2" + suf)
	return vs[posmod(x * 5 + y / 3, vs.size())]   # los apilados (cada 4 x 3 casillas) no repiten vecino


const CHIMENEA_TONO := Color(0.8, 0.78, 0.8)
const CHIMENEA_LUZ := 2            # capa de luz propia: las luces de la sala no tinen la chimenea


static func chimenea_variante() -> String:
	## Ajustes.chimenea; para comparar sin tocarlo, CHIMENEA=C1|C2|C3|- en el entorno ("-" = el horno antiguo)
	var e := OS.get_environment("CHIMENEA")
	return Ajustes.chimenea if e == "" else ("" if e == "-" else e)


func _chimenea(it: Array, lit: bool) -> void:
	## chimenea (Ajustes.chimenea) en el sitio de un horno: cuerpo apoyado en el suelo, tiro repetido hasta el techo,
	## fuego animado y una luz calida que parpadea. Decorado detras de los personajes: no dana ni choca
	var v := chimenea_variante()
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PIEZAS + "chimenea.json"))[v]
	var foot := Vector2(float(it[1]) * T + T * 0.5, float(it[2]) * T)
	var body := Sprite2D.new()
	body.texture = load(PIEZAS + "chimenea_%s%s.png" % [v, "" if lit else "_apagada"])
	body.centered = false
	var size := body.texture.get_size()
	var org := foot - Vector2(roundf(size.x * 0.5 / 4.0) * 4.0, size.y)
	body.position = org
	body.z_index = -8
	# piedra gris parda, como en la lamina: sin el tinte de los muebles y sin las luces calidas de la sala; solo la
	# luz de su propio fuego (capa 2) le da en la boca del hogar
	body.modulate = CHIMENEA_TONO
	body.light_mask = CHIMENEA_LUZ
	add_child(body)
	# tiro: de lo alto del cuerpo al techo (la primera casilla de roca por encima)
	var tx := int(floor((foot.x) / T))
	var ty := int(floor((org.y - 1.0) / T))
	while ty > 0 and not main.room.solid_at(Vector2(tx * T + T * 0.5, ty * T + T * 0.5)):
		ty -= 1
	var top := float(ty + 1) * T
	if top < org.y:
		var f := Sprite2D.new()
		f.texture = load(PIEZAS + "chimenea_%s_tiro.png" % v)
		f.centered = false
		f.region_enabled = true
		f.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		var fh := f.texture.get_height()
		var h := ceilf((org.y - top) / fh) * fh + 4.0
		f.region_rect = Rect2(0, fh - fmod(h, fh), f.texture.get_width(), h)
		f.position = Vector2(org.x + float(meta["tiro_x"]) * 4.0, org.y + 4.0 - h)
		f.z_index = -9
		f.modulate = CHIMENEA_TONO
		f.light_mask = CHIMENEA_LUZ
		add_child(f)
	if not lit:
		return
	var fu: Array = meta["fuego"]
	var fire := AnimatedSprite2D.new()
	var frames := SpriteFrames.new()
	var sheet: Texture2D = load(PIEZAS + "chimenea_%s_fuego.png" % v)
	var fw := float(fu[2]) * 4.0
	for k in int(meta["fotogramas"]):
		var at := AtlasTexture.new()
		at.atlas = sheet
		at.region = Rect2(k * fw, 0, fw, float(fu[3]) * 4.0)
		frames.add_frame(&"default", at)
	frames.set_animation_speed(&"default", 10.0)
	fire.sprite_frames = frames
	fire.centered = false
	fire.position = org + Vector2(float(fu[0]), float(fu[1])) * 4.0
	fire.z_index = -7
	fire.frame = randi() % int(meta["fotogramas"])
	fire.play()
	add_child(fire)
	# luz calida, suave y discreta, que parpadea sobre el hogar y el suelo
	var l := Vfx.point_light(Color(1.0, 0.6, 0.32), 230.0, 0.55)
	l.position = fire.position + Vector2(fw * 0.5, float(fu[3]) * 3.0)
	l.range_item_cull_mask = 1 | CHIMENEA_LUZ     # el suelo y los personajes cercanos, y la boca del hogar
	add_child(l)
	var tw := l.create_tween().set_loops()
	for e in [0.62, 0.48, 0.58, 0.44, 0.6, 0.5]:
		tw.tween_property(l, "energy", e, randf_range(0.09, 0.2))


## puertas que abre Halbert (scenes/props/puerta.tscn): "puertas": [{id, pos: [x, y] (pie izquierdo del marco, en
## el suelo del paso), abierta}]
const PUERTA := preload("res://scenes/props/puerta.tscn")
var puertas: Array[Puerta] = []
## puertas del fondo que llevan a otra sala ("puertas_fondo": [{id, pos, destino, llave}]) y sus llaves ("llaves":
## [{id, pos}])
const PUERTA_FONDO := preload("res://scenes/props/puerta_fondo.tscn")
const LLAVE := preload("res://scenes/props/llave.tscn")
## vidrieras de la pared del fondo ("vidrieras": [{motivo, pos}])
## escaleras de caracol ("escaleras": [{pos, casillas, vueltas}]; pos, el eje a la altura del piso de arriba)
const ESCALERA := preload("res://scenes/props/escalera_caracol.tscn")
## mascarones de leon con su chorro ("mascarones": [{pos, agua}])
const MASCARON := preload("res://scenes/props/mascaron.tscn")
const VIDRIERA := preload("res://scenes/props/vidriera.tscn")
var puertas_fondo: Array[Node2D] = []
var llaves: Array = []            # ids de las que ya tiene Halbert
var _llaves_sin_coger: Array[Node2D] = []


func _build_puertas() -> void:
	for d in data.get("puertas", []):
		var p: Puerta = PUERTA.instantiate()
		p.id = String(d["id"])
		p.abierta = bool(d.get("abierta", false))
		p.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		add_child(p)
		puertas.append(p)
	for d in data.get("puertas_fondo", []):
		var p: Node2D = PUERTA_FONDO.instantiate()
		p.id = String(d["id"])
		p.destino = String(d["destino"])
		p.llave = String(d["llave"])
		p.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		p.level = self
		add_child(p)
		puertas_fondo.append(p)
	for d in data.get("llaves", []):
		var l: Node2D = LLAVE.instantiate()
		l.id = String(d["id"])
		l.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		l.level = self
		add_child(l)
		_llaves_sin_coger.append(l)
	for d in data.get("escaleras", []):
		var e: Node2D = ESCALERA.instantiate()
		e.casillas = int(d["casillas"])
		e.vueltas = int(d["vueltas"])
		e.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		e.level = self
		add_child(e)
	for d in data.get("mascarones", []):
		var c: Node2D = MASCARON.instantiate()
		c.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		c.agua = bool(d["agua"])
		add_child(c)
	for d in data.get("vidrieras", []):
		var v: Node2D = VIDRIERA.instantiate()
		v.motivo = String(d["motivo"])
		v.position = Vector2(float(d["pos"][0]), float(d["pos"][1])) * T
		add_child(v)


func puerta_fondo(id: String) -> Node2D:
	for p in puertas_fondo:
		if p.id == id:
			return p
	return null


func lleva_a(pie: Vector2) -> void:
	## Halbert aparece en ese suelo, sin recorrido: la camara y los fondos se recolocan de golpe
	secrets.visita(pie)
	var h: Node2D = main.halbert
	h.position = pie
	h.velocity = Vector2.ZERO
	if main.camara:
		main.camara._pos = Vector2.INF
		main.camara._focus = Vector2.INF
	main.room._region = Rect2()
	_llamas_t = 0.0


func _close_initial() -> void:
	## puertas que empiezan cerradas hasta que acaba la emboscada
	if waves_state != 3:
		for x in data.get("cerradas_al_empezar", []):
			gates[int(x)].close()


## caras pisables de cada dibujo del patio, de atras adelante: [alto sobre el suelo, ancho] en px de juego. Todas a
## mas de 1,5 casillas de alto cuentan como estar a salvo arriba (DeviumFight.halbert_up); el asiento es un escalon
const PISABLES := {"B1": [[36, 92], [17, 96]], "": [[48, 128]]}


func _build_patio_platforms() -> void:
	## pisables de piedra del patio (Ajustes.patio_plataformas): repisas de un sentido en sus caras de arriba, como las
	## de madera, y el dibujo (banco, tribuna, arqueria o pedestal, apoyado en el suelo) detras de los personajes
	if not data.has("repisas_patio") or Ajustes.patio_plataformas == "":
		return
	var tex: Texture2D = load(KIT + "plataforma_%s.png" % Ajustes.patio_plataformas)
	for r in data["repisas_patio"]:
		var cx := (float(r[0]) + float(r[2])) * 0.5 * T
		var suelo := (float(r[1]) + 3.0) * T        # las repisas del json estan a 3 casillas del suelo
		var s := Sprite2D.new()
		s.texture = tex
		s.centered = false
		s.position = Vector2(cx - tex.get_width() * 0.5, suelo - tex.get_height())
		s.z_index = -8
		add_child(s)
		for cara in PISABLES.get(Ajustes.patio_plataformas, PISABLES[""]):
			var top := suelo - float(cara[0]) * 4.0
			var ancho := float(cara[1]) * 4.0
			var body := StaticBody2D.new()
			body.collision_layer = 2
			body.collision_mask = 0
			var cs := CollisionShape2D.new()
			var sh := RectangleShape2D.new()
			sh.size = Vector2(ancho, 8.0)
			cs.shape = sh
			cs.one_way_collision = true
			cs.position = Vector2(cx, top + 4.0)
			body.add_child(cs)
			add_child(body)
			main.room.extra_ledges.append(Rect2(cx - ancho * 0.5, top - 2.0, ancho, 12.0))


func _table_ledge(foot: Vector2, tb: Array) -> void:
	## repisa de un sentido a la altura del tablero de una mesa (capa "atravesable", como los "=" del mapa)
	var x0 := foot.x + float(tb[0])
	var x1 := foot.x + float(tb[1])
	var top := foot.y - float(tb[2])
	var body := StaticBody2D.new()
	body.collision_layer = 2
	body.collision_mask = 0
	var cs := CollisionShape2D.new()
	var sh := RectangleShape2D.new()
	sh.size = Vector2(x1 - x0, 8.0)
	cs.shape = sh
	cs.one_way_collision = true
	cs.position = Vector2((x0 + x1) * 0.5, top + 4.0)
	body.add_child(cs)
	add_child(body)
	main.room.extra_ledges.append(Rect2(x0, top - 2.0, x1 - x0, 12.0))


func _halo_tex() -> GradientTexture2D:
	## el mismo halo que las antorchas de Room: luz a vela, a transparente
	if _halo == null:
		var g := Gradient.new()
		g.set_color(0, Color8(255, 243, 214, 70))
		g.set_color(1, Color8(238, 220, 176, 0))
		_halo = GradientTexture2D.new()
		_halo.gradient = g
		_halo.fill = GradientTexture2D.FILL_RADIAL
		_halo.fill_from = Vector2(0.5, 0.5)
		_halo.fill_to = Vector2(1.0, 0.5)
		_halo.width = 64
		_halo.height = 64
	return _halo


func _build_sky() -> void:
	## patio de la Fuente: cielo nocturno abierto (tapa el fondo de arqueria), tono frio y nieve
	var r: Rect2i = rooms[data["cielo"]]
	var top := r.position.y
	if data.has("cielo_abierto"):
		top = int(data["cielo_abierto"][1])
	if not data.has("fondos"):      # con fondos por estancia, el cielo es el panorama de escuela_fondos.gd
		var sky := Sprite2D.new()
		sky.texture = load(KIT + String(_kit["night_sky"]["file"]))
		sky.centered = false
		sky.position = Vector2(r.position.x * T, top * T)
		sky.z_index = -19
		add_child(sky)
	if data.has("cielo_abierto"):
		r = r.merge(Rect2i(int(data["cielo_abierto"][0]), r.position.y, 1, r.size.y))
	var area := Rect2(Vector2(r.position.x, top) * T, Vector2(r.size.x, r.end.y - top) * T)
	var cold := ColorRect.new()
	cold.position = area.position - Vector2(0, 0)
	cold.size = area.size
	cold.color = Color(0.84, 0.9, 1.0)
	var mul := CanvasItemMaterial.new()
	mul.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
	cold.material = mul
	cold.z_index = 4
	add_child(cold)
	var snow := CPUParticles2D.new()
	snow.position = Vector2(area.get_center().x, area.position.y + 600.0)
	snow.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	snow.emission_rect_extents = Vector2(area.size.x * 0.5, 40)
	snow.amount = int(90.0 * area.size.x / (rooms[data["cielo"]].size.x * T))
	snow.lifetime = 9.0
	snow.preprocess = 9.0
	snow.direction = Vector2(0.15, 1)
	snow.spread = 8.0
	snow.gravity = Vector2.ZERO
	snow.initial_velocity_min = 90.0
	snow.initial_velocity_max = 150.0
	snow.scale_amount_min = 8.0
	snow.scale_amount_max = 12.0
	snow.color = Color(0.92, 0.96, 1.0, 0.85)
	snow.z_index = 3
	add_child(snow)
	# luz de luna fria sobre el patio
	var w0 := float(rooms[data["cielo"]].size.x) * T
	var mx := area.end.x - w0 * 0.5
	while mx > area.position.x:      # una por cada patio de ancho: el huerto y el claustro tambien la reciben
		var moon := Vfx.point_light(Color(0.6, 0.72, 1.0), w0 * 0.45, 0.5)
		moon.position = Vector2(mx, area.end.y - 700.0)
		add_child(moon)
		mx -= w0 * 0.75


func _build_frost_hint() -> void:
	## pista de la alcoba secreta (solo se alcanza con el Muro de escarcha): una veta de escarcha en la pared
	## bajo su entrada, que se entiende al volver con la Sal de Devium
	for p in data.get("pistas_escarcha", []):
		_frost_vein(float(p[0]) * T, float(p[1]) * T)
	if data.has("secreto"):
		var s: Array = data["secreto"]
		_frost_vein(float(s[0]) * T - 3.0, float(s[3]) * T + 6.0)


func _frost_vein(x: float, y0: float) -> void:
	var vein := Line2D.new()
	var pts := PackedVector2Array()
	for i in 9:
		pts.append(Vector2(x - (i % 2) * 14.0 - float((i * 7) % 5), y0 + i * 44.0))
	vein.points = pts
	vein.width = 7.0
	vein.default_color = Color(0.62, 0.88, 1.0, 0.55)
	vein.material = Vfx.additive()
	vein.z_index = 1
	add_child(vein)
	for i in 3:
		var g := Vfx.glow_sprite(Color(0.55, 0.85, 1.0, 0.35), 90.0)
		g.position = Vector2(x - 8.0, y0 + 40.0 + i * 130.0)
		g.z_index = 1
		add_child(g)


func _build_heal() -> void:
	for p in (data["curaciones"] if data.has("curaciones") else [data["curacion"]]):
		var v := Objeto.luz()
		v.position = feet(p) + Vector2(0, -56)
		add_child(v)
		_heals.append([v, v.position.y])


# ---------------------------------------------------------------- partida (la escribe altar_set)
func save_state() -> Dictionary:
	return {"curaciones": _heals.map(func(h): return [h[0].position.x, h[1]]), "dialogos": _dialogos_hechos.keys(),
			"secretos": secrets.save_state(), "puertas": puertas.filter(func(p): return p.abierta).map(func(p): return p.id),
			"llaves": llaves}


func load_state(d: Dictionary) -> void:
	for h in _heals.duplicate():       # quedan las que estaban sin usar
		if not d["curaciones"].any(func(p): return Vector2(p[0], p[1]).distance_to(Vector2(h[0].position.x, h[1])) < 4.0):
			_heals.erase(h)
			h[0].queue_free()
	for i in d["dialogos"]:
		_dialogos_hechos[int(i)] = true
	secrets.load_state(d["secretos"])
	for p in puertas:
		if p.id in d.get("puertas", []):
			p.abre(false)
	llaves = d.get("llaves", []).duplicate()
	for l in _llaves_sin_coger:
		if is_instance_valid(l) and l.id in llaves:
			l.queue_free()


# ---------------------------------------------------------------- consultas
func size_px() -> Vector2:
	return Vector2(float(data["tamano"][0]), float(data["tamano"][1])) * T


func room_at(p: Vector2) -> String:
	var t := Vector2i(int(floor(p.x / T)), int(floor((p.y - 8.0) / T)))
	for n in rooms:
		if rooms[n].grow(1).has_point(t):
			return n
	return _room_name


## salas con fondo frontal de prueba (Ajustes.fondo_frontal): sus luces calidas, mas suaves y menos naranjas, para
## que el primer plano no tina la pared del fondo ni los muros solidos. [factor de energia, color]
const LUZ_FRONTAL := [Ajustes.luz_velas, Color(1.0, 0.77, 0.57)]
const LUZ_BRASERO := 0.6      # los braseros y antorchas, ya fuertes, no queman la pared
var _frontales: Dictionary = {}


func luz_frontal(p: Vector2) -> bool:
	if not data.has("fondos"):
		return false
	if _frontales.is_empty():
		var dir := "res://assets/environment/%s/" % data["fondos"]
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "fondos.json"))
		for n in meta["salas"]:
			_frontales[n] = Room.Fondos._frontal(dir, n, String(meta["salas"][n]["archivo"])) != ""
	var t := Vector2i(int(floor(p.x / T)), int(floor(p.y / T)))
	for n in rooms:
		if rooms[n].has_point(t):
			return _frontales.get(n, false)
	return false


const AMBIENTE_FUERA := Color(0.86, 0.82, 0.78)


func ambiente() -> Color:
	## luz general del mundo, fija: la penumbra de los interiores (Ajustes.luz_ambiente). Al aire libre, una luz lisa
	## repone la diferencia, con el borde difuminado en la ultima casilla
	if not data.has("fondos"):
		return AMBIENTE_FUERA
	var a := Ajustes.luz_ambiente
	if data.has("cielo_abierto"):
		var c: Array = data["cielo_abierto"]
		var r := Rect2i(c[0], c[1], c[2] - c[0], c[3] - c[1]).merge(rooms[data["cielo"]]).grow_individual(1, 20, 20, 3)
		var img := Image.create_empty(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
		img.fill(Color.WHITE)
		for y in r.size.y:
			img.set_pixel(0, y, Color(1, 1, 1, 0))
		for x in r.size.x:
			img.set_pixel(x, r.size.y - 1, Color(1, 1, 1, 0))
		var l := PointLight2D.new()
		l.texture = ImageTexture.create_from_image(img)
		l.texture_scale = T
		l.color = Color(AMBIENTE_FUERA.r - a.r, AMBIENTE_FUERA.g - a.g, AMBIENTE_FUERA.b - a.b)
		l.position = (Vector2(r.position) + Vector2(r.size) * 0.5) * T
		add_child(l)
	return a


func _al_aire(l: PointLight2D) -> bool:
	if not data.has("cielo_abierto"):
		return false
	var c: Array = data["cielo_abierto"]
	var p := (l.global_position if l.is_inside_tree() else l.position) / T
	return p.x >= float(c[0]) and p.y < float(rooms[data["cielo"]].end.y)


func suaviza_luz(l: PointLight2D) -> void:
	if luz_frontal(l.global_position if l.is_inside_tree() else l.position):   # la de una llama cuelga de ella
		if not _al_aire(l):
			l.energy *= LUZ_FRONTAL[0] if l.get_parent() is Llama else LUZ_BRASERO
		l.color = LUZ_FRONTAL[1]


func region_px(n: String) -> Rect2:
	var r: Rect2i = rooms.get(n, Rect2i())
	return Rect2(Vector2(r.position) * T, Vector2(r.size) * T)


func in_arena(p: Vector2) -> bool:
	return p.x >= float(data["disparo_arena"]) * T and p.y > rooms[data["cielo"]].position.y * T


func arena_rect() -> Rect2:
	return region_px(data["cielo"])


# ---------------------------------------------------------------- eventos
func _process(delta: float) -> void:
	_t += delta
	if Llama.activas():
		_llamas_por_sala(delta)
	for i in _flames.size():
		_flames[i].frame = int(_t * 8.0 + _flames[i].position.x * 0.013) % _flames[i].hframes   # capa y llama, a la par
	for i in _halos.size():
		var hl: Sprite2D = _halos[i]
		var f := 1.0 + 0.08 * sin(_t * 11.0 + i * 2.3) + 0.05 * sin(_t * 17.0 + i)
		hl.scale = Vector2.ONE * float(hl.get_meta("base")) * f
		hl.modulate.a = float(hl.get_meta("alpha")) * (0.75 + 0.25 * sin(_t * 9.0 + i * 1.3))
	for c in _candles:
		if c.get_meta("pulse", false):
			c.modulate.a = 0.75 + 0.25 * sin(_t * 1.3)
		else:
			c.frame = int(_t * 7.0 + c.position.x) % 3
	var h: Node2D = main.halbert
	if main.player_dead:
		return
	_check_dialogos(h.position)
	var n := room_at(h.position)
	if n != _room_name:
		_room_name = n
		main.hud.set_wave("%s · %s" % [data["nombre"], n.substr(2)])
	# curaciones, un solo uso cada una
	for hl in _heals.duplicate():
		hl[0].position.y = hl[1] + sin(_t * 2.5) * 6.0
		if h.position.distance_to(hl[0].position) < 90.0:
			_heals.erase(hl)
			main.heal_player()
			Objeto.abre(main, hl[0].position, load(KIT + String(_kit["vial"]["file"])))
			main.hud.show_banner("Frasco de Sal: vida y magia al máximo", Color(0.6, 0.9, 1.0))
			hl[0].queue_free()
	# emboscada: puertas y oleadas
	if waves_state == 0:
		var am := ambush()
		var z: Array = am["zona"]
		if Rect2(Vector2(z[0], z[1]) * T, Vector2(z[2] - z[0], z[3] - z[1]) * T).has_point(h.position):
			waves_state = 1
			wave = 0
			for x in am["puertas"]:
				gates[int(x)].close()
			main.hud.show_banner("¡Emboscada!", Color(1.0, 0.7, 0.55))
			_spawn_wave(0)
	elif waves_state == 1:
		# quien cae fuera de la zona de la emboscada (a un hueco sin salida) ya no la mantiene cerrada
		var zr: Array = ambush()["zona"]
		var zona := Rect2(Vector2(zr[0], zr[1]) * T, Vector2(zr[2] - zr[0], zr[3] - zr[1]) * T).grow(T)
		wave_enemies = wave_enemies.filter(func(e): return is_instance_valid(e) and not e.dead \
				and not (e.cayo > 2.0 * T and not zona.has_point(e.position)))
		if wave_enemies.is_empty():
			wave += 1
			if wave < data["oleadas"].size():
				_spawn_wave(wave)
			else:
				waves_state = 3
				for x in ambush()["puertas"]:
					gates[int(x)].open()
				main.hud.show_banner("Sala despejada", Color(0.8, 0.95, 0.8))
	# arena: la puerta se cierra al entrar y no se abre hasta que acaba el combate (o muere Halbert)
	if not arena_closed and in_arena(h.position) and not fight.state in [DeviumFight.DECIDED, DeviumFight.ENDED]:
		arena_closed = true
		gates[arena_gate()].close()
		if not fight.intro_seen and Ajustes.mostrar_nombres:
			main.hud.show_banner("Devium", Color(0.95, 0.35, 0.3))
		arena_entered.emit()
		start_boss_fight()


## dialogos colocados desde los datos del nivel (docs/dialogos.md):
##   "dialogos": [{"archivo": "devium", "titulo": "intro", "zona": [x, y, ancho, alto], "una_vez": true}]
## zona en casillas, como "salas"; se abre al entrar Halbert. archivo = data/dialogos/<archivo>.dialogue
var _dialogos_hechos := {}
var _dentro := {}


func _check_dialogos(hp: Vector2) -> void:
	if main.dialogo == null or main.dialogo.is_open():
		return
	for i in data.get("dialogos", []).size():
		var d: Dictionary = data["dialogos"][i]
		if _dialogos_hechos.has(i):
			continue
		var z: Array = d["zona"]
		if not Rect2(Vector2(z[0], z[1]) * T, Vector2(z[2], z[3]) * T).has_point(hp):
			_dentro.erase(i)
			continue
		if _dentro.has(i):
			continue   # solo al entrar: se repite al salir y volver a entrar
		_dentro[i] = true
		if d.get("una_vez", true):
			_dialogos_hechos[i] = true
		var res: DialogueResource = load("res://data/dialogos/%s.dialogue" % d["archivo"])
		main.dialogo.start(res, d.get("titulo", ""))
		return


func _enemigo(p: Array, tipo: StringName) -> Enemy:
	## p = [x, y] o [x, y, patrulla]: casillas que recorre a cada lado de su sitio (campo `patrulla` de EnemigoSala)
	var e: Enemy = main.spawn_enemy(feet(p), true, tipo)
	if p.size() > 2:
		e.set_meta("patrulla", int(p[2]))
	return e


func _spawn_wave(i: int) -> void:
	for p in data["oleadas"][i]:
		var e := _enemigo(p, &"novice")
		wave_enemies.append(e)
	var guards: Array = data.get("oleadas_guardias", [])
	for p in (guards[i] if i < guards.size() else []):
		var e := _enemigo(p, &"guard")
		wave_enemies.append(e)
	for pair in [["oleadas_gatos", &"cat"], ["oleadas_acolitos", &"acolyte"]]:
		var l: Array = data.get(pair[0], [])
		for p in (l[i] if i < l.size() else []):
			var e := _enemigo(p, pair[1])
			wave_enemies.append(e)


func start_boss_fight() -> void:
	boss_fight_active = true
	gates[arena_gate()].close()
	fight.on_arena_entered()
	boss_fight_started.emit()


func on_level_finished(choice: String) -> void:
	## Halbert cruza la grieta: cierre sencillo del nivel
	finished = true
	main.frozen = true
	var lines := ["Devium: %s" % ("perdonado" if choice == "spare" else "rematado"),
			"Alma: %+d" % int(round(main.combat.soul)), "Conseguido: Sal, el hielo de Devium"]
	main.hud.show_level_end("%s · completado" % data["nombre"], lines)
	level_finished.emit(choice)


func on_player_died() -> void:
	## al morir: las oleadas vuelven a empezar y las puertas se abren
	for e in wave_enemies:
		if is_instance_valid(e) and not e.dead:
			main.enemies.erase(e)
			e.queue_free()
	wave_enemies.clear()
	if waves_state != 3:
		waves_state = 0
	for x in gates:
		gates[x].open()
	_close_initial()
	arena_closed = false
	boss_fight_active = false
	fight.reset()


class Gate:
	extends Node2D
	## rastrillo de hierro: al cerrarse baja y hace solidas sus celdas (fisica y consultas de Room)
	var level: Level
	var x := 0
	var y0 := 0
	var y1 := 0
	var closed := false
	var _bars: Sprite2D
	var _body: StaticBody2D
	var _shape: CollisionShape2D

	func setup(l: Level, gx: int, gy0: int, gy1: int) -> void:
		level = l
		x = gx
		y0 = gy0
		y1 = gy1

	func _ready() -> void:
		var h := (y1 - y0) * Level.T
		_bars = Sprite2D.new()
		_bars.texture = load(Level.KIT + String(level._kit["portcullis"]["file"]))
		_bars.centered = false
		_bars.region_enabled = true
		_bars.region_rect = Rect2(0, _bars.texture.get_height() - h, 64, h)
		_bars.z_index = 2
		add_child(_bars)
		position = Vector2(x * Level.T, y0 * Level.T)
		_bars.position.y = -h            # recogido en el techo
		_bars.visible = false
		_body = StaticBody2D.new()
		_body.collision_layer = 1
		_shape = CollisionShape2D.new()
		var r := RectangleShape2D.new()
		r.size = Vector2(Level.T, h)
		_shape.shape = r
		_shape.position = Vector2(Level.T * 0.5, h * 0.5)
		_shape.disabled = true
		_body.add_child(_shape)
		add_child(_body)

	func close() -> void:
		if closed:
			return
		closed = true
		_shape.set_deferred("disabled", false)
		for y in range(y0, y1):
			level.main.room.set_block(x, y, true)
		_bars.visible = true
		var tw := create_tween()
		tw.tween_property(_bars, "position:y", 0.0, 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tw.tween_callback(func(): level.main.shake(10.0))

	func open() -> void:
		if not closed:
			return
		closed = false
		_shape.set_deferred("disabled", true)
		for y in range(y0, y1):
			level.main.room.set_block(x, y, false)
		var tw := create_tween()
		tw.tween_property(_bars, "position:y", -(y1 - y0) * Level.T, 0.6).set_trans(Tween.TRANS_SINE)
		tw.tween_callback(func(): _bars.visible = false)
