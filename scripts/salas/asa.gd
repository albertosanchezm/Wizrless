@tool
extends Control
## Zona de clic en el editor de lo que se dibuja por codigo (muebles, piezas, enemigos, puntos, zonas...). Godot solo
## deja pinchar un Node2D sin dibujo propio en su punto exacto; con este hijo interno (no sale en el arbol ni se
## guarda en la escena) y el nodo agrupado, un clic en cualquier parte de `r` selecciona y arrastra el nodo.

static func pon(n: Node2D, r: Rect2) -> void:
	if not Engine.is_editor_hint() or not n.is_inside_tree():
		return
	var a: Control = null
	for c in n.get_children(true):
		if c is Control and c.has_meta("asa"):
			a = c
	if a == null:
		a = Control.new()
		a.set_meta("asa", true)
		a.mouse_filter = Control.MOUSE_FILTER_IGNORE
		n.add_child(a, false, Node.INTERNAL_MODE_FRONT)
	a.position = r.position
	a.size = r.size
	if not n.has_meta("_edit_group_"):
		n.set_meta("_edit_group_", true)


## etiqueta con fondo por la que se coge un rectangulo (zonas, salidas, secretos): devuelve su sitio
static func etiqueta(n: Node2D, txt: String, sitio: Vector2, tam: int, col: Color) -> Rect2:
	var r := mide(txt, sitio, tam)
	n.draw_rect(r, Color(0.05, 0.05, 0.08, 0.75))
	n.draw_rect(r, col, false, 2.0)
	n.draw_string(ThemeDB.fallback_font, r.position + Vector2(8, tam), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, col)
	return r


static func mide(txt: String, sitio: Vector2, tam: int) -> Rect2:
	return Rect2(sitio, Vector2(ThemeDB.fallback_font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x + 16.0, tam * 1.4))
