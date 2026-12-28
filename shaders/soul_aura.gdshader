shader_type canvas_item;
// Aura del alma en pixel art: anillo alrededor de la silueta del sprite, en pixeles enteros de juego (sin
// desenfoque). Banda interior clara y exterior del color del alma; los pixeles de fuera parpadean a 8 fps y las
// columnas suben y bajan un pixel, como una llama. Se dibuja detras del personaje: solo pinta fuera de la silueta.

uniform vec4 aura_color : source_color = vec4(0.25, 0.38, 1.0, 1.0);
uniform vec4 core_color : source_color = vec4(0.62, 0.72, 1.0, 1.0);
uniform float radius = 2.0;      // en pixeles de juego (1..4)
uniform float strength = 0.0;    // 0..1
uniform float px = 4.0;          // texeles de la textura por pixel de juego (sprites guardados x4)

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 ts = TEXTURE_PIXEL_SIZE * px;
	vec2 cell = floor(UV / ts);
	vec2 uv = (cell + 0.5) * ts;
	COLOR = vec4(0.0);
	if (strength > 0.001 && texture(TEXTURE, uv).a < 0.5) {
		float tick = floor(TIME * 8.0);
		// llama: cada columna sube un pixel a ratos (la silueta se lee un pixel mas abajo)
		float rise = step(0.55, hash(vec2(cell.x, floor(TIME * 4.0))));
		vec2 base = uv + vec2(0.0, rise * ts.y);
		float best = 99.0;
		int R = int(ceil(radius));
		for (int y = -4; y <= 4; y++) {
			for (int x = -4; x <= 4; x++) {
				if (abs(x) > R || abs(y) > R) continue;
				float d = length(vec2(float(x), float(y)));
				if (d > radius + 0.25 || d >= best) continue;
				if (texture(TEXTURE, base + vec2(float(x), float(y)) * ts).a > 0.5) best = d;
			}
		}
		if (best <= radius + 0.25) {
			float ring = best / (radius + 0.25);
			float h = hash(cell + vec2(tick * 3.1, tick * 1.7));
			bool keep = ring < 0.6 || h > 0.1 + 0.35 * ring;
			if (keep) {
				bool inner = best <= 1.0;
				vec3 c = inner ? core_color.rgb : aura_color.rgb;
				float a = strength * (inner ? 0.95 : 0.85 - 0.3 * ring);
				COLOR = vec4(c, a);
			}
		}
	}
}
