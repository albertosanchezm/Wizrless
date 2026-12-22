shader_type canvas_item;
// destello de impacto y tinte de estado sobre un sprite con la sombra horneada:
// solo afecta a los pixeles opacos (cuerpo), no a la sombra semitransparente del suelo

uniform float flash : hint_range(0.0, 1.0) = 0.0;
uniform float tint_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec4 tint_color : source_color = vec4(0.45, 0.85, 1.0, 1.0);

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	float body = smoothstep(0.75, 0.97, c.a);
	float l = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	vec3 iced = tint_color.rgb * (0.35 + l * 1.6) + vec3(0.04, 0.08, 0.12);
	c.rgb = mix(c.rgb, iced, tint_amount * body);
	c.rgb = mix(c.rgb, vec3(1.0), flash * body);
	COLOR = c;
}
