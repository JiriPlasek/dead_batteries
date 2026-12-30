shader_type spatial;
// A soft patch of light behind things worth picking up. Always faces you and never gets smaller than a few pixels,
// so a coin on the far side of the wash is still a coin.
render_mode unshaded, fog_disabled, shadows_disabled, depth_draw_never, cull_disabled, blend_premul_alpha;

uniform float least_px = 7.0;
global uniform float line_px;

varying flat vec4 col;
varying flat float near;

void vertex() {
	vec3 c = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	float far = -(VIEW_MATRIX * vec4(c, 1.0)).z;
	float px = far * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * VIEWPORT_SIZE.y / 1080.0;
	size = max(size, px * least_px * 2.0);
	near = smoothstep(2.5, 9.0, far);
	col = COLOR;
	vec3 eye = normalize(INV_VIEW_MATRIX[3].xyz - c);
	// A little behind the thing itself, so that it lights the ground and not the coin.
	vec3 at = c - eye * min(0.5, far * 0.1);
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz + vec3(VERTEX.xy * size, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float k = max(0.0, 1.0 - d);
	float a = (k * k * 0.75 + pow(k, 6.0) * 0.6) * col.a * near;
	ALBEDO = col.rgb * a;
	// Half of it covers what is behind, half is added: shows up on pale sand as well as in the shade.
	ALPHA = a * 0.55;
}
