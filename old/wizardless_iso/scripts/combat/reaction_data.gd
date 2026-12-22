class_name ReactionData
extends Resource
## Reaccion alquimica: un golpe de la rama `trigger_branch` sobre un objetivo con el estado `requires_status`
## (dejado antes por otra rama). El orden importa: la inversa no reacciona. `effect` elige el comportamiento
## en Combat (prism, powder, calcination); las demas parejas del diseno se anaden como .tres nuevos.

@export var id: StringName
@export var display_name := ""
@export var requires_status: StringName
@export var trigger_branch: StringName
@export var effect: StringName
@export var multiplier := 1.5
@export var consume_status := true
## radio del efecto (unidades) y numero de saltos / objetivos secundarios
@export var radius := 2.5
@export var count := 3
## empuje (unidades) a los alcanzados por el area
@export var push := 0.0
## estado que deja el efecto a los alcanzados (opcional)
@export var apply_status: StatusData
@export var chain := false
@export var breaks_shields := false
@export var soul_delta := 0.0
## colores de la pareja (rotulo y VFX)
@export var color_a := Color.WHITE
@export var color_b := Color.WHITE
@export_multiline var description := ""
## si hay varias posibles con el mismo golpe, gana la de mayor prioridad
@export var priority := 0
