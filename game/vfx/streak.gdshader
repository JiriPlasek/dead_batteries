shader_type spatial;
// Bright things that move fast: sparks, tracers, embers. The particle system stretches the quad along the flight.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform float power = 6.0;
uniform float fade = 1.0;
varying float age;

void vertex() {
	age = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float a = exp(-p.x * p.x * 9.0) * smoothstep(1.0, 0.2, abs(p.y));
	float core = exp(-p.x * p.x * 60.0) * smoothstep(1.0, 0.35, abs(p.y));
	float k = mix(1.0, 1.0 - age * age, fade);
	ALBEDO = (COLOR.rgb * a + vec3(1.0, 0.95, 0.85) * core * 0.8) * power * COLOR.a * k;
	ALPHA = 1.0;
}
