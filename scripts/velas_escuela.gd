@tool
extends Node2D
## Velas de la escuela, editables a mano (guia: docs/editar_velas.md). Un nodo por sala con sus velas
## (scenes/fx/vela.tscn) en pixeles de juego: esta raiz esta a escala 4 (1 pixel de juego = 4 unidades de mundo).
## RETIRADA (2026-12-28): el juego lee las velas de cada sala (grupo Velas de scenes/salas/escuela/<id>.tscn), no estas.
##
## En el editor pinta detras el nivel tal como se ve en el juego, sin velas ni personajes, a pleno brillo: las
## imagenes horneadas de tools/velas_ref/ (fuera del juego: tools/ no se importa ni se exporta). Se cargan al abrir
## la escena, no se guardan en ella y no se pueden seleccionar. Rehornear: ver HORNEAR.

const REF := "res://tools/velas_ref/"
const HORNEAR := "doble clic en actualizar_referencia_velas.bat, en la carpeta del proyecto (docs/editar_velas.md)"
## lo que cambia lo que se ve detras de las velas: si algo es mas nuevo que el horneado, la referencia esta vieja
const ENTRADAS := ["res://data/levels/escuela_fase1.json", "res://scripts/ajustes.gd",
		"res://assets/props/castillo/muebles_kit.json", "res://assets/environment/escuela_hd/plataformas.json",
		"res://assets/environment/escuela_hd/fondos.json"]
const CARPETAS := ["res://assets/environment/escuela_hd/", "res://assets/props/castillo/", "res://assets/props/escuela/"]

## ver el nivel detras de las velas
@export var ver_referencia := true:
	set(v):
		ver_referencia = v
		if _ref:
			_ref.visible = v
## rejilla de casillas (16 px) encima de la referencia
@export var rejilla_16 := true:
	set(v):
		rejilla_16 = v
		queue_redraw()

var _ref: Node2D
var _aviso := ""
var _nivel_px := Vector2.ZERO


static func firma() -> int:
	## el cambio mas reciente de lo que se hornea (segundos unix)
	var t := 0
	for f in ENTRADAS:
		t = maxi(t, FileAccess.get_modified_time(f))
	for c in CARPETAS:
		for f in DirAccess.get_files_at(c):
			if f.ends_with(".webp") or f.ends_with(".png"):
				t = maxi(t, FileAccess.get_modified_time(c + f))
	return t


func _ready() -> void:
	if Engine.is_editor_hint():
		prepara_referencia()


func prepara_referencia() -> void:
	if _ref:
		_ref.queue_free()
	_ref = Node2D.new()
	_ref.name = "Referencia"
	_ref.z_index = -50
	_ref.visible = ver_referencia
	add_child(_ref, false, Node.INTERNAL_MODE_FRONT)     # interno: ni se guarda ni aparece en el arbol
	var ip := ProjectSettings.globalize_path(REF + "indice.json")
	if not FileAccess.file_exists(ip):
		_aviso = "Falta la referencia del nivel: hornéala (%s)." % HORNEAR
		_avisa()
		return
	var ind: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ip))
	var n := 0
	for sala in ind["salas"]:
		var e: Dictionary = ind["salas"][sala]
		var img := Image.load_from_file(ProjectSettings.globalize_path(REF + String(e["archivo"])))
		if img == null:
			continue
		var s := Sprite2D.new()
		s.texture = ImageTexture.create_from_image(img)
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		s.position = Vector2(e["rect_px"][0], e["rect_px"][1])
		_ref.add_child(s)
		n += 1
	_nivel_px = Vector2(ind.get("nivel_px", [0, 0])[0], ind.get("nivel_px", [0, 0])[1])
	_aviso = ""
	if firma() > int(ind.get("firma", 0)):
		_aviso = "La referencia está vieja (el nivel o sus fondos cambiaron después de hornearla): rehornéala (%s)." % HORNEAR
	_avisa()
	queue_redraw()
	print("velas_escuela: referencia de %d salas%s" % [n, " (VIEJA)" if _aviso != "" else ""])


func _avisa() -> void:
	if _aviso != "":
		push_warning("velas_escuela: " + _aviso)
	update_configuration_warnings()


func _get_configuration_warnings() -> PackedStringArray:
	return PackedStringArray(["Esta escena ya no cuenta: las velas se mueven en cada sala, scenes/salas/escuela/<id>.tscn (docs/editar_velas.md)."])


func _draw() -> void:
	if not Engine.is_editor_hint() or not rejilla_16 or _nivel_px == Vector2.ZERO:
		return
	var c := Color(1, 1, 1, 0.07)
	for x in range(0, int(_nivel_px.x) + 1, 16):
		draw_line(Vector2(x, 0), Vector2(x, _nivel_px.y), c, -1.0)
	for y in range(0, int(_nivel_px.y) + 1, 16):
		draw_line(Vector2(0, y), Vector2(_nivel_px.x, y), c, -1.0)
