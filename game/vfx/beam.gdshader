shader_type spatial;
// Lines of light between two points: x runs along, the quad turns to face the camera.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying vec4 look;

void vertex() {
	// Instance basis: x = end - start, y.x = width, y.y = jag, y.z = seed
	vec3 a = MODEL_MATRIX[3].xyz;
	vec3 d = MODEL_MATRIX[0].xyz;
	float w = MODEL_MATRIX[1].x;
	float jag = MODEL_MATRIX[1].y;
	float seed = MODEL_MATRIX[1].z;
	float u = UV.x;
	vec3 p = a + d * u;
	vec3 to = normalize(p - CAMERA_POSITION_WORLD);
	vec3 side = normalize(cross(d, to));
	vec3 up2 = normalize(cross(d, side));
	float env = sin(u * 3.1416);
	float len = length(d);
	vec2 n = textureLod(noise, vec2(u * len * 0.045 + seed, seed * 3.7 + floor(TIME * 30.0) * 0.173), 0.0).rg - 0.5;
	p += (side * n.x + up2 * n.y) * jag * env * 2.0;
	p += side * (UV.y - 0.5) * w;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	look = COLOR;
}

void fragment() {
	float y = abs(UV.y - 0.5) * 2.0;
	float glow = exp(-y * y * 7.0) * (1.0 - y);
	float core = smoothstep(0.24, 0.10, y);
	ALBEDO = (look.rgb * glow * 2.2 + mix(look.rgb, vec3(1.0), 0.75) * core * 5.0) * look.a;
	ALPHA = 1.0;
}
