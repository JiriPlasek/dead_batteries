class_name FlightPath
## How something big flies when only the host knows where it wants to go: in short pieces, each planned a moment before it
## begins. Everybody works out the same place from them for every moment, so nothing about it has to be sent in between.

const PIECE := 0.4                     ## Seconds.
const AHEAD := 0.24                    ## So long before it begins a piece is on its way to the others.

class Leg:
	var t0 := 0.0
	var secs := PIECE
	var at := Vector3.ZERO
	var v0 := Vector3.ZERO             ## The speed goes evenly from the first to the second, and stays there.
	var v1 := Vector3.ZERO
	var yaw := 0.0
	var w0 := 0.0
	var w1 := 0.0

	func pack() -> Array:
		return [t0, secs, at, v0, v1, yaw, w0, w1]

	static func unpack(a: Array) -> Leg:
		var l := Leg.new()
		l.t0 = float(a[0])
		l.secs = maxf(float(a[1]), 0.05)
		l.at = a[2]
		l.v0 = a[3]
		l.v1 = a[4]
		l.yaw = float(a[5])
		l.w0 = float(a[6])
		l.w1 = float(a[7])
		return l

	## How much of the change has happened by then, and the time that takes: for places as well as for turning.
	func _bent(t: float) -> float:
		var u := clampf(t, 0.0, secs)
		return u * u / (2.0 * secs) + maxf(t - secs, 0.0)

	func place(t: float) -> Vector3:
		t -= t0
		return at + v0 * t + (v1 - v0) * _bent(t)

	func pace(t: float) -> Vector3:
		return v0.lerp(v1, clampf((t - t0) / secs, 0.0, 1.0))

	func facing(t: float) -> float:
		t -= t0
		return yaw + w0 * t + (w1 - w0) * _bent(t)

	func turning(t: float) -> float:
		return lerpf(w0, w1, clampf((t - t0) / secs, 0.0, 1.0))

	func end() -> float:
		return t0 + secs

var legs: Array[Leg] = []
var _slip := Vector3.ZERO              ## A piece came too late: what is left of the difference, instead of a jump.
var _slip_yaw := 0.0
var _slip_t := 0.0


func stand(at: Vector3, yaw: float, t: float) -> void:
	legs.clear()
	_slip = Vector3.ZERO
	_slip_yaw = 0.0
	var l := Leg.new()
	l.t0 = t
	l.at = at
	l.yaw = yaw
	legs.append(l)


func add(l: Leg, now: float) -> void:
	if legs.is_empty():
		legs.append(l)
		return
	var late := now > l.t0
	var was := place(now) if late else Vector3.ZERO
	var faced := facing(now) if late else 0.0
	while not legs.is_empty() and legs[legs.size() - 1].t0 >= l.t0:
		legs.pop_back()
	legs.append(l)
	while legs.size() > 4:
		legs.pop_front()
	if late:
		_slip = was - _on(now).place(now)
		_slip_yaw = angle_difference(_on(now).facing(now), faced)
		_slip_t = now


func last() -> Leg:
	return legs[legs.size() - 1]


func _on(t: float) -> Leg:
	for i in range(legs.size() - 1, 0, -1):
		if legs[i].t0 <= t:
			return legs[i]
	return legs[0]


func _left(t: float) -> float:
	return exp(-5.0 * maxf(t - _slip_t, 0.0))


func place(t: float) -> Vector3:
	return _on(t).place(t) + _slip * _left(t)


func pace(t: float) -> Vector3:
	return _on(t).pace(t)


func facing(t: float) -> float:
	return _on(t).facing(t) + _slip_yaw * _left(t)


func turning(t: float) -> float:
	return _on(t).turning(t)
