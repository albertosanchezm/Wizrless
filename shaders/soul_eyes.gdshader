shader_type canvas_item;
// Ojos del alma sobre la capa de ojos de Halbert (nucleo claro + halo): en neutro un tono palido y apagado; con
// alma, el nucleo se tine del color (rojo Legado, azul Luz) y el halo brilla segun la intensidad.

uniform vec4 eye_color : source_color = vec4(0.25, 0.38, 1.0, 1.0);
uniform vec4 pale_color : source_color = vec4(0.6, 0.6, 0.64, 1.0);
uniform float strength = 0.0;   // 0..1
uniform float pulse = 1.0;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.g > 0.6) {
		// nucleo: palido -> color -> color aclarado
		vec3 lit = mix(eye_color.rgb, vec3(1.0), 0.3 * strength);
		COLOR = vec4(mix(pale_color.rgb, lit, smoothstep(0.0, 0.35, strength)), c.a);
	} else {
		COLOR = vec4(eye_color.rgb, c.a * smoothstep(0.15, 0.7, strength) * pulse);
	}
}
