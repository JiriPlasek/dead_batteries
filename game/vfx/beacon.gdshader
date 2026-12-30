shader_type spatial;
// A thin column of light over something worth a detour. Turns to face you around its own axis.
render_mode unshaded, fog_disabled, shadows_disabled, depth_draw_never, cull_disabled, blend_premul_alpha;

varying flat vec4 col;
varying flat float near;

void vertex() {
	vec3 c = MODEL_MATRIX[3].xyz;
	float tall = length(MODEL_MATRIX[1].xyz);
	float far = distance(CAMERA_POSITION_WORLD, c);
	float px = far * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * 1080.0);
	float w = max(length(MODEL_MATRIX[0].xyz), px * 5.0);
	vec3 p = c + vec3(0.0, (VERTEX.y + 0.5) * tall, 0.0);
	vec3 s = normalize(cross(vec3(0.0, 1.0, 0.0), CAMERA_POSITION_WORLD - p));
	p += s * VERTEX.x * 2.0 * w;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
	near = smoothstep(4.0, 14.0, far);
	col = COLOR;
}

void fragment() {
	// At the very edge the numbers can end up a hair outside; a power of less than nothing would be a white hole in the picture.
	float y = min(1.0, abs(UV.x * 2.0 - 1.0));
	float up = clamp(1.0 - UV.y, 0.0, 1.0);
	float g = exp(-y * y * 5.0) * (1.0 - y) * 0.5 + exp(-y * y * 70.0) * 0.8;
	float a = g * pow(1.0 - up, 1.7) * smoothstep(0.0, 0.03, up) * col.a * near;
	a *= 0.85 + 0.15 * sin(up * 22.0 - TIME * 5.0);
	ALBEDO = col.rgb * a * 1.25;
	ALPHA = a * 0.5;
}
