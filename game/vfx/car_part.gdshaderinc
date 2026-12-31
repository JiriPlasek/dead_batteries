// Every other part of a car or gun: rubber, chrome, plastic, bare metal.
// With PACKED the numbers that make the difference sit in the corners of the mesh (see part_pack.gd), so that all parts
// of a car are one surface.
render_mode diffuse_burley, specular_schlick_ggx;

#ifdef PACKED
varying vec3 tint;
varying float metal;
varying float rough;
varying float glow;
#else
uniform vec3 tint : source_color = vec3(0.5);
uniform float metal = 0.0;
uniform float rough = 0.5;
uniform float glow = 0.0;
#endif
uniform float grime_amount = 1.0;
uniform float lamps = 1.0;               // Turns down whatever shines by itself.
uniform float detail = 1.0;              // Higher for the big ones, whose noise would show its pattern.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;

instance uniform float dirt = 0.35;
instance uniform float blood = 0.0;
instance uniform float damage = 0.0;
instance uniform float hurt = 0.0;
instance uniform float frost = 0.0;
instance uniform float heat = 0.0;

global uniform vec4 dust_colour : source_color;

varying vec3 lp;
varying vec3 ln;

void vertex() {
	lp = VERTEX;
	ln = NORMAL;
#ifdef PACKED
	tint = vec3(UV, UV2.x);
	metal = UV2.y;
	rough = CUSTOM0.x;
	glow = CUSTOM0.y;
#endif
}

float tri(vec3 p, vec3 n, int ch) {
	vec4 k = ch == 0 ? vec4(1.0, 0.0, 0.0, 0.0) : vec4(0.0, 0.0, 1.0, 0.0);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	return dot(texture(noise, p.zy) * w.x + texture(noise, p.xz) * w.y + texture(noise, p.xy) * w.z, k);
}

void fragment() {
	float n = tri(lp * 1.1 * detail, ln, 0);
	float g = tri(lp * 4.0 * detail, ln, 2);
	vec3 c = tint * (0.92 + 0.16 * COLOR.b);
	float r = rough;
	float m = metal;
	float grime = smoothstep(0.2, 0.95, (1.0 - COLOR.r) * 1.2 + (n - 0.5) * 0.8) * grime_amount;
	c = mix(c, vec3(0.05, 0.038, 0.028), grime * 0.75);
	r = mix(r, 0.85, grime);
	m *= 1.0 - grime * 0.8;
	float wear = smoothstep(0.6, 0.75, COLOR.g * (0.5 + g));
	c = mix(c, c * 1.5 + 0.05, wear * 0.5);
	float d = clamp(dirt * (1.0 - smoothstep(0.2, 1.1, lp.y)) * (0.4 + n) * 0.8, 0.0, 0.8);
	c = mix(c, dust_colour.rgb * 0.8, d);
	r = mix(r, 0.95, d);
	float bl = smoothstep(1.02 - blood * 0.6, 1.10 - blood * 0.6, n * 0.8 + 0.12) * step(0.001, blood);
	c = mix(c, vec3(0.14, 0.004, 0.004), bl * 0.9);
	r = mix(r, 0.18, bl);
	c = mix(c, vec3(0.75, 0.88, 0.95), frost * (0.45 + 0.55 * g));
	c = mix(c, vec3(0.03), damage * 0.4 * n);
	ALBEDO = c;
	METALLIC = m;
	ROUGHNESS = clamp(r + (g - 0.5) * 0.12, 0.03, 1.0);
	AO = mix(0.35, 1.0, COLOR.r);
	EMISSION = tint * glow * lamps + vec3(1.0, 0.12, 0.05) * hurt * 0.7 + vec3(1.0, 0.22, 0.03) * heat * heat * 4.0;
}
