class_name EnemyAttackData
extends AttackData
## Ataque magico de un enemigo como datos. Siempre avisa antes (`telegraph` s) para que se pueda evitar
## moviendose: linea en el suelo, circulo en el punto de impacto o brillo en el lanzador.
## `kind` crescent: tajo de Sal en media luna que corre a ras de suelo (SaltCrescent); `height` es su alto y se
## puede saltar.
## `kind`: projectile (proyectil hostil, lo para el Muro de escarcha), wave (onda recta instantanea al
## soltar, tambien la para el muro), burst (el lanzador se lanza al punto marcado y estalla en un pulso).

## segundos de aviso antes de soltar
@export var telegraph := 0.5
## line, circle o glow
@export var telegraph_shape: StringName = &"line"
## animacion del lanzador (cast, thrust)
@export var anim: StringName = &"cast"
## distancias (unidades) entre las que el enemigo usa el ataque
@export var use_min := 0.0
@export var use_max := 5.0
## semiancho de la onda y del aviso en linea (unidades)
@export var width := 0.35
## golpe fuerte: interrumpe a Halbert con la animacion de golpe
@export var heavy := false
## inmovilizacion maxima que el estado puede causar a Halbert (s)
@export var max_root_on_player := 0.8
