class_name StatusEffects
extends Node
## Componente generico de estados alterados: acumulaciones, duracion, ralentizacion e inmovilizacion.
## Se anade como hijo de cualquier entidad; la entidad escucha las senales para su respuesta visual.
## Base de las futuras reacciones alquimicas (consultar stacks_of / has, consumir con remove).

signal applied(data: StatusData, stacks: int)       ## aplicado o acumulado
signal expired(data: StatusData)                    ## se acabo la duracion (o se consumio)
signal root_started(data: StatusData)
signal root_ended(data: StatusData)

var _active := {}  # id -> {"data": StatusData, "stacks": int, "time": float, "root": float}


func apply(data: StatusData, stacks := 1) -> void:
	var e: Dictionary = _active.get(data.id, {})
	if e.is_empty():
		e = {"data": data, "stacks": 0, "time": 0.0, "root": 0.0}
		_active[data.id] = e
	if e["root"] > 0.0:
		return  # inmovilizado: no se encadena otra inmovilizacion
	e["stacks"] = mini(e["stacks"] + stacks, data.max_stacks)
	e["time"] = data.duration
	applied.emit(data, e["stacks"])
	if data.root_at_max and e["stacks"] >= data.max_stacks:
		e["root"] = data.root_duration
		root_started.emit(data)


func remove(id: StringName) -> void:
	if not _active.has(id):
		return
	var e: Dictionary = _active[id]
	_active.erase(id)
	if e["root"] > 0.0:
		root_ended.emit(e["data"])
	expired.emit(e["data"])


func clear_all() -> void:
	for id in _active.keys():
		remove(id)


func has(id: StringName) -> bool:
	return _active.has(id)


func stacks_of(id: StringName) -> int:
	return _active[id]["stacks"] if _active.has(id) else 0


func active() -> Array:
	## [{data, stacks}] de los estados activos (para HUD / barras)
	var out := []
	for e in _active.values():
		out.append({"data": e["data"], "stacks": e["stacks"]})
	return out


func is_rooted() -> bool:
	for e in _active.values():
		if e["root"] > 0.0:
			return true
	return false


func speed_multiplier() -> float:
	var m := 1.0
	for e in _active.values():
		if e["root"] > 0.0:
			return 0.0
		var d: StatusData = e["data"]
		if d.slow_by_stacks.size() > 0:
			m *= 1.0 - d.slow_by_stacks[clampi(e["stacks"] - 1, 0, d.slow_by_stacks.size() - 1)]
	return m


func _process(delta: float) -> void:
	for id in _active.keys():
		var e: Dictionary = _active[id]
		if e["root"] > 0.0:
			e["root"] -= delta
			if e["root"] <= 0.0:
				# la inmovilizacion consume el estado
				e["root"] = 0.0
				root_ended.emit(e["data"])
				_active.erase(id)
				expired.emit(e["data"])
			continue
		e["time"] -= delta
		if e["time"] <= 0.0:
			_active.erase(id)
			expired.emit(e["data"])
