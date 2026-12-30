shader_type spatial;
// The line around things to pick up and around enemies that are machines.
render_mode cull_front, unshaded, fog_disabled, shadows_disabled, depth_draw_never;

uniform vec4 tint : source_color = vec4(1.0);
uniform float foe = 0.0;             // Takes the colour every enemy has.
uniform float wide = 1.0;
uniform float most = 0.2;            // Never fatter than this, however far away.
uniform float back = 0.1;            // A step back along the line of sight, so that only the outer edge gets a line.

global uniform float line_px;
global uniform vec4 line_foe : source_color;

void vertex() {
	vec3 v = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODELVIEW_MATRIX) * NORMAL);
	float w = -v.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y) * line_px * wide * VIEWPORT_SIZE.y / 1080.0;
	v += n * min(w, most);
	VERTEX = line_px < 0.05 ? vec3(0.0) : v + normalize(v) * back;
	MODELVIEW_MATRIX = mat4(1.0);
	NORMAL = n;
}

void fragment() {
	vec4 c = mix(tint, line_foe, foe);
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
