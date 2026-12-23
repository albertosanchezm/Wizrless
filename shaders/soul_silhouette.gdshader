shader_type canvas_item;
// Silueta blanca del sprite (cuerpo o brazo de Halbert) para la capa del aura: solo importa el alfa.
void fragment() {
	float a = step(0.5, texture(TEXTURE, UV).a);
	COLOR = vec4(1.0, 1.0, 1.0, a);
}
