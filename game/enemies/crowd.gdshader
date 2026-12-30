shader_type spatial;
// One draw call for a whole crowd. Bones come from a picture; body parts can be missing or be all that is left.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D bones : filter_nearest, repeat_disable;
uniform sampler2D t_diff : source_color, filter_linear_mipmap;
uniform sampler2D t_nor : hint_normal, filter_linear_mipmap;
uniform sampler2D t_arm : hint_default_white, filter_linear_mipmap;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec4 pivots[6];              // rest position of the joint, and its bone
uniform vec3 gut : source_color = vec3(0.33, 0.012, 0.008);
uniform float gore = 1.0;

// INSTANCE_CUSTOM: x frame, y frame of the animation we come from, z how much of that is left, w parts gone (+64 = only this part)
// COLOR from the instance: g flash, b heat (1..2) or frost (0..1), a how hurt. From the mesh: r part.

varying float stump;
varying vec3 lp;
varying vec4 inst;
varying float tone;

mat4 pose(int b, float f) {
	int y = int(f);
	float k = fract(f);
	int x = b * 3;
	vec4 a = texelFetch(bones, ivec2(x, y), 0);
	vec4 c = texelFetch(bones, ivec2(x + 1, y), 0);
	vec4 d = texelFetch(bones, ivec2(x + 2, y), 0);
	if (k > 0.02) {
		a = mix(a, texelFetch(bones, ivec2(x, y + 1), 0), k);
		c = mix(c, texelFetch(bones, ivec2(x + 1, y + 1), 0), k);
		d = mix(d, texelFetch(bones, ivec2(x + 2, y + 1), 0), k);
	}
	return transpose(mat4(a, c, d, vec4(0.0, 0.0, 0.0, 1.0)));
}

mat4 blended(int b, vec4 anim) {
	mat4 m = pose(b, anim.x);
	if (anim.z > 0.01) {
		mat4 q = pose(b, anim.y);
		m = m * (1.0 - anim.z) + q * anim.z;
	}
	return m;
}

void vertex() {
	int part = int(COLOR.r * 8.0);
	int bits = int(INSTANCE_CUSTOM.w + 0.5);
	bool only = bits >= 64;
	int which = bits - 64;
	bool gone = only ? part != which : ((bits >> part) & 1) == 1;
	inst = COLOR;
	lp = VERTEX;
	tone = fract(float(INSTANCE_ID) * 0.618);
	stump = 0.0;
	if (gone) {
		vec4 pv = pivots[only ? which : part];
		mat4 m = blended(int(pv.w), INSTANCE_CUSTOM);
		VERTEX = (m * vec4(pv.xyz, 1.0)).xyz;
		stump = 1.0;
	} else {
		ivec4 b = ivec4(CUSTOM0 * 255.0 + 0.5);
		vec4 w = CUSTOM1;
		mat4 m = blended(b.x, INSTANCE_CUSTOM) * w.x;
		if (w.y > 0.004) m += blended(b.y, INSTANCE_CUSTOM) * w.y;
		if (w.z > 0.004) m += blended(b.z, INSTANCE_CUSTOM) * w.z;
		if (w.w > 0.004) m += blended(b.w, INSTANCE_CUSTOM) * w.w;
		VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
		NORMAL = normalize(mat3(m) * NORMAL);
		TANGENT = normalize(mat3(m) * TANGENT);
		BINORMAL = normalize(cross(NORMAL, TANGENT)) ;
	}
}

void fragment() {
	vec4 d = texture(t_diff, UV);
	vec3 arm = texture(t_arm, UV).rgb;
	vec3 c = d.rgb * mix(0.82, 1.14, tone);
	float n = texture(noise, lp.xy * 1.3 + tone).r;
	float r = arm.g;
	NORMAL_MAP = texture(t_nor, UV).rgb;
	// The worse they feel, the worse they look
	float bl = smoothstep(0.78 - inst.a * 0.5, 0.86 - inst.a * 0.5, n + 0.12) * gore;
	float cut = smoothstep(0.03, 0.10, stump + (n - 0.5) * 0.06);
	bl = max(bl, cut);
	c = mix(c, gut * (0.55 + n), bl);
	r = mix(r, 0.18, bl);
	if (!FRONT_FACING) {
		c = gut * (0.35 + n * 0.8);
		r = 0.25;
	}
	float heat = clamp(inst.b - 1.0, 0.0, 1.0);
	float frost = inst.b <= 1.0 ? inst.b : 0.0;
	c = mix(c, vec3(0.03, 0.022, 0.018), heat * 0.8);
	c = mix(c, vec3(0.62, 0.80, 0.92), frost * (0.5 + 0.5 * n));
	r = mix(r, 0.12, frost);
	ALBEDO = c;
	ROUGHNESS = r;
	METALLIC = arm.b * (1.0 - bl);
	AO = arm.r;
	SPECULAR = 0.4;
	float ember = smoothstep(0.55, 0.75, texture(noise, lp.xy * 2.1 + vec2(0.0, -TIME * 0.4)).g);
	EMISSION = vec3(1.0, 0.75, 0.55) * inst.g * 0.85 + vec3(1.0, 0.25, 0.04) * heat * (0.25 + ember * 2.2);
}
