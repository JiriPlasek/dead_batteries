shader_type spatial;
// A pressure wave running over the ground: a bright lip with dust pulled along behind it.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D book : filter_linear_mipmap, repeat_disable;
uniform bool plain = false;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
varying float age;

void vertex() {
	age = INSTANCE_CUSTOM.y;
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float lip = smoothstep(0.78, 0.94, r) * smoothstep(1.0, 0.95, r);
	float wake = smoothstep(0.30, 0.92, r) * smoothstep(1.0, 0.94, r);
	float fine = plain ? 0.0 : texture(book, UV).a;
	float a = lip * 1.1 + wake * wake * 0.38 + fine * 0.5;
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 up = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float gap = abs(VERTEX.z - up.z / up.w);
	a *= 1.0 - smoothstep(0.9, 3.0, gap);
	float fade = (1.0 - age) * (1.0 - age);
	ALBEDO = COLOR.rgb * a * fade * COLOR.a * 3.4;
	ALPHA = 1.0;
}
