class_name Vfx
## Efectos sencillos construidos por codigo: estallidos de esquirlas, destellos y luces.

static var _radial: GradientTexture2D
static var _add_mat: CanvasItemMaterial


static func radial() -> GradientTexture2D:
	if _radial == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.35, Color(1, 1, 1, 0.55))
		_radial = GradientTexture2D.new()
		_radial.gradient = g
		_radial.fill = GradientTexture2D.FILL_RADIAL
		_radial.fill_from = Vector2(0.5, 0.5)
		_radial.fill_to = Vector2(1.0, 0.5)
		_radial.width = 128
		_radial.height = 128
	return _radial


static func additive() -> CanvasItemMaterial:
	if _add_mat == null:
		_add_mat = CanvasItemMaterial.new()
		_add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return _add_mat


static func glow_sprite(color: Color, size_px: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = radial()
	s.material = additive()
	s.modulate = color
	s.scale = Vector2.ONE * size_px / 128.0
	return s


static func point_light(color: Color, radius_px: float, energy: float) -> PointLight2D:
	var l := PointLight2D.new()
	l.texture = radial()
	l.color = color
	l.energy = energy
	l.texture_scale = radius_px / 64.0
	return l


static func _auto_free(n: Node, t: float) -> void:
	n.get_tree().create_timer(t).timeout.connect(n.queue_free)


static func shard_burst(parent: Node, ground_pos: Vector2, h_units: float, tex: Texture2D, cells: int,
		color: Color, count: int, away: Vector2 = Vector2.ZERO, power := 1.0) -> void:
	## estallido de esquirlas que saltan y caen hacia su suelo, con destello y luz breve
	var root := Node2D.new()
	root.position = ground_pos
	parent.add_child(root)
	var hv := Iso.height(h_units)
	var p := CPUParticles2D.new()
	p.position = hv
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = count
	p.lifetime = 0.75
	p.texture = tex
	var m := CanvasItemMaterial.new()
	m.particles_animation = true
	m.particles_anim_h_frames = cells
	m.particles_anim_v_frames = 1
	m.particles_anim_loop = false
	p.material = m
	p.anim_offset_max = 1.0
	p.direction = away.normalized() if away.length() > 0.01 else Vector2(0, -1)
	p.spread = 70.0 if away.length() > 0.01 else 180.0
	p.initial_velocity_min = 140.0 * power
	p.initial_velocity_max = 380.0 * power
	p.gravity = Vector2(0, 900)
	p.angular_velocity_min = -720.0
	p.angular_velocity_max = 720.0
	p.angle_min = 0.0
	p.angle_max = 360.0
	p.scale_amount_min = 0.55 * power
	p.scale_amount_max = 1.0 * power
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 1))
	fade.add_point(0.7, Color(1, 1, 1, 0.9))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0))
	p.color_ramp = fade
	p.emitting = true
	root.add_child(p)
	# chispas aditivas
	var sp := CPUParticles2D.new()
	sp.position = hv
	sp.one_shot = true
	sp.explosiveness = 0.9
	sp.amount = count
	sp.lifetime = 0.35
	sp.texture = radial()
	sp.material = additive()
	sp.spread = 180.0
	sp.gravity = Vector2.ZERO
	sp.initial_velocity_min = 120.0 * power
	sp.initial_velocity_max = 320.0 * power
	sp.scale_amount_min = 0.06
	sp.scale_amount_max = 0.14
	sp.color = color.lightened(0.4)
	var f2 := Gradient.new()
	f2.set_color(0, Color(1, 1, 1, 1))
	f2.set_color(1, Color(1, 1, 1, 0))
	sp.color_ramp = f2
	sp.emitting = true
	root.add_child(sp)
	# destello
	var fl := glow_sprite(color.lightened(0.5), 150.0 * power)
	fl.position = hv
	root.add_child(fl)
	var tw := fl.create_tween()
	tw.tween_property(fl, "scale", fl.scale * 1.6, 0.18)
	tw.parallel().tween_property(fl, "modulate:a", 0.0, 0.18)
	var li := point_light(color, 170.0 * power, 1.3)
	root.add_child(li)
	var tl := li.create_tween()
	tl.tween_property(li, "energy", 0.0, 0.25)
	_auto_free(root, 1.0)


static func float_text(parent: Node, pos: Vector2, text: String, color: Color) -> void:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 38)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 10)
	l.position = pos + Vector2(randf_range(-18, 18) - 20, 0)
	l.z_index = 100
	parent.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 70.0, 0.8).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.8).set_delay(0.35)
	tw.tween_callback(l.queue_free)
