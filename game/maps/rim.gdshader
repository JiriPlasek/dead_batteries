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
uniform float mural_on = 0.0;
uniform float around = 1700.0;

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
	vec3 board = w * vec3(0.72, 0.60, 0.48);
	if (mural_on > 0.5) {
		vec4 m = texture(mural, vec2(g.y / around, 1.0 - clamp((up - 1.0) / 21.0, 0.0, 1.0)));
		float chip = smoothstep(0.38, 0.5, wa.r * 0.6 + texture(wood_a, wuv * 3.7).g * 0.5);
		board = mix(board, m.rgb * (0.82 + 0.3 * w.g), m.a * chip * smoothstep(21.5, 20.6, up));
	}
	float edge = up - 4.2 - texture(sand_d, g.yx / 23.0).r * 5.0;
	float k = smoothstep(-0.7, 0.7, edge);
	ALBEDO = mix(s, board, k) * mix(0.55, 1.0, COLOR.r);
	NORMAL_MAP = mix(sn, wn, k);
	NORMAL_MAP_DEPTH = 0.8;
	ROUGHNESS = mix(0.95, gloss, k);
	SPECULAR = 0.4;
}
