shader_type spatial;
// A big piece of glass held over the table: bright rim, a hint of sky, and what is behind it bent a little.
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, specular_schlick_ggx;

uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;

void fragment() {
	float f = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 2.2);
	vec2 off = (NORMAL.xy) * vec2(0.055, -0.055);
	vec3 behind = textureLod(screen, clamp(SCREEN_UV - off, vec2(0.002), vec2(0.998)), 0.6).rgb;
	ALBEDO = vec3(0.02);
	ROUGHNESS = 0.03;
	SPECULAR = 0.9;
	EMISSION = behind * mix(vec3(0.94, 0.98, 0.95), vec3(0.55, 0.72, 0.62), f) + vec3(1.0, 0.92, 0.75) * f * 0.5;
	ALPHA = 0.96;
}
