@tool
class_name SecretoSala
extends Node2D
## Un muro falso (F1-F5) o una zona secreta (Z1-Z6). `datos` es su ficha (id, nombre, premio, poder...) con las
## casillas RELATIVAS a este nodo: al arrastrarlo se mueve entero. Rectangulos [x0, y0, x1, y1]: muro, sala, paso,
## barrera; punto [x, y]: objeto; repisas [[x0, y, x1], ...]. La posicion del nodo es una casilla exacta.

const T := 64.0
const Asa := preload("res://scripts/salas/asa.gd")
const RECTS := ["muro", "sala", "paso", "barrera"]

@export_enum("muros_falsos", "zonas_secretas") var clave := "muros_falsos"
@export var datos: Dictionary = {}:
	set(v):
		datos = v
		_asa()
		queue_redraw()


func _ready() -> void:
	_asa()


func _texto() -> String:
	return "%s %s" % [datos.get("id", ""), datos.get("nombre", "")]


func _asa() -> void:
	Asa.pon(self, Asa.mide(_texto(), Vector2(0, -42), 28))


func origen() -> Vector2:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	return Vector2(NivelEscena.num(p.x / T), NivelEscena.num(p.y / T))


static func mueve(d: Dictionary, o: Vector2) -> Dictionary:
	## la ficha con las casillas desplazadas en o (absolutas -> relativas con -o, y al reves)
	var r := d.duplicate(true)
	for k in RECTS:
		if r.has(k):
			var a: Array = r[k]
			r[k] = [NivelEscena.num(a[0] + o.x), NivelEscena.num(a[1] + o.y), NivelEscena.num(a[2] + o.x), NivelEscena.num(a[3] + o.y)]
	if r.has("objeto"):
		r["objeto"] = [NivelEscena.num(r["objeto"][0] + o.x), NivelEscena.num(r["objeto"][1] + o.y)]
	if r.has("repisas"):
		r["repisas"] = r["repisas"].map(func(a): return [NivelEscena.num(a[0] + o.x), NivelEscena.num(a[1] + o.y), NivelEscena.num(a[2] + o.x)])
	return r


func valor() -> Dictionary:
	return mueve(datos, origen())


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var col := Color(0.9, 0.4, 1.0, 0.9)
	for k in RECTS:
		if datos.has(k):
			var a: Array = datos[k]
			var r := Rect2(Vector2(a[0], a[1]) * T, Vector2(a[2] - a[0], a[3] - a[1]) * T)
			draw_rect(r, Color(col, 0.1))
			draw_rect(r, col, false, 4.0)
	for a in datos.get("repisas", []):
		draw_line(Vector2(a[0], a[1]) * T, Vector2(a[2], a[1]) * T, col, 8.0)
	if datos.has("objeto"):
		var o := Vector2(datos["objeto"][0] + 0.5, datos["objeto"][1]) * T
		draw_circle(o + Vector2(0, -24), 18, col)
	Asa.etiqueta(self, _texto(), Vector2(0, -42), 28, col)
