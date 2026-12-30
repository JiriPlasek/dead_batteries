shader_type spatial;
// Tails of things that fly. Each piece runs from a to b and turns its flat side to the camera.
// The instance's matrix is only a parcel: origin = a, x = b, y = direction at a, z = direction at b.
// CUSTOM: width at a and b, strength at a and b. COLOR.a: 0 burns, 1 is smoke or goo.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

varying float k;
varying flat vec4 look;

void vertex() {
	vec3 a = MODEL_MATRIX[3].xyz;
	vec3 b = MODEL_MATRIX[0].xyz;
	float u = UV.x;
	vec3 p = mix(a, b, u);
	vec3 t = normalize(mix(MODEL_MATRIX[1].xyz, MODEL_MATRIX[2].xyz, u) + vec3(0.0, 1e-5, 0.0));
	vec3 to = p - CAMERA_POSITION_WORLD;
	float far = max(length(to), 0.05);
	vec3 side = cross(t, to / far);
	float n = length(side);
	side = n > 0.001 ? side / n : vec3(1.0, 0.0, 0.0);
	float px = far * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * 1080.0);
	float w = max(mix(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, u), px * 1.6);
	p += side * (UV.y - 0.5) * 2.0 * w;
	k = mix(INSTANCE_CUSTOM.z, INSTANCE_CUSTOM.w, u) * smoothstep(0.6, 2.5, far);
	look = COLOR;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float y = min(1.0, abs(UV.y * 2.0 - 1.0));
	float s = clamp(k, 0.0, 1.5);
	if (look.a > 0.5) {
		float a = smoothstep(1.0, 0.35, y) * min(s, 1.0);
		ALBEDO = look.rgb * (1.1 - 0.45 * y) * a;
		ALPHA = a;
	} else {
		float halo = exp(-y * y * 4.5) * (1.0 - y);
		float core = exp(-y * y * 42.0);
		vec3 hot = mix(look.rgb, vec3(1.0, 0.95, 0.82), 0.5);
		ALBEDO = look.rgb * halo * 1.5 * s + hot * core * 2.8 * s * s;
		// Covers what is behind it a little: a purely added light would vanish on sunlit sand.
		ALPHA = clamp(halo * 0.75 + core * 0.7, 0.0, 1.0) * min(s, 1.0);
	}
}
