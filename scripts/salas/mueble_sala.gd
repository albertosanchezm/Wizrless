@tool
class_name MuebleSala
extends Node2D
## Un mueble del kit (assets/props/castillo/muebles_kit.json) en una sala. La posicion es el PIE: centro de abajo,
## en el suelo. En el editor se ve su dibujo; en el juego lo monta Level como el resto del mobiliario.

const PROPS := "res://assets/props/castillo/"

## pieza del kit: 1A catre, 1D cama de novicio, 2C escritorio, 4A baul... (muebles_kit.json)
@export var pieza := "1A":
	set(v):
		pieza = v
		_tex = null
		queue_redraw()
@export var volteado := false:
	set(v):
		volteado = v
		queue_redraw()
## el tablero sirve de repisa (solo las mesas con "tablero" en el kit)
@export var repisa := false

var _tex: Texture2D
var _k: Dictionary


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	if _tex == null:
		var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PROPS + "muebles_kit.json"))["piezas"]
		if not kit.has(pieza):
			draw_rect(Rect2(-32, -64, 64, 64), Color(1, 0, 0, 0.6))
			return
		_k = kit[pieza]
		var f := String(_k["file"])
		var p1 := PROPS + f.trim_suffix(".png") + "_p1.png"
		_tex = load(p1 if ResourceLoader.exists(p1) else PROPS + f)
	var w := float(_k["size"][0])
	var h := float(_k["size"][1])
	var fr := int(_k.get("frames", 1))
	var src := Rect2(0, 0, _tex.get_width() / float(fr), _tex.get_height())
	var dst := Rect2(-w * 0.5, -h, w, h)
	if volteado:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
	draw_texture_rect_region(_tex, dst, src, Color(0.7, 0.66, 0.7))
	draw_set_transform(Vector2.ZERO)
