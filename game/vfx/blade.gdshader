shader_type spatial;
// The edge of something very sharp, seen a moment too late.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 col : source_color = vec3(0.55, 0.85, 1.0);

void fragment() {
	// UV.x runs along the crescent, UV.y from the back (0) to the edge (1).
	float ends = sin(UV.x * 3.14159);
	float edge = smoothstep(0.80, 0.97, UV.y);
	float body = pow(UV.y, 3.0);
	float n = texture(noise, vec2(UV.x * 1.4, UV.y * 0.5 - TIME * 3.0)).r;
	ALBEDO = (col * body * (0.5 + n) * 1.6 + mix(col, vec3(1.0), 0.8) * edge * 4.0) * ends;
	ALPHA = 1.0;
}
