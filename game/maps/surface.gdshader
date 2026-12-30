shader_type spatial;
// Everything built in the world: scanned surface, dirt in the corners, worn edges and dust lying on top.
// Vertex colour: r = open and clean .. 0 filthy, g = edge wear, b = random per part.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D t_diff : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0);
uniform float desaturate = 0.0;
uniform float tile = 2.0;
uniform float dust = 1.0;
uniform float wet = 0.0;

global uniform vec4 dust_colour : source_color;
global uniform float dust_amount;

varying float up;

void vertex() {
	up = normalize((MODEL_NORMAL_MATRIX * NORMAL)).y;
}

void fragment() {
	vec2 uv = UV / tile;
	vec3 c = texture(t_diff, uv).rgb;
	vec3 arm = texture(t_arm, uv).rgb;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(c, vec3(l), desaturate) * tint.rgb * (0.9 + 0.2 * COLOR.b);
	float grime = 1.0 - COLOR.r;
	float broken = smoothstep(0.15, 0.85, grime * 1.25 + (0.5 - l) * 0.5);
	c = mix(c, c * vec3(0.36, 0.29, 0.22), broken * 0.75);
	float wear = smoothstep(0.55, 0.9, COLOR.g * (0.6 + l));
	c = mix(c, c * 1.35 + 0.03, wear * 0.5);
	float lie = smoothstep(0.55, 0.95, up) * dust * dust_amount * (0.35 + 0.65 * smoothstep(0.25, 0.7, arm.r * (1.2 - l)));
	c = mix(c, dust_colour.rgb, clamp(lie, 0.0, 0.8));
	ALBEDO = c;
	NORMAL_MAP = texture(t_nor, uv).rgb;
	NORMAL_MAP_DEPTH = mix(1.1, 0.4, lie);
	ROUGHNESS = mix(clamp(arm.g + broken * 0.2, 0.05, 1.0), 0.95, lie);
	ROUGHNESS = mix(ROUGHNESS, 0.12, wet * smoothstep(0.5, 0.95, up));
	METALLIC = arm.b * (1.0 - lie) * (1.0 - broken * 0.6);
	AO = arm.r * mix(0.35, 1.0, COLOR.r);
	AO_LIGHT_AFFECT = 0.25;
}
