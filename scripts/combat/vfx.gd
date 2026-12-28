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
	var hv := Side.height(h_units)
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


static func _sin_luz() -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return m


static func float_text(parent: Node, pos: Vector2, text: String, color: Color, size := 38) -> void:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 10)
	l.position = pos + Vector2(randf_range(-18, 18) - 20, 0)
	l.z_index = 100
	l.material = _sin_luz()
	parent.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 70.0, 0.8).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.8).set_delay(0.35)
	tw.tween_callback(l.queue_free)


static func beam(parent: Node, a: Vector2, b: Vector2, color: Color, width: float, life := 0.18) -> void:
	## haz instantaneo (coordenadas de pantalla absolutas): nucleo claro + halo de color, se desvanece
	var root := Node2D.new()
	parent.add_child(root)
	root.top_level = true
	root.z_index = 50
	for layer in [[width * 2.6, Color(color, 0.35)], [width, Color(color.lightened(0.3), 0.9)],
			[width * 0.35, Color(1, 1, 0.95, 1)]]:
		var l := Line2D.new()
		l.points = PackedVector2Array([a, b])
		l.width = layer[0]
		l.default_color = layer[1]
		l.material = additive()
		l.begin_cap_mode = Line2D.LINE_CAP_ROUND
		l.end_cap_mode = Line2D.LINE_CAP_ROUND
		root.add_child(l)
	var g := glow_sprite(color.lightened(0.4), width * 7.0)
	g.position = b
	root.add_child(g)
	var tw := root.create_tween()
	tw.tween_property(root, "modulate:a", 0.0, life).set_delay(life * 0.3)
	tw.tween_callback(root.queue_free)


static func flame_cone(parent: Node, ground_pos: Vector2, h_units: float, dir_world: Vector2, reach_units: float,
		angle_deg: float, color: Color, amount := 70) -> void:
	## llamarada en cono: llamas aditivas que salen en abanico y se apagan al llegar al alcance
	var root := Node2D.new()
	root.position = ground_pos
	parent.add_child(root)
	var sdir := Side.to_screen(dir_world)
	var p := CPUParticles2D.new()
	p.position = Side.height(h_units) + sdir.normalized() * 30.0
	p.one_shot = true
	p.explosiveness = 0.75
	p.amount = amount
	p.lifetime = 0.42
	p.texture = radial()
	p.material = additive()
	p.direction = sdir.normalized()
	p.spread = angle_deg * 0.5 * (0.55 + 0.45 * sdir.length())  # el abanico se aplana al mirar en profundidad
	var v := reach_units * Side.PPU * sdir.length() / 0.42 * 1.25
	p.initial_velocity_min = v * 0.55
	p.initial_velocity_max = v
	p.damping_min = v * 1.2
	p.damping_max = v * 1.8
	p.gravity = Vector2(0, -80)
	p.scale_amount_min = 0.25
	p.scale_amount_max = 0.55
	var sc := Curve.new()
	sc.add_point(Vector2(0, 0.35))
	sc.add_point(Vector2(0.35, 1.0))
	sc.add_point(Vector2(1, 0.4))
	p.scale_amount_curve = sc
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 0.95, 0.9, 1.0))
	g.add_point(0.2, color.lightened(0.15))
	g.add_point(0.65, Color(color.darkened(0.45), 0.7))
	g.set_color(g.get_point_count() - 1, Color(0.1, 0.02, 0.05, 0.0))
	p.color_ramp = g
	p.emitting = true
	root.add_child(p)
	var li := point_light(color, reach_units * Side.PPU * 0.6, 1.2)
	li.position = sdir * reach_units * Side.PPU * 0.4
	root.add_child(li)
	var tl := li.create_tween()
	tl.tween_property(li, "energy", 0.0, 0.4)
	_auto_free(root, 0.9)


static func fire_burst(parent: Node, ground_pos: Vector2, radius_units: float, color: Color, hot := Color.WHITE,
		power := 1.0) -> void:
	## explosion de fuego en area: bola que se expande, anillo en el suelo, brasas y luz
	var root := Node2D.new()
	root.position = ground_pos
	parent.add_child(root)
	var r_px := radius_units * Side.PPU
	# anillo de onda sobre el suelo (elipse 2:1)
	var ring := Sprite2D.new()
	ring.texture = ring_tex()
	ring.material = additive()
	ring.modulate = color.lightened(0.2)
	ring.scale = Vector2(0.2, 0.1)
	root.add_child(ring)
	var tr := ring.create_tween()
	tr.tween_property(ring, "scale", Vector2(r_px * 2.0 / 128.0, r_px / 128.0), 0.28).set_ease(Tween.EASE_OUT)
	tr.parallel().tween_property(ring, "modulate:a", 0.0, 0.4)
	var p := CPUParticles2D.new()
	p.position = Side.height(0.5)
	p.one_shot = true
	p.explosiveness = 0.95
	p.amount = int(60 * power)
	p.lifetime = 0.6
	p.texture = radial()
	p.material = additive()
	p.spread = 180.0
	p.initial_velocity_min = r_px * 0.8
	p.initial_velocity_max = r_px * 2.2
	p.damping_min = r_px * 2.5
	p.damping_max = r_px * 3.5
	p.gravity = Vector2(0, -160)
	p.scale_amount_min = 0.3 * power
	p.scale_amount_max = 0.7 * power
	var g := Gradient.new()
	g.set_color(0, Color(hot, 1.0))
	g.add_point(0.25, color.lightened(0.1))
	g.add_point(0.7, Color(color.darkened(0.5), 0.6))
	g.set_color(g.get_point_count() - 1, Color(0.05, 0.02, 0.03, 0.0))
	p.color_ramp = g
	p.emitting = true
	root.add_child(p)
	var fl := glow_sprite(Color(hot, 0.7), r_px * 1.3)
	fl.position = Side.height(0.5)
	root.add_child(fl)
	var tw := fl.create_tween()
	tw.tween_property(fl, "modulate:a", 0.0, 0.2)
	var li := point_light(color, r_px * 1.8, 1.1 * power)
	root.add_child(li)
	var tl := li.create_tween()
	tl.tween_property(li, "energy", 0.0, 0.5)
	_auto_free(root, 1.2)


static var _ring: GradientTexture2D


static func ring_tex() -> GradientTexture2D:
	if _ring == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0))
		g.add_point(0.72, Color(1, 1, 1, 0))
		g.add_point(0.86, Color(1, 1, 1, 1))
		g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
		_ring = GradientTexture2D.new()
		_ring.gradient = g
		_ring.fill = GradientTexture2D.FILL_RADIAL
		_ring.fill_from = Vector2(0.5, 0.5)
		_ring.fill_to = Vector2(1.0, 0.5)
		_ring.width = 128
		_ring.height = 128
	return _ring


static func status_particles(d: StatusData, body_scale := 1.0, lift := 0.0) -> CPUParticles2D:
	## particulas de un estado alterado sobre un cuerpo (escarcha, fuego, luz), apagadas al crear
	var p := CPUParticles2D.new()
	p.emitting = false
	p.lifetime = 0.9
	p.position = Side.height(0.9 * body_scale + lift)
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(34, 80) * body_scale
	p.texture = radial()
	p.material = additive()
	p.gravity = Vector2(0, -40)
	p.initial_velocity_min = 0.0
	p.initial_velocity_max = 15.0
	p.scale_amount_min = 0.04
	p.scale_amount_max = 0.09
	p.color = d.tint.lightened(0.35)
	match d.particles:
		&"fire":
			# lenguas de fuego que suben rapido y se apagan
			p.lifetime = 0.55
			p.emission_rect_extents = Vector2(30, 70) * body_scale
			p.gravity = Vector2(0, -260)
			p.initial_velocity_max = 40.0
			p.scale_amount_min = 0.1
			p.scale_amount_max = 0.22
			var sc := Curve.new()
			sc.add_point(Vector2(0, 1))
			sc.add_point(Vector2(1, 0.2))
			p.scale_amount_curve = sc
			p.color = d.tint
		&"light":
			p.lifetime = 0.6
			p.gravity = Vector2.ZERO
			p.emission_rect_extents = Vector2(40, 90) * body_scale
			p.scale_amount_min = 0.05
			p.scale_amount_max = 0.12
	var f := Gradient.new()
	f.set_color(0, Color(1, 1, 1, 0))
	f.add_point(0.25, Color(1, 1, 1, 1))
	f.set_color(f.get_point_count() - 1, Color(1, 1, 1, 0))
	p.color_ramp = f
	return p


static func speech_bubble(parent: Node2D, pos: Vector2, text: String, life := 2.4, font := 26) -> Control:
	## bocadillo de texto sobre un personaje (sigue al personaje: va de hijo suyo)
	## en el mundo (4 unidades = 1 pixel de juego): letra pixel propia a x4 y medidas en pixeles enteros, nitida
	var pc := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("eedcb0")
	sb.border_color = Color("24161a")
	sb.set_border_width_all(4)
	sb.set_corner_radius_all(0)
	sb.anti_aliasing = false
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 4
	pc.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", Dialogo.pixel_font())
	l.add_theme_font_size_override("font_size", Dialogo.FONT_SIZE * 4 * maxi(1, roundi(font / 40.0)))
	l.add_theme_color_override("font_color", Color("24161a"))
	pc.add_child(l)
	pc.material = _sin_luz()          # se lee igual en la penumbra
	l.use_parent_material = true
	pc.z_index = 90
	pc.z_as_relative = false
	parent.add_child(pc)
	pc.modulate.a = 0.0
	# centrado sobre la cabeza y dentro de lo que se ve (una frase larga junto al borde no se sale de la pantalla)
	var place := func():
		var sz := pc.get_combined_minimum_size()
		var p := pos - Vector2(sz.x / 2.0, sz.y)
		var vp := parent.get_viewport()
		if vp:
			var inv := parent.get_global_transform_with_canvas().affine_inverse()
			var view := inv * Rect2(Vector2.ZERO, vp.get_visible_rect().size)
			p.x = clampf(p.x, view.position.x + 16.0, maxf(view.position.x + 16.0, view.end.x - sz.x - 16.0))
		pc.position = (p / 4.0).round() * 4.0   # pixel de juego entero
	place.call()
	pc.resized.connect(place)
	var tw := pc.create_tween()
	tw.tween_property(pc, "modulate:a", 1.0, 0.12)
	tw.tween_interval(life)
	tw.tween_property(pc, "modulate:a", 0.0, 0.3)
	tw.tween_callback(pc.queue_free)
	return pc
