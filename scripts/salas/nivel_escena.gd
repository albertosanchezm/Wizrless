@tool
class_name NivelEscena
extends Node2D
## Escena del nivel (scenes/nivel_escuela.tscn): instancia las salas (scenes/salas/<id>.tscn) en su sitio.
## Piloto: las salas que estan aqui mandan sobre el json (data/levels/escuela_fase1.json) en lo suyo (su rect, su
## interior de muros y repisas, sus muebles y sus puertas); el resto del nivel sigue saliendo del json.
## Lo activa Ajustes.nivel_escenas; con false el juego es el de siempre, solo json.

const ESCENA := "res://scenes/nivel_escuela.tscn"


static func activo() -> bool:
	return Ajustes.nivel_escenas and OS.get_environment("NIVEL") != "json" and ResourceLoader.exists(ESCENA)


static func salas_de(raiz: Node) -> Array[Sala]:
	var out: Array[Sala] = []
	for n in raiz.get_children():
		if n is Sala:
			out.append(n)
	return out


## lo que cada sala de la escena manda en los datos del nivel (antes de construir el mapa)
static func aplica_datos(d: Dictionary, raiz: Node) -> void:
	for s in salas_de(raiz):
		var o := s.origen()
		var r := s.rect()
		var clave := s.clave()
		var viejo: Array = d["salas"].get(clave, [r.position.x, r.position.y, r.end.x, r.end.y])
		var ocupa := Rect2i(int(viejo[0]), int(viejo[1]), int(viejo[2]) - int(viejo[0]), int(viejo[3]) - int(viejo[1]) + 1)
		d["salas"][clave] = [float(r.position.x), float(r.position.y), float(r.end.x), float(r.end.y)]
		# muebles: fuera los del json que caian en la sala; dentro los de la escena
		var muebles: Array = d.get("muebles", []).filter(func(m): return not ocupa.has_point(Vector2i(int(m[1]), int(m[2]))))
		for m in _hijos(s, "Muebles"):
			if m is MuebleSala:
				var pie: Vector2 = (s.position + m.position) / Sala.T
				var it: Array = [m.pieza, _num(pie.x - 0.5), _num(pie.y)]
				var opts := {}
				if m.volteado:
					opts["flip"] = true
				if m.repisa:
					opts["repisa"] = true
				if not opts.is_empty():
					it.append(opts)
				muebles.append(it)
		d["muebles"] = muebles
		# puertas: las de la escena sustituyen a las del json con el mismo id
		var puertas: Array = d.get("puertas", [])
		for p in _hijos(s, "Puertas"):
			if p is Puerta:
				puertas = puertas.filter(func(q): return String(q["id"]) != p.id)
				var pie: Vector2 = (s.position + p.position) / Sala.T
				puertas.append({"id": p.id, "pos": [_num(pie.x), _num(pie.y)], "abierta": p.abierta})
		d["puertas"] = puertas


## el interior de cada sala sale de sus capas Muros y Plataformas (despues de construir el mapa)
static func aplica_mapa(map: Array, raiz: Node) -> void:
	for s in salas_de(raiz):
		var muros := s.get_node_or_null("Muros") as TileMapLayer
		var repisas := s.get_node_or_null("Plataformas") as TileMapLayer
		var o := s.origen()
		for y in s.tamano.y:
			var fila: String = map[o.y + y]
			var nueva := ""
			for x in s.tamano.x:
				var c := Vector2i(x, y)
				nueva += "#" if muros and muros.get_cell_source_id(c) != -1 else ("=" if repisas and repisas.get_cell_source_id(c) != -1 else ".")
			map[o.y + y] = fila.substr(0, o.x) + nueva + fila.substr(o.x + s.tamano.x)


static func _hijos(s: Node, grupo: String) -> Array:
	var n := s.get_node_or_null(grupo)
	return n.get_children() if n else []


static func _num(v: float) -> float:
	## casillas (como numero del json); si se ha arrastrado fuera de la rejilla, con el decimal
	return snappedf(v, 0.001)
