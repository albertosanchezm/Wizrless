class_name SideFrames
## Carga los sprites de perfil que genera tools/artgen/blender/render_side.py: SpriteFrames del cuerpo (una fila
## por animacion, mirando a la derecha), la hoja del brazo que apunta y los datos del json.

const ONE_SHOT := ["land", "hit", "death", "cast", "attack"]

static var _cache := {}


static func load_char(dir: String, char_name: String, fps := {}) -> Dictionary:
	## {"frames": SpriteFrames, "offset": Vector2 (pies en el origen), "meta": json, "arm_tex": Texture2D}
	var key := dir + char_name
	if _cache.has(key):
		return _cache[key]
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + char_name + "_side.json"))
	var sf := SpriteFrames.new()
	sf.remove_animation(&"default")
	var cw := int(meta["cell"][0])
	var ch := int(meta["cell"][1])
	for an: String in meta["anims"]:
		var tex: Texture2D = load(dir + String(meta["anims"][an]))
		sf.add_animation(an)
		sf.set_animation_speed(an, float(fps.get(an, 12.0)))
		sf.set_animation_loop(an, not an in ONE_SHOT)
		for i in int(meta["frames"][an]):
			var at := AtlasTexture.new()
			at.atlas = tex
			at.region = Rect2(i * cw, 0, cw, ch)
			sf.add_frame(an, at)
	var out := {"frames": sf, "meta": meta, "offset": Vector2(meta["godot_offset"][0], meta["godot_offset"][1])}
	if meta.has("arm"):
		out["arm_tex"] = load(dir + String(meta["arm"]["file"]))
	_cache[key] = out
	return out
