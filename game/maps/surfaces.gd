class_name Surfaces
## Turns a material name inside a model ("brick_red", "sign_eat") into the game's own material, once, and shares it.

const TEX := "res://assets/textures/%s/%s_%s.jpg"
const SIGNS := "res://assets/structures/signs/%s.png"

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
	var p := TEX % [set_, set_, kind]
	return load(p) if ResourceLoader.exists(p) else null


static func get_material(name: String) -> Material:
	name = name.get_slice(".", 0)
	if _made.has(name):
		return _made[name]
	var m := ShaderMaterial.new()
	if name.begins_with("sign_"):
		var p := SIGNS % name.trim_prefix("sign_")
		m.shader = _sign
		m.set_shader_parameter("t_diff", load(p) if ResourceLoader.exists(p) else null)
		m.set_shader_parameter("t_grunge", tex("rusty_metal_02", "arm"))
		m.set_shader_parameter("lit", 0.0)
		_made[name] = m
		return m
	var d: Dictionary = defs().get(name, {"flat": "7d7466", "rough": 0.8})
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


## Gives every surface under `root` its game material, judged by the name the model came with.
static func dress(root: Node) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			mi.set_surface_override_material(i, get_material(src.resource_name if src else ""))
