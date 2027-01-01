class_name Flow
## Directions towards the nearest car for anything on foot, worked out on a worker thread a few times a second.
## Going down a cliff is allowed, going up is not.

const G := 112
const CELL := 4.0
const FAR := 1e9
const STEP: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]

var walk := PackedByteArray()        ## 1 = can stand here
var land := PackedByteArray()        ## 1 = can be walked to from where the cars start
var hts := PackedFloat32Array()
var dist := PackedFloat32Array()
var dirs := PackedVector2Array()
var _enter := PackedByteArray()      ## Bit k: from this cell one may step to neighbour k
var _task := -1
var _goals := PackedInt32Array()
var _new_dist := PackedFloat32Array()
var _new_dirs := PackedVector2Array()
var _fresh := false
var _net := AStar2D.new()            ## The same ground for somebody who wants to get somewhere else than to a car.


func setup(m: MapData) -> void:
	walk.resize(G * G)
	hts.resize(G * G)
	_enter.resize(G * G)
	for z in G:
		for x in G:
			var i := z * G + x
			var c := centre(i)
			var bad := 0
			for oz in 4:
				for ox in 4:
					var px := c.x - 1.5 + ox
					var pz := c.y - 1.5 + oz
					if m.is_blocked(px, pz) or m.is_hole(px, pz) or m.normal(px, pz).y < 0.52:
						bad += 1
			hts[i] = m.height(c.x, c.y)
			walk[i] = 1 if bad < 7 and MapData.up_the_edge(c.x, c.y) < MapData.WALKS - 1.0 else 0
	for i in G * G:
		var bits := 0
		if walk[i] == 1:
			var x := i % G
			var z := i / G
			for k in 8:
				var nx := x + STEP[k].x
				var nz := z + STEP[k].y
				if nx < 0 or nz < 0 or nx >= G or nz >= G:
					continue
				var j := nz * G + nx
				if walk[j] == 0:
					continue
				if k >= 4 and (walk[z * G + nx] == 0 or walk[nz * G + x] == 0):
					continue
				var rise := hts[j] - hts[i]
				if rise < 3.9 and rise > -9.0:
					bits |= 1 << k
		_enter[i] = bits
	_net.clear()
	_net.reserve_space(G * G)
	for i in G * G:
		if walk[i] == 1:
			_net.add_point(i, centre(i))
	for i in G * G:
		for k in 8:
			if (_enter[i] >> k) & 1:
				_net.connect_points(i, i + STEP[k].y * G + STEP[k].x, false)
	var st: Array = m.layout.get("start", [0.0, 0.0])
	_find_land(index(float(st[0]), float(st[1])))
	dist.resize(G * G)
	dist.fill(FAR)
	dirs.resize(G * G)


func _find_land(from: int) -> void:
	land.resize(G * G)
	land.fill(0)
	if walk[from] == 0:
		from = _nearest_open(from, walk)
	if from < 0:
		land = walk.duplicate()
		return
	var todo := PackedInt32Array([from])
	land[from] = 1
	var n := 0
	while n < todo.size():
		var i := todo[n]
		n += 1
		for k in 8:
			if (_enter[i] >> k) & 1:
				var j := i + STEP[k].y * G + STEP[k].x
				if land[j] == 0:
					land[j] = 1
					todo.append(j)


static func index(x: float, z: float) -> int:
	return clampi(int((z + 224.0) / CELL), 0, G - 1) * G + clampi(int((x + 224.0) / CELL), 0, G - 1)


static func centre(i: int) -> Vector2:
	return Vector2((i % G + 0.5) * CELL - 224.0, (i / G + 0.5) * CELL - 224.0)


func reachable(x: float, z: float) -> bool:
	return dist[index(x, z)] < FAR


func can_stand(x: float, z: float) -> bool:
	return walk[index(x, z)] == 1


## Can be got to on foot (and on wheels, without flying).
func on_land(x: float, z: float) -> bool:
	return land[index(x, z)] == 1


## The nearest such place, or INF.
func nearest_land(x: float, z: float) -> Vector2:
	var i := index(x, z)
	if land[i] == 0:
		i = _nearest_open(i, land)
	return centre(i) if i >= 0 else Vector2.INF


## Smoothed direction at a point; zero when there is no way.
func dir(x: float, z: float) -> Vector2:
	var fx := clampf((x + 224.0) / CELL - 0.5, 0.0, G - 1.001)
	var fz := clampf((z + 224.0) / CELL - 0.5, 0.0, G - 1.001)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := iz * G + ix
	var d := dirs[i] * ((1.0 - fx) * (1.0 - fz)) + dirs[i + 1] * (fx * (1.0 - fz)) + dirs[i + G] * ((1.0 - fx) * fz) + dirs[i + G + 1] * (fx * fz)
	return d.normalized() if d.length_squared() > 0.0001 else dirs[index(x, z)]


## For somebody who cannot get on from where he is: three steps further along the way, or the nearest place that has one. INF
## when there is none anywhere near, or when this is as close as it gets.
func way_on(x: float, z: float) -> Vector2:
	var i := index(x, z)
	if dist[i] >= FAR:
		var near := -1
		var nd := 1e9
		for oz in range(-12, 13):
			for ox in range(-12, 13):
				var cx := i % G + ox
				var cz := i / G + oz
				if cx < 0 or cz < 0 or cx >= G or cz >= G or dist[cz * G + cx] >= FAR:
					continue
				var d := centre(cz * G + cx).distance_squared_to(Vector2(x, z))
				if d < nd:
					nd = d
					near = cz * G + cx
		return centre(near) if near >= 0 else Vector2.INF
	var at := i
	for n in 3:
		var best := at
		for k in 8:
			if (_enter[at] >> k) & 1:
				var j := at + STEP[k].y * G + STEP[k].x
				if dist[j] < dist[best]:
					best = j
		if best == at:
			break
		at = best
	return centre(at) if at != i else Vector2.INF


## The way from one place to another on wheels, corner by corner. As far as it goes when there is none.
func way(from: Vector3, to: Vector3) -> PackedVector2Array:
	var a := index(from.x, from.z)
	var b := index(to.x, to.z)
	if walk[a] == 0:
		a = _nearest_open(a, walk)
	if walk[b] == 0:
		b = _nearest_open(b, walk)
	return _net.get_point_path(a, b, true) if a >= 0 and b >= 0 else PackedVector2Array()


func busy() -> bool:
	return _task >= 0


## Nobody is on the map yet, or no longer.
func fresh() -> void:
	finish()
	_fresh = false
	dist.fill(FAR)
	dirs.fill(Vector2.ZERO)


## Starts a new calculation unless one is running. Results swap in on the next `poll`.
func request(points: PackedVector2Array) -> void:
	if _task >= 0 or points.is_empty():
		return
	_goals.clear()
	for p in points:
		var i := index(p.x, p.y)
		if land[i] == 0:
			i = _nearest_open(i, land)
		if i >= 0:
			_goals.append(i)
	if _goals.is_empty():
		return
	_task = WorkerThreadPool.add_task(_solve)


func poll() -> void:
	if _task >= 0 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		if _fresh:
			dist = _new_dist
			dirs = _new_dirs
			_fresh = false


func finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


func _nearest_open(i: int, which: PackedByteArray) -> int:
	var x := i % G
	var z := i / G
	for r in range(1, 9):
		var best := -1
		var bd := 1e9
		for dz in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dz)) != r:
					continue
				var nx := x + dx
				var nz := z + dz
				if nx < 0 or nz < 0 or nx >= G or nz >= G or which[nz * G + nx] == 0:
					continue
				var d := float(dx * dx + dz * dz)
				if d < bd:
					bd = d
					best = nz * G + nx
		if best >= 0:
			return best
	return -1


## Dial's algorithm: distances in rings of 2 m, spreading out from the cars.
func _solve() -> void:
	var d := PackedFloat32Array()
	d.resize(G * G)
	d.fill(FAR)
	var rings: Array[PackedInt32Array] = []
	rings.resize(700)
	for g in _goals:
		d[g] = 0.0
		rings[0].append(g)
	var ring := 0
	var empty := 0
	while ring < rings.size() and empty < 8:
		var cells := rings[ring]
		if cells.is_empty():
			empty += 1
			ring += 1
			continue
		empty = 0
		var n := 0
		while n < cells.size():
			var i := cells[n]
			n += 1
			var here := d[i]
			if int(here * 0.5) != ring:
				continue
			var x := i % G
			var z := i / G
			for k in 8:
				# Who may step onto me from there?
				var nx := x - STEP[k].x
				var nz := z - STEP[k].y
				if nx < 0 or nz < 0 or nx >= G or nz >= G:
					continue
				var j := nz * G + nx
				if (_enter[j] >> k) & 1 == 0:
					continue
				var rise := hts[i] - hts[j]
				var c := here + (4.0 if k < 4 else 5.657) + maxf(rise, 0.0) * 1.6 + maxf(-rise - 3.0, 0.0) * 1.2
				if c < d[j] - 0.01:
					d[j] = c
					var r := int(c * 0.5)
					if r == ring:
						cells.append(j)
					elif r < rings.size():
						rings[r].append(j)
		rings[ring] = PackedInt32Array()
		ring += 1
	var o := PackedVector2Array()
	o.resize(G * G)
	for i in G * G:
		if d[i] >= FAR:
			continue
		var x := i % G
		var z := i / G
		var best := d[i]
		var bk := -1
		var bits := _enter[i]
		for k in 8:
			if (bits >> k) & 1 == 0:
				continue
			var c := d[(z + STEP[k].y) * G + x + STEP[k].x]
			if c < best:
				best = c
				bk = k
		if bk >= 0:
			o[i] = Vector2(STEP[bk]).normalized()
	_new_dist = d
	_new_dirs = o
	_fresh = true
