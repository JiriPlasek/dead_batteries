shader_type spatial;
// A sheet of liquid thrown up by something unpleasant.
render_mode depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D book : filter_linear_mipmap, repeat_disable;
varying vec2 a_uv;
varying vec2 b_uv;
varying float k;
varying float age;

void vertex() {
	age = INSTANCE_CUSTOM.y;
	float row = floor(fract(INSTANCE_CUSTOM.w * 9.31) * 4.0);
	float f = clamp(age, 0.0, 0.999) * 7.0;
	k = fract(f);
	a_uv = (vec2(floor(f), row) + UV) / vec2(8.0, 4.0);
	b_uv = (vec2(min(floor(f) + 1.0, 7.0), row) + UV) / vec2(8.0, 4.0);
	float s = length(MODEL_MATRIX[0].xyz);
	float r = INSTANCE_CUSTOM.x;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s, INV_VIEW_MATRIX[2] * s, MODEL_MATRIX[3]);
	VERTEX.xy = mat2(vec2(cos(r), sin(r)), vec2(-sin(r), cos(r))) * VERTEX.xy;
}

void fragment() {
	vec4 t = mix(texture(book, a_uv), texture(book, b_uv), k);
	vec2 e = vec2(1.0 / 2048.0, 1.0 / 1024.0) * 1.5;
	float hx = texture(book, a_uv + vec2(e.x, 0.0)).b - texture(book, a_uv - vec2(e.x, 0.0)).b;
	float hy = texture(book, a_uv + vec2(0.0, e.y)).b - texture(book, a_uv - vec2(0.0, e.y)).b;
	NORMAL = normalize(vec3(-hx * 2.0, hy * 2.0, 1.0));
	ALBEDO = COLOR.rgb * mix(1.6, 0.6, t.r);
	ROUGHNESS = 0.16;
	SPECULAR = 0.55;
	ALPHA = t.a * COLOR.a * (1.0 - smoothstep(0.7, 1.0, age));
}
