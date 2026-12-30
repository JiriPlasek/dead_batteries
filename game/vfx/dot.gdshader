shader_type spatial;
// The burning end of something that flies. Faces the camera, never smaller than a few pixels.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

varying flat vec4 look;
varying flat float near;

void vertex() {
	vec3 c = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - c;
	float far = max(length(to), 0.05);
	float px = far * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * 1080.0);
	float size = max(MODEL_MATRIX[0].x, px * 5.0);
	near = smoothstep(0.8, 3.0, far);
	look = COLOR;
	VERTEX = (VIEW_MATRIX * vec4(c + to / far * min(0.15, far * 0.1), 1.0)).xyz + vec3(VERTEX.xy * 2.0 * size, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = min(1.0, length(p));
	float halo = pow(1.0 - d, 2.4);
	float core = exp(-d * d * 60.0);
	float ray = (exp(-abs(p.x) * 26.0) * exp(-abs(p.y) * 3.2) + exp(-abs(p.y) * 26.0) * exp(-abs(p.x) * 3.2)) * (1.0 - d);
	float k = look.a * near;
	ALBEDO = (look.rgb * (halo * 1.5 + ray * 0.8) + mix(look.rgb, vec3(1.0, 0.96, 0.85), 0.62) * core * 4.0) * k;
	ALPHA = clamp(halo * 0.75 + core, 0.0, 1.0) * k;
}
