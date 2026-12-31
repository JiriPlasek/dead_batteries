shader_type spatial;
// A spider's web on a car, and what trails behind it. The picture says how much of the web has to be left for each thread
// to hold, so it goes thread by thread, from the border inwards, and the strong ones are the last.
// UV2.x: how far from the border, 0 to 1. UV2.y: how loose it lies.
// COLOR.a above 0.5: it hangs behind the car; COLOR.r which of the ropes, COLOR.g which of their knots.
render_mode cull_disabled, depth_draw_never, shadows_disabled, diffuse_lambert_wrap;

const int ROPES = 6;
const int KNOTS = 7;

uniform sampler2D silk : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 piece;            // Every web is cut from another place of the picture...
uniform float left = 1.0;      // ...and this much of it is left.
uniform float burst = 0.0;     // It has been torn off, 0 to 1.
uniform vec3 knots[42];        // Where the ropes are, in the space of the car.

varying float outer;

vec3 on_rope(int r, float n) {
	int i = clamp(int(n), 0, KNOTS - 2);
	float t = n - float(i);
	vec3 a = knots[r * KNOTS + max(i - 1, 0)];
	vec3 b = knots[r * KNOTS + i];
	vec3 c = knots[r * KNOTS + i + 1];
	vec3 d = knots[r * KNOTS + min(i + 2, KNOTS - 1)];
	return 0.5 * (2.0 * b + (c - a) * t + (2.0 * a - 5.0 * b + 4.0 * c - d) * t * t + (3.0 * b - a - 3.0 * c + d) * t * t * t);
}

vec3 rag(float r, float n) {
	int i = clamp(int(r), 0, ROPES - 2);
	return mix(on_rope(i, n), on_rope(i + 1, n), r - float(i));
}

void vertex() {
	outer = 0.0;
	if (COLOR.a > 0.5) {
		float r = COLOR.r * float(ROPES - 1);
		float n = COLOR.g * float(KNOTS - 1);
		vec3 p = rag(r, n);
		vec3 along = rag(r, min(n + 0.3, float(KNOTS - 1))) - rag(r, max(n - 0.3, 0.0));
		vec3 across = rag(min(r + 0.3, float(ROPES - 1)), n) - rag(max(r - 0.3, 0.0), n);
		NORMAL = normalize(cross(along, across) + vec3(0.0, 1e-5, 0.0));
		VERTEX = p;
		outer = COLOR.g;
	}
	float shake = sin(TIME * 23.0 + VERTEX.z * 4.0 + VERTEX.x * 3.0) * 0.6 + sin(TIME * 37.0 - VERTEX.x * 6.0 + VERTEX.y * 4.0) * 0.4;
	VERTEX += NORMAL * (UV2.y * (0.5 + 0.5 * shake) * 0.1 + burst * (0.5 + 0.35 * shake));
}

void fragment() {
	vec3 s = texture(silk, UV + piece).rgb;
	float rim = smoothstep(0.0, 1.0, UV2.x);
	float holds = left * 1.06 * (1.0 - burst) - (1.0 - rim) * 0.55 - outer * 0.75;
	float thread = s.r * smoothstep(s.g - 0.02, s.g + 0.06, holds);
	float veil = s.b * 0.17 * clamp(holds, 0.0, 1.0);
	ALBEDO = vec3(0.56, 0.545, 0.51);
	ROUGHNESS = 0.6;
	SPECULAR = 0.2;
	BACKLIGHT = vec3(0.12);
	EMISSION = vec3(0.80, 0.78, 0.73) * 0.05;
	ALPHA = (1.0 - (1.0 - thread * 0.85) * (1.0 - veil)) * smoothstep(0.0, 0.12, UV2.x);
}
