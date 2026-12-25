extends Node2D
## Fondos por estancia (tools/artgen/pixel/escuela_fondos.py): pared lisa en todo el nivel y, en cada sala, dos planos
## con parallax recortados a su rectangulo. En las salas grandes, ademas, columnas de primer plano que pasan por
## delante de los personajes (Ajustes.primer_plano). Se activa con "fondos": "<carpeta>" en el JSON del nivel.

const T := 64.0
const PX := 4.0                 # el arte va a pixel nativo
const TONO := {"lejos": Color(0.35, 0.34, 0.4), "cerca": Color(0.5, 0.47, 0.5)}   # mas apagados que los muros solidos
const FRENTE_VEL := 1.4         # cuanto se mueve el primer plano por cada px de camara
const FRENTE_CADA := 21.0       # casillas entre columnas de primer plano
const FRENTE_Z := 5             # por delante de Halbert, enemigos, proyectiles y nieve

var exterior: Rect2i            # patio a cielo abierto: sus salas se pintan sobre el cielo y sin pared lisa
var _planos: Array = []         # [Sprite2D, rect de la sala en el mundo]
var _frentes: Array = []        # {sala: Rect2 mundo, cols: [Sprite2D], x: [centro de cada una]}
var _alfa := 0.0


static func materiales(carpeta: String, rooms: Dictionary) -> Array:
	## [[Rect2i, indice en muros.png]] segun la sala
	var out := []
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(carpeta + "fondos.json"))
	for n in meta["salas"]:
		if rooms.has(n):
			out.append([rooms[n], ["sillar", "mamposteria", "ladrillo"].find(meta["salas"][n]["material"])])
	return out


func build(carpeta: String, rooms: Dictionary, size_px: Vector2) -> void:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(carpeta + "fondos.json"))
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var liso := _sprite(load(carpeta + "liso.png"), -26, Color(0.33, 0.31, 0.36))
	liso.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	liso.region_enabled = true
	liso.region_rect = Rect2(Vector2.ZERO, size_px / PX)
	for n in meta["salas"]:
		if not rooms.has(n):
			continue
		var m: Dictionary = meta["salas"][n]
		var r: Rect2i = rooms[n]
		var fuera := exterior.intersects(r)
		for plano in ["lejos", "cerca"]:
			var z := -25 if plano == "lejos" else -20
			if fuera:
				z = -18 if plano == "lejos" else -17
			var s := _sprite(load(carpeta + "%s_%s.png" % [m["archivo"], plano]), z, Color.WHITE if fuera else TONO[plano])
			s.position = Vector2(r.position) * T
			if not fuera:       # al aire libre no hay muros que tapen el corte: va entero y termina en su propio dibujo
				s.region_enabled = true
				s.region_rect = Rect2(Vector2.ZERO, Vector2(r.size) * T / PX)
			_planos.append([s, Rect2(Vector2(r.position) * T, Vector2(r.size) * T)])
		if m.has("frente") and Ajustes.primer_plano:
			_build_frente(load(carpeta + m["frente"] + ".png"), Rect2(Vector2(r.position) * T, Vector2(r.size) * T))


func _sprite(tex: Texture2D, z: int, tono: Color) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.scale = Vector2(PX, PX)
	s.z_index = z
	s.modulate = tono
	add_child(s)
	return s


func _build_frente(tex: Texture2D, sala: Rect2) -> void:
	var cols := []
	var xs := []
	var n := int(ceil(sala.size.x * FRENTE_VEL / (FRENTE_CADA * T))) + 1
	for i in n:
		var s := _sprite(tex, FRENTE_Z, Color.WHITE)
		s.light_mask = 0        # a contraluz: las antorchas no la iluminan
		s.modulate.a = 0.0
		s.position.y = sala.end.y + 1.2 * T - tex.get_height() * PX
		cols.append(s)
		xs.append(sala.get_center().x + (i - (n - 1) * 0.5) * FRENTE_CADA * T)
	_frentes.append({"sala": sala, "cols": cols, "x": xs, "a": 0.0})


func update(cam: Vector2, region: Rect2, delta: float) -> void:
	for p in _planos:
		var s: Sprite2D = p[0]
		var r: Rect2 = p[1]
		# el margen se reparte a los dos lados: con la camara en el centro de la sala, el dibujo esta centrado
		var extra := s.texture.get_width() - r.size.x / PX
		var d := clampf((cam.x - r.get_center().x) / r.size.x, -0.5, 0.5)
		if s.region_enabled:
			s.region_rect.position.x = extra * (0.5 - d)
		else:
			s.position.x = r.position.x - extra * (0.5 - d) * PX
	for f in _frentes:
		var sala: Rect2 = f["sala"]
		var dentro := region.size != Vector2.ZERO and region.intersects(sala.grow(-8.0)) and sala.has_point(region.get_center())
		f["a"] = move_toward(f["a"], 1.0 if dentro else 0.0, delta * 2.5) if delta > 0.0 else (1.0 if dentro else 0.0)
		for i in f["cols"].size():
			var c: Sprite2D = f["cols"][i]
			var x: float = f["x"][i] - (cam.x - sala.get_center().x) * (FRENTE_VEL - 1.0)
			c.position.x = x - c.texture.get_width() * PX * 0.5
			# se desvanece antes de cruzar los muros laterales
			var borde := minf(x - sala.position.x, sala.end.x - x)
			c.modulate.a = f["a"] * clampf((borde - 1.0 * T) / (2.0 * T), 0.0, 1.0)
			c.visible = c.modulate.a > 0.01
