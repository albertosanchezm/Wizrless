class_name AttackData
extends Resource
## Un ataque magico como datos. Los ataques nuevos son solo .tres nuevos en data/attacks/.
## `kind` elige el comportamiento (main.gd -> _release_attack): projectile, beam, pierce_beam, cone, wall, mine.

@export var id: StringName
@export var display_name := ""
## rama alquimica: sal, aurum, azufre (y en el futuro el resto); novicio = magia neutra, sin reacciones
@export var branch: StringName = &"sal"
@export var kind: StringName = &"projectile"
@export var damage := 10.0
@export var cooldown := 0.6
## magia que gasta al lanzarse (reserva en data/player/magia.tres)
@export var mana_cost := 6.0
## unidades por segundo (proyectiles)
@export var speed := 9.5
## alcance en unidades (proyectil, haz, cono; distancia maxima de colocacion de la mina)
@export var reach := 8.0
## radio de impacto (proyectil), semiancho (haz perforante) o radio del area (mina) en unidades
@export var radius := 0.22
## altura de salida y de vuelo (unidades, cristal del baculo)
@export var height := 1.35
## apertura del cono en grados
@export var cone_angle := 60.0
## carga antes de soltar (s)
@export var charge := 0.0
## empuje al impactar (unidades; 0 = el de siempre al aturdir)
@export var knockback := 0.0
## proyectil: atraviesa los proyectiles enemigos destructibles rompiendolos todos (si no, se rompe con el primero)
@export var pierces_projectiles := false
## vida del efecto colocado (muro, mina) en s
@export var lifetime := 0.0
## largo del muro (unidades) y distancia delante de Halbert
@export var wall_length := 2.6
@export var wall_distance := 1.5
## estado alterado que aplica al impactar (opcional)
@export var status: StatusData
@export var status_stacks := 1
## variacion de Alma al usarlo (base para el futuro)
@export var soul_delta := 0.0
## fotograma de la animacion cast en el que sale el ataque; cast_speed acelera la animacion
@export var release_frame := 3
@export var cast_speed := 1.0
## escena del proyectil; vacio = proyectil recto generico (scripts/combat/projectile.gd)
@export var projectile_scene: PackedScene
## sonido al lanzarlo (vacio = ninguno)
@export var sonido: AudioStream
@export_group("Aspecto")
@export var projectile_texture: Texture2D
## largo visible del proyectil (unidades)
@export var projectile_length := 0.75
@export var color := Color(0.35, 0.85, 1.0)
## atlas horizontal de fragmentos para el estallido
@export var shard_texture: Texture2D
@export var shard_cells := 4
@export var icon: Texture2D
