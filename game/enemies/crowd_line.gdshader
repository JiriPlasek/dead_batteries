shader_type spatial;
// The line around everybody who still wants to hurt you: the same body again, a little fatter, seen from the inside.
// Drawn after the solid things, so it costs no shadow and only its edge is ever visible.
render_mode cull_front, unshaded, fog_disabled, shadows_disabled, depth_draw_never;

#include "res://enemies/crowd.gdshaderinc"

global uniform float line_px;
uniform int thin = 0;                   // One bit for every bone that is a leg or a feeler of something with many of them.
global uniform vec4 line_foe : source_color;

varying flat vec4 ink;

void vertex() {
	int part = int(COLOR.r * 8.0);
	int bits = int(INSTANCE_CUSTOM.w + 0.5);
	// a: how hurt, +2 for the special ones, +4 for the dead and for loose parts, who get none.
	// Whiskers and tufts (the upper half of a part's number) get none either: it would be all one sees of them.
	if (COLOR.a > 3.5 || bits >= 64 || ((bits >> part) & 1) == 1 || line_px < 0.05 || fract(COLOR.r * 8.0) > 0.75) {
		VERTEX = vec3(0.0);
	} else {
		mat4 m = skin(CUSTOM0, CUSTOM1, INSTANCE_CUSTOM);
		vec3 v = (MODELVIEW_MATRIX * m * vec4(VERTEX, 1.0)).xyz;
		vec3 n = normalize(mat3(MODELVIEW_MATRIX) * mat3(m) * NORMAL);
		bool special = COLOR.a > 1.5;
		float far = -v.z;
		// So many pixels wide at any distance, up to the point where the line would be fatter than an arm.
		float w = far * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * line_px * VIEWPORT_SIZE.y / 1080.0;
		w = min(w, 0.2) * (special ? 1.5 : 1.0);
		// Far away, a line around each of six legs would be all one sees. There only the body keeps it.
		if (((thin >> int(CUSTOM0.x * 255.0 + 0.5)) & 1) == 1) {
			w *= 1.0 - 0.9 * smoothstep(13.0, 26.0, far);
		}
		v += n * w;
		// A step back along the line of sight: hair, collars and fingers must not get a line of their own, only the whole body.
		VERTEX = v + normalize(v) * 0.28;
		MODELVIEW_MATRIX = mat4(1.0);
		NORMAL = n;
		ink = special ? vec4(1.0, 0.62, 0.08, 1.0) : line_foe;
		ink.rgb = mix(ink.rgb, vec3(1.7, 1.4, 1.1), COLOR.g * 0.8);
		ink.a *= 1.0 - smoothstep(130.0, 190.0, far);
	}
}

void fragment() {
	ALBEDO = ink.rgb;
	ALPHA = ink.a;
}
