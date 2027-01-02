shader_type spatial;
// The shadows somebody is safe in while his eye is on them: cold where everything else is red, and painted like the ground in front of a
// fire exit. Black on its own only means that it is dark there.
render_mode blend_add, depth_draw_never, cull_disabled, shadows_disabled, unshaded, fog_disabled;

uniform sampler2D stand : filter_linear, repeat_disable;       // The ground, with the edge of the table.
uniform float reach = 240.5;                                   // How far that picture goes.
uniform sampler2D dark : filter_linear, repeat_enable;         // 1 where his eye does not reach.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float size = 56.0;
uniform vec2 mid;
uniform vec2 about;
uniform float fade = 1.0;
uniform float soon = 0.0;
uniform float clock = 0.0;
uniform vec3 hot : source_color = vec3(1.0, 0.05, 0.02);
uniform float lit = 0.0;                                       // How much of his light is on.
uniform vec3 cold : source_color = vec3(0.14, 1.0, 0.50);

void vertex() {
	vec2 p = mid + VERTEX.xz;
	float g = textureLod(stand, (p + reach) / (reach * 2.0), 0.0).r;
	vec3 at = vec3(p.x, g + 0.05, p.y);
	// A bit towards whoever is looking, so that no blade of grass gets through it.
	VERTEX = at + normalize(CAMERA_POSITION_WORLD - at) * 0.35;
	UV = p;
}

void fragment() {
	vec2 at = UV / size + 0.5 / size;
	// Dark for the whole width of a car, or it is no place to hide. And so there is some black left round it.
	float o = 1.8 / size;
	float v = texture(dark, at).r * 2.0;
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 0.5235988;
		v += texture(dark, at + vec2(cos(a), sin(a)) * o).r;
		if (i % 2 == 0) {
			v += texture(dark, at + vec2(cos(a + 0.26), sin(a + 0.26)) * o * 0.55).r;
		}
	}
	v /= 20.0;
	float far = distance(UV, about);
	float k = fade * smoothstep(24.0, 17.0, far);
	// Dark concrete swallows red light and looks like a shadow. So what his eye does reach is red, whatever it is made of.
	float open = lit * k * smoothstep(0.45, 0.05, max(v, texture(dark, at).r));
	if (k < 0.004 || (v < 0.80 && open < 0.004)) {
		discard;
	}
	float inside = smoothstep(0.80, 0.90, v);
	float edge = smoothstep(0.80, 0.825, v) * (1.0 - smoothstep(0.855, 0.90, v));
	// Old paint on rough ground: the light only catches what is left of it.
	float coarse = texture(noise, UV * 0.13).r * 0.55 + texture(noise, UV * 0.47).r * 0.45;
	float grit = smoothstep(0.30, 0.72, texture(noise, UV * 1.9).r * 0.6 + texture(noise, UV * 5.3).r * 0.4);
	float worn = mix(0.25, 1.25, coarse) * mix(0.25, 1.15, grit);
	float bars = smoothstep(0.46, 0.50, abs(fract((UV.x + UV.y) * 0.42) - 0.5) * 2.0);
	float beat = 0.80 + 0.20 * sin(clock * mix(5.0, 16.0, soon * soon));
	ALBEDO = cold * (inside * mix(0.012, 0.085, bars) * worn + edge * 0.30 * beat * mix(0.6, 1.0, grit)) * k + hot * open * 0.075 * mix(0.6, 1.2, texture(noise, UV * 1.9).r);
}
