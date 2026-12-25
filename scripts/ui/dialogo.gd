class_name Dialogo
extends CanvasLayer
## Cuadro de dialogo propio sobre Dialogue Manager (addons/dialogue_manager): pergamino claro con marco de madera
## y remaches de hierro, pegado abajo (arriba si taparia a alguien), a resolucion de juego y con letra pixel. El texto se escribe letra a letra; Intro, Espacio, clic o el boton A lo completan y pasan; Esc
## salta el dialogo entero (si no hay opciones). Las opciones se eligen con flechas / W S / cruceta o el raton;
## las que llevan la etiqueta [#mantener] piden mantener la tecla 1 s (no se eligen por accidente).
## Mientras esta abierto, Halbert no se mueve ni lanza (main.frozen) y los enemigos no atacan (main.dialogue_active).
## Las frases cortas en pleno combate van como bocadillo y no paran el juego: bocadillo().
## Escena: scenes/ui/dialogo.tscn (la crea main). Guia: docs/dialogos.md.

signal finished(cue: String)

const WOOD := Color("5c3a1e")
const IRON := Color("2a2a30")
const PARCHMENT := Color("d9c294")
const PARCHMENT_LIGHT := Color("eedcb0")
const INK := Color("24161a")
const FONT_PATH := "res://assets/ui/fuente_pixel.fnt"
static var _font: FontFile
const FONT_SIZE := 11          # la celda de la letra pixel: escala 1
const GAME := Vector2(640, 360)
const BOX_W := 440.0           # ancho del cuadro en pixeles de juego
const MARGIN := 4.0
const CPS := 40.0              # letras por segundo
const HOLD := 1.0              # s que hay que mantener las opciones [#mantener]
const ARM_DELAY := 0.35        # s al abrir en los que no cuenta nada (el clic que venia del combate)

var main: Node
var estado: DialogoEstado
var _res: DialogueResource
var _cue := ""
var _states: Array = []
var _line: DialogueLine
var _shown := 0.0
var _sel := 0
var _hold := 0.0
var _armed := 0.0
var _need_release := true
var _prev := {}
var _frozen_before := false
var _skippable := true
var _frame: Control
var _box: PanelContainer
var _name: Label
var _text: Label
var _opts: VBoxContainer
var _more: Label


func _ready() -> void:
	## el cuadro se pinta dentro del SubViewport de 640x360 (main lo anade a main.view): pixeles de juego enteros,
	## sin suavizado, con la letra pixel propia a escala 1 (assets/ui/fuente_pixel.fnt)
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_frame = Control.new()
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.visible = false
	add_child(_frame)
	_box = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = PARCHMENT
	sb.border_color = WOOD
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(0)
	sb.anti_aliasing = false
	sb.content_margin_left = 9
	sb.content_margin_right = 9
	sb.content_margin_top = 6
	sb.content_margin_bottom = 4
	_box.add_theme_stylebox_override("panel", sb)
	_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	_frame.add_child(_box)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	_box.add_child(v)
	_name = _label(WOOD)
	v.add_child(_name)
	_text = _label(INK)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(BOX_W - 18, 36)   # tres lineas: el cuadro no cambia de alto entre frases
	v.add_child(_text)
	_opts = VBoxContainer.new()
	_opts.add_theme_constant_override("separation", 1)
	v.add_child(_opts)
	_more = _label(WOOD)
	_more.text = "v"
	_more.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.add_child(_more)
	# luz del pergamino y remaches de hierro: encima del panel, fuera del contenedor (no los coloca el)
	var hl := ColorRect.new()
	hl.color = PARCHMENT_LIGHT
	hl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hl.set_anchors_preset(Control.PRESET_TOP_WIDE)
	hl.offset_left = 2
	hl.offset_right = -2
	hl.offset_top = 2
	hl.offset_bottom = 3
	_frame.add_child(hl)
	for c in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		var r := ColorRect.new()
		r.color = IRON
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		r.anchor_left = c.x
		r.anchor_right = c.x
		r.anchor_top = c.y
		r.anchor_bottom = c.y
		r.offset_left = -1.0 if c.x == 0 else -2.0
		r.offset_top = -1.0 if c.y == 0 else -2.0
		r.offset_right = r.offset_left + 3.0
		r.offset_bottom = r.offset_top + 3.0
		_frame.add_child(r)


static func pixel_font() -> FontFile:
	## letra pixel propia (tools/artgen/pixel/pixel_font.py): tamano 11 = x1; solo escala entera
	if _font == null:
		_font = load(FONT_PATH)   # load (no preload): asi tambien compila antes de la primera importacion
		_font.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	return _font


func _label(col: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", pixel_font())
	l.add_theme_font_size_override("font_size", FONT_SIZE)
	l.add_theme_color_override("font_color", col)
	l.add_theme_constant_override("line_spacing", 0)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _place() -> void:
	## pegado al borde inferior; arriba si abajo taparia a Halbert o a quien habla (en pixeles de juego)
	var h := ceilf(_box.get_combined_minimum_size().y)
	_frame.size = Vector2(BOX_W, h)
	var bottom_y := GAME.y - MARGIN - h
	var top := false
	var ct: Transform2D = main.view.canvas_transform
	for who in [main.halbert, main.camara.talk_focus if main.camara else null]:
		if who == null or not is_instance_valid(who):
			continue
		var feet: Vector2 = ct * who.position
		var head: Vector2 = ct * (who.position + Vector2(0, -230))
		if absf(feet.x - GAME.x * 0.5) < BOX_W * 0.5 + 8.0 and feet.y > bottom_y - 2.0 and head.y > MARGIN + h + 2.0:
			top = true
	_frame.position = Vector2(roundf((GAME.x - BOX_W) * 0.5), MARGIN if top else bottom_y)


func is_open() -> bool:
	return _frame.visible


func start(res: DialogueResource, cue: String, extra_states: Array = [], skippable := true, focus: Node2D = null) -> void:
	## abre el dialogo en el titulo `cue`; al acabar emite finished(cue). skippable = false: Esc no lo cierra
	_skippable = skippable
	if main.camara:
		main.camara.talk_focus = focus   # la camara encuadra a Halbert y a quien habla
	estado.eleccion = ""
	_res = res
	_cue = cue
	_states = [estado] + extra_states
	_frozen_before = main.frozen
	main.frozen = true
	main.dialogue_active = true
	_armed = ARM_DELAY
	_need_release = true
	_show(await _res.get_next_dialogue_line(cue, _states))


func _show(line: DialogueLine) -> void:
	_line = line
	for c in _opts.get_children():
		c.queue_free()
	if line == null:
		_close()
		return
	_frame.visible = true
	_name.visible = Ajustes.dialogo_nombres and line.character != ""
	_name.text = line.character
	_text.text = line.text
	_shown = 0.0
	_text.visible_characters = 0
	_sel = 0
	_hold = 0.0
	_opts.visible = false
	for r in line.responses:
		var l := _label(INK if r.is_allowed else Color(INK, 0.35))
		l.text = "   " + r.text
		l.mouse_filter = Control.MOUSE_FILTER_STOP
		l.mouse_entered.connect(func(): _sel = _opts.get_children().find(l))
		_opts.add_child(l)


func _close() -> void:
	_frame.visible = false
	main.dialogue_active = false
	if estado:
		estado.marcar(_cue)
	finished.emit(_cue)
	# Halbert vuelve a moverse un momento despues: la tecla que cerro el dialogo (Espacio) no le hace saltar
	await get_tree().create_timer(0.15).timeout
	if not is_open():
		main.frozen = _frozen_before


func _just(name: String, down: bool) -> bool:
	var was: bool = _prev.get(name, false)
	_prev[name] = down
	return down and not was


func _process(delta: float) -> void:
	if not _frame.visible or _line == null:
		return
	_place()
	var accept := Input.is_physical_key_pressed(KEY_ENTER) or Input.is_physical_key_pressed(KEY_KP_ENTER) \
			or Input.is_physical_key_pressed(KEY_SPACE) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_A)
	var up := Input.is_physical_key_pressed(KEY_UP) or Input.is_physical_key_pressed(KEY_W) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_UP) or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) < -0.6
	var down := Input.is_physical_key_pressed(KEY_DOWN) or Input.is_physical_key_pressed(KEY_S) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_DOWN) or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.6
	var esc := Input.is_physical_key_pressed(KEY_ESCAPE) or Input.is_joy_button_pressed(0, JOY_BUTTON_B)
	# el clic o la tecla que venia del combate no cuentan: hay que soltar todo y esperar un momento
	_armed = maxf(_armed - delta, 0.0)
	if _need_release:
		if accept or _armed > 0.0:
			_just("accept", accept)
			return
		_need_release = false
	var pressed := _just("accept", accept)
	var go_up := _just("up", up)
	var go_down := _just("down", down)
	var skip := _just("esc", esc)
	var total := _line.text.length()
	if _shown < total:
		_shown = minf(_shown + CPS * delta, total)
		_text.visible_characters = int(_shown)
		if pressed:
			_shown = total   # completa la frase
			_text.visible_characters = -1
		return
	_text.visible_characters = -1
	if _line.responses.is_empty():
		_more.visible = int(Time.get_ticks_msec() / 400) % 2 == 0
		if pressed:
			_next(_line.next_id)
		elif skip and _skippable:
			_close()   # salta el dialogo entero
		return
	_more.visible = false
	_opts.visible = true
	var n := _line.responses.size()
	if go_up:
		_sel = (_sel - 1 + n) % n
		_hold = 0.0
	if go_down:
		_sel = (_sel + 1) % n
		_hold = 0.0
	var r: DialogueResponse = _line.responses[_sel]
	var needs_hold := r.has_tag("mantener")
	if needs_hold:
		_hold = _hold + delta if accept and r.is_allowed else 0.0
	for i in n:
		var l: Label = _opts.get_child(i)
		var rr: DialogueResponse = _line.responses[i]
		var mark := "> " if i == _sel else "   "
		var bar := ""
		if i == _sel and needs_hold:
			var k := int(clampf(_hold / HOLD, 0.0, 1.0) * 10.0)
			bar = "   [" + "|".repeat(k) + ".".repeat(10 - k) + "] mantén"
		l.text = mark + rr.text + bar
	if r.is_allowed and ((needs_hold and _hold >= HOLD) or (not needs_hold and pressed)):
		_need_release = true
		_armed = ARM_DELAY
		_next(r.next_id)


func _next(id: String) -> void:
	_show(await _res.get_next_dialogue_line(id, _states))


static func line_text(res: DialogueResource, cue: String, states: Array = []) -> String:
	## texto de la primera frase de un titulo (frases sueltas: bocadillos en pleno combate)
	var l: DialogueLine = await res.get_next_dialogue_line(cue, states)
	return l.text if l else ""
