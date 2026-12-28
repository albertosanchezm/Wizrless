@tool
class_name Sala
extends Node2D
## Una sala del nivel como escena (scenes/salas/escuela/<id>.tscn), editable a mano: docs/editar_salas.md.
## La raiz es la esquina de arriba a la izquierda de la sala y va SIEMPRE en (0, 0) en su escena; su sitio en el mundo
## (1 casilla = 64) es la posicion de su copia en la escena del nivel (scenes/nivel_escuela.tscn). Sus hijos:
## - Fondo: el dibujo de la sala, solo de guia en el editor (el juego pinta el suyo).
## - Muros y Plataformas: TileMapLayer de casillas de 64; una casilla de Muros es piedra, una de Plataformas es una
##   repisa que se atraviesa desde abajo; vacia, aire. Cubren el interior de la sala (su tamano en casillas).
## - Muebles, Piezas, Puertas, Enemigos, Velas, Altares, Secretos, Salidas, Emboscada: grupos (bloqueados) con
##   los nodos que se arrastran.
## Las escenas son de Alberto: ningun generador las escribe (los generadores leen su volcado).

const T := 64.0

@export var id := "":
	set(v):
		id = v
		queue_redraw()
@export var nombre := "":
	set(v):
		nombre = v
		queue_redraw()
## planta del castillo (0 = la de la entrada; negativas, sotanos)
@export var planta := 0
@export_enum("interior", "exterior", "paso") var tipo := "interior"
@export var secreta := false
## tamano del interior en casillas
@export var tamano := Vector2i(10, 6):
	set(v):
		tamano = v
		queue_redraw()
## el fondo se mueve con parallax (solo en las salas grandes)
@export var parallax := false
@export var visible_en_mapa := true


## nombre de la sala en el juego (clave de "salas" en los datos): "<id> <nombre>"
func clave() -> String:
	return ("%s %s" % [id, nombre]).strip_edges()


## casilla de arriba a la izquierda, en el mundo (con la sala dentro de la escena del nivel)
func origen() -> Vector2i:
	return Vector2i((position / T).round())


func rect() -> Rect2i:
	return Rect2i(origen(), tamano)


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var r := Rect2(Vector2.ZERO, Vector2(tamano) * T)
	draw_rect(r, Color(1.0, 0.85, 0.3, 0.9), false, 6.0)
	var f := ThemeDB.fallback_font
	draw_string(f, Vector2(12, 52), clave(), HORIZONTAL_ALIGNMENT_LEFT, -1, 44, Color(1.0, 0.9, 0.5))
