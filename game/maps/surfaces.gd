class_name Surfaces
## Turns a material name inside a model ("brick_red", "sign_eat") into the game's own material, once, and shares it.

const TEX: Array[String] = ["res://assets/textures/%s/%s_%s.jpg", "res://assets/room/textures/%s/%s_%s.jpg"]
## Models that brought their own pictures along.
const OWN: Array[String] = ["res://assets/room/props/%s_%s.jpg", "res://assets/structures/floor/%s_%s.jpg"]
const SIGNS: Array[String] = ["res://assets/structures/signs/%s.png", "res://assets/room/signs/%s.png"]

const ROOM_LIGHT := """uniform sampler2D t_light : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform sampler2D t_glow : filter_linear_mipmap, repeat_disable, hint_default_black;
global uniform vec4 room_light_1;
global uniform vec4 room_light_2;
global uniform vec4 room_light_3;

vec3 thrown(vec2 at) {
	vec3 t = texture(t_light, at).rgb;
	t *= t;
	vec3 g = texture(t_glow, at).rgb;
	return t.r * room_light_1.rgb + t.g * room_light_2.rgb + g * g * room_light_3.rgb;
}

"""

## The baked light has no direction. Most of it comes from lamps above, though, so what leans upwards gets more of it than
## what hangs over: without this every brick is as flat as a picture of one.
const RELIEF := """
	vec3 above = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec2 lean = (NORMAL_MAP.xy * 2.0 - 1.0) * NORMAL_MAP_DEPTH;
	float more = clamp(1.0 + 1.6 * dot(lean, vec2(dot(TANGENT, above), dot(BINORMAL, above))), 0.15, 2.2);
	EMISSION += ALBEDO * thrown(UV2) * more * (1.0 - 0.8 * METALLIC);
}
"""

static var _rooms: Dictionary[Shader, Shader] = {}
static var _defs: Dictionary = {}
static var _made: Dictionary[String, Material] = {}
static var _surface: Shader = preload("res://maps/surface.gdshader")
static var _flat: Shader = preload("res://maps/surface_flat.gdshader")
static var _sign: Shader = preload("res://maps/sign.gdshader")


static func defs() -> Dictionary:
	if _defs.is_empty():
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://maps/env_materials.json"))
		_defs = v if v is Dictionary else {}
	return _defs


static func tex(set_: String, kind: String) -> Texture2D:
	for t in TEX:
		var p := t % [set_, set_, kind]
		if ResourceLoader.exists(p):
			return load(p)
	for t in OWN:
		var p := t % [set_, kind]
		if ResourceLoader.exists(p):
			return load(p)
	return null


static func _picture(name: String) -> Texture2D:
	for t in SIGNS:
		if ResourceLoader.exists(t % name):
			return load(t % name)
	return null


static func get_material(name: String) -> Material:
	name = name.get_slice(".", 0)
	if _made.has(name):
		return _made[name]
	var m := ShaderMaterial.new()
	if name.begins_with("sign_"):
		m.shader = _sign
		m.set_shader_parameter("t_diff", _picture(name.trim_prefix("sign_")))
		m.set_shader_parameter("t_grunge", tex("rusty_metal_02", "arm"))
		m.set_shader_parameter("lit", float((defs().get(name, {}) as Dictionary).get("lit", 0.0)))
		_made[name] = m
		return m
	var d: Dictionary = defs().get(name, {"flat": "7d7466", "rough": 0.8})
	if bool(d.get("glass", false)):
		var g := StandardMaterial3D.new()
		g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		g.albedo_color = Color(Color(str(d.get("flat", "3a3a30"))), 0.12)
		g.roughness = float(d.get("rough", 0.06))
		g.metallic_specular = float(d.get("specular", 0.8))
		_made[name] = g
		return g
	if d.has("set"):
		m.shader = _surface
		m.set_shader_parameter("t_diff", tex(d["set"], "diff"))
		m.set_shader_parameter("t_nor", tex(d["set"], "nor"))
		m.set_shader_parameter("t_arm", tex(d["set"], "arm"))
		m.set_shader_parameter("tile", float(d.get("tile", 2.0)))
		m.set_shader_parameter("tint", Color(str(d.get("tint", "ffffff"))))
		m.set_shader_parameter("desaturate", float(d.get("desaturate", 0.0)))
		m.set_shader_parameter("dust", float(d.get("dust", 1.0)))
	else:
		m.shader = _flat
		m.set_shader_parameter("tint", Color(str(d["flat"])))
		m.set_shader_parameter("metal", float(d.get("metal", 0.0)))
		m.set_shader_parameter("rough", float(d.get("rough", 0.6)))
		m.set_shader_parameter("glow", float(d.get("glow", 0.0)))
		m.set_shader_parameter("dust", 0.0 if d.has("glow") else float(d.get("dust", 1.0)))
		m.set_shader_parameter("t_grunge", tex("rusty_metal_02", "arm"))
	_made[name] = m
	return m


## The same surface for closed places the sky cannot reach: only lamps light it.
static func inside(name: String) -> Material:
	var key := name + "@inside"
	if not _made.has(key):
		var m := (get_material(name) as ShaderMaterial).duplicate() as ShaderMaterial
		var sh := Shader.new()
		sh.code = m.shader.code.replace("render_mode ", "render_mode ambient_light_disabled, ").replace("	ALBEDO = c;", "	ALBEDO = c;\n	SPECULAR = 0.03;")
		m.shader = sh
		_made[key] = m
	return _made[key]


## The same surface inside the room of the people: house dust instead of desert sand, and the light that the lamps throw
## around in there, seen through the second set of texture coordinates. In `atlas` red belongs to the big lamp and green to
## the strips; `glow` has all the small lamps in their own colours. How strong each group is right now is set for everything
## at once (`room_light_1` to `_3`).
static func room(name: String, atlas: Texture2D, glow: Texture2D, which: String) -> Material:
	var key := name + "@room" + which
	if not _made.has(key):
		var plain := get_material(name) as ShaderMaterial
		if plain == null:
			return get_material(name)
		var m := plain.duplicate() as ShaderMaterial
		var code := m.shader.code
		if not _rooms.has(m.shader):
			code = code.replace("global uniform vec4 dust_colour : source_color;", "const vec4 dust_colour = vec4(0.25, 0.22, 0.17, 1.0);")
			code = code.replace("global uniform float dust_amount;", "const float dust_amount = 0.3;")
			var at := code.find("void fragment()")
			code = code.insert(at, ROOM_LIGHT)
			code = code.substr(0, code.rfind("}")) + (RELIEF if code.contains("NORMAL_MAP =") else "	EMISSION += ALBEDO * thrown(UV2) * (1.0 - 0.8 * METALLIC);\n}\n")
			var sh := Shader.new()
			sh.code = code
			_rooms[m.shader] = sh
		m.shader = _rooms[m.shader]
		m.set_shader_parameter("t_light", atlas)
		m.set_shader_parameter("t_glow", glow)
		_made[key] = m
	return _made[key]


## Gives every surface under `root` its game material, judged by the name the model came with.
static func dress(root: Node) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			mi.set_surface_override_material(i, get_material(src.resource_name if src else ""))
