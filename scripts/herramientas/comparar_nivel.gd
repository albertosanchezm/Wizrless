extends SceneTree
## Equivalencia json / escenas: monta los datos y el mapa del nivel solo desde el json y con las salas de
## scenes/nivel_escuela.tscn encima, y compara casilla a casilla y entidad a entidad.
##   Godot --headless --path . --script res://scripts/herramientas/comparar_nivel.gd

func _init() -> void:
	var a: Dictionary = Level.load_data("res://data/levels/escuela_fase1.json")
	var b: Dictionary = Level.load_data("res://data/levels/escuela_fase1.json")
	var raiz: Node = load(NivelEscena.ESCENA).instantiate()
	NivelEscena.aplica_datos(b, raiz)
	var ma: Array = Level.build_map(a)
	var mb: Array = Level.build_map(b)
	NivelEscena.aplica_mapa(mb, raiz)
	var fallos := 0
	for y in ma.size():
		for x in String(ma[y]).length():
			if ma[y][x] != mb[y][x]:
				fallos += 1
				if fallos <= 20:
					print("casilla distinta %d,%d: json '%s' escena '%s'" % [x, y, ma[y][x], mb[y][x]])
	print("casillas: %d distintas" % fallos)
	for k in ["muebles", "puertas"]:
		var la: Array = a.get(k, []).map(func(e): return JSON.stringify(e))
		var lb: Array = b.get(k, []).map(func(e): return JSON.stringify(e))
		la.sort()
		lb.sort()
		var faltan := la.filter(func(e): return not lb.has(e))
		var sobran := lb.filter(func(e): return not la.has(e))
		print("%s: %d en json, %d con escenas, faltan %s, sobran %s" % [k, la.size(), lb.size(), faltan, sobran])
		fallos += faltan.size() + sobran.size()
	for s in NivelEscena.salas_de(raiz):
		var ra: Array = a["salas"].get(s.clave(), [])
		if JSON.stringify(ra) != JSON.stringify(b["salas"][s.clave()]):
			print("sala %s: json %s escena %s" % [s.clave(), ra, b["salas"][s.clave()]])
			fallos += 1
	print("salas en escena: %s" % NivelEscena.salas_de(raiz).map(func(s): return s.clave()))
	print("EQUIVALENTE" if fallos == 0 else "DISTINTO (%d)" % fallos)
	raiz.free()
	quit(0 if fallos == 0 else 1)
