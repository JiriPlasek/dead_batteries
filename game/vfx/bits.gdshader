shader_type particles;
// One motion program for everything small that flies: sparks, puffs, blood, scrap. Bursts are sent in from code with
// their own position, speed and colour. CUSTOM coming in: x size, y how long it lives (0..1 of the pool's lifetime),
// z spin, w seed. Going out: x angle, y age 0..1, z size, w seed.

uniform float gravity = 22.0;
uniform float drag = 0.6;
uniform float bounce = 0.35;
uniform float slide = 0.6;
uniform float grow = 0.0;            // how much bigger at the end
uniform float rise = 0.0;
uniform float stretch = 0.0;         // length per metre per second, for streaks
uniform bool ground = true;
uniform bool tumble = false;
uniform bool stop_on_ground = false;
uniform sampler2D heights : filter_linear, repeat_disable;

float floor_at(vec2 p) {
	return texture(heights, (p + 224.5) / 449.0).r;
}

mat3 spin_about(vec3 a, float r) {
	float c = cos(r);
	float s = sin(r);
	float t = 1.0 - c;
	return mat3(
		vec3(t * a.x * a.x + c, t * a.x * a.y + s * a.z, t * a.x * a.z - s * a.y),
		vec3(t * a.x * a.y - s * a.z, t * a.y * a.y + c, t * a.y * a.z + s * a.x),
		vec3(t * a.x * a.z + s * a.y, t * a.y * a.z - s * a.x, t * a.z * a.z + c));
}

void start() {
	USERDATA1 = CUSTOM;                                  // size, life, spin, seed
	USERDATA2 = vec4(0.0);
	CUSTOM = vec4(fract(CUSTOM.w * 7.13) * 6.2832, 0.0, CUSTOM.x, CUSTOM.w);
}

void process() {
	float size = USERDATA1.x;
	float life = max(USERDATA1.y, 0.01);
	USERDATA2.x += DELTA / LIFETIME;
	float age = USERDATA2.x / life;
	if (age >= 1.0) {
		ACTIVE = false;
		TRANSFORM[0] = vec4(0.0);
		TRANSFORM[1] = vec4(0.0);
		TRANSFORM[2] = vec4(0.0);
	} else {
		VELOCITY.y += (rise - gravity) * DELTA;
		VELOCITY *= exp(-drag * DELTA);
		vec3 p = TRANSFORM[3].xyz;
		bool resting = USERDATA2.y > 0.5;
		if (ground) {
			float h = floor_at(p.xz) + size * 0.25;
			if (p.y < h && VELOCITY.y < 0.0 && h - p.y < 3.0) {
				if (stop_on_ground) {
					ACTIVE = false;
				}
				p.y = h;
				VELOCITY.y = -VELOCITY.y * bounce;
				VELOCITY.xz *= slide;
				if (length(VELOCITY) < 1.2) {
					VELOCITY = vec3(0.0);
					USERDATA2.y = 1.0;
				}
			}
			if (resting) {
				VELOCITY = vec3(0.0);
			}
		}
		float s = size * (1.0 + grow * (1.0 - pow(1.0 - age, 2.2)));
		if (!resting) {
			CUSTOM.x += USERDATA1.z * DELTA;
		}
		if (tumble) {
			vec3 ax = normalize(vec3(sin(USERDATA1.w * 91.0), cos(USERDATA1.w * 57.0), sin(USERDATA1.w * 33.0 + 1.0)));
			mat3 m = spin_about(ax, CUSTOM.x) * (s * (1.0 - smoothstep(0.85, 1.0, age)));
			TRANSFORM = mat4(vec4(m[0], 0.0), vec4(m[1], 0.0), vec4(m[2], 0.0), vec4(p, 1.0));
		} else {
			float l = max(s, stretch * length(VELOCITY));
			TRANSFORM = mat4(vec4(s, 0.0, 0.0, 0.0), vec4(0.0, stretch > 0.0 ? l : s, 0.0, 0.0), vec4(0.0, 0.0, s, 0.0), vec4(p, 1.0));
		}
		CUSTOM.y = age;
		CUSTOM.z = s;
	}
}
