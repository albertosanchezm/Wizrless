class_name EnemyBar
extends Node2D
## Barra de vida, cargas de estado y rotulo sobre un enemigo (nodo Barra de scenes/characters/enemigo.tscn).

const BAR_W := 70.0

var enemy: Enemy          # lo pone el propio enemigo


func _draw() -> void:
	var w := BAR_W
	draw_rect(Rect2(-w / 2 - 2, -2, w + 4, 12), Color(0, 0, 0, 0.7))
	draw_rect(Rect2(-w / 2, 0, w * enemy.hp / enemy.max_hp, 8), Color(0.85, 0.18, 0.15))
	var row := 0
	for st in enemy.status.active():
		var d: StatusData = st["data"]
		for i in int(st["stacks"]):
			var c := Vector2(-14 + i * 14, -14 - row * 14)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0, -6), c + Vector2(5, 0), c + Vector2(0, 6),
					c + Vector2(-5, 0)]), d.tint)
		row += 1
	if enemy.data.show_label and Ajustes.mostrar_nombres:
		var font := ThemeDB.fallback_font
		draw_string_outline(font, Vector2(-150, 4), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 40, 8,
				Color(0, 0, 0, 0.8))
		draw_string(font, Vector2(-150, 4), enemy.data.display_name, HORIZONTAL_ALIGNMENT_CENTER, 300, 40,
				enemy.data.label_color)
