shader_type spatial;
// Bone on an x-ray: glows by itself, brighter at the edges, and red hot where it has just come apart.
render_mode blend_mix, depth_draw_opaque, cull_back, shadows_disabled, fog_disabled;

uniform sampler2D t_diff : source_color, hint_default_white;
uniform sampler2D t_nor : hint_normal;
uniform sampler2D t_arm : hint_default_white;
uniform float hot = 0.0;

void fragment() {
	vec3 c = texture(t_diff, UV).rgb * COLOR.rgb;
	vec3 arm = texture(t_arm, UV).rgb;
	NORMAL_MAP = texture(t_nor, UV).rgb;
	float face = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float rim = pow(1.0 - face, 1.8);
	ALBEDO = c;
	ROUGHNESS = 0.45;
	SPECULAR = 0.4;
	float fresh = UV2.x * step(0.001, hot);
	vec3 cold = c * (0.35 + 0.35 * face) * arm.r + vec3(0.45, 0.72, 1.0) * rim * 0.75;
	EMISSION = mix(cold, vec3(1.0, 0.10, 0.03) * (0.6 + 2.6 * hot), clamp(fresh * (0.35 + hot), 0.0, 1.0));
}
