extends Node2D
## Impacto de la fireball en modo partículas: chispas radiales, brasas que
## suben y las partículas de la explosión de GDQuest (sin los discos de fuego).

const LIFETIME := 0.9


func _ready() -> void:
	($Sparks as CPUParticles2D).restart()
	($Embers as CPUParticles2D).restart()
	get_tree().create_timer(LIFETIME).timeout.connect(queue_free)
