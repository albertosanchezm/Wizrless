@tool
extends Node2D
## Llave que abre las puertas de fondo con ese Id en su campo Llave (scenes/props/llave.tscn). Se coge al pasar por
## encima. Se ve como todo lo que se recoge, una estrella de luz (objeto.gd): que es una llave se sabe al cogerla. La posicion es el suelo que tiene debajo: el dibujo flota un poco por encima. Lo cogido va en la partida
## guardada (Level.llaves). Sin class_name a proposito, como puerta_fondo.gd.

const T := 64.0
const Asa := preload("res://scripts/salas/asa.gd")
const Objeto := preload("res://scripts/props/objeto.gd")

@export var id := "llave"

var level: Node
var _dibujo: Node2D


func _ready() -> void:
	if Engine.is_editor_hint():
		Asa.pon(self, Rect2(-40, -88, 80, 88))
		return
	$Dibujo.queue_free()             # el de la escena es solo la guia del editor
	_dibujo = Objeto.luz()
	add_child(_dibujo)


func datos(pie: Vector2) -> Dictionary:
	return {"id": id, "pos": [snappedf(pie.x / T, 0.001), snappedf(pie.y / T, 0.001)]}


func _process(_delta: float) -> void:
	if Engine.is_editor_hint() or level == null:
		return
	_dibujo.position.y = -56.0 + roundf(sin(Time.get_ticks_msec() * 0.0025) * 2.0) * 4.0
	var main: Node = level.main
	if not main.player_dead and main.halbert.position.distance_to(position + Vector2(0, -16)) < 72.0:
		level.llaves.append(id)
		Objeto.abre(main, position + Vector2(0, -56), load("res://assets/props/escuela/llave.png"))
		level.secrets.cuenta("llave")
		queue_free()
