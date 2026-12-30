shader_type spatial;
// Car paint. Patterns are projected through the body in its own space, so no model needs paint UVs.
// Vertex colour: r = open .. 0 cavity, g = edge wear, b = random per part.
render_mode diffuse_burley, specular_schlick_ggx;

uniform int mode = 0;
uniform vec3 a : source_color = vec3(0.4, 0.06, 0.05);
uniform vec3 b : source_color = vec3(0.1);
uniform float metal = 0.35;
uniform float rough = 0.3;
uniform float flake = 0.0;
uniform float shift = 0.0;
uniform float glow = 0.0;
uniform vec3 half_size = vec3(1.0, 0.7, 2.1);
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;

instance uniform float dirt = 0.35;
instance uniform float blood = 0.0;
instance uniform float damage = 0.0;
instance uniform float hurt = 0.0;
instance uniform float frost = 0.0;

global uniform vec4 dust_colour : source_color;

varying vec3 lp;
varying vec3 ln;

void vertex() {
	lp = VERTEX;
	ln = NORMAL;
	if (damage > 0.02) {
		vec3 q = VERTEX * 0.23;
		vec3 k = vec3(texture(noise, q.zy).r, texture(noise, q.xz + 0.3).r, texture(noise, q.xy + 0.7).r) - 0.5;
		VERTEX -= NORMAL * max(0.0, k.x + k.y * 0.6) * damage * 0.34;
		VERTEX += k * damage * 0.09;
	}
}

float tri(sampler2D t, vec3 p, vec3 n, int ch) {
	vec4 k = ch == 0 ? vec4(1.0, 0.0, 0.0, 0.0) : (ch == 1 ? vec4(0.0, 1.0, 0.0, 0.0) : vec4(0.0, 0.0, 1.0, 0.0));
	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	return dot(texture(t, p.zy) * w.x + texture(t, p.xz) * w.y + texture(t, p.xy) * w.z, k);
}

void fragment() {
	vec3 u = lp / half_size;                       // -1..1 along the car; y from 0
	float side = smoothstep(0.35, 0.7, abs(ln.x));
	float top = smoothstep(0.45, 0.8, ln.y);
	float n1 = tri(noise, lp * 0.31, ln, 0);
	float n2 = tri(noise, lp * 0.9, ln, 0);
	float grain = tri(noise, lp * 3.1, ln, 2);
	vec3 c = a;
	float m = metal;
	float r = rough;
	vec3 e = vec3(0.0);

	if (mode == 1) {
		// Three thin stripes that climb over the wheel arches
		float h = lp.y - 0.02 * sin(lp.z * 2.0);
		float s = step(0.5, fract((h - 0.62) * 9.0)) * step(0.62, h) * step(h, 0.95);
		c = mix(c, mix(b, vec3(0.85, 0.75, 0.5), step(0.78, h)), s * side);
	} else if (mode == 2) {
		c = mix(c, b, side * step(-0.42, u.z) * step(u.z, 0.34));
		c = mix(c, b, top * step(-0.2, u.z) * step(u.z, 0.5));
	} else if (mode == 3) {
		float lick = u.z + 0.75 - (n1 - 0.45) * 1.7 - 0.22 * sin(lp.y * 9.0 + lp.x * 6.0);
		float f = 1.0 - smoothstep(-0.03, 0.03, lick);
		float inner = 1.0 - smoothstep(-0.03, 0.03, lick + 0.24);
		c = mix(c, b, f);
		c = mix(c, vec3(1.0, 0.72, 0.12), inner);
	} else if (mode == 4) {
		c = mix(c, b, smoothstep(0.49, 0.51, n1));
		c = mix(c, vec3(0.30, 0.22, 0.13), smoothstep(0.56, 0.58, tri(noise, lp * 0.27 + 0.4, ln, 0)));
	} else if (mode == 5) {
		float ru = smoothstep(0.46, 0.56, n1 * 0.6 + n2 * 0.4 + (1.0 - COLOR.r) * 0.25 - u.y * 0.05);
		c = mix(c, b * (0.6 + grain * 0.7), ru);
		m *= 1.0 - ru;
		r = mix(r, 0.95, ru);
	} else if (mode == 6) {
		float band = side * step(0.66, lp.y) * step(lp.y, 0.86);
		float ck = mod(floor(lp.z * 10.0) + floor((lp.y - 0.66) * 10.0), 2.0);
		c = mix(c, mix(b, vec3(0.9), ck), band);
	} else if (mode == 7) {
		vec2 w = (abs(ln.x) > 0.6 ? lp.zy : lp.xz) * 34.0;
		float t = step(0.5, fract((floor(w.x) + floor(w.y)) * 0.25));
		c = mix(a, b, t * (0.6 + 0.4 * fract(w.x)));
	} else if (mode == 8) {
		float panel = side * step(0.42, lp.y) * step(lp.y, 0.92);
		float g = fract(lp.y * 9.0 + n1 * 1.4 + sin(lp.z * 1.3) * 0.1);
		c = mix(vec3(0.52, 0.47, 0.36), mix(b, a, g), panel);
		m *= 0.1;
	} else if (mode == 9) {
		float t = n1 * 3.0 + n2 * 1.2 + dot(NORMAL, VIEW) * 1.3;
		c = mix(a, 0.5 + 0.5 * cos(6.283 * (t + vec3(0.0, 0.33, 0.67))), 0.6);
	} else if (mode == 10) {
		float s = smoothstep(0.50, 0.54, n1 * 0.55 + texture(noise, lp.zy * 0.8).g * 0.2 - u.z * 0.22 - u.y * 0.04);
		c = mix(c, b, s);
		r = mix(r, 0.18, s);
	} else if (mode == 11) {
		float cr = 1.0 - smoothstep(0.02, 0.16, tri(noise, lp * 0.36, ln, 1));
		float pulse = 0.65 + 0.35 * sin(TIME * 1.7 + lp.z * 1.4);
		e = b * cr * glow * pulse;
		c = mix(c, b * 0.4, cr);
	} else if (mode == 12) {
		vec3 sp = lp * 0.5 + vec3(0.0, 0.0, TIME * 0.012);
		float st = smoothstep(0.86, 0.93, tri(noise, sp * 2.3, ln, 2));
		float neb = smoothstep(0.42, 0.75, tri(noise, sp * 0.4, ln, 0));
		e = (b * neb * 0.35 + vec3(0.9, 0.95, 1.0) * st) * glow * 0.5;
		c = mix(c, b * 0.25, neb);
	} else {
		c = mix(a, mix(a, b, 0.35), smoothstep(0.35, 0.7, n1) * 0.5);
	}

	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	c = mix(c, b, shift * smoothstep(0.1, 0.8, fres * 2.0));
	c += flake * step(0.80, tri(noise, lp * 11.0, ln, 2)) * 0.22;

	// Chips and scratches down to primer and steel
	float wear = COLOR.g * (0.55 + grain * 0.9) + damage * 0.35 * n2;
	float chip = smoothstep(0.62, 0.72, wear);
	c = mix(c, vec3(0.30, 0.28, 0.26), chip * 0.85);
	m = mix(m, 0.75, chip);
	r = mix(r, 0.5, chip);
	// Scorching
	float burnt = smoothstep(0.62, 0.35, n1 + 0.25 - damage * 0.55) * step(0.02, damage);
	c = mix(c, vec3(0.025, 0.02, 0.018), burnt * damage);
	r = mix(r, 0.9, burnt * damage);
	// Dust from the road, thick near the ground and in the corners
	float low = 1.0 - smoothstep(0.25, 1.15, lp.y);
	float d = clamp(dirt * (0.25 + low * 0.9 + (1.0 - COLOR.r) * 0.7 + top * 0.25) * (0.5 + n2), 0.0, 0.88);
	c = mix(c, dust_colour.rgb * (0.65 + 0.35 * grain), d);
	r = mix(r, 0.95, d);
	m *= 1.0 - d;
	// Whoever was in the way
	float bl = smoothstep(1.02 - blood * 0.62, 1.10 - blood * 0.62, n1 * 0.55 + n2 * 0.35 + low * 0.22 - u.z * 0.20) * step(0.001, blood);
	c = mix(c, vec3(0.16, 0.004, 0.004) * (0.6 + 0.6 * n2), bl * 0.95);
	r = mix(r, 0.16, bl);
	m *= 1.0 - bl;
	c = mix(c, vec3(0.75, 0.88, 0.95), frost * (0.45 + 0.55 * grain));

	ALBEDO = c;
	METALLIC = m;
	ROUGHNESS = clamp(r + (grain - 0.5) * 0.08, 0.03, 1.0);
	CLEARCOAT = (1.0 - d) * (1.0 - chip) * (1.0 - r) * 0.8;
	CLEARCOAT_ROUGHNESS = 0.08;
	AO = mix(0.35, 1.0, COLOR.r);
	EMISSION = e + vec3(1.0, 0.12, 0.05) * hurt * 0.9;
}
