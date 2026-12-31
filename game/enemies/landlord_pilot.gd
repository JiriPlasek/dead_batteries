class_name LandlordPilot
## Where the Landlord flies, how high he has to be for that, and where there is room for him to lie down. Only the host asks.

const G := Flow.G
const C := Flow.CELL
const EDGE := 184.0                    ## No further out than this.
const CRUISE := 20.0                   ## His middle, over open ground.
const CLIMB := 7.5
const SINK := 5.0
const PUSH := 8.0                      ## How quickly he changes his mind, in m/s².
const FEET: Array[Vector2] = [Vector2(7.0, 12.0), Vector2(19.0, 10.5), Vector2(25.5, 4.5)]       ## [within, this much air under his middle]
const ROOM := 24.0                     ## What he covers when he lies there.

var goal := Vector2.ZERO
var pace := 9.0                        ## At most so fast.
var face := 0.0
var turn := 0.5                        ## At most so quickly.
var lands: Array[Vector2] = []
var done := false                      ## The whole map has been looked at.
var _tops := PackedFloat32Array()      ## The highest thing in each square of the map...
var _need := PackedFloat32Array()      ## ...and how high his middle has to be over it. NAN: nobody has asked yet.
var _data: MapData
var _at := 0
var _box := PhysicsShapeQueryParameters3D.new()


func _init(data: MapData) -> void:
	_data = data
	_tops.resize(G * G)
	_need.resize(G * G)
	_need.fill(NAN)
	var b := BoxShape3D.new()
	b.size = Vector3(C, 0.5, C)
	_box.shape = b
	_box.collision_mask = 1


## A few squares more. Everything taller than the grass counts.
func survey(space: PhysicsDirectSpaceState3D, n: int) -> void:
	for i in n:
		if _at >= G * G:
			break
		var c := Flow.centre(_at)
		var g := _data.height(c.x, c.y)
		var from := 130.0
		_box.transform = Transform3D(Basis.IDENTITY, Vector3(c.x, from, c.y))
		_box.motion = Vector3.DOWN * (from - g + 1.0)
		var hit := space.cast_motion(_box)
		_tops[_at] = maxf(from + _box.motion.y * hit[0] - 0.25, g) if hit.size() == 2 else g
		_at += 1
	if _at >= G * G and not done:
		done = true
		for tall: float in [1.6, 2.6, 4.0]:
			_find_lands(tall)
			if lands.size() >= 12:
				break


func top_at(x: float, z: float) -> float:
	return _tops[_square(x, z)]


static func _square(x: float, z: float) -> int:
	return clampi(int((z + 224.0) / C), 0, G - 1) * G + clampi(int((x + 224.0) / C), 0, G - 1)


## How high his middle has to be there.
func hover(x: float, z: float) -> float:
	var i := _square(x, z)
	if is_nan(_need[i]):
		var here := Flow.centre(i)
		var need := _data.height(here.x, here.y) + CRUISE
		var r := ceili(FEET[2].x / C)
		var cx := i % G
		var cz := i / G
		for oz in range(-r, r + 1):
			for ox in range(-r, r + 1):
				var x2 := cx + ox
				var z2 := cz + oz
				if x2 < 0 or z2 < 0 or x2 >= G or z2 >= G:
					continue
				var d := Vector2(ox, oz).length() * C
				for f in FEET:
					if d < f.x:
						need = maxf(need, _tops[z2 * G + x2] + f.y)
						break
		_need[i] = need
	return _need[i]


## The next piece of his flight, after the last one.
func plan(l: FlightPath.Leg, now: float) -> FlightPath.Leg:
	var n := FlightPath.Leg.new()
	n.t0 = maxf(l.end(), now + FlightPath.AHEAD * 0.5)
	n.at = l.place(n.t0)
	n.v0 = l.v1
	n.yaw = l.facing(n.t0)
	n.w0 = l.w1
	var to := goal.clamp(Vector2(-EDGE, -EDGE), Vector2(EDGE, EDGE)) - Vector2(n.at.x, n.at.z)
	var d := to.length()
	var fast := minf(pace, d * 0.75)
	var way := _round(n.at, to / d) if d > 2.0 else Vector2.ZERO
	var high := hover(n.at.x, n.at.z)
	if high > n.at.y + 2.0:
		fast = minf(fast, 2.0)
	for k in range(1, 6):
		var s := k * 6.0
		if way == Vector2.ZERO or s > d + 6.0:
			break
		var h := hover(n.at.x + way.x * s, n.at.z + way.y * s)
		high = maxf(high, h)
		if h > n.at.y + 0.5:
			fast = minf(fast, maxf(CLIMB * 0.8 * (s - 3.0) / (h - n.at.y), 0.8))
	var up := clampf((high - n.at.y) * 1.1, -SINK, CLIMB)
	n.v1 = n.v0.move_toward(Vector3(way.x * fast, up, way.y * fast), PUSH * FlightPath.PIECE)
	n.w1 = move_toward(n.w0, clampf(angle_difference(n.yaw, face) * 1.3, -turn, turn), 0.6 * FlightPath.PIECE)
	return n


## Past whatever is too tall rather than over it.
func _round(at: Vector3, dir: Vector2) -> Vector2:
	var best := dir
	var least := 1e9
	for a: float in [0.0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2]:
		var w := dir.rotated(a)
		var cost := absf(a) * 9.0
		for s: float in [10.0, 20.0, 30.0]:
			var q := Vector2(at.x, at.z) + w * s
			cost += maxf(hover(q.x, q.y) - maxf(at.y, _data.height(q.x, q.y) + CRUISE) - 2.0, 0.0)
			if absf(q.x) > EDGE + 12.0 or absf(q.y) > EDGE + 12.0:
				cost += 14.0
		if cost < least:
			least = cost
			best = w
	return best


# --- Where there is room ------------------------------------------------------------------------------------------------------

## Is there nothing here that is higher than that, and no hole?
func _flat(p: Vector2, r: float, tall: float) -> bool:
	var mid := _data.height(p.x, p.y)
	var n := ceili(r / C)
	var cx := int((p.x + 224.0) / C)
	var cz := int((p.y + 224.0) / C)
	for oz in range(-n, n + 1):
		for ox in range(-n, n + 1):
			if Vector2(ox, oz).length() * C > r:
				continue
			var x := cx + ox
			var z := cz + oz
			if x < 0 or z < 0 or x >= G or z >= G:
				return false
			var c := Flow.centre(z * G + x)
			if _tops[z * G + x] > mid + tall or _data.height(c.x, c.y) < mid - 2.2 or _data.is_hole(c.x, c.y):
				return false
	return true


func _find_lands(tall: float) -> void:
	lands.clear()
	var step := 8.0
	var x := -EDGE
	while x <= EDGE:
		var z := -EDGE
		while z <= EDGE:
			var p := Vector2(x, z)
			if _flat(p, ROOM, tall):
				lands.append(p)
			z += step
		x += step


func land_near(p: Vector3) -> Vector2:
	var q := Vector2(p.x, p.z)
	var best := q
	var bd := 1e9
	for l in lands:
		var d := l.distance_squared_to(q)
		if d < bd:
			bd = d
			best = l
	return best


## From one place where he can lie to another, with nothing in between, and over as many people as possible.
func roll(from: Vector3, near: Array[Vector2]) -> Vector2:
	var a := Vector2(from.x, from.z)
	var best := Vector2.INF
	var most := 0.4
	for b in lands:
		var far := a.distance_to(b)
		if far < 42.0 or far > 120.0:
			continue
		var score := randf() * 0.8
		for c in near:
			var q := Geometry2D.get_closest_point_to_segment(c, a, b)
			score += 2.0 * clampf(1.0 - (q.distance_to(c) - 3.0) / 22.0, 0.0, 1.0) * clampf(a.distance_to(q) / 20.0, 0.2, 1.0)
		if score > most and _strip(a, b):
			most = score
			best = b
	return best


func _strip(a: Vector2, b: Vector2) -> bool:
	var way := (b - a).normalized()
	var side := way.orthogonal() * 3.5
	var was := _data.height(a.x, a.y)
	var s := 0.0
	var far := a.distance_to(b)
	while s <= far:
		var p := a + way * s
		var g := _data.height(p.x, p.y)
		if absf(g - was) > 1.3:
			return false
		was = g
		for q: Vector2 in [p, p + side, p - side]:
			if top_at(q.x, q.y) > g + 1.8 or _data.is_hole(q.x, q.y):
				return false
		s += 3.0
	return true
