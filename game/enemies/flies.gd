class_name Flies
extends FloorKind
## Bluebottles, three at a time. They do not fly somewhere, they are in one place and then in another. They see a bullet coming
## and are beside it by the time it gets there; then they need a moment before they can do that again. Shot, fire and bumpers
## they do not see coming. When the buzzing stops, one of them is sitting on the car.

## What is told to everybody: out of the way, until when it cannot do that again, and which way.
enum { DART }

const NEAR := Vector2(4.5, 9.0)        ## How far from the car they hang about...
const HIGH := Vector2(1.4, 3.6)        ## ...and how high over the ground: where the driver can see them.
const DASH := Vector2(0.17, 0.34)      ## Seconds from one place to the next...
const HANG := Vector2(0.10, 0.36)      ## ...and how long it stays there.
const QUICK := 27.0                    ## How fast they are close to the car...
const CHASE := 40.0                    ## ...and at the most. A car at full nitro is faster.
const ALONG := 0.85                    ## So much of the car's own speed they have even while they hang there.
const LAND := 24.0                     ## How fast one comes in to sit down. On a car that drives away: faster, but see above.
const TURNS := 1.5                     ## One at a time: seconds before the next one tries to sit down on the same car.
const SLIP := 0.17                     ## Out of the way: for so long...
const SLIP_PACE := 18.0                ## ...so fast.
const BLINK := Vector2(0.5, 0.8)       ## Seconds before it can do that again.
const SEES := 0.88                     ## So many of them it sees...
const POINT_BLANK := 4.0               ## ...unless the gun is as near as this.
const REST := 3.2                      ## Shaken off: seconds before it tries again.

var slipped := 0                       ## For tests: how often one of them was not there any more.
var _next: Dictionary[int, float] = {}
var _lean: Dictionary[int, Vector3] = {}
var _slips: Dictionary[int, Vector4] = {}      ## On the machine of whoever shot at it: which way it went, and when. The host's word takes a moment.
var _hums := Hums.new("fly_buzz_loop", 4)


func _init() -> void:
	own_way = true
	shakes = 0.2
	# On the roof, up the back, on the bonnet and up both doors.
	seats = [[Vector3(-0.08, 0.66, -0.78), 0.3, 0.1], [Vector3(0.1, 0.36, 0.08), -0.2, 1.0], [Vector3(0.05, 0.5, 0.5), PI + 0.4, 0.04],
		[Vector3(-0.02, 0.46, 0.12), -1.45, 0.95], [Vector3(0.02, 0.46, -0.06), 1.45, 0.95]]


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	match f.state:
		S.RISE:
			# Out of the dark, from above.
			f.pos.y = horde.data.height(f.pos.x, f.pos.z) + 9.0
			horde._go(f, S.MOVE)
			return true
		S.THROWN:
			if f.t < 0.45:
				return false
			f.vel *= 0.3
			_away(f, now, REST)
			return true
		S.DOWN:
			if f.t > 0.3:
				_away(f, now, REST)
			return true
	if f.rides >= 0 or f.frost > 0.0 or f.stun > 0.0:
		return false
	match f.state:
		S.WINDUP:
			f.vel = f.vel.lerp(_drift(f), 1.0 - exp(-14.0 * dt))
			_glide(f, dt)
			horde._face_target(f, dt)
			if now >= f.ready_at:
				horde._go(f, S.LEAP)
			return true
		S.LEAP:
			_come_in(f, dt, now)
			return true
		S.STRIKE:
			horde._go(f, S.MOVE)
		S.MOVE:
			return _about(f, dt, now)
	return true


func _away(f: Foe, now: float, rest: float) -> void:
	f.ready_at = now + rest
	f.due = 0.0
	f.beat = 0
	horde._go(f, S.MOVE)


## From place to place, all of them round the car and moving along with it.
func _about(f: Foe, dt: float, now: float) -> bool:
	if now < f.lunge_end:
		_glide(f, dt)                        # It has just seen a bullet.
		return true
	var c := horde._target(f, now)
	if c == null:
		return false
	var to := c.global_position - f.pos
	var way := flat(to)
	var d := way.length()
	if now > f.due:
		f.beat = 1 - clampi(f.beat, 0, 1)
		if f.beat == 1:
			_next_place(f, c, way, d, now)
		else:
			f.due = now + randf_range(HANG.x, HANG.y)
			if now >= f.ready_at and not horde.calm and d < 13.0 and absf(to.y) < 6.0 and now > _next.get(c.slot, -9.0) and c.riders.size() < Riders.room(c):
				_next[c.slot] = now + TURNS
				horde._wind(f, c, now, Horde.How.LEAP, f.def.windup)
				return true
	if f.beat == 1:
		var left := maxf(f.due - now, 0.05)
		var want := (c.global_position + f.goal + c.linear_velocity * left - f.pos) / left
		var pace := CHASE if d > 14.0 else clampf(c.speed_total() + 9.0, QUICK, CHASE)
		f.vel = f.vel.lerp(want.limit_length(pace * (0.45 if f.slow > 0.0 or f.stuck > 0.0 else 1.0)), 1.0 - exp(-24.0 * dt))
		if flat(f.vel).length() > 3.0:
			f.yaw = rotate_toward(f.yaw, atan2(-f.vel.x, -f.vel.z), 16.0 * dt)
	else:
		f.vel = f.vel.lerp(_drift(f), 1.0 - exp(-16.0 * dt))
		f.yaw = rotate_toward(f.yaw, atan2(-to.x, -to.z), 12.0 * dt)
	_glide(f, dt)
	return true


## They are where the car is, not where it was.
func _drift(f: Foe) -> Vector3:
	var c := Game.cars.get_car(f.target)
	return (Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * ALONG).limit_length(CHASE * 0.9) if c else Vector3.ZERO


func _next_place(f: Foe, c: Car, way: Vector2, d: float, now: float) -> void:
	if d > 22.0:
		# Still on its way. Round what is in between, not through it.
		var dir := way / d
		if horde._blocked_between(f.pos, c.global_position):
			var round_it := horde.flow.dir(f.pos.x, f.pos.z)
			dir = round_it if round_it != Vector2.ZERO else dir
		dir = dir.rotated(randf_range(-0.4, 0.4))
		var on := flat(f.pos) + dir * 12.0
		f.goal = Vector3(on.x, 0.0, on.y) - Vector3(c.global_position.x, 0.0, c.global_position.z)
		f.goal.y = randf_range(HIGH.x, HIGH.y) + 1.0
		f.due = now + 0.36
		return
	# Each of the three has its own side to come from, more or less.
	var out := Vector2.from_angle((f.id % 3) * TAU / 3.0 + now * 0.25 + randf_range(-0.9, 0.9))
	# Only not where the driver is looking from: there it would sit on his nose and he would not see anything else.
	var eye := flat(c.global_position - c.control.aim).normalized()
	if out.dot(eye) > 0.72:
		out = out.rotated(1.1 * (1.0 if eye.cross(out) > 0.0 else -1.0))
	var r := randf_range(NEAR.x, NEAR.y)
	f.goal = Vector3(out.x * r, randf_range(HIGH.x, HIGH.y), out.y * r)
	f.due = now + randf_range(DASH.x, DASH.y)


## Straight at it. Whoever is quicker than that gets away.
func _come_in(f: Foe, dt: float, now: float) -> void:
	var c := Game.cars.get_car(f.target)
	if c == null or not c.alive or f.t > 0.9 or horde.calm or f.pos.distance_squared_to(c.global_position) > 400.0:
		_away(f, now, f.def.cooldown * randf_range(0.8, 1.3))
		return
	var to := c.global_position + Vector3.UP * c.def.size.y * 0.7 - f.pos + c.linear_velocity * 0.06
	var pace := minf(LAND + c.speed_total() * 0.6, CHASE)
	f.vel = f.vel.lerp(to.normalized() * pace, 1.0 - exp(-14.0 * dt))
	f.yaw = rotate_toward(f.yaw, atan2(-to.x, -to.z), 16.0 * dt)
	_glide(f, dt)


func _glide(f: Foe, dt: float) -> void:
	var p := f.pos + f.vel * dt
	var data := horde.data
	if data.is_blocked(p.x, p.z) and p.y < data.height(p.x, p.z) + 5.0 and not data.is_blocked(f.pos.x, f.pos.z):
		# Like against a window.
		f.vel = Vector3(-f.vel.x, f.vel.y, -f.vel.z) * 0.6
		f.due = 0.0
		f.beat = 0
		p = f.pos + f.vel * dt
	p.x = clampf(p.x, -208.0, 208.0)
	p.z = clampf(p.z, -208.0, 208.0)
	p.y = maxf(p.y, data.height(p.x, p.z) + (0.3 if f.state == S.LEAP else 0.9))
	f.pos = p


## Host: this one has seen something coming.
func _slip(f: Foe, out: Vector3) -> void:
	var now := Net.now()
	slipped += 1
	f.vel = out * SLIP_PACE + _drift(f)
	f.lunge_end = now + SLIP
	f.beat = 1
	f.due = now + SLIP                       # Then it hangs there for a moment.
	folk.tell(f, DART, now + randf_range(BLINK.x, BLINK.y), out)


## Host: somebody's machine says that it was not there any more when he fired.
func asked(f: Foe, _what: int, p: Vector3) -> void:
	if f.state == S.MOVE and p.is_finite() and p.length_squared() > 0.1:
		_slip(f, p.normalized())


# --- Where the trigger is pulled -----------------------------------------------------------------------------------------------------

## A bullet is on its way, and these are in its way. Whoever sees it coming is not. On every machine, for every shot; only the one
## whose shot it is says so.
func slips(line: Array[Array], dir: Vector3, own: bool) -> void:
	var now := Net.now()
	for i in range(line.size() - 1, -1, -1):
		var f: Foe = line[i][1]
		if f.kind != self or f.state != S.MOVE or f.stun > 0.0 or f.frost > 0.0 or f.burn > 0.0 or now < f.blink_at or float(line[i][0]) < POINT_BLANK or randf() > SEES:
			continue
		line.remove_at(i)
		f.blink_at = now + BLINK.x
		if not own:
			continue
		var out := Vector3(-dir.z, 0.0, dir.x).normalized() * (1.0 if (f.id + int(now * 1.7)) % 2 == 0 else -1.0) + Vector3.UP * randf_range(-0.1, 0.4)
		out = out.normalized()
		if horde.multiplayer.is_server():
			_slip(f, out)
		else:
			_slips[f.id] = Vector4(out.x, out.y, out.z, now)
			folk.ask(f, DART, out)


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func told(f: Foe, what: int, at: float, _p: Vector3) -> void:
	if what == DART:
		f.blink_at = at
		Sfx.at("fly_dart", f.centre(), -2.0, randf_range(0.9, 1.15))


## No thud and no sparks. It simply sits there.
func seated(f: Foe, c: Car) -> bool:
	Sfx.at("fly_land", f.centre(), 2.0)
	if c.slot == Net.my_slot:
		Game.cam.shake(0.05)
	return true


func clip(f: Foe, speed: float, _dt: float) -> StringName:
	match f.state:
		S.MOVE, S.LEAP, S.WINDUP, S.RISE:
			f.rate = 1.8
			return &"run" if speed > 9.0 or f.state == S.LEAP else &"idle"
	return &""


func lie(f: Foe, xf: Transform3D, dt: float) -> Transform3D:
	if f.rides >= 0 or f.state == S.THROWN or f.state == S.DOWN:
		_lean.erase(f.id)
		return xf
	# It leans into every turn, and a turn lasts no longer than a blink.
	var v := Basis(Vector3.UP, f.show_yaw).inverse() * f.vel
	var want := Vector3(clampf(v.z * 0.026, -0.65, 0.65), 0.0, clampf(-v.x * 0.04, -0.95, 0.95))
	var lean: Vector3 = _lean.get(f.id, Vector3.ZERO)
	lean = lean.lerp(want, 1.0 - exp(-20.0 * dt))
	_lean[f.id] = lean
	xf.basis = xf.basis * Basis.from_euler(lean)
	xf.origin.y += sin(Net.now() * 11.0 + f.id) * 0.05
	if _slips.has(f.id):
		var s := _slips[f.id]
		var t := Net.now() - s.w
		if t > 0.6:
			_slips.erase(f.id)
		else:
			xf.origin += Vector3(s.x, s.y, s.z) * SLIP * SLIP_PACE * smoothstep(0.0, 0.12, t) * (1.0 - smoothstep(0.24, 0.58, t))
	return xf


func draw(_dt: float) -> void:
	_hums.share(folk, mine, 48.0, _buzz)


## As long as it flies it is heard. That one of them has stopped is what one has to listen for.
func _buzz(f: Foe) -> Vector2:
	if f.rides >= 0 or f.state == S.DOWN or f.frost > 0.0:
		return Vector2(0.0, 1.0)
	return Vector2(1.0, 0.88 + minf(f.vel.length(), 34.0) * 0.011 + (0.14 if f.state == S.WINDUP or f.state == S.LEAP else 0.0) + (f.id % 3) * 0.05)


func clear() -> void:
	_next.clear()
	_lean.clear()
	_slips.clear()
	_hums.quiet()
