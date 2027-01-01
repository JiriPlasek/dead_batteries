class_name TopWay
## The way of something that spins: pieces of arc, one after the other, each of them decided by the host long before he gets there
## and never changed afterwards. Everybody works out the same place from them for every moment, so the red carpet in front of him
## is not a guess: it is the same pieces, read a little further on.

class Piece:
	var t0 := 0.0
	var secs := 0.2
	var at := Vector2.ZERO             ## x and z.
	var yaw := 0.0                     ## Which way he goes, like everything that has a yaw.
	var v0 := 0.0                      ## The speed goes evenly from the first to the second.
	var v1 := 0.0
	var bend := 0.0                    ## Radians for every metre of the way.
	var hit := Vector2.ZERO            ## He has just run into something: this is the way it pushed him. Zero: he has not.
	var last := false                  ## He runs down on this one, and falls over at the end of it.

	func pack() -> Array:
		return [t0, secs, at, yaw, v0, v1, bend, hit, last]

	static func unpack(a: Array) -> Piece:
		var p := Piece.new()
		p.t0 = float(a[0])
		p.secs = maxf(float(a[1]), 0.02)
		p.at = a[2]
		p.yaw = float(a[3])
		p.v0 = float(a[4])
		p.v1 = float(a[5])
		p.bend = float(a[6])
		p.hit = a[7]
		p.last = bool(a[8])
		return p

	func end() -> float:
		return t0 + secs

	func run(t: float) -> float:
		var u := clampf(t - t0, 0.0, secs)
		return v0 * u + (v1 - v0) * u * u / (2.0 * secs)

	func place(t: float) -> Vector2:
		return at + TopWay.arc(yaw, bend, run(t))

	func heading(t: float) -> float:
		return yaw + bend * run(t)

	func speed(t: float) -> float:
		return lerpf(v0, v1, clampf((t - t0) / secs, 0.0, 1.0))

	func pace(t: float) -> Vector2:
		return TopWay.toward(heading(t)) * speed(t)

const KEEPS := 1.2                     ## Seconds that are over, and still asked for: how far he leans follows from before and after.

var pieces: Array[Piece] = []


static func toward(yaw: float) -> Vector2:
	return Vector2(-sin(yaw), -cos(yaw))


## From where he is, so many metres along a bend.
static func arc(yaw: float, bend: float, far: float) -> Vector2:
	if absf(bend) < 0.00001:
		return toward(yaw) * far
	var to := yaw + bend * far
	return Vector2(cos(to) - cos(yaw), sin(yaw) - sin(to)) / bend


func clear() -> void:
	pieces.clear()


func add(p: Piece, now: float) -> void:
	while not pieces.is_empty() and pieces[pieces.size() - 1].t0 >= p.t0 - 0.0001:
		pieces.pop_back()
	pieces.append(p)
	while pieces.size() > 1 and pieces[0].end() < now - KEEPS:
		pieces.pop_front()


func last() -> Piece:
	return pieces[pieces.size() - 1] if not pieces.is_empty() else null


func end() -> float:
	return last().end() if not pieces.is_empty() else -INF


## When he starts to run down, or INF while nobody knows.
func stops() -> float:
	return last().t0 if not pieces.is_empty() and last().last else INF


func on(t: float) -> Piece:
	for i in range(pieces.size() - 1, 0, -1):
		if pieces[i].t0 <= t:
			return pieces[i]
	return pieces[0] if not pieces.is_empty() else null


func place(t: float) -> Vector2:
	return on(t).place(t)


func pace(t: float) -> Vector2:
	var p := on(t)
	return p.pace(t) if t >= p.t0 and t <= p.end() else Vector2.ZERO


## How hard he is being pushed round a bend, or back from a wall: the change of his speed over a moment before and after.
func push(t: float) -> Vector2:
	return (pace(t + 0.22) - pace(t - 0.22)) / 0.44


## The next `secs` of it in so many equal steps, the first where he is now. What is not known yet stays at the end of what is.
func ahead(t: float, secs: float, n: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n:
		out.append(place(t + secs * i / (n - 1)))
	return out


## How close he comes to a place between two moments, and when: [metres, seconds from the first one].
func nearest(at: Vector2, from: float, to: float, step := 0.06) -> Vector2:
	var best := Vector2(1e9, 0.0)
	var t := from
	while t <= to + 0.0001:
		var d := place(t).distance_to(at)
		if d < best.x:
			best = Vector2(d, t - from)
		t += step
	return best
