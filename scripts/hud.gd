extends CanvasLayer
## HUD minimo de la prueba de combate: icono del ataque con su enfriamiento (abajo al centro).

var slot: _Slot


func _ready() -> void:
	slot = _Slot.new()
	slot.anchor_left = 0.5
	slot.anchor_right = 0.5
	slot.anchor_top = 1.0
	slot.anchor_bottom = 1.0
	slot.offset_left = -36
	slot.offset_right = 36
	slot.offset_top = -92
	slot.offset_bottom = -20
	add_child(slot)
	var hint := Label.new()
	hint.text = "Clic izq.: lanzar   WASD: mover   R: reaparecer soldados"
	hint.add_theme_font_size_override("font_size", 14)
	hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.55))
	hint.position = Vector2(12, 8)
	add_child(hint)


func set_attack(a: AttackData) -> void:
	slot.icon = a.icon
	slot.color = a.color
	slot.queue_redraw()


func set_cooldown(frac: float) -> void:
	if not is_equal_approx(frac, slot.frac):
		slot.frac = frac
		slot.queue_redraw()


class _Slot:
	extends Control
	var icon: Texture2D
	var color := Color.WHITE
	var frac := 0.0  # enfriamiento restante (1 = recien lanzado)

	func _draw() -> void:
		var c := size / 2
		var r := size.x / 2
		draw_circle(c, r, Color(0.05, 0.06, 0.08, 0.85))
		if icon:
			draw_texture_rect(icon, Rect2(c - Vector2(r, r) * 0.82, Vector2(r, r) * 1.64), false)
		if frac > 0.0:
			var pts := PackedVector2Array([c])
			var n := 32
			for i in n + 1:
				var a := -PI / 2 + TAU * frac * float(i) / n
				pts.append(c + Vector2(cos(a), sin(a)) * r)
			draw_colored_polygon(pts, Color(0, 0, 0, 0.62))
		draw_arc(c, r - 1.5, 0, TAU, 48, color if frac <= 0.0 else Color(0.4, 0.45, 0.5), 3.0, true)
