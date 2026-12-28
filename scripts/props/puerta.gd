@tool
class_name Puerta
extends Node2D
## Puerta de madera vista de canto en el grueso del muro (scenes/props/puerta.tscn; dibujo:
## tools/artgen/pixel/puerta.py). Se coloca en la esquina de abajo a la izquierda del paso: ocupa 3 casillas de ancho
## y 5 de alto; la de arriba pasa a ser muro del nivel (el dintel) y la hoja tapa las 4 de abajo.
## - Cerrada bloquea a Halbert, a los enemigos y a los proyectiles (cuerpo fisico y celdas de piedra en Room, como
##   las puertas de combate); abierta, nada. Nunca se vuelve a cerrar.
## - Se abre con el boton de la pared (nodo Boton, se puede mover): Halbert lo pulsa con la accion de interactuar de
##   los altares (W, F o el boton Y del mando), de pie junto a el o a la hoja. Cuando puede, el boton brilla y sale la
##   tecla sobre su cabeza. Los recorridos del piloto sin "interact" la abren al pasar.
## - Su estado va en la partida guardada (Level.save_state) por su id.

const T := 64.0
const ALCANCE := 1.6 * T
const FOTOGRAMAS := 6
const DURACION := 0.4
const PULSAR := 0.15          # el boton se hunde y, tras esto, gira la hoja

@export var id := "puerta"
## estado al empezar la partida
@export var abierta := false:
	set(v):
		abierta = v
		if is_node_ready():
			_pinta(FOTOGRAMAS - 1 if v else 0)
@export_enum("madera") var variante := "madera"

var level: Node
var _t := -1.0
var _prev := false
var _pulsado := -1.0           # s hasta que la hoja empieza a girar
@onready var _hoja: Sprite2D = $Hoja
@onready var _boton: Sprite2D = $Boton
@onready var _brillo: Sprite2D = $Boton/Brillo
@onready var _tecla: Sprite2D = $Tecla
@onready var _forma: CollisionShape2D = $Cuerpo/Forma
@onready var _sonido: AudioStreamPlayer = $Sonido


func _ready() -> void:
	_pinta(FOTOGRAMAS - 1 if abierta else 0)
	_brillo.modulate.a = 0.0
	_tecla.modulate.a = 0.0
	if Engine.is_editor_hint():
		return
	level = get_parent() if get_parent() is Level else null
	if level:     # antes de _bloquea: pinta el muro de alrededor y las celdas de la hoja no llevan piedra
		level.main.room.muro(Rect2i(Vector2i((position / T).round()) + Vector2i(0, -5), Vector2i(3, 1)))   # dintel
	_bloquea(not abierta)


func _pinta(f: int) -> void:
	if _hoja:
		_hoja.frame = clampi(f, 0, FOTOGRAMAS - 1)
		_boton.frame = 1 if abierta else 0


func _bloquea(si: bool) -> void:
	_forma.set_deferred("disabled", not si)
	if level:
		var c := Vector2i((position / T).round())
		for y in range(1, 5):
			level.main.room.set_block(c.x + 1, c.y - y, si)


func abre(animada := true) -> void:
	if abierta and _t < 0.0:
		return
	if animada and _pulsado < 0.0:
		_pulsado = PULSAR
		_boton.frame = 1
		return
	_pulsado = -1.0
	abierta = true
	_bloquea(false)
	if animada:
		_t = 0.0
		_pinta(0)
		_sonido.play()   # al girar la hoja; no al cargar partida
	else:
		_pinta(FOTOGRAMAS - 1)


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or level == null:
		return
	if _pulsado >= 0.0:
		_pulsado = maxf(_pulsado - delta, 0.0)
		if _pulsado == 0.0:
			abre()
	if _t >= 0.0:
		_t += delta
		_pinta(int(_t / DURACION * FOTOGRAMAS))
		if _t >= DURACION:
			_t = -1.0
			_pinta(FOTOGRAMAS - 1)
	var main: Node = level.main
	var h: Node2D = main.halbert
	var x := h.position.x - position.x
	var junto := absf(x - 1.5 * T) < ALCANCE or absf(x - _boton.position.x) < ALCANCE
	var cerca: bool = not abierta and _pulsado < 0.0 and junto and absf(h.position.y - position.y) < 40.0 \
			and not main.player_dead and not main.frozen and not main.input_locked and not main.dialogue_active
	_brillo.modulate.a = move_toward(_brillo.modulate.a, (0.55 + 0.3 * sin(Time.get_ticks_msec() * 0.006)) if cerca else 0.0, 3.0 * delta)
	_tecla.modulate.a = move_toward(_tecla.modulate.a, 1.0 if cerca else 0.0, 6.0 * delta)
	_tecla.position = h.position - position + Vector2(0, -276.0 - 4.0 * roundf(sin(Time.get_ticks_msec() * 0.004)))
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
