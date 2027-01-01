class_name Soldiers
extends FloorKind
## Little green men. They come hopping in step, two by two. In sight of somebody they form a line across his way; one of them
## shouts, all raise their rifles, and a second later they fire at once, at where he will be if he changes nothing. Their
## lines follow him until a good half second before that, then they stay where they are. While they load they can be driven into,
## and then they fly a long way. They have never bent in their lives: they fall over like a board and get up like one. Fire
## makes them soft.

## What is told to everybody, man by man: he takes aim, at whom, and when he will fire. Then: he holds still, and what he is
## going to hit.
enum { AIMS, HOLDS }
enum Phase { MARCH, FORM, AIM, LOAD }

const MOST := 6                        ## Rifles in a squad. The one with the tube comes on top of that.
const TOGETHER := 14.0                 ## Whoever stands this close belongs together...
const JOIN := 26.0                     ## ...and what is left of a squad looks for another one this near.
const SIGHT := 38.0                    ## From here on they form a line...
const FAR := 48.0                      ## ...and up to here they go on firing...
const FAR_DARK := 36.0                 ## ...or here, when the lamp is out: they have no headlights.
const CLOSE := 13.0                    ## No nearer than this do they come of their own accord.
const ABREAST := 2.1                   ## From man to man in the line...
const COMB := 2.2                      ## ...and from shot to shot where they arrive.
const FORM_SECS := 1.7                 ## Longer than that nobody waits for the last one.
const AIM_SECS := 1.3                  ## From the shout to the volley...
const HOLD := 0.6                      ## ...of which for so long the lines stay where they are.
const LOAD_SECS := 1.5
const VOLLEYS := 2                     ## Then they come closer,
const STEP := 9.0                      ## by so much.
const SWING := 0.9                     ## Whoever drives round them by this much makes them turn the line.
const ARM := 2.3                       ## This close it is the bayonet...
const JAB := 0.24                      ## ...one after the other: six at the same moment would be the end of any car.
const TUBE := 0.8                      ## Seconds from lifting the tube to the rocket being out of it.
const ROCKET := 5.2                    ## How wide that goes off.
const SOFT := 2.0                      ## How much more fire does to them than to others...
const HOLLOW := 10.0                   ## ...and a car that drives into them. At full speed that is the end of a rifleman, whatever wave it is.
const MUZZLE := Vector3(0.188, 1.6, -1.1)
const TUBE_END := Vector3(0.188, 2.02, -0.46)
const HEEL := Vector3(0.0, 0.0, 0.3)   ## The edge of what they stand on. Over that they tip.
const BEAT := 1.36                     ## How fast they hop, all of them alike.

## Some who belong together, on the host.
class Squad:
	var id := 0
	var men: Array[Foe] = []             ## The first of them leads.
	var phase := Phase.MARCH
	var due := 0.0                       ## When this is over, whatever happens.
	var at := 0.0                        ## When they fire.
	var held := false
	var volleys := 0
	var jab := 0.0                       ## Not before then does the next one of them thrust.
	var front := Vector2(0.0, -1.0)      ## Where the line looks.
	var places: Dictionary[int, Vector2] = {}
	var sums: Dictionary[int, Vector3] = {}      ## What each of them is going to hit...
	var beside: Dictionary[int, float] = {}      ## ...and how far beside the others that is.

## One who has taken aim, as this machine sees it.
class Order:
	var at := 0.0
	var beside := 0.0
	var slot := -1
	var point := Vector3.INF             ## Not settled yet: he follows the car.

var volleys := 0                       ## For tests.
var shots := 0
var toys := ToyBodies.new()
var _squads: Dictionary[int, Squad] = {}
var _orders: Dictionary[int, Order] = {}
var _soft: Dictionary[int, float] = {}      ## How far each of them has melted. That stays.
var _next := 1
var _muster_t := 0.0


func _init() -> void:
	own_way = true
	burns = SOFT


static func _tube(f: Foe) -> bool:
	return f.def.id == "bazooka"


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	if f.burn > 0.0:
		f.slow = maxf(f.slow, 0.2)
	if f.frost > 0.0 or f.stun > 0.0 or (f.state != S.MOVE and f.state != S.AIM):
		return false
	var q: Squad = _squads.get(f.beat)
	var c := Game.cars.get_car(f.target)
	if q == null or c == null or not c.alive:
		if f.state == S.AIM:
			horde._go(f, S.MOVE)
		return false
	if f.state == S.AIM and q.phase != Phase.AIM:
		horde._go(f, S.MOVE)
	if now >= f.ready_at and now >= q.jab and not horde.calm:
		for o in Game.cars.alive_cars():
			if o.global_position.distance_squared_to(f.pos) < 36.0 and Horde.car_gap(o, f.pos + Vector3.UP * 0.9) < ARM:
				f.target = o.slot
				q.jab = now + JAB
				horde._wind(f, o, now, Horde.How.BLOW, 0.4)
				return true
	if f.state == S.AIM:
		f.vel = f.vel.move_toward(Vector3.ZERO, 40.0 * dt)
		var to: Vector3 = q.sums.get(f.id, c.global_position) - f.pos
		f.yaw = rotate_toward(f.yaw, atan2(-to.x, -to.z), 9.0 * dt)
	elif q.phase == Phase.MARCH:
		_march(f, q, c, dt)
	else:
		_to_place(f, q, dt)
	horde._step(f, dt)
	return true


func _march(f: Foe, q: Squad, c: Car, dt: float) -> void:
	var lead := q.men[0]
	if f == lead:
		var to := c.global_position - f.pos
		var way := flat(to)
		# He does not run away from the others.
		var lag := 0.0
		for o in q.men:
			lag += flat(o.pos - f.pos).length()
		lag /= q.men.size()
		horde._travel(f, dt, c, way, way.length(), to.y, f.def.speed * (0.55 if lag > 7.0 else 1.0), 0.0)
		return
	var i := q.men.find(f)
	var back := Vector2(sin(lead.yaw), cos(lead.yaw))
	var to := flat(lead.pos - f.pos) + back * ((i + 1) / 2) * 2.2 + Vector2(back.y, -back.x) * (1.1 if i % 2 == 0 else -1.1)
	if to.length() > 11.0 or lead.state != S.MOVE:
		var t := c.global_position - f.pos
		horde._travel(f, dt, c, flat(t), flat(t).length(), t.y, f.def.speed * 1.3, 0.0)
		return
	horde._wish(f, dt, (flat(lead.vel) + to * 2.2).limit_length(f.def.speed * 1.5))
	if to.length() < 0.8:
		f.yaw = rotate_toward(f.yaw, lead.yaw, 9.0 * dt)


func _to_place(f: Foe, q: Squad, dt: float) -> void:
	var to: Vector2 = q.places.get(f.id, flat(f.pos)) - flat(f.pos)
	var d := to.length()
	if d > 0.4:
		horde._wish(f, dt, to / d * minf(d * 6.0, f.def.speed * 1.6))
		return
	f.vel.x = move_toward(f.vel.x, 0.0, 50.0 * dt)
	f.vel.z = move_toward(f.vel.z, 0.0, 50.0 * dt)
	horde._face_target(f, dt)


## Who belongs to whom.
func _muster() -> void:
	for q: Squad in _squads.values():
		q.men = q.men.filter(func(f: Foe) -> bool: return f.alive and f.beat == q.id)
		if q.men.is_empty():
			_squads.erase(q.id)
	for f in mine:
		if f.alive and not _squads.has(f.beat):
			var q := _nearest(f, TOGETHER, 1)
			if q == null:
				q = Squad.new()
				q.id = _next
				_next += 1
				_squads[q.id] = q
			_enlist(f, q)
	for q: Squad in _squads.values():
		if q.men.size() < 3 and q.phase == Phase.MARCH:
			var other := _nearest(q.men[0], JOIN, q.men.size())
			if other:
				for f: Foe in q.men.duplicate():
					_enlist(f, other)
				q.men.clear()
				_squads.erase(q.id)


func _enlist(f: Foe, q: Squad) -> void:
	f.beat = q.id
	q.men.append(f)


## The nearest squad that still has room for so many.
func _nearest(f: Foe, r: float, many: int) -> Squad:
	var best: Squad = null
	for q: Squad in _squads.values():
		if q.id == f.beat or q.men.is_empty() or q.men.size() + many > MOST + 1 or (_tube(f) and q.men.any(_tube)):
			continue
		var d := flat(q.men[0].pos - f.pos).length()
		if d < r:
			r = d
			best = q
	return best


## Has both feet on the ground and all his wits.
static func _fit(f: Foe) -> bool:
	return f.alive and (f.state == S.MOVE or f.state == S.AIM) and f.burn <= 0.0 and f.stun <= 0.0 and f.frost <= 0.0


## What one of them would shout, if he had to say it all.
func _command(q: Squad, now: float) -> void:
	if q.men.is_empty():
		return
	if not _fit(q.men[0]):
		for i in range(1, q.men.size()):
			if _fit(q.men[i]):
				var f := q.men[i]
				q.men[i] = q.men[0]
				q.men[0] = f
				break
	var lead := q.men[0]
	var c := horde._target(lead, now) if q.phase != Phase.AIM else Game.cars.get_car(lead.target)
	if c == null or not c.alive:
		q.phase = Phase.MARCH
		return
	for f in q.men:
		f.target = c.slot
	var mid := Vector2.ZERO
	var n := 0
	for f in q.men:
		if _fit(f) and flat(f.pos - lead.pos).length() < 12.0:
			mid += flat(f.pos)
			n += 1
	if n == 0:
		return
	mid /= n
	var to := flat(c.global_position) - mid
	var d := to.length()
	var far := FAR_DARK if folk.dark else FAR
	# Those who are up first wait for the others: it is one volley.
	if (q.phase == Phase.MARCH or q.phase == Phase.FORM and now < q.due) and q.men.any(func(f: Foe) -> bool: return f.state == S.RISE):
		return
	match q.phase:
		Phase.MARCH:
			if d < minf(SIGHT, far) and _fit(lead) and _sees(lead, c):
				q.volleys = 0
				_line_up(q, mid, to / maxf(d, 0.1), now)
		Phase.FORM:
			var there := 0
			for f in q.men:
				if _fit(f) and _placed(q, f, 0.6):
					there += 1
			if there >= n or now > q.due:
				if horde.calm:
					q.due = now + 0.5
				elif d < far and _sees(lead, c):
					_take_aim(q, c, now)
				else:
					q.phase = Phase.MARCH
		Phase.AIM:
			if not q.held and now >= q.at - HOLD:
				_hold_still(q, c, now)
			if now >= q.at:
				_fire(q, c, now)
		Phase.LOAD:
			if now >= q.due:
				if d > far or not _sees(lead, c):
					q.phase = Phase.MARCH
				elif q.volleys >= VOLLEYS:
					q.volleys = 0
					_line_up(q, mid + to / d * clampf(d - CLOSE, 0.0, STEP), to / d, now)
				elif absf(q.front.angle_to(to)) > SWING:
					_line_up(q, mid, to / d, now)
				else:
					_take_aim(q, c, now)


func _sees(f: Foe, c: Car) -> bool:
	return absf(c.global_position.y - f.pos.y) < 14.0 and horde.clear_line(f.pos + Vector3.UP * f.tall * 0.95, c.middle())


static func _placed(q: Squad, f: Foe, near: float) -> bool:
	return q.places.has(f.id) and q.places[f.id].distance_to(flat(f.pos)) < near


## Shoulder to shoulder across his way, whoever has the tube at the end and a step behind.
func _line_up(q: Squad, mid: Vector2, front: Vector2, now: float) -> void:
	q.phase = Phase.FORM
	q.due = now + FORM_SECS
	q.front = front
	q.places.clear()
	var along := Vector2(-front.y, front.x)
	var row: Array[Foe] = q.men.filter(func(f: Foe) -> bool: return not _tube(f))
	# Nobody gets in anybody's way.
	row.sort_custom(func(a: Foe, b: Foe) -> bool: return flat(a.pos).dot(along) < flat(b.pos).dot(along))
	var with_tube: Array[Foe] = q.men.filter(_tube)
	row.append_array(with_tube)
	for i in row.size():
		var p := mid + along * (i - (row.size() - 1) * 0.5) * ABREAST - front * (1.3 if _tube(row[i]) else 0.0)
		for k in 4:
			if horde.flow.can_stand(p.x, p.y) and not horde.data.is_hole(p.x, p.y):
				break
			p = p.lerp(mid, 0.3)
		q.places[row[i].id] = p


func _take_aim(q: Squad, c: Car, now: float) -> void:
	var ready: Array[Foe] = q.men.filter(func(f: Foe) -> bool: return _fit(f) and f.state == S.MOVE and _placed(q, f, 3.5))
	if ready.is_empty():
		q.phase = Phase.MARCH
		return
	q.phase = Phase.AIM
	q.at = now + AIM_SECS
	q.held = false
	q.sums.clear()
	q.beside.clear()
	var along := Vector2(-q.front.y, q.front.x)
	ready.sort_custom(func(a: Foe, b: Foe) -> bool: return flat(a.pos).dot(along) < flat(b.pos).dot(along))
	# One of them always aims right at him: whoever does not move at all gets no gap to sit in.
	var rifles := ready.size() - (1 if ready.any(_tube) else 0)
	var middle := (rifles - 1) / 2 + (randi() % 2 if rifles % 2 == 0 else 0)
	var k := 0
	for i in ready.size():
		var f := ready[i]
		q.beside[f.id] = 0.0 if _tube(f) else (k - middle) * COMB
		k += 0 if _tube(f) else 1
		horde._go(f, S.AIM)
		folk.tell(f, AIMS, q.at, Vector3(q.beside[f.id], 1.0 if i == 0 else 0.0, c.slot))


## From here on nobody follows anybody any more.
func _hold_still(q: Squad, c: Car, now: float) -> void:
	q.held = true
	for f in q.men:
		if q.beside.has(f.id):
			q.sums[f.id] = _ahead(f, c, q.beside[f.id], q.at - now)
			folk.tell(f, HOLDS, q.at, q.sums[f.id])


func _fire(q: Squad, c: Car, now: float) -> void:
	q.phase = Phase.LOAD
	q.due = now + LOAD_SECS
	q.volleys += 1
	volleys += 1
	for f in q.men:
		if f.state != S.AIM or not _fit(f) or not q.sums.has(f.id):
			continue
		shots += 1
		var turn := Basis(Vector3.UP, f.yaw)
		var p := q.sums[f.id]
		if _tube(f):
			horde._lob(f, Horde.KIND_ROCKET, f.pos + turn * TUBE_END * f.size, p, _flight(f, p), f.def.dmg, ROCKET, now)
		else:
			horde._shoot(f, Horde.KIND_BULLET, f.pos + turn * MUZZLE * f.size, p, 0.0, now)
		f.ready_at = maxf(f.ready_at, now + 0.4)


static func _flight(f: Foe, p: Vector3) -> float:
	return clampf(0.55 + p.distance_to(f.pos) * 0.022, 0.7, 1.5)


## Where this car is going to be by the time it gets there, if its driver changes nothing.
func _ahead(f: Foe, c: Car, beside: float, secs: float) -> Vector3:
	var from := f.pos if horde.multiplayer.is_server() else f.show
	var v := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
	var here := c.global_position
	var p := here + v * secs
	if _tube(f):
		p = here + v * (secs + _flight(f, p)) * 0.95
		beside = 0.0
	else:
		for i in 2:
			p = here + v * (secs + p.distance_to(from) / f.def.shot_speed)
		var way := flat(p - from).normalized()
		p += Vector3(-way.y, 0.0, way.x) * beside
	var ground := horde.data.height(clampf(p.x, -210.0, 210.0), clampf(p.z, -210.0, 210.0))
	p.y = ground if absf(ground - here.y) < 6.0 else here.y
	return p if _tube(f) else p + Vector3.UP * c.def.size.y * 0.5


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func told(f: Foe, what: int, at: float, p: Vector3) -> void:
	if what == AIMS:
		var o := Order.new()
		o.at = at
		o.beside = p.x
		o.slot = roundi(p.z)
		_orders[f.id] = o
		if p.y > 0.5:
			Sfx.at("toy_soldier_shout", f.centre(), 5.0)
			Sfx.at("rifles_up", f.centre())
	elif _orders.has(f.id):
		_orders[f.id].point = p


func tick(dt: float) -> void:
	for f in mine:
		if f.burn > 0.0:
			_soft[f.id] = minf(_soft.get(f.id, 0.0) + dt * 0.5, 0.65)
	if not horde.multiplayer.is_server():
		return
	_muster_t -= dt
	if _muster_t < 0.0:
		_muster_t = 0.25
		_muster()
	var now := Net.now()
	for q: Squad in _squads.values():
		_command(q, now)


func worth(_f: Foe, flags: int, _dir: Vector3) -> float:
	return HOLLOW if flags & Foe.RAM else 1.0


## Their lines. They follow somebody, and then they stop doing that: this is the moment to be somewhere else.
func draw(_dt: float) -> void:
	var now := Net.now()
	for id: int in _orders.keys():
		var o := _orders[id]
		var f: Foe = horde.foes.get(id)
		if f == null or not f.alive or f.doomed > 0.0 or now > o.at + 2.0:
			_orders.erase(id)
			continue
		if now >= o.at or f.state != S.AIM or f.burn > 0.0 or f.frost > 0.0 or f.stun > 0.0 or _tube(f):
			continue
		var held := o.point != Vector3.INF
		var c := Game.cars.get_car(o.slot)
		if not held and c == null:
			continue
		var to := o.point if held else _ahead(f, c, o.beside, maxf(o.at - now, HOLD))
		var from := f.show + Basis(Vector3.UP, f.show_yaw) * MUZZLE * f.size
		var up := clampf((o.at - now - AIM_SECS + 0.3) / -0.2, 0.0, 1.0)       # The rifle has to be up first.
		var d := (to - from).normalized()
		var k := (0.95 if held else 0.34) * up
		var red := Color(1.0, 0.13, 0.05, 0.0)
		Game.trails.strip(from, to + d * 2.0, d, d, 0.016, 0.03, k, k * 0.55, red)
		Game.trails.dot(to, 0.5 if held else 0.3, red * k)


func clip(f: Foe, speed: float, _dt: float) -> StringName:
	match f.state:
		S.RISE, S.THROWN, S.DOWN:
			f.rate = 0.0                       # As stiff as he came out of the mould.
			f.anim_t = 0.0
			return &"idle"
		S.MOVE, S.AIM:
			var o: Order = _orders.get(f.id)
			var t := Net.now() - o.at if o else -9.0
			f.rate = 0.0
			if o and _tube(f) and t > -TUBE and t < 1.7 - TUBE:
				f.anim_t = t + TUBE
				return &"throw"
			if o and not _tube(f) and t >= 0.0 and t < 0.53:
				f.anim_t = t + 0.033
				return &"shoot"
			if f.state == S.AIM:
				f.rate = 1.0
				return &"aim"
			if speed > 1.5:
				f.anim_t = Net.now() * BEAT        # In step.
				return &"run"
	return &""


func lie(f: Foe, xf: Transform3D, _dt: float) -> Transform3D:
	var tip := 0.0                         # How far he has tipped over backwards.
	match f.state:
		S.RISE:
			# Somebody has left them lying about. Now they get up, all in one piece.
			var k := f.t / Horde.RISE_SECS
			tip = PI * 0.5 * (1.0 - smoothstep(0.42, 0.8, k)) + 0.16 * sin((k - 0.8) * 34.0) * maxf(1.0 - k, 0.0) * 4.0 * float(k > 0.8)
			xf.origin.y -= 0.45 * (1.0 - smoothstep(0.0, 0.2, k))
			tip += sin(f.t * 40.0 + f.id) * 0.05 * smoothstep(0.2, 0.4, k) * (1.0 - smoothstep(0.42, 0.5, k))
		S.THROWN:
			# Head over heels about his middle.
			var axis := Vector3(cos(f.id * 2.4), 0.35 * sin(f.id * 5.1), sin(f.id * 2.4)).normalized()
			var b := Basis(axis, f.t * (8.0 + f.id % 5)) * Basis(Vector3.UP, f.show_yaw)
			f.hang.basis = b
			var mid := Vector3.UP * 0.9 * f.size
			return _sag(f, Transform3D(b, f.show + mid - b * mid))
		S.DOWN:
			var k := f.t / 0.75
			tip = PI * 0.5 * (1.0 - smoothstep(0.45, 0.85, k)) + 0.15 * sin((k - 0.85) * 40.0) * float(k > 0.85) * (1.0 - k) * 5.0
			var flat_out := _tip(f, Transform3D(Basis(Vector3.UP, f.show_yaw), f.show), tip)
			var in_time := smoothstep(0.0, 0.16, k)
			if in_time < 1.0:
				flat_out.basis = Basis(f.hang.basis.get_rotation_quaternion().slerp(flat_out.basis.get_rotation_quaternion(), in_time))
			return _sag(f, flat_out)
	if tip != 0.0:
		xf = _tip(f, xf, tip)
	return _sag(f, xf)


## Over his heels and onto his back.
static func _tip(f: Foe, xf: Transform3D, a: float) -> Transform3D:
	var r := Basis(Vector3.RIGHT, a)
	var heel := HEEL * f.size
	return Transform3D(xf.basis * r, xf.origin + xf.basis * (heel - r * heel) + Vector3.UP * maxf(sin(a), 0.0) * 0.05)


## What has been in a fire does not get straight again.
func _sag(f: Foe, xf: Transform3D) -> Transform3D:
	var k: float = _soft.get(f.id, 0.0)
	if k <= 0.0:
		return xf
	return Transform3D(ToyBodies.sagged(xf.basis, k, f.id), xf.origin)


func fell(f: Foe, flags: int, dir: Vector3, power: float) -> bool:
	_orders.erase(f.id)
	var burnt := f.burn > 0.0 and flags & Foe.DOT != 0
	var soft: float = _soft.get(f.id, 0.0)
	_soft.erase(f.id)
	if f.frost > 0.0 or flags & Foe.FREEZE:
		Sfx.at("shatter_ice", f.centre())
		Game.vfx.ice(f.centre(), 14)
	if burnt and f.state != S.THROWN:
		toys.melt(f, soft)
	elif f.frost > 0.0 or flags & (Foe.BLAST | Foe.EXECUTE | Foe.FREEZE) and power >= 15.0:
		toys.shatter(f, dir, power)
	else:
		toys.knock(f, flags, dir, power, soft)
	return true


func bodies(dt: float, eye: Vector3, look: Vector3) -> void:
	toys.run(horde.data, dt, eye, look)


func clear() -> void:
	_squads.clear()
	_orders.clear()
	_soft.clear()
	toys.clear()
