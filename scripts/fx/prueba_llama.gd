extends Node2D
## Banco de pruebas de la llama (scenes/fx/prueba_llama.tscn): velas de cada tipo sobre piedra oscura, de cerca.
## Con LLAMA_FOTOS=<carpeta> guarda LLAMA_N fotogramas (para el gif) y sale.

const LLAMA := preload("res://scenes/fx/llama.tscn")
var _n := 0
var _t := 0.0


func _ready() -> void:
	var tipos := [["pared", 1.0], ["mesa", 0.8], ["pie", 1.0], ["altar", 0.75]]
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/props/velas/velas_kit.json"))["piezas"]
	var x := -300.0
	for t in tipos:
		var k: Dictionary = kit[t[0]]
		var s := Sprite2D.new()
		s.texture = load("res://assets/props/velas/" + String(k["file"]))
		s.centered = false
		var foot := Vector2(x, 120)
		s.position = foot - Vector2(s.texture.get_width() * 0.5, s.texture.get_height())
		add_child(s)
		for m in k["mechas"]:
			var l: Llama = LLAMA.instantiate()
			l.position = foot + Vector2(m[0], m[1])
			l.tamano = t[1]
			add_child(l)
		x += 200.0
	for tam in [1.3, 2.6]:
		var l: Llama = LLAMA.instantiate()
		l.position = Vector2(x, 100)
		l.tamano = tam
		l.luz_energia = 0.5
		add_child(l)
		x += 160.0


func _process(delta: float) -> void:
	_t += delta
	if OS.get_environment("LLAMA_APAGA") != "" and _t > 0.3 and _t - delta <= 0.3:
		for c in get_children():
			if c is Llama:
				c.activa(false)
	if OS.get_environment("LLAMA_APAGA") != "" and _t > 0.6 and _t - delta <= 0.6:
		for c in get_children():
			if c is Llama:
				c.activa(true)
	var dir := OS.get_environment("LLAMA_FOTOS")
	if dir == "" or _t < 1.0:
		return
	if _n >= int(OS.get_environment("LLAMA_N") if OS.get_environment("LLAMA_N") != "" else "1"):
		get_tree().quit()
		return
	get_viewport().get_texture().get_image().save_png(dir + "/llama_%03d.png" % _n)
	_n += 1
