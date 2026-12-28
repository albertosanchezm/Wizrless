@tool
class_name ZonaNivel
extends Node2D
## Un rectangulo del nivel en casillas: paso, solido, repisa, cielo abierto, hueco cerrado, puerta de combate,
## cierre, zona de dialogo, emboscada... La posicion es la esquina de arriba a la izquierda; `tamano` en casillas.
## `clave` dice a que dato va y `forma` como se escribe:
## - rect: prefijo + [x0, y0, x1, y1] + sufijo   (pasos, solidos, cielo_abierto, grieta, solido_fuente)
## - repisa: [x0, y, x1]                         (repisas, repisas_patio: una casilla de alto)
## - columna: prefijo + [x, y0, y1]              (puertas_combate [x, y0, y1]; cierres ["reja", x, y0, y1])
## - dict_rect / dict_xywh: `campos` con `campo` = [x0, y0, x1, y1] o [x, y, ancho, alto]   (emboscada, dialogos)
## Con `nombre`, la clave es un diccionario nombre -> valor (cerrados). Con `unico`, un solo valor (cielo_abierto).

const T := 64.0
const Asa := preload("res://scripts/salas/asa.gd")

@export var clave := "pasos":
	set(v):
		clave = v
		_asa()
		queue_redraw()
@export var nombre := "":
	set(v):
		nombre = v
		_asa()
		queue_redraw()
@export var tamano := Vector2i(1, 1):
	set(v):
		tamano = v
		queue_redraw()
@export_enum("rect", "repisa", "columna", "dict_rect", "dict_xywh") var forma := "rect"
@export var unico := false
## no esta en el juego: el hueco sigue siendo muro y no se ve (biblioteca, hasta que se monte)
@export var oculto := false:
	set(v):
		oculto = v
		_asa()
		queue_redraw()
@export var prefijo: Array = []
@export var sufijo: Array = []
@export var campos: Dictionary = {}
@export var campo := "zona"


func _ready() -> void:
	_asa()


func _texto() -> String:
	return clave + (" " + nombre if nombre != "" else "") + (" " + str(prefijo[0]) if not prefijo.is_empty() else "") + (" (oculto)" if oculto else "")


func _asa() -> void:
	## se coge por la etiqueta, para que el rectangulo no tape lo que hay dentro
	Asa.pon(self, Asa.mide(_texto(), Vector2.ZERO, 24))


func origen() -> Vector2:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	return Vector2(NivelEscena.num(p.x / T), NivelEscena.num(p.y / T))


func valor() -> Variant:
	var o := origen()
	var x1 := NivelEscena.num(o.x + tamano.x)
	var y1 := NivelEscena.num(o.y + tamano.y)
	match forma:
		"repisa":
			return [o.x, o.y, x1]
		"columna":
			return prefijo + [o.x, o.y, y1] + sufijo
		"dict_rect", "dict_xywh":
			var d := campos.duplicate(true)
			d[campo] = [o.x, o.y, x1, y1] if forma == "dict_rect" else [o.x, o.y, float(tamano.x), float(tamano.y)]
			return d
	return prefijo + [o.x, o.y, x1, y1] + sufijo


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var col := Color(0.3, 0.8, 1.0, 0.9)
	match clave:
		"solidos", "solido_fuente":
			col = Color(0.8, 0.6, 0.4, 0.9)
		"repisas", "repisas_patio":
			col = Color(0.9, 0.9, 0.3, 0.9)
		"cerrados", "cierres":
			col = Color(1.0, 0.45, 0.3, 0.9)
		"puertas_combate", "emboscada":
			col = Color(1.0, 0.2, 0.2, 0.9)
		"dialogos":
			col = Color(0.8, 0.8, 1.0, 0.9)
	var r := Rect2(Vector2.ZERO, Vector2(tamano) * T)
	draw_rect(r, Color(col, 0.12))
	draw_rect(r, col, false, 4.0)
	Asa.etiqueta(self, _texto(), Vector2.ZERO, 24, col)
