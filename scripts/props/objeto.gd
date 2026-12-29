extends Node2D
## Todo lo que se recoge en el nivel (premios de los secretos, llaves, frascos) se ve igual: una esfera de cristal
## (tools/artgen/pixel/objeto.py). Lo que guarda se muestra al cogerla: la esfera se deshace y su contenido sube y se
## queda un momento sobre Halbert, tambien mientras esta abierto su texto.
## Sin class_name a proposito: asi no hace falta que el editor lo registre antes de jugar.

const DIBUJO := "res://assets/props/escuela/objeto.png"
const SOBRE := Vector2(0, -290)     # sitio del contenido, desde los pies de Halbert
const SUBE := 0.45                  # s que tarda en llegar
const QUIETO := 2.2                 # s que se queda, como poco

var main: Node
var _desde := Vector2.ZERO
var _t := 0.0
var _fin := 0.0


static func esfera() -> Node2D:
	var n := Node2D.new()
	n.z_index = 1
	n.add_child(Vfx.glow_sprite(Color(0.78, 0.66, 1.0, 0.5), 130.0))
	var s := Sprite2D.new()
	s.texture = load(DIBUJO)
	s.material = _sin_luz()
	n.add_child(s)
	return n


static func _sin_luz() -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return m


## la esfera que estaba en `desde` (mundo) se abre y sale su contenido
static func abre(m: Node, desde: Vector2, contenido: Texture2D) -> void:
	Vfx.fire_burst(m.fx_parent(), desde, 0.4, Color(0.78, 0.66, 1.0), Color.WHITE, 0.35)
	var n = load("res://scripts/props/objeto.gd").new()
	n.main = m
	n._desde = desde
	n.position = desde
	n.z_index = 21
	n.add_child(Vfx.glow_sprite(Color(1.0, 0.86, 0.55, 0.6), 190.0))
	var s := Sprite2D.new()
	s.texture = contenido
	s.material = _sin_luz()
	n.add_child(s)
	m.fx_parent().add_child(n)


func _process(delta: float) -> void:
	_t += delta
	var k := ease(minf(_t / SUBE, 1.0), 0.35)
	position = _desde.lerp(main.halbert.position + SOBRE + Vector2(0, roundf(sin(_t * 2.5)) * 4.0), k)
	scale = Vector2.ONE * lerpf(0.4, 1.0, k)
	if _t > QUIETO and not main.dialogue_active:
		_fin += delta
		modulate.a = 1.0 - _fin / 0.35
		if _fin >= 0.35:
			queue_free()
