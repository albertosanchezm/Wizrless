class_name AttackData
extends Resource
## Un ataque magico como datos. Los ataques nuevos son solo .tres nuevos en data/attacks/.

@export var id: StringName
@export var display_name := ""
## rama alquimica: sal, azufre, mercurio
@export var branch: StringName = &"sal"
@export var damage := 10.0
@export var cooldown := 0.6
## unidades por segundo
@export var speed := 9.5
## alcance en unidades
@export var reach := 8.0
## radio de impacto del proyectil (unidades)
@export var radius := 0.22
## altura de salida y de vuelo (unidades, cristal del baculo)
@export var height := 1.35
## estado alterado que aplica al impactar (opcional)
@export var status: StatusData
@export var status_stacks := 1
## fotograma de la animacion cast en el que sale el proyectil
@export var release_frame := 3
## escena del proyectil; vacio = proyectil recto generico (scripts/combat/projectile.gd)
@export var projectile_scene: PackedScene
@export_group("Aspecto")
@export var projectile_texture: Texture2D
## largo visible del proyectil (unidades)
@export var projectile_length := 0.75
@export var color := Color(0.35, 0.85, 1.0)
## atlas horizontal de fragmentos para el estallido
@export var shard_texture: Texture2D
@export var shard_cells := 4
@export var icon: Texture2D
