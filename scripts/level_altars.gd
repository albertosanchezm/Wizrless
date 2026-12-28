extends Node2D
## Altares de un nivel (hijo de Level, desde los datos del json; sin class_name, como level_secrets.gd) y la
## partida guardada en disco.
##   "altares":        [[x, y], ...]  normales, de la Orden: siempre a la vista. Con el alma negativa pueden romperse
##                     al encenderlos (prob_rotura).
##   "altares_padre":  [{id, pos: [x, y], accion}]  del padre de Halbert: ocultos hasta que Halbert hace esa mala
##                     accion (mala_accion); nunca se rompen.
## Se usan con W, F o Y: Halbert se arrodilla, el altar arde, cura, fija la reaparicion y guarda. Solo arde el
## ultimo usado. No se pueden usar en plena emboscada ni durante el combate con el jefe.
## Dibujos: tools/artgen/pixel/altares_juego.py. Pilotos: no leen ni guardan partida salvo con PARTIDA=ruta.

const DIR := "res://assets/props/altares/"
const CELDA := Vector2(448.0, 460.0)   # ancho de fotograma y suelo del dibujo, en unidades de mundo
const FPS := 10.0
const ALCANCE := 150.0                 # distancia a la que se puede usar
const LUZ_ORDEN := Color(1.0, 0.78, 0.5)
const LUZ_PADRE := Color(1.0, 0.42, 0.22)
const HOJAS := {"orden_dormido": 1, "orden_encendido": 8, "orden_rompe": 18, "orden_roto": 1,
		"padre_dormido": 1, "padre_encendido": 8, "padre_emerge": 20}
const T_PRENDE := 0.5                  # s de rodillas hasta que prende (o se rompe)
const T_LEVANTA := 1.3
const T_LEVANTA_ROTO := 2.1
const T_FIN := 0.45

var level: Level
var main: Node
var altares: Array = []                # Altar, primero los normales y luego los del padre
var actual := -1                       # el que arde
var racha := false                     # el ultimo intento acabo en rotura: el siguiente no se rompe
var fresh := true                      # sin partida cargada
var _save := {}                        # partida cargada, hasta aplicarla
var _rng := RandomNumberGenerator.new()
var _uso: Altar = null                 # altar en uso
var _uso_t := 0.0
var _uso_hecho := false
var _uso_hp := 0.0
var _fin := 0.0
var _prev := true


static func prob_rotura(alma: float) -> float:
	## 0 hasta altar_alma_riesgo; desde ahi, de altar_rotura_min a altar_rotura_max con el alma a -100
	if alma > Ajustes.altar_alma_riesgo:
		return 0.0
	return remap(alma, Ajustes.altar_alma_riesgo, -100.0, Ajustes.altar_rotura_min, Ajustes.altar_rotura_max)


func setup(l: Level) -> void:
	## antes de montar el nivel: la partida fija el inicio y la emboscada ya superada
	level = l
	main = l.main
	_rng.randomize()                   # la semilla global es fija
	_save = _leer().get(level.data["nombre"], {})
	if main.get_tree().root.has_meta("desde_cero"):
		main.get_tree().root.remove_meta("desde_cero")
		_save = {}
	if not _save.is_empty():
		fresh = false
		level.checkpoint = Vector2(_save["pos"][0], _save["pos"][1])
		level.waves_state = 3 if _save["emboscada"] else 0


func _ready() -> void:
	for p in level.altars():
		_nuevo("n%d" % altares.size(), Level.feet(p), "")
	for d in level.data.get("altares_padre", []):
		_nuevo(d["id"], Level.feet(d["pos"]), d["accion"])
	if not _save.is_empty():
		_aplicar(_save)
		_save = {}


func _nuevo(id: String, foot: Vector2, accion: String) -> void:
	var a := Altar.new()
	a.id = id
	a.accion = accion
	a.position = foot
	a.main = main
	a.z_index = -8
	add_child(a)
	altares.append(a)


# ---------------------------------------------------------------- uso
func _process(delta: float) -> void:
	var pulsa := _interactuar()
	if _uso != null:
		_usar(delta)
		return
	var h: Halbert = main.halbert
	if main.combat.soul >= 0.0:
		for a in altares:
			if a.estado == "roto":
				a.recompone()
	if main.player_dead or main.frozen or main.input_locked or main.dialogue_active:
		return
	var cerca := -1
	for i in altares.size():
		var a: Altar = altares[i]
		a.cerca = a.usable() and absf(h.position.x - a.position.x) < ALCANCE and absf(h.position.y - a.position.y) < 40.0 \
				and not _combate()
		if a.cerca:
			cerca = i
	if cerca < 0 or not h.is_on_floor():
		return
	var solo: bool = main.pilot != null and main.pilot.get("interact") == null   # pilotos antiguos: al pasar
	if solo:
		if cerca != actual or main.player_hp < main.PLAYER_HP or main.mana < main.MAGIC.max_mana:
			_encender(cerca)
	elif pulsa:
		_uso = altares[cerca]
		_uso_t = 0.0
		_uso_hecho = false
		_uso_hp = main.player_hp
		_fin = T_LEVANTA
		main.frozen = true
		main.input_locked = true
		h.velocity = Vector2.ZERO
		if absf(_uso.position.x - h.position.x) > 8.0:
			h.facing = signf(_uso.position.x - h.position.x)
		h.show_anim("kneel_in", 99.0)


func _interactuar() -> bool:
	var d: bool
	if main.pilot:
		d = main.pilot.get("interact") == true
	else:
		d = Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_F) \
				or Input.is_joy_button_pressed(0, JOY_BUTTON_Y)
	var p := d and not _prev
	_prev = d
	return p


func _combate() -> bool:
	return level.waves_state == 1 or (level.fight != null and level.fight.active())


func _usar(delta: float) -> void:
	var h: Halbert = main.halbert
	_uso_t += delta
	if main.player_dead or main.player_hp < _uso_hp:   # un golpe le levanta
		_soltar()
		return
	if not _uso_hecho and _uso_t >= T_PRENDE:
		_uso_hecho = true
		h.show_anim("kneel_loop", 99.0)
		if not _encender(altares.find(_uso)):
			_fin = T_LEVANTA_ROTO
		_uso_hp = main.player_hp
	elif _uso_t >= _fin + T_FIN:
		_soltar()
	elif _uso_t >= _fin and h.body.animation != &"kneel_out":
		h.show_anim("kneel_out", 99.0)


func _soltar() -> void:
	_uso = null
	main.frozen = main.dialogue_active
	main.input_locked = false
	if not main.player_dead:
		main.halbert.show_anim("idle", 0.0)


func _encender(i: int) -> bool:
	## false si se rompe
	var a: Altar = altares[i]
	if a.accion == "" and i != actual:
		if not racha and _rng.randf() < prob_rotura(main.combat.soul):
			racha = true
			a.rompe()
			_apuntar_rotura()
			return false
		racha = false
	if actual >= 0 and actual != i:
		altares[actual].apaga()
	actual = i
	a.enciende()
	main.heal_player()
	if not level.debug_start():        # depuracion: se reaparece siempre junto a la arena
		level.checkpoint = a.position
	guardar()
	return true


func mala_accion(accion: String) -> void:
	for a in altares:
		if a.accion == accion and a.estado == "oculto":
			a.emerge()


# ---------------------------------------------------------------- partida
func _ruta() -> String:
	if OS.get_environment("PARTIDA") != "":
		return OS.get_environment("PARTIDA")
	return "" if main.demo or level.debug_start() or Ajustes.repaso or not Ajustes.guardar_partida else "user://partida.json"


func _leer() -> Dictionary:
	var r := _ruta()
	if r == "" or not FileAccess.file_exists(r):
		return {}
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(r))
	return d["niveles"] if d is Dictionary and d.get("version") == 1 and d.get("niveles") is Dictionary else {}


func _escribir(nivel: Dictionary) -> void:
	var r := _ruta()
	if r == "":
		return
	var todo := _leer()
	todo[level.data["nombre"]] = nivel
	var f := FileAccess.open(r + ".tmp", FileAccess.WRITE)   # primero aparte: un corte no estropea la anterior
	if f == null:
		push_warning("no se puede guardar la partida: %s" % error_string(FileAccess.get_open_error()))
		return
	f.store_string(JSON.stringify({"version": 1, "niveles": todo}, "\t"))
	f.close()
	var err := DirAccess.rename_absolute(ProjectSettings.globalize_path(r + ".tmp"), ProjectSettings.globalize_path(r))
	if err != OK:
		push_warning("no se puede guardar la partida: %s" % error_string(err))


func _ids(estado: String) -> Array:
	return altares.filter(func(a): return a.estado == estado).map(func(a): return a.id)


func guardar() -> void:
	var d := {"pos": [level.checkpoint.x, level.checkpoint.y], "altar": altares[actual].id, "racha": racha,
			"rotos": _ids("roto") + _ids("rompe"), "padre": altares.filter(func(a): return a.accion != "" and a.estado != "oculto").map(func(a): return a.id),
			"alma": main.combat.soul, "vida_max": main.PLAYER_HP, "magia_max": main.MAGIC.max_mana,
			"armas": main.owned.map(func(b): return String(b)), "equipadas": main.equipped.map(func(b): return String(b)),
			"habilidades": main.abilities, "emboscada": level.waves_state == 3, "jefe": level.fight.choice}
	d.merge(level.save_state())
	_escribir(d)


func _apuntar_rotura() -> void:
	## la rotura se guarda al momento, sin guardar lo demas: volver a cargar no repite la tirada
	var d: Dictionary = _leer().get(level.data["nombre"], {})
	if not d.is_empty():
		d["rotos"] = _ids("roto") + _ids("rompe")
		d["racha"] = true
		_escribir(d)


func _aplicar(d: Dictionary) -> void:
	main.combat.soul = d["alma"]
	main.PLAYER_HP = d["vida_max"]
	main.MAGIC.max_mana = d["magia_max"]
	main.owned = d["armas"].map(func(b): return StringName(b))
	main._set_equipped(d["equipadas"].map(func(b): return StringName(b)))
	main.abilities = d["habilidades"]
	main.heal_player()
	racha = d["racha"]
	for i in altares.size():
		var a: Altar = altares[i]
		if a.id in d["rotos"]:
			a.pon("roto")
		elif a.id == d["altar"]:
			actual = i
			a.pon("encendido")
		elif a.id in d["padre"]:
			a.pon("dormido")
	if d["jefe"] != "":
		level.fight.restore(d["jefe"])
	level.load_state(d)


class Altar:
	extends Node2D
	## un altar: estado -> hoja. oculto, emerge, dormido, encendido, rompe, roto
	var id := ""
	var accion := ""                   # mala accion que lo hace salir; "" = normal
	var estado := ""
	var cerca := false                 # Halbert al alcance: respira, para que se note que se puede usar
	var main: Node
	var _s: Sprite2D
	var _luz: PointLight2D
	var _halo: Sprite2D
	var _t := 0.0

	func _ready() -> void:
		_s = Sprite2D.new()
		_s.centered = false
		_s.position = -Vector2(CELDA.x * 0.5, CELDA.y)
		if accion == "":
			_s.modulate = Color(0.68, 0.63, 0.62)   # la piedra clara se quema con las velas de alrededor
		add_child(_s)
		var c := LUZ_ORDEN if accion == "" else LUZ_PADRE
		_luz = Vfx.point_light(c, 460.0, 0.0)
		_luz.position = Vector2(0, -230)
		add_child(_luz)
		_halo = Vfx.glow_sprite(Color(c, 0.0), 420.0)
		_halo.position = Vector2(0, -230)
		add_child(_halo)
		pon("dormido" if accion == "" else "oculto")

	func usable() -> bool:
		return estado in ["dormido", "encendido"]

	func pon(e: String) -> void:
		estado = e
		_t = 0.0
		visible = e != "oculto"
		if visible:
			var h := ("orden_" if accion == "" else "padre_") + e
			_s.texture = load(DIR + h + ".png")
			_s.hframes = HOJAS[h]
			_s.frame = 0

	func enciende() -> void:
		if estado != "encendido":
			pon("encendido")
		_halo.modulate.a = 0.9         # fogonazo; _process lo baja

	func apaga() -> void:
		if estado == "encendido":
			pon("dormido")

	func rompe() -> void:
		pon("rompe")

	func recompone() -> void:
		pon("dormido")
		_halo.modulate.a = 0.6

	func emerge() -> void:
		pon("emerge")
		main.shake(8.0)

	func _process(delta: float) -> void:
		if estado == "oculto":
			return
		_t += delta
		var f := int(_t * FPS)
		var energia := 0.0 if accion == "" else 0.15
		var halo := 0.0
		match estado:
			"encendido":
				_s.frame = f % _s.hframes
				energia = (0.32 if accion == "" else 0.75) + 0.05 * sin(_t * 9.0)
				halo = 0.22 + 0.03 * sin(_t * 7.0)
			"rompe":
				if f == 9 and _s.frame < 9:
					main.shake(9.0)
				_s.frame = mini(f, _s.hframes - 1)
				energia = 0.4 if f < 9 else 0.0
				if f >= _s.hframes:
					pon("roto")
			"emerge":
				_s.frame = mini(f, _s.hframes - 1)
				energia = 0.8
				halo = 0.25
				if f < 14:
					main.shake(2.5)
				if f >= _s.hframes:
					pon("dormido")
		if cerca and usable():
			energia += 0.14 + 0.12 * sin(_t * 4.0)
			halo = maxf(halo, 0.12 + 0.08 * sin(_t * 4.0))
		_luz.energy = move_toward(_luz.energy, energia, 2.5 * delta)
		_halo.modulate.a = move_toward(_halo.modulate.a, halo, 1.2 * delta)
