@tool
class_name EnemigoSala
extends Node2D
## Un enemigo de la sala. La posicion es el PIE. `oleada` -1: esta desde el principio; 0-3: sale en esa oleada de
## la emboscada. En el editor se ve su dibujo (la escena de scenes/characters/).

const T := 64.0
const LISTAS := {"novicio": ["novicios", "oleadas"], "gato": ["gatos", "oleadas_gatos"],
		"acolito": ["acolitos", "oleadas_acolitos"], "guardia": ["guardias", "oleadas_guardias"]}

@export_enum("novicio", "gato", "acolito", "guardia") var tipo := "novicio":
	set(v):
		tipo = v
		_vista()
@export_range(-1, 3) var oleada := -1:
	set(v):
		oleada = v
		queue_redraw()
## casillas que recorre a cada lado de su sitio al patrullar (0 = toda su plataforma)
@export_range(0, 40) var patrulla := 0:
	set(v):
		patrulla = v
		queue_redraw()

const Asa := preload("res://scripts/salas/asa.gd")

static var _dibujos := {}        # tipo -> {tex, rect (donde se pinta), caja (lo que ocupa el dibujo)}


func _ready() -> void:
	_vista()


func _vista() -> void:
	if not Engine.is_editor_hint() or not is_inside_tree():
		return
	Asa.pon(self, _dibujo()["caja"])
	queue_redraw()


func _dibujo() -> Dictionary:
	## el primer fotograma de su Sprite, leido de la escena del personaje (una vez por tipo)
	if _dibujos.has(tipo):
		return _dibujos[tipo]
	var d := {"tex": null, "rect": Rect2(), "caja": Rect2(-40, -160, 80, 160)}
	var ruta := "res://scenes/characters/%s.tscn" % tipo
	if ResourceLoader.exists(ruta):
		var e: Node = load(ruta).instantiate()
		var s := e.get_node_or_null("Sprite") as AnimatedSprite2D
		if s and s.sprite_frames and s.sprite_frames.has_animation(s.animation):
			var tex := s.sprite_frames.get_frame_texture(s.animation, 0)
			var o := s.position + s.offset * s.scale - (tex.get_size() * s.scale * 0.5 if s.centered else Vector2.ZERO)
			d["tex"] = tex
			d["rect"] = Rect2(o, tex.get_size() * s.scale)
			var im := tex.get_image()
			if im:
				if im.is_compressed():
					im.decompress()
				var u := Rect2(im.get_used_rect())
				d["caja"] = Rect2(o + u.position * s.scale, u.size * s.scale)
		e.free()
	_dibujos[tipo] = d
	return d


func lista() -> String:
	return LISTAS[tipo][0] if oleada < 0 else LISTAS[tipo][1]


func valor() -> Array:
	var p := position
	var n := get_parent()
	while n and not (n is NivelEscena):
		if n is Node2D:
			p = (n as Node2D).transform * p
		n = n.get_parent()
	var v: Array = [NivelEscena.num((p.x - T * 0.5) / T), NivelEscena.num(p.y / T)]
	if patrulla > 0:
		v.append(float(patrulla))
	return v


func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var d := _dibujo()
	if d["tex"]:
		draw_texture_rect(d["tex"], d["rect"], false)
	if patrulla > 0:
		draw_line(Vector2(-patrulla * T, -8), Vector2(patrulla * T, -8), Color(1, 0.4, 0.3, 0.8), 4.0)
	if oleada >= 0:
		draw_string(ThemeDB.fallback_font, Vector2(-40, -150), "oleada %d" % (oleada + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color(1, 0.5, 0.3))
