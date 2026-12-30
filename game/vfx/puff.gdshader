shader_type spatial;
// Smoke, dust and fire: animated pictures that know how they are lit from above and from the side, and how hot they are.
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D book : filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(8.0, 8.0);
uniform float frames = 64.0;
uniform bool loops = false;
uniform bool plain = false;                 // no picture yet: a soft round blob
uniform float heat_power = 5.0;
uniform float softness = 1.2;
uniform float fade_in = 0.04;
uniform float fade_out = 0.35;
uniform float opacity = 1.0;
uniform float near_fade = 2.5;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
global uniform vec4 fx_sun;                  // direction to the sun, strength
global uniform vec4 fx_sun_colour;
global uniform vec4 fx_sky_colour;

varying vec4 frame_uv;
varying float frame_mix;
varying float age;
varying float seed;
varying float mirror;
varying vec2 sun_side;

void vertex() {
	age = INSTANCE_CUSTOM.y;
	seed = INSTANCE_CUSTOM.w;
	float a = INSTANCE_CUSTOM.x;
	float s = length(MODEL_MATRIX[0].xyz);
	// Which way is the sun, seen from here?
	vec3 sv = (VIEW_MATRIX * vec4(fx_sun.xyz, 0.0)).xyz;
	mirror = sv.x < 0.0 ? -1.0 : 1.0;
	sun_side = vec2(abs(sv.x), max(sv.y, 0.0));
	mat4 mv = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s, INV_VIEW_MATRIX[2] * s, MODEL_MATRIX[3]);
	float roll = loops ? 0.0 : (a - 3.1416) * 0.16;
	vec2 v = mat2(vec2(cos(roll), sin(roll)), vec2(-sin(roll), cos(roll))) * VERTEX.xy;
	MODELVIEW_MATRIX = mv;
	VERTEX = vec3(v, 0.0);
	vec2 uv = UV;
	if (mirror < 0.0) {
		uv.x = 1.0 - uv.x;
	}
	float f = loops ? fract(age * 1.0 + seed) * frames : clamp(age, 0.0, 0.999) * (frames - 1.0);
	if (loops) {
		f = mod(TIME * 30.0 + seed * frames, frames);
	}
	float f0 = floor(f);
	float f1 = loops ? mod(f0 + 1.0, frames) : min(f0 + 1.0, frames - 1.0);
	frame_mix = f - f0;
	frame_uv.xy = (vec2(mod(f0, grid.x), floor(f0 / grid.x)) + uv) / grid;
	frame_uv.zw = (vec2(mod(f1, grid.x), floor(f1 / grid.x)) + uv) / grid;
}

vec3 burning(float h) {
	// Roughly what hot soot looks like, brighter than white so it blooms.
	return vec3(1.0, 0.32, 0.05) * smoothstep(0.02, 0.45, h) + vec3(0.6, 0.7, 0.22) * smoothstep(0.35, 0.85, h) + vec3(0.2, 0.5, 0.9) * smoothstep(0.75, 1.0, h);
}

void fragment() {
	vec4 t;
	if (plain) {
		float r = length(UV - 0.5) * 2.0;
		float d = smoothstep(1.0, 0.15, r);
		t = vec4(0.6, 0.0, 0.6, d * d);
	} else {
		t = mix(texture(book, frame_uv.xy), texture(book, frame_uv.zw), frame_mix);
	}
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 up = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float gap = VERTEX.z - up.z / up.w;
	float soft = clamp(gap / softness, 0.0, 1.0) * smoothstep(0.3, near_fade, -VERTEX.z);
	float lit = t.r * (0.35 + 0.65 * sun_side.y) + t.b * sun_side.x * 0.8;
	vec3 c = COLOR.rgb * (fx_sky_colour.rgb * (0.5 + 0.5 * t.r) + fx_sun_colour.rgb * lit * fx_sun.w);
	float hot = t.g;
	ALBEDO = c + burning(hot) * hot * heat_power;
	ALPHA = clamp(t.a * COLOR.a * soft * opacity * smoothstep(0.0, fade_in, age) * (1.0 - smoothstep(1.0 - fade_out, 1.0, age)), 0.0, 1.0);
}
