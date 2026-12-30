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

void vertex() {
	lp = VERTEX;
}

void fragment() {
	vec2 g = UV;
	vec3 s = texture(sand_d, lp.xz / 4.2 + vec2(lp.y * 0.21)).rgb * mix(vec3(1.0), texture(sand_d, lp.xz / 31.0).rgb * 2.0, 0.3) * sand_tint;
	// Giant plywood: one sheet is a car park wide.
	vec2 wuv = vec2(g.y / 46.0, g.x / 46.0);
	vec3 w = texture(wood_d, wuv).rgb;
	vec3 wa = texture(wood_a, wuv).rgb;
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
	NORMAL_MAP = mix(texture(sand_n, lp.xz / 4.2).rgb, texture(wood_n, wuv).rgb, k);
	NORMAL_MAP_DEPTH = 0.8;
	ROUGHNESS = mix(0.95, 0.62, k);
	SPECULAR = 0.4;
}
