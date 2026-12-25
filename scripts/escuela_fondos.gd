extends Node2D
## Fondos por estancia: una imagen realista por sala (tools/artgen/fondos_hd.py), con parallax dentro de su rectangulo,
## y un panorama lejano en el patio a cielo abierto. En las salas grandes, ademas, columnas de primer plano que pasan
## por delante de los personajes (Ajustes.primer_plano). Se activa con "fondos": "<carpeta>" en el JSON del nivel.

const T := 64.0
const VISTA := Vector2(2560, 1440)      # lo que ve la camara, en px de mundo
const MARGEN := 1.14                    # ancho de la imagen respecto a la sala: lo que sobra es el parallax
const CIELO_F := 0.25                   # movimiento del panorama del patio respecto a la camara
const TONO := Color(0.85, 0.84, 0.88)    # mas apagados que los personajes y los muros solidos
const TONO_FUERA := Color(0.9, 0.92, 1.0)
const TONO_CIELO := Color(1, 1, 1)
const TONO_LISO := Color(0.6, 0.58, 0.62)
const TONO_FRENTE := Color(0.16, 0.14, 0.18)     # a contraluz
const FRENTE_ALTO := 1.12               # alto de las columnas de primer plano respecto a la sala
const FRENTE_VEL := 1.4         # cuanto se mueve el primer plano por cada px de camara
const FRENTE_CADA := 21.0       # casillas entre columnas de primer plano
const FRENTE_Z := 5             # por delante de Halbert, enemigos, proyectiles y nieve

var exterior: Rect2i            # patio a cielo abierto: sus salas se pintan sobre el panorama
var _planos: Array = []         # [Sprite2D, rect de la sala en el mundo]
var _cielo: Sprite2D
var _frentes: Array = []        # {sala: Rect2 mundo, cols: [Sprite2D], x: [centro de cada una]}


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
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var liso := _sprite(load(carpeta + "liso.webp"), -26, TONO_LISO)
	liso.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	liso.region_enabled = true
	liso.region_rect = Rect2(Vector2.ZERO, size_px)
	if exterior.size != Vector2i.ZERO:
		_cielo = _sprite(load(carpeta + "patio.webp"), -19, TONO_CIELO)
		_cielo.region_enabled = true
	for n in meta["salas"]:
		if not rooms.has(n):
			continue
		var m: Dictionary = meta["salas"][n]
		var r := Rect2(Vector2(rooms[n].position) * T, Vector2(rooms[n].size) * T)
		var fuera := exterior.intersects(rooms[n])
		var s := _sprite(load(carpeta + String(m["archivo"]) + ".webp"), -18 if fuera else -25, TONO_FUERA if fuera else TONO)
		var tam := s.texture.get_size()
		# apoyada en el suelo de la sala y con margen a los lados para el parallax; al aire libre no llega al techo
		var e := r.size.x * MARGEN / tam.x
		if not fuera:
			e = maxf(e, r.size.y / tam.y)
		var alto := minf(tam.y, r.size.y / e)
		s.scale = Vector2(e, e)
		s.position = Vector2(r.position.x, r.end.y - alto * e)
		s.region_enabled = true
		s.region_rect = Rect2(0, tam.y - alto, r.size.x / e, alto)
		_planos.append([s, r])
		if m.has("frente") and Ajustes.primer_plano:
			_build_frente(load(carpeta + m["frente"] + ".webp"), r)


func _sprite(tex: Texture2D, z: int, tono: Color) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.z_index = z
	s.modulate = tono
	add_child(s)
	return s


func _update_cielo(cam: Vector2) -> void:
	## panorama lejano del patio: se mueve CIELO_F de lo que la camara y se recorta al espacio a cielo abierto
	var zona := Rect2(Vector2(exterior.position) * T, Vector2(exterior.size) * T)
	var tam := _cielo.texture.get_size()
	var e := (VISTA.x + (zona.size.x - VISTA.x) * CIELO_F) / tam.x
	e = maxf(e, (VISTA.y + (zona.size.y - VISTA.y) * CIELO_F) / tam.y)
	var ancho := tam * e
	var d := ((cam - VISTA * 0.5 - zona.position) / (zona.size - VISTA)).clamp(Vector2.ZERO, Vector2.ONE)
	var img := Rect2(cam - VISTA * 0.5 - (ancho - VISTA) * d, ancho)
	var v := img.intersection(zona)
	_cielo.visible = v.has_area()
	_cielo.scale = Vector2(e, e)
	_cielo.position = v.position
	_cielo.region_rect = Rect2((v.position - img.position) / e, v.size / e)


func _build_frente(tex: Texture2D, sala: Rect2) -> void:
	var cols := []
	var xs := []
	var n := int(ceil(sala.size.x * FRENTE_VEL / (FRENTE_CADA * T))) + 1
	for i in n:
		var s := _sprite(tex, FRENTE_Z, TONO_FRENTE)
		s.light_mask = 0        # a contraluz: las antorchas no la iluminan
		s.modulate.a = 0.0
		var e := sala.size.y * FRENTE_ALTO / tex.get_height()
		s.scale = Vector2(e, e)
		s.position.y = sala.end.y + 1.2 * T - tex.get_height() * e
		cols.append(s)
		xs.append(sala.get_center().x + (i - (n - 1) * 0.5) * FRENTE_CADA * T)
	_frentes.append({"sala": sala, "cols": cols, "x": xs, "a": 0.0})


func update(cam: Vector2, region: Rect2, delta: float) -> void:
	for p in _planos:
		var s: Sprite2D = p[0]
		var r: Rect2 = p[1]
		# el margen se reparte a los dos lados: con la camara en el centro de la sala, la imagen esta centrada
		var d := clampf((cam.x - r.get_center().x) / r.size.x, -0.5, 0.5)
		s.region_rect.position.x = (s.texture.get_width() - s.region_rect.size.x) * (0.5 - d)
	if _cielo:
		_update_cielo(cam)
	for f in _frentes:
		var sala: Rect2 = f["sala"]
		var dentro := region.size != Vector2.ZERO and region.intersects(sala.grow(-8.0)) and sala.has_point(region.get_center())
		f["a"] = move_toward(f["a"], 1.0 if dentro else 0.0, delta * 2.5) if delta > 0.0 else (1.0 if dentro else 0.0)
		for i in f["cols"].size():
			var c: Sprite2D = f["cols"][i]
			var x: float = f["x"][i] - (cam.x - sala.get_center().x) * (FRENTE_VEL - 1.0)
			c.position.x = x - c.texture.get_width() * c.scale.x * 0.5
			# se desvanece antes de cruzar los muros laterales
			var borde := minf(x - sala.position.x, sala.end.x - x)
			c.modulate.a = f["a"] * clampf((borde - 1.0 * T) / (2.0 * T), 0.0, 1.0)
			c.visible = c.modulate.a > 0.01
