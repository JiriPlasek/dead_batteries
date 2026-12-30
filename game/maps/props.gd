class_name Props
## Scanned objects by id: meshes with their materials, a light version for far away, and a hull to bump into.

const DIR := "res://assets/props/%s/%s"

static var _cache: Dictionary[String, Dictionary] = {}


static func _read(id: String) -> Dictionary:
	if _cache.has(id):
		return _cache[id]
	var out := {"near": [], "far": [], "col": [], "mats": {}, "size": []}
	var path := (DIR % [id, id]) + ".glb"
	if ResourceLoader.exists(path):
		var info: Variant = JSON.parse_string(FileAccess.get_file_as_string((DIR % [id, id]) + ".json"))
		var j: Dictionary = info if info is Dictionary else {}
		for k: String in j.get("materials", {}):
			out["mats"][k] = _material(id, j["materials"][k])
		var root := (load(path) as PackedScene).instantiate()
		for v in (j.get("variants", [1]) as Array).size():
			var near: Mesh = _dress(root.find_child("v%d" % v, true, false), out["mats"])
			var far: Mesh = _dress(root.find_child("v%d_l1" % v, true, false), out["mats"])
			var col := root.find_child("v%d_col" % v, true, false) as MeshInstance3D
			out["near"].append(near)
			out["far"].append(far)
			out["col"].append(col.mesh if col else null)
			out["size"].append(near.get_aabb() if near else AABB())
		root.free()
	_cache[id] = out
	return out


static func _dress(n: Node, mats: Dictionary) -> Mesh:
	var mi := n as MeshInstance3D
	if mi == null:
		return null
	var m := mi.mesh as ArrayMesh
	for i in m.get_surface_count():
		var src := m.surface_get_material(i)
		var key := src.resource_name if src else "m0"
		if mats.has(key):
			m.surface_set_material(i, mats[key])
		elif not mats.is_empty():
			m.surface_set_material(i, mats.values()[0])
	return m


static func _material(id: String, j: Dictionary) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var dir := "res://assets/props/%s/" % id
	var t := func(k: String) -> Texture2D:
		var f := str(j.get(k, ""))
		return load(dir + f) if f != "" and f != "<null>" and ResourceLoader.exists(dir + f) else null
	m.albedo_texture = t.call("diff")
	var nor: Texture2D = t.call("nor")
	if nor:
		m.normal_enabled = true
		m.normal_texture = nor
	var arm: Texture2D = t.call("arm")
	if arm:
		m.orm_texture = arm
		m.ao_enabled = true
		m.ao_texture = arm
		m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
		m.roughness_texture = arm
		m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		m.metallic = 1.0
		m.metallic_texture = arm
		m.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	if str(j.get("alpha", "opaque")) == "cutout":
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.4
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.backlight_enabled = true
		m.backlight = Color(0.22, 0.2, 0.1)
		m.metallic = 0.0
		m.metallic_texture = null
		m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	return m


static func has(id: String) -> bool:
	return ResourceLoader.exists((DIR % [id, id]) + ".glb")


static func mesh(id: String, variant := 0, far := false) -> Mesh:
	var d := _read(id)
	var a: Array = d["far" if far else "near"]
	return a[variant] if variant < a.size() else null


static func hull(id: String, variant := 0) -> Shape3D:
	var a: Array = _read(id)["col"]
	if variant >= a.size() or a[variant] == null:
		var m := mesh(id, variant, true)
		return m.create_convex_shape(true, true) if m else null
	return (a[variant] as Mesh).create_convex_shape(true, false)


static func bounds(id: String, variant := 0) -> AABB:
	var a: Array = _read(id)["size"]
	return a[variant] if variant < a.size() else AABB(Vector3.ZERO, Vector3.ONE)
