extends Node2D
## Todo lo que se recoge en el nivel (premios de los secretos, llaves, frascos) se ve igual: una luz blanca en forma de estrella,
## con halo (tools/artgen/pixel/objeto.py). Lo que es se muestra al cogerla: la luz se deshace y su contenido sube y se
## queda un momento sobre Halbert, tambien mientras esta abierto su texto.
## Sin class_name a proposito: asi no hace falta que el editor lo registre antes de jugar.

const DIBUJO := "res://assets/props/escuela/objeto.png"
const TAM := 0.72                   # escala del dibujo de 256 px
const SOBRE := Vector2(0, -290)     # sitio del contenido, desde los pies de Halbert
const SUBE := 0.45                  # s que tarda en llegar
const QUIETO := 2.2                 # s que se queda, como poco

var main: Node
var _desde := Vector2.ZERO
var _t := 0.0
var _fin := 0.0


static func luz() -> Node2D:
	var n := Node2D.new()
	n.z_index = 1
	var h := Vfx.glow_sprite(Color(0.8, 0.88, 1.0, 0.3), 300.0)
	h.material = _sin_luz(true)
	n.add_child(h)
	var s := Sprite2D.new()
	s.texture = load(DIBUJO)
	s.material = _sin_luz(true)       # brilla igual en lo oscuro
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR     # luz suave, no pixel
	s.scale = Vector2.ONE * TAM
	n.add_child(s)
	n.tree_entered.connect(func():      # titila despacio
		var tw := n.create_tween().set_loops().set_trans(Tween.TRANS_SINE)
		tw.tween_property(s, "scale", Vector2.ONE * TAM * 1.14, 0.9)
		tw.tween_property(s, "scale", Vector2.ONE * TAM * 0.94, 0.9), CONNECT_ONE_SHOT)
	return n


static func _sin_luz(suma := false) -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	if suma:
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return m


## la luz que estaba en `desde` (mundo) se abre y sale su contenido
static func abre(m: Node, desde: Vector2, contenido: Texture2D) -> void:
	Vfx.fire_burst(m.fx_parent(), desde, 0.4, Color(0.85, 0.92, 1.0), Color.WHITE, 0.35)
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
