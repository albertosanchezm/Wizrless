class_name DisparoSonido
extends AudioStreamPlayer
## Sonido al lanzar un hechizo. Cada ataque lleva el suyo en `sonido` (data/attacks/*.tres); si no tiene, no suena.
## El volumen general se cambia en el nodo (scenes/characters/halbert.tscn -> Disparo).

## variacion al azar del tono, para que los disparos seguidos no suenen iguales (0,04 = +-4 %)
@export_range(0.0, 0.3, 0.01) var variacion := 0.04

var _azar := RandomNumberGenerator.new()   # propio: el general lleva semilla fija para los pilotos


func lanzar(a: AttackData) -> void:
	if a.sonido == null:
		return
	if stream != a.sonido:   # cambiarlo corta lo que suena; el mismo hechizo si se solapa (max_polyphony)
		stream = a.sonido
	pitch_scale = _azar.randf_range(1.0 - variacion, 1.0 + variacion)
	play()
