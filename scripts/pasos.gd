class_name Pasos
extends AudioStreamPlayer
## Pisadas: suena una pisada cuando la animacion de andar llega a un fotograma en que apoya un pie. Los sonidos, el
## volumen y la velocidad se cambian en el nodo (scenes/characters/halbert.tscn -> Pasos). Al ir atado a los fotogramas,
## sigue el ritmo solo.

## animaciones en las que se oyen los pasos
@export var animaciones: Array[StringName] = [&"run", &"run_baston"]
## fotogramas (desde 0) en que apoya cada pie: la zancada mas abierta de run() en halbert_anims.py
@export var apoyos: Array[int] = [2, 6]
## pisadas distintas: se elige una al azar sin repetir la anterior (con dos, se alternan)
@export var sonidos: Array[AudioStream] = []
## velocidad de reproduccion: 1 = la original; mas baja, mas lenta y grave. No cambia cada cuanto suena un paso
@export_range(0.5, 1.5, 0.01) var velocidad := 1.0
## variacion al azar del tono, para que no suene siempre igual (0,06 = +-6 %)
@export_range(0.0, 0.3, 0.01) var variacion := 0.06
## separacion minima entre pasos: cambiar de postura a medio paso repite el fotograma y no debe sonar dos veces
@export var minimo_ms := 150

var _ultimo := -100000
var _i := -1                       # la ultima pisada que sono
var _azar := RandomNumberGenerator.new()   # propio: el general lleva semilla fija para los pilotos
@onready var _cuerpo: AnimatedSprite2D = $"../Cuerpo"


func _ready() -> void:
	_cuerpo.frame_changed.connect(_al_cambiar_fotograma)


func _al_cambiar_fotograma() -> void:
	if not (_cuerpo.animation in animaciones and _cuerpo.frame in apoyos):
		return
	var ahora := Time.get_ticks_msec()
	if ahora - _ultimo < minimo_ms:
		return
	_ultimo = ahora
	if not sonidos.is_empty():
		var n := sonidos.size()
		_i = _azar.randi_range(0, n - 1) if _i < 0 or n == 1 else (_i + _azar.randi_range(1, n - 1)) % n
		stream = sonidos[_i]
	pitch_scale = velocidad * _azar.randf_range(1.0 - variacion, 1.0 + variacion)
	play()
