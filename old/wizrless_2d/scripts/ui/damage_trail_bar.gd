class_name DamageTrailBar
extends ProgressBar
## Barra "fantasma" detrás de una barra de vida. Al recibir daño la barra
## principal baja al instante y esta se queda un momento en un color apagado;
## después baja de forma progresiva hasta alcanzarla. Al curar, sube con ella.

## Tiempo que el tramo apagado se queda quieto antes de empezar a bajar.
const HOLD_TIME := 0.45
## Duración de la bajada progresiva.
const DRAIN_TIME := 0.55
## Cuánto se oscurece y desatura el color de relleno original.
const DIM_DARKEN := 0.35
const DIM_DESATURATE := 0.45

var _target: ProgressBar
var _tween: Tween


## Crea la barra fantasma detrás de [param target] y la mantiene sincronizada.
static func attach(target: ProgressBar) -> DamageTrailBar:
	var trail := DamageTrailBar.new()
	trail._target = target
	target.add_child(trail)
	return trail


func _ready() -> void:
	name = &"DamageTrail"
	show_behind_parent = true
	show_percentage = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	material = _target.material

	# El fondo pasa a esta barra (detrás) y la principal solo dibuja su relleno.
	add_theme_stylebox_override(&"background", _target.get_theme_stylebox(&"background"))
	_target.add_theme_stylebox_override(&"background", StyleBoxEmpty.new())

	var fill := _target.get_theme_stylebox(&"fill").duplicate()
	if fill is StyleBoxFlat:
		var c: Color = fill.bg_color
		var gray := Color(c.get_luminance(), c.get_luminance(), c.get_luminance(), c.a)
		fill.bg_color = c.lerp(gray, DIM_DESATURATE).darkened(DIM_DARKEN)
	add_theme_stylebox_override(&"fill", fill)

	min_value = _target.min_value
	max_value = _target.max_value
	value = _target.value
	_target.value_changed.connect(_on_target_value_changed)
	_target.changed.connect(_on_target_range_changed)


func _on_target_range_changed() -> void:
	min_value = _target.min_value
	max_value = _target.max_value


func _on_target_value_changed(new_value: float) -> void:
	max_value = _target.max_value
	if _tween and _tween.is_valid():
		_tween.kill()
	if new_value >= value:
		value = new_value
		return
	_tween = create_tween()
	_tween.tween_interval(HOLD_TIME)
	_tween.tween_property(self, ^"value", new_value, DRAIN_TIME) \
			.set_ease(Tween.EASE_IN_OUT).set_trans(Tween.TRANS_QUAD)
