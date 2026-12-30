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
	float h = tall * smoothstep(0.0, 0.86, k) * (1.0 - smoothstep(0.9, 1.0, k));
	h *= 0.82 + 0.36 * textureLod(noise, vec2(UV.x * 7.0, radius * 0.013), 0.0).r;
	vec2 p = at.xz + vec2(cos(a), sin(a)) * rr;
	float g = textureLod(heights, (p + 224.5) / 449.0, 0.0).r;
	// Out over a hole the wave has nothing to run on.
	VERTEX = vec3(p.x, g + 0.04 + h, p.y);
	NORMAL = normalize(vec3(cos(a) * (k - 0.6), 0.8, sin(a) * (k - 0.6)));
	along = UV.x * rr;
}

void fragment() {
	float n = texture(noise, vec2(along * 0.11, UV.y * 0.55 - radius * 0.035)).r;
	float n2 = texture(noise, vec2(along * 0.035 + 0.37, UV.y * 0.3 + radius * 0.02)).g;
	float body = smoothstep(0.0, 0.75, UV.y) * (0.35 + 0.9 * n * n2 * 2.2);
	float lip = smoothstep(0.80, 0.90, UV.y) * (1.0 - smoothstep(0.93, 1.0, UV.y));
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 up = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float soft = clamp((VERTEX.z - up.z / up.w) * 2.2, 0.0, 1.0);
	ALBEDO = dust * (0.75 + 0.5 * n);
	EMISSION = edge * lip * (0.8 + 1.4 * n) * fade;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = clamp(body * 0.85 + lip * 0.55, 0.0, 0.95) * fade * soft;
}
