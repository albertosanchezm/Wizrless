class_name DialogoEstado
extends RefCounted
## Lo que los dialogos pueden leer y cambiar (Dialogue Manager lo recibe como estado de juego):
##   alma            valor del Alma (-100..100); `set alma += 15` lo cambia
##   tiene("sal")    si Halbert ha conseguido esa arma (novicio, sal, aurum, azufre)
##   hablado("intro") si ese dialogo ya se ha visto entero

var main: Node
var _vistos := {}
## lo que se elige en un dialogo con opciones (`set eleccion = "spare"`); quien lo lanzo lo lee al acabar
var eleccion := ""

var alma: float:
	get:
		return main.combat.soul
	set(v):
		main.combat.soul = v


func _init(m: Node) -> void:
	main = m


func tiene(arma: String) -> bool:
	return StringName(arma) in main.owned


func hablado(cue: String) -> bool:
	return _vistos.has(cue)


func marcar(cue: String) -> void:
	_vistos[cue] = true
