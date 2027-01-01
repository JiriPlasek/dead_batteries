shader_type spatial;
// The rim of a shadow somebody is safe in, standing a little over the ground: paint that lies flat is not to be seen from a car.
// One soft quad for every place shade.gd asks about; all but those on the rim fold up into nothing.
render_mode blend_add, depth_draw_never, cull_disabled, shadows_disabled, unshaded, fog_disabled, skip_vertex_transform;

uniform sampler2D stand : filter_linear, repeat_disable;
uniform float reach = 240.5;
uniform sampler2D dark : filter_linear, repeat_enable;
uniform float size = 56.0;
uniform vec2 mid;
uniform vec2 about;
uniform float fade = 1.0;
uniform float soon = 0.0;
uniform float clock = 0.0;
uniform vec3 cold : source_color = vec3(0.14, 1.0, 0.50);
varying float glow;

void vertex() {
	vec2 p = mid + vec2(MODEL_MATRIX[3].x, MODEL_MATRIX[3].z);
	vec2 at = p / size + 0.5 / size;
	float o = 1.8 / size;
	float v = textureLod(dark, at, 0.0).r * 2.0;
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 0.5235988;
		v += textureLod(dark, at + vec2(cos(a), sin(a)) * o, 0.0).r;
		if (i % 2 == 0) {
			v += textureLod(dark, at + vec2(cos(a + 0.26), sin(a + 0.26)) * o * 0.55, 0.0).r;
		}
	}
	v /= 20.0;
	glow = smoothstep(0.76, 0.83, v) * (1.0 - smoothstep(0.86, 0.96, v)) * fade * smoothstep(24.0, 17.0, distance(p, about));
	float g = textureLod(stand, (p + reach) / (reach * 2.0), 0.0).r;
	vec3 foot = (VIEW_MATRIX * vec4(p.x, g, p.y, 1.0)).xyz;
	// Close by the paint itself is plain to see.
	glow *= smoothstep(7.0, 17.0, length(foot));
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float here = glow > 0.01 ? 1.0 : 0.0;
	// Turned to whoever looks. It breathes, and higher when there is not much time left.
	float tall = 1.5 + 0.25 * sin(clock * mix(5.0, 16.0, soon * soon) + p.x * 0.35 + p.y * 0.27);
	VERTEX = foot + (vec3(1.0, 0.0, 0.0) * VERTEX.x * 2.4 + up * (VERTEX.y + 0.5) * tall) * here;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float across = 1.0 - abs(UV.x * 2.0 - 1.0);
	float k = across * across * (3.0 - 2.0 * across) * pow(clamp(UV.y, 0.0, 1.0), 2.4);
	ALBEDO = cold * k * glow * 0.20;
}
