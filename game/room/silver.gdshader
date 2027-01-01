shader_type spatial;
// Polished metal that is held up in the room. There is no sky in there it could show, so it brings a picture of the room
// along: what one sees from where the best driver of the evening stands (tools/dev/room_ball.gd).
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D t_diff : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D t_nor : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D t_arm : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D t_room : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform float level = 9.0;
uniform vec3 tint : source_color = vec3(1.0);   // When the light in the room is not the one in that picture.
uniform float shade = 0.25;                     // How much the corners keep out of the light of the lamps, most of which cast no shadow.

void fragment() {
	vec3 c = texture(t_diff, UV).rgb;
	vec3 arm = texture(t_arm, UV).rgb;
	vec2 b = texture(t_nor, UV).rg;
	ALBEDO = c;
	NORMAL_MAP = vec3(b, 1.0);
	NORMAL_MAP_DEPTH = 0.6;
	METALLIC = arm.b;
	ROUGHNESS = clamp(arm.g, 0.22, 1.0);
	AO = arm.r;
	AO_LIGHT_AFFECT = shade;
	b = (b * 2.0 - 1.0) * 0.6;
	vec3 n = normalize(TANGENT * b.x + BINORMAL * b.y + NORMAL * sqrt(max(0.0, 1.0 - dot(b, b))));
	vec3 r = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, n);
	vec2 at = vec2(atan(r.x, -r.z) / TAU + 0.5, acos(clamp(r.y, -1.0, 1.0)) / PI);
	// From far away one point of the picture shows half the room, and glitters with every step unless it gets a blurred one.
	float turn = log2(max(length(fwidth(r)) * 120.0, 1.0));
	vec3 e = textureLod(t_room, at, max(arm.g * 7.0, turn)).rgb;
	e *= e;
	e *= e * 4.0 * level * tint;
	e /= 1.0 + 0.30 * max(e.r, max(e.g, e.b));      // The lamps are in there as well.
	float rim = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 5.0) * (1.0 - arm.g);
	SPECULAR = 0.3;
	EMISSION = e * mix(c * arm.b, vec3(1.0), rim * 0.8 + 0.03 * (1.0 - arm.b)) * arm.r;
}
