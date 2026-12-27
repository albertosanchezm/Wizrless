@tool
class_name SalidaSala
extends Node2D
## Por donde se sale de la sala: un hueco en su borde (paso, barrera, puerta...) y la sala a la que lleva. La
## posicion es la casilla de arriba a la izquierda del hueco, relativa a la sala; tamano en casillas.
## Sirve para el mapa (data/mapa_escuela.json) y para el comprobador de rutas; el hueco en la roca es el "paso"
## del nivel (scenes/nivel_escuela.tscn).

const T := 64.0

@export var tamano := Vector2i(1, 4):
	set(v):
		tamano = v
		queue_redraw()
@export_enum("izquierda", "derecha", "arriba", "abajo") var lado := "derecha":
	set(v):
		lado = v
		queue_redraw()
## clave de la sala de destino ("N2 Corredor de celdas")
@export var destino := ""
## paso libre, o cerrado hasta que se abre (barrera de luz, reja, puerta...)
@export_enum("paso", "cerrado", "puerta") var clase := "paso"


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var c := Color(0.3, 1.0, 0.5, 0.8) if clase == "paso" else Color(1.0, 0.45, 0.3, 0.8)
	draw_rect(Rect2(Vector2.ZERO, Vector2(tamano) * T), c, false, 5.0)
	var f := ThemeDB.fallback_font
	draw_string(f, Vector2(4, -10), "→ " + destino, HORIZONTAL_ALIGNMENT_LEFT, -1, 32, c)
