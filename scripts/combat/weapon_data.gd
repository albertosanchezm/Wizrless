class_name WeaponData
extends Resource
## Arma: vinculada a una rama, con un ataque basico y uno potente.

@export var id: StringName
@export var display_name := ""
@export var branch: StringName = &"sal"
@export var color := Color.WHITE
@export var basic: AttackData
@export var power: AttackData
