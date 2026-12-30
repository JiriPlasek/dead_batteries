shader_type spatial;
// Same treatment as surface.gdshader for things that need no scan: steel, plastic, rubber, glass, lamps.
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 tint : source_color = vec4(1.0);
uniform float metal = 0.0;
uniform float rough = 0.5;
uniform float glow = 0.0;
uniform float dust = 1.0;
uniform sampler2D t_grunge : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;

global uniform vec4 dust_colour : source_color;
global uniform float dust_amount;
global uniform float lamp_power;

varying float up;

void vertex() {
	up = normalize((MODEL_NORMAL_MATRIX * NORMAL)).y;
}

void fragment() {
	float g = texture(t_grunge, UV * 0.37).g;
	vec3 c = tint.rgb * (0.9 + 0.2 * COLOR.b);
	float grime = smoothstep(0.1, 0.9, (1.0 - COLOR.r) * 1.3 + (g - 0.5) * 0.6);
	c = mix(c, vec3(0.075, 0.055, 0.04), grime * 0.7);
	float lie = smoothstep(0.55, 0.95, up) * dust * dust_amount * (0.3 + 0.7 * g);
	c = mix(c, dust_colour.rgb, clamp(lie, 0.0, 0.75));
	ALBEDO = c;
	METALLIC = metal * (1.0 - grime * 0.8) * (1.0 - lie);
	ROUGHNESS = clamp(mix(rough * (0.75 + 0.5 * g), 0.9, max(grime * 0.7, lie)), 0.03, 1.0);
	EMISSION = tint.rgb * glow * lamp_power * (1.0 - grime * 0.6);
	AO = mix(0.4, 1.0, COLOR.r);
}
