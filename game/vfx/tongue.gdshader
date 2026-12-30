shader_type spatial;
// The flame that jumps out of a barrel, seen from the side: a picture laid along the barrel, turned to the camera.
// Origin = muzzle, x = where to and how long, y = (height, picture 0..7, brightness).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D book : filter_linear_mipmap, repeat_disable;
global uniform float fx_flashes;
varying vec2 fuv;
varying flat vec3 tint;
varying flat float bright;

void vertex() {
	vec3 a = MODEL_MATRIX[3].xyz;
	vec3 d = MODEL_MATRIX[0].xyz;
	float n = floor(MODEL_MATRIX[1].y + 0.5);
	vec3 p = a + d * (UV.x - 0.1);
	vec3 to = normalize(p - CAMERA_POSITION_WORLD);
	vec3 dir = normalize(d);
	vec3 side = cross(dir, to);
	float s = length(side);
	side = s > 0.001 ? side / s : vec3(1.0, 0.0, 0.0);
	p += side * (UV.y - 0.5) * MODEL_MATRIX[1].x;
	fuv = (vec2(mod(n, 4.0), floor(n / 4.0)) + UV) / 4.0;
	tint = COLOR.rgb;
	// Straight from behind there is nothing to see of it but a line.
	bright = MODEL_MATRIX[1].z * smoothstep(0.05, 0.35, s) * mix(0.3, 1.0, fx_flashes);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec4 t = texture(book, fuv);
	float h = t.g * t.a;
	ALBEDO = (tint * h * 3.2 + vec3(1.0, 0.88, 0.66) * h * h * 5.0) * bright;
	ALPHA = clamp(h * 0.8, 0.0, 1.0) * min(bright, 1.0);
}
