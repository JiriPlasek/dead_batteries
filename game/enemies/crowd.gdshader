shader_type spatial;
// One draw call for a whole crowd. Bones come from a picture; body parts can be missing or be all that is left.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#include "res://enemies/crowd.gdshaderinc"

uniform sampler2D t_diff : source_color, filter_linear_mipmap;
uniform sampler2D t_nor : hint_normal, filter_linear_mipmap;
uniform sampler2D t_arm : hint_default_white, filter_linear_mipmap;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 gut : source_color = vec3(0.33, 0.012, 0.008);
uniform float gore = 1.0;
uniform float rim_light = 1.0;
uniform float neon = 0.0;               // How strongly what is painted bright green glows by itself.
uniform float toy = 0.0;                // Plastic: in a fire it does not glow through, it goes black in places and runs.

// INSTANCE_CUSTOM: x frame, y frame of the animation we come from, z how much of that is left, w parts gone (+64 = only this part)
// COLOR from the instance: g flash, b heat (1..2) or frost (0..1), a how hurt (+2 special, +4 dead). From the mesh: r part.

varying float stump;
varying vec3 lp;
varying vec4 inst;
varying float tone;

void vertex() {
	int part = int(COLOR.r * 8.0);
	int bits = int(INSTANCE_CUSTOM.w + 0.5);
	bool only = bits >= 64;
	int which = bits - 64;
	bool gone = only ? part != which : ((bits >> part) & 1) == 1;
	inst = COLOR;
	inst.a = mod(inst.a, 2.0);         // +2 special, +4 dead: that is for the line around them.
	lp = VERTEX;
	tone = fract(float(INSTANCE_ID) * 0.618);
	stump = 0.0;
	if (gone) {
		vec4 pv = pivots[only ? which : part];
		mat4 m = blended(int(pv.w), INSTANCE_CUSTOM);
		VERTEX = (m * vec4(pv.xyz, 1.0)).xyz;
		stump = 1.0;
	} else {
		mat4 m = skin(CUSTOM0, CUSTOM1, INSTANCE_CUSTOM);
		VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
		NORMAL = normalize(mat3(m) * NORMAL);
		TANGENT = normalize(mat3(m) * TANGENT);
		BINORMAL = normalize(cross(NORMAL, TANGENT)) ;
	}
	// Somebody who melts is not equally big in every direction. The light has to know that.
	NORMAL = normalize(NORMAL / vec3(dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz), dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz), dot(MODEL_MATRIX[2].xyz, MODEL_MATRIX[2].xyz)));
}

void fragment() {
	vec4 d = texture(t_diff, UV);
	vec3 arm = texture(t_arm, UV).rgb;
	vec3 c = d.rgb * mix(0.82, 1.14, tone);
	// It wanders with the length of the body: whoever is long would otherwise have stripes from the nose to the tail.
	float n = texture(noise, lp.xy * 1.3 + vec2(sin(lp.z * 1.7), cos(lp.z * 2.3)) * 0.5 + tone).r;
	float r = arm.g;
	NORMAL_MAP = texture(t_nor, UV).rgb;
	// The worse they feel, the worse they look
	float fine = texture(noise, lp.xy * 6.0 + vec2(lp.z * 5.0, tone)).g;
	float soak = n + 0.12 + (fine - 0.5) * 0.16;
	float bl = smoothstep(0.76 - inst.a * 0.5, 0.92 - inst.a * 0.5, soak) * gore;
	float cut = smoothstep(0.03, 0.10, stump + (n - 0.5) * 0.06);
	// It soaks into whatever they are wearing: the weave stays visible, only a fresh cut is all red.
	vec3 wet = gut * (0.22 + 0.5 * fine) + c * gut * 1.6;
	c = mix(c, mix(wet, gut * (0.45 + n), cut), max(bl * 0.92, cut));
	bl = max(bl, cut);
	r = mix(r, mix(0.42, 0.16, max(cut, fine)), bl);
	if (!FRONT_FACING) {
		c = gut * (0.35 + n * 0.8);
		r = 0.25;
	}
	float heat = clamp(inst.b - 1.0, 0.0, 1.0);
	float frost = inst.b <= 1.0 ? inst.b : 0.0;
	float black = smoothstep(0.42, 0.62, n + (fine - 0.5) * 0.35) * max(min(heat * 2.0, 1.0), smoothstep(0.8, 1.0, inst.a));
	c = mix(c, vec3(0.03, 0.022, 0.018), mix(heat * 0.8, black * 0.9, toy));
	r = mix(r, mix(0.16, 0.6, black), min(heat * 2.0, 1.0) * toy);
	c = mix(c, vec3(0.62, 0.80, 0.92), frost * (0.5 + 0.5 * n));
	r = mix(r, 0.12, frost);
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = arm.b * (1.0 - bl);
	AO = arm.r;
	SPECULAR = 0.4;
	// This wanders too: or it would be in stripes on everything one looks at from the side or from above.
	float ember = smoothstep(0.55, 0.75, texture(noise, lp.xy * 2.1 + vec2(sin(lp.z * 4.3), cos(lp.z * 3.1)) * 0.35 + vec2(0.0, -TIME * 0.4)).g) * mix(1.0, black, toy);
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0) * rim_light;
	vec3 q = sqrt(d.rgb);
	float glows = smoothstep(0.22, 0.36, q.g - max(q.r, q.b)) * neon * (1.0 - bl) * (1.0 - heat);
	EMISSION = d.rgb * glows + (c + 0.04) * rim * vec3(1.5, 1.3, 1.15) + vec3(1.0, 0.72, 0.5) * inst.g * 0.42 + vec3(1.0, 0.25, 0.04) * heat * (0.25 - 0.23 * toy + ember * 2.2);
}
