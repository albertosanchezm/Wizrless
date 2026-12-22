class_name StatusData
extends Resource
## Definicion de un estado alterado (datos). StatusEffects lo aplica y lleva la cuenta.

@export var id: StringName
@export var display_name := ""
@export var max_stacks := 3
## segundos; cada nueva acumulacion refresca la duracion
@export var duration := 3.0
## ralentizacion (0..1) segun acumulaciones: indice 0 = 1 acumulacion
@export var slow_by_stacks := PackedFloat32Array([0.3, 0.5, 0.65])
## al llegar a max_stacks: inmoviliza durante root_duration y despues se consume el estado
@export var root_at_max := true
@export var root_duration := 1.5
## color del tinte visual del estado
@export var tint := Color(0.45, 0.85, 1.0)
