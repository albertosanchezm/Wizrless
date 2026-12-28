class_name Llama
extends Node2D
## Llama de vela con particulas (scenes/fx/llama.tscn): cuerpo de lagrima que nace en la mecha, nucleo casi blanco,
## base azulada tenue, chispa y hilo de humo muy de vez en cuando, y una luz que parpadea con ella. Los materiales
## de proceso son compartidos (assets/fx/llama_*.tres); el tamano escala todo, para usar la misma escena en velas,
## cirios, antorchas y braseros. Solo emite cuando el nivel la activa (sala visible y vecinas): ver Level.

@export var tamano := 1.0
## energia y radio (en unidades de mundo) de la luz; 0 = sin luz
@export var luz_energia := 0.25
@export var luz_radio := 150.0
## textura de las particulas: suave (radial) o de pixel (cuadrado)
@export_enum("suave", "pixel") var textura := "suave"

const COLOR_LUZ := Color(1.0, 0.76, 0.56)    # calida, sin tanto naranja
const TEX := {"suave": preload("res://assets/fx/llama_suave.tres"), "pixel": preload("res://assets/fx/llama_pixel.tres")}

static func activas() -> bool:
	## Ajustes.velas_particulas; VELAS=antes en el entorno vuelve a las velas de sprite para comparar
	return Ajustes.velas_particulas and OS.get_environment("VELAS") != "antes"


var _t := 0.0
var _fase := 0.0
var _activa := true
@onready var _cuerpo: GPUParticles2D = $Cuerpo
@onready var _luz: PointLight2D = $Luz
@onready var _halo: Sprite2D = $Halo


func _ready() -> void:
	_fase = fposmod(global_position.x * 0.0137 + global_position.y * 0.0071, TAU)   # desfase por vela
	var env := OS.get_environment("LLAMA_TEX")
	if env != "":
		textura = env
	scale = Vector2.ONE * tamano
	for p in _particulas():
		p.texture = TEX[textura]
		p.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if textura == "pixel" else CanvasItem.TEXTURE_FILTER_LINEAR
		p.speed_scale = 0.92 + 0.16 * fposmod(_fase * 3.1, 1.0)
		p.seed = int(_fase * 100000.0) + p.get_index()
		p.use_fixed_seed = false
	_luz.color = COLOR_LUZ
	_luz.energy = luz_energia
	_luz.texture_scale = luz_radio / 128.0 / tamano
	_luz.enabled = luz_energia > 0.0
	_t = _fase


func _particulas() -> Array[GPUParticles2D]:
	var out: Array[GPUParticles2D] = []
	for c in get_children():
		if c is GPUParticles2D:
			out.append(c)
	return out


func activa(si: bool) -> void:
	## encender (con preprocesado: al entrar en la sala ya arde) o apagar la emision y la luz
	if si == _activa:
		return
	_activa = si
	for p in _particulas():
		p.emitting = si
		if si:
			p.restart()
	_luz.enabled = si and luz_energia > 0.0
	_halo.visible = si
	set_process(si)


func _process(delta: float) -> void:
	_t += delta
	# vaiven: la mecha no se mueve, el cuerpo se inclina un poco (las particulas ya emitidas siguen su camino)
	var dx := 0.7 * sin(_t * 6.3) + 0.35 * sin(_t * 15.1 + 1.3)
	_cuerpo.position.x = dx
	var f := 1.0 + 0.07 * sin(_t * 9.7) + 0.05 * sin(_t * 23.0 + 0.7) + 0.03 * sin(_t * 3.1)
	_luz.energy = luz_energia * f
	_halo.modulate.a = 0.16 * f
