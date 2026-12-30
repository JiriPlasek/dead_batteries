shader_type canvas_item;
// The world out of focus behind the counter.
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float amount = 1.0;
void fragment() {
	vec3 c = vec3(0.0);
	float t = 0.0;
	for (int i = 0; i < 8; i++) {
		float a = float(i) * 0.785398;
		vec2 o = vec2(cos(a), sin(a)) * SCREEN_PIXEL_SIZE * 22.0;
		c += textureLod(screen, SCREEN_UV + o, 3.6).rgb;
		t += 1.0;
	}
	c /= t;
	float g = dot(c, vec3(0.3, 0.6, 0.1));
	c = mix(vec3(g), c, 0.75) * vec3(1.0, 0.9, 0.76);
	vec2 q = SCREEN_UV - 0.5;
	float v = 1.0 - smoothstep(0.25, 0.95, length(q * vec2(1.05, 1.2)));
	COLOR = vec4(c * (0.10 + 0.20 * v), amount);
}
