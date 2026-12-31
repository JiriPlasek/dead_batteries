class_name Web
extends RefCounted
## What a spider leaves on a car: threads drawn tight over the bodywork, and the rest of it trailing behind on the ground.
## Drawn anew every picture with Trails, so it needs nothing that has to be loaded.

const SILK := Color(0.46, 0.44, 0.40, 1.0)
const LANES: Array[float] = [-0.72, -0.05, 0.6]        ## Along the car, as a share of half its width...
const RUNGS: Array[float] = [-0.82, -0.5, -0.16, 0.18, 0.5, 0.84]    ## ...and across it, as a share of half its length.
const ROPES := 6
const NODES := 6
const PIECE := 0.5                     ## Metres from one node of a rope to the next.
const ENOUGH := 5000                   ## So many corners of the bodywork are looked at.

## Per kind of car: lines over its bodywork, in the space of its model. The same for everybody, and worked out once.
static var _nets: Dictionary[String, Array] = {}
static var _widest: Dictionary[String, PackedInt32Array] = {}    ## The longest piece of each line: there the threads are so close that they are a veil.

var car: Car
var look: CarVisual
var age := 0.0
var _rope: Array[PackedVector3Array] = []
var _was: Array[PackedVector3Array] = []


static func make(c: Car, v: CarVisual) -> Web:
	var w := Web.new()
	w.car = c
	w.look = v
	if not _nets.has(v.car_id):
		var net := _net(v)
		var at := PackedInt32Array()
		for line in net:
			var best := 1
			for j in range(1, line.size()):
				if line[j].distance_squared_to(line[j - 1]) > line[best].distance_squared_to(line[best - 1]):
					best = j
			at.append(best)
		_nets[v.car_id] = net
		_widest[v.car_id] = at
	for i in ROPES:
		var p := PackedVector3Array()
		p.resize(NODES)
		p.fill(w._fixed(i))
		w._rope.append(p)
		w._was.append(p.duplicate())
	return w


## Where a rope is tied to the car: at the ends of the lines over it, the ones at the back first.
func _fixed(i: int) -> Vector3:
	var net := _nets[look.car_id]
	var line: PackedVector3Array = net[[0, 2, 1, LANES.size() + 4, LANES.size() + 5, LANES.size() + 3][i]]
	return look.body.global_transform * line[line.size() - 1 if i != 4 else 0]


## `k`: how much of it is left, 1 to 0. The threads go one after the other.
func draw(dt: float, k: float) -> void:
	age += dt
	var t := Game.trails
	var xf := look.body.global_transform
	var net := _nets[look.car_id]
	for i in net.size():
		if k < fmod(i * 0.618034, 1.0) * 0.75:
			continue
		var line: PackedVector3Array = net[i]
		var a := xf * line[0]
		for j in range(1, line.size()):
			var b := xf * line[j]
			t.strip(a, b, b - a, b - a, 0.007, 0.007, 0.85, 0.85, SILK)
			if i % 2 == 0 and j == _widest[look.car_id][i]:
				var c := (a + b) * 0.5
				t.strip(a, c, b - a, b - a, 0.06, 0.15, 0.0, 0.16 * k, SILK)
				t.strip(c, b, b - a, b - a, 0.15, 0.06, 0.16 * k, 0.0, SILK)
			a = b
	dt = minf(dt, 0.04)
	for i in ROPES:
		var p := _rope[i]
		var was := _was[i]
		p[0] = _fixed(i)
		for j in range(1, NODES):
			var now := p[j]
			p[j] += (p[j] - was[j]) * 0.95 + Vector3.DOWN * 16.0 * dt * dt
			was[j] = now
			var d := p[j] - p[j - 1]
			var far := d.length()
			var most := PIECE * (0.8 + 0.12 * i)
			if far > most:
				p[j] = p[j - 1] + d * (most / far)
			p[j].y = maxf(p[j].y, Game.ground(p[j]) + 0.05)
		_rope[i] = p
		_was[i] = was
		if k < i * 0.13:
			continue
		var before := p[1] - p[0]
		for j in NODES - 1:
			var d := p[j + 1] - p[j]
			var after := (p[j + 2] - p[j + 1]) if j + 2 < NODES else d
			t.strip(p[j], p[j + 1], before, d + after, 0.016 - 0.002 * j, 0.014 - 0.002 * j, 0.9 - 0.1 * j, 0.8 - 0.1 * j, SILK)
			before = d + after


## The last of it has torn.
func tear() -> void:
	for i in ROPES:
		var p := _rope[i]
		for j in range(0, NODES - 1, 2):
			Game.trails.leave(p[j], p[j + 1], 0.015, 0.01, SILK, randf_range(0.2, 0.45))
	Sfx.at("web_tear", car.global_position, 2.0)


## Lines laid tight over the bodywork: what is between two high places hangs in the air, as it does with a real one.
static func _net(v: CarVisual) -> Array[PackedVector3Array]:
	var pts := PackedVector3Array()
	var back := v.body.global_transform.affine_inverse()
	for mi in v.meshes:
		if is_instance_valid(mi) and v.body.is_ancestor_of(mi) and mi.mesh:
			for s in mi.mesh.get_surface_count():
				pts.append_array((back * mi.global_transform) * (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array))
	var out: Array[PackedVector3Array] = []
	if pts.is_empty():
		pts.append_array([Vector3(-0.9, 0.5, -2.0), Vector3(0.9, 0.5, -2.0), Vector3(-0.9, 0.5, 2.0), Vector3(0.9, 0.5, 2.0), Vector3(0.0, 1.2, 0.0)])
	var lo := pts[0]
	var hi := pts[0]
	var few := PackedVector3Array()
	var step := maxi(pts.size() / ENOUGH, 1)
	for i in range(0, pts.size(), step):
		few.append(pts[i])
		lo = lo.min(pts[i])
		hi = hi.max(pts[i])
	var mid := (lo + hi) * 0.5
	var half := (hi - lo) * 0.5
	var bands: Array[PackedVector2Array] = []
	for i in LANES.size() + RUNGS.size():
		bands.append(PackedVector2Array())
	for p in few:
		for i in LANES.size():
			if absf(p.x - mid.x - LANES[i] * half.x) < half.x * 0.16:
				bands[i].append(Vector2(p.z, p.y))
		for i in RUNGS.size():
			if absf(p.z - mid.z - RUNGS[i] * half.z) < half.z * 0.07:
				bands[LANES.size() + i].append(Vector2(p.x, p.y))
	for i in bands.size():
		var along := i < LANES.size()
		var line := PackedVector3Array()
		var over := _over(bands[i], lo.y + half.y * 0.5)
		for q in over:
			line.append(Vector3(mid.x + LANES[i] * half.x, q.y + 0.02, q.x) if along else Vector3(q.x, q.y + 0.02, mid.z + RUNGS[i - LANES.size()] * half.z))
		if line.size() < 2:
			line = PackedVector3Array([Vector3(lo.x, mid.y, mid.z), Vector3(hi.x, mid.y, mid.z)])
		out.append(line)
	# And a few that nobody has laid there on purpose.
	for e: Array in [[0, 2], [2, 0], [1, 0], [2, 1]]:
		var a := out[e[0]]
		var b := out[e[1]]
		out.append(PackedVector3Array([a[0], a[a.size() / 2].lerp(b[b.size() / 2], 0.5) + Vector3.UP * 0.03, b[b.size() - 1]]))
	return out


## The upper side of the shape a rubber band would take around these points, down to `low` at either end.
static func _over(p: PackedVector2Array, low: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	if p.is_empty():
		return out
	p.sort()
	for q in p:
		while out.size() > 1 and (out[out.size() - 1] - out[out.size() - 2]).cross(q - out[out.size() - 1]) >= 0.0:
			out.remove_at(out.size() - 1)
		out.append(q)
	if out[0].y > low:
		out.insert(0, Vector2(out[0].x, low))
	if out[out.size() - 1].y > low:
		out.append(Vector2(out[out.size() - 1].x, low))
	return out
