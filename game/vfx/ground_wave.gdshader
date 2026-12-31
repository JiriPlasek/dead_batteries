shader_type spatial;
// A wall of dust racing outwards over the ground, whatever shape the ground has. Jump over it.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 at;
uniform float radius = 1.0;
uniform float tall = 1.35;
uniform float fade = 1.0;
uniform vec3 dust : source_color = vec3(0.62, 0.48, 0.34);
uniform vec3 edge : source_color = vec3(1.0, 0.62, 0.25);
varying float along;

void vertex() {
	float a = UV.x * TAU;
	float k = UV.y;
	float rr = max(radius + mix(-5.5, 0.3, k), 0.0);
	// A breaker: a long back, a ragged crest, and a front that leans out over its foot.
	float h = tall * pow(smoothstep(0.0, 0.84, k), 1.6) * (1.0 - smoothstep(0.86, 1.0, k));
	h *= 0.45 + 1.15 * textureLod(noise, vec2(UV.x * 9.0, radius * 0.021), 0.0).r;
	vec2 p = at.xz + vec2(cos(a), sin(a)) * rr;
	float g = textureLod(heights, (p + 224.5) / 449.0, 0.0).r;
	// Out over a hole the wave has nothing to run on.
	VERTEX = vec3(p.x, g + 0.04 + h, p.y);
	NORMAL = normalize(vec3(cos(a) * (k - 0.6), 0.8, sin(a) * (k - 0.6)));
	along = UV.x * rr;
}

void fragment() {
	float n = texture(noise, vec2(along * 0.13, UV.y * 0.9 - radius * 0.055)).r;
	float n2 = texture(noise, vec2(along * 0.045 + 0.37, UV.y * 0.5 + radius * 0.03)).g;
	float fine = texture(noise, vec2(along * 0.42, UV.y * 2.4 - radius * 0.12)).r;
	float torn = n * 0.5 + n2 * 0.3 + fine * 0.35;
	float body = smoothstep(0.05, 0.85, UV.y) * smoothstep(0.42, 0.68, torn + 0.22 * UV.y);
	// Where it is at this moment, to the hand's breadth: a hot line at its foot.
	float lip = smoothstep(0.90, 0.955, UV.y) * (1.0 - smoothstep(0.975, 1.0, UV.y));
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 up = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float soft = clamp((VERTEX.z - up.z / up.w) * 2.2, 0.0, 1.0);
	ALBEDO = dust * mix(0.45, 1.15, torn);
	EMISSION = edge * lip * (1.0 + 1.6 * fine) * fade;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = clamp(body * 0.9 + lip * 0.8, 0.0, 0.95) * fade * soft;
}
