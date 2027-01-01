class_name TopPilot
## Where the Landlord goes while he spins. Only the host asks. He picks somebody, goes through the place where they are going to be
## and a good way on, comes round and picks the next one. What is taller than his belly throws him back, and that costs him.

const STEP := 0.2                      ## Seconds in one piece.
const ROUND := 32.0                    ## No tighter than this.
const EDGE := 192.0                    ## So far out the edge of the table turns him round. His blades go up it a good bit.
const SPIN := 16.0                     ## Seconds of it, if nothing gets in his way.
const COSTS := 2.0                     ## What is gone of them every time something does.
const HOME := 2.4                      ## With so much of it left he looks for a place to fall over.
const DOWN := 1.5                      ## So long that takes him.
const SLOWEST := 30.0
const FASTEST := 42.0
## How tall something may be so many metres from his middle before it is in his way: [within, so tall].
const UNDER: Array[Vector2] = [Vector2(5.0, 4.0), Vector2(12.0, 5.0), Vector2(19.0, 7.0), Vector2(23.0, 8.5)]

enum Does {AIMS, GOES_ON, GOES_HOME}

var way: TopWay
var spin := SPIN                       ## Seconds of it left at the end of what is decided.
var does := Does.AIMS
var mark := -1                         ## Whom he is after...
var was := -1                          ## ...and whom before.
var far_on := 0.0                      ## Metres still to go on, past somebody.
var bounced := 0                       ## For the tests: so often in this spin.
var _bold := 1.0
var _home_since := 0.0
var _over := 0.0                       ## The bend he goes on in, when he has been through somebody.
var _tops: LandlordPilot
var _data: MapData
var _shut := PackedByteArray()         ## 0: nobody has asked yet. 1: there is room for him. 2: there is not.


func _init(tops: LandlordPilot, data: MapData, w: TopWay) -> void:
	_tops = tops
	_data = data
	way = w
	_shut.resize(LandlordPilot.G * LandlordPilot.G)


## A new spin.
func wind_up() -> void:
	spin = SPIN
	does = Does.AIMS
	mark = -1
	far_on = 0.0
	bounced = 0


static func quick(share: float) -> float:
	return lerpf(FASTEST, SLOWEST, clampf(share / 0.5, 0.0, 1.0))


# --- What is in his way -------------------------------------------------------------------------------------------------------

## Is there something under him, with his middle here, that is taller than his belly is high?
func shut(p: Vector2) -> bool:
	var i := LandlordPilot._square(p.x, p.y)
	if _shut[i] == 0:
		_shut[i] = 2 if _offenders(i, true).size() > 0 else 1
	return _shut[i] == 2


## The squares that stand in the way of him there.
func _offenders(i: int, one := false) -> Array[Vector2]:
	var out: Array[Vector2] = []
	var g := LandlordPilot.G
	var here := Flow.centre(i)
	var low := _data.height(here.x, here.y)
	var r := ceili(UNDER[UNDER.size() - 1].x / LandlordPilot.C)
	var cx := i % g
	var cz := i / g
	for oz in range(-r, r + 1):
		for ox in range(-r, r + 1):
			var x := cx + ox
			var z := cz + oz
			if x < 0 or z < 0 or x >= g or z >= g:
				continue
			var d := Vector2(ox, oz).length() * LandlordPilot.C
			for u in UNDER:
				if d <= u.x:
					var c := Flow.centre(z * g + x)
					# What belongs to the ground lifts him: only what stands on it is in his way.
					if _tops._tops[z * g + x] > maxf(low, _data.height(c.x, c.y)) + u.y:
						out.append(c)
						if one:
							return out
					break
	return out


## Which way whatever is in his way there pushes him.
func _shove(p: Vector2) -> Vector2:
	var out := Vector2.ZERO
	for c in _offenders(LandlordPilot._square(p.x, p.y)):
		var d := p - c
		out += d / maxf(d.length_squared(), 4.0)
	return out.normalized() if out.length() > 0.0001 else Vector2.ZERO


## Would he run into something there, going this way? Away from it he always gets.
func _runs_into(p: Vector2, yaw: float) -> bool:
	return shut(p) and _shove(p).dot(TopWay.toward(yaw)) < -0.05


## How much room there is between a place and where the edge turns him round, and the way out to it.
static func _to_edge(p: Vector2) -> float:
	return EDGE - MapData.FOOT - MapData.up_the_edge(p.x, p.y)


## Too close to the edge to get round any more? How many metres too close.
static func _too_far_out(p: Vector2, yaw: float) -> float:
	var c := clampf(TopWay.toward(yaw).dot(MapData._outwards(p.x, p.y)), 0.0, 1.0)
	return maxf(ROUND * (1.0 - sqrt(1.0 - c * c)) * 1.12 + 1.0 - _to_edge(p), 0.0)


# --- Whom, and where to -------------------------------------------------------------------------------------------------------

func _pick(from: Vector2, yaw: float, cars: Array[Car]) -> Car:
	var best: Car = null
	var most := -1.0
	for c in cars:
		var to := Vector2(c.global_position.x, c.global_position.z) - from
		var v := (1.0 + 0.5 * TopWay.toward(yaw).dot(to.normalized())) / (1.0 + to.length() / 70.0) * randf_range(0.6, 1.0)
		if c.slot == was and cars.size() > 1:
			v *= 0.35
		if v > most:
			most = v
			best = c
	return best


## How he would have to turn to get from here to there: the bend of the circle that goes through both.
static func _bend_to(from: Vector2, yaw: float, to: Vector2) -> float:
	var d := to - from
	var far := d.length()
	if far < 1.0:
		return 0.0
	var off := angle_difference(yaw, atan2(-d.x, -d.y))
	# It lies inside of his own bend: he has to get away from it first.
	if absf(off) > 0.35 and far < 2.0 * ROUND * absf(sin(off)):
		return 0.0 if absf(off) < 2.4 else signf(off) / ROUND
	return clampf(2.0 * sin(clampf(off, -PI * 0.5, PI * 0.5)) / far, -1.0 / ROUND, 1.0 / ROUND)


func _where(p: TopWay.Piece, now: float, cars: Array[Car], fast: float) -> Vector2:
	var from := p.place(p.end())
	var yaw := p.heading(p.end())
	match does:
		Does.GOES_HOME:
			return _tops.land_near(Vector3(from.x, 0.0, from.y))
		Does.GOES_ON:
			return from + TopWay.toward(yaw + _over) * 30.0
	var c: Car = null
	for o in cars:
		if o.slot == mark:
			c = o
	if c == null:
		c = _pick(from, yaw, cars)
		if c == null:
			return from + TopWay.toward(yaw + 0.3) * 30.0
		mark = c.slot
		_bold = randf_range(0.7, 1.05)
	var at := Vector2(c.global_position.x, c.global_position.z)
	var secs := minf(p.end() - now + from.distance_to(at) / fast, 2.6) * _bold
	var soon := c.soon(secs, Game.horde.bends)
	var there := MapData.held(c.global_position + soon, EDGE)
	at = Vector2(there.x, there.z)
	var to := at - from
	if to.length() < 14.0 or to.length() < 34.0 and to.normalized().dot(TopWay.toward(yaw)) < 0.25:
		# That was that one. A good way on, so that nobody is run over twice by the same turn.
		does = Does.GOES_ON
		was = mark
		mark = -1
		far_on = randf_range(25.0, 40.0)
		_over = randf_range(-0.25, 0.25)
	return at


## Standing up: he is where he was, and looks for the way he is going to take. Towards somebody, if nothing tall is in between.
func stand(t0: float, at: Vector2, to: Car) -> TopWay.Piece:
	var n := TopWay.Piece.new()
	n.t0 = t0
	n.secs = Mower.UP
	n.at = at
	var d := Vector2(to.global_position.x, to.global_position.z) - at
	var yaw := atan2(-d.x, -d.y)
	var best := -1e9
	for i in 16:
		var a := TAU * i / 16.0
		var room := 0.0
		while room < 60.0 and not shut(at + TopWay.toward(yaw + a) * (room + 4.0)) and _to_edge(at + TopWay.toward(yaw + a) * (room + 4.0)) > 2.0:
			room += 4.0
		var v := room / 60.0 - 0.28 * absf(angle_difference(0.0, a))
		if v > best:
			best = v
			n.yaw = yaw + a
	return n


# --- The next piece -----------------------------------------------------------------------------------------------------------

## One more piece after the last one. `share`: what is left of him.
func grow(now: float, cars: Array[Car], share: float) -> TopWay.Piece:
	var l := way.last()
	var fast := quick(share)
	var from := l.place(l.end())
	var yaw := l.heading(l.end())
	var n := TopWay.Piece.new()
	n.t0 = l.end()
	n.secs = STEP
	n.at = from
	n.yaw = yaw
	n.v0 = l.v1
	if _runs_into(from, yaw):
		_bounce(n)
		yaw = n.yaw
	if does != Does.GOES_HOME and spin <= HOME:
		does = Does.GOES_HOME
		_home_since = n.t0
	if does == Does.GOES_HOME and n.hit == Vector2.ZERO and _falls_over(n):
		return n
	n.v1 = move_toward(n.v0, fast, 34.0 * STEP)
	var to := _where(l, now, cars, fast)
	var want := _bend_to(from, yaw, to)
	# A wall between him and somebody is somebody else's good idea. Anywhere else he goes round it.
	var near := does == Does.AIMS and from.distance_to(to) < 36.0
	var minds := 0.5 if near else 2.2
	var best := 1e9
	for k: float in [0.0, -0.35, 0.35, -0.7, 0.7, -1.0, 1.0, -2.0, 2.0]:
		var bend := clampf(want + k / ROUND, -1.0 / ROUND, 1.0 / ROUND)
		var cost := absf(bend - want) * ROUND
		var p := from
		var y := yaw
		var t := 0.0
		while t < 1.75:
			var turn := bend if t < 0.45 else clampf(_bend_to(p, y, to), -1.0 / ROUND, 1.0 / ROUND)
			var far := n.v1 * 0.1
			p += TopWay.arc(y, turn, far)
			y += turn * far
			t += 0.1
			if t < 0.45:
				cost += _too_far_out(p, y) * 3.0
			if _runs_into(p, y):
				cost += minds * (1.85 - t)
				break
		if cost < best:
			best = cost
			n.bend = bend
	# Up to whatever is in his way, and not into it.
	var u := 0.0
	while u < STEP - 0.001:
		u += 0.04
		if _runs_into(n.place(n.t0 + u), n.heading(n.t0 + u)):
			n.v1 = n.speed(n.t0 + u)
			n.secs = u
			break
	if does == Does.GOES_ON:
		far_on -= n.run(n.end())
		if far_on <= 0.0:
			does = Does.AIMS
	spin -= n.secs
	return n


## Thrown back, like the ball in a pinball machine.
func _bounce(n: TopWay.Piece) -> void:
	var out := _shove(n.at)
	var way_ := TopWay.toward(n.yaw)
	var back := (way_ - 2.0 * way_.dot(out) * out).normalized()
	# Off at an angle at which he gets somewhere.
	var best := -1e9
	var yaw := atan2(-back.x, -back.y)
	var found := yaw
	for a: float in [0.0, 0.3, -0.3, 0.6, -0.6, 0.95, -0.95, 1.3, -1.3]:
		var d := TopWay.toward(yaw + a)
		if d.dot(out) < 0.1:
			continue
		var room := 0.0
		while room < 44.0 and not _runs_into(n.at + d * (room + 4.0), yaw + a):
			room += 4.0
		var v := room / 44.0 - absf(a) * 0.35 - _too_far_out(n.at + d * 8.0, yaw + a) * 0.5
		if v > best:
			best = v
			found = yaw + a
	n.yaw = found
	n.hit = out
	n.v0 = maxf(n.v0 * 0.72, 18.0)
	bounced += 1
	spin -= COSTS


## Running down takes him so far on. If there is room for him to lie at the end of it, that was it.
func _falls_over(n: TopWay.Piece) -> bool:
	# The longer he has been looking the less he minds what he lies on.
	var looked := n.t0 - _home_since
	var tall := 1.8 if looked < 2.5 else 2.8 if looked < 5.0 else 4.5
	var room := 23.0 if looked < 8.0 else 12.0
	var far := n.v0 * DOWN * 0.5
	for k: float in [0.0, 0.5, -0.5, 1.0, -1.0]:
		var ok := true
		for s: float in [0.25, 0.5, 0.75, 1.0]:
			var p := n.at + TopWay.arc(n.yaw, k / ROUND, far * s)
			ok = ok and not _runs_into(p, n.yaw + k / ROUND * far * s) and _to_edge(p) > 4.0
		var end := n.at + TopWay.arc(n.yaw, k / ROUND, far)
		if ok and (_tops._flat(end, room, tall) or looked > 12.0):
			n.secs = DOWN
			n.v1 = 0.0
			n.bend = k / ROUND
			n.last = true
			return true
	return false


## Where he comes to lie if he dies now, going so fast: as far on as that takes him, if there is room.
func grave(from: Vector2, v: Vector2) -> Vector2:
	var yaw := atan2(-v.x, -v.y)
	var fast := v.length()
	for far: float in [0.75, 1.0, 0.5, 1.25]:
		for k: float in [0.0, 0.5, -0.5, 1.0, -1.0]:
			var p := from + TopWay.arc(yaw, k / ROUND, fast * far)
			if _to_edge(p) > 4.0 and not shut(p) and _tops._flat(p, 20.0, 3.0):
				return p
	var l := _tops.land_near(Vector3(from.x, 0.0, from.y))
	return l if l.distance_to(from) < 45.0 else from
