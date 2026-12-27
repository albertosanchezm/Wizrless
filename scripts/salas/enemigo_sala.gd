@tool
class_name EnemigoSala
extends Node2D
## Un enemigo de la sala. La posicion es el PIE. `oleada` -1: esta desde el principio; 0-3: sale en esa oleada de
## la emboscada. En el editor se ve su dibujo (la escena de scenes/characters/).

const T := 64.0
const LISTAS := {"novicio": ["novicios", "oleadas"], "gato": ["gatos", "oleadas_gatos"],
		"acolito": ["acolitos", "oleadas_acolitos"], "guardia": ["guardias", "oleadas_guardias"]}

@export_enum("novicio", "gato", "acolito", "guardia") var tipo := "novicio":
	set(v):
		tipo = v
		_vista()
@export_range(-1, 3) var oleada := -1:
	set(v):
		oleada = v
		queue_redraw()
## casillas que recorre a cada lado de su sitio (0 = las del propio enemigo; el juego aun no la lee)
@export_range(0, 40) var patrulla := 0:
	set(v):
		patrulla = v
		queue_redraw()

var _dibujo: Node


func _ready() -> void:
	_vista()


func _vista() -> void:
	if not Engine.is_editor_hint() or not is_inside_tree():
		return
	if _dibujo:
		_dibujo.queue_free()
	var ruta := "res://scenes/characters/%s.tscn" % tipo
	if ResourceLoader.exists(ruta):
		_dibujo = load(ruta).instantiate()
		_dibujo.set_process(false)
		_dibujo.set_physics_process(false)
		add_child(_dibujo, false, Node.INTERNAL_MODE_FRONT)    # solo para ver: no se guarda en la escena
	queue_redraw()


func lista() -> String:
	return LISTAS[tipo][0] if oleada < 0 else LISTAS[tipo][1]


func valor() -> Array:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	return [NivelEscena.num((p.x - T * 0.5) / T), NivelEscena.num(p.y / T)]


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	if patrulla > 0:
		draw_line(Vector2(-patrulla * T, -8), Vector2(patrulla * T, -8), Color(1, 0.4, 0.3, 0.8), 4.0)
	if oleada >= 0:
		draw_string(ThemeDB.fallback_font, Vector2(-40, -150), "oleada %d" % (oleada + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color(1, 0.5, 0.3))
