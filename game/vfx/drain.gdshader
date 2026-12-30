shader_type spatial;
// The ground going down a plughole. The disc lies on the map like a cloth and turns in the shader.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 at;
uniform float radius = 10.0;
uniform float mouth = 0.19;
uniform float fade = 1.0;
uniform float t = 0.0;
uniform vec3 dust : source_color = vec3(0.62, 0.48, 0.34);
uniform vec3 glow : source_color = vec3(0.45, 0.2, 1.0);
varying float r01;
varying float turn;

void vertex() {
	float k = UV.y * UV.y;
	float a = UV.x * TAU;
	vec2 p = at.xz + vec2(cos(a), sin(a)) * k * radius;
	float g = textureLod(heights, (p + 224.5) / 449.0, 0.0).r;
	// Near the hole it is flat, or the rim would float.
	g = mix(at.y, g, smoothstep(mouth * 0.9, mouth * 2.2, k));
	VERTEX = vec3(p.x, g + 0.10 + 0.10 * smoothstep(mouth, 0.5, k) * (1.0 - k), p.y);
	NORMAL = vec3(0.0, 1.0, 0.0);
	r01 = k;
	turn = UV.x;
}

void fragment() {
	float l = log(r01 * 10.0 + 0.35);
	float n = texture(noise, vec2(turn * 4.0 + l * 1.05 - t * 0.55, l * 0.42 + t * 0.85)).r;
	float n2 = texture(noise, vec2(turn * 7.0 + l * 1.9 - t * 0.9, l * 0.8 + t * 1.5)).g;
	float streak = smoothstep(0.30, 0.78, n * 0.65 + n2 * 0.45);
	float deep = smoothstep(mouth * 2.6, mouth * 0.95, r01);
	float hole = smoothstep(mouth * 1.04, mouth * 0.93, r01);
	float edge = 1.0 - smoothstep(0.62, 1.0, r01);
	vec3 c = dust * mix(0.30, 1.15, streak) * mix(1.0, 0.12, deep);
	ALBEDO = mix(c, vec3(0.0), hole);
	EMISSION = glow * (deep * (1.0 - hole) * (0.5 + streak * 1.3) + hole * 0.02) * 0.9 * fade;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = max(edge * mix(0.30, 0.95, streak), max(deep, hole)) * fade;
}
