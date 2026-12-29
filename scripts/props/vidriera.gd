@tool
extends Node2D
## Vidriera de la pared del fondo (scenes/props/vidriera.tscn; dibujos: tools/artgen/pixel/vidrieras.py). La posicion
## es el centro del alfeizar, por abajo. Se elige la escena en Motivo y se arrastra como cualquier mueble.
## El vidrio va sin luces: lo enciende la luna, siempre igual, y sus colores tinen la pared y el suelo de debajo.
## Sin class_name a proposito: asi no hace falta que el editor la registre antes de jugar.

const Asa := preload("res://scripts/salas/asa.gd")
const DIBUJOS := "res://assets/props/escuela/vidriera_%s%s.png"

@export_enum("maestro", "alambique", "libro", "sello") var motivo := "maestro":
	set(v):
		motivo = v
		_pinta()


func _ready() -> void:
	_pinta()
	if Engine.is_editor_hint():
		Asa.pon(self, Rect2(-224, -672, 448, 672))


func _pinta() -> void:
	if not is_node_ready() and not is_inside_tree():
		return
	$Vidrio.texture = load(DIBUJOS % [motivo, ""])
	$Reflejo.texture = load(DIBUJOS % [motivo, "_luz"])
	$Suelo.texture = $Reflejo.texture


func datos(pie: Vector2) -> Dictionary:
	return {"motivo": motivo, "pos": [snappedf(pie.x / 64.0, 0.001), snappedf(pie.y / 64.0, 0.001)]}
