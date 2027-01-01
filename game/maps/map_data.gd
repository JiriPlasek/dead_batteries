class_name MapData
## The shape of one act's map as numbers: ground height, slopes, where things stand and where feet can go.

const HALF := 224
const N := HALF * 2 + 1
const CELL := 4.0
const GRID := 112

# The edge of the table. It curves up like a quarter pipe, and on top of it there is room for a car.
const FOOT := 208.0                        ## So far out from the middle it begins...
const BEND := 16.0                         ## ...and so much further on it stands upright.
const CORNER := 32.0                       ## How round the corners are at its foot.
const LEDGE := 22.5                        ## How high the top lies,
const LEDGE_ENDS := 26.5                   ## and where it ends, from the foot.
const WALKS := 13.0                        ## So far up the bend there is a hold for feet.
const REACH := 240                         ## So far out from the middle one can ask what is underfoot.
const M := REACH * 2 + 1

var id := ""
var layout: Dictionary = {}
var h: PackedFloat32Array                  ## The earth, as it is drawn.
var normals: PackedVector3Array
var stand: PackedFloat32Array              ## What one stands on: the earth, and further out the edge of the table.
var lean: PackedVector3Array               ## Which way up is there.
var top := LEDGE                           ## Where the edge is over. Higher than anybody gets where it is a wall.
var holes: PackedByteArray
var blocked: PackedByteArray
var road: PackedFloat32Array
var splat: Image
var masks: Image
var slopes: Image                          ## The normals as a picture, for the ground's shader.
var solid_h: PackedFloat32Array            ## The heights once more, with nothing where there is a hole.
var tunnel: PackedVector2Array
var tunnel_s: PackedFloat32Array
var tunnel_y: PackedFloat32Array           ## How deep its floor lies at each of these points.
var _tunnel_low := 0.0
var _tunnel_high := 0.0
var _tunnel_box := Rect2()                 ## What of the map it runs under. Most questions about it are asked from somewhere else.
var light_feet: Array[PackedFloat32Array] = []       ## Where nothing weighs much: x, from which height, z, radius, how tall.
var beams: Array[Dictionary] = []          ## Shafts of light that lift what gets into them: x, z, y0, y1, r.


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
	m._make_stand()
	var nimg := PackedByteArray()
	nimg.resize(N * N * 4)
	m.solid_h = m.h.duplicate()
	for i in N * N:
		nimg.encode_half(i * 4, m.normals[i].x * 0.5 + 0.5)
		nimg.encode_half(i * 4 + 2, m.normals[i].z * 0.5 + 0.5)
		if m.holes[i] > 0:
			m.solid_h[i] = NAN
	m.slopes = Image.create_from_data(N, N, false, Image.FORMAT_RGH, nimg)
	if m.layout.has("tunnel"):
		var t: Dictionary = m.layout["tunnel"]
		var floors: Array = t.get("floors", [])
		var run := 0.0
		for p: Array in t["pts"]:
			var q := Vector2(p[0], p[1])
			if not m.tunnel.is_empty():
				run += q.distance_to(m.tunnel[m.tunnel.size() - 1])
			var y := float(floors[m.tunnel.size()]) if m.tunnel.size() < floors.size() else float(t["floor"])
			m._tunnel_low = y if m.tunnel.is_empty() else minf(m._tunnel_low, y)
			m._tunnel_high = y if m.tunnel.is_empty() else maxf(m._tunnel_high, y)
			m._tunnel_box = Rect2(q, Vector2.ZERO) if m.tunnel.is_empty() else m._tunnel_box.expand(q)
			m.tunnel.append(q)
			m.tunnel_s.append(run)
			m.tunnel_y.append(y)
		m._tunnel_box = m._tunnel_box.grow(6.5)
	for z: Array in m.layout.get("light_feet", []):
		m.light_feet.append(PackedFloat32Array([z[0], z[1], z[2], z[3], z[4]]))
	for b: Dictionary in m.layout.get("beams", []):
		m.beams.append(b)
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


## The ground one stands on, table's edge and all. Everybody who walks, lies or lands somewhere asks for it, so it is worked
## out once, here.
func _make_stand() -> void:
	stand.resize(M * M)
	lean.resize(M * M)
	var job := WorkerThreadPool.add_group_task(_stand_row, M, -1, true)
	WorkerThreadPool.wait_for_group_task_completion(job)


func _stand_row(j: int) -> void:
	var z := j - REACH
	var row := j * M
	for i in M:
		var x := i - REACH
		var far := up_the_edge(x, z)
		if far <= 0.0:
			var k := (z + HALF) * N + x + HALF
			stand[row + i] = h[k]
			lean[row + i] = normals[k]
		elif far < BEND:
			var out := _outwards(x, z) * (far / BEND)
			var up := sqrt(1.0 - far * far / (BEND * BEND))
			stand[row + i] = BEND - BEND * up
			lean[row + i] = Vector3(-out.x, up, -out.y)
		else:
			stand[row + i] = top if far <= LEDGE_ENDS or top > LEDGE else -60.0
			lean[row + i] = Vector3.UP


## How far up the edge of the table a place lies, flat on the map: 0 is its foot, and less than that is the map itself.
static func up_the_edge(x: float, z: float) -> float:
	var ax := absf(x) - FOOT
	var az := absf(z) - FOOT
	if ax > -CORNER and az > -CORNER:
		return sqrt((ax + CORNER) * (ax + CORNER) + (az + CORNER) * (az + CORNER)) - CORNER
	return maxf(ax, az)


static func _outwards(x: float, z: float) -> Vector2:
	var ax := absf(x) - FOOT + CORNER
	var az := absf(z) - FOOT + CORNER
	if ax > 0.0 and az > 0.0:
		return Vector2(ax * signf(x), az * signf(z)).normalized()
	return Vector2(signf(x), 0.0) if ax > az else Vector2(0.0, signf(z))


## The same place, only so far up the edge.
static func on_the_edge(p: Vector3, far: float) -> Vector3:
	var by := _outwards(p.x, p.z) * (far - up_the_edge(p.x, p.z))
	return Vector3(p.x + by.x, p.y, p.z + by.y)


## Held inside the edge: `edge` metres from the middle of the map at the most, and round the corners as the table is.
static func held(p: Vector3, edge: float) -> Vector3:
	var mid := FOOT - CORNER
	var ax := absf(p.x) - mid
	var az := absf(p.z) - mid
	if ax <= 0.0 or az <= 0.0:
		return Vector3(clampf(p.x, -edge, edge), p.y, clampf(p.z, -edge, edge))
	var far := sqrt(ax * ax + az * az)
	var most := edge - mid
	if far <= most:
		return p
	return Vector3(signf(p.x) * (mid + ax * most / far), p.y, signf(p.z) * (mid + az * most / far))


## How far out there is nothing but air at this height. Lower than its top the edge is in everybody's way.
func open_to(y: float) -> float:
	if y >= top:
		return FOOT + LEDGE_ENDS - 1.5
	if y >= BEND:
		return FOOT + BEND - 0.3
	var down := BEND - maxf(y, 0.0)
	return FOOT + sqrt(BEND * BEND - down * down) - 0.3


## On top of the edge?
func on_ledge(p: Vector3) -> bool:
	return p.y > LEDGE - 1.5 and p.y < top + 9.0 and up_the_edge(p.x, p.z) > BEND - 0.5


## Somewhere nobody gets to on foot: in the air, on a roof, or up on the edge of the table.
func out_of_reach(p: Vector3) -> bool:
	return p.y - height(p.x, p.z) > 3.5 or up_the_edge(p.x, p.z) > WALKS + 1.0


func inside(x: float, z: float, margin := 0.0) -> bool:
	var m := HALF - margin
	return absf(x) < m and absf(z) < m


func height(x: float, z: float) -> float:
	var fx := clampf(x + REACH, 0.0, M - 1.001)
	var fz := clampf(z + REACH, 0.0, M - 1.001)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := iz * M + ix
	return lerpf(lerpf(stand[i], stand[i + 1], fx), lerpf(stand[i + M], stand[i + M + 1], fx), fz)


func normal(x: float, z: float) -> Vector3:
	var ix := clampi(roundi(x + REACH), 0, M - 1)
	var iz := clampi(roundi(z + REACH), 0, M - 1)
	return lean[iz * M + ix]


## How high the earth itself lies, also where the edge of the table is over it.
func earth(x: float, z: float) -> float:
	return h[clampi(roundi(z + HALF), 0, N - 1) * N + clampi(roundi(x + HALF), 0, N - 1)]


## Is this point inside the earth? Pipes, their mouths and shafts are not.
func buried(p: Vector3) -> bool:
	if p.y > height(p.x, p.z) - 1.5 or is_hole(p.x, p.z) or up_the_edge(p.x, p.z) > BEND - 1.0:
		return false
	for m: Dictionary in layout.get("mouths", []):
		if Vector2(p.x - m["x"], p.z - m["z"]).length() < 11.0 and p.y > float(m["y"]) - 1.0:
			return false
	if layout.has("tunnel"):
		var t: Dictionary = layout["tunnel"]
		if Vector2(p.x - t["window"][0], p.z - t["window"][1]).length() < 5.5 and p.y > _tunnel_low:
			return false
		var n := _nearest_in_tunnel(Vector2(p.x, p.z), 1e12)
		if Vector2(n.y, p.y - n.z - float(t["radius"])).length() < float(t["radius"]) + 0.75:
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
	if tunnel.size() < 2 or p.y > _tunnel_high + 9.5 or p.y < _tunnel_low - 2.0 or not _tunnel_box.has_point(Vector2(p.x, p.z)):
		return -1.0
	var n := _nearest_in_tunnel(Vector2(p.x, p.z), 36.0)
	if n.x <= 0.05 or n.x >= tunnel_s[tunnel_s.size() - 1] - 0.05 or p.y > n.z + 9.5 or p.y < n.z - 2.0:
		return -1.0
	return n.x


## The spot in the pipe nearest to a point on the map: how far along it, how far away, how deep the floor is there.
func _nearest_in_tunnel(q: Vector2, best: float) -> Vector3:
	var out := Vector3(-1.0, 1e9, 0.0)
	for i in tunnel.size() - 1:
		var c := Geometry2D.get_closest_point_to_segment(q, tunnel[i], tunnel[i + 1])
		var d := c.distance_squared_to(q)
		if d < best:
			best = d
			var on := c.distance_to(tunnel[i])
			out = Vector3(tunnel_s[i] + on, sqrt(d), lerpf(tunnel_y[i], tunnel_y[i + 1], on / maxf(tunnel_s[i + 1] - tunnel_s[i], 0.001)))
	return out


func tunnel_pos(s: float) -> Vector3:
	for i in tunnel.size() - 1:
		if s <= tunnel_s[i + 1]:
			var k := clampf((s - tunnel_s[i]) / maxf(tunnel_s[i + 1] - tunnel_s[i], 0.001), 0.0, 1.0)
			var q := tunnel[i].lerp(tunnel[i + 1], k)
			return Vector3(q.x, lerpf(tunnel_y[i], tunnel_y[i + 1], k), q.y)
	var e := tunnel[tunnel.size() - 1]
	return Vector3(e.x, tunnel_y[tunnel_y.size() - 1], e.y)


const FEATHER := 0.35                      ## What is left of one's weight where the visitors' engines still run.


## How much things weigh at a place: 1 nearly everywhere.
func weight(p: Vector3) -> float:
	var w := 1.0
	for z in light_feet:
		if p.y < z[1] or p.y > z[1] + z[4]:
			continue
		var out := Vector2(p.x - z[0], p.z - z[2]).length() - z[3]
		if out < 0.0:
			w = minf(w, lerpf(FEATHER, 1.0, smoothstep(-5.0, 0.0, out)))
	return w


## The shaft of light a point is in, or an empty dictionary.
func beam_at(p: Vector3) -> Dictionary:
	for b in beams:
		if p.y > float(b["y0"]) - 1.0 and p.y < float(b["y1"]) and Vector2(p.x - float(b["x"]), p.z - float(b["z"])).length() < float(b["r"]):
			return b
	return {}
