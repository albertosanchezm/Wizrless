@tool
class_name Vela
extends Node2D
## Una vela, para colocarla a mano en el grupo Velas de su sala, scenes/salas/escuela/<id>.tscn (guia: docs/editar_velas.md).
## La posicion es el PIE de la pieza (abajo, en el centro), en pixeles de juego; se ajusta sola al pixel entero.
## En el editor se ve lo solido y una llama de muestra (con su alcance al seleccionarla); en el juego Room lee estos
## datos (datos()) y pone el sprite y la llama de particulas con su luz: lo que ves aqui cae en el mismo pixel.

## pieza: vela de pared (brazo de hierro), vela de mesa, candelero de pie, candelabro de tres brazos o cirio
@export_enum("pared", "mesa", "pie", "candelabro", "cirio") var tipo := "pared":
	set(v):
		tipo = v
		_refresca()
## hacia donde sale el brazo o el cuerpo de la pieza (la placa de la vela de pared queda al otro lado)
@export_enum("derecha", "izquierda") var mirando := "derecha":
	set(v):
		mirando = v
		_refresca()
## tamano de la llama (1 = el de su tipo)
@export_range(0.3, 3.0, 0.05) var tamano := 1.0:
	set(v):
		tamano = v
		queue_redraw()
## si da luz o solo se ve la llama
@export var luz := true:
	set(v):
		luz = v
		queue_redraw()
## alcance de la luz en pixeles de juego; 0 = el de su tipo
@export_range(0, 400, 1, "suffix:px") var alcance := 0:
	set(v):
		alcance = v
		queue_redraw()
## intensidad de la luz; 0 = la de su tipo
@export_range(0.0, 3.0, 0.05) var intensidad := 0.0

## por tipo: sprite solido (x4), mechas desde el pie (unidades de mundo, 4 por pixel), tamano de llama, alcance (px)
## e intensidad de la luz (repartida entre sus llamas), y capa
const TIPOS := {
	"pared": {"textura": "res://assets/props/velas/pared.png", "mechas": [Vector2(6, -66)], "llama": 1.0,
			"alcance": 140.0, "intensidad": 0.85, "z": -12},
	"mesa": {"textura": "res://assets/props/velas/mesa.png", "mechas": [Vector2(-6, -42)], "llama": 0.8,
			"alcance": 100.0, "intensidad": 0.6, "z": -9},
	"pie": {"textura": "res://assets/props/velas/pie.png", "mechas": [Vector2(-2, -170)], "llama": 1.0,
			"alcance": 190.0, "intensidad": 0.95, "z": -9},
	"candelabro": {"textura": "res://assets/props/castillo/5A_solido.png",
			"mechas": [Vector2(-44, -224), Vector2(0, -232), Vector2(44, -224)], "llama": 0.8,
			"alcance": 150.0, "intensidad": 0.9, "z": -9},
	"cirio": {"textura": "res://assets/props/castillo/5B_solido.png", "mechas": [Vector2(0, -204)], "llama": 1.3,
			"alcance": 160.0, "intensidad": 0.7, "z": -9},
}

const Asa := preload("res://scripts/salas/asa.gd")

var _solido: Sprite2D


func datos() -> Dictionary:
	## lo que el juego necesita, en unidades de mundo y relativo al pie: textura, volteo, mechas, llama y luz
	var t: Dictionary = TIPOS.get(tipo, TIPOS["pared"])
	var flip := mirando == "izquierda"
	var mechas: Array = []
	for m in t["mechas"]:
		mechas.append(Vector2(-m.x if flip else m.x, m.y))
	var n := float(mechas.size())
	var energia := (intensidad if intensidad > 0.0 else float(t["intensidad"])) if luz else 0.0
	return {"textura": String(t["textura"]), "flip": flip, "mechas": mechas, "z": int(t["z"]),
			"llama": float(t["llama"]) * tamano, "energia": energia / n,
			"radio": (float(alcance) if alcance > 0 else float(t["alcance"])) * 4.0}


func _ready() -> void:
	if not Engine.is_editor_hint():
		return
	set_notify_local_transform(true)
	_solido = Sprite2D.new()
	_solido.centered = false
	_solido.scale = Vector2(0.25, 0.25)      # sprites guardados x4: dentro de la escena 1 unidad = 1 pixel de juego
	_solido.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_solido.show_behind_parent = true
	add_child(_solido, false, Node.INTERNAL_MODE_FRONT)
	var sel = Engine.get_singleton("EditorInterface").get_selection() if Engine.has_singleton("EditorInterface") else null
	if sel:
		sel.selection_changed.connect(queue_redraw)
	_refresca()


func _notification(what: int) -> void:
	if what == NOTIFICATION_LOCAL_TRANSFORM_CHANGED and Engine.is_editor_hint():
		var p := position.round()                 # siempre al pixel entero
		if p != position:
			position = p
		if rotation != 0.0 or scale != Vector2.ONE:
			rotation = 0.0
			scale = Vector2.ONE


func _refresca() -> void:
	if _solido == null:
		return
	var d := datos()
	var tex: Texture2D = load(d["textura"])
	_solido.texture = tex
	_solido.flip_h = d["flip"]
	_solido.position = Vector2(-tex.get_width() * 0.125, -tex.get_height() * 0.25)
	# el editor solo coge con el raton lo que tiene rectangulo: el dibujo y, encima, la llama
	Asa.pon(self, Rect2(_solido.position - Vector2(3, 8), tex.get_size() * 0.25 + Vector2(6, 9)))
	z_index = int(d["z"]) + 20               # por encima de la referencia de la escena
	queue_redraw()


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var d := datos()
	for m in d["mechas"]:
		var c: Vector2 = m / 4.0
		var s := float(d["llama"])
		draw_colored_polygon(PackedVector2Array([c + Vector2(-1.5, 0) * s, c + Vector2(0, -6) * s,
				c + Vector2(1.5, 0) * s, c + Vector2(0, 1) * s]), Color(1.0, 0.7, 0.3, 0.95))
		draw_circle(c + Vector2(0, -1.5) * s, 0.8 * s, Color(1, 0.95, 0.8))
	var sel = Engine.get_singleton("EditorInterface").get_selection() if Engine.has_singleton("EditorInterface") else null
	if sel and sel.get_selected_nodes().has(self):
		var c0: Vector2 = d["mechas"][0] / 4.0
		if luz:
			draw_arc(c0, float(d["radio"]) / 4.0, 0, TAU, 64, Color(1, 0.85, 0.4, 0.5), -1.0)
		draw_line(Vector2(-3, 0), Vector2(3, 0), Color(0.3, 1, 0.4), -1.0)       # el pie
