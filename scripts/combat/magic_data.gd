class_name MagicData
extends Resource
## Reserva de magia de Halbert: se gasta al lanzar (AttackData.mana_cost) y se recupera sola tras un momento
## sin lanzar; lanzar corta la recarga. El altar, el frasco y la reaparicion la llenan.
## Agotado: si la reserva no alcanza para el hechizo basico del arma, Halbert no lanza nada hasta recuperar
## recover_to, y la espera antes de recargar es exhausted_delay (mayor que regen_delay).

@export var max_mana := 100.0
## recuperacion por segundo
@export var regen := 25.0
## s sin lanzar antes de empezar a recuperarse
@export var regen_delay := 0.9
## agotamiento (false = sin estado de agotado: se lanza en cuanto alcanza el coste)
@export var exhaust := true
## magia que hay que recuperar para salir de agotado
@export var recover_to := 35.0
## s de espera antes de recargar cuando se agota
@export var exhausted_delay := 1.3
## pulsar en los ultimos s del enfriamiento: el hechizo sale en cuanto este listo
@export var input_buffer := 0.12
## valores que sustituyen a los de otros recursos (solo en memoria, al arrancar): ruta -> {campo: valor}.
## Lo usa magia_antigua.tres para volver a los ataques y las vidas de antes (Ajustes.magia_antigua)
@export var overrides := {}


func apply_overrides() -> void:
	for path in overrides:
		var r: Resource = load(path)
		for k in overrides[path]:
			r.set(k, overrides[path][k])
