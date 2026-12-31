shader_type spatial;
// Light that takes hold of things. Rings climb up in it, and it ends softly where it meets the ground.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 col : source_color = vec3(0.35, 1.0, 0.25);
uniform float power = 1.0;
uniform float tall = 8.0;
uniform float top_r = 0.5;
uniform float low_r = 3.0;
uniform float rings = 0.42;             // How many to a metre.
uniform float climb = 1.1;              // How many go by in a second.
varying float k;
varying vec3 nor;
varying float size;                     // Of the world it stands in: a good deal smaller on the table.

void vertex() {
	// UV.y runs from 0 at the lamp to 1 at the ground.
	k = UV.y;
	size = length(MODEL_MATRIX[0].xyz);
	float a = UV.x * TAU;
	float r = mix(top_r, low_r, k);
	vec3 d = vec3(cos(a), 0.0, sin(a));
	VERTEX = vec3(0.0, -tall * k, 0.0) + d * r;
	nor = normalize(d + vec3(0.0, (low_r - top_r) / tall, 0.0));
	NORMAL = nor;
}

void fragment() {
	// Nothing at the very edge, thickest just inside it, thin in the middle: whoever hangs in there has to be seen.
	float toward = dot(normalize(NORMAL), VIEW);
	float face = abs(toward);
	float body = smoothstep(0.0, 0.34, face) * mix(1.0, 0.30, smoothstep(0.30, 0.92, face));
	float y = k * tall;
	float n = texture(noise, vec2(UV.x * 3.0 + TIME * 0.06, y * 0.07 + TIME * 0.35)).r;
	float n2 = texture(noise, vec2(UV.x * 7.0 - TIME * 0.11, y * 0.19 + TIME * 0.8)).g;
	float p = fract(y * rings + TIME * climb);
	float ring = smoothstep(0.0, 0.10, p) * smoothstep(0.42, 0.12, p);
	float g = body * (0.20 + 0.55 * n * n2 * 2.0 + 0.62 * ring);
	g *= mix(1.5, 0.62, k) * smoothstep(1.0, 0.93, k);
	// Most of the light is behind them for the same reason.
	g *= toward > 0.0 ? 0.34 : 0.92;
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 wp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float soft = clamp((VERTEX.z - wp.z / wp.w) / size * 0.9, 0.0, 1.0);
	float close = smoothstep(0.4, 3.0, -VERTEX.z / size);
	ALBEDO = col * g * power * soft * close * 0.75;
	ALPHA = 1.0;
}
