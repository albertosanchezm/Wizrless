extends Node2D
## Fondos por estancia: una imagen realista con filtro pixel art por sala (tools/artgen/fondos_hd.py), con parallax dentro de su rectangulo,
## y un panorama lejano en el patio a cielo abierto. En las salas grandes, ademas, columnas de primer plano que pasan
## por delante de los personajes (Ajustes.primer_plano). Se activa con "fondos": "<carpeta>" en el JSON del nivel.

const T := 64.0
const PX := 4.0                         # las imagenes van a pixel nativo, el mismo que el de Halbert
const VISTA := Vector2(2560, 1440)      # lo que ve la camara, en px de mundo
const TONO := Color(0.85, 0.84, 0.88)    # mas apagados que los personajes y los muros solidos
const TONO_FUERA := Color(0.9, 0.92, 1.0)
const TONO_CIELO := Color(1, 1, 1)
const TONO_LISO := Color(0.6, 0.58, 0.62)
const TONO_FRENTE := Color(0.16, 0.14, 0.18)     # a contraluz
const TONO_FRENTE_PIEDRA := Color(0.8, 0.77, 0.84)   # columnas de piedra del juego (fondo frontal), en sombra
const FRENTE_VELADA := 0.3      # opacidad de esas columnas cuando tapan a Halbert o a un enemigo
const FRENTE_VEL := 1.4         # cuanto se mueve el primer plano por cada px de camara
const FRENTE_CADA := 21.0       # casillas entre columnas de primer plano
const FRENTE_Z := 5             # por delante de Halbert, enemigos, proyectiles y nieve

var exterior: Rect2i            # patio a cielo abierto: sus salas se pintan sobre el panorama
var _planos: Array = []         # [Sprite2D, rect de la sala en el mundo, fija (sin parallax), px de parallax]
var _parallax: Dictionary = {}  # parallax.json de la carpeta: por sala, parallax (px nativos) y columnas de frente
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
	if FileAccess.file_exists(carpeta + "parallax.json"):
		_parallax = JSON.parse_string(FileAccess.get_file_as_string(carpeta + "parallax.json"))
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var liso := _sprite(load(carpeta + "liso.webp"), -26, TONO_LISO)
	liso.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	liso.region_enabled = true
	liso.region_rect = Rect2(Vector2.ZERO, size_px / PX)
	if exterior.size != Vector2i.ZERO:
		_cielo = _sprite(load(carpeta + "patio.webp"), -19, TONO_CIELO)
		_cielo.region_enabled = true
	for n in meta["salas"]:
		if not rooms.has(n):
			continue
		var m: Dictionary = meta["salas"][n]
		var r := Rect2(Vector2(rooms[n].position) * T, Vector2(rooms[n].size) * T)
		var fuera := exterior.intersects(rooms[n])
		var px := float(_cfg(n).get("parallax", 0))
		var con_frente: bool = m.has("frente") and Ajustes.primer_plano and bool(_cfg(n).get("frente", false))
		var frontal := _frontal(carpeta, n, String(m["archivo"]))
		if frontal != "":
			_build_frontal(carpeta + frontal, r, px)
			# columnas de primer plano de la misma piedra que el juego, que se aclaran al tapar a alguien
			var col := carpeta + String(m.get("frente", "")) + frontal.trim_prefix(String(m["archivo"])) + ".webp"
			if con_frente and ResourceLoader.exists(col):
				_build_frente(load(col), r, TONO_FRENTE_PIEDRA)
			continue
		var s := _sprite(load(carpeta + String(m["archivo"]) + ".webp"), -18 if fuera else -25, TONO_FUERA if fuera else TONO)
		var tam := s.texture.get_size()
		# apoyada en el suelo de la sala; lo que le sobra de ancho es el parallax. Al aire libre no llega al techo
		var alto := minf(tam.y, r.size.y / PX)
		s.position = Vector2(r.position.x, r.end.y - alto * PX)
		s.region_enabled = true
		# sin parallax: el centro de la imagen, quieto con la sala (lo que se veia con la camara en su centro)
		s.region_rect = Rect2(roundf((tam.x - r.size.x / PX) * 0.5), tam.y - alto, r.size.x / PX, alto)
		_planos.append([s, r, px <= 0.0, px])
		if con_frente:
			_build_frente(load(carpeta + m["frente"] + ".webp"), r)


static func _frontal(carpeta: String, sala: String, archivo: String) -> String:
	## nombre del fondo frontal de la sala (Ajustes.fondo_frontal, o FONDO_FRONTAL en el entorno), o "" si no tiene
	var v: String = OS.get_environment("FONDO_FRONTAL")
	if v == "":
		v = Ajustes.fondo_frontal.get(sala, "")
	if v == "" or v == "-" or not ResourceLoader.exists(carpeta + archivo + "_" + v + ".webp"):
		return ""
	return archivo + "_" + v


func _cfg(sala: String) -> Dictionary:
	## parallax y columnas de frente de la sala (parallax.json); sin dato, por_defecto (sin parallax ni frente)
	if OS.get_environment("PARALLAX") == "antes":   # comparar: todas con el parallax entero y sus columnas
		return {"parallax": 100000, "frente": true}
	var salas: Dictionary = _parallax.get("salas", {})
	return salas.get(sala, _parallax.get("por_defecto", {}))


func _build_frontal(base: String, r: Rect2, px := 0.0) -> void:
	## pared frontal: del tamano de la sala y quieta con ella, en el mismo plano que los muros. Si tiene huecos, la
	## sala de detras (<base>_fondo) va en otra capa con el parallax de antes
	var s := _sprite(load(base + ".webp"), -25, TONO)
	s.position = r.position
	_planos.append([s, r, true, 0.0])
	if ResourceLoader.exists(base + "_fondo.webp"):
		var f := _sprite(load(base + "_fondo.webp"), -26, TONO)
		f.position = r.position
		f.region_enabled = true
		var w := f.texture.get_width()
		f.region_rect = Rect2(roundf((w - r.size.x / PX) * 0.5), 0, r.size.x / PX, r.size.y / PX)
		_planos.append([f, r, px <= 0.0, px])


func _sprite(tex: Texture2D, z: int, tono: Color) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.scale = Vector2(PX, PX)
	s.z_index = z
	s.modulate = tono
	add_child(s)
	return s


func _update_cielo(cam: Vector2) -> void:
	## panorama lejano del patio: se mueve CIELO_F de lo que la camara y se recorta al espacio a cielo abierto
	var zona := Rect2(Vector2(exterior.position) * T, Vector2(exterior.size) * T)
	var ancho := _cielo.texture.get_size() * PX
	var d := ((cam - VISTA * 0.5 - zona.position) / (zona.size - VISTA)).clamp(Vector2.ZERO, Vector2.ONE)
	var img := Rect2(cam - VISTA * 0.5 - (ancho - VISTA) * d, ancho)
	var v := img.intersection(zona)
	_cielo.visible = v.has_area()
	_cielo.position = v.position
	_cielo.region_rect = Rect2((v.position - img.position) / PX, v.size / PX)


func _build_frente(tex: Texture2D, sala: Rect2, tono := TONO_FRENTE) -> void:
	var cols := []
	var xs := []
	var n := int(ceil(sala.size.x * FRENTE_VEL / (FRENTE_CADA * T))) + 1
	for i in n:
		var s := _sprite(tex, FRENTE_Z, tono)
		s.light_mask = 0        # a contraluz: las antorchas no la iluminan
		s.modulate.a = 0.0
		s.position.y = sala.end.y + (Room.SUELO_VISTO + 0.2) * T - tex.get_height() * PX
		cols.append(s)
		xs.append(sala.get_center().x + (i - (n - 1) * 0.5) * FRENTE_CADA * T)
	_frentes.append({"sala": sala, "cols": cols, "x": xs, "a": 0.0, "velo": [], "ver": tono != TONO_FRENTE})
	for i in n:
		_frentes[-1]["velo"].append(1.0)


func _tapa_a_alguien(r: Rect2) -> bool:
	var m := get_tree().current_scene
	if m == null:
		return false
	var quien: Array = []
	if m.get("halbert") != null:
		quien.append(m.halbert)
	if m.get("enemies") != null:
		quien.append_array(m.enemies)
	for q in quien:
		if is_instance_valid(q) and (r.has_point(q.global_position + Vector2(0, -40)) or r.has_point(q.global_position + Vector2(0, -160))):
			return true
	return false


func update(cam: Vector2, region: Rect2, delta: float) -> void:
	for p in _planos:
		var s: Sprite2D = p[0]
		var r: Rect2 = p[1]
		if p[2]:
			continue
		# con la camara en el centro de la sala, la imagen esta centrada; hacia los lados se desplaza como mucho p[3]
		# px nativos (pequeno: lo pintado no se separa de lo que tiene delante), a pixel entero
		var d := clampf((cam.x - r.get_center().x) / r.size.x, -0.5, 0.5)
		var margen := (s.texture.get_width() - s.region_rect.size.x) * 0.5
		s.region_rect.position.x = roundf(margen - 2.0 * d * minf(float(p[3]), margen))
	if _cielo:
		_update_cielo(cam)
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
			var velo := 1.0
			if f["ver"]:
				# se vela si tapa a Halbert o a un enemigo: siempre se sabe donde estan y quien ataca
				var tapa := _tapa_a_alguien(Rect2(c.position, c.texture.get_size() * PX).grow_individual(-24, 0, -24, 0))
				f["velo"][i] = move_toward(f["velo"][i], FRENTE_VELADA if tapa else 1.0, delta * 4.0) if delta > 0.0 else 1.0
				velo = f["velo"][i]
			var lejos := 1.0 * T
			if f["ver"]:
				# las de piedra se desvanecen antes de que su borde llegue al muro: nunca pisan la sala vecina
				lejos = c.texture.get_width() * PX * 0.5 + 0.5 * T
			c.modulate.a = f["a"] * velo * clampf((borde - lejos) / (2.0 * T), 0.0, 1.0)
			c.visible = c.modulate.a > 0.01
