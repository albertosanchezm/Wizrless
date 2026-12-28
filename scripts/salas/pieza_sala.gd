@tool
class_name PiezaSala
extends Node2D
## Una pieza de la escuela (assets/props/escuela/: farol, seto, tonel, horno...) en una sala. Posicion = PIE.
## `opciones` va tal cual al dato (p. ej. {"oculta": "F4"}: se ve al abrir ese muro falso).

const T := 64.0
const PIEZAS := "res://assets/props/escuela/"
const Asa := preload("res://scripts/salas/asa.gd")
const NOMBRES := "bancal,boca_tunel,boca_tunel_brocal,cenicero,farol,horno,horno_apagado,pila,pizarra,seto,tapiz,tonel"

@export var pieza := "farol":
	set(v):
		pieza = v
		_tex = null
		_asa()
		queue_redraw()
@export var opciones: Dictionary = {}

var _tex: Texture2D


func _ready() -> void:
	_asa()


func _validate_property(p: Dictionary) -> void:
	if p.name == "pieza":
		p.hint = PROPERTY_HINT_ENUM_SUGGESTION
		p.hint_string = NOMBRES


func _busca_dibujo() -> void:
	# el mismo dibujo que en el juego (Level._pieza_dibujo; los hornos son la chimenea elegida en Ajustes)
	var n := pieza
	if pieza.begins_with("horno") and Ajustes.chimenea != "":
		n = "chimenea_" + Ajustes.chimenea + ("_apagada" if pieza == "horno_apagado" else "")
	for suf in ["_v2_p1", "_v2", "_p1", "", "_1"]:
		if ResourceLoader.exists(PIEZAS + n + suf + ".png"):
			_tex = load(PIEZAS + n + suf + ".png")
			return


func _asa() -> void:
	if not Engine.is_editor_hint():
		return
	if _tex == null:
		_busca_dibujo()
	var t := _tex.get_size() if _tex else Vector2(48, 48)
	Asa.pon(self, Rect2(Vector2(-t.x * 0.5, -t.y), t))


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
		_busca_dibujo()
	if _tex == null:
		draw_rect(Rect2(-24, -48, 48, 48), Color(0.9, 0.7, 0.3, 0.6))
		draw_string(ThemeDB.fallback_font, Vector2(-24, -56), pieza, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(0.9, 0.7, 0.3))
		return
	draw_texture(_tex, Vector2(-_tex.get_width() * 0.5, -_tex.get_height()), Color(0.7, 0.66, 0.7))
