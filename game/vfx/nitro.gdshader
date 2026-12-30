shader_type spatial;
// The flame out of the back: a string of soft glows along the exhaust, each turned to the camera, so it has body from
// every side, also from straight behind where the player always sits.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float burn = 0.0;                    // 0..1
uniform float reach = 2.6;                   // metres
uniform float seed = 0.0;
varying float along;
varying float flick;

void vertex() {
	float t = UV2.x;
	along = t;
	vec3 base = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 axis = normalize((MODEL_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	float time = TIME * 14.0 + seed;
	flick = texture(noise, vec2(t * 0.35 - TIME * 2.6 + seed, seed * 0.37)).r;
	vec3 wob = vec3(sin(time * 1.7 + t * 9.0), cos(time * 1.3 + t * 7.0), 0.0) * 0.07 * t;
	vec3 c = base + axis * reach * burn * (0.02 + t * 0.98) * (0.85 + 0.3 * flick);
	float size = mix(0.24, 0.46, smoothstep(0.0, 0.35, t)) * mix(1.0, 0.42, smoothstep(0.3, 1.0, t)) * (0.75 + 0.5 * flick) * (0.4 + 0.6 * burn);
	vec4 v = VIEW_MATRIX * vec4(c + wob, 1.0);
	v.xy += (UV - 0.5) * size * 2.0;
	VERTEX = v.xyz;
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float n = texture(noise, UV * 0.55 + vec2(along * 1.7 + seed, -TIME * 1.9)).g;
	float d = exp(-r * r * 4.2) * smoothstep(1.0, 0.75, r);
	d *= mix(1.0, smoothstep(0.25, 0.75, n + 0.25 * (1.0 - along)), 0.25 + 0.6 * along);
	vec3 cold = vec3(0.35, 0.62, 1.0) * 1.5;
	vec3 mid = vec3(1.0, 0.52, 0.16) * 1.1;
	vec3 tail = vec3(1.0, 0.22, 0.04) * 0.6;
	vec3 col = mix(mix(cold, mid, smoothstep(0.12, 0.45, along)), tail, smoothstep(0.5, 1.0, along));
	col += vec3(0.9, 0.95, 1.0) * 1.1 * pow(d, 3.0) * (1.0 - smoothstep(0.0, 0.5, along));
	ALBEDO = col * d * burn * mix(0.62, 0.8, along);
	ALPHA = 1.0;
}
