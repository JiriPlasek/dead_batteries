shader_type spatial;
// A painted disc a good way off, and the wire it hangs on. No haze gets in front of it, and it hides the stars behind it.
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled, depth_draw_never;

uniform sampler2D moon : source_color, filter_linear_mipmap, repeat_disable;
uniform float power = 1.15;

void fragment() {
	vec2 uv = vec2(UV.x, UV.y * 4.0 - 3.0);        // the disc is the lowest quarter
	vec2 d = (uv - 0.5) * 2.0;
	float r = length(d);
	float edge = fwidth(r) * 1.2;
	float disc = 1.0 - smoothstep(0.96 - edge, 0.96, r);
	vec3 c = texture(moon, clamp(uv, 0.0, 1.0)).rgb * power;
	float w = fwidth(d.x);
	float wire = (1.0 - smoothstep(0.006, 0.006 + w, abs(d.x))) * step(uv.y, 0.02);
	float halo = exp(-max(r - 0.96, 0.0) * 5.5) * 0.16 * step(0.0, uv.y + 0.9) * (1.0 - disc) * smoothstep(1.0, 0.6, abs(d.x));
	vec3 col = mix(vec3(0.60, 0.74, 1.0), c, disc);
	ALBEDO = mix(col, vec3(0.25, 0.28, 0.32), wire * (1.0 - disc));
	ALPHA = max(disc, max(wire * 0.8, halo));
}
