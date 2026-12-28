shader_type canvas_item;
// destello de impacto, tinte de estado y disolucion en cenizas sobre un sprite con la sombra horneada:
// el destello y el tinte solo afectan a los pixeles opacos (cuerpo), no a la sombra semitransparente

uniform float flash : hint_range(0.0, 1.0) = 0.0;
uniform float tint_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec4 tint_color : source_color = vec4(0.45, 0.85, 1.0, 1.0);
// respuesta del tinte a la luminancia: base + l * ganancia (ganancia baja = conserva el color en pixeles claros)
uniform float tint_floor = 0.35;
uniform float tint_gain = 1.6;
// cenizas: char = carbonizado (0..1), dissolve = cuanto se ha deshecho (0..1)
uniform float char_amount : hint_range(0.0, 1.0) = 0.0;
uniform float dissolve : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec4 ember_color : source_color = vec4(1.0, 0.45, 0.12, 1.0);
// borde de luz de luna: una linea fina por fuera de la silueta (arriba y a los lados, no por debajo), sin tocar
// los pixeles del sprite; rim_px en texeles (los sprites van x4: 4 = un pixel de juego)
uniform float rim_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec4 rim_color : source_color = vec4(0.78, 0.86, 1.0, 1.0);
uniform float rim_px = 4.0;

// alfa del modulate (en fragment COLOR ya viene multiplicado por la textura)
varying float v_alpha;

void vertex() {
	v_alpha = COLOR.a;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	float body = smoothstep(0.75, 0.97, c.a);
	float l = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	vec3 iced = tint_color.rgb * (tint_floor + l * tint_gain) + vec3(0.04, 0.08, 0.12);
	c.rgb = mix(c.rgb, iced, tint_amount * body);
	// carbon: gris ceniza apagado, con algo de la luminancia original para conservar el volumen
	vec3 ash = vec3(0.16, 0.155, 0.15) + vec3(l) * 0.35;
	c.rgb = mix(c.rgb, ash, char_amount * body);
	if (dissolve > 0.0) {
		// ruido de grano fino + grueso; lo que queda por debajo del umbral se ha convertido en ceniza
		float n = texture(noise_tex, UV * 6.0).r * 0.65 + texture(noise_tex, UV * 23.0).r * 0.35;
		float edge = n - dissolve * 1.15;
		float keep = smoothstep(0.0, 0.025, edge);
		// borde de brasa justo antes de deshacerse
		float glow = (1.0 - smoothstep(0.0, 0.08, edge)) * keep;
		c.rgb = mix(c.rgb, ember_color.rgb * 1.6, glow * body);
		c.a *= mix(1.0 - dissolve, keep, body);
	}
	c.rgb = mix(c.rgb, vec3(1.0), flash * body);
	if (rim_amount > 0.0 && c.a < 0.5) {
		vec2 d = TEXTURE_PIXEL_SIZE * rim_px;
		float n = max(texture(TEXTURE, UV + vec2(0.0, d.y)).a,          // cuerpo debajo: borde superior
				max(texture(TEXTURE, UV + vec2(d.x, 0.0)).a, texture(TEXTURE, UV - vec2(d.x, 0.0)).a));
		float rim = smoothstep(0.75, 0.97, n) * rim_amount * (1.0 - dissolve) * (1.0 - char_amount);
		c = mix(c, vec4(rim_color.rgb, 1.0), rim * v_alpha);
	}
	COLOR = c;
}
