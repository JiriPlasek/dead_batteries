class_name CarModels
## Reads the numbers that come with each car model: where wheels, guns and lights go, and a hull to collide with.

const PATH := "res://assets/vehicles/%s.%s"
## The models are built as big as the real thing. On the map they drive this much smaller, among people who are not.
const SIZE := 0.57

static var _raw: Dictionary[String, Dictionary] = {}
static var _info: Dictionary[String, Dictionary] = {}
static var _hulls: Dictionary[String, Shape3D] = {}


static func has_model(id: String) -> bool:
	return PartPack.exists(PATH % [id, "glb"])


## Measurements on the map.
static func info(id: String) -> Dictionary:
	if _info.has(id):
		return _info[id]
	var r := raw(id)
	var out := {"radius": float(r["radius"]) * SIZE, "size": (r["size"] as Vector3) * SIZE, "min_y": float(r["min_y"]) * SIZE, "wheels": {}, "mounts": {}}
	for part: String in ["wheels", "mounts"]:
		for k: String in r[part]:
			out[part][k] = (r[part][k] as Vector3) * SIZE
	_info[id] = out
	return out


## Measurements of the model itself.
static func raw(id: String) -> Dictionary:
	if _raw.has(id):
		return _raw[id]
	var size: Vector3 = Content.cars[id].size / SIZE if Content.cars.has(id) else Vector3(1.9, 1.3, 4.2)
	var hx := size.x * 0.43
	var hz := size.z * 0.3
	var out := {
		"radius": 0.4, "size": size, "min_y": 0.25,
		"wheels": {"wheel_fl": Vector3(-hx, 0.4, -hz), "wheel_fr": Vector3(hx, 0.4, -hz), "wheel_rl": Vector3(-hx, 0.4, hz), "wheel_rr": Vector3(hx, 0.4, hz)},
		"mounts": {"mount_roof": Vector3(0, size.y + 0.05, 0.2), "mount_left": Vector3(-size.x * 0.5, size.y * 0.7, 0), "mount_right": Vector3(size.x * 0.5, size.y * 0.7, 0),
			"mount_rear": Vector3(0, size.y * 0.8, size.z * 0.4), "exhaust_l": Vector3(-0.5, 0.45, size.z * 0.5), "exhaust_r": Vector3(0.5, 0.45, size.z * 0.5),
			"antenna": Vector3(0.7, size.y * 0.9, size.z * 0.35), "headlight_l": Vector3(-0.6, 0.75, -size.z * 0.48), "headlight_r": Vector3(0.6, 0.75, -size.z * 0.48)},
	}
	var p := PATH % [id, "json"]
	if FileAccess.file_exists(p):
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
		if v is Dictionary:
			var j: Dictionary = v
			out["radius"] = float(j.get("wheel_radius", 0.4))
			for k: String in j.get("wheel_centres", {}):
				out["wheels"][k] = _v3(j["wheel_centres"][k])
			for k: String in j.get("mounts", {}):
				out["mounts"][k] = _v3(j["mounts"][k])
			if j.has("body_aabb"):
				var mn := _v3(j["body_aabb"]["min"])
				var mx := _v3(j["body_aabb"]["max"])
				out["size"] = Vector3(mx.x - mn.x, mx.y, mx.z - mn.z)
				out["min_y"] = mn.y
	_raw[id] = out
	return out


static func _v3(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


## A chamfered block: tucked in at the bottom and the nose, so it slides up ramps and off walls instead of catching.
static func hull(id: String, big := 1.0) -> Shape3D:
	var key := "%s %.3f" % [id, big]
	if _hulls.has(key):
		return _hulls[key]
	var i := info(id)
	var s: Vector3 = i["size"]
	var lo := maxf(float(i["min_y"]), 0.24 * SIZE)
	var x := s.x * 0.44
	var z := s.z * 0.5
	var pts := PackedVector3Array()
	for e: Vector3 in [Vector3(x * 0.72, lo, z * 0.66), Vector3(x, lo + 0.28 * SIZE, z * 0.96), Vector3(x, s.y * 0.62, z * 0.97), Vector3(x * 0.74, s.y, z * 0.55)]:
		for sx: float in [-1.0, 1.0]:
			for sz: float in [-1.0, 1.0]:
				pts.append(Vector3(e.x * sx, e.y, e.z * sz) * big)
	var h := ConvexPolygonShape3D.new()
	h.points = pts
	_hulls[key] = h
	return h
