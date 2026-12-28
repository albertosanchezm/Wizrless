@tool
class_name PuntoNivel
extends Node2D
## Un punto del nivel: altar, curacion, pista de escarcha, decorado, inicio, Devium, disparo... La posicion es el PIE
## (centro de la casilla, en el suelo). `clave` dice a que lista de los datos del nivel va y `forma` como se escribe:
## - punto: prefijo + [x, y] + sufijo   (altares [x, y]; decorado ["altar", x, y])
## - x: solo la columna x               (puerta_arena, disparo_arena, cerradas_al_empezar)
## - dict: el diccionario `campos` con "pos": [x, y]   (altares_padre {id, pos, accion})
## Con `unico`, la clave es ese valor y no una lista (inicio, devium).

const T := 64.0
const Asa := preload("res://scripts/salas/asa.gd")
const COLORES := {"altares": Color(0.5, 0.8, 1.0), "altares_padre": Color(0.7, 0.5, 1.0), "curaciones": Color(1.0, 0.4, 0.45),
		"inicio": Color(0.4, 1.0, 0.4), "inicio_en_arena": Color(0.4, 0.8, 0.4), "devium": Color(1.0, 0.3, 0.9)}

@export var clave := "altares":
	set(v):
		clave = v
		_asa()
		queue_redraw()
@export_enum("punto", "x", "dict") var forma := "punto"
@export var unico := false
@export var prefijo: Array = []
@export var sufijo: Array = []
@export var campos: Dictionary = {}


func _ready() -> void:
	_asa()


func _alto() -> float:
	## el decorado (altar, fuente...) se marca mas arriba: suele compartir sitio con el altar que funciona
	return 72.0 if clave == "decorado" else 0.0


func _asa() -> void:
	Asa.pon(self, Rect2(-26, -46 - _alto(), 52, 52))


func casilla() -> Vector2:
	var g := _global()
	return Vector2(NivelEscena.num((g.x - T * 0.5) / T), NivelEscena.num(g.y / T))


func _global() -> Vector2:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	return p


func valor() -> Variant:
	var c := casilla()
	match forma:
		"x":
			return c.x
		"dict":
			var d := campos.duplicate(true)
			d["pos"] = [c.x, c.y]
			return d
	return prefijo + [c.x, c.y] + sufijo


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var col: Color = COLORES.get(clave, Color(1.0, 0.85, 0.4))
	if forma == "x":
		draw_line(Vector2(0, -6 * T), Vector2(0, T), col, 4.0)
	var h := Vector2(0, -_alto())
	if h.y < 0.0:
		draw_line(Vector2.ZERO, h, col, 3.0)
	draw_colored_polygon(PackedVector2Array([h + Vector2(0, -40), h + Vector2(20, -20), h, h + Vector2(-20, -20)]), col)
	var txt := clave if prefijo.is_empty() else "%s %s" % [clave, prefijo[0]]
	draw_string(ThemeDB.fallback_font, h + Vector2(-40, -52), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, col)
