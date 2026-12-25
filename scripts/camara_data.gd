class_name CamaraData
extends Resource
## Valores de la camara con Phantom Camera (scripts/camara.gd). Tiempos en segundos; distancias en unidades de
## mundo (4 = 1 pixel de juego). Los encuadres por defecto son los de la camara antigua.

@export_group("Seguimiento")
## suavizado del seguimiento (tiempo en alcanzar a Halbert); la camara antigua: velocidad 5 = 0,2 s
@export var suavizado := 0.2
## adelanto hacia donde mira Halbert y lo rapido que cambia al girarse (bajo: girarse no mueve la camara de golpe)
@export var adelanto := 170.0
@export var adelanto_velocidad := 220.0
## altura del encuadre sobre los pies de Halbert
@export var altura := 170.0

@export_group("Salas")
## transicion al pasar de una sala a otra
@export var transicion_sala := 0.35

@export_group("Arena de Devium")
@export var transicion_arena := 0.6
## cuanto acompana a Halbert fuera del combate (0 = fija en la fuente, 1 = le sigue)
@export var arena_acompanar := 0.3
## zona muerta horizontal (unidades) y suavizado lento; en vertical la arena no se mueve
@export var arena_zona_muerta := 700.0
@export var arena_suavizado := 0.6

@export_group("Dialogos")
## si hace falta moverla para que se vea a todos por encima del cuadro: un movimiento al abrir y otro al cerrar
@export var transicion_dialogo := 0.6
## pixeles de juego libres entre los pies de quienes hablan y el borde superior del cuadro
@export var dialogo_margen := 6.0

@export_group("Sacudidas")
## fuerza de las sacudidas (1 = como la camara antigua) y lo rapido que se apagan (unidades por segundo)
@export var sacudida := 1.0
@export var sacudida_caida := 40.0
