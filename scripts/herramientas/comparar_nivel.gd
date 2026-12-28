extends SceneTree
## Equivalencia json archivado / escenas: compara clave a clave los datos del nivel (el json de
## data/archivo/escuela_fase1.json frente a lo que monta scenes/nivel_escuela.tscn) y el mapa casilla a casilla.
##   Godot --headless --path . --script res://scripts/herramientas/comparar_nivel.gd
## Sale con 0 si es equivalente.

func _init() -> void:
	var a: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(NivelEscena.JSON_ARCHIVADO))
	var t0 := Time.get_ticks_usec()
	var b: Dictionary = NivelEscena.cargar()
	print("escena del nivel leida en %.1f ms" % ((Time.get_ticks_usec() - t0) / 1000.0))
	var fallos := 0
	# solidos y repisas de dentro de las salas estan pintados en sus Muros y Plataformas: cuentan en el mapa
	for k in a.keys().filter(func(k): return k not in ["solidos", "repisas"]) + b.keys().filter(func(k): return not a.has(k) and k not in ["_celdas", "_velas", "solidos", "repisas"]):
		var va := _norma(a.get(k))
		var vb := _norma(b.get(k))
		if va != vb:
			fallos += 1
			print("DISTINTO %s:\n  json   %s\n  escena %s" % [k, va.left(600), vb.left(600)])
	var ma: Array = Level.build_map(a)
	var mb: Array = Level.build_map(b)
	var c := 0
	for y in ma.size():
		for x in String(ma[y]).length():
			if ma[y][x] != mb[y][x]:
				c += 1
				if c <= 20:
					print("casilla distinta %d,%d: json '%s' escena '%s'" % [x, y, ma[y][x], mb[y][x]])
	print("casillas distintas: %d de %d" % [c, ma.size() * String(ma[0]).length()])
	fallos += c
	print("EQUIVALENTE" if fallos == 0 else "DISTINTO (%d)" % fallos)
	quit(0 if fallos == 0 else 1)


func _norma(v: Variant) -> String:
	## JSON con las claves de los diccionarios ordenadas y los numeros como float
	return JSON.stringify(_f(v), "", true)


func _f(v: Variant) -> Variant:
	if v is int:
		return float(v)
	if v is Array:
		return v.map(func(e): return _f(e))
	if v is Dictionary:
		var d := {}
		for k in v:
			d[k] = _f(v[k])
		return d
	return v
