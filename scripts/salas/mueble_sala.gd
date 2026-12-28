@tool
class_name MuebleSala
extends Node2D
## Un mueble del kit (assets/props/castillo/muebles_kit.json) en una sala. La posicion es el PIE: centro de abajo,
## en el suelo. En el editor se ve su dibujo; en el juego lo monta Level como el resto del mobiliario.

const PROPS := "res://assets/props/castillo/"
const Asa := preload("res://scripts/salas/asa.gd")

static var _kit: Dictionary = {}

## pieza del kit: 1A catre, 1D cama de novicio, 2C escritorio, 4A baul... (muebles_kit.json)
@export var pieza := "1A":
	set(v):
		pieza = v
		_tex = null
		_asa()
		queue_redraw()
@export var volteado := false:
	set(v):
		volteado = v
		queue_redraw()
## el tablero sirve de repisa (solo las mesas con "tablero" en el kit)
@export var repisa := false

var _tex: Texture2D
var _k: Dictionary


func _ready() -> void:
	_asa()


static func kit() -> Dictionary:
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(PROPS + "muebles_kit.json"))["piezas"]
	return _kit


func _validate_property(p: Dictionary) -> void:
	# lista desplegable con las piezas del kit; se guarda solo su codigo (1D, 2C...)
	if p.name == "pieza" and Engine.is_editor_hint():
		p.hint = PROPERTY_HINT_ENUM_SUGGESTION
		p.hint_string = ",".join(kit().keys())


func _asa() -> void:
	if not Engine.is_editor_hint():
		return
	var t: Array = kit()[pieza]["size"] if kit().has(pieza) else [64, 64]
	Asa.pon(self, Rect2(-float(t[0]) * 0.5, -float(t[1]), float(t[0]), float(t[1])))


func valor() -> Array:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	var v: Array = [pieza, NivelEscena.num((p.x - 32.0) / 64.0), NivelEscena.num(p.y / 64.0)]
	var opts := {}
	if volteado:
		opts["flip"] = true
	if repisa:
		opts["repisa"] = true
	if not opts.is_empty():
		v.append(opts)
	return v


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	if _tex == null:
		if not kit().has(pieza):
			draw_rect(Rect2(-32, -64, 64, 64), Color(1, 0, 0, 0.6))
			return
		_k = kit()[pieza]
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
