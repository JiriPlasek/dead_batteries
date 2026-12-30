shader_type canvas_item;
render_mode blend_add;
// Light coming out from behind something worth having.
uniform vec4 col : source_color = vec4(1.0, 0.6, 0.1, 1.0);
uniform float power = 1.0;
uniform float t = 0.0;
float h(float x) { return fract(sin(x * 91.7) * 47453.5); }
float rays(float a, float n, float s) {
	float x = a * n + s;
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(h(mod(i, n)), h(mod(i + 1.0, n)), f);
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) / 6.2831853 + 0.5;
	float k = rays(fract(a + t * 0.021), 26.0, 0.0) * 0.6 + rays(fract(a - t * 0.034), 17.0, 3.0) * 0.55;
	k = pow(k, 2.1) * 2.6;
	float fall = smoothstep(1.0, 0.0, r);
	float core = exp(-r * r * 7.0) * 1.0;
	COLOR = vec4(col.rgb, 1.0) * (k * fall * fall + core) * power;
}
