shader_type spatial;
// The two roller shutters over the table: painted steel slats that come out of a slot in the rim. Whatever is still in the
// slot is not drawn. `shut` 0 is open, 1 is closed; one half is the mirror of the other.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D t_diff : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_arm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D t_paint : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 tint : source_color = vec4(0.35, 0.42, 0.36, 1.0);
uniform float side = 1.0;
uniform float shut = 1.0;
uniform float hole = 3.503;                // half the width of the hole in the table...
uniform float corner = 0.75;               // ...and how round its corners are
uniform float slat = 0.105;

varying vec3 at;                           // on the closed shutter
varying vec3 where_;                       // in the room, from the middle of the table

void vertex() {
	at = VERTEX;
	VERTEX.x += side * (1.0 - shut) * hole;
	where_ = VERTEX;
}

void fragment() {
	vec2 q = abs(where_.xz) - vec2(hole - corner);
	if (length(max(q, 0.0)) - corner > 0.0) {
		discard;
	}
	vec2 uv = at.xz;
	float k = fract(abs(at.x) / slat);
	float number = floor(abs(at.x) / slat);
	// Each slat is a shallow bow with a hinge between it and the next one.
	float bow = (k - 0.5) * 2.0;
	float hinge = smoothstep(0.80, 0.97, abs(bow));
	vec3 c = texture(t_diff, uv * 0.55 + vec2(number * 0.37, number * 0.11)).rgb;
	vec3 arm = texture(t_arm, uv * 0.55 + vec2(number * 0.37, number * 0.11)).rgb;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	vec3 paint = texture(t_paint, uv / 7.02 + 0.5).rgb;
	c = mix(vec3(l), c, 0.35) * 2.1 * tint.rgb * (0.92 + 0.16 * fract(number * 0.618));
	c = mix(c, vec3(0.80, 0.76, 0.66) * (0.65 + 0.5 * l), paint.r * 0.92);
	c = mix(c, vec3(0.78, 0.50, 0.06) * (0.65 + 0.5 * l), paint.g * 0.95);
	float dark = smoothstep(0.13, 0.127, abs(at.x)) * (1.0 - paint.g);
	c = mix(c, vec3(0.035), dark * 0.85);
	c *= mix(1.0, 0.45, paint.b * 0.8);
	c *= mix(1.0, 0.16, hinge);
	ALBEDO = c;
	METALLIC = 0.35 * (1.0 - max(paint.r, paint.g)) * (1.0 - hinge);
	ROUGHNESS = clamp(0.34 + 0.35 * arm.g + 0.25 * paint.b + 0.3 * hinge, 0.2, 1.0);
	float lean = bow * 0.42 * (1.0 - hinge) * sign(at.x);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(lean, 1.0, 0.0)), 0.0)).xyz);
	AO = 1.0 - 0.6 * hinge;
}
