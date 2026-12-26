extends CanvasLayer
## HUD de combate: vida y estados de Halbert (arriba a la izquierda) y oleada, armas equipadas con sus ataques
## (icono, tecla, enfriamiento, color de rama), barra de Alma (depuracion), rotulos de reaccion y de oleada,
## pantalla de muerte y grimorio (Tab).

## hechizos arriba a la derecha: fila de iconos (72 px) con su nombre debajo y el modo de armas
const SLOTS_TOP := 14
const SLOTS_RIGHT := 16
const BRANCH_NAMES := {&"novicio": "sin rama", &"sal": "Sal", &"aurum": "Áurum", &"azufre": "Azufre"}

var main: Node
var bar_root: Control
var soul_bar: _Soul
var banner: Label
var grimoire: PanelContainer
var grimoire_list: VBoxContainer
var mode_label: Label
var slots := []        # [{attack, slot}]
var health: _Bar
var mana_bar: _Bar
var status_label: Label
var wave_label: Label
var wave_banner: Label
var death: ColorRect
var death_label: Label


func _ready() -> void:
	bar_root = Control.new()
	bar_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	bar_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bar_root)
	var hint := Label.new()
	hint.text = "A/D: correr   Espacio: saltar (S + Espacio: bajar de la repisa)   Ratón: apuntar   1-4: equipar las armas conseguidas (máx. 2)   1 arma: clic izq./der.   2 armas: clic izq./der. básicos, Q/E potentes   R: reiniciar   Tab: grimorio   RePag/AvPag: alma ±10 (F3: valor)"
	hint.add_theme_font_size_override("font_size", 13)
	hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.5))
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hint.anchor_top = 1.0
	hint.anchor_bottom = 1.0
	hint.offset_left = 12
	hint.offset_right = 512
	hint.offset_top = -86
	hint.offset_bottom = -6
	hint.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	hint.visible = Ajustes.texto_ayuda
	add_child(hint)   # abajo a la izquierda: arriba quedan vida y magia (izq.) y los hechizos (der.)
	mode_label = Label.new()
	mode_label.add_theme_font_size_override("font_size", 15)
	mode_label.add_theme_color_override("font_color", Color(1, 1, 1, 0.8))
	mode_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	mode_label.add_theme_constant_override("outline_size", 5)
	mode_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	mode_label.anchor_left = 1.0
	mode_label.anchor_right = 1.0
	mode_label.offset_left = -416
	mode_label.offset_right = -16
	mode_label.offset_top = SLOTS_TOP + 94
	mode_label.offset_bottom = SLOTS_TOP + 114
	mode_label.visible = Ajustes.texto_armas
	add_child(mode_label)
	soul_bar = _Soul.new()
	soul_bar.anchor_left = 0.5
	soul_bar.anchor_right = 0.5
	soul_bar.offset_left = -110
	soul_bar.offset_right = 110
	soul_bar.offset_top = 30
	soul_bar.offset_bottom = 52
	soul_bar.visible = false  # el Alma se ve en el aura y los ojos de Halbert; F3 muestra el valor (depuracion)
	add_child(soul_bar)
	banner = Label.new()
	banner.add_theme_font_size_override("font_size", 64)
	banner.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	banner.add_theme_constant_override("outline_size", 14)
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.anchor_left = 0.5
	banner.anchor_right = 0.5
	banner.offset_left = -400
	banner.offset_right = 400
	banner.offset_top = 78
	banner.offset_bottom = 160
	banner.pivot_offset = Vector2(400, 40)
	banner.modulate.a = 0.0
	add_child(banner)
	health = _Bar.new()
	health.text = ""
	health.position = Vector2(16, 16)
	health.size = Vector2(300, 26)
	add_child(health)
	mana_bar = _Bar.new()   # mismo componente que la vida, en azul
	mana_bar.color = Color(0.13, 0.33, 0.85)
	mana_bar.low_color = mana_bar.color
	mana_bar.trail_color = Color(0.6, 0.76, 1.0, 0.8)
	mana_bar.text = ""
	mana_bar.position = Vector2(16, 50)
	mana_bar.size = Vector2(300, 26)
	add_child(mana_bar)
	status_label = Label.new()
	status_label.position = Vector2(16, 84)
	status_label.add_theme_font_size_override("font_size", 16)
	status_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	status_label.add_theme_constant_override("outline_size", 5)
	status_label.visible = Ajustes.texto_estados
	add_child(status_label)
	wave_label = Label.new()
	wave_label.position = Vector2(16, 108)
	wave_label.add_theme_font_size_override("font_size", 15)
	wave_label.add_theme_color_override("font_color", Color(0.95, 0.88, 0.72, 0.85))
	wave_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	wave_label.add_theme_constant_override("outline_size", 5)
	wave_label.visible = Ajustes.texto_sala
	add_child(wave_label)
	wave_banner = Label.new()
	wave_banner.add_theme_font_size_override("font_size", 46)
	wave_banner.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	wave_banner.add_theme_constant_override("outline_size", 12)
	wave_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	wave_banner.anchor_left = 0.5
	wave_banner.anchor_right = 0.5
	wave_banner.anchor_top = 0.5
	wave_banner.anchor_bottom = 0.5
	wave_banner.offset_left = -400
	wave_banner.offset_right = 400
	wave_banner.offset_top = -220
	wave_banner.offset_bottom = -160
	wave_banner.modulate.a = 0.0
	add_child(wave_banner)
	death = ColorRect.new()
	death.set_anchors_preset(Control.PRESET_FULL_RECT)
	death.color = Color(0.03, 0.0, 0.0, 0.0)
	death.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(death)
	death_label = Label.new()
	death_label.text = "Halbert ha caído"
	death_label.visible = Ajustes.texto_muerte
	death_label.add_theme_font_size_override("font_size", 72)
	death_label.add_theme_color_override("font_color", Color(0.85, 0.2, 0.18))
	death_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	death_label.add_theme_constant_override("outline_size", 14)
	death_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	death_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	death_label.set_anchors_preset(Control.PRESET_FULL_RECT)
	death_label.modulate.a = 0.0
	add_child(death_label)
	_build_grimoire()


# ---------------------------------------------------------------- jefe, decision y cierre de nivel
var boss_bar: _BossBar
var hint_label: Label
var decision: Control
var _dec_bars := []
var dark: ColorRect
var center_label: Label
var end_panel: Control


func _ui_label(size: int, col: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 6)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _ensure_boss_ui() -> void:
	if boss_bar:
		return
	dark = ColorRect.new()
	dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	dark.color = Color(0.0, 0.0, 0.02, 0.0)
	dark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dark)
	move_child(dark, 0)
	boss_bar = _BossBar.new()
	boss_bar.anchor_left = 0.5
	boss_bar.anchor_right = 0.5
	boss_bar.anchor_top = 1.0
	boss_bar.anchor_bottom = 1.0
	boss_bar.offset_left = -640
	boss_bar.offset_right = 640
	boss_bar.offset_top = -26
	boss_bar.offset_bottom = -12
	boss_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	boss_bar.visible = false
	add_child(boss_bar)
	hint_label = _ui_label(16, Color(1, 1, 1, 0.75))
	hint_label.anchor_left = 1.0
	hint_label.anchor_right = 1.0
	hint_label.offset_left = -260
	hint_label.offset_right = -16
	hint_label.offset_top = SLOTS_TOP + 120   # bajo los hechizos
	hint_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	hint_label.visible = Ajustes.texto_avisos_jefe
	add_child(hint_label)
	decision = HBoxContainer.new()
	decision.anchor_left = 0.5
	decision.anchor_right = 0.5
	decision.anchor_top = 0.5
	decision.anchor_bottom = 0.5
	decision.offset_left = -330
	decision.offset_right = 330
	decision.offset_top = -250
	decision.offset_bottom = -170
	decision.add_theme_constant_override("separation", 60)
	decision.visible = false
	add_child(decision)
	for t in [["Q", "Perdonar", Color(0.6, 0.85, 1.0)], ["E", "Rematar", Color(1.0, 0.45, 0.4)]]:
		var b := _HoldBox.new()
		b.key = t[0]
		b.text = t[1]
		b.color = t[2]
		b.custom_minimum_size = Vector2(270, 74)
		decision.add_child(b)
		_dec_bars.append(b)
	center_label = _ui_label(64, Color(0.9, 0.95, 1.0))
	center_label.set_anchors_preset(Control.PRESET_FULL_RECT)
	center_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	center_label.modulate.a = 0.0
	add_child(center_label)


func show_boss(boss_name: String, _mark := 0.0) -> void:
	_ensure_boss_ui()
	boss_bar.boss_name = boss_name if Ajustes.nombre_jefe else ""
	boss_bar.visible = true
	boss_bar.reset()


func set_boss(frac: float) -> void:
	if boss_bar and not is_equal_approx(boss_bar.value, frac):
		boss_bar.set_value(frac)


func hide_boss() -> void:
	if boss_bar:
		boss_bar.visible = false


func show_hint(text: String) -> void:
	_ensure_boss_ui()
	hint_label.text = text


func show_decision(on: bool, spare := 0.0, kill := 0.0) -> void:
	_ensure_boss_ui()
	decision.visible = on
	if on:
		_dec_bars[0].frac = spare
		_dec_bars[1].frac = kill
		for b in _dec_bars:
			b.queue_redraw()


func darken(alpha: float, t_in: float, hold: float) -> void:
	_ensure_boss_ui()
	var tw := create_tween()
	tw.tween_property(dark, "color:a", alpha, t_in)
	tw.tween_interval(hold)
	tw.tween_property(dark, "color:a", 0.0, 1.0)


func show_center_text(text: String, hold: float) -> void:
	_ensure_boss_ui()
	center_label.text = text
	var tw := create_tween()
	tw.tween_property(center_label, "modulate:a", 1.0, 0.3)
	tw.tween_interval(hold)
	tw.tween_property(center_label, "modulate:a", 0.0, 0.6)


func show_level_end(title: String, lines: Array) -> void:
	_ensure_boss_ui()
	end_panel = ColorRect.new()
	end_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	end_panel.color = Color(0.02, 0.03, 0.06, 0.0)
	end_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(end_panel)
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.offset_left = -400
	box.offset_right = 400
	box.offset_top = -120
	box.offset_bottom = 120
	box.add_theme_constant_override("separation", 14)
	end_panel.add_child(box)
	var t := _ui_label(48, Color(0.95, 0.88, 0.72))
	t.text = title
	box.add_child(t)
	if not Ajustes.texto_resumen:
		t.text = "R: volver a empezar"   # lo minimo para seguir
		lines = []
	for l in lines:
		var ll := _ui_label(24, Color(0.85, 0.9, 1.0))
		ll.text = l
		box.add_child(ll)
	box.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(end_panel, "color:a", 0.92, 1.2)
	tw.tween_property(box, "modulate:a", 1.0, 0.6)


class _BossBar:
	extends Control
	## vida del jefe: linea roja larga y fina, sin marco. Al quitarle vida, el tramo perdido queda un momento en
	## marfil y luego se recoge hacia el rojo; en reposo queda solo la punta. El hueco es un velo oscuro
	const H := 14.0
	const TIP := 6.0             # punta de marfil en reposo (px)
	const TRAIL_WAIT := 0.45     # s que aguanta el tramo perdido tras el ultimo golpe
	const TRAIL_SPEED := 0.22    # fraccion de la barra por segundo
	var boss_name := ""
	var value := 1.0
	var trail := 1.0
	var _wait := 0.0

	func reset() -> void:
		value = 1.0
		trail = 1.0
		_wait = 0.0
		modulate.a = 0.0
		create_tween().tween_property(self, "modulate:a", 1.0, 0.6)
		queue_redraw()

	func set_value(v: float) -> void:
		v = clampf(v, 0.0, 1.0)
		if v < value:
			_wait = TRAIL_WAIT
		value = v
		trail = maxf(trail, v)
		queue_redraw()

	func _process(delta: float) -> void:
		if not visible or trail <= value:
			return
		_wait -= delta
		if _wait <= 0.0:
			trail = move_toward(trail, value, TRAIL_SPEED * (3.0 if value <= 0.0 else 1.0) * delta)
			queue_redraw()
			if trail <= 0.0:
				create_tween().tween_property(self, "modulate:a", 0.0, 0.4)   # derrotado: no tapa la decision

	func _band(x0: float, x1: float, y0: float, y1: float, top: Color, bottom: Color) -> void:
		if x1 > x0:
			draw_polygon([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)],
					[top, top, bottom, bottom])

	func _draw() -> void:
		var w := size.x
		if boss_name != "":
			var font := ThemeDB.fallback_font
			draw_string(font, Vector2(-8, -12), boss_name, HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Color(0, 0, 0, 0.6))
			draw_string(font, Vector2(-10, -14), boss_name, HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Color(0.88, 0.89, 0.92))
		# sombra suave alrededor, para que se lea sobre cualquier fondo
		_band(-2, w + 2, -7, 0, Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.55))
		_band(-2, w + 2, H, H + 7, Color(0, 0, 0, 0.55), Color(0, 0, 0, 0.0))
		# hueco: velo oscuro con un filo claro abajo y un remate a la derecha
		_band(0, w, 0, H, Color(0.03, 0.02, 0.04, 0.86), Color(0.1, 0.08, 0.09, 0.86))
		draw_rect(Rect2(0, H - 1, w, 1), Color(0.55, 0.48, 0.45, 0.45))
		draw_rect(Rect2(w - 2, -1, 2, H + 2), Color(0.5, 0.44, 0.42, 0.55))
		# vida
		var x := w * value
		_band(0, x, 0, H * 0.4, Color(0.4, 0.03, 0.06), Color(0.66, 0.03, 0.06))
		_band(0, x, H * 0.4, H, Color(0.66, 0.03, 0.06), Color(0.24, 0.01, 0.03))
		# tramo recien perdido, o la punta
		if value > 0.0 or trail > 0.0:
			var x1 := minf(maxf(w * trail, x + (TIP if value > 0.0 else 0.0)), w)
			var x0 := minf(x, w - TIP) if value > 0.0 else 0.0
			_band(x0, x1, -1, H * 0.45, Color(0.72, 0.7, 0.68), Color(0.93, 0.91, 0.86))
			_band(x0, x1, H * 0.45, H + 1, Color(0.93, 0.91, 0.86), Color(0.58, 0.55, 0.53))


class _HoldBox:
	extends Control
	var key := ""
	var text := ""
	var color := Color.WHITE
	var frac := 0.0

	func _draw() -> void:
		var font := ThemeDB.fallback_font
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.7))
		draw_rect(Rect2(Vector2.ZERO, Vector2(size.x * clampf(frac, 0.0, 1.0), size.y)), Color(color, 0.45))
		draw_rect(Rect2(Vector2.ZERO, size), Color(color, 0.9), false, 2.0)
		var s := "Mantén %s: %s" % [key, text]
		draw_string(font, Vector2(0, size.y * 0.5 + 9), s, HORIZONTAL_ALIGNMENT_CENTER, size.x, 26, Color(1, 1, 1, 0.95))


func set_health(hp: float, max_hp: float) -> void:
	health.target = hp / max_hp
	health.text = "%s  %d / %d" % ["Halbert" if Ajustes.mostrar_nombres else "Vida", int(ceil(hp)), int(max_hp)] \
			if Ajustes.texto_barras else ""
	health.queue_redraw()


func pulse_slots() -> void:
	## arma nueva (la Sal de Devium): sus iconos aparecen con un destello, sin texto
	for e in slots:
		var s: Control = e["slot"]
		s.pivot_offset = Vector2(36, 36)
		s.scale = Vector2.ONE * 1.6
		s.modulate = Color(2.0, 2.0, 2.0)
		var tw := s.create_tween().set_parallel()
		tw.tween_property(s, "scale", Vector2.ONE, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(s, "modulate", Color.WHITE, 0.9)


func set_mana(v: float, max_v: float, exhausted := false, recover_at := 0.0, regen := false) -> void:
	mana_bar.target = v / max_v
	mana_bar.dim = exhausted
	mana_bar.mark = recover_at if exhausted else -1.0
	mana_bar.regen = regen
	mana_bar.text = "Magia  %d / %d" % [int(floor(v)), int(max_v)] if Ajustes.texto_barras else ""


func mana_short() -> void:
	## sin magia suficiente para el hechizo: la barra parpadea y se sacude
	mana_bar.flash = 0.45
	mana_bar.shake = 0.25


func mana_exhausted() -> void:
	mana_bar.shake = 0.3


func mana_recovered() -> void:
	## vuelve a poder lanzar: destello de la barra
	mana_bar.glint = 0.35


func cast_denied(id: StringName, no_mana: bool) -> void:
	for e in slots:
		if e["attack"].id == id:
			e["slot"].shake = 0.22
	if no_mana:
		mana_short()


func set_player_status(active: Array) -> void:
	var parts := []
	var col := Color.WHITE
	for st in active:
		var d: StatusData = st["data"]
		parts.append("%s ×%d" % [d.display_name, st["stacks"]])
		col = d.tint.lightened(0.3)
	status_label.text = "  ".join(parts)
	status_label.add_theme_color_override("font_color", col)


func set_wave(text: String) -> void:
	wave_label.text = text


func show_banner(text: String, color: Color) -> void:
	if not Ajustes.texto_rotulos:
		return
	wave_banner.text = text
	wave_banner.add_theme_color_override("font_color", color)
	wave_banner.modulate.a = 0.0
	var tw := wave_banner.create_tween()
	tw.tween_property(wave_banner, "modulate:a", 1.0, 0.2)
	tw.tween_interval(1.3)
	tw.tween_property(wave_banner, "modulate:a", 0.0, 0.4)


func show_death(on: bool) -> void:
	if on:
		var tw := create_tween().set_parallel()
		tw.tween_property(death, "color:a", 0.7, 0.9)
		tw.tween_property(death_label, "modulate:a", 1.0, 0.6).set_delay(0.3)
	else:
		death.color.a = 0.0
		death_label.modulate.a = 0.0


func set_weapons(weapons: Array, keys: Array) -> void:
	## weapons: [WeaponData]; keys: por arma [tecla basico, tecla potente]
	for c in bar_root.get_children():
		c.queue_free()
	slots.clear()
	var n := weapons.size()
	var group_w := 2 * 72 + 12
	var total := n * group_w + (n - 1) * 36
	var x0 := -SLOTS_RIGHT - total
	for i in n:
		var w: WeaponData = weapons[i]
		for j in 2:
			var a: AttackData = w.basic if j == 0 else w.power
			var s := _Slot.new()
			s.icon = a.icon
			s.color = w.color
			s.key = keys[i][j] if Ajustes.texto_teclas_hechizos else ""
			s.small = j == 1
			s.anchor_left = 1.0
			s.anchor_right = 1.0
			var x := x0 + i * (group_w + 36) + j * (72 + 12)
			s.offset_left = x
			s.offset_right = x + 72
			s.offset_top = SLOTS_TOP
			s.offset_bottom = SLOTS_TOP + 72
			bar_root.add_child(s)
			slots.append({"attack": a, "slot": s})
		var name := Label.new()
		name.text = "%s · %s" % [w.display_name, BRANCH_NAMES.get(w.branch, w.branch)]
		name.add_theme_font_size_override("font_size", 13)
		name.add_theme_color_override("font_color", w.color.lightened(0.3))
		name.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		name.add_theme_constant_override("outline_size", 4)
		name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		name.anchor_left = 1.0
		name.anchor_right = 1.0
		var gx := x0 + i * (group_w + 36)
		name.offset_left = gx - 16
		name.offset_right = gx + group_w + 16
		name.offset_top = SLOTS_TOP + 74
		name.offset_bottom = SLOTS_TOP + 92
		name.visible = Ajustes.texto_armas
		bar_root.add_child(name)
	mode_label.text = "" if n == 0 else ("1 arma · potencia 100 %" if n == 1 else "2 armas · potencia 60 % cada una")


func update_cooldowns(cd: Dictionary, afford := {}) -> void:
	for e in slots:
		var a: AttackData = e["attack"]
		var f: float = cd.get(a.id, 0.0) / a.cooldown
		var s: _Slot = e["slot"]
		s.set_state(f, afford.get(a.id, true))


func set_soul(v: float) -> void:
	soul_bar.value = v
	soul_bar.queue_redraw()


func show_reaction(r: ReactionData, chain: int) -> void:
	if not Ajustes.texto_reacciones:
		return
	banner.text = r.display_name + ("  ×%d" % (chain + 1) if chain > 0 else "")
	banner.add_theme_color_override("font_color", r.color_a.lerp(r.color_b, 0.5).lightened(0.25))
	banner.scale = Vector2(1.25, 1.25)
	banner.modulate.a = 1.0
	var tw := banner.create_tween()
	tw.tween_property(banner, "scale", Vector2.ONE, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(0.75)
	tw.tween_property(banner, "modulate:a", 0.0, 0.25)


func _build_grimoire() -> void:
	grimoire = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.05, 0.07, 0.92)
	sb.border_color = Color(0.75, 0.65, 0.45)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(6)
	sb.set_content_margin_all(18)
	grimoire.add_theme_stylebox_override("panel", sb)
	grimoire.anchor_left = 0.5
	grimoire.anchor_right = 0.5
	grimoire.anchor_top = 0.5
	grimoire.anchor_bottom = 0.5
	grimoire.offset_left = -330
	grimoire.offset_right = 330
	grimoire.offset_top = -200
	grimoire.offset_bottom = 200
	grimoire.visible = false
	add_child(grimoire)
	grimoire_list = VBoxContainer.new()
	grimoire_list.add_theme_constant_override("separation", 12)
	grimoire.add_child(grimoire_list)


func toggle_grimoire(all_reactions: Array, known: Dictionary, show := -1) -> void:
	grimoire.visible = (not grimoire.visible) if show < 0 else show == 1
	if not grimoire.visible:
		return
	for c in grimoire_list.get_children():
		c.queue_free()
	var title := Label.new()
	title.text = "Grimorio · reacciones descubiertas %d / %d" % [known.size(), all_reactions.size()]
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color(0.95, 0.85, 0.6))
	grimoire_list.add_child(title)
	for r in all_reactions:
		var l := Label.new()
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(620, 0)
		l.add_theme_font_size_override("font_size", 16)
		if known.has(r.id):
			l.text = "%s — %s" % [r.display_name, r.description]
			l.add_theme_color_override("font_color", r.color_a.lerp(r.color_b, 0.5).lightened(0.35))
		else:
			l.text = "???  — %s + %s" % [BRANCH_NAMES.get(_branch_of(r.requires_status), "?"),
					BRANCH_NAMES.get(r.trigger_branch, "?")]
			l.add_theme_color_override("font_color", Color(1, 1, 1, 0.35))
		grimoire_list.add_child(l)


func _branch_of(status_id: StringName) -> StringName:
	return {&"cristalizado": &"sal", &"iluminado": &"aurum", &"inflamado": &"azufre"}.get(status_id, &"")


class _Slot:
	extends Control
	var icon: Texture2D
	var color := Color.WHITE
	var key := ""
	var small := false
	var frac := 0.0  # enfriamiento restante (1 = recien lanzado)
	var afford := true   # hay magia para lanzarlo (si no, apagado)
	var shake := 0.0     # sacudida al pulsar sin poder
	var ready_flash := 0.0

	func set_state(f: float, can: bool) -> void:
		if frac > 0.0 and f <= 0.0 and can:
			ready_flash = 0.3   # destello al quedar listo
		if not can and afford:
			ready_flash = 0.0
		elif can and not afford and f <= 0.0:
			ready_flash = 0.3
		frac = f
		afford = can

	func _process(delta: float) -> void:
		shake = maxf(shake - delta, 0.0)
		ready_flash = maxf(ready_flash - delta, 0.0)
		queue_redraw()

	func _draw() -> void:
		var c := size / 2
		if shake > 0.0:
			c.x += sin(shake * 90.0) * 4.0 * shake / 0.22
		var r := size.x / 2 * (0.86 if small else 1.0)
		var on := afford
		draw_circle(c, r, Color(0.05, 0.06, 0.08, 0.88))
		draw_circle(c, r, Color(color, 0.12 if on else 0.03))
		if icon:
			var tint := Color.WHITE if on else Color(0.38, 0.38, 0.45, 0.85)
			draw_texture_rect(icon, Rect2(c - Vector2(r, r) * 0.8, Vector2(r, r) * 1.6), false, tint)
		if frac > 0.0:
			# barrido de enfriamiento: la parte que falta, oscura, con el borde que avanza marcado en claro
			var pts := PackedVector2Array([c])
			var n := 40
			for i in n + 1:
				var a := -PI / 2 + TAU * frac * float(i) / n
				pts.append(c + Vector2(cos(a), sin(a)) * r)
			draw_colored_polygon(pts, Color(0, 0, 0, 0.72))
			var edge := -PI / 2 + TAU * frac
			draw_line(c, c + Vector2(cos(edge), sin(edge)) * r, Color(color.lightened(0.4), 0.9), 2.0, true)
			# anillo de progreso: se completa al quedar listo
			draw_arc(c, r - 1.5, -PI / 2 + TAU * frac, PI * 1.5, 48, Color(color, 0.9), 3.0, true)
		else:
			draw_arc(c, r - 1.5, 0, TAU, 48, color if on else Color(0.3, 0.3, 0.36, 0.8), 3.0, true)
		if ready_flash > 0.0:
			var k := ready_flash / 0.3
			draw_circle(c, r * (1.0 + 0.25 * (1.0 - k)), Color(color.lightened(0.5), 0.45 * k))
		var font := ThemeDB.fallback_font
		draw_string_outline(font, Vector2(c.x + r * 0.35, c.y + r), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 5,
				Color(0, 0, 0, 0.9))
		draw_string(font, Vector2(c.x + r * 0.35, c.y + r), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color.WHITE)


class _Soul:
	extends Control
	## depuracion (F3): valor del Alma; en el juego se ve en el aura y los ojos de Halbert
	var value := 15.0

	func _draw() -> void:
		var w := size.x
		draw_rect(Rect2(0, 6, w, 10), Color(0, 0, 0, 0.6))
		var mid := w / 2
		var x := mid + clampf(value / 50.0, -1.0, 1.0) * mid
		var col := Color(0.95, 0.95, 1.0) if value >= 0.0 else Color(0.85, 0.2, 0.4)
		draw_rect(Rect2(minf(mid, x), 8, absf(x - mid), 6), col)
		draw_line(Vector2(mid, 3), Vector2(mid, 19), Color(1, 1, 1, 0.5), 1.0)
		var font := ThemeDB.fallback_font
		draw_string_outline(font, Vector2(0, 0), "Alma %+.1f" % value, HORIZONTAL_ALIGNMENT_CENTER, w, 13, 4,
				Color(0, 0, 0, 0.9))
		draw_string(font, Vector2(0, 0), "Alma %+.1f" % value, HORIZONTAL_ALIGNMENT_CENTER, w, 13,
				Color(1, 1, 1, 0.75))


class _Bar:
	extends Control
	## barra de Halbert (vida y magia, mismo componente): relleno que baja al instante y un rastro claro que le
	## sigue despacio; color por parametro (low_color por debajo de low_at) y parpadeo del marco (flash)
	var target := 1.0
	var shown := 1.0
	var trail := 1.0
	var text := ""
	var color := Color(0.72, 0.1, 0.1)
	var low_color := Color(0.9, 0.15, 0.1)
	var low_at := 0.3
	var trail_color := Color(0.95, 0.75, 0.6, 0.8)
	var flash := 0.0
	var dim := false        # agotada: apagada y grisacea
	var mark := -1.0        # marca (fraccion) donde vuelve a poder lanzar; < 0 = sin marca
	var regen := false      # recargando: brillo que avanza
	var shake := 0.0
	var glint := 0.0        # destello al salir de agotada
	var _hold := 0.0        # el trozo perdido se queda claro un instante antes de bajar
	var _t := 0.0

	func _process(delta: float) -> void:
		_t += delta
		if target < shown - 0.0001:
			_hold = 0.28
		shown = target
		_hold = maxf(_hold - delta, 0.0)
		if trail > target:
			trail = trail if _hold > 0.0 else move_toward(trail, target, delta * 0.9)
		else:
			trail = target
		flash = maxf(flash - delta, 0.0)
		shake = maxf(shake - delta, 0.0)
		glint = maxf(glint - delta, 0.0)
		queue_redraw()

	func _draw() -> void:
		var w := size.x
		var ox := sin(shake * 80.0) * 5.0 * minf(shake / 0.25, 1.0) if shake > 0.0 else 0.0
		draw_set_transform(Vector2(ox, 0))
		var on := flash > 0.0 and int(flash * 16.0) % 2 == 0
		draw_rect(Rect2(-3, -3, w + 6, size.y + 6), Color(0.85, 0.9, 1.0, 0.9) if on else Color(0, 0, 0, 0.7))
		draw_rect(Rect2(0, 0, w * trail, size.y), trail_color if not dim else Color(0.7, 0.7, 0.75, 0.5))
		var c := color if shown > low_at else low_color
		if dim:
			c = Color(0.32, 0.34, 0.42)
		draw_rect(Rect2(0, 0, w * shown, size.y), c.lightened(0.3) if on else c)
		if regen and not dim and shown > 0.02:
			# brillo que recorre lo recargado
			var x := fmod(_t * 1.4, 1.0) * w * shown
			draw_rect(Rect2(maxf(x - 18.0, 0.0), 0, minf(18.0, x), size.y), Color(0.75, 0.88, 1.0, 0.35))
			draw_rect(Rect2(w * shown - 3.0, 0, 3.0, size.y), Color(0.85, 0.94, 1.0, 0.7))
		if mark >= 0.0:
			draw_rect(Rect2(w * mark - 1.5, -5, 3, size.y + 10), Color(0.85, 0.9, 1.0, 0.95))
		if glint > 0.0:
			draw_rect(Rect2(-3, -3, w + 6, size.y + 6), Color(0.8, 0.9, 1.0, 0.6 * glint / 0.35))
		var font := ThemeDB.fallback_font
		draw_string_outline(font, Vector2(8, size.y - 7), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 4, Color(0, 0, 0, 0.9))
		draw_string(font, Vector2(8, size.y - 7), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 0.95, 0.9))
