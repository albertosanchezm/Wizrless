class_name StatusData
extends Resource
## Definicion de un estado alterado (datos). StatusEffects lo aplica y lleva la cuenta.

@export var id: StringName
@export var display_name := ""
## rama que lo deja (para la tabla de reacciones y el color)
@export var branch: StringName = &"sal"
@export var max_stacks := 3
## segundos; cada nueva acumulacion refresca la duracion
@export var duration := 3.0
## ralentizacion (0..1) segun acumulaciones: indice 0 = 1 acumulacion
@export var slow_by_stacks := PackedFloat32Array()
## al llegar a max_stacks: inmoviliza durante root_duration y despues se consume el estado
@export var root_at_max := false
@export var root_duration := 1.5
## dano por segundo segun acumulaciones (se acelera con cada aplicacion); se aplica cada `tick` s
@export var dps_by_stacks := PackedFloat32Array()
@export var tick := 0.5
## el siguiente golpe (de un ataque que no sea el que lo aplico) hace este extra y consume el estado
@export var next_hit_bonus := 0.0
## color del tinte visual del estado
@export var tint := Color(0.45, 0.85, 1.0)
## respuesta del tinte a la luz del sprite (shaders/entity.gdshader): base + luminancia * ganancia
@export var tint_floor := 0.35
@export var tint_gain := 1.6
## tinte minimo con una carga (sube con cada carga; al quedar inmovilizado, el de raiz)
@export var tint_min := 0.22
## particulas: escarcha (suben despacio), fuego (suben rapido), luz (destellos)
@export var particles: StringName = &"frost"
