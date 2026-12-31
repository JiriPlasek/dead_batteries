shader_type spatial;
// The ground. Works in the map's own space, so the same mesh can stand in the room at 1/64 scale.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D m_normal : filter_linear, repeat_disable;       // xz of the ground normal
uniform sampler2D m_splat : filter_linear, repeat_disable;        // gravel, mud, dirt track, yard
uniform sampler2D m_masks : filter_linear, repeat_disable;        // sky view, baked sun, scorch, macro
uniform sampler2D m_road : filter_linear, repeat_disable;         // signed distance, distance along; the same for a runway
uniform sampler2D m_lines : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_black;      // white paint, yellow paint

uniform sampler2D sand_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gravel_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D yard_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D yard_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D yard_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_a : filter_linear_mipmap_anisotropic, repeat_enable;

uniform vec3 sand_tint : source_color = vec3(1.0);
uniform vec3 gravel_tint : source_color = vec3(1.0);
uniform vec3 mud_tint : source_color = vec3(1.0);
uniform vec3 dirt_tint : source_color = vec3(1.0);
uniform vec3 yard_tint : source_color = vec3(1.0);
uniform vec3 cliff_tint : source_color = vec3(1.0);
uniform vec3 road_tint : source_color = vec3(1.0);
uniform vec3 paint_colour : source_color = vec3(0.72, 0.5, 0.12);
uniform float road_half = 5.4;
uniform float road_on = 1.0;
uniform float map_half = 224.0;
uniform float metres = 1.0;          // map metres per world unit: 1 outside, 64 on the table
uniform float strata = 1.0;
uniform float desat = 0.0;
uniform vec3 wash : source_color = vec3(1.0);
uniform sampler2D paint_map : filter_linear, repeat_disable, hint_default_black;      // blood, burns, rubber (arena/ground_paint.gd)
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float paint_on = 0.0;
uniform vec3 blood_colour : source_color = vec3(0.20, 0.008, 0.005);
uniform float lines_on = 0.0;
uniform float runway_on = 0.0;
uniform float runway_half = 13.0;
uniform float slab = 0.0;            // side of the concrete plates a yard is laid from, in metres. They lie diagonally, like everything there
uniform float wet = 0.0;             // it has rained not long ago
uniform float ember = 0.0;           // what is badly burnt still glows in the cracks

varying vec3 lp;

void vertex() {
	lp = VERTEX;
}

vec3 far_mix(sampler2D t, vec2 uv, float dist) {
	vec3 a = texture(t, uv).rgb;
	float k = smoothstep(18.0, 110.0, dist) * 0.65;
	if (k > 0.01) {
		a = mix(a, texture(t, uv * 0.143 + 0.37).rgb, k);
	}
	return a;
}

vec3 unpack(vec3 n) {
	vec2 xy = n.xy * 2.0 - 1.0;
	return vec3(xy, sqrt(max(0.0, 1.0 - dot(xy, xy))));
}

float crisp(float w, float h) {
	// Lets the higher parts of a layer show first, so borders follow the stones instead of a gradient.
	return smoothstep(0.32, 0.68, w + (h - 0.5) * 0.9 * 4.0 * w * (1.0 - w));
}

void fragment() {
	vec2 muv = (lp.xz + map_half + 0.5) / (2.0 * map_half + 1.0);
	float dist = length(VERTEX) * metres;
	vec2 nxz = texture(m_normal, muv).rg * 2.0 - 1.0;
	vec3 N = normalize(vec3(nxz.x, sqrt(max(0.02, 1.0 - dot(nxz, nxz))), nxz.y));
	vec4 sp = texture(m_splat, muv);
	vec4 mk = texture(m_masks, muv);
	vec4 rw = texture(m_road, muv);
	vec2 rd = rw.xy;
	vec2 p = lp.xz;
	float paved = 0.0;

	// Sand is under everything.
	vec2 uv = p / 4.2;
	vec3 c = far_mix(sand_d, uv, dist) * sand_tint;
	vec3 n = unpack(texture(sand_n, uv).rgb);
	vec3 arm = texture(sand_a, uv).rgb;

	float w = sp.r;
	if (w > 0.03) {
		uv = p / 5.3;
		vec3 a = texture(gravel_a, uv).rgb;
		vec3 d = far_mix(gravel_d, uv, dist);
		float k = crisp(w, dot(d, vec3(0.6)) + a.r - 0.7);
		c = mix(c, d * gravel_tint, k);
		n = mix(n, unpack(texture(gravel_n, uv).rgb), k);
		arm = mix(arm, a, k);
	}
	w = sp.g;
	if (w > 0.03) {
		uv = p / 5.0;
		vec3 a = texture(mud_a, uv).rgb;
		float k = crisp(w, a.r);
		c = mix(c, far_mix(mud_d, uv, dist) * mud_tint, k);
		n = mix(n, unpack(texture(mud_n, uv).rgb), k);
		arm = mix(arm, a, k);
	}
	w = sp.b;
	if (w > 0.03) {
		uv = p / 4.6;
		vec3 a = texture(dirt_a, uv).rgb;
		float k = crisp(w, a.r);
		c = mix(c, far_mix(dirt_d, uv, dist) * dirt_tint, k);
		n = mix(n, unpack(texture(dirt_n, uv).rgb), k);
		arm = mix(arm, a, k);
	}
	w = sp.a;
	if (w > 0.03) {
		uv = p / 5.0;
		vec3 a = texture(yard_a, uv).rgb;
		float k = crisp(w, a.r * 0.8 + mk.a * 0.4);
		vec3 d = far_mix(yard_d, uv, dist) * yard_tint;
		if (slab > 0.0) {
			vec2 q = vec2(p.x - p.y, p.x + p.y) * (0.70711 / slab);
			vec2 id = floor(q);
			float one = fract(sin(dot(id, vec2(12.9898, 78.233))) * 43758.5453);
			d *= mix(0.80, 1.12, one) * (one > 0.93 ? 0.62 : 1.0);
			vec2 g = (0.5 - abs(q - id - 0.5)) * slab;
			float soft = clamp(dist * 0.0014, 0.012, 0.25);
			float seam = 1.0 - smoothstep(0.035, 0.05 + soft, min(g.x, g.y));
			d = mix(d, vec3(0.022, 0.021, 0.020), seam * 0.85 * (1.0 - smoothstep(60.0, 180.0, dist) * 0.7));
		}
		c = mix(c, d, k);
		n = mix(n, unpack(texture(yard_n, uv).rgb), k);
		arm = mix(arm, a, k);
		paved = k;
	}

	// Road: asphalt that crumbles at the edge, faded paint, sand blown over it.
	float ad = abs(rd.x);
	if (road_on > 0.5 && ad < road_half + 1.6) {
		uv = vec2(rd.x, rd.y) / 6.0;
		vec3 a = texture(road_a, uv).rgb;
		vec3 d = far_mix(road_d, uv, dist);
		float crumble = texture(sand_a, p / 9.0).r * 1.3 + mk.a * 0.6;
		float k = smoothstep(road_half + 0.25, road_half - 0.75, ad + (crumble - 1.0) * 1.1);
		vec3 asphalt = d * road_tint;
		float worn = texture(road_a, uv * 0.61 + 0.2).r * 0.75 + texture(gravel_a, rd.yx / 7.0).r * 0.55;
		float line = smoothstep(0.075, 0.045, abs(ad - 0.16));
		float dash = smoothstep(0.085, 0.055, abs(ad - (road_half - 0.75)));
		float paint = max(line, dash) * smoothstep(0.52, 0.95, worn);
		vec3 col = mix(vec3(0.62, 0.6, 0.55), paint_colour, step(ad, 1.0));
		asphalt = mix(asphalt, col, paint * 0.75);
		float drift = smoothstep(0.62, 1.05, mk.a + (0.5 - a.r) * 0.35 + smoothstep(1.5, road_half, ad) * 0.38);
		k *= 1.0 - drift * 0.85;
		c = mix(c, asphalt, k);
		n = mix(n, unpack(texture(road_n, uv).rgb), k);
		arm = mix(arm, vec3(a.r, mix(a.g, 0.6, 0.4), 0.0), k);
		paved = max(paved, k);
	}

	// Runway: laid in lanes, mended in squares, black from tyres down the middle.
	ad = abs(rw.z);
	if (runway_on > 0.5 && ad < runway_half + 1.6) {
		uv = rw.zw / 7.0;
		vec3 a = texture(road_a, uv).rgb;
		vec3 d = far_mix(road_d, uv, dist) * road_tint;
		float crumble = texture(sand_a, p / 9.0).r * 1.3 + mk.a * 0.6;
		float k = smoothstep(runway_half + 0.2, runway_half - 0.6, ad + (crumble - 1.0) * 0.9);
		vec2 plate = vec2(floor((rw.z + runway_half) / 4.34), floor(rw.w / 17.0));
		float one = fract(sin(dot(plate, vec2(41.3, 289.1))) * 43758.5453);
		d *= mix(0.86, 1.1, one) * (one > 0.86 ? 0.66 : 1.0);
		float joint = min(abs(fract((rw.z + runway_half) / 4.34) - 0.5), abs(fract(rw.w / 17.0) - 0.5) * 3.9);
		d *= mix(1.0, 0.45, smoothstep(0.482, 0.496, max(abs(fract((rw.z + runway_half) / 4.34) - 0.5), 0.5 - (0.5 - abs(fract(rw.w / 17.0) - 0.5)) * 3.9)) * (1.0 - smoothstep(50.0, 140.0, dist)));
		float skid = texture(noise, vec2(rw.z * 0.21, rw.w * 0.0045)).r * 0.7 + texture(noise, vec2(rw.z * 0.63, rw.w * 0.011)).g * 0.5;
		d = mix(d, d * 0.30, smoothstep(0.50, 0.80, skid) * smoothstep(9.5, 2.0, ad) * 0.8);
		c = mix(c, d, k);
		n = mix(n, unpack(texture(road_n, uv).rgb), k);
		arm = mix(arm, vec3(a.r, mix(a.g, 0.6, 0.4), 0.0), k);
		paved = max(paved, k);
	}

	if (lines_on > 0.5) {
		vec2 ln = texture(m_lines, muv).rg;
		if (ln.r + ln.g > 0.01) {
			float worn = smoothstep(0.30, 0.85, texture(road_a, p / 3.7).r * 0.7 + texture(gravel_a, p / 6.1).r * 0.5);
			float k = max(ln.r, ln.g) * mix(0.35, 0.9, worn) * paved;
			c = mix(c, mix(vec3(0.62, 0.61, 0.57), paint_colour, step(ln.r, ln.g)), k);
			arm.g = mix(arm.g, 0.55, k);
		}
	}

	// Rock where it is steep.
	float steep = 1.0 - N.y;
	float cw = smoothstep(0.17, 0.42, steep + (mk.a - 0.5) * 0.12);
	vec3 detail = n;
	vec3 wn = normalize(N * detail.z + vec3(1.0, 0.0, 0.0) * detail.x * 0.9 + vec3(0.0, 0.0, -1.0) * detail.y * 0.9);
	if (cw > 0.01) {
		vec3 bl = pow(abs(N), vec3(4.0));
		bl.y *= 0.4;
		bl /= bl.x + bl.y + bl.z;
		vec2 ux = vec2(lp.z, -lp.y) / 9.0;
		vec2 uz = vec2(lp.x, -lp.y) / 9.0;
		vec2 uy = lp.xz / 9.0;
		vec3 cd = texture(cliff_d, ux).rgb * bl.x + texture(cliff_d, uz).rgb * bl.z + texture(cliff_d, uy).rgb * bl.y;
		vec3 ca = texture(cliff_a, ux).rgb * bl.x + texture(cliff_a, uz).rgb * bl.z + texture(cliff_a, uy).rgb * bl.y;
		vec3 nx = unpack(texture(cliff_n, ux).rgb);
		vec3 nz = unpack(texture(cliff_n, uz).rgb);
		vec3 rn = normalize(N * 1.1 + vec3(0.0, nx.y, nx.x) * bl.x * 1.2 + vec3(nz.x, nz.y, 0.0) * bl.z * 1.2);
		// Bands of colour from old sea beds.
		float band = sin(lp.y * 1.7 + mk.a * 5.0 + sin(lp.x * 0.05) * 1.6) * 0.5 + 0.5;
		float band2 = sin(lp.y * 0.55 + mk.a * 3.0) * 0.5 + 0.5;
		cd *= cliff_tint * mix(vec3(1.0), mix(vec3(0.80, 0.70, 0.62), vec3(1.16, 1.05, 0.94), band) * mix(0.88, 1.08, band2), strata);
		float k = crisp(cw, ca.r);
		c = mix(c, cd, k);
		wn = normalize(mix(wn, rn, k));
		arm = mix(arm, ca, k);
	}

	// The scans come from many places. Pull them towards one sunburnt palette.
	float lum = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(c, lum * wash * 1.28, desat);
	c = mix(c, c * mix(vec3(0.12, 0.10, 0.09), vec3(0.24, 0.20, 0.18), min(ember, 1.0)), mk.b * 0.9);
	c *= mix(0.84, 1.14, mk.a);
	float rough = clamp(arm.g, 0.35, 1.0);
	float shine = 0.35;
	if (paint_on > 0.5) {
		vec3 pt = texture(paint_map, muv).rgb;
		float close = 1.0 - smoothstep(90.0, 170.0, dist);
		if (pt.r + pt.g + pt.b > 0.02) {
			// Fine noise and the relief of the ground break up what is a fairly coarse picture.
			float n1 = texture(noise, p * 0.37).r * 0.6 + texture(noise, p * 1.9).g * 0.4;
			float low = 1.0 - arm.r * 0.6;
			float bl = smoothstep(0.30, 0.52, pt.r * 1.35 + (n1 - 0.5) * 0.75 + (low - 0.5) * 0.2) * step(0.02, pt.r);
			float thick = smoothstep(0.55, 1.0, pt.r);
			float bu = pt.g * (0.55 + n1 * 0.75);
			float ru = clamp(pt.b, 0.0, 1.0) * (0.45 + 0.6 * arm.r);
			c = mix(c, c * 0.34, clamp(ru, 0.0, 0.75) * close);
			c = mix(c, vec3(0.018, 0.015, 0.013), clamp(bu, 0.0, 0.93));
			c = mix(c, mix(c * vec3(0.55, 0.10, 0.07), blood_colour, 0.55 + 0.45 * thick), bl * 0.94);
			rough = mix(rough, mix(0.6, 0.34, thick), bl * close);
			shine = mix(shine, 0.12, bl);
		}
	}
	if (wet > 0.0 && paved > 0.05) {
		// Water stands where the ground is flat and a little low, and darkens what is round it.
		float low = texture(noise, p * 0.0043 + 0.21).r * 0.70 + texture(noise, p * 0.021).b * 0.24 + texture(noise, p * 0.11).b * 0.06 + (0.5 - arm.r) * 0.08;
		float flat_ = smoothstep(0.965, 0.995, N.y) * paved * wet;
		float damp = smoothstep(0.46, 0.64, low) * flat_;
		float pool = smoothstep(0.635, 0.665, low) * flat_;
		c *= mix(1.0, 0.50, damp);
		rough = mix(mix(rough, rough * 0.55, damp), 0.045, pool);
		shine = mix(mix(shine, 0.5, damp), 0.55, pool);
		wn = normalize(mix(wn, N, max(pool, damp * 0.35)));
	}
	if (ember > 0.0 && mk.b > 0.55) {
		// Wide cracks, here and there, and only in the middle of the burn all the way down to white hot.
		float crack = 1.0 - texture(mud_a, p / 17.0).r;
		float some = smoothstep(0.42, 0.62, texture(noise, p * 0.031).r);
		float breath = 0.62 + 0.38 * sin(TIME * 0.8 + p.x * 0.11 + p.y * 0.09);
		float hot = smoothstep(0.58, 1.0, mk.b + (mk.a - 0.5) * 0.3);
		float open = smoothstep(0.50, 0.80, crack + hot * 0.16) * some * hot;
		EMISSION = mix(vec3(0.85, 0.07, 0.006), vec3(1.0, 0.42, 0.10), open * hot) * open * breath * 7.0 * ember;
	}
	ALBEDO = c;
	ROUGHNESS = rough;
	SPECULAR = shine;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(wn, 0.0)).xyz);
	// Beyond the reach of real shadows, fall back on the ones baked for this sun.
	float far = smoothstep(150.0, 215.0, dist);
	AO = mix(mk.r, mk.r * mix(0.42, 1.0, mk.g), far) * mix(0.6, 1.0, arm.r);
	AO_LIGHT_AFFECT = far;
}
