shader_type spatial;
// The way something takes that nobody wants to be in the way of, rolled out on the ground in front of it. Red, and never wrong:
// it is drawn from the same pieces that decide where it goes.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, unshaded;

const int MOST = 14;
uniform sampler2D stand : filter_linear, repeat_disable;       // The ground, with the edge of the table.
uniform float reach = 240.5;                                   // How far that picture goes.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec2 spots[MOST];                                      // Where it is going to be, in even steps...
uniform vec2 mid;
uniform float wide = 25.0;                                     // ...and how far it reaches from there.
uniform float lanes = 5.0;
uniform float fade = 1.0;
uniform float clock = 0.0;
uniform vec3 red : source_color = vec3(1.0, 0.09, 0.03);
varying vec3 told;                                             // How far from the middle of it, how soon, and along it in metres.

void vertex() {
	vec2 p = mid + VERTEX.xz;
	float best = 1e9;
	float soon = 0.0;
	float along = 0.0;
	float far = 0.0;
	for (int i = 1; i < MOST; i++) {
		vec2 a = spots[i - 1];
		vec2 d = spots[i] - a;
		float l = length(d);
		float k = l > 0.001 ? clamp(dot(p - a, d) / (l * l), 0.0, 1.0) : 0.0;
		float q = distance(p, a + d * k);
		if (q < best - 0.001) {
			best = q;
			soon = (float(i - 1) + k) / float(MOST - 1);
			along = far + l * k;
		}
		far += l;
	}
	told = vec3(best, soon, along);
	float g = textureLod(stand, (p + reach) / (reach * 2.0), 0.0).r;
	vec3 at = vec3(p.x, g + 0.06, p.y);
	// A bit towards whoever is looking, so that no blade of grass gets through it.
	VERTEX = at + normalize(CAMERA_POSITION_WORLD - at) * 0.4;
	UV = p;
}

void fragment() {
	float d = told.x;
	if (d > wide) {
		discard;
	}
	float rim = smoothstep(wide - 1.1, wide - 0.75, d);
	// Mown in lanes, like a lawn somebody is proud of.
	float lane = smoothstep(0.42, 0.58, abs(fract(d / lanes) - 0.5) * 2.0);
	float n = texture(noise, UV * 0.07).r;
	float runs = smoothstep(0.55, 1.0, fract(told.z / 16.0 - clock * 1.6));
	float near = 1.0 - told.y;
	float a = mix(0.22, 0.44, near) * mix(0.72, 1.0, lane) * mix(0.75, 1.15, n) + runs * 0.16;
	ALBEDO = red * mix(0.75 + 0.5 * runs, 1.7, rim);
	ALPHA = clamp(max(a, rim * 0.95), 0.0, 1.0) * fade;
}
