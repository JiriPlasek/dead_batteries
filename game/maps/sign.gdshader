shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform sampler2D t_diff : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D t_grunge : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
global uniform float lamp_power;
uniform float lit = 0.0;

void fragment() {
	vec4 c = texture(t_diff, UV);
	if (c.a < 0.35) {
		discard;
	}
	float g = texture(t_grunge, UV * 2.3).g;
	ALBEDO = c.rgb * mix(0.72, 1.0, g) * mix(0.6, 1.0, COLOR.r);
	ROUGHNESS = 0.55 + 0.35 * g;
	METALLIC = 0.0;
	EMISSION = c.rgb * lit * lamp_power;
}
