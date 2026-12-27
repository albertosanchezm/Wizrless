@tool
class_name PiezaSala
extends Node2D
## Una pieza de la escuela (assets/props/escuela/: farol, seto, tonel, horno...) en una sala. Posicion = PIE.
## `opciones` va tal cual al dato (p. ej. {"oculta": "F4"}: se ve al abrir ese muro falso).

const T := 64.0
const PIEZAS := "res://assets/props/escuela/"

@export var pieza := "farol":
	set(v):
		pieza = v
		_tex = null
		queue_redraw()
@export var opciones: Dictionary = {}

var _tex: Texture2D


func valor() -> Array:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	var v: Array = [pieza, NivelEscena.num((p.x - T * 0.5) / T), NivelEscena.num(p.y / T)]
	if not opciones.is_empty():
		v.append(opciones)
	return v


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	if _tex == null:
		for f in [PIEZAS + pieza + "_p1.png", PIEZAS + pieza + ".png", PIEZAS + pieza + "_1.png"]:
			if ResourceLoader.exists(f):
				_tex = load(f)
				break
	if _tex == null:
		draw_rect(Rect2(-24, -48, 48, 48), Color(0.9, 0.7, 0.3, 0.6))
		draw_string(ThemeDB.fallback_font, Vector2(-24, -56), pieza, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(0.9, 0.7, 0.3))
		return
	draw_texture(_tex, Vector2(-_tex.get_width() * 0.5, -_tex.get_height()), Color(0.7, 0.66, 0.7))
