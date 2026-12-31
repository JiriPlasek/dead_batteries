shader_type spatial;
// The edge of the table. The ground runs up it and turns into a painted board: the desert was always scenery.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D sand_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wood_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wood_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wood_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mural : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 sand_tint : source_color = vec3(1.0);
// The painted sky, tools/maps/mural.py: four strips under each other, each a quarter of the way round.
uniform float mural_on = 0.0;
uniform float around = 1689.0;		// metres
uniform vec2 bare = vec2(2.0);		// from where to where nobody finished it, 0..1 of the way round
uniform sampler2D extra : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 extra_at = vec2(-1.0);	// two more pictures next to each other, 22 m a piece: where their middle is, 0..1
uniform float glow = 0.0;		// how much the pale green paint shines
uniform float lamps = 0.0;		// picture lights along the top edge, so many times round
uniform vec3 lamp_colour : source_color = vec3(1.0, 0.80, 0.56);

varying vec3 lp;
varying float table;	// 1 when the map stands on the table in the room: then this is a board of 15 cm that people lean on

void vertex() {
	lp = VERTEX;
	table = step(length(MODEL_MATRIX[0].xyz), 0.5);
}

void fragment() {
	vec2 g = UV;
	vec3 s = texture(sand_d, lp.xz / 4.2 + vec2(lp.y * 0.21)).rgb * mix(vec3(1.0), texture(sand_d, lp.xz / 31.0).rgb * 2.0, 0.3) * sand_tint;
	vec3 sn = texture(sand_n, lp.xz / 4.2).rgb;
	// Giant plywood: one sheet is a car park wide. For people it is finer: lengths of 1.3 m, none like the next.
	vec2 wuv = vec2(g.y / 46.0, g.x / 46.0);
	float piece = floor(g.y / 83.0);
	if (table > 0.5) {
		wuv = vec2(g.y / 21.0 + piece * 0.37, g.x / 21.0 + piece * 0.61);
	}
	vec3 w = texture(wood_d, wuv).rgb;
	vec3 wa = texture(wood_a, wuv).rgb;
	vec3 wn = texture(wood_n, wuv).rgb;
	float gloss = 0.62;
	if (table > 0.5) {
		// a little more contrast than the picture has, and slow changes from light to dark
		const vec3 GREY = vec3(0.30, 0.59, 0.11);
		float mean = dot(textureLod(wood_d, vec2(0.5), 12.0).rgb, GREY);
		float big = dot(texture(wood_d, wuv * vec2(0.13, 0.21) + 0.31).rgb, GREY) / mean;
		w *= pow(dot(w, GREY) / mean, 0.35) * mix(1.0, big, 1.2) * (0.92 + 0.16 * fract(piece * 0.618));
		// rubbed pale along both edges, dark in the joints
		float hands = texture(wood_a, wuv.yx * 0.31 + 0.17).r;
		float rub = max(smoothstep(1.9, 0.0, abs(g.x - 31.4)), smoothstep(1.9, 0.0, abs(g.x - 41.3))) * smoothstep(0.80, 0.97, hands);
		w = mix(w, w * 1.16 + 0.03, rub * 0.7);
		float joint = abs(fract(g.y / 83.0 + 0.5) - 0.5) * 83.0;
		w *= 1.0 - 0.85 * smoothstep(0.075, 0.03, joint) * smoothstep(24.0, 27.0, g.x);
		gloss = clamp(0.30 + 0.34 * wa.g + 0.12 * (1.0 - hands) - 0.06 * rub, 0.3, 0.8);
	}
	float up = lp.y;
	float drift = texture(sand_d, g.yx / 23.0).r;
	float edge = mural_on > 0.5 ? up - 2.4 - drift * 3.2 : up - 4.2 - drift * 5.0;
	float k = smoothstep(-0.7, 0.7, edge);
	vec3 board = w * vec3(0.72, 0.60, 0.48);
	vec3 shine = vec3(0.0);
	if (mural_on > 0.5) {
		float t = min(g.y / around, 0.99999) * 4.0;
		vec2 at = vec2((32.0 + fract(t) * 8128.0) / 8192.0, (floor(t) + clamp((31.5 - g.x) / 21.5, 0.03, 0.97)) * 0.25);
		vec2 per = vec2(4.0 / around, -0.25 / 21.5);
		vec3 m = textureGrad(mural, at, dFdx(g.yx) * per, dFdy(g.yx) * per).rgb;
		// White means bare wood in the piece nobody finished. Along the top the paint has been knocked off.
		float way = g.y / around;
		float least = min(m.r, min(m.g, m.b));
		float most = max(m.r, max(m.g, m.b));
		float drawn = step(bare.x - 0.02, way) * step(way, bare.y + 0.02) * max(smoothstep(0.30, 0.60, least), smoothstep(0.34, 0.14, (most - least) / max(most, 0.02)));
		float wood = drawn;
		float worn = texture(wood_a, wuv * 3.7).g * 0.6 + texture(wood_d, wuv * vec2(1.9, 5.3)).r * 0.5;
		wood = max(wood, smoothstep(0.0, 0.12, worn - 0.66 + smoothstep(28.5, 31.2, g.x) * 0.30));
		wood = max(wood, smoothstep(31.0, 31.3, g.x));
		board = mix(m * (0.86 + 0.5 * w.g), mix(board, pow(w, vec3(0.75)) * vec3(1.05, 0.92, 0.74) * mix(vec3(1.0), m, drawn), smoothstep(30.0, 28.0, g.x)), wood);
		gloss = mix(0.55, gloss, wood);
		shine = m * smoothstep(0.12, 0.45, m.g - max(m.r, m.b)) * glow * (1.0 - wood) * k;
	}
	vec3 below = s;
	if (extra_at.x >= 0.0) {
		float cell = abs(g.y / around - extra_at.x) < abs(g.y / around - extra_at.y) ? 0.0 : 1.0;
		vec2 q = vec2((g.y - mix(extra_at.x, extra_at.y, cell) * around) / 22.0 + 0.5, 1.0 - g.x / 22.0);
		vec2 dx = dFdx(g.yx) * vec2(0.5, -1.0) / 22.0;
		vec2 dy = dFdy(g.yx) * vec2(0.5, -1.0) / 22.0;
		if (q.x > 0.01 && q.x < 0.99 && q.y > 0.0) {
			vec4 e = textureGrad(extra, vec2((q.x + cell) * 0.5, q.y), dx, dy);
			vec3 paint = mix(e.rgb * (0.86 + 0.5 * w.g), w * vec3(0.95, 0.80, 0.62), smoothstep(0.70, 0.90, min(e.r, min(e.g, e.b))));
			// Sand has blown over the lowest part of it.
			float a = e.a * smoothstep(0.30, 0.42, texture(sand_d, g.yx / 9.0).r + g.x * 0.16);
			board = mix(board, paint, a);
			below = mix(s, paint, a);
			gloss = mix(gloss, 0.6, a);
			k = max(k, a);
			shine *= 1.0 - a;
		}
	}
	vec3 seen = mix(below, board, k) * mix(0.55, 1.0, COLOR.r);
	if (lamps > 0.5) {
		// What each lamp up there throws on the wall under it. One of them has a loose wire.
		float n = g.y / around * lamps;
		float one = floor(n);
		float dx = (fract(n) - 0.5) * around / lamps;
		float dy = 31.0 - g.x;
		float pool = pow(1.0 + dx * dx / 70.0 + dy * dy / 150.0, -1.6) * smoothstep(32.0, 30.4, g.x);
		float bad = step(fract(one * 0.381966), 0.03);
		float flick = 1.0 - bad * step(0.35, fract(sin(floor(TIME * 9.0) * 12.9898) * 43758.5));
		shine += seen * lamp_colour * pool * flick * 2.6;
	}
	ALBEDO = seen;
	NORMAL_MAP = mix(sn, wn, k);
	NORMAL_MAP_DEPTH = 0.8;
	EMISSION = shine;
	ROUGHNESS = mix(0.95, gloss, k);
	SPECULAR = 0.4;
}
