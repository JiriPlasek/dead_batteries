class_name Roam
extends RefCounted
## Where something as wide as Dustin fits, for the host who steers him: how far he gets in a straight line and what stops
## him, and a way round the furniture. Reads roam.png, which tools/maps/roam.py makes: a point a metre, the distance to the
## next solid thing and to the next edge in quarter metres.

enum Stop { NOTHING, FURNITURE, BATTERY, SAND, WALL, EDGE }

const CELL := 4                        ## Metres, for finding the way.

var wide := 11.0                       ## His radius...
var room := 12.0                       ## ...and so much there has to be round him where he goes of his own accord.
var _px: PackedByteArray
var _n := 0
var _half := 0.0
var _grid := AStarGrid2D.new()
var _home := Vector2.ZERO


## `home`: a place he can get to. Only what hangs together with that counts.
static func of(dir: String, home: Vector2) -> Roam:
	var img := Image.new()
	if img.load_png_from_buffer(FileAccess.get_file_as_bytes(dir + "roam.png")) != OK:
		return null
	var r := Roam.new()
	img.convert(Image.FORMAT_RGB8)
	r._px = img.get_data()
	r._n = img.get_width()
	r._half = (r._n - 1) * 0.5
	r._home = home
	@warning_ignore("integer_division")
	var cells := r._n / CELL
	r._grid.region = Rect2i(0, 0, cells, cells)
	r._grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	r._grid.update()
	for j in cells:
		for i in cells:
			var p := r._middle(Vector2i(i, j))
			r._grid.set_point_solid(Vector2i(i, j), r.clear(p) < r.room)
	return r


func _middle(c: Vector2i) -> Vector2:
	return Vector2((c.x + 0.5) * CELL - _half, (c.y + 0.5) * CELL - _half)


func _cell(p: Vector2) -> Vector2i:
	return Vector2i(clampi(floori((p.x + _half) / CELL), 0, _grid.region.size.x - 1), clampi(floori((p.y + _half) / CELL), 0, _grid.region.size.y - 1))


func _at(x: int, z: int, k: int) -> float:
	return _px[(clampi(z, 0, _n - 1) * _n + clampi(x, 0, _n - 1)) * 3 + k]


func _smooth(p: Vector2, k: int) -> float:
	var x := clampf(p.x + _half, 0.0, _n - 1.001)
	var z := clampf(p.y + _half, 0.0, _n - 1.001)
	var i := int(x)
	var j := int(z)
	var a := lerpf(_at(i, j, k), _at(i + 1, j, k), x - i)
	var b := lerpf(_at(i, j + 1, k), _at(i + 1, j + 1, k), x - i)
	return lerpf(a, b, z - j) * 0.25


## Metres to the next solid thing.
func solid(p: Vector2) -> float:
	return _smooth(p, 0)


## Metres to the next edge.
func edge(p: Vector2) -> float:
	return _smooth(p, 1)


func clear(p: Vector2) -> float:
	return minf(solid(p), edge(p))


## What the solid thing next to this place is.
func kind(p: Vector2) -> Stop:
	match int(_at(roundi(p.x + _half), roundi(p.y + _half), 2)):
		1:
			return Stop.BATTERY
		2:
			return Stop.SAND
		3:
			return Stop.WALL
	return Stop.FURNITURE


## Straight on from here, `most` metres at the furthest: [how far he gets, what stops him, and where he touches it].
func run(from: Vector2, dir: Vector2, most: float) -> Array:
	var gone := 0.0
	# He may be standing with his nose against something. Away from it is always possible.
	var before := clear(from)
	while gone < most:
		var p := from + dir * gone
		var s := solid(p)
		var e := edge(p)
		var gap := minf(s, e) - wide
		if gap <= 0.02 and (minf(s, e) < before or gone > 3.0):
			if e < s:
				return [maxf(gone - 0.6, 0.0), Stop.EDGE, p + dir * wide]
			return [gone, kind(p), p + _toward_solid(p, dir) * wide]
		before = minf(s, e)
		gone += maxf(gap * 0.9, 0.25)
	return [most, Stop.NOTHING, from + dir * most]


## Which way the thing is that he is about to touch.
func _toward_solid(p: Vector2, dir: Vector2) -> Vector2:
	var g := Vector2(solid(p + Vector2(0.8, 0.0)) - solid(p - Vector2(0.8, 0.0)), solid(p + Vector2(0.0, 0.8)) - solid(p - Vector2(0.0, 0.8)))
	return -g.normalized() if g.length() > 0.05 else dir


## Can he go there in a straight line, with room to spare?
func free_line(from: Vector2, to: Vector2) -> bool:
	var d := to - from
	var far := d.length()
	if far < 0.5:
		return true
	var gone := 0.0
	var before := clear(from)
	while gone < far:
		var c := clear(from + d * (gone / far))
		if c < room - 0.4 and c <= before:
			return false
		before = c
		gone += maxf((c - room) * 0.8, 1.0)
	return clear(to) >= room - 0.6


## The nearest place where he can stand and get away from.
func stand_near(p: Vector2) -> Vector2:
	var c := _cell(p)
	var h := _cell(_home)
	for r in 40:
		var best := Vector2.INF
		for i in range(-r, r + 1):
			for j: int in ([-r, r] if absi(i) != r else range(-r, r + 1)):
				var q := c + Vector2i(i, j)
				if not _grid.is_in_boundsv(q) or _grid.is_point_solid(q):
					continue
				var m := _middle(q)
				if best == Vector2.INF or m.distance_squared_to(p) < best.distance_squared_to(p):
					if not _grid.get_id_path(q, h).is_empty():
						best = m
		if best != Vector2.INF:
			return best
	return _home


## Where to go next, straight on, to get to somebody, or as close to them as he can. At most so far at once.
func toward(from: Vector2, goal: Vector2, most: float) -> Vector2:
	var to := goal
	if clear(goal) < room or not free_line(from, goal):
		var a := _cell(from)
		if _grid.is_point_solid(a):
			var back := stand_near(from)
			if from.distance_to(back) > 1.5:
				return back
			a = _cell(back)
		to = stand_near(goal)
		if not free_line(from, to):
			var path := _grid.get_id_path(a, _cell(to))
			to = from
			for c in path:
				var m := _middle(c)
				if free_line(from, m):
					to = m
				elif to != from:
					break
	var d := to - from
	return from + d.limit_length(most)
