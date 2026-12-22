class_name Telegraph
extends Node2D
## Aviso de un ataque enemigo dibujado en el suelo: linea (rectangulo de ancho fijo) o circulo. Se rellena
## de dentro afuera mientras dura el aviso; al soltar destella y se apaga. Va en la capa de suelo (arena.ground_fx),
## bajo los personajes.

var shape: StringName = &"line"
var dir := Vector2.RIGHT     # mundo
var length := 3.0            # unidades
var width := 0.35            # semiancho (linea) o radio (circulo), unidades
var color := Color(1, 0.4, 0.3)
var duration := 0.5
var _t := 0.0
var _fire := 0.0


static func make(parent: Node, ground_pos: Vector2, shape_: StringName, dir_: Vector2, length_: float,
		width_: float, color_: Color, duration_: float) -> Telegraph:
	var t := Telegraph.new()
	t.position = ground_pos
	t.shape = shape_
	t.dir = dir_.normalized()
	t.length = length_
	t.width = width_
	t.color = color_
	t.duration = maxf(duration_, 0.05)
	parent.add_child(t)
	return t


func fire() -> void:
	## el ataque sale: destello breve y fuera
	_fire = 1.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.22)
	tw.tween_callback(queue_free)


func _process(delta: float) -> void:
	_t += delta
	_fire = maxf(_fire - delta * 5.0, 0.0)
	queue_redraw()


func _draw() -> void:
	var k := clampf(_t / duration, 0.0, 1.0)
	var pulse := 0.5 + 0.5 * sin(_t * 18.0)
	var fill := Color(color, 0.16 + 0.1 * k + 0.5 * _fire)
	var edge := Color(color.lightened(0.3), 0.55 + 0.35 * pulse * k + 0.4 * _fire)
	var core := Color(color.lightened(0.5), 0.3 + 0.4 * k + 0.5 * _fire)
	if shape == &"circle":
		var pts := _ellipse(width)
		draw_colored_polygon(pts, fill)
		draw_colored_polygon(_ellipse(width * k), core * Color(1, 1, 1, 0.55))
		pts.append(pts[0])
		draw_polyline(pts, edge, 3.0, true)
		return
	var side := Vector2(-dir.y, dir.x) * width
	var a := Iso.to_screen(side) * Iso.PPU
	var b := Iso.to_screen(dir * length) * Iso.PPU
	draw_colored_polygon(PackedVector2Array([a, a + b, -a + b, -a]), fill)
	# el relleno avanza desde el lanzador hasta el final del alcance
	var bk := b * k
	draw_colored_polygon(PackedVector2Array([a * 0.6, a * 0.6 + bk, -a * 0.6 + bk, -a * 0.6]), core * Color(1, 1, 1, 0.5))
	draw_polyline(PackedVector2Array([a, a + b, -a + b, -a, a]), edge, 2.5, true)


func _ellipse(r_units: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 40:
		var ang := TAU * i / 40.0
		pts.append(Iso.to_screen(Vector2(cos(ang), sin(ang)) * r_units) * Iso.PPU)
	return pts
