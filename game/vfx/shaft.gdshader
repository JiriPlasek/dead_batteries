shader_type spatial;
// Light you can see: a shaft between two places, narrow at one end, with dust drifting through it.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 a;
uniform vec3 b;
uniform float ra = 1.0;
uniform float rb = 4.0;
uniform float power = 1.0;
uniform float vanish = 0.0;             // 1: fades out towards b
uniform vec3 col : source_color = vec3(1.0, 0.86, 0.58);
varying float side;
varying float up;
varying float dense;

void vertex() {
	vec3 d = b - a;
	vec3 p = a + d * UV.y;
	vec3 to = normalize(p - CAMERA_POSITION_WORLD);
	vec3 s = normalize(cross(d, to));
	float r = mix(ra, rb, UV.y);
	p += s * (UV.x - 0.5) * 2.0 * r;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	side = UV.x * 2.0 - 1.0;
	up = UV.y;
	// The same light in a narrower place is brighter.
	dense = sqrt(rb / max(r, 0.2));
}

void fragment() {
	float y = side * side;
	float g = exp(-y * 2.6) * (1.0 - y) * (1.0 - y);
	float core = exp(-y * 26.0) * (1.0 - up);
	float n = texture(noise, vec2(side * 0.12 + TIME * 0.015, up * 0.8 - TIME * 0.11)).r;
	float n2 = texture(noise, vec2(side * 0.31 - TIME * 0.02, up * 2.1 + TIME * 0.07)).g;
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 wp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float soft = clamp((VERTEX.z - wp.z / wp.w) * 0.8 + 0.25, 0.0, 1.0);
	float close = smoothstep(1.0, 6.0, -VERTEX.z);
	float k = g * dense * (0.55 + 0.7 * n * n2 * 2.0) + core * 1.3 * dense;
	k *= mix(1.0, (1.0 - up) * (1.0 - up), vanish);
	ALBEDO = col * k * power * soft * close * 0.62;
	ALPHA = 1.0;
}
