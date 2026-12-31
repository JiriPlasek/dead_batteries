shader_type spatial;
// The edge of the circle around a dead car: a painted band on the ground and a low curtain of light on top of it, so that
// it can be told from any height. The part that is done is solid, the rest is dashes that go round.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, blend_premul_alpha;

uniform vec3 col : source_color = vec3(0.5, 1.0, 0.16);
uniform float power = 1.0;
uniform float done = 0.0;

void fragment() {
	float v = UV.y;
	float band = v < 0.5 ? smoothstep(0.05, 0.5, v) : 1.0 - smoothstep(0.5, 1.0, v);
	float curtain = step(0.5, v);
	float d = abs(fract(UV.x * 28.0 - TIME * 0.35) - 0.5);
	float dash = smoothstep(0.12, 0.17, d);
	float solid = 1.0 - smoothstep(done, done + 0.004, UV.x);
	float a = mix(mix(0.30, 0.85, dash), 1.0, solid) * band;
	a *= mix(0.85, 0.42 * band, curtain);
	// Rungs of light climbing the curtain.
	a *= 1.0 + curtain * 0.30 * sin(v * 24.0 - TIME * 5.0);
	a = clamp(a * power, 0.0, 1.0);
	ALBEDO = col * a * mix(0.55, 0.95, solid);
	ALPHA = a * 0.62;
}
