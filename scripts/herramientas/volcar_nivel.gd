extends SceneTree
## Lee scenes/nivel_escuela.tscn (no la escribe nunca) y deja:
## - data/levels/escuela_fase1.json: VOLCADO de las escenas en el formato de siempre, para los generadores
##   (fondo_p1.py, fondos_hd.py, velas_sitios.py...). Lleva "_volcado": no se edita a mano; el juego no lo lee.
##   Sus "solidos" y "repisas" salen del mapa (lo pintado en Muros y Plataformas mas lo de todo el nivel).
## - data/mapa_escuela.json: el mapa (salas con id, nombre, planta, rect, salidas con destino, secreta, altares) y
##   comprueba que las salidas casan: cada destino existe y tiene una salida de vuelta.
##   Godot --headless --path . --script res://scripts/herramientas/volcar_nivel.gd     (mapa_escuela.bat)

const VOLCADO := "res://data/levels/escuela_fase1.json"
const MAPA := "res://data/mapa_escuela.json"


func _init() -> void:
	var raiz: Node = load(NivelEscena.ESCENA).instantiate()
	var d := NivelEscena.datos(raiz)
	var map: Array = Level.build_map(d)
	var v := d.duplicate(true)
	v.erase("_celdas")
	v.erase("_velas")
	v["_volcado"] = "Volcado de scenes/nivel_escuela.tscn (mapa_escuela.bat). No se edita: se edita la escena."
	v["repisas"] = _repisas(map, d)
	v["solidos"] = _solidos(map, d)
	_escribe(VOLCADO, v)
	var avisos: Array = []
	var mapa := mapa_de(raiz, d, avisos)
	_escribe(MAPA, mapa)
	print("volcado: %s (%d salas)" % [VOLCADO, d["salas"].size()])
	print("mapa: %s (%d salas, %d secretas)" % [MAPA, mapa["salas"].size(), mapa["salas"].filter(func(s): return s["secreta"]).size()])
	for a in avisos:
		print("AVISO: " + a)
	print("salidas: todo casa" if avisos.is_empty() else "salidas: %d avisos" % avisos.size())
	raiz.free()
	quit(0 if avisos.is_empty() else 1)


static func _enteros(v: Variant) -> Variant:
	## las casillas enteras, sin ".0": los generadores (Python) las usan para indexar y cortar
	if v is float and v == floorf(v):
		return int(v)
	if v is Array:
		return Array(v).map(_enteros)
	if v is Dictionary:
		var d := {}
		for k in v:
			d[k] = _enteros(v[k])
		return d
	return v


func _escribe(ruta: String, v: Dictionary) -> void:
	var txt := JSON.stringify(_enteros(v), " ", false)
	if FileAccess.file_exists(ruta) and FileAccess.get_file_as_string(ruta) == txt:
		return                       # igual que estaba: no parece un cambio (la referencia de las velas mira la fecha)
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	f.store_string(txt)
	f.close()


func _repisas(map: Array, d: Dictionary) -> Array:
	## tramos de repisa del mapa, sin las de las zonas secretas (van en su ficha)
	var de_zona := {}
	for z in d.get("zonas_secretas", []):
		for r in z.get("repisas", []):
			for x in range(int(r[0]), int(r[2])):
				de_zona[Vector2i(x, int(r[1]))] = true
	var out: Array = []
	for y in map.size():
		var x := 0
		while x < String(map[y]).length():
			if map[y][x] != "=" or de_zona.has(Vector2i(x, y)):
				x += 1
				continue
			var x0 := x
			while x < String(map[y]).length() and map[y][x] == "=":
				x += 1
			out.append([x0, y, x])
	return out


func _solidos(map: Array, d: Dictionary) -> Array:
	## piedra suelta dentro de las salas, en rectangulos; la roca de alrededor no cuenta
	var out: Array = []
	for k in d["salas"]:
		var r: Array = d["salas"][k]
		var abiertos := {}        # [x0, x1] -> rectangulo que sigue en la fila siguiente
		for y in range(int(r[1]), int(r[3])):
			var siguen := {}
			var x := int(r[0])
			while x < int(r[2]):
				if map[y][x] != "#":
					x += 1
					continue
				var x0 := x
				while x < int(r[2]) and map[y][x] == "#":
					x += 1
				var c := [x0, x]
				if abiertos.has(c):
					abiertos[c][3] = y + 1
				else:
					abiertos[c] = [x0, y, x, y + 1]
					out.append(abiertos[c])
				siguen[c] = abiertos[c]
			abiertos = siguen
	return out


static func mapa_de(raiz: Node, d: Dictionary, avisos: Array) -> Dictionary:
	var salas: Array = []
	var por_clave := {}
	for s in NivelEscena.salas_de(raiz):
		var r := s.rect()
		var e := {"id": s.id, "nombre": s.nombre, "planta": s.planta, "tipo": s.tipo, "secreta": s.secreta,
				"visible": s.visible_en_mapa, "rect": [r.position.x, r.position.y, r.end.x, r.end.y], "salidas": [],
				"altares": []}
		var g := s.get_node_or_null("Salidas")
		if g:
			for n in g.get_children():
				if n is SalidaSala:
					var o := s.origen() + Vector2i((n.position / Sala.T).round())
					e["salidas"].append({"lado": n.lado, "destino": n.destino, "clase": n.clase,
							"rect": [o.x, o.y, o.x + n.tamano.x, o.y + n.tamano.y]})
		for a in d.get("altares", []) + d.get("altares_padre", []).map(func(p): return p["pos"]):
			if r.grow(1).has_point(Vector2i(int(a[0]), int(a[1]) - 1)):
				e["altares"].append([a[0], a[1]])
		salas.append(e)
		por_clave[s.clave()] = e
	for clave in ["muros_falsos", "zonas_secretas"]:
		for z in d.get(clave, []):
			if z.has("sala"):
				salas.append({"id": z["id"], "nombre": z["nombre"], "planta": null, "tipo": "interior", "secreta": true,
						"visible": false, "rect": z["sala"], "salidas": [], "altares": []})
	# una sala que es ella misma el hueco (la boca del tunel) tiene la vuelta por el mismo sitio, sin nodo propio
	var opuesto := {"izquierda": "derecha", "derecha": "izquierda", "arriba": "abajo", "abajo": "arriba"}
	for k in por_clave:
		for sa in por_clave[k]["salidas"]:
			var otra: Dictionary = por_clave.get(sa["destino"], {})
			if otra.is_empty() or not _rect(otra["rect"]).intersects(_rect(sa["rect"])):
				continue
			if not otra["salidas"].any(func(o): return o["destino"] == k and o["rect"] == sa["rect"]):
				otra["salidas"].append({"lado": opuesto[sa["lado"]], "destino": k, "clase": sa["clase"], "rect": sa["rect"]})
	# dos salas pegadas y abiertas la una a la otra (huerto y claustro) no tienen paso: la salida es el borde libre
	var map: Array = Level.build_map(d)
	for a in por_clave:
		for b in por_clave:
			var ra := _rect(por_clave[a]["rect"])
			var rb := _rect(por_clave[b]["rect"])
			if ra.end.x != rb.position.x or por_clave[a]["salidas"].any(func(o): return o["destino"] == b):
				continue
			var y0 := -1
			for y in range(maxi(ra.position.y, rb.position.y), mini(ra.end.y, rb.end.y) + 1):
				var libre: bool = y < mini(ra.end.y, rb.end.y) and map[y][ra.end.x - 1] != "#" and map[y][ra.end.x] != "#"
				if libre and y0 < 0:
					y0 = y
				elif not libre and y0 >= 0:
					if y - y0 >= 4:
						por_clave[a]["salidas"].append({"lado": "derecha", "destino": b, "clase": "paso", "rect": [ra.end.x - 1, y0, ra.end.x + 1, y]})
						por_clave[b]["salidas"].append({"lado": "izquierda", "destino": a, "clase": "paso", "rect": [ra.end.x - 1, y0, ra.end.x + 1, y]})
					y0 = -1
	# salidas: el destino existe y tiene una salida de vuelta por el mismo hueco
	for k in por_clave:
		for sa in por_clave[k]["salidas"]:
			var dest: String = sa["destino"]
			if dest == "":
				if sa["clase"] != "cerrado":
					avisos.append("%s: salida %s sin destino" % [k, sa["lado"]])
				continue
			if not por_clave.has(dest):
				avisos.append("%s: la salida %s lleva a «%s», que no existe" % [k, sa["lado"], dest])
				continue
			var vuelta: bool = por_clave[dest]["salidas"].any(func(o): return o["destino"] == k and o["rect"] == sa["rect"])
			if not vuelta:
				avisos.append("%s: la salida %s lleva a %s, pero %s no tiene salida de vuelta por ese hueco" % [k, sa["lado"], dest, dest])
	return {"nivel": d.get("nombre", ""), "tamano": d.get("tamano", []), "salas": salas}


static func _rect(r: Array) -> Rect2i:
	return Rect2i(int(r[0]), int(r[1]), int(r[2]) - int(r[0]), int(r[3]) - int(r[1]))
