class_name Dialogo
extends CanvasLayer
## Cuadro de dialogo propio sobre Dialogue Manager (addons/dialogue_manager): pergamino claro con marco de madera
## y remaches de hierro, pegado al borde inferior, a resolucion de juego (dentro del SubViewport de 640x360) y con
## la letra pixel propia. A la izquierda el retrato de Halbert, a la derecha el de con quien habla; quien habla, a
## plena luz y algo adelantado, el otro atenuado. El retrato se elige en el .dialogue por personaje ("Devium: ...")
## y expresion ([#retrato=vencido]); los ojos de Halbert toman el color de su alma. Sin nombres en pantalla
## (Ajustes.dialogo_nombres).
## El texto se escribe letra a letra; Intro, Espacio, clic o A completan y pasan; Esc o B saltan el dialogo. Las
## opciones se eligen con flechas, W/S, cruceta o raton; [#mantener] pide mantener 1 s. Los pilotos automaticos
## usan este mismo camino (pasan solos y eligen con decide_key()).
## Mientras esta abierto, Halbert no se mueve ni lanza (main.frozen) y los enemigos no atacan (main.dialogue_active).
## Las frases cortas en pleno combate van como bocadillo (Vfx.speech_bubble) y no paran el juego.
## Guia: docs/dialogos.md.

signal finished(cue: String)

const WOOD := Color("5c3a1e")
const IRON := Color("2a2a30")
const PARCHMENT := Color("d9c294")
const PARCHMENT_LIGHT := Color("eedcb0")
const INK := Color("24161a")
const DIM := Color(0.42, 0.42, 0.52)
const FONT_PATH := "res://assets/ui/fuente_pixel.fnt"
const PORTRAITS := "res://assets/ui/retratos/"
const PORTRAITS_HD := "res://assets/ui/retratos_hd/"
const HD_SCALE := 3.0          # pixeles de pantalla (base 1920x1080) por pixel de juego
const HD_SIZE := Vector2(270, 330)   # hueco de cada retrato HD, en la base de 1920x1080: asoma sobre el cuadro
const FONT_SIZE := 11          # la celda de la letra pixel: escala 1
const GAME := Vector2(640, 360)
const BOX_W := 600.0           # cuadro, en pixeles de juego
const BOX_H := 84.0
const MARGIN := 4.0
const PORTRAIT := 72.0         # retratos de 72x72
const CPS := 40.0              # letras por segundo
const HOLD := 1.0              # s que hay que mantener las opciones [#mantener]
const ARM_DELAY := 0.35        # s al abrir en los que no cuenta nada (el clic que venia del combate)
const PILOT_WAIT := 0.5        # pilotos: s que esperan con la frase entera antes de pasar

static var _font: FontFile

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
var _partner := ""             # con quien habla Halbert en este dialogo (retrato de la derecha)
var _partner_expr := "normal"
var _halbert_expr := "normal"
var _pilot_t := 0.0
var _frame: Control
var _box: PanelContainer
var _sb: StyleBoxFlat
var _shown_side := ""          # retrato a la vista: "izq" (Halbert), "der" (el otro) o "" (ninguno)
var _name: Label
var _text: Label
var _opts: VBoxContainer
var _more: Label
var _left: TextureRect
var _left_eyes: TextureRect
var _right: TextureRect
var _wells: Array = []
var _hd_layer: CanvasLayer     # retratos HD: fuera del SubViewport, a la resolucion de la ventana
var _hd: Array = []            # [izquierda, ojos, derecha] (TextureRect dentro de un recorte)


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_frame = Control.new()
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.size = Vector2(BOX_W, BOX_H)
	_frame.position = Vector2(roundf((GAME.x - BOX_W) * 0.5), GAME.y - MARGIN - BOX_H)
	_frame.visible = false
	add_child(_frame)
	_box = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = PARCHMENT
	sb.border_color = WOOD
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(0)
	sb.anti_aliasing = false
	sb.content_margin_left = PORTRAIT + 12.0
	sb.content_margin_right = PORTRAIT + 12.0
	sb.content_margin_top = 7
	sb.content_margin_bottom = 4
	_box.add_theme_stylebox_override("panel", sb)
	_sb = sb
	_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	_frame.add_child(_box)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	_box.add_child(v)
	_name = _label(WOOD)
	v.add_child(_name)
	_text = _label(INK)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(BOX_W - 2.0 * (PORTRAIT + 12.0), 36)
	v.add_child(_text)
	_opts = VBoxContainer.new()
	_opts.add_theme_constant_override("separation", 0)
	v.add_child(_opts)
	_more = _label(WOOD)
	_more.text = "v"
	_more.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_more.size_flags_vertical = Control.SIZE_SHRINK_END | Control.SIZE_EXPAND
	v.add_child(_more)
	# luz del pergamino, huecos de los retratos y remaches: encima del panel, fuera del contenedor
	var hl := ColorRect.new()
	hl.color = PARCHMENT_LIGHT
	hl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hl.position = Vector2(2, 2)
	hl.size = Vector2(BOX_W - 4.0, 1)
	_frame.add_child(hl)
	for x in [6.0, BOX_W - 6.0 - PORTRAIT]:
		var well := ColorRect.new()   # hueco del retrato: pergamino algo mas oscuro con borde de madera
		well.color = WOOD
		well.mouse_filter = Control.MOUSE_FILTER_IGNORE
		well.position = Vector2(x - 1.0, 5.0)
		well.size = Vector2(PORTRAIT + 2.0, PORTRAIT + 2.0)
		_frame.add_child(well)
		_wells.append(well)
		var inner := ColorRect.new()
		inner.color = Color("c9ae7c")
		inner.mouse_filter = Control.MOUSE_FILTER_IGNORE
		inner.position = Vector2(x, 6.0)
		inner.size = Vector2(PORTRAIT, PORTRAIT)
		_frame.add_child(inner)
		_wells.append(inner)
	_left = _portrait(Vector2(6, 6))
	_left_eyes = _portrait(Vector2(6, 6))
	_right = _portrait(Vector2(BOX_W - 6.0 - PORTRAIT, 6))
	for c in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		var r := ColorRect.new()
		r.color = IRON
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		r.position = Vector2(-1.0 if c.x == 0 else BOX_W - 2.0, -1.0 if c.y == 0 else BOX_H - 2.0)
		r.size = Vector2(3, 3)
		_frame.add_child(r)


func _portrait(at: Vector2) -> TextureRect:
	var t := TextureRect.new()
	t.position = at
	t.size = Vector2(PORTRAIT, PORTRAIT)
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	t.set_meta("base", at)
	_frame.add_child(t)
	return t


static func pixel_font() -> FontFile:
	## letra pixel propia (tools/artgen/pixel/pixel_font.py): tamano 11 = x1; solo escala entera
	if _font == null:
		_font = load(FONT_PATH)   # load (no preload): asi tambien compila antes de la primera importacion
		_font.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	return _font


func _hd_build() -> void:
	## retratos en alta resolucion (Ajustes.retratos_hd): una capa por encima del SubViewport, dibujada a la
	## resolucion de la ventana con filtrado suave. Cada retrato asoma por encima del cuadro, en su lado, sin
	## pisar el texto (que empieza a PORTRAIT + 12 px del borde)
	_hd_layer = CanvasLayer.new()
	_hd_layer.layer = 21
	_hd_layer.process_mode = Node.PROCESS_MODE_ALWAYS
	main.add_child(_hd_layer)
	var box := Rect2(_frame.position * HD_SCALE, _frame.size * HD_SCALE)
	var bottom := box.end.y - 3.0 * HD_SCALE    # el busto acaba en el borde interior del cuadro
	for i in 3:
		var right := i == 2
		var clip := Control.new()   # recorta el busto en el borde de abajo del cuadro
		clip.clip_contents = true
		clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var x := box.end.x - 12.0 - HD_SIZE.x if right else box.position.x + 12.0
		clip.position = Vector2(x, bottom - HD_SIZE.y)
		clip.size = HD_SIZE
		_hd_layer.add_child(clip)
		var t := TextureRect.new()
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		t.size = HD_SIZE
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip.add_child(t)
		_hd.append(t)
	_hd_layer.visible = false


static func portrait_tex_hd(who: String, expr: String) -> Texture2D:
	var base := PORTRAITS_HD + who.to_lower()
	if ResourceLoader.exists(base + "_" + expr + ".png"):
		return load(base + "_" + expr + ".png")
	if ResourceLoader.exists(base + "_normal.png"):
		return load(base + "_normal.png")
	return null


static func portrait_tex(who: String, expr: String) -> Texture2D:
	## assets/ui/retratos/<personaje>_<expresion>.png (si no existe esa expresion, la normal)
	var base := PORTRAITS + who.to_lower()
	for p in [base + "_" + expr + ".png", base + "_normal.png"]:
		if ResourceLoader.exists(p):
			return load(p)
	return null


func _label(col: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", pixel_font())
	l.add_theme_font_size_override("font_size", FONT_SIZE)
	l.add_theme_color_override("font_color", col)
	l.add_theme_constant_override("line_spacing", 0)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func is_open() -> bool:
	return _frame.visible


func start(res: DialogueResource, cue: String, extra_states: Array = [], skippable := true, focus: Node2D = null,
		partner := "") -> void:
	## abre el dialogo en el titulo `cue`; al acabar emite finished(cue). skippable = false: Esc no lo cierra.
	## focus: quien habla en el mundo (encuadre de camara); partner: su retrato (si no, el del primer personaje)
	_skippable = skippable
	if main.camara:
		main.camara.talk_focus = focus
	estado.eleccion = ""
	_res = res
	_cue = cue
	_states = [estado] + extra_states
	_partner = partner
	_partner_expr = "normal"
	_halbert_expr = "normal"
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
	_pilot_t = 0.0
	_text.visible_characters = 0
	_sel = 0
	_hold = 0.0
	_opts.visible = false
	_more.visible = false
	var speaker := line.character
	var expr := line.get_tag_value("retrato") if line.has_tag("retrato") else ""
	if speaker == "Halbert":
		if expr != "":
			_halbert_expr = expr
	elif speaker != "":
		_partner = speaker
		if expr != "":
			_partner_expr = expr
	_set_portraits(speaker)
	for r in line.responses:
		var l := _label(INK if r.is_allowed else Color(INK, 0.35))
		l.text = "  " + r.text
		l.mouse_filter = Control.MOUSE_FILTER_STOP
		l.mouse_entered.connect(func(): _sel = _opts.get_children().find(l))
		_opts.add_child(l)


func _set_portraits(speaker: String) -> void:
	## solo se ve el retrato de quien habla: Halbert siempre a la izquierda, su interlocutor siempre a la derecha;
	## el otro no aparece. Las opciones son de Halbert (izquierda). Sin hablante (narracion): ninguno.
	## El cuadro no cambia de sitio ni de tamano: el texto ocupa el hueco del retrato que no esta.
	var halbert_talks := speaker == "Halbert" or not _line.responses.is_empty()
	var partner_talks := not halbert_talks and speaker != "" and speaker == _partner
	var side := "izq" if halbert_talks else ("der" if partner_talks else "")
	var hd := Ajustes.retratos_hd and main != null
	var pw := HD_SIZE.x / HD_SCALE if hd else PORTRAIT       # ancho que ocupa el retrato, en pixeles de juego
	_sb.content_margin_left = (pw + 12.0) if side == "izq" else 12.0
	_sb.content_margin_right = (pw + 12.0) if side == "der" else 12.0
	_text.custom_minimum_size.x = BOX_W - _sb.content_margin_left - _sb.content_margin_right
	_left.texture = portrait_tex("halbert", _halbert_expr)
	_left_eyes.texture = portrait_tex("halbert", "ojos")
	_right.texture = portrait_tex(_partner, _partner_expr) if _partner != "" else null
	for w in _wells:
		var left_well: bool = w.position.x < BOX_W * 0.5
		w.visible = not hd and ((side == "izq") if left_well else (side == "der"))
	_left.visible = not hd and side == "izq"
	_left_eyes.visible = _left.visible
	_right.visible = not hd and side == "der"
	for t in [_left, _left_eyes, _right]:
		t.modulate = Color.WHITE
		t.position = t.get_meta("base")
	if not hd:
		_shown_side = side
		return
	if _hd_layer == null:
		_hd_build()
	_hd_layer.visible = true
	_hd[0].texture = portrait_tex_hd("halbert", _halbert_expr)
	_hd[1].texture = portrait_tex_hd("halbert", "ojos")
	_hd[2].texture = portrait_tex_hd(_partner, _partner_expr) if _partner != "" else null
	# cambio de hablante: fundido corto (el que sale se va y el que entra aparece)
	var want := {0: side == "izq", 1: side == "izq", 2: side == "der"}
	for i in 3:
		var clip: Control = _hd[i].get_parent()
		var on: bool = want[i]
		if on:
			if not clip.visible or _shown_side != side:
				clip.visible = true
				clip.modulate.a = 0.0
			clip.create_tween().tween_property(clip, "modulate:a", 1.0, 0.14)
		elif clip.visible:
			var tw := clip.create_tween()
			tw.tween_property(clip, "modulate:a", 0.0, 0.1)
			tw.tween_callback(func(): clip.visible = false)
		_hd[i].modulate = Color.WHITE
		_hd[i].position = Vector2.ZERO
	_shown_side = side


func _close() -> void:
	_frame.visible = false
	_shown_side = ""
	if _hd_layer:
		_hd_layer.visible = false
		for t in _hd:
			t.get_parent().visible = false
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
	if is_instance_valid(main.halbert):   # ojos del retrato: el color del alma
		var a: Color = main.halbert.aura_color
		_left_eyes.self_modulate = Color(a.r, a.g, a.b, 1.0).lightened(0.35)
		if not _hd.is_empty():
			_hd[1].self_modulate = Color(a.r, a.g, a.b, 1.0).lightened(0.35)
	var accept := Input.is_physical_key_pressed(KEY_ENTER) or Input.is_physical_key_pressed(KEY_KP_ENTER) \
			or Input.is_physical_key_pressed(KEY_SPACE) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_A)
	var up := Input.is_physical_key_pressed(KEY_UP) or Input.is_physical_key_pressed(KEY_W) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_UP) or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) < -0.6
	var down := Input.is_physical_key_pressed(KEY_DOWN) or Input.is_physical_key_pressed(KEY_S) \
			or Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_DOWN) or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.6
	var esc := Input.is_physical_key_pressed(KEY_ESCAPE) or Input.is_joy_button_pressed(0, JOY_BUTTON_B)
	var total := _line.text.length()
	if main.pilot:
		# pilotos: el mismo camino; pasan solos con la frase entera y eligen la opcion con decide_key()
		accept = false
		if _shown >= total:
			_pilot_t += delta
			if _line.responses.is_empty():
				accept = _pilot_t > PILOT_WAIT and int(_pilot_t * 10.0) % 2 == 0
			else:
				var want: String = main.pilot.decide_key()
				var prefix: String = {"spare": "perdon", "kill": "remat"}.get(want, "?")
				for i in _line.responses.size():
					if str(_line.responses[i].text).to_lower().begins_with(prefix):
						_sel = i
						accept = true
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
		var mark := "> " if i == _sel else "  "
		var bar := ""
		if i == _sel and needs_hold:
			var k := int(clampf(_hold / HOLD, 0.0, 1.0) * 10.0)
			bar = "  [" + "|".repeat(k) + ".".repeat(10 - k) + "] mantén"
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
