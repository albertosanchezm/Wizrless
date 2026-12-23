shader_type canvas_item;
// Resplandor del alma a resolucion de ventana: desenfoca la silueta de Halbert (renderizada aparte a 640x360) y
// la dibuja suave alrededor, nunca encima de el. Degradado continuo, sin bandas (con un ruido finisimo).

uniform sampler2D sil_lin : filter_linear;    // silueta, filtrada: para el desenfoque
uniform sampler2D sil_near : filter_nearest;  // silueta exacta: mascara para no teñir el sprite
uniform vec4 glow_color : source_color = vec4(0.31, 0.58, 1.0, 1.0);
uniform float alpha = 0.0;                    // opacidad maxima del resplandor
uniform float radius = 6.0;                   // alcance en pixeles de juego
uniform vec2 game_res = vec2(640.0, 360.0);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	COLOR = vec4(0.0);
	if (alpha > 0.0005) {
		vec2 g = radius / game_res;
		float acc = 0.0;
		float wsum = 0.0;
		// tres anillos de 12 muestras + centro, pesos gaussianos
		for (int r = 0; r <= 3; r++) {
			float rr = float(r) / 3.0;
			float w = exp(-rr * rr * 2.2);
			int n = r == 0 ? 1 : 12;
			for (int i = 0; i < 12; i++) {
				if (i >= n) break;
				float a = (float(i) + 0.5 * float(r)) * 6.2831853 / float(n);
				acc += texture(sil_lin, UV + vec2(cos(a), sin(a)) * g * rr).a * w;
				wsum += w;
			}
		}
		float glow = clamp(acc / wsum * 2.2, 0.0, 1.0);
		glow = glow * glow * (3.0 - 2.0 * glow);
		float mask = 1.0 - texture(sil_near, UV).a;
		float dither = (hash(FRAGCOORD.xy) - 0.5) / 255.0;
		COLOR = vec4(glow_color.rgb, max(0.0, glow * alpha * mask + dither));
	}
}
