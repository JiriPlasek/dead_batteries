class_name FightCam
extends RefCounted
## Looks over a fighter's shoulder at whoever they are fighting. Leans in when something breaks, and walks round the crowd
## for those who only watch.

const BACK := 1.95
const LEAN := 0.60                         ## Round to the side, so that my own back is not in the way.
const HIGH := 1.56
const HERO := 2.4                          ## This far from whoever has won.

var yaw := 0.0
var pitch := -0.06
var _own := Vector2.ZERO                   ## What the mouse has added, dying down again.
var _own_t := 9.0
var _at := Vector3.ZERO
var _to := Vector3.ZERO
var _fresh := true
var _fov := 58.0
var _intro := 0.0
var _inside: Fighter                       ## Something of theirs has just snapped.
var _part := ""
var _inside_until := 0.0
var _inside_from := 0.0
var _close := false
var _round := 0.6                          ## Where a watcher's camera is on its way round.
var _side := 1.0                           ## Over which shoulder.
var watched: Fighter                       ## Who a watcher is looking at, for how long still, and at which two of them.
var _watch_t := 0.0
var _pair_t := 0.0
var _hero: Fighter                         ## Who has just won, seen from the front.
var _hero_t := 0.0
var _hero_a := 0.0
var _lean := LEAN


func begin(f: Fight) -> void:
	_fresh = true
	_intro = 0.0
	_inside = null
	_close = false
	watched = null
	_hero = null
	_own = Vector2.ZERO
	_own_t = 9.0
	var me := f.me()
	yaw = me.yaw if me else 0.0


func turn(by: Vector2) -> void:
	_own.x = clampf(_own.x - by.x, -2.6, 2.6)
	_own.y = clampf(_own.y - by.y, -0.5, 0.6)
	_own_t = 0.0


func look_inside(who: Fighter, part: String, until: float) -> void:
	_inside = who
	_part = part
	_inside_from = Net.now()
	_inside_until = until


func inside() -> bool:
	return _inside != null and Net.now() < _inside_until


## Whoever the camera is looking at most. That is who the fists go for.
func rival(me: Fighter, f: Fight) -> Fighter:
	var best: Fighter
	var least := INF
	for o: Fighter in f.all.values():
		if o == me or o.group != me.group or not o.alive():
			continue
		var d := o.pos - me.pos
		var off := absf(angle_difference(yaw + _own.x * (1.0 if _own_t < 1.0 else 0.0), Fighter.yaw_to(d)))
		var score := d.length() + off * 1.6 - (0.7 if o == me.target else 0.0) + (3.0 if not o.standing() else 0.0)
		if score < least:
			least = score
			best = o
	return best


## For bottles: whoever is nearest to the middle of the picture.
func aimed(f: Fight) -> Fighter:
	var cam := Game.room.cam
	var best: Fighter
	var least := 0.5
	for o: Fighter in f.all.values():
		if not o.standing():
			continue
		var d := (o.part_at("skull") - cam.global_position).normalized()
		var off := acos(clampf(d.dot(-cam.global_basis.z), -1.0, 1.0))
		if off < least:
			least = off
			best = o
	return best


## Nothing to do but watch: came only for that, or is through with their own argument.
func watching(f: Fight) -> bool:
	var me := f.me()
	return me == null or _hero == null and (me.state == Fighter.S.WON or not me.alive() and me.done_t > 2.2)


## Only looking on, and at this argument?
func looks_on(f: Fight, group: int) -> bool:
	return watching(f) and watched != null and watched.group == group


## Is this argument the one on the screen?
func follows(f: Fight, group: int) -> bool:
	return looks_on(f, group) or f.me() != null and f.me().group == group


func elsewhere() -> void:
	_watch_t = 0.0


## An argument is settled, and this is the picture for the newspaper.
func look_at_winner(who: Fighter) -> void:
	_hero = who
	_hero_t = 0.0
	_fresh = true
	watched = who
	_watch_t = 0.0
	_hero_a = front(who.pos)


## From which side: from the middle of the floor, where there is room; from the middle itself, with the table behind them.
static func front(p: Vector3) -> float:
	var d := Vector2(-p.x, 7.1 - p.z)
	if d.length() < 1.0:
		d = Vector2(d.x * 0.3, 1.0)
	return atan2(d.x, d.y)


## Stays with one argument for a while, then goes to see how the others are getting on. A cut, not a walk.
func _watch(dt: float, f: Fight) -> void:
	_watch_t -= dt
	_pair_t -= dt
	var n := f.quarrels.size()
	var here := watched.group if watched else -1
	if here >= n or n == 0:
		watched = null
		return
	if here >= 0 and f.quarrels[here].winner >= 0:
		_watch_t = minf(_watch_t, 2.6)
	if here < 0 or _watch_t <= 0.0:
		# While money can still be put on somebody, everybody gets a look at every pair.
		_watch_t = 7.0 if f.clock() > Fight.BETS_UNTIL else (Fight.COUNT_SECS + Fight.BETS_UNTIL) / n
		for i in n:
			var j := posmod(here + 1 + i, n)
			if j != here and f.quarrels[j].winner < 0:
				here = j
				watched = null
				_fresh = true
				break
		here = maxi(here, 0)
	if watched and watched.alive() and _pair_t > 0.0:
		return
	var best: Fighter
	var most := -INF
	for o: Fighter in f.all.values():
		if o.group != here or not o.alive() and f.quarrels[here].winner != o.slot:
			continue
		var score := (2.0 if o.state != Fighter.S.READY else 0.0) + (4.0 if o.crawling() else 0.0) - o.slot * 0.01
		if o.target:
			score -= o.pos.distance_to(o.target.pos)
		if score > most:
			most = score
			best = o
	if best and best != watched:
		_pair_t = 2.5
		# The same two, seen from the other one: nothing has changed.
		if watched == null or best.target != watched or not watched.alive():
			watched = best


func update(dt: float, f: Fight) -> void:
	var cam := Game.room.cam
	if not Game.room.shown:
		return
	cam.free = true
	_own_t += dt
	if _own_t > 0.9:
		_own = _own.lerp(Vector2.ZERO, 1.0 - exp(-dt * 4.0))
	var me := f.me()
	var at: Vector3
	var to: Vector3
	var fov := 58.0
	var quick := 9.0
	if _hero:
		_hero_t += dt
		if not is_instance_valid(_hero.person) or _hero_t > 4.2 and f.open_quarrels() > 0:
			_hero = null
			_watch_t = 0.0
	if _hero:
		var a := _hero_a + _hero_t * 0.09 - _own.x * 0.5
		at = _hero.pos + Vector3(sin(a) * HERO, 0.95, cos(a) * HERO)
		to = _hero.pos + Vector3.UP * 1.24 * _hero.size
		fov = 43.0
	elif not watching(f):
		var foe := me.target
		var d := (foe.pos - me.pos) if foe else me.fwd() * 1.4
		d.y = 0.0
		yaw = lerp_angle(yaw, Fighter.yaw_to(d), 1.0 - exp(-dt * (5.0 if d.length() > 0.5 else 1.5)))
		var tall := lerpf(1.0, (me.size + foe.size) * 0.5 if foe else me.size, 0.8)
		var gap := clampf(d.length(), 0.7, 3.4)
		var mid := me.pos + d.normalized() * gap * 0.42
		to = mid + Vector3.UP * 1.17 * tall
		# The closer they are, the more one of them covers the other.
		var lean := LEAN + 0.42 * (1.0 - smoothstep(0.8, 1.7, gap))
		at = _from_side(mid, gap, tall, _lean)
		# The other shoulder, when there is a wall behind this one.
		if at.distance_to(_clear(to, at)) > 0.5:
			var other := _from_side(mid, gap, tall, -lean * _side)
			if other.distance_to(_clear(to, other)) < 0.2:
				_side = -_side
		_lean = move_toward(_lean, lean * _side, dt * (2.4 if signf(_lean) != _side else 0.8))
		if not me.alive():
			to = me.person.spot("Chest").lerp(to, 0.3)
			at += Vector3.UP * minf(me.done_t, 1.5) * 0.25
	else:
		# Out of it, or never in it: slowly round the floor.
		_watch(dt, f)
		var o := watched
		var mid := o.pos if o else Vector3(0, 0, 7.1)
		if o and o.target:
			mid = mid.lerp(o.target.pos, 0.5)
			# From the side, or one of them would hide the other.
			var line := o.target.pos - o.pos
			var side := atan2(line.x, line.z) + PI * 0.5
			var there := absf(angle_difference(_round, side)) > PI * 0.5
			if _fresh:
				there = _room_for(mid, side + PI) > _room_for(mid, side)
			if there:
				side += PI
			_round = side if _fresh else lerp_angle(_round, side + sin(Net.now() * 0.31) * 0.45, 1.0 - exp(-dt * 0.9))
		_round -= _own.x * dt * 1.5
		at = _orbit(mid) + Vector3.UP * _own.y * 1.5
		to = mid + Vector3.UP * 1.1
		quick = 2.2
		fov = 54.0
	if inside():
		var p := Game.fight.xray.break_at()
		var out := Game.fight.xray.look_from()
		if _part == "nose" and is_instance_valid(_inside.person):
			p = _inside.part_at("nose")
			out = _inside.fwd() + Vector3(cos(_inside.yaw), 0.05, -sin(_inside.yaw)) * 0.8 * _side
		if p != Vector3.INF:
			# Cuts there and back: on the way it would go through somebody's head.
			var t := Net.now() - _inside_from
			if not _close:
				_close = true
				_fresh = true
			out.y = clampf(out.y, -0.15, 0.6)
			out = out.normalized()
			var close := (0.62 if _part.begins_with("leg") or _part == "ribs" else (0.72 if _part == "nose" else 0.50)) * _inside.size
			at = p + out.rotated(Vector3.UP, t * 0.28 - 0.2) * close * (1.0 + 0.16 * exp(-t * 5.0))
			to = p
			fov = 46.0
			quick = 26.0
	elif _inside:
		_inside = null
		_close = false
		_fresh = true
	at = _clear(to, at)
	# The bell has not gone yet: comes round from the side, low, and settles behind the shoulder.
	if f.phase == Fight.F.COUNT:
		_intro += dt
		var k := smoothstep(0.0, 1.0, clampf(_intro / 2.5, 0.0, 1.0))
		var one := me if me else watched
		var mid := one.pos.lerp(one.target.pos, 0.5) if one and one.target else Vector3(0, 0, 7.1)
		var a := yaw + lerpf(2.1, 0.0, k)
		var far := mid + Vector3(sin(a) * 2.4, lerpf(0.55, 1.5, k), cos(a) * 2.4)
		at = _clear(mid + Vector3.UP, far.lerp(at, smoothstep(0.55, 1.0, k)))
		to = (mid + Vector3.UP * lerpf(1.25, 1.2, k)).lerp(to, smoothstep(0.55, 1.0, k))
		quick = 30.0
	if _fresh:
		_at = at
		_to = to
		_fov = fov
		_fresh = false
	var s := 1.0 - exp(-dt * quick)
	_at = _at.lerp(at, s)
	_to = _to.lerp(to, 1.0 - exp(-dt * quick * 1.2))
	_fov = lerpf(_fov, fov, s)
	cam.aim(_at, _to, _fov, _at.distance_to(_to), inside())
	_out_of_the_way(dt, f, me)
	# Somebody has to hold a lamp, or half of it happens in the dark.
	var by := _at + Vector3.UP * 1.1 + cam.global_basis.x * (-1.3 * _side)
	Game.room.spotlight(by, _to, 0.0 if inside() else (0.8 if _hero else 0.55))


## Whoever stands between the camera and the two it is about, is hardly there.
func _out_of_the_way(dt: float, f: Fight, me: Fighter) -> void:
	var a := Vector2(_at.x, _at.z)
	var b := Vector2(_to.x, _to.z)
	var keep: Array[Person] = []
	if inside():
		keep.append(_inside.person)
	elif _hero:
		keep.append(_hero.person)
	elif not watching(f):
		keep.append(me.person)
		if me.target:
			keep.append(me.target.person)
	else:
		for x in f.pair():
			keep.append(x.person)
	var people: Array[Person] = []
	for x: Fighter in f.all.values():
		people.append(x.person)
	for l: Fight.Looker in f.lookers.values():
		people.append(l.person)
	for p in people:
		var q := Vector2(p.position.x, p.position.z)
		var near := Geometry2D.get_closest_point_to_segment(q, a, b)
		var hide := p not in keep and (near.distance_to(q) < 0.42 and near.distance_to(b) > 0.35 or a.distance_to(q) < 0.75)
		p.fade(move_toward(p.faded, 0.86 if hide else 0.0, dt * 6.0))


func _orbit(mid: Vector3) -> Vector3:
	return mid + Vector3(sin(_round) * 2.9, 1.7, cos(_round) * 2.6)


## How far one gets from there before there is a wall.
func _room_for(mid: Vector3, angle: float) -> float:
	var at := mid + Vector3(sin(angle) * 2.9, 1.7, cos(angle) * 2.6)
	return _clear(mid + Vector3.UP * 1.1, at).distance_to(mid)


## Where the camera would be, leaning so far round to one side.
func _from_side(mid: Vector3, gap: float, tall: float, lean: float) -> Vector3:
	var b := Basis.from_euler(Vector3(pitch + _own.y, yaw + lean + _own.x, 0))
	return mid + Vector3.UP * HIGH * tall + b * Vector3(0, 0, BACK + gap * 0.42)


## Not through the walls, nor through what stands along them.
func _clear(from: Vector3, at: Vector3) -> Vector3:
	at.x = clampf(at.x, -6.1, 6.1)
	at.z = clampf(at.z, 3.0, 10.3)
	at.y = clampf(at.y, 0.12, 3.2)
	for i in 8:
		var bad := false
		for d: Dictionary in Game.room.info.get("boxes", []):
			var c: Array = d["at"]
			var h: Array = d["half"]
			if absf(at.x - float(c[0])) < float(h[0]) + 0.12 and absf(at.y - float(c[1])) < float(h[1]) + 0.12 and absf(at.z - float(c[2])) < float(h[2]) + 0.12:
				bad = true
				break
		if not bad:
			break
		at = at.lerp(from, 0.14)
	return at
