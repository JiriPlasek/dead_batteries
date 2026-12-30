shader_type spatial;
// Muzzle flashes and glints: one frame of a picture, additive.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D book : filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(4.0, 4.0);
uniform float power = 7.0;
uniform bool plain = false;
global uniform float fx_flashes;
varying float age;
varying vec2 fuv;

void vertex() {
	age = INSTANCE_CUSTOM.y;
	float n = floor(fract(INSTANCE_CUSTOM.w * 13.7) * grid.x * grid.y * 0.5) + grid.x * grid.y * 0.5;
	float a = INSTANCE_CUSTOM.x;
	float s = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s, INV_VIEW_MATRIX[2] * s, MODEL_MATRIX[3]);
	VERTEX.xy = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy;
	fuv = (vec2(mod(n, grid.x), floor(n / grid.x)) + UV) / grid;
}

void fragment() {
	float h;
	if (plain) {
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		float w = atan(p.y, p.x);
		h = smoothstep(1.0, 0.0, r * (1.0 + 0.5 * abs(sin(w * 3.0 + 1.0)))) ;
		h *= h;
	} else {
		vec4 t = texture(book, fuv);
		h = t.g * t.a;
	}
	ALBEDO = (COLOR.rgb * h + vec3(1.0, 0.9, 0.75) * h * h * h) * power * (1.0 - age) * mix(0.25, 1.0, fx_flashes) * COLOR.a;
	ALPHA = 1.0;
}
