extends SceneTree
## Pasa las hojas de perfil de un personaje (assets/characters/<nombre>/<nombre>_side.json + png) al SpriteFrames
## <nombre>.tres que usa su escena en scenes/characters/. Ejecutar tras regenerar unas hojas:
##   godot --headless --path . --script tools/godot/hojas_a_tres.gd -- novicio_c guardia ...
## Si el .tres ya existe se respetan la velocidad y el bucle de cada animacion (se ajustan en el editor); solo se
## rehacen los fotogramas. La escena no se toca. Halbert no pasa por aqui: su .tres lo escribe halbert_anims.py.

const ONE_SHOT := ["land", "hit", "death", "cast", "attack", "rise", "summon"]


func _initialize() -> void:
	for n in OS.get_cmdline_user_args():
		print(n, ": ", error_string(save_frames(n)))
	quit()


static func save_frames(char_name: String, fps := {}) -> Error:
	var dir := "res://assets/characters/%s/" % char_name
	var path := dir + char_name + ".tres"
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + char_name + "_side.json"))
	var old: SpriteFrames = load(path) if ResourceLoader.exists(path) else null
	var sf := SpriteFrames.new()
	sf.remove_animation(&"default")
	var cell := Vector2(meta["cell"][0], meta["cell"][1])
	for an: String in meta["anims"]:
		var tex: Texture2D = load(dir + String(meta["anims"][an]))
		var kept := old != null and old.has_animation(an)
		sf.add_animation(an)
		sf.set_animation_speed(an, old.get_animation_speed(an) if kept else float(fps.get(an, 12.0)))
		sf.set_animation_loop(an, old.get_animation_loop(an) if kept else not an in ONE_SHOT)
		for i in int(meta["frames"][an]):
			var at := AtlasTexture.new()
			at.atlas = tex
			at.region = Rect2(Vector2(i * cell.x, 0), cell)
			sf.add_frame(an, at)
	return ResourceSaver.save(sf, path)
