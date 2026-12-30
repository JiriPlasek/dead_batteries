class_name MapData
## The shape of one act's map as numbers: ground height, slopes, where things stand and where feet can go.

const HALF := 224
const N := HALF * 2 + 1
const CELL := 4.0
const GRID := 112

var id := ""
var layout: Dictionary = {}
var h: PackedFloat32Array
var normals: PackedVector3Array
var holes: PackedByteArray
var blocked: PackedByteArray
var road: PackedFloat32Array
var splat: Image
var masks: Image
var tunnel: PackedVector2Array
var tunnel_s: PackedFloat32Array


static func read(id_: String) -> MapData:
	var m := MapData.new()
	m.id = id_
	var dir := "res://maps/%s/" % id_
	m.h = FileAccess.get_file_as_bytes(dir + "height.f32").to_float32_array()
	m.road = FileAccess.get_file_as_bytes(dir + "road.f32").to_float32_array()
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(dir + "layout.json"))
	m.layout = v if v is Dictionary else {}
	m.splat = _image(dir + "splat.png")
	m.masks = _image(dir + "masks.png")
	m.holes = _image(dir + "holes.png").get_data()
	m.blocked = _image(dir + "blocked.png").get_data()
	assert(m.h.size() == N * N, "bad height map for " + id_)
	m._make_normals()
	if m.layout.has("tunnel"):
		var run := 0.0
		for p: Array in m.layout["tunnel"]["pts"]:
			var q := Vector2(p[0], p[1])
			if not m.tunnel.is_empty():
				run += q.distance_to(m.tunnel[m.tunnel.size() - 1])
			m.tunnel.append(q)
			m.tunnel_s.append(run)
	return m


static func _image(path: String) -> Image:
	var img := Image.new()
	img.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	return img


func _make_normals() -> void:
	normals.resize(N * N)
	var job := WorkerThreadPool.add_group_task(_normal_row, N, -1, true)
	WorkerThreadPool.wait_for_group_task_completion(job)


func _normal_row(z: int) -> void:
	var up := maxi(z - 1, 0) * N
	var dn := mini(z + 1, N - 1) * N
	var row := z * N
	for x in N:
		var gx := h[row + mini(x + 1, N - 1)] - h[row + maxi(x - 1, 0)]
		var gz := h[dn + x] - h[up + x]
		normals[row + x] = Vector3(-gx * 0.5, 1.0, -gz * 0.5).normalized()


func inside(x: float, z: float, margin := 0.0) -> bool:
	var m := HALF - margin
	return absf(x) < m and absf(z) < m


func height(x: float, z: float) -> float:
	var fx := clampf(x + HALF, 0.0, N - 1.001)
	var fz := clampf(z + HALF, 0.0, N - 1.001)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := iz * N + ix
	return lerpf(lerpf(h[i], h[i + 1], fx), lerpf(h[i + N], h[i + N + 1], fx), fz)


func normal(x: float, z: float) -> Vector3:
	var ix := clampi(roundi(x + HALF), 0, N - 1)
	var iz := clampi(roundi(z + HALF), 0, N - 1)
	return normals[iz * N + ix]


## Is this point inside the earth? Pipes, their mouths and shafts are not.
func buried(p: Vector3) -> bool:
	if p.y > height(p.x, p.z) - 1.5 or is_hole(p.x, p.z):
		return false
	for m: Dictionary in layout.get("mouths", []):
		if Vector2(p.x - m["x"], p.z - m["z"]).length() < 11.0 and p.y > float(m["y"]) - 1.0:
			return false
	if layout.has("tunnel"):
		var t: Dictionary = layout["tunnel"]
		if Vector2(p.x - t["window"][0], p.z - t["window"][1]).length() < 5.5 and p.y > float(t["floor"]):
			return false
		var c := Vector2(p.x, p.z)
		var side := 1e9
		for i in tunnel.size() - 1:
			side = minf(side, c.distance_to(Geometry2D.get_closest_point_to_segment(c, tunnel[i], tunnel[i + 1])))
		if Vector2(side, p.y - float(t["floor"]) - float(t["radius"])).length() < float(t["radius"]) + 0.75:
			return false
	return true


func is_hole(x: float, z: float) -> bool:
	return holes[clampi(roundi(z + HALF), 0, N - 1) * N + clampi(roundi(x + HALF), 0, N - 1)] > 0


func is_blocked(x: float, z: float) -> bool:
	return blocked[clampi(roundi(z + HALF), 0, N - 1) * N + clampi(roundi(x + HALF), 0, N - 1)] > 0


func on_ground(x: float, z: float) -> Vector3:
	return Vector3(x, height(x, z), z)


## Where a point is relative to the storm drain: distance along it, or -1 when it is not inside.
func tunnel_at(p: Vector3) -> float:
	if tunnel.size() < 2:
		return -1.0
	var t: Dictionary = layout["tunnel"]
	var fl := float(t["floor"])
	if p.y > fl + 9.5 or p.y < fl - 2.0:
		return -1.0
	var q := Vector2(p.x, p.z)
	var best := 36.0
	var s := -1.0
	for i in tunnel.size() - 1:
		var c := Geometry2D.get_closest_point_to_segment(q, tunnel[i], tunnel[i + 1])
		var d := c.distance_squared_to(q)
		if d < best:
			best = d
			s = tunnel_s[i] + c.distance_to(tunnel[i])
	if s <= 0.05 or s >= tunnel_s[tunnel_s.size() - 1] - 0.05:
		return -1.0
	return s


func tunnel_pos(s: float) -> Vector3:
	var fl := float(layout["tunnel"]["floor"])
	for i in tunnel.size() - 1:
		if s <= tunnel_s[i + 1]:
			var k := (s - tunnel_s[i]) / maxf(tunnel_s[i + 1] - tunnel_s[i], 0.001)
			var q := tunnel[i].lerp(tunnel[i + 1], clampf(k, 0.0, 1.0))
			return Vector3(q.x, fl, q.y)
	var e := tunnel[tunnel.size() - 1]
	return Vector3(e.x, fl, e.y)
