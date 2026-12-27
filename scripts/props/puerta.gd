@tool
class_name Puerta
extends Node2D
## Puerta de madera en un marco de piedra con arco (scenes/props/puerta.tscn; dibujo: tools/artgen/pixel/puerta.py).
## Se coloca con el pie izquierdo del marco en la esquina de abajo a la izquierda del paso: ocupa 3 casillas de ancho
## y 5 de alto; la de arriba es el timpano de piedra (macizo siempre) y la hoja tapa las 4 de abajo.
## - Cerrada bloquea a Halbert, a los enemigos y a los proyectiles (cuerpo fisico y celdas de piedra en Room, como
##   las puertas de combate); abierta, nada. Nunca se vuelve a cerrar.
## - La abre Halbert con la accion de interactuar de los altares (W, F o el boton Y del mando), de pie y al lado; el
##   tirador brilla cuando puede (sin textos). Los recorridos del piloto sin "interact" la abren al pasar.
## - Su estado va en la partida guardada (Level.save_state) por su id.

const T := 64.0
const ALCANCE := 1.6 * T
const FOTOGRAMAS := 6
const DURACION := 0.4

@export var id := "puerta"
## estado al empezar la partida
@export var abierta := false:
	set(v):
		abierta = v
		if is_node_ready():
			_pinta(FOTOGRAMAS - 1 if v else 0)
@export_enum("madera") var variante := "madera"

var level: Node
var _celdas: Array[Vector2i] = []      # celdas de la hoja (bloquean cerrada) y del timpano (siempre)
var _t := -1.0
var _prev := false
@onready var _hoja: Sprite2D = $Hoja
@onready var _hueco: Sprite2D = $Hueco
@onready var _brillo: Sprite2D = $Brillo
@onready var _forma: CollisionShape2D = $Cuerpo/Forma


func _ready() -> void:
	# por el hueco abierto se ve la sala de al lado: assets/props/escuela/puerta_hueco_<id>.png (puerta.py)
	var f := "res://assets/props/escuela/puerta_hueco_%s.png" % id
	if ResourceLoader.exists(f):
		_hueco.texture = load(f)
	_pinta(FOTOGRAMAS - 1 if abierta else 0)
	_brillo.modulate.a = 0.0
	if Engine.is_editor_hint():
		return
	level = get_parent() if get_parent() is Level else null
	var c := Vector2i((position / T).round())
	for y in 5:
		for x in 3:
			_celdas.append(c + Vector2i(x, y - 5))
	_bloquea(not abierta)
	if level:
		for x in 3:
			level.main.room.set_block(c.x + x, c.y - 5, true)     # timpano


func _pinta(f: int) -> void:
	if _hoja:
		_hoja.frame = clampi(f, 0, FOTOGRAMAS - 1)


func _bloquea(si: bool) -> void:
	_forma.set_deferred("disabled", not si)
	if level:
		var c := Vector2i((position / T).round())
		for y in range(1, 5):
			level.main.room.set_block(c.x + 1, c.y - y, si)


func abre(animada := true) -> void:
	if abierta and _t < 0.0:
		return
	abierta = true
	_bloquea(false)
	if animada:
		_t = 0.0
	else:
		_pinta(FOTOGRAMAS - 1)


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or level == null:
		return
	if _t >= 0.0:
		_t += delta
		_pinta(int(_t / DURACION * FOTOGRAMAS))
		if _t >= DURACION:
			_t = -1.0
			_pinta(FOTOGRAMAS - 1)
	var main: Node = level.main
	var h: Node2D = main.halbert
	var centro := position + Vector2(1.5 * T, 0)
	var cerca: bool = not abierta and absf(h.position.x - centro.x) < ALCANCE and absf(h.position.y - position.y) < 40.0 \
			and not main.player_dead and not main.frozen and not main.input_locked and not main.dialogue_active
	_brillo.modulate.a = move_toward(_brillo.modulate.a, (0.55 + 0.3 * sin(Time.get_ticks_msec() * 0.006)) if cerca else 0.0, 3.0 * delta)
	var pulsa := _interactuar(main)
	if cerca and h.is_on_floor():
		if main.pilot != null and main.pilot.get("interact") == null:
			abre()        # pilotos antiguos: al pasar
		elif pulsa:
			abre()


func _interactuar(main: Node) -> bool:
	var d: bool
	if main.pilot:
		d = main.pilot.get("interact") == true
	else:
		d = Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_F) \
				or Input.is_joy_button_pressed(0, JOY_BUTTON_Y)
	var p := d and not _prev
	_prev = d
	return p
