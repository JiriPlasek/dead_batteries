class_name Spiders
extends FloorKind
## They come down on a thread, hang there head first and look at you. Whoever drives by under one has it on top of him a
## second later, in the place that is marked. It can be shot off its thread: then it lies on its back for a while. On the
## ground they run and stop, and jump from twelve metres. Whoever is hit drags a web behind him until it tears.

## What is told to everybody: it lets go, when, and where it comes down.
enum { DROP }

const HIGH := 4.3                      ## So high above the ground it waits: where whoever drives up to it looks it in the face...
const LOW_CEILING := 9.0               ## ...and there has to be this much room,
const CEILING := 34.0                  ## at most this much: beyond that nobody can see where the thread goes.
const SINK := 16.0                     ## How fast it comes down to there.
const NEAR := Vector2(10.0, 27.0)      ## Where it comes down, seen from where a car is going to be.
const APART := 5.0                     ## Not all of them in the same place.
const UNDER := 7.0                     ## Whoever is going to be this close to the foot of its thread is dropped on...
const FROM := 16.0                     ## ...as soon as it is no higher up than this. From up there one has longer to get away.
const TENSE := 0.5                     ## It pulls itself together first: that, and the fall, is all the warning there is.
const FALL := 11.0                     ## Half of what things fall with here.
const WIDE := 1.7                      ## So close to the bodywork is a hit...
const MARK := 1.9                      ## ...and this is what is painted on the ground.
const TURN_EACH := 0.45                ## One at a time: seconds until the next one lets go over the same car,
const JUMP_EACH := 0.6                 ## or jumps at it.
const PATIENCE := Vector2(5.0, 7.5)    ## Then it comes down to look for somebody.
const AT_ONCE := 0.2                   ## So much of its health in one go, and it falls off its thread...
const IN_ALL := 0.4                    ## ...or so much in all.
const ON_BACK := 1.7                   ## How long it lies on its back after that...
const TURN := 0.26                     ## ...of which this is getting up.
const BACK_HIGH := 1.0
const LEAP := 12.0                     ## How far it jumps...
const PACE := 19.0                     ## ...and how fast.
const WEB := 3.0                       ## Seconds until the web has worn off by itself.

## One thread, and whoever hangs on it, as this machine sees it.
class Line:
	var id := 0
	var foot := Vector3.ZERO             ## Where it would touch the ground.
	var top := Vector3.ZERO              ## What it is fixed to.
	var tail := Vector3.ZERO             ## Its lower end.
	var loose := 0.0                     ## Seconds since somebody let go of it.
	var go := 0.0                        ## When he does that. 0: not yet.
	var land := 0.0                      ## When he hits the ground, and where.
	var from := Vector3.ZERO
	var to := Vector3.ZERO
	var judged := false
	var struck: Dictionary[int, bool] = {}   ## Cars of mine it has hit on the way down.
	var hp := 0.0                        ## Host: what he had when he came, and a moment ago.
	var last := 0.0
	var patience := 6.0
	var down := false                    ## He has had enough of waiting.

var drops := 0                         ## For tests.
var hits := 0
var shot_down := 0
var _lines: Dictionary[int, Line] = {}
var _slack: Array[Line] = []
var _over: Dictionary[int, float] = {}   ## Per car: when the next one may let go over it...
var _next: Dictionary[int, float] = {}   ## ...or jump at it.
var _ray := PhysicsRayQueryParameters3D.new()
var _webs: Dictionary[int, Web] = {}     ## Per car.
var _told := 0                         ## How often somebody here has been told how to get rid of one.


func _init() -> void:
	own_way = true
	_ray.collision_mask = 1


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	match f.state:
		S.RISE:
			_come(f, now)
			return true
		S.HANG:
			_wait(f, dt, now)
			return true
		S.DOWN:
			if f.back:
				f.back = false
				f.vel *= 0.4
				horde._go(f, S.FLAT)
				return true
		S.FLAT:
			f.vel = f.vel.move_toward(Vector3.ZERO, 16.0 * dt)
			if f.vel != Vector3.ZERO:
				horde._step(f, dt)
			if f.t > ON_BACK:
				f.ready_at = now + 0.6
				horde._go(f, S.MOVE)
			return true
	if f.frost > 0.0 or f.stun > 0.0:
		return false
	match f.state:
		S.STRIKE:
			f.vel = f.vel.move_toward(Vector3.ZERO, 30.0 * dt)
			horde._step(f, dt)
			if f.t > 0.6:
				horde._go(f, S.MOVE)
			return true
		S.WINDUP:
			f.vel = f.vel.move_toward(Vector3.ZERO, 40.0 * dt)
			horde._face_target(f, dt)
			horde._step(f, dt)
			if now >= f.ready_at:
				var c := Game.cars.get_car(f.target)
				f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)
				if c and c.alive:
					spring(f, c, PACE)
				else:
					horde._go(f, S.MOVE)
			return true
		S.MOVE:
			return _move(f, dt, now)
	return false


## A place above which there is something to hang from, not far from where somebody is going to be.
func _come(f: Foe, now: float) -> void:
	var c := horde._target(f, now)
	var best := Vector3.INF
	for i in 10:
		var p := f.pos
		if c and i < 9:
			p = horde.spot_near(c.global_position + Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * 2.4, NEAR.x, NEAR.y)
		if p == Vector3.INF or _lines.values().any(func(l: Line) -> bool: return l.id != f.id and flat(l.foot - p).length() < APART):
			continue
		if _over_head(p) - p.y > LOW_CEILING:
			best = p
			break
	if best == Vector3.INF:
		horde._go(f, S.MOVE)                 # Nothing to hang from anywhere. So it walks.
		return
	_let_slack(f.id)
	var l := _thread(f, best)
	f.pos = l.top + Vector3.DOWN * 1.2
	f.show = f.pos
	f.snaps.clear()
	f.vel = Vector3(randf_range(-1.0, 1.0), 0.0, randf_range(-1.0, 1.0))
	f.goal = best
	l.hp = f.hp
	l.last = f.hp
	l.patience = randf_range(PATIENCE.x, PATIENCE.y)
	horde._go(f, S.HANG)


func _wait(f: Foe, dt: float, now: float) -> void:
	var l: Line = _lines.get(f.id)
	if l == null:
		return
	if l.go > 0.0:
		if now >= l.land:
			f.pos = l.to
			f.vel = Vector3.ZERO
			f.last_try = l.to
			f.stuck_t = 0.0
			f.ready_at = now + f.def.cooldown * randf_range(0.6, 1.0)
			horde._go(f, S.STRIKE)
			return
		if now > l.go:
			f.pos = _falling(l, now)           # For those who come in just now and have not been told.
			return
	if f.frost > 0.0 or f.stun > 0.0 or f.burn > 0.0 or l.last - f.hp > f.max_hp * AT_ONCE or l.hp - f.hp > f.max_hp * IN_ALL:
		shot_down += 1
		horde.throw(f, f.vel * 0.5)
		return
	l.last = f.hp
	if l.go > 0.0:
		return
	# It swings, and whatever hits it makes it swing more.
	var ground := horde.data.height(l.foot.x, l.foot.z)
	var off := flat(f.pos - l.foot)
	f.vel.x = clampf((f.vel.x - off.x * 0.9 * dt) * (1.0 - 0.45 * dt), -4.0, 4.0)
	f.vel.z = clampf((f.vel.z - off.y * 0.9 * dt) * (1.0 - 0.45 * dt), -4.0, 4.0)
	var want := ground + (0.0 if l.down else HIGH)
	f.vel.y = clampf((want - f.pos.y) * 2.4, -SINK, 6.0)
	if l.down:
		f.vel.y = -7.0
	f.pos += f.vel * dt
	var c := Game.cars.nearest_alive(f.pos)
	if c:
		f.target = c.slot
		f.yaw = rotate_toward(f.yaw, atan2(-(c.global_position.x - f.pos.x), -(c.global_position.z - f.pos.z)), 1.3 * dt)
	if l.down:
		if f.pos.y <= ground + 0.1:
			f.pos = horde.data.on_ground(f.pos.x, f.pos.z)
			f.vel = Vector3.ZERO
			f.last_try = f.pos
			f.ready_at = now + 0.5
			horde._go(f, S.MOVE)
		return
	if horde.calm:
		return
	if f.pos.y - ground < FROM and _drops(f, l, now):
		return
	if f.t > l.patience:
		if c and flat(c.global_position - l.foot).length() > 45.0:
			horde.come_up(f, horde.data.on_ground(l.foot.x, l.foot.z))      # Up again, and down somewhere else.
		else:
			l.down = true


## Is somebody going to be under it by the time it is down there?
func _drops(f: Foe, l: Line, now: float) -> bool:
	var secs := TENSE + sqrt(maxf(f.pos.y - l.foot.y, 0.5) / FALL)
	for c in Game.cars.alive_cars():
		if c.safe > 0.0 or now < _over.get(c.slot, -9.0):
			continue
		var p := c.global_position + c.linear_velocity * secs * 1.04      # Rather on the bonnet than on the boot.
		if flat(p - l.foot).length() > UNDER or absf(horde.data.height(p.x, p.z) - l.foot.y) > 3.0 or absf(c.global_position.y - l.foot.y) > 4.0:
			continue
		if horde.data.is_blocked(p.x, p.z) or horde.data.is_hole(p.x, p.z) or not horde.flow.can_stand(p.x, p.z):
			continue
		p = horde.data.on_ground(p.x, p.z)
		if not horde.clear_line(f.pos, p + Vector3.UP * 1.2):
			continue
		_over[c.slot] = now + TURN_EACH
		drops += 1
		f.yaw = atan2(-(p.x - f.pos.x), -(p.z - f.pos.z)) if flat(p - f.pos).length() > 1.0 else f.yaw
		folk.tell(f, DROP, now + TENSE, p)
		return true
	return false


## On the ground: it runs, stops as if it had been switched off, runs again, goes round you, and jumps.
func _move(f: Foe, dt: float, now: float) -> bool:
	var c := horde._target(f, now)
	if c == null:
		return false
	var to := c.global_position - f.pos
	var way := flat(to)
	var d := way.length()
	var open := d < 24.0 and absf(to.y) < 6.0 and not horde._blocked_between(f.pos, c.global_position)
	if open and now >= f.ready_at and not horde.calm and d < LEAP and d > 2.0 and now > _next.get(c.slot, -9.0):
		_next[c.slot] = now + JUMP_EACH
		horde._wind(f, c, now, Horde.How.LEAP, f.def.windup)
		return true
	if now > f.due:
		f.beat = 1 - clampi(f.beat, 0, 1)
		f.due = now + (randf_range(0.5, 1.0) if f.beat == 1 else randf_range(0.22, 0.6))
		f.veer = randf_range(-0.5, 0.5)
		if randf() < 0.3:
			f.side = -f.side
	if f.beat == 0 and d < 40.0:
		f.vel.x = move_toward(f.vel.x, 0.0, 70.0 * dt)
		f.vel.z = move_toward(f.vel.z, 0.0, 70.0 * dt)
		horde._face_target(f, dt)
	elif open and d < LEAP - 1.0:
		var out := way / maxf(d, 0.1)
		horde._wish(f, dt, (Vector2(-out.y, out.x) * f.side - out * clampf((9.0 - d) * 0.3, -0.6, 1.0)).normalized() * f.def.speed * 0.85)
	else:
		horde._travel(f, dt, c, way, d, to.y, f.def.speed, f.veer * clampf((d - 6.0) / 14.0, 0.0, 1.0))
	horde._step(f, dt)
	return true


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func told(f: Foe, what: int, at: float, p: Vector3) -> void:
	if what != DROP:
		return
	var l: Line = _lines.get(f.id)
	if l == null:
		l = _thread(f, f.show)
	l.go = at
	l.from = f.pos if horde.multiplayer.is_server() else f.show
	l.to = p
	l.land = at + sqrt(maxf(l.from.y - p.y, 0.3) / FALL)
	l.judged = false
	Game.vfx.warn(p, MARK, l.land - Net.now())
	Sfx.at("spider_drop" if Sfx.has("spider_drop") else "spider_growl", f.centre(), 3.0, 1.0 if Sfx.has("spider_drop") else 1.3)


func worth(f: Foe, _flags: int, _dir: Vector3) -> float:
	return 1.5 if f.state == S.FLAT else 1.0


func tick(_dt: float) -> void:
	var now := Net.now()
	for f in mine:
		if f.state != S.HANG or not f.alive:
			continue
		var l: Line = _lines.get(f.id)
		if l and l.go <= 0.0 and flat(f.show - l.foot).length() > 9.0:
			_let_slack(f.id)                    # It has gone up and come down again elsewhere.
			l = null
		if l == null:
			_thread(f, f.show)
	for id: int in _lines.keys():
		var l := _lines[id]
		var f: Foe = horde.foes.get(id)
		var there := f != null and f.alive and f.doomed <= 0.0
		if there and l.go > 0.0:
			if (f.state != S.HANG and f.state != S.STRIKE) or f.stun > 0.0 or f.frost > 0.0:
				if not l.judged and now < l.land:
					Game.vfx.unwarn(l.to)
				l.judged = true
			elif not l.judged and now >= l.land:
				l.judged = true
				_lands(l, f)
			elif not l.judged and now > l.go:
				_on_top(l, f, _falling(l, now) + Vector3.UP * 0.6, 0.7)
			if now < l.land + 0.6 and (f.state == S.HANG or f.state == S.STRIKE):
				continue
		elif there and f.state == S.HANG:
			continue
		if there and f.state == S.THROWN:
			if horde.multiplayer.is_server():
				f.back = true                    # That is how it is going to land.
			Sfx.at("spider_yelp", f.centre())
		_let_slack(id)


func _lands(l: Line, f: Foe) -> void:
	Game.vfx.shock(l.to, 3.4, Color(0.75, 0.72, 0.65, 0.7), 0.35)
	for i in 6:
		Game.vfx.dust(l.to + Vector3(randf_range(-1.0, 1.0), 0.2, randf_range(-1.0, 1.0)), Vector3(randf_range(-3.0, 3.0), 1.0, randf_range(-3.0, 3.0)), 0.9, 0.4, 0.6)
	Sfx.at("body_fall", l.to, 4.0, 0.9)
	f.show = l.to
	_on_top(l, f, l.to + Vector3.UP * 0.4, WIDE)


func _on_top(l: Line, f: Foe, p: Vector3, near: float) -> void:
	for c in Game.cars.alive_cars():
		if c.mine and not l.struck.has(c.slot) and Horde.car_gap(c, p) < near:
			l.struck[c.slot] = true
			horde._land(f, c, 3.5)


## Whoever falls on top of a car is not run over by it.
func solid(f: Foe) -> bool:
	var l: Line = _lines.get(f.id)
	return l == null or l.go <= 0.0 or l.judged or f.state != S.HANG


## It has hit this car, from above or in a jump: now that hangs in its web.
func landed(_f: Foe, c: Car) -> void:
	hits += 1
	c.webbed = WEB
	Sfx.at("web_hit", c.global_position, 3.0)
	if c.slot == Net.my_slot and Game.hud:
		_told += 1
		if _told < 4:
			Game.hud.word(c.global_position + Vector3.UP * 3.0, "WEBBED UP: NITRO OR A FLIP TEARS IT!", Web.SILK * 2.0)


func clip(f: Foe, _speed: float, _dt: float) -> StringName:
	match f.state:
		S.HANG:
			var l: Line = _lines.get(f.id)
			var now := Net.now()
			if l and l.go > 0.0:
				if now >= l.go:
					f.show = _falling(l, now)
					f.rate = 0.95 / maxf(l.land - l.go, 0.3)
					return &"jump"
				# Together with its legs it pulls itself up a little.
				f.show = l.from + Vector3.UP * 0.5 * sin(clampf(1.0 - (l.go - now) / TENSE, 0.0, 1.0) * PI)
				f.rate = 4.0
				return &"idle"
			f.rate = 0.8
			return &"idle"
		S.STRIKE:
			var l: Line = _lines.get(f.id)
			if l and Net.now() < l.land + 0.5:
				f.show = l.to
				f.rate = 1.1
				return &"jump"
		S.FLAT:
			f.rate = 1.2 + 0.8 * sin(f.t * 4.0 + f.id)
			return &"run"
	return &""


func lie(f: Foe, xf: Transform3D, _dt: float) -> Transform3D:
	match f.state:
		S.RISE:
			xf.origin.y -= 90.0                # Not here yet.
		S.HANG:
			# Head first, about the middle of its body.
			var l: Line = _lines.get(f.id)
			var k := 1.0
			var lean := Quaternion.IDENTITY
			if l:
				if l.go > 0.0:
					k = 1.0 - smoothstep(0.05, 0.55, (Net.now() - l.go) / maxf(l.land - l.go, 0.1))
				else:
					k = smoothstep(0.1, 2.0, f.show.y - l.foot.y)
					var up := (l.top - f.centre()).normalized()
					lean = Quaternion(Vector3.UP, up) if up.y > 0.2 else lean
			var mid := Vector3(0.0, 0.635, 0.0) * f.size
			var at := xf.origin + mid
			xf.basis = Basis(lean) * xf.basis * Basis(Vector3.RIGHT, -PI * 0.5 * k)
			xf.origin = at - xf.basis * mid
			f.hang = xf
		S.FLAT:
			var over := smoothstep(0.0, 1.0, clampf((f.t - (ON_BACK - TURN)) / TURN, 0.0, 1.0))
			var roll := PI * (1.0 - over) + sin(f.t * 9.0 + f.id) * 0.12 * (1.0 - over)
			xf.basis = xf.basis * Basis(Vector3.UP, sin(f.t * 1.5 + f.id) * 0.4 * (1.0 - over)) * Basis(Vector3.BACK, roll)
			xf.origin.y += (BACK_HIGH * 0.5 * (1.0 - cos(roll)) + sin(over * PI) * 0.6) * f.size
	return xf


func draw(dt: float) -> void:
	_threads(dt)
	for c: Car in Game.cars.all.values():
		var w: Web = _webs.get(c.slot)
		if w and (w.car != c or not w.whole()):
			_webs.erase(c.slot)                 # A new car for a new act.
			w = null
		if c.webbed > 0.0 and c.alive:
			if w == null:
				w = Web.make(c, Game.cars.visuals[c.slot])
				_webs[c.slot] = w
			# What is left of it only its driver knows. The others see that there still is something.
			w.draw(dt, c.webbed / WEB if c.mine else maxf(1.0 - w.age / WEB, 0.35))
		elif w:
			w.tear()
			_webs.erase(c.slot)


func _threads(dt: float) -> void:
	var now := Net.now()
	var t := Game.trails
	for l: Line in _lines.values():
		var f: Foe = horde.foes.get(l.id)
		if f and f.state == S.HANG and (l.go <= 0.0 or now < l.go):
			l.tail = f.show + Vector3.UP * (f.chest + 0.9 * f.size)
			var d := (l.top - l.tail) / 4.0
			for i in 4:
				var a := l.tail + d * i
				# Something runs up and down it all the time, or nobody would see it.
				var ka := 0.5 + 0.35 * sin(a.y * 0.9 - now * 3.0 + l.id)
				var kb := 0.5 + 0.35 * sin((a.y + d.y) * 0.9 - now * 3.0 + l.id)
				t.strip(a, a + d, d, d, 0.028, 0.028, ka, kb, Web.SILK)
		elif l.loose == 0.0 and l.go > 0.0:
			_let_loose(l)
	for i in range(_slack.size() - 1, -1, -1):
		var l := _slack[i]
		l.loose += dt
		var k := l.loose / 0.9
		if k >= 1.0:
			_slack.remove_at(i)
			continue
		# It jumps back up like a rubber band.
		var low := l.tail.lerp(l.top, k * k * 0.9)
		var d := (l.top - low) / 6.0
		var a := low
		for j in 6:
			var u := (j + 1) / 6.0
			var b := low + d * (j + 1) + Vector3(sin(u * 11.0 + l.loose * 26.0), 0.0, cos(u * 8.0 - l.loose * 21.0)) * 0.5 * (1.0 - u) * (1.0 - k * 0.5)
			t.strip(a, b, b - a, b - a, 0.028, 0.028, 0.8 * (1.0 - k), 0.8 * (1.0 - k), Web.SILK)
			a = b


func clear() -> void:
	_lines.clear()
	_slack.clear()
	_over.clear()
	_next.clear()
	for w: Web in _webs.values():
		w.drop()
	_webs.clear()


## How high whatever is above this place is.
func _over_head(p: Vector3) -> float:
	_ray.from = p + Vector3.UP * 1.5
	_ray.to = p + Vector3.UP * CEILING
	var hit := horde.get_world_3d().direct_space_state.intersect_ray(_ray)
	return _ray.to.y if hit.is_empty() else (hit["position"] as Vector3).y


func _thread(f: Foe, at: Vector3) -> Line:
	var l := Line.new()
	l.id = f.id
	l.foot = horde.data.on_ground(at.x, at.z)
	l.top = Vector3(at.x, _over_head(l.foot), at.z)
	l.tail = l.top
	_lines[f.id] = l
	Sfx.at("spider_thread", f.centre(), 2.0)
	return l


## Nobody hangs on this one any more.
func _let_slack(id: int) -> void:
	var l: Line = _lines.get(id)
	if l:
		_lines.erase(id)
		if l.loose == 0.0:
			_let_loose(l)


func _let_loose(l: Line) -> void:
	l.loose = 0.001
	_slack.append(l)


static func _falling(l: Line, now: float) -> Vector3:
	var t := maxf(now - l.go, 0.0)
	var k := clampf(t / maxf(l.land - l.go, 0.01), 0.0, 1.0)
	return Vector3(lerpf(l.from.x, l.to.x, k), maxf(l.from.y - FALL * t * t, l.to.y), lerpf(l.from.z, l.to.z, k))
