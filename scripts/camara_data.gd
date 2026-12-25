class_name CamaraData
extends Resource
## Valores de la camara con Phantom Camera (scripts/camara.gd). Tiempos en segundos; distancias en unidades de
## mundo (4 = 1 pixel de juego). Los encuadres por defecto son los de la camara antigua.

@export_group("Seguimiento")
## suavizado del seguimiento (tiempo en alcanzar a Halbert); la camara antigua: velocidad 5 = 0,2 s
@export var suavizado := 0.2
## adelanto hacia donde mira Halbert y lo rapido que cambia (igual que la camara antigua)
@export var adelanto := 170.0
@export var adelanto_velocidad := 420.0
## altura del encuadre sobre los pies de Halbert
@export var altura := 170.0
## zona muerta (ancho y alto, en unidades): Halbert se mueve dentro sin que la camara le siga; 0 = sin zona
@export var zona_muerta := Vector2.ZERO

@export_group("Salas")
## transicion al pasar de una sala a otra
@export var transicion_sala := 0.35

@export_group("Arena de Devium")
@export var transicion_arena := 0.6
## cuanto acompana a Halbert fuera del combate (0 = fija en la fuente, 1 = le sigue); la antigua: 0,3
@export var arena_acompanar := 0.3
## acercamiento al levantarse Devium: duracion, transicion y zoom (1 = sin zoom; solo 2 mantiene el pixel limpio)
@export var levantarse_tiempo := 1.4
@export var levantarse_transicion := 0.4
@export var levantarse_zoom := 1.0
## altura del encuadre sobre los pies de Devium al levantarse
@export var levantarse_altura := 200.0

@export_group("Dialogos")
@export var transicion_dialogo := 0.5
@export var dialogo_suavizado := 0.35
## la camara baja esto para que quienes hablan queden por encima del pergamino
@export var dialogo_bajar := 120.0

@export_group("Sacudidas")
## fuerza de las sacudidas (1 = como la camara antigua) y lo rapido que se apagan (unidades por segundo)
@export var sacudida := 1.0
@export var sacudida_caida := 40.0
