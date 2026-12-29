class_name EscuelaMarcos
extends Node2D
## Marcos de los pasos (tools/artgen/pixel/marcos_paso.py): con fondos por estancia, cada sala y cada paso llevan su
## imagen, y donde se tocan quedaba una linea recta entre dos ambientes. Aqui se tapa con algo construido:
## - en los pasos bajo techo, el muro que separa las dos salas sigue hasta el suelo por detras, en penumbra, con sus
##   sillares de esquina: el paso es un hueco abierto en ese muro, no un muro sobre columnas;
## - una pilastra de sillares en la junta entre dos salas que se tocan (al aire libre, con capitel nevado);
## - en los pasos verticales, mamposteria oscura de fondo y una sombra de hondura en el borde del hueco (bajo el suelo
##   de arriba y sobre el techo de abajo), salvo los que tienen sala y dibujo propios (la boca del tunel de carros).
## Todo detras de los personajes y por delante de los fondos; los muros (z 0) tapan lo que cae dentro de la roca.

const T := 64.0
const DIR := "res://assets/props/escuela/"
const Z := -9
const TONO := Color(0.78, 0.74, 0.76)
const MURO_DETRAS := Color(0.66, 0.62, 0.65)

var level: Node


func build(l: Node) -> void:
	level = l
	var rooms: Dictionary = l.rooms
	var exterior := Rect2i()
	if l.data.has("cielo_abierto"):
		var c: Array = l.data["cielo_abierto"]
		exterior = Rect2i(c[0], c[1], c[2] - c[0], c[3] - c[1]).merge(rooms[l.data["cielo"]])
	var areas := []          # [Rect2i, es_sala]
	for n in rooms:
		areas.append([rooms[n], true])
	for p in l.data["pasos"]:
		var r := Rect2i(p[0], p[1], p[2] - p[0], p[3] - p[1])
		if rooms.values().has(r):
			continue         # el paso tiene sala propia con su dibujo
		areas.append([r, false])
	var done := {}
	for i in areas.size():
		for j in areas.size():
			if i == j:
				continue
			var a: Rect2i = areas[i][0]
			var b: Rect2i = areas[j][0]
			# junta vertical: a a la izquierda de b
			if a.end.x == b.position.x:
				var y0 := maxi(a.position.y, b.position.y)
				var y1 := mini(a.end.y, b.end.y)
				if y1 > y0 and not done.has([a.end.x, y0, y1]):
					done[[a.end.x, y0, y1]] = true
					var fuera := exterior.has_point(Vector2i(a.end.x - 1, y1 - 1)) and exterior.has_point(Vector2i(a.end.x, y1 - 1))
					var paso := 0          # a que lado de la junta queda el paso, si lo hay
					if areas[i][1] != areas[j][1]:
						paso = -1 if areas[j][1] else 1
					if paso != 0 and not fuera and _por_muro(areas[j][0] if areas[j][1] == false else areas[i][0]):
						_sombra_muro(a.end.x, _bajo_dintel(a.end.x, y0, y1), y1, paso)
					else:
						_pilastra(a.end.x, y0, y1, fuera)
			# junta horizontal de un paso vertical: sombra de hondura bajo el borde del hueco (arriba) y sobre el del
			# techo (abajo). Nada que parezca un suelo pisable
			if not areas[j][1] and a.end.y == b.position.y and b.size.y >= b.size.x * 0.33:
				var x0 := maxi(a.position.x, b.position.x)
				var x1 := mini(a.end.x, b.end.x)
				if x1 > x0:
					_sombra(x0, x1, b.position.y, true)
			if not areas[i][1] and a.end.y == b.position.y and a.size.y >= a.size.x * 0.33:
				var x0 := maxi(a.position.x, b.position.x)
				var x1 := mini(a.end.x, b.end.x)
				if x1 > x0:
					_sombra(x0, x1, b.position.y, false)
	# fondo de los pasos: mamposteria oscura en lugar del liso gris. Con ornamentos P1, la piedra del nivel en la gama
	# de los fondos P1 (tools/artgen/marcos_p1.py), del material de la sala y alineada con las juntas de los muros;
	# tambien en los huecos cerrados (la barrera de luz de la biblioteca, las rejas), que si no se veian como un vacio
	var p1 := Ajustes.ornamentos_p1 and ResourceLoader.exists(DIR + "marco_pozo_p1_0.png")
	if p1:
		for c in l.data.get("cerrados", {}).values():
			areas.append([Rect2i(c[0], c[1], c[2] - c[0], c[3] - c[1]), false])
	for ar in areas:
		var r: Rect2i = ar[0]
		if not ar[1] and _por_muro(r) and not exterior.encloses(r):
			_muro_detras(r)
			var y := _bajo_dintel(r.position.x + 1, r.position.y, r.end.y)
			_sombra(r.position.x, r.end.x, y, true)
			get_child(-1).z_index = Z
			continue
		if not ar[1] and r.size.y >= 4:
			var s := _sprite("marco_pozo")
			s.z_index = -24
			s.region_enabled = true
			s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
			s.scale = Vector2.ONE
			s.region_rect = Rect2(0, 0, r.size.x * T, r.size.y * T)
			s.position = Vector2(r.position) * T
			s.modulate = Color(0.62, 0.58, 0.62)
			if p1:
				s.texture = load(DIR + "marco_pozo_p1_%d.png" % _material(r))
				s.region_rect = Rect2(Vector2(r.position) * T, Vector2(r.size) * T)   # juntas con las del mundo
				s.modulate = Color(0.85, 0.84, 0.88)                                   # como los fondos P1


func _material(r: Rect2i) -> int:
	## material de los muros en el centro del paso (Room.materiales: 0 sillar, 1 mamposteria, 2 ladrillo)
	var c := r.get_center()
	for m in level.main.room.materiales:
		if m[0].grow(3).has_point(c):
			return int(m[1])
	return 1


func _sprite(tex: String) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(DIR + tex + ".png")
	s.centered = false
	s.z_index = Z
	s.modulate = TONO
	add_child(s)
	return s


func _por_muro(r: Rect2i) -> bool:
	## paso estrecho y bajo techo, que atraviesa el muro entre dos salas
	return Ajustes.ornamentos_p1 and r.size.x <= 4 and r.size.x < r.size.y


func _muro_detras(r: Rect2i) -> void:
	## el muro de separacion baja hasta el suelo por detras del paso: la misma piedra y los mismos cantos que arriba
	## (los de Room, sin colision), en penumbra
	var room: Node = level.main.room
	var filas: PackedStringArray = room.map
	var n: int = room.PANO
	var capas: Array[TileMapLayer] = []
	for origen in [room.tiles, room.cantos]:
		var c := TileMapLayer.new()
		c.tile_set = origen.tile_set
		c.collision_enabled = false
		c.rendering_quadrant_size = 6
		c.z_index = Z
		c.modulate = MURO_DETRAS
		add_child(c)
		capas.append(c)
	var m := _material(r)
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if filas[y][x] == "#":
				continue
			var p := Vector2i(x, y)
			capas[0].set_cell(p, 1, Vector2i(x % n + m * n, y % n))
			var lado := (4 if x == r.position.x else 0) | (8 if x == r.end.x - 1 else 0)
			if lado:
				capas[1].set_cell(p, 0, Vector2i(lado, m * 4 + y % 4))


func _sombra_muro(x: int, y0: int, y1: int, paso: int) -> void:
	var top := float(y0) * T
	var alto := float(y1 - y0) * T
	# el muro sobresale de la pared del fondo: le echa una sombra a la sala
	var g := Gradient.new()
	g.set_color(0, Color(0.03, 0.02, 0.03, 0.55))
	g.set_color(1, Color(0.03, 0.02, 0.03, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.width = 12
	gt.height = 4
	var o := Sprite2D.new()
	o.texture = gt
	o.centered = false
	o.flip_h = paso > 0
	o.z_index = Z
	o.scale = Vector2(4, alto / 4.0)
	o.position = Vector2(x * T - (48.0 if paso > 0 else 0.0), top)
	add_child(o)


func _bajo_dintel(x: int, y0: int, y1: int) -> int:
	# el dintel de una puerta baja el techo del paso: la jamba empieza debajo
	var filas: PackedStringArray = level.main.room.map
	while y0 < y1 - 1 and (filas[y0][x - 1] == "#" or filas[y0][x] == "#"):
		y0 += 1
	return y0


func _pilastra(x: int, y0: int, y1: int, fuera: bool) -> void:
	## pilastra centrada en la junta x, de y0 (arriba) a y1 (suelo), en casillas
	y0 = _bajo_dintel(x, y0, y1)
	var s := _sprite("marco_jamba")
	var w := s.texture.get_width()
	s.region_enabled = true
	s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	var top := float(y0) * T
	var bottom := float(y1) * T
	s.region_rect = Rect2(0, 0, w, bottom - top)
	s.position = Vector2(x * T - w * 0.5, top)
	var cap := _sprite("marco_nieve" if fuera else "marco_capitel")
	cap.position = Vector2(x * T - cap.texture.get_width() * 0.5, top - (cap.texture.get_height() * 0.5 if fuera else 0.0))
	if not fuera:
		cap.visible = false      # bajo techo la pilastra entra en el muro de arriba: sin remate
	var base := _sprite("marco_basa")
	base.position = Vector2(x * T - base.texture.get_width() * 0.5, bottom - base.texture.get_height())
	if Ajustes.ornamentos_p1 and ResourceLoader.exists(DIR + "marco_jamba_p1.png"):
		# sillares de la pilastra en la gama de los fondos P1 (tools/artgen/marcos_p1.py), mas apagados que el suelo
		s.texture = load(DIR + "marco_jamba_p1.png")
		base.texture = load(DIR + "marco_basa_p1.png")
		if not fuera:            # imposta: recibe la esquina del dintel, que cae en el eje de la jamba
			cap.visible = true
			cap.texture = load(DIR + "marco_imposta_p1.png")
			cap.position = Vector2(x * T - cap.texture.get_width() * 0.5, top)


func _sombra(x0: int, x1: int, y: int, hacia_abajo: bool) -> void:
	## franja de sombra en el borde de un hueco vertical: oscura en la junta y transparente a 1,5 casillas
	var g := Gradient.new()
	g.set_color(0, Color(0.03, 0.02, 0.03, 0.85))
	g.set_color(1, Color(0.03, 0.02, 0.03, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0, 0) if hacia_abajo else Vector2(0, 1)
	gt.fill_to = Vector2(0, 1) if hacia_abajo else Vector2(0, 0)
	gt.width = 4
	gt.height = 32
	var s := Sprite2D.new()
	s.texture = gt
	s.centered = false
	s.z_index = -17
	s.scale = Vector2((x1 - x0) * T / 4.0, 1.5 * T / 32.0)
	s.position = Vector2(x0 * T, y * T if hacia_abajo else y * T - 1.5 * T)
	add_child(s)
