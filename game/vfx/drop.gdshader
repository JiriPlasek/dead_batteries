shader_type spatial;
// Blood, goo and spit in flight.
render_mode depth_draw_never, cull_disabled, shadows_disabled, specular_schlick_ggx;

varying float age;

void vertex() {
	age = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(vec2(p.x, p.y * 0.9));
	float a = smoothstep(1.0, 0.7, r);
	NORMAL = normalize(vec3(p.x, -p.y, sqrt(max(0.05, 1.0 - r * r))));
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.12;
	SPECULAR = 0.6;
	ALPHA = a * COLOR.a * (1.0 - smoothstep(0.8, 1.0, age));
}
