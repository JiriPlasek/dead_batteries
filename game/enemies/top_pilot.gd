class_name TopPilot
## Where the Landlord goes while he spins. Only the host asks. He picks somebody, goes through the place where they are going to be
## and a good way on, comes round and picks the next one. What is taller than his belly throws him back, and that costs him.

const STEP := 0.2                      ## Seconds in one piece.
const ROUND := 32.0                    ## No tighter than this.
const EDGE := 192.0                    ## So far out the edge of the table turns him round. His blades go up it a good bit.
const SPIN := 16.0                     ## Seconds of it, if nothing gets in his way.
const COSTS := 2.0                     ## What is gone of them every time something does.
const HOME := 3.4                      ## With so much of it left he makes for a place to fall over...
const OVER := 0.5                      ## ...and from here on he takes the next one that will do.
const DOWN := 1.5                      ## So long that takes him.
const SLOWEST := 30.0
const FASTEST := 42.0
## How tall something may be so many metres from his middle before it is in his way: [within, so tall].
const UNDER: Array[Vector2] = [Vector2(5.0, 4.0), Vector2(12.0, 5.0), Vector2(19.0, 7.0), Vector2(23.0, 8.5)]

## How far he looks ahead: three bends one after the other, so many steps each. It has to be longer than he needs to turn round, or
## he sees a hangar when it is too late to get past it.
const TICK := 0.15
const LEGS: Array[int] = [4, 7, 10]
const FIRST: Array[float] = [0.0, 0.3, -0.3, 0.65, -0.65, 1.0, -1.0]
const NEXT: Array[float] = [0.0, 0.5, -0.5, 1.0, -1.0]
const THEN: Array[float] = [0.0, 1.0, -1.0]
const WALL := 8.0                      ## What it is worth to him not to run into something...
const BRINK := 14.0                    ## ...or off the table.
const TIGHT := 0.35                    ## ...or to go along right beside it, for every step of it.
const TRAPS: Array[float] = [9.0, 3.0, 0.0]    ## ...or to end up where there is no way on from, whatever he does, or only a tight one.
const WINDS := 32                      ## So many ways to go are told apart when it is about that.
const LATER: Array[float] = [1.0, 0.6, 0.3]    ## What all that counts for, by what there is from where the first of the three bends ends.
const TEMPER := 1.3                    ## So long somebody can stay behind something before he goes for them all the same...
const TEMPER_AT := 75.0                ## ...if they are no further away than this...
const STAYS := 14.0                    ## ...and have not gone further than that meanwhile.
const PATIENCE := 4.5                  ## Somebody who keeps driving about in there he leaves alone for longer, or for somebody else.
const RAGES := 2.2                     ## It takes him so long to get over it if there is nothing to run into.
const SULKS := 4.0                     ## After that he minds walls again for so long.
const HOP := 12.5                      ## Metres in one bend of a way out...
const AT_LEAST := 6                    ## ...and so many of them it has to have, which is two seconds...
const HOPS := 15                       ## ...and no more than that.
const OUTS: Array[float] = [0.0, 0.5, -0.5, 1.0, -1.0]
const SPOTS := 10                      ## So often he looks under him in each of them.
const NOT_YET := -1
const DONE := -2
const ROUGH: Array[float] = [1.6, 2.6, 4.0]    ## What may lie about where he comes down: the flattest places first...
const APART := 24.0                    ## ...and a rougher one only if none of those is so near...
const TIGHT_APART := 70.0              ## ...and one where it is tight only if there is no better one in this part of the map.
const FIELD := 3                       ## So many more of them have to be around it then.
const ROUNDS := 7                      ## Where it is tight he tries a whole spin long whether there really is a way on.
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
var _shut := PackedByteArray()         ## 0: nobody has asked yet. 1: there is room for him. 2: there is not. 3: nor is there a table.
var _room := PackedByteArray()         ## 0: nobody has asked yet. Otherwise 1 and how tall the things are he would lie on, see BEDS.
var _lanes := PackedByteArray()        ## The same as _shut for looking ahead, and 4: there is room, but only just.
var _goes := PackedByteArray()         ## For every square and every wind: 2 if he can go on from there for ever, 1 if he can but it is tight.
var _task := NOT_YET
var wild := false                      ## He has had enough of whoever it is, and no longer looks where he is going.
var lured := 0                         ## For the tests: so many of the knocks were somebody's good idea.
var _cross := 0.0                      ## Seconds he has not been able to get at whom he is after.
var _stood := Vector2.INF              ## Where whoever it is has been lately...
var _stood_at := 0.0                   ## ...and since when.
var _wild_since := 0.0
var _sulks := 0.0                      ## Until when he keeps his temper.
var _bends: Array[float] = [0.0, 0.0, 0.0]     ## What he is going to do, as far as he knows...
var _until: Array[float] = [0.0, 0.0]          ## ...and when he changes from one to the next.
var _marks := PackedVector2Array()     ## Where whoever he is after will be, step by step.
var _fars := PackedFloat32Array()      ## How far he gets in every step.
var _p := Vector2.ZERO                 ## Where the last leg got to: see _leg.
var _yaw := 0.0
var _cost := 0.0
var _near := 0.0
var _in := false
var _off := false
var _later := 1.0
var _out: Array[float] = []            ## The way out that was found last: bends, HOP metres each.
var _plan: Array[float] = []           ## The one he goes by if nothing else is left...
var _plan_left := 0.0                  ## ...and how much is left of its first bend.
var _led := false                      ## He has been after somebody without looking, and has not had a way out since.
var _leads: Dictionary[int, bool] = {} ## What leads has found out, square by square.
var _walls: Dictionary[int, PackedVector2Array] = {}    ## Square by square: what is in his way there.
var _tight := false                    ## Where he is now one can go on, but never with room to spare.
var _good: Array = []                  ## Where he may come down.
var _been: Dictionary[int, bool] = {}
var _tries := 0
var _least := 2
var _bows := PackedVector2Array()      ## The spots along the five bends, for somebody at the middle who goes straight up the map.


func _init(tops: LandlordPilot, data: MapData, w: TopWay) -> void:
	_tops = tops
	_data = data
	way = w
	_shut.resize(LandlordPilot.G * LandlordPilot.G)
	_room.resize(LandlordPilot.G * LandlordPilot.G)
	_lanes.resize(LandlordPilot.G * LandlordPilot.G)
	for b in OUTS:
		for k in range(1, SPOTS + 1):
			_bows.append(TopWay.arc(0.0, b / ROUND, HOP * k / SPOTS))
	_fars.resize(LEGS[0] + LEGS[1] + LEGS[2] + 1)
	_marks.resize(LEGS[0] + LEGS[1] + LEGS[2] + 1)


## Before he comes down, and beside everything else: it takes some seconds, and nobody has those when he does. Nothing in here changes
## anything but the tables of this pilot.
func survey() -> void:
	if _task == NOT_YET:
		_task = WorkerThreadPool.add_task(_survey, false, "Where the Landlord can mow")


func finish() -> void:
	survey()
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = DONE
		# He only comes down where he can get away from again.
		if _good.size() >= 6:
			_tops.lands.assign(_good)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)


func _survey() -> void:
	for i in _shut.size():
		_lane(i)
		_bed(i)
	var out := _ways_on(_shut)
	var sure := _ways_on(_lanes)
	for i in out.size():
		out[i] += sure[i]
	_goes = out
	_places()


## Where he may come down: in every part of the map, or he would mow in the same corner every time and fly half a minute to get there.
func _places() -> void:
	var best: Array[Vector2] = []
	for want: int in [2, 1]:
		for tall in ROUGH:
			var more: Array[Vector2] = []
			for l in _tops.rooms(tall):
				var apart := APART if want == 2 else TIGHT_APART
				if leads(l) == want and not best.any(func(b: Vector2) -> bool: return b.distance_to(l) < (apart if leads(b) > want else APART)):
					more.append(l)
			# One narrow place by itself is a corner between two walls and not a field.
			best.append_array(more if want == 2 else more.filter(func(l: Vector2) -> bool: return more.filter(func(m: Vector2) -> bool: return m.distance_to(l) < 40.0).size() > FIELD))
	_good = best


## From a square he goes on for a bit, in one of five bends. Where none of them leads to a square he can go on from there is no way on either,
## and so on, until nothing changes any more. What is left is where he may go. Squares are coarse: whoever asks with _lanes
## does not count what is right beside something as room, and can rely on the answer.
func _ways_on(free: PackedByteArray) -> PackedByteArray:
	var g := LandlordPilot.G
	var far := TAU / WINDS * ROUND * 2.0
	var past := PackedInt32Array()      # Per wind and bend: three squares on the way, and the last one.
	for w in WINDS:
		for b in 5:
			for k in 4:
				var o := arc(w, (b - 2) * 0.5 / ROUND, far * (k + 1) / 4.0) / LandlordPilot.C
				past.append(roundi(o.y) * g + roundi(o.x))
	var out := PackedByteArray()
	out.resize(g * g * WINDS)
	var todo := PackedInt32Array()
	var open := PackedByteArray()       # Which of the five are free.
	open.resize(out.size())
	for i in g * g:
		if free[i] != 1:
			continue
		for w in WINDS:
			var k := w * 20
			var can := 0
			for b in 5:
				if free[i + past[k + 3]] == 1 and free[i + past[k + 1]] == 1 and free[i + past[k]] == 1 and free[i + past[k + 2]] == 1:
					can |= 1 << b
				k += 4
			if can:
				open[i * WINDS + w] = can
				out[i * WINDS + w] = 1
				todo.append(i * WINDS + w)
	while true:
		var left := PackedInt32Array()
		for s in todo:
			var can := open[s]
			var w := s % WINDS
			var i := s / WINDS
			var k := w * 20 + 3
			var on := false
			for b in 5:
				if can & (1 << b) and out[(i + past[k + b * 4]) * WINDS + posmod(w + b - 2, WINDS)]:
					on = true
					break
			if on:
				left.append(s)
			else:
				out[s] = 0
		if left.size() == todo.size():
			break
		todo = left
	return out


## The same for somebody who can choose which way to go.
func leads_on(p: Vector2) -> bool:
	var i := LandlordPilot._square(p.x, p.y) * WINDS
	var k := _goes.find(2, i)
	return k >= 0 and k < i + WINDS


## The same, but tried: from exactly there, in one direction or another. 2: for ever. 1: for ever, but it is tight. 0: no.
func leads(p: Vector2) -> int:
	return 2 if _leads_to(p, 2) else 1 if _leads_to(p, 1) else 0


func _leads_to(p: Vector2, want: int) -> bool:
	var at := LandlordPilot._square(p.x, p.y) * 4 + want
	if not _leads.has(at):
		_leads[at] = false
		for w in range(0, WINDS, 4):
			if _way_on(p, TAU * w / WINDS) >= want and way_out(p, TAU * w / WINDS, 40, want) and (want == 2 or _stays_on(p, TAU * w / WINDS)):
				_leads[at] = true
				break
	return _leads[at]


## One way out after the other, each from where the last one ends. The tables are too kind to him where it is tight.
func _stays_on(p: Vector2, yaw: float) -> bool:
	for k in ROUNDS:
		if not way_out(p, yaw, 120, 1):
			return false
		for b in _out:
			p += TopWay.arc(yaw, b, HOP)
			yaw += b * HOP
	return true


## As good a place as the one he is at?
func leads_out(p: Vector2) -> bool:
	return _leads_to(p, 2) or _tight and _leads_to(p, 1)


## For the tests: what he knows of the map, in numbers. The same map has to give the same ones.
func knows() -> String:
	var high := 0.0
	for t in _tops._tops:
		high += t
	return "%d squares free, %d too tall, %d outside, sure way on from %d, %d places to come down, %.1f m of everything" % [_shut.count(1), _shut.count(2), _shut.count(3), _goes.count(2), _tops.lands.size(), high]


static func arc(wind: int, bend: float, far: float) -> Vector2:
	return TopWay.arc(TAU * wind / WINDS, bend, far)


func _way_on(p: Vector2, yaw: float) -> int:
	return _goes[LandlordPilot._square(p.x, p.y) * WINDS + posmod(roundi(yaw * WINDS / TAU), WINDS)]


## Is there surely a way on from there?
func goes_on(p: Vector2, yaw: float) -> bool:
	return _way_on(p, yaw) == 2


## A new spin.
func wind_up() -> void:
	spin = SPIN
	does = Does.AIMS
	mark = -1
	far_on = 0.0
	bounced = 0
	lured = 0
	wild = false
	_cross = 0.0
	_sulks = 0.0
	_until.fill(0.0)
	_plan.clear()
	_led = false


static func quick(share: float) -> float:
	return lerpf(FASTEST, SLOWEST, clampf(share / 0.5, 0.0, 1.0))


# --- What is in his way -------------------------------------------------------------------------------------------------------

## Is there something under him, with his middle here, that is taller than his belly is high?
func shut(p: Vector2) -> bool:
	return _look_at(LandlordPilot._square(p.x, p.y)) == 2


func _look_at(i: int) -> int:
	if _shut[i] == 0:
		_shut[i] = 3 if _to_edge(Flow.centre(i)) < 1.0 else 2 if _offenders(i, true).size() > 0 else 1
	return _shut[i]


func _lane(i: int) -> int:
	if _lanes[i] == 0:
		var k := _look_at(i)
		if k == 1:
			var g := LandlordPilot.G
			for o: int in [1, -1, g, -g, g + 1, g - 1, 1 - g, -1 - g]:
				if i + o >= 0 and i + o < _shut.size() and _look_at(i + o) != 1:
					k = 4
					break
		_lanes[i] = k
	return _lanes[i]


## What he could lie on with his middle here: [so much room, nothing taller than this].
const BEDS: Array[Vector2] = [Vector2(23.0, 1.8), Vector2(23.0, 2.8), Vector2(23.0, 4.5), Vector2(12.0, 4.5)]

## The first of them that is true here. 4: none.
func _bed(i: int) -> int:
	if _room[i] == 0:
		var c := Flow.centre(i)
		var k := 0
		while k < BEDS.size() and not _tops._flat(c, BEDS[k].x, BEDS[k].y):
			k += 1
		_room[i] = k + 1
	return _room[i] - 1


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
	var i := LandlordPilot._square(p.x, p.y)
	if not _walls.has(i):
		_walls[i] = PackedVector2Array(_offenders(i))
	for c in _walls[i]:
		var d := p - c
		out += d / maxf(d.length_squared(), 4.0)
	return out.normalized() if out.length() > 0.0001 else Vector2.ZERO


## Would he run into something there, going this way? Away from it he always gets.
func _runs_into(p: Vector2, yaw: float) -> bool:
	return shut(p) and (_shove(p).dot(TopWay.toward(yaw)) < -0.05 or _tops.top_at(p.x, p.y) > _data.height(p.x, p.y) + 7.0)


## The same, and not only over the corner of one square: whoever looks for a way out looks every HOP / SPOTS metres, and what he has not seen
## there must not throw him back later.
func _knocks(p: Vector2, yaw: float) -> bool:
	return _runs_into(p, yaw) and _runs_into(p + TopWay.toward(yaw) * (HOP / SPOTS + 0.4), yaw)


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


func _marked(cars: Array[Car]) -> Car:
	for c in cars:
		if c.slot == mark:
			return c
	return null


## Where he wants to be, now and for as long as he looks ahead: into _marks.
func _where(from: Vector2, yaw: float, now: float, t0: float, cars: Array[Car], fast: float) -> void:
	match does:
		Does.GOES_HOME:
			_marks.fill(_home(from, yaw))
			return
		Does.GOES_ON:
			for i in _marks.size():
				_marks[i] = from + TopWay.toward(yaw + _over) * (fast * TICK * i + 12.0)
			return
	var c := _marked(cars)
	if c == null:
		c = _pick(from, yaw, cars)
		if c == null:
			for i in _marks.size():
				_marks[i] = from + TopWay.toward(yaw + 0.3) * 30.0
			return
		mark = c.slot
		_cross = 0.0
		_bold = randf_range(0.7, 1.05)
	for i in _marks.size():
		var there := MapData.held(c.global_position + c.soon(minf(t0 - now + TICK * i, 2.6) * _bold, Game.horde.bends), EDGE)
		_marks[i] = Vector2(there.x, there.z)
	var to := _marks[0] - from
	if to.length() < 14.0 or to.length() < 34.0 and to.normalized().dot(TopWay.toward(yaw)) < 0.25:
		# That was that one. A good way on, so that nobody is run over twice by the same turn.
		does = Does.GOES_ON
		was = mark
		mark = -1
		wild = false
		far_on = randf_range(25.0, 40.0)
		_over = randf_range(-0.25, 0.25)
		_where(from, yaw, now, t0, cars, fast)


## The nearest place to lie down, as far as he can choose: he does not turn on the spot, and he needs a bit to run down.
func _home(from: Vector2, yaw: float) -> Vector2:
	var best := from
	var least := 1e9
	for l in _tops.lands:
		if _look_at(LandlordPilot._square(l.x, l.y)) != 1:
			continue
		var d := l - from
		var far := d.length()
		var v := maxf(far, 28.0) + 30.0 * absf(angle_difference(yaw, atan2(-d.x, -d.y)))
		if v < least:
			least = v
			best = l
	return best


## Standing up: he is where he was, and looks for the way he is going to take. Towards somebody, if nothing tall is in between.
func stand(t0: float, at: Vector2, to: Car) -> TopWay.Piece:
	var n := TopWay.Piece.new()
	n.t0 = t0
	n.secs = Mower.UP
	n.at = at
	_tight = leads(at) < 2
	var d := Vector2(to.global_position.x, to.global_position.z) - at
	var yaw := atan2(-d.x, -d.y)
	var best := -1e9
	for i in 16:
		var a := wrapf(TAU * i / 16.0, -PI, PI)
		var room := 0.0
		while room < 60.0 and not shut(at + TopWay.toward(yaw + a) * (room + 4.0)) and _to_edge(at + TopWay.toward(yaw + a) * (room + 4.0)) > 2.0:
			room += 4.0
		var v := room / 60.0 - 0.28 * absf(angle_difference(0.0, a)) + (1.0 if _way_on(at, yaw + a) > 0 and way_out(at, yaw + a, 60, 1 if _tight else 2) else 0.0)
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
	if _knocks(from, yaw):
		_bounce(n)
		yaw = n.yaw
	elif _to_edge(from) < -5.0 and TopWay.toward(yaw).dot(MapData._outwards(from.x, from.y)) > 0.0:
		# The edge is his bowl, and it is steep enough up there.
		var out := MapData._outwards(from.x, from.y)
		var w := TopWay.toward(yaw)
		w = (w - out * (w.dot(out) + 0.45)).normalized()
		yaw = atan2(-w.x, -w.y)
		n.yaw = yaw
		_until.fill(0.0)
	if does != Does.GOES_HOME and spin <= HOME:
		does = Does.GOES_HOME
		wild = false
		_home_since = n.t0
	if does == Does.GOES_HOME and spin <= OVER and n.hit == Vector2.ZERO and _falls_over(n):
		return n
	n.v1 = move_toward(n.v0, fast, 34.0 * STEP)
	_where(from, yaw, now, n.t0, cars, fast)
	if wild:
		n.bend = _straight_for(from, yaw)
		_plan.clear()
	else:
		n.bend = _choose(from, yaw, n.t0, n.v0, fast)
		_keep_a_way_out(n)
	# Up to whatever is in his way, and not into it.
	var u := 0.0
	while u < n.secs - 0.001:
		u = minf(u + 0.04, n.secs)
		if _knocks(n.place(n.t0 + u), n.heading(n.t0 + u)):
			n.v1 = n.speed(n.t0 + u)
			n.secs = u
			break
	if does == Does.GOES_ON:
		far_on -= n.run(n.end())
		if far_on <= 0.0:
			does = Does.AIMS
	_lose_temper(n, cars)
	spin -= n.secs
	return n


## Whoever stays behind something tall is safe there, and he can see them. For a while he goes round it. Then he does not.
func _lose_temper(n: TopWay.Piece, cars: Array[Car]) -> void:
	var c := _marked(cars)
	if c == null or does != Does.AIMS:
		return
	if wild:
		if n.t0 > _wild_since + RAGES:
			wild = false
			_cross = 0.0
			_sulks = n.t0 + SULKS
		return
	var d := n.at.distance_to(Vector2(c.global_position.x, c.global_position.z))
	if _near < Mower.WIDE - 5.0:
		_cross = 0.0
		return
	_cross += n.secs
	var at := Vector2(c.global_position.x, c.global_position.z)
	if at.distance_to(_stood) > STAYS:
		_stood = at
		_stood_at = n.t0
	# He has to have them in front of him for that.
	var faces := TopWay.toward(n.heading(n.end())).dot((at - n.at).normalized()) > 0.3
	if faces and d < TEMPER_AT and n.t0 > _sulks and (_cross > TEMPER and n.t0 - _stood_at > TEMPER or _cross > PATIENCE):
		wild = true
		_led = true
		_wild_since = n.t0
	elif _cross > 3.0 and cars.size() > 1:
		# Somebody else, then.
		was = mark
		mark = -1


# --- A way out ----------------------------------------------------------------------------------------------------------------

## From exactly here, bend after bend, HOPS of them, without touching anything. What the tables say goes for the middles of squares and for
## 32 winds; he is never quite there, and a lane that is free on paper can be shut for him by the width of a hand. But they know where one
## can go on for ever, so that is where it has to end (`least`): a long way into a dead end is still one. Into _out.
## False: there is none, or none that is found in so many tries.
func way_out(p: Vector2, yaw: float, tries := 220, least := 2) -> bool:
	_least = least
	_out.clear()
	_been.clear()
	_tries = tries
	return _hop(p, yaw, 0, _look_at(LandlordPilot._square(p.x, p.y)) != 1)


## Whatever he would like to do next: if there is no way out from where it takes him, he does not do it, and goes the last one he knew
## instead. Without this he drove into dead ends in one spin out of fifteen, and could have turned away until the last moment.
func _keep_a_way_out(n: TopWay.Piece) -> void:
	var far := n.run(n.end())
	# Out of a narrow part of the map he may get into a wide one. Never the other way round.
	if _tight and _way_on(n.at, n.yaw) == 2 and way_out(n.at, n.yaw, 60):
		_tight = false
	if _free(n.at, n.yaw, n.bend, far) and way_out(n.place(n.end()), n.heading(n.end()), 220, 1 if _tight else 2):
		_plan.assign(_out)
		_plan_left = HOP
		_led = false
		return
	if _plan.is_empty():
		# Somewhere he should not be, because somebody led him there or a wall threw him there. Any way is better than none.
		if not way_out(n.at, n.yaw, 220) and not way_out(n.at, n.yaw, 120, 1) and not way_out(n.at, n.yaw, 80, 0):
			return
		_plan.assign(_out)
		_plan_left = HOP
	_until.fill(0.0)
	n.bend = _plan[0]
	if far >= _plan_left - 0.3:
		# Exactly up to where the next one of them begins.
		n.secs = clampf(_plan_left / maxf((n.v0 + n.v1) * 0.5, 1.0), 0.03, STEP)
		_plan.pop_front()
		_plan_left = HOP
	else:
		_plan_left -= far


func _free(p: Vector2, yaw: float, bend: float, far: float) -> bool:
	for k in range(1, 7):
		if _knocks(p + TopWay.arc(yaw, bend, far * k / 6.0), yaw + bend * far * k / 6.0):
			return false
	return true


func _hop(p: Vector2, yaw: float, n: int, inside: bool) -> bool:
	if n >= AT_LEAST and _way_on(p, yaw) >= _least:
		return true
	if n >= HOPS:
		return false
	# Everything along the five bends is worked out once, for somebody who goes straight up the map, and only turned here.
	var c := cos(yaw)
	var s := sin(yaw)
	var state := PackedInt32Array()
	var worth_ := PackedInt32Array()
	for b in OUTS.size():
		var l := _bows[b * SPOTS + SPOTS - 1]
		var i := LandlordPilot._square(p.x + l.x * c + l.y * s, p.y - l.x * s + l.y * c) * WINDS + posmod(roundi((yaw + OUTS[b] / ROUND * HOP) * WINDS / TAU), WINDS)
		state.append(i)
		worth_.append(_goes[i])
	# The best of the five first: where one can go on for ever, then whatever goes straightest.
	for want: int in [2, 1, 0]:
		for b in OUTS.size():
			if worth_[b] != want or _been.has(state[b]):
				continue
			_tries -= 1
			if _tries < 0:
				return false
			var bend := OUTS[b] / ROUND
			var inn := inside
			var ok := true
			var q := p
			for k in SPOTS:
				var l := _bows[b * SPOTS + k]
				q = Vector2(p.x + l.x * c + l.y * s, p.y - l.x * s + l.y * c)
				if _shut[clampi(int((q.y + 224.0) / LandlordPilot.C), 0, LandlordPilot.G - 1) * LandlordPilot.G + clampi(int((q.x + 224.0) / LandlordPilot.C), 0, LandlordPilot.G - 1)] == 1:
					inn = false
				elif not inn or _runs_into(q, yaw + bend * HOP * (k + 1) / SPOTS):
					ok = false
					break
			if not ok:
				continue
			_been[state[b]] = true
			_out.append(bend)
			if _hop(q, yaw + bend * HOP, n + 1, inn):
				return true
			_out.pop_back()
	return false


# --- Which way round ----------------------------------------------------------------------------------------------------------

## Three bends one after the other, every one of them tried, as far ahead as he needs to turn round. What he meant to do a moment ago is tried
## first and has to be beaten: a way that was free stays free that way.
func _choose(from: Vector2, yaw: float, t0: float, v0: float, fast: float) -> float:
	var v := v0
	for k in _fars.size():
		var v1 := move_toward(v, fast, 34.0 * TICK)
		_fars[k] = (v + v1) * 0.5 * TICK
		v = v1
	var best := 1e9
	var near := 1e9
	_in = _shut[LandlordPilot._square(from.x, from.y)] == 2
	var inside := _in
	_off = _look_at(LandlordPilot._square(from.x, from.y)) == 3
	if _until[0] > t0 - 1.0:
		_p = from
		_yaw = yaw
		_cost = 0.0
		_near = 1e9
		_later = 1.0
		var on := true
		for i in range(1, _marks.size()):
			var t := t0 + (i - 1) * TICK
			on = on and _leg(_bends[0] if t < _until[0] - 0.01 else _bends[1] if t < _until[1] - 0.01 else _bends[2], i, 1)
			if on and i == LEGS[0]:
				_dare()
		if on:
			_cost += TRAPS[_way_on(_p, _yaw)] * _later
		best = _cost + _worth() - 0.25
		near = _near
	var found := false
	var old := _bends[0] if t0 < _until[0] - 0.01 else _bends[1] if t0 < _until[1] - 0.01 else _bends[2]
	for a in FIRST:
		_p = from
		_yaw = yaw
		_cost = 0.05 * absf(a) + 0.1 * absf(a - old * ROUND)
		_near = 1e9
		_in = inside
		_later = 1.0
		var go := _leg(a / ROUND, 1, LEGS[0])
		if go:
			_dare()
		var p1 := _p
		var y1 := _yaw
		var c1 := _cost
		var n1 := _near
		var in1 := _in
		for b: float in (NEXT if go else THEN.slice(0, 1)):
			_p = p1
			_yaw = y1
			_cost = c1
			_near = n1
			_in = in1
			var on := go and _leg(b / ROUND, 1 + LEGS[0], LEGS[1])
			var p2 := _p
			var y2 := _yaw
			var c2 := _cost
			var n2 := _near
			var in2 := _in
			for c: float in (THEN if on else THEN.slice(0, 1)):
				_p = p2
				_yaw = y2
				_cost = c2
				_near = n2
				_in = in2
				if on and _leg(c / ROUND, 1 + LEGS[0] + LEGS[1], LEGS[2]):
					_cost += TRAPS[_way_on(_p, _yaw)] * _later
				var all := _cost + _worth()
				if all < best:
					best = all
					near = _near
					found = true
					_bends[0] = a / ROUND
					_bends[1] = b / ROUND
					_bends[2] = c / ROUND
	_near = near
	if found:
		_until[0] = t0 + LEGS[0] * TICK
		_until[1] = _until[0] + LEGS[1] * TICK
		return _bends[0]
	return old


## At the end of the first bend, which is the one he is about to take: what is there to go on from?
func _dare() -> void:
	var k := _way_on(_p, _yaw)
	_cost += TRAPS[k]
	_later = LATER[k]


## Never mind what is in between.
func _straight_for(from: Vector2, yaw: float) -> float:
	var d := _marks[0] - from
	var off := angle_difference(yaw, atan2(-d.x, -d.y))
	_until.fill(0.0)
	return clampf(2.0 * sin(clampf(off, -PI * 0.5, PI * 0.5)) / maxf(d.length(), 1.0), -1.0 / ROUND, 1.0 / ROUND)


## How good it is to have come so close to where he wants to go.
func _worth() -> float:
	return clampf(_near - 7.0, 0.0, 110.0) * 0.05


## Goes on in one bend, from step `i` on, and finds out what comes of it. False: that was as far as it goes.
func _leg(bend: float, i: int, n: int) -> bool:
	for k in n:
		var far := _fars[i + k - 1]
		_yaw += bend * far * 0.5
		_p -= Vector2(sin(_yaw), cos(_yaw)) * far
		_yaw += bend * far * 0.5
		var d := _p.distance_to(_marks[i + k]) + (i + k) * 0.35
		if d < _near:
			_near = d
		var at := clampi(int((_p.y + 224.0) / LandlordPilot.C), 0, LandlordPilot.G - 1) * LandlordPilot.G + clampi(int((_p.x + 224.0) / LandlordPilot.C), 0, LandlordPilot.G - 1)
		var s := _lanes[at]
		if s == 0:
			s = _lane(at)
		if s == 1:
			_in = false
		elif s == 4:
			_in = false
			_cost += TIGHT
		elif s == 3:
			# Out there already: back, and quickly.
			_cost += 1.5
			if not _off:
				_cost += _later * BRINK * (1.3 - float(i + k) / _marks.size())
				return false
		elif not _in or _runs_into(_p, _yaw):
			_cost += _later * WALL * (1.9 - float(i + k) / _marks.size())
			return false
	return true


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
		var v := room / 44.0 - absf(a) * 0.35 - minf(_too_far_out(n.at + d * 8.0, yaw + a), 12.0) * 0.5
		if room > 8.0 and way_out(n.at, yaw + a, 50, 1 if _tight else 2):
			v += 1.5
		if v > best:
			best = v
			found = yaw + a
	n.yaw = found
	n.hit = out
	n.v0 = maxf(n.v0 * 0.72, 18.0)
	bounced += 1
	if wild:
		wild = false
		_sulks = n.t0 + SULKS
	if _led:
		lured += 1
	_plan.clear()
	_cross = 0.0
	_until.fill(0.0)
	spin -= COSTS


## Running down takes him so far on. If there is room for him to lie at the end of it, that was it.
func _falls_over(n: TopWay.Piece) -> bool:
	# The longer he has been looking the less he minds what he lies on.
	var looked := n.t0 - _home_since
	var least := 0 if looked < 4.0 else 1 if looked < 5.5 else 2 if looked < 8.0 else 3
	var far := n.v0 * DOWN * 0.5
	for k: float in [0.0, 0.5, -0.5, 1.0, -1.0]:
		var ok := true
		for s: float in [0.25, 0.5, 0.75, 1.0]:
			var p := n.at + TopWay.arc(n.yaw, k / ROUND, far * s)
			ok = ok and not _runs_into(p, n.yaw + k / ROUND * far * s) and _to_edge(p) > 4.0
		var end := n.at + TopWay.arc(n.yaw, k / ROUND, far)
		if ok and (_bed(LandlordPilot._square(end.x, end.y)) <= least and (leads_out(end) or looked > 5.0) or looked > 12.0):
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
