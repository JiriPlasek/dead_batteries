shader_type spatial;
// The floor of the shop where the rat comes up through it: plates that break out of the lino along cracks from the middle, each on the
// edge it still hangs on; what has come off altogether; the cracks that run on into the floor; and the hole. How far it all stands open
// is worked out here, so that one and the same mesh is the floor that heaves, the floor that breaks and what is left of it.
render_mode diffuse_burley, specular_schlick_ggx;

// CUSTOM0: plates: x, y a corner on the edge it hangs on, z, w the way from there to the middle. The rest: x, y, z where it grows from.
// CUSTOM1: x how far a plate falls open, y how much it bends, per metre, z chance, w what it is, see below.
// UV: where it was as long as the floor was whole. COLOR.r: 1 what people walk on, 0 what it was glued to, 0.5 where it broke.
// COLOR.g, where it broke: 1 at the print, 0 at the felt.
const int PLATE = 0;
const int TIP = 1;			// The points in the middle. They are gone as soon as it is open.
const int LOOSE = 2;
const int HOLE = 3;
const int CRACK = 4;

uniform vec2 half_size = vec2(2.1, 3.1);		// of the hole
uniform float lino_on = 0.0;		// 1: the floor of this map is lino, and these are its pictures
uniform sampler2D lino_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lino_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D m_splat : filter_linear, repeat_disable;		// sand, where the lino is gone, how dark, dirt
uniform sampler2D m_marks : filter_linear_mipmap_anisotropic, repeat_disable;		// stains, how dull, burnt, how worn
uniform sampler2D m_masks : filter_linear, repeat_disable;		// sky, -, here the stains are blood, slow changes
uniform vec3 seams = vec3(-1000.0, 1000.0, 1000.0);		// x. Beyond each of them lies another sheet of it
uniform sampler2D rug_d : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 rug = vec4(0.0);		// where it lies, half as long, half as wide
uniform float map_half = 224.0;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;

global uniform vec4 dust_colour : source_color;

instance uniform float open = 0.0;		// 0 shut, 1 open, 2 flat on its back. Below 0: pushed in.
instance uniform float fade = 0.0;		// how much of it is not there, yet or any more
instance uniform vec4 place = vec4(0.0, 0.0, 1.0, 0.0);		// x and z on the map, and which way round
instance uniform float full = 0.0;		// 1: what was below has fallen in

varying vec2 at;
varying vec3 lp;
varying vec3 face_;
varying vec3 east;		// along the plate, whichever way it stands
varying vec3 south;
varying flat vec3 eye;
varying flat int what;

void vertex() {
	what = int(CUSTOM1.w + 0.5);
	at = place.xy + UV.x * vec2(place.z, -place.w) + UV.y * vec2(place.w, place.z);
	vec2 turn = normalize(place.zw);
	vec2 e = turn;
	vec2 so = vec2(-turn.y, turn.x);
	east = vec3(e.x, 0.0, e.y);
	south = vec3(so.x, 0.0, so.y);
	if (what <= TIP) {
		vec2 way = CUSTOM0.zw;
		vec2 d = VERTEX.xz - CUSTOM0.xy;
		float s = dot(d, way);
		vec2 beside = d - way * s;
		// While something pushes from below they do not all give way at the same time.
		float shake = sin(TIME * (31.0 + 9.0 * CUSTOM1.z) + CUSTOM1.z * 40.0) * 0.012 * smoothstep(0.03, 0.12, open) * (1.0 - smoothstep(0.16, 0.3, open));
		float free = smoothstep(0.15, 0.6, abs(open));
		float k = min(open, 1.0) * mix(mix(0.75, 1.25, CUSTOM1.z), 1.0, free) + shake;
		float a0 = max(mix(mix(1.9, CUSTOM1.x, free) * k, 2.93, clamp(open - 1.0, 0.0, 1.0)), -1.4);
		float bend = CUSTOM1.y * k * smoothstep(3.0, 2.0, a0);
		float a = a0 + bend * s;
		bool stiff = abs(bend) < 0.002;
		float out_ = stiff ? s * cos(a0) : (sin(a) - sin(a0)) / bend;
		float up = stiff ? s * sin(a0) : (cos(a0) - cos(a)) / bend;
		vec3 along = vec3(way.x * cos(a), sin(a), way.y * cos(a));
		vec3 face = vec3(-way.x * sin(a), cos(a), -way.y * sin(a));
		float into = dot(NORMAL.xz, way);
		vec2 rest = NORMAL.xz - way * into;
		VERTEX = vec3(CUSTOM0.x + beside.x + way.x * out_, up + 0.05, CUSTOM0.y + beside.y + way.y * out_) + face * VERTEX.y;
		NORMAL = normalize(along * into + face * NORMAL.y + vec3(rest.x, 0.0, rest.y));
		vec2 e2 = e - way * dot(e, way);
		vec2 s2 = so - way * dot(so, way);
		east = along * dot(e, way) + vec3(e2.x, 0.0, e2.y);
		south = along * dot(so, way) + vec3(s2.x, 0.0, s2.y);
		if (what == TIP && abs(open) > 0.3) {
			VERTEX = vec3(0.0);
		}
	} else if (what == LOOSE) {
		VERTEX = mix(CUSTOM0.xyz, VERTEX, smoothstep(0.3, 0.8, abs(open)));
	} else if (what == CRACK) {
		// They run ahead while it still holds.
		VERTEX = mix(CUSTOM0.xyz, VERTEX, smoothstep(0.02 + 0.05 * CUSTOM1.z, 0.10 + 0.08 * CUSTOM1.z, abs(open)));
	}
	lp = VERTEX;
	face_ = NORMAL;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

// Broken screed, as far as one sees it between the lumps that lie on it. to: how far it is to the middle of this piece.
void stones(vec2 p, out vec2 to, out float tone, out float gap) {
	vec2 cell = floor(p);
	float first = 9.0;
	float next = 9.0;
	for (int i = 0; i < 9; i++) {
		vec2 g = cell + vec2(float(i % 3 - 1), float(i / 3 - 1));
		vec3 h = fract(sin(vec3(dot(g, vec2(127.1, 311.7)), dot(g, vec2(269.5, 183.3)), dot(g, vec2(419.2, 371.9)))) * 43758.5453);
		vec2 way = g + h.xy - p;
		float d = length(way);
		if (d < first) {
			next = first;
			first = d;
			to = way;
			tone = h.z;
		} else if (d < next) {
			next = d;
		}
	}
	gap = smoothstep(0.02, 0.24, next - first);
}

void fragment() {
	vec3 fine = texture(noise, at * 0.31).rgb;
	vec3 grain = texture(noise, at * 1.7).rgb;
	if (fade > 0.0 && texture(noise, at * 0.9).g * 0.8 + 0.1 < fade) {
		discard;
	}
	vec2 muv = (at + map_half + 0.5) / (2.0 * map_half + 1.0);
	vec4 sp = texture(m_splat, muv) * lino_on;
	vec2 r = at - rug.xy;
	bool wool = lino_on > 0.5 && abs(r.x) < rug.z && abs(r.y) < rug.w;
	SPECULAR = 0.4;
	if (what == HOLE) {
		// One looks at the wall on the other side, as deep down as one looks past the edge. Below that there is nothing.
		vec3 dir = normalize(lp - eye);
		vec2 q = lp.xz / half_size;
		vec2 v = dir.xz / half_size;
		float a = max(dot(v, v), 0.0001);
		float b = dot(q, v);
		float t = (-b + sqrt(max(b * b - a * (dot(q, q) - 1.0), 0.0))) / a;
		float deep = max(-dir.y * t, 0.0);
		vec2 hit = lp.xz + dir.xz * t;
		vec3 rough = texture(noise, vec2(atan(hit.x, hit.y) * 0.7, deep * 0.35)).rgb;
		vec3 c = mix(vec3(0.17, 0.155, 0.135), vec3(0.075, 0.066, 0.056), rough.r) * (0.6 + 0.8 * rough.b);
		c = mix(vec3(0.070, 0.046, 0.026), c, smoothstep(0.14, 0.20, deep + (rough.g - 0.5) * 0.08));
		ALBEDO = c * (1.0 - smoothstep(0.25, 1.7, deep + (rough.r - 0.5) * 0.5));
		vec3 n = normalize(vec3(-hit.x / half_size.x, 0.25, -hit.y / half_size.y));
		NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
		ROUGHNESS = 0.95;
		SPECULAR = 0.1 * (1.0 - smoothstep(0.0, 0.6, deep));
		AO = 1.0 - smoothstep(0.0, 1.2, deep) * 0.9;
		float low = 2.2 * (1.0 - full) + 0.07;
		if (deep > low) {
			vec2 g = lp.xz + dir.xz * low / max(-dir.y, 0.05);
			vec2 to;
			vec2 to2;
			float tone;
			float tone2;
			float gap;
			float gap2;
			stones(g * 2.3, to, tone, gap);
			stones(g * 6.1 + 3.7, to2, tone2, gap2);
			vec3 dust = texture(noise, g * 0.55).rgb;
			ALBEDO = mix(vec3(0.115, 0.098, 0.078), vec3(0.25, 0.225, 0.185), tone * 0.6 + tone2 * 0.4) * (0.65 + 0.6 * dust.g);
			ALBEDO *= mix(0.16, 1.0, gap) * mix(0.45, 1.0, gap2) * (1.0 - smoothstep(0.2, 1.9, low));
			n = normalize(vec3(-to.x * 0.8 - to2.x * 0.6 + tone - 0.5, 1.0, -to.y * 0.8 - to2.y * 0.6 + fract(tone * 7.0) - 0.5));
			NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
			AO = (1.0 - 0.75 * smoothstep(0.7, 1.0, length(g / half_size))) * (0.3 + 0.7 * gap);
			SPECULAR = 0.2;
		}
		AO_LIGHT_AFFECT = 0.8;
	} else if (what == CRACK) {
		ALBEDO = vec3(0.008, 0.007, 0.006);
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
	} else {
		if (sp.g > 0.5 && !wool) {
			discard;			// There has not been any lino in this place for years.
		}
		// The print as the floor has it, see lino.gdshaderinc and floor.gdshader: as long as it only heaves nobody may see a border.
		vec4 mr = mix(vec4(0.0, 0.5, 0.0, 0.35), texture(m_marks, muv), lino_on);
		vec4 mk = mix(vec4(1.0, 0.0, 0.0, 0.5), texture(m_masks, muv), lino_on);
		vec3 slow = texture(noise, at * 0.043).rgb;
		vec2 lay = at + vec2(3.7, 6.1) * dot(step(seams, vec3(at.x)), vec3(1.0));
		vec4 d = mix(vec4(0.30, 0.235, 0.155, 0.0), texture(lino_d, lay / 19.2), lino_on);
		vec4 n = mix(vec4(0.5), texture(lino_n, lay / 19.2), lino_on);
		float dirt = clamp(mix(0.35, sp.a, lino_on) + (slow.g - 0.5) * 0.35, 0.0, 1.0);
		float worn = clamp((mr.a - 0.14) * 1.16, 0.0, 1.0);
		float faded = smoothstep(0.0, 0.42, worn - n.a * 0.42) * smoothstep(0.0, 0.08, worn);
		float off = smoothstep(-0.1, 0.1, worn - 0.10 - n.a * 0.80) * smoothstep(0.0, 0.10, worn);
		vec3 print = mix(d.rgb, mix(vec3(dot(d.rgb, vec3(0.3, 0.59, 0.11))), vec3(0.30, 0.235, 0.155), 0.55), faded * 0.62);
		print = mix(print, vec3(0.150, 0.100, 0.057) * (0.70 + 0.75 * n.b), off * 0.86);
		float film = clamp(dirt * 0.95 + (n.b - 0.48) * 0.9 * dirt, 0.0, 1.0);
		print *= mix(vec3(1.0), vec3(0.40, 0.315, 0.215), film);
		print = mix(print, vec3(0.017, 0.013, 0.010), d.a * mix(0.62, 0.92, dirt));
		print = mix(print, dust_colour.rgb * 0.62, clamp((mr.g - 0.52) * 2.3, 0.0, 1.0) * (0.36 + 0.35 * n.b));
		float dull = clamp(n.b + (mr.g - 0.5) * 0.85 + off * 0.10 + film * 0.10, 0.16, 1.0);
		vec3 old = mix(print * vec3(0.46, 0.33, 0.20), vec3(0.052, 0.0105, 0.0065) * (0.75 + 0.6 * fine.g), smoothstep(0.3, 0.7, mk.b));
		print = mix(print, old, smoothstep(0.10, 0.62, mr.r + (fine.r - 0.5) * 0.22 * step(0.03, mr.r)) * 0.86);
		float burnt = clamp(mr.b + (fine.r - 0.5) * 0.30 * step(0.03, mr.b), 0.0, 1.0);
		print = mix(print, print * vec3(0.52, 0.31, 0.15), smoothstep(0.10, 0.35, burnt));
		print = mix(print, vec3(0.016, 0.013, 0.012), smoothstep(0.38, 0.72, burnt) * 0.93);
		vec2 lean = (n.rg * 2.0 - 1.0) * mix(1.0, 0.45, off) * lino_on;
		if (wool) {
			print = texture(rug_d, r / (rug.zw * 2.0) + 0.5).rgb * mix(0.45, 1.0, grain.r);
			dull = 0.96;
			lean = vec2(0.0);
		}
		print = mix(print, vec3(0.36, 0.25, 0.14) * (0.7 + 0.6 * grain.r), smoothstep(0.35, 0.75, sp.r));		// Arizona lies on it.
		print *= mix(0.80, 1.18, mk.a);
		if (COLOR.r > 0.75) {
			NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(face_) + east * lean.x + south * lean.y, 0.0)).xyz);
			AO = mix(0.30, 1.0, mk.r) * (1.0 - sp.b * 0.62);
			AO_LIGHT_AFFECT = 0.12;
			SPECULAR = 0.5;
		}
		// Tarred felt, and here and there some of what it was glued to.
		vec3 under = mix(vec3(0.052, 0.036, 0.024), vec3(0.115, 0.082, 0.052), clamp(fine.r * 0.8 + (grain.r - 0.5) * 0.7, 0.0, 1.0));
		under = mix(under, vec3(0.21, 0.195, 0.17) * (0.7 + 0.5 * grain.g), smoothstep(0.56, 0.70, fine.b + (grain.b - 0.5) * 0.25) * 0.8);
		// Cork and sawdust in boiled linseed oil. It breaks like a biscuit, with the felt below it.
		float layer = COLOR.g;
		vec3 cut = texture(noise, at * 1.9 + vec2(0.32, -0.32) * layer).rgb;
		vec3 corn = texture(noise, at * 5.3 + vec2(0.9, -0.9) * layer).rgb;
		vec3 broken = mix(vec3(0.052, 0.036, 0.022), vec3(0.150, 0.104, 0.062), clamp(cut.g * 0.7 + (corn.r - 0.5) * 1.1 + 0.15, 0.0, 1.0));
		broken = mix(under * 0.8, broken, smoothstep(0.12, 0.30, layer + (cut.r - 0.5) * 0.25));
		broken = mix(broken, print, smoothstep(0.88, 0.97, layer + (corn.g - 0.5) * 0.12) * 0.8);
		ALBEDO = COLOR.r > 0.75 ? print : (COLOR.r < 0.25 ? under : broken);
		ROUGHNESS = COLOR.r > 0.75 ? dull : 0.9;
	}
}
