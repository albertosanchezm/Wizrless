extends Node2D
## Secretos y cierres de un nivel (hijo de Level, desde los datos del json; sin class_name a proposito: asi no hace
## falta que el editor lo registre antes de jugar).
##   "muros_falsos":    [{id, muro, sala, objeto, premio, repisas}]  la sala es piedra maciza hasta que el muro cae.
##                      Lo rompe un golpe potente (la Descarga); el Dardo solo levanta polvo, como pista.
##   "zonas_secretas":  [{id, sala, paso, barrera, repisas, objeto, poder, premio}]  a la vista. Una "barrera" con
##                      poder "Paso" se deshace al tocarla con el Paso ya conseguido; con poder "Apertura" la zona
##                      sigue maciza y solo se ve el sello. Con "oculta": true la sala no se ve hasta entrar: es
##                      piedra, y su paso, una boca a oscuras; se descubre cuando Halbert pone los pies dentro.
##                      Sin "paso" se entra por una puerta de fondo: maciza siempre que Halbert esta fuera.
##   "cierres":         [[pieza, x, y0, y1]]  reja, puerta, barrera (fijas) y atajo (puerta que se abre desde su
##                      derecha y queda abierta)
## Coordenadas en tiles, como el resto del json.

const T := 64.0
const PIEZAS := "res://assets/props/escuela/"
const BREAK_DAMAGE := 30.0         # dano minimo de un golpe para tirar un muro falso (Dardo 10, Descarga 45)
const LIFE_BONUS := 20.0           # vida maxima por fragmento de vida
const MAGIC_BONUS := 20.0          # magia maxima por fragmento de magia
const STONE := Color(0.62, 0.48, 0.38)
const LIGHT := Color(0.62, 0.72, 1.0)

var level: Level
var main: Node
var found: Array = []              # ids recogidos, en orden
var walls := {}                    # id -> FalseWall en pie
var _items := {}                   # id -> Node2D
var _hidden := {}                  # id -> nodos (muebles) que aparecen al abrir la sala
var _ocultas := {}                 # id -> [ficha, sombra] de las zonas "oculta" sin descubrir
var _barriers: Array = []          # barreras de luz que se abren con el Paso
var _shortcuts: Array = []
var _t := 0.0


static func carve_map(d: Dictionary, put: Callable) -> void:
	## huecos de las zonas a la vista y de los cierres en el mapa de texto (Level.build_map)
	for z in d.get("zonas_secretas", []):
		if z["poder"] == "Apertura":
			continue
		for k in ["sala", "paso", "barrera"]:
			if z.has(k):
				var r: Array = z[k]
				put.call(r[0], r[1], r[2], r[3], ".")
		for r in z.get("repisas", []):
			put.call(r[0], r[1], r[2], r[1] + 1, "=")
	for r in d.get("cerrados", {}).values():
		put.call(r[0], r[1], r[2], r[3], ".")


static func add_rooms(d: Dictionary, rooms: Dictionary) -> void:
	for s in d.get("muros_falsos", []) + d.get("zonas_secretas", []):
		if s.has("sala"):
			var r: Array = s["sala"]
			rooms["%s %s" % [s["id"], s["nombre"]]] = Rect2i(r[0], r[1], r[2] - r[0], r[3] - r[1])


func setup(l: Level) -> void:
	level = l
	main = l.main


func hidden_id(foot: Vector2) -> String:
	## muro falso o zona oculta cuya sala tapada contiene ese punto ("" si ninguno): sus muebles no se ven hasta abrirla
	for s in level.data.get("muros_falsos", []) + level.data.get("zonas_secretas", []).filter(_es_oculta):
		if _px(s["sala"]).grow(1.0).has_point(foot):
			return s["id"]
	return ""


static func _es_oculta(z: Dictionary) -> bool:
	return bool(z.get("oculta", false)) and z.has("sala")


func hide_until_open(id: String, n: CanvasItem) -> void:
	n.visible = false
	_hidden.get_or_add(id, []).append(n)


func _ready() -> void:
	for s in level.data.get("muros_falsos", []):
		var w := FalseWall.new()
		w.setup(self, s)
		add_child(w)
		walls[s["id"]] = w
		main.barriers.append(w)
		_item(s, false)
	for z in level.data.get("zonas_secretas", []):
		if z["poder"] == "Apertura":
			_seal(_px(z["barrera"]))
			continue
		if z.has("barrera"):
			var b := LightBarrier.new()
			b.setup(self, _px(z["barrera"]))
			add_child(b)
			if z["poder"] == "Paso":
				_barriers.append(b)
		_item(z, not _es_oculta(z))
		if _es_oculta(z):
			_tapa(z)
	for c in level.data.get("cierres", []):
		var r := Rect2(float(c[1]) * T, float(c[2]) * T, T, float(c[3] - c[2]) * T)
		match String(c[0]):
			"barrera":
				var b := LightBarrier.new()
				b.setup(self, r)
				add_child(b)
			"reja":
				_bars(r, load(Level.KIT + "portcullis.png"))
			_:
				var n := _bars(r, load(PIEZAS + "puerta.png"))
				if c[0] == "atajo":
					_shortcuts.append([n, r])


func _tapa(z: Dictionary) -> void:
	## zona oculta: piedra a los lados del paso y, sobre el, una boca que se pierde en lo oscuro (por delante de
	## Halbert: si salta y asoma la cabeza, tampoco se ve nada)
	var s: Array = z["sala"]
	if not z.has("paso"):
		main.room.muro(Rect2i(int(s[0]), int(s[1]), int(s[2] - s[0]), int(s[3] - s[1])))
		_ocultas[z["id"]] = [z, null]
		return
	var p: Array = z["paso"]
	for lado in [[s[0], p[0]], [p[2], s[2]]]:
		if lado[1] > lado[0]:
			main.room.muro(Rect2i(int(lado[0]), int(s[1]), int(lado[1] - lado[0]), int(s[3] - s[1])))
	var r := _px(p)
	var techo := float(s[1]) * T
	var sombra := Node2D.new()
	sombra.z_index = 40
	for tramo in [[r.end.y, r.position.y + 0.4 * T, 0.0, 1.0], [r.position.y + 0.4 * T, techo, 1.0, 1.0]]:
		var q := Polygon2D.new()
		q.polygon = PackedVector2Array([Vector2(r.position.x, tramo[1]), Vector2(r.end.x, tramo[1]),
				Vector2(r.end.x, tramo[0]), Vector2(r.position.x, tramo[0])])
		var a := Color(0.03, 0.02, 0.03, tramo[2])
		var b := Color(a, tramo[3])
		q.vertex_colors = PackedColorArray([b, b, a, a])
		sombra.add_child(q)
	add_child(sombra)
	_ocultas[z["id"]] = [z, sombra]


func visita(pie: Vector2) -> void:
	## Halbert va a aparecer ahi (puerta de fondo): si es una zona oculta, se abre antes de que llegue
	for id in _ocultas.keys():
		if _px(_ocultas[id][0]["sala"]).grow(1.0).has_point(pie):
			_descubre(id, true)


func _vuelve_a_tapar(h: Vector2) -> void:
	for z in level.data.get("zonas_secretas", []):
		if _es_oculta(z) and not z.has("paso") and not _ocultas.has(z["id"]) and not _px(z["sala"]).grow(1.0).has_point(h):
			_tapa(z)
			for n in _hidden.get(z["id"], []):
				n.visible = false
			if _items.has(z["id"]):
				_items[z["id"]].visible = false


func _descubre(id: String, quiet := false) -> void:
	var z: Dictionary = _ocultas[id][0]
	var sombra: Node2D = _ocultas[id][1]
	_ocultas.erase(id)
	main.room.carve([z["sala"]], [])
	for n in _hidden.get(id, []):
		n.visible = true
	if _items.has(id):
		_items[id].visible = true
	if sombra == null:
		return
	if quiet:
		sombra.queue_free()
		return
	var tw := sombra.create_tween()
	tw.tween_property(sombra, "modulate:a", 0.0, 0.6)
	tw.tween_callback(sombra.queue_free)


func _px(r: Array) -> Rect2:
	return Rect2(Vector2(r[0], r[1]) * T, Vector2(r[2] - r[0], r[3] - r[1]) * T)


func block(r: Rect2, solid: bool) -> void:
	var a := Vector2i((r.position / T).round())
	var b := Vector2i((r.end / T).round())
	for y in range(a.y, b.y):
		for x in range(a.x, b.x):
			main.room.set_block(x, y, solid)


static func body_for(r: Rect2) -> StaticBody2D:
	var body := StaticBody2D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape2D.new()
	var sh := RectangleShape2D.new()
	sh.size = r.size
	cs.shape = sh
	cs.position = r.get_center()
	body.add_child(cs)
	return body


func _bars(r: Rect2, tex: Texture2D) -> Node2D:
	var n := Node2D.new()
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.position = Vector2(r.position.x, r.end.y - tex.get_height())
	s.z_index = 1
	n.add_child(s)
	n.add_child(body_for(r))
	add_child(n)
	block(r, true)
	return n


func _seal(r: Rect2) -> void:
	## trampilla sellada de los Fundadores: marco de luz en el suelo, cerrada
	var l := Line2D.new()
	l.points = PackedVector2Array([Vector2(r.position.x, r.position.y + 6), Vector2(r.end.x, r.position.y + 6)])
	l.width = 12.0
	l.default_color = Color(0.4, 0.7, 1.0, 0.6)
	l.material = Vfx.additive()
	l.z_index = 1
	add_child(l)
	var g := Vfx.glow_sprite(Color(0.4, 0.7, 1.0, 0.35), 200.0)
	g.position = Vector2(r.get_center().x, r.position.y)
	add_child(g)


# ---------------------------------------------------------------- objetos
static func kind_of(premio: String) -> String:
	if premio.begins_with("Fragmento de vida"):
		return "fragmento_vida"
	if premio.begins_with("Fragmento de magia"):
		return "fragmento_magia"
	return "pagina" if premio.begins_with("Página") else "carta"


func _item(s: Dictionary, shown: bool) -> void:
	var kind := kind_of(s["premio"])
	var n := Node2D.new()
	n.position = Level.feet(s["objeto"]) + Vector2(0, -56)
	n.z_index = 1
	n.set_meta("kind", kind)
	n.set_meta("y", n.position.y)
	var col := {"fragmento_vida": Color(1.0, 0.4, 0.4), "fragmento_magia": Color(0.45, 0.7, 1.0),
			"carta": Color(0.8, 0.6, 1.0), "pagina": Color(1.0, 0.85, 0.55)}[kind] as Color
	n.add_child(Vfx.glow_sprite(Color(col, 0.45), 110.0))
	var sp := Sprite2D.new()
	sp.texture = load(PIEZAS + kind + ".png")
	n.add_child(sp)
	add_child(n)
	n.visible = shown
	_items[s["id"]] = n


func _take(id: String) -> void:
	var n: Node2D = _items[id]
	_items.erase(id)
	found.append(id)
	var kind: String = n.get_meta("kind")
	Vfx.fire_burst(main.fx_parent(), n.position, 0.4, Color(1.0, 0.85, 0.6), Color.WHITE, 0.35)
	n.queue_free()
	match kind:
		"fragmento_vida":
			main.PLAYER_HP += LIFE_BONUS
			main.heal_player()
		"fragmento_magia":
			main.MAGIC.max_mana += MAGIC_BONUS
			main.heal_player()
	if main.dialogo and not main.dialogo.is_open():
		main.dialogo.start(load("res://data/dialogos/escuela.dialogue"), kind)


# ---------------------------------------------------------------- partida
func save_state() -> Dictionary:
	return {"objetos": found, "muros": walls.keys(), "ocultas": _ocultas.keys(), "atajos": _shortcuts.map(func(s): return s[1].position.x)}


func load_state(d: Dictionary) -> void:
	for id in walls.keys():
		if not id in d["muros"]:
			open_wall(walls[id], true)
	for id in _ocultas.keys():         # las partidas de antes no lo guardan: solo se da por vista la del premio cogido
		if not id in d.get("ocultas", _ocultas.keys()) or id in d["objetos"]:
			_descubre(id, true)
	for id in d["objetos"]:            # ya recogidos: su mejora va en la vida y la magia guardadas
		if _items.has(id):
			_items[id].queue_free()
			_items.erase(id)
		found.append(id)
	for s in _shortcuts.duplicate():
		if not d["atajos"].any(func(x): return absf(x - s[1].position.x) < 1.0):
			_shortcuts.erase(s)
			block(s[1], false)
			s[0].queue_free()


# ---------------------------------------------------------------- muros falsos
func open_wall(w: FalseWall, quiet := false) -> void:
	var s: Dictionary = w.spec
	walls.erase(s["id"])
	main.barriers.erase(w)
	main.room.carve([s["muro"], s["sala"]], s.get("repisas", []))
	for n in _hidden.get(s["id"], []):
		n.visible = true
	_items[s["id"]].visible = true
	if quiet:
		w.queue_free()
		return
	main.shake(12.0)
	var r := _px(s["muro"])
	for i in 14:
		var p := Vector2(randf_range(r.position.x, r.end.x), randf_range(r.position.y, r.end.y))
		dust(p, 1.6)
	w.queue_free()


func dust(at: Vector2, k := 1.0) -> void:
	for i in 3:
		var p := Polygon2D.new()   # cascotes
		var h := randf_range(5.0, 11.0) * k
		p.polygon = PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)])
		p.color = STONE.darkened(randf_range(0.0, 0.5))
		p.position = at
		p.z_index = 3
		main.fx_parent().add_child(p)
		var tw := p.create_tween().set_parallel()
		tw.tween_property(p, "position", at + Vector2(randf_range(-90, 90) * k, randf_range(60, 170)), 0.55) \
				.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tw.tween_property(p, "modulate:a", 0.0, 0.55).set_ease(Tween.EASE_IN)
		tw.chain().tween_callback(p.queue_free)


func _process(delta: float) -> void:
	_t += delta
	for id in _items:
		var n: Node2D = _items[id]
		n.position.y = float(n.get_meta("y")) + roundf(sin(_t * 2.5) * 2.0) * 4.0
	if main.player_dead:
		return
	var h: Vector2 = main.halbert.position
	_vuelve_a_tapar(h)
	for id in _ocultas.keys():
		if _ocultas[id][0].has("paso") and _px(_ocultas[id][0]["paso"]).has_point(h):
			_descubre(id)
	for id in _items.keys():
		if _items[id].visible and h.distance_to(_items[id].position + Vector2(0, 40)) < 80.0:
			_take(id)
	if main.abilities.get("paso", false):
		for b in _barriers.duplicate():
			if b.area.grow(40.0).has_point(h + Vector2(0, -40)):
				_barriers.erase(b)
				b.dissolve()
	for s in _shortcuts.duplicate():
		var r: Rect2 = s[1]
		if h.x > r.end.x and h.x < r.end.x + 110.0 and absf(h.y - r.end.y) < 70.0:
			_shortcuts.erase(s)
			block(r, false)
			s[0].queue_free()
			main.shake(6.0)
			for i in 6:
				dust(Vector2(r.get_center().x, randf_range(r.position.y, r.end.y)))


class FalseWall:
	extends Node2D
	## muro falso: para el juego es piedra (el mapa ya lo es); aqui solo la grieta que lo delata y los golpes.
	## Va en main.barriers: Projectile avisa con take_hit
	var secrets
	var spec: Dictionary
	var area: Rect2
	var _drip := 0.0

	func setup(s, d: Dictionary) -> void:
		secrets = s
		spec = d
		area = s._px(d["muro"])

	func blocks(p: Vector2) -> bool:
		return area.grow(2.0).has_point(p)

	func take_hit(dmg: float) -> void:
		if dmg >= secrets.BREAK_DAMAGE:
			secrets.open_wall(self)
			return
		for i in 4:
			secrets.dust(Vector2(randf_range(area.position.x, area.end.x), randf_range(area.position.y, area.end.y)))

	func _ready() -> void:
		z_index = 1
		# grieta en la cara que da a la sala (o en el suelo, si el muro falso es un suelo)
		var sala: Rect2 = secrets._px(spec["sala"])
		var pts := PackedVector2Array()
		if sala.position.y >= area.end.y - 1.0:
			for i in 9:
				pts.append(Vector2(area.position.x + 16.0 + i * (area.size.x - 32.0) / 8.0, area.position.y + 10.0 + (i % 2) * 22.0))
		else:
			var left: bool = sala.position.x >= area.end.x - 1.0   # la sala queda a la derecha: se llega por la izquierda
			var x := area.position.x + 24.0 if left else area.end.x - 24.0
			for i in 9:
				pts.append(Vector2(x + (12.0 if i % 2 == 0 else -12.0), area.position.y + 24.0 + i * (area.size.y - 48.0) / 8.0))
		for pair in [[10.0, Color(0.05, 0.03, 0.03, 0.9)], [3.0, Color(0.85, 0.7, 0.5, 0.35)]]:
			var l := Line2D.new()
			l.points = pts
			l.width = pair[0]
			l.default_color = pair[1]
			l.position = Vector2(0, 0) if pair[0] > 5.0 else Vector2(8, 0)
			add_child(l)

	func _process(delta: float) -> void:
		_drip -= delta   # de vez en cuando cae un poco de polvo
		if _drip <= 0.0:
			_drip = randf_range(1.6, 3.2)
			if secrets.main.halbert.position.distance_to(area.get_center()) < 1400.0:
				secrets.dust(Vector2(randf_range(area.position.x, area.end.x), area.position.y + 20.0), 0.6)


class LightBarrier:
	extends Node2D
	## barrera fina de luz de la Orden: para a Halbert y a los proyectiles
	var secrets
	var area: Rect2
	var _t := 0.0
	var _body: StaticBody2D

	func setup(s, r: Rect2) -> void:
		secrets = s
		area = r

	func _ready() -> void:
		z_index = 1
		_body = secrets.body_for(area)
		add_child(_body)
		secrets.block(area, true)
		material = Vfx.additive()
		var l := Vfx.point_light(secrets.LIGHT, 260.0, 0.5)
		l.position = area.get_center()
		add_child(l)

	func _process(delta: float) -> void:
		_t += delta
		queue_redraw()

	func _draw() -> void:
		var n := int(area.size.x / 16.0)
		for i in n:
			var a := 0.13 + 0.09 * sin(_t * 2.0 + i * 0.9)
			if i == 0 or i == n - 1:
				a = 0.55
			draw_rect(Rect2(area.position + Vector2(i * 16.0, 0), Vector2(8.0 if a > 0.5 else 16.0, area.size.y)), Color(secrets.LIGHT, a))
		for i in 6:
			var y := fposmod(area.size.y * (i / 6.0) - _t * 60.0, area.size.y)
			var x := fposmod(i * 73.0, area.size.x - 8.0)
			draw_rect(Rect2(area.position + Vector2(snappedf(x, 4.0), snappedf(y, 4.0)), Vector2(8, 8)), Color(secrets.LIGHT.lightened(0.4), 0.7))

	func dissolve() -> void:
		secrets.block(area, false)
		_body.queue_free()
		var tw := create_tween()
		tw.tween_property(self, "modulate:a", 0.0, 0.5)
		tw.tween_callback(queue_free)
