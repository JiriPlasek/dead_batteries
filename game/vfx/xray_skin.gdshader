shader_type spatial;
// Somebody one can see through: a dark film with a bright edge.
render_mode blend_mix, depth_draw_never, cull_back, unshaded, shadows_disabled, fog_disabled;

uniform float flash = 0.0;

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.2);
	ALBEDO = mix(vec3(0.010, 0.024, 0.040), vec3(0.22, 0.55, 0.85) * 1.5, rim) + vec3(0.9, 0.95, 1.0) * flash * 0.6;
	ALPHA = clamp(0.20 + rim * 0.62 + flash * 0.25, 0.0, 0.9);
}
