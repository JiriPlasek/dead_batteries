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
	float fine = texture(noise, UV * 0.31).r;
	// Arrows that run away from him, as fast as he comes: a stripe across it that is bent forwards in the middle.
	float runs = smoothstep(0.62, 0.98, fract((told.z + d * 0.45) / 15.0 - clock * 1.6));
	float near = 1.0 - told.y;
	// Worn like cloth that has been walked on, so that the ground still shows through; the edge is what counts, and it is solid.
	float a = (mix(0.10, 0.30, near * near) * mix(0.62, 1.0, lane) + runs * mix(0.10, 0.20, near)) * mix(0.45, 1.25, n * 0.6 + fine * 0.5);
	float glow_in = smoothstep(wide * 0.62, wide, d) * 0.16;
	ALBEDO = red * mix(0.62 + 0.55 * runs, 1.8, rim);
	ALPHA = clamp(max(a + glow_in, rim * 0.95), 0.0, 1.0) * fade;
}
