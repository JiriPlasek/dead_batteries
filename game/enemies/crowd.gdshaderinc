// Bones from a picture. Shared by the crowd and by the line around it.

uniform sampler2D bones : filter_nearest, repeat_disable;
uniform vec4 pivots[6];              // rest position of the joint, and its bone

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

mat4 skin(vec4 which, vec4 w, vec4 anim) {
	ivec4 b = ivec4(which * 255.0 + 0.5);
	mat4 m = blended(b.x, anim) * w.x;
	if (w.y > 0.004) m += blended(b.y, anim) * w.y;
	if (w.z > 0.004) m += blended(b.z, anim) * w.z;
	if (w.w > 0.004) m += blended(b.w, anim) * w.w;
	return m;
}
