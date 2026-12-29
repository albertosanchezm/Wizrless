@tool
extends Node2D
## Mascaron de leon con cano de bronce (scenes/props/mascaron.tscn; dibujo: tools/artgen/pixel/mascaron.py). La
## posicion es el centro de la cabeza. El chorro cae siempre lo mismo: para que de en el agua de la pila, el centro va
## 292 px por encima del suelo y en el eje de la pila.
## Sin class_name a proposito: asi no hace falta que el editor la registre antes de jugar.

const Asa := preload("res://scripts/salas/asa.gd")
const CUADRO := 0.09

## quitar para dejarlo seco
@export var agua := true:
	set(v):
		agua = v
		if is_inside_tree():
			$Agua.visible = v

var _t := 0.0


func _ready() -> void:
	$Agua.visible = agua
	if Engine.is_editor_hint():
		Asa.pon(self, Rect2(-112, -116, 224, 240))
		set_process(false)
	else:
		_t = fposmod(position.x, 7.0) * 0.1      # dos seguidos no van a la vez


func _process(delta: float) -> void:
	_t += delta
	$Agua.frame = int(_t / CUADRO) % 4


func datos(centro: Vector2) -> Dictionary:
	return {"pos": [snappedf(centro.x / 64.0, 0.001), snappedf(centro.y / 64.0, 0.001)], "agua": agua}
