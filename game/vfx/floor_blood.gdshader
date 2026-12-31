shader_type spatial;
// Marks on the floor of the room, picked from a sheet of eight. Wet: they catch the strip lights.
render_mode blend_mix, depth_draw_never, shadows_disabled;

uniform sampler2D book : filter_linear_mipmap_anisotropic, repeat_disable;
varying flat vec4 data;

void vertex() {
	data = INSTANCE_CUSTOM;
}

void fragment() {
	vec2 cell = vec2(mod(data.x + 0.5, 4.0) - 0.5, floor((data.x + 0.5) / 4.0));
	vec2 uv = (floor(cell + 0.5) + clamp(UV, 0.004, 0.996)) / vec2(4.0, 2.0);
	vec4 t = texture(book, uv);
	vec2 e = vec2(1.0 / 2048.0, 1.0 / 1024.0) * 2.0;
	float hx = texture(book, uv + vec2(e.x, 0.0)).b - texture(book, uv - vec2(e.x, 0.0)).b;
	float hy = texture(book, uv + vec2(0.0, e.y)).b - texture(book, uv - vec2(0.0, e.y)).b;
	vec3 n = normalize(vec3(-hx * 1.4, 1.0, -hy * 1.4));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n * vec3(1.0, 1.0, 1.0), 0.0)).xyz * (FRONT_FACING ? 1.0 : -1.0));
	ALBEDO = mix(vec3(0.17, 0.008, 0.005), vec3(0.055, 0.003, 0.002), t.r);
	ROUGHNESS = 0.16;
	SPECULAR = 0.6;
	ALPHA = t.a * 0.96;
}
