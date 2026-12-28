class_name StatusEffects
extends Node
## Componente generico de estados alterados: acumulaciones, duracion, ralentizacion, inmovilizacion,
## dano por segundo y bonificacion al siguiente golpe. Se anade como hijo de cualquier entidad; la entidad
## escucha las senales para su respuesta visual. La tabla de reacciones (Combat) consulta has / stacks_of.

signal applied(data: StatusData, stacks: int)       ## aplicado o acumulado
signal expired(data: StatusData)                    ## se acabo la duracion (o se consumio)
signal root_started(data: StatusData)
signal root_ended(data: StatusData)
signal ticked(data: StatusData, damage: float)      ## dano periodico

var _active := {}  # id -> {"data", "stacks", "time", "root", "tick", "permanent", "source", "charge"}
## resistencia a quedar inmovil (EnemyData.root_resist): las cargas que inmovilizan son max_stacks x root_resist;
## stacks (lo que ven el HUD, la ralentizacion y las reacciones) sigue topado en max_stacks
var root_resist := 1.0
## tras una inmovilizacion, segundos sin poder quedar inmovil otra vez (EnemyData.root_immunity)
var root_immunity := 0.0
## tope de cargas por estado (EnemyData.status_caps): por debajo de max_stacks no llega a inmovilizar
var stack_caps := {}
var _immune := 0.0


## max_root (>= 0): tope de inmovilizacion para quien lo sufre (Halbert no queda inmovil mas de 0,8 s)
## power: viene de un ataque potente; sus cargas cuentan enteras contra root_resist (lo atraviesan)
func apply(data: StatusData, stacks := 1, source: StringName = &"", permanent := false, max_root := -1.0,
		power := false) -> void:
	var e: Dictionary = _active.get(data.id, {})
	if e.is_empty():
		e = {"data": data, "stacks": 0, "time": 0.0, "root": 0.0, "tick": data.tick, "permanent": false,
			"source": source, "charge": 0}
		_active[data.id] = e
	e["permanent"] = e["permanent"] or permanent
	e["source"] = source
	if e["root"] > 0.0:
		return  # inmovilizado: no se encadena otra inmovilizacion
	e["stacks"] = mini(e["stacks"] + stacks, mini(int(stack_caps.get(data.id, data.max_stacks)), data.max_stacks))
	e["charge"] += stacks * (ceili(root_resist) if power else 1)
	e["time"] = data.duration
	applied.emit(data, e["stacks"])
	var need := ceili(data.max_stacks * root_resist)
	if data.root_at_max and e["stacks"] >= data.max_stacks and e["charge"] >= need and _immune <= 0.0:
		e["root"] = data.root_duration if max_root < 0.0 else minf(data.root_duration, max_root)
		root_started.emit(data)


func remove(id: StringName) -> void:
	if not _active.has(id):
		return
	var e: Dictionary = _active[id]
	_active.erase(id)
	if e["root"] > 0.0:
		_immune = root_immunity
		root_ended.emit(e["data"])
	expired.emit(e["data"])


func clear_all() -> void:
	for id in _active.keys():
		remove(id)


func has(id: StringName) -> bool:
	return _active.has(id)


func get_data(id: StringName) -> StatusData:
	return _active[id]["data"] if _active.has(id) else null


func source_of(id: StringName) -> StringName:
	return _active[id]["source"] if _active.has(id) else &""


func stacks_of(id: StringName) -> int:
	return _active[id]["stacks"] if _active.has(id) else 0


func ids() -> Array:
	return _active.keys()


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
	_immune = maxf(_immune - delta, 0.0)
	for id in _active.keys():
		if not _active.has(id):
			continue
		var e: Dictionary = _active[id]
		var d: StatusData = e["data"]
		if d.dps_by_stacks.size() > 0:
			e["tick"] -= delta
			if e["tick"] <= 0.0:
				e["tick"] += d.tick
				var dps: float = d.dps_by_stacks[clampi(e["stacks"] - 1, 0, d.dps_by_stacks.size() - 1)]
				ticked.emit(d, dps * d.tick)
				if not _active.has(id):
					continue
		if e["root"] > 0.0:
			e["root"] -= delta
			if e["root"] <= 0.0:
				# la inmovilizacion consume el estado
				e["root"] = 0.0
				_immune = root_immunity
				root_ended.emit(d)
				_active.erase(id)
				expired.emit(d)
			continue
		if e["permanent"]:
			continue
		e["time"] -= delta
		if e["time"] <= 0.0:
			_active.erase(id)
			expired.emit(d)
