class_name MagicData
extends Resource
## Reserva de magia de Halbert: se gasta al lanzar (AttackData.mana_cost) y se recupera sola tras un momento
## sin lanzar. El altar, el frasco y la reaparicion la llenan.

@export var max_mana := 100.0
## recuperacion por segundo
@export var regen := 18.0
## s sin lanzar antes de empezar a recuperarse
@export var regen_delay := 0.45
