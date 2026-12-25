class_name EnemyData
extends Resource
## Un tipo de enemigo como datos (data/enemies/): aspecto, vida, movimiento, distancia de combate,
## ataque, huida, frases y rasgos (escudo frontal, estado permanente, vuelo).

@export var id: StringName
@export var display_name := ""
## mostrar el nombre bajo la barra de vida
@export var show_label := true
@export var label_color := Color(0.9, 0.9, 0.95)
@export_group("Aspecto")
## carpeta del personaje en assets/characters/ (hoja <id>.tres + <id>_sheets.json)
@export var sprite_id := "soldier"
@export var tint := Color(1, 1, 1, 1)
@export var sprite_scale := 1.0
## fuerza del tinte de los estados (Cristalizado, ...) sobre el sprite: 1 = normal; los jefes lo llevan mas suave
## para que se les siga reconociendo
@export var status_tint_scale := 1.0
## borde de luz fino por fuera de la silueta (luz de luna) para separarla del cielo nocturno; 0 = sin borde
@export var rim_light := 0.0
@export var rim_color := Color(0.78, 0.86, 1.0)
## la criatura flota (sin pies en el suelo: balanceo vertical, sin pasos)
@export var flying := false
@export var float_height := 0.0
@export_group("Combate")
@export var max_hp := 40.0
## unidades/s
@export var speed := 1.5
## avance del pie por ciclo walk a velocidad 1 (u/s), para que no patine
@export var stride := 3.33
@export var radius := 0.35
## distancia a la que ve a Halbert (con linea de vision)
@export var aggro := 9.0
## banda de distancia que intenta mantener con Halbert
@export var keep_min := 1.2
@export var keep_max := 2.0
@export var attack: EnemyAttackData
@export var shield := false
## aplomo: los golpes basicos le hacen dano pero no le hacen retroceder ni le interrumpen; solo los potentes y
## las reacciones (el guardia)
@export var poise := false
## resistencia a la inmovilizacion: multiplica las cargas que hacen falta para quedar inmovil (Cristalizado pide
## max_stacks x root_resist). Las cargas visibles, la ralentizacion y las reacciones no cambian. 1 = normal
@export var root_resist := 1.0
## segundos tras una inmovilizacion en los que no puede quedar inmovil otra vez (sigue acumulando cargas)
@export var root_immunity := 0.0
## tope de cargas por estado (id -> cargas): p. ej. Devium, de hielo, no pasa de 1 de Cristalizado (casi inmune:
## una ralentizacion leve, nunca inmovil)
@export var status_caps := {}
## estado que lleva siempre (se renueva poco despues de perderlo)
@export var permanent_status: StatusData
## al morir, tras la animacion, se deshace en cenizas; false si su animacion de muerte ya lo hace desaparecer
@export var death_ash := true
@export_group("Conducta")
## por debajo de esta fraccion de vida puede huir (probabilidad flee_chance, se tira una vez)
@export var flee_below := 0.0
@export var flee_chance := 0.0
@export var flee_time := 3.0
## frases al ver a Halbert, al huir y al morir (bocadillo)
@export var barks_see: PackedStringArray
@export var barks_flee: PackedStringArray
@export var barks_hurt: PackedStringArray
