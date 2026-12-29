@tool
extends Node2D
## Puerta de la pared del fondo que lleva a otra sala (scenes/props/puerta_fondo.tscn; dibujo:
## tools/artgen/pixel/puerta_fondo.py). Van por parejas: cada una lleva en Destino el Id de la otra. La posicion es el
## PIE: centro de abajo, en el suelo.
## - Se usa con la accion de interactuar (W, F o el boton Y del mando), de pie delante: la hoja se abre, la pantalla
##   se funde a negro y Halbert sale por la otra.
## - Con Llave, hace falta haber cogido la llave (scenes/props/llave.tscn) de ese Id: sin ella, sobre Halbert sale el
##   dibujo de la llave en lugar de la tecla F y la hoja solo se sacude. Una vez cogida, sirve para siempre.
## Sin class_name a proposito: asi no hace falta que el editor la registre antes de jugar.

const T := 64.0
const Asa := preload("res://scripts/salas/asa.gd")
const ALCANCE := 56.0
const FOTOGRAMAS := 4
const GIRO := 0.3             # s que tarda la hoja
const FUNDIDO := 0.22

@export var id := "puerta"
## Id de la puerta por la que se sale
@export var destino := ""
## Id de la llave que la abre; vacio, no hace falta ninguna
@export var llave := ""

var level: Node
var _prev := false
var _usando := false
@onready var _hoja: Sprite2D = $Hoja
@onready var _tecla: Sprite2D = $Tecla
@onready var _falta: Sprite2D = $Falta
@onready var _sonido: AudioStreamPlayer = $Sonido


func _ready() -> void:
	_tecla.modulate.a = 0.0
	_falta.modulate.a = 0.0
	if Engine.is_editor_hint():
		Asa.pon(self, Rect2(-92, -296, 184, 296))


func datos(pie: Vector2) -> Dictionary:
	return {"id": id, "pos": [snappedf(pie.x / T, 0.001), snappedf(pie.y / T, 0.001)], "destino": destino, "llave": llave}


func abierta() -> bool:
	return llave == "" or llave in level.llaves


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or level == null:
		return
	var main: Node = level.main
	var h: Node2D = main.halbert
	var cerca: bool = not _usando and absf(h.position.x - position.x) < ALCANCE and absf(h.position.y - position.y) < 40.0 \
			and h.is_on_floor() and not main.player_dead and not main.frozen and not main.input_locked and not main.dialogue_active
	var si := abierta()
	var sobre := h.position - position + Vector2(0, -276.0 - 4.0 * roundf(sin(Time.get_ticks_msec() * 0.004)))
	for par in [[_tecla, cerca and si], [_falta, cerca and not si]]:
		par[0].modulate.a = move_toward(par[0].modulate.a, 1.0 if par[1] else 0.0, 6.0 * delta)
		if par[1]:
			par[0].position = sobre
	var pulsa := _interactuar(main)
	if cerca and pulsa:
		if si:
			_cruza(main, h)
		else:
			_sacude()


func _sacude() -> void:
	var tw := create_tween()
	for x in [4.0, -4.0, 4.0, 0.0]:
		tw.tween_property(_hoja, "position:x", x, 0.05)


func _gira(abre: bool) -> Tween:
	var tw := create_tween()
	for k in FOTOGRAMAS:
		tw.tween_callback(func(): _hoja.frame = k if abre else FOTOGRAMAS - 1 - k)
		tw.tween_interval(GIRO / FOTOGRAMAS)
	return tw


func _cruza(main: Node, h: Node2D) -> void:
	var otra: Node2D = level.puerta_fondo(destino)
	if otra == null:
		push_warning("Puerta de fondo %s: no existe su destino «%s»" % [id, destino])
		return
	_usando = true
	main.frozen = true
	_sonido.play()
	await _gira(true).finished
	var capa := CanvasLayer.new()
	capa.layer = 40
	var negro := ColorRect.new()
	negro.color = Color(0.02, 0.015, 0.02, 0.0)
	negro.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(negro)
	add_child(capa)
	var tw := create_tween()
	tw.tween_property(negro, "color:a", 1.0, FUNDIDO)
	await tw.finished
	_hoja.frame = 0
	if not main.player_dead:
		level.lleva_a(otra.position)
		otra._hoja.frame = FOTOGRAMAS - 1
	for i in 3:                       # la camara y las luces se asientan a oscuras
		await get_tree().physics_frame
	main.frozen = main.dialogue_active
	tw = create_tween()
	tw.tween_property(negro, "color:a", 0.0, FUNDIDO)
	otra._gira(false)
	await tw.finished
	capa.queue_free()
	_usando = false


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
