class_name Roaches
extends FloorKind
## The crowd of The Floor. They run, stop dead, and run again, nearly all of them at the same moment: that is what one hears.
## Close by they jump and climb onto the car. Who is run over and not dead lies on its back, legs in the air, and gets up again:
## once. The second time it is cracked already. They are afraid of the light when it goes on, and of nothing while it is off.

const BEAT := 1.75                     ## Seconds from one start to the next...
const DUTY := 0.64                     ## ...and the share of them in which they run.
const BEAT_DARK := 1.9
const DUTY_DARK := 0.86
const BOLD := 1.18                     ## In the dark: so much faster.
const JUMP := 17.0                     ## How fast they are in the air, along the ground...
const LEAD := Vector2(0.5, 1.0)        ## ...and how well they judge where the car will be by then. The faster it is, the more of them miss.
const AHEAD := 0.55                    ## They crouch for whoever will be near them so many seconds from now, not for whoever is.
const FAR_JUMP := 1.4                  ## In the dark they jump from so much further away.
const OVER := 15.0                     ## A push as hard as this puts it on its back: a car at 14 m/s.
const HARD := 3                        ## One in so many survives it even if it should not...
const LEFT := 0.45                     ## ...with so much of its health.
const ON_BACK := 2.0                   ## For so many seconds it kicks.
const SOFT := 2.0                      ## The other side of it is not made of the same stuff...
const SHELL := 2.0                     ## A car goes through the shell better than a bullet does...
const CRACKED := 8.0                   ## ...and whoever runs over it again finishes it off.
const TURN := 0.24                     ## The last of them it takes to get back on its feet.
const PANIC := Vector2(3.0, 4.0)       ## For so long they run when the light goes on.
const TURNS := Vector2(0.14, 0.34)     ## One at a time: seconds before the next one jumps at the same car...
const FULL := 1.4                      ## ...and so much longer for each that is on it already: there is not much room.
const BACK_HIGH := 0.55                ## How high its back is, in the model.

var got_up := 0                        ## For tests.
var _next: Dictionary[int, float] = {} ## Per car: when the next one may jump at it.
var _hums := Hums.new("insect_skitter_loop", 3)


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	if f.state == S.DOWN and f.due > 0.0:
		horde._go(f, S.FLAT)                 # It was run over, and it has landed on its back.
		f.due = 0.0
		f.vel *= 0.5
	if f.state == S.FLAT:
		_kick(f, dt, now)
		return true
	if f.frost > 0.0 or f.stun > 0.0:
		return false
	if f.rides >= 0:
		if now < f.scared:
			_drop_off(f)
		return false
	match f.state:
		S.WINDUP:
			f.vel = f.vel.move_toward(Vector3.ZERO, 40.0 * dt)
			horde._face_target(f, dt)
			horde._step(f, dt)
			if now >= f.ready_at:
				var c := Game.cars.get_car(f.target)
				f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25) * (0.6 if folk.dark else 1.0)
				if c and c.alive:
					spring(f, c, JUMP, randf_range(LEAD.x, LEAD.y))
				else:
					horde._go(f, S.MOVE)
			return true
		S.MOVE:
			return _move(f, dt, now)
	return false


func _move(f: Foe, dt: float, now: float) -> bool:
	if now < f.scared:
		run_off(f, dt, f.def.speed * 1.25, f.veer)
		return true
	var c := horde._target(f, now)
	if c == null:
		return false
	var to := c.global_position - f.pos
	var way := flat(to)
	var d := way.length()
	var bold := folk.dark or f.mad
	if now >= f.ready_at and not horde.calm and d < 34.0 and d > 1.5 and absf(to.y) < 6.5 and now > _next.get(c.slot, -9.0):
		var reach := f.def.reach * (FAR_JUMP if bold else 1.0) + 1.0
		if (way + flat(c.linear_velocity) * AHEAD).length() < reach and not horde._blocked_between(f.pos, c.global_position):
			_next[c.slot] = now + randf_range(TURNS.x, TURNS.y) * (1.0 + FULL * c.riders.size())
			horde._wind(f, c, now, Horde.How.LEAP, f.def.windup * (0.75 if bold else 1.0))
			return true
	if not _runs(f, d, now):
		# Dead still, wherever it is. That also makes it the cheapest thing on the map.
		f.vel.x = move_toward(f.vel.x, 0.0, 75.0 * dt)
		f.vel.z = move_toward(f.vel.z, 0.0, 75.0 * dt)
		if f.vel != Vector3.ZERO or (f.id + Engine.get_physics_frames()) % 5 == 0:
			horde._step(f, dt)
		return true
	horde._travel(f, dt, c, way, d, to.y, f.def.speed * (BOLD if bold else 1.0) * (1.0 + 0.1 * sin(f.id * 1.7)), f.veer * clampf((d - 3.0) / 14.0, 0.0, 1.0))
	horde._step(f, dt)
	return true


## All of them have the same clock, and the ones further away are a little behind: it goes through the crowd like a wave.
func _runs(f: Foe, d: float, now: float) -> bool:
	if f.mad:
		return true
	var x := now / (BEAT_DARK if folk.dark else BEAT) - d * 0.006 - fmod(f.id * 0.618034, 1.0) * 0.15 + 1.0
	if f.beat != int(x):
		f.beat = int(x)
		f.veer = randf_range(-0.85, 0.85)   # Every start in a direction of its own, and dead straight from there.
	return x - floorf(x) < (DUTY_DARK if folk.dark else DUTY)


## On its back, legs in the air. Then it is on its feet again and wants to be somewhere else for a moment.
func _kick(f: Foe, dt: float, now: float) -> void:
	f.vel = f.vel.move_toward(Vector3.ZERO, 16.0 * dt)
	if f.vel != Vector3.ZERO:
		horde._step(f, dt)
	if f.t > ON_BACK:
		got_up += 1
		f.ready_at = now + 0.9
		f.veer = randf_range(-0.6, 0.6)
		f.scared = now + 0.7
		horde._go(f, S.MOVE)


func _drop_off(f: Foe) -> void:
	var c := Game.cars.get_car(f.rides)
	horde.riders.let_go(f)
	var out := f.pos - c.global_position if c else Vector3.ZERO
	out.y = 0.0
	horde.throw(f, out.normalized() * randf_range(5.0, 9.0) + Vector3.UP * randf_range(4.0, 7.0) + (c.linear_velocity * 0.4 if c else Vector3.ZERO))


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func spared(f: Foe, flags: int, dir: Vector3, knock: float) -> bool:
	if f.back or f.state == S.FLAT or flags & Foe.RAM == 0 or flags & (Foe.EXECUTE | Foe.IGNITE | Foe.FREEZE) != 0 \
			or f.burn > 0.0 or f.frost > 0.0 or f.rides >= 0:
		return false
	if f.hp > 0.0:
		if knock < OVER:
			return false                       # Only pushed out of the way.
	elif f.id % HARD == 0:
		f.hp = f.max_hp * LEFT
	else:
		return false
	f.back = true
	if horde.multiplayer.is_server():
		f.due = 1.0
		horde.throw(f, Vector3(dir.x, 0.0, dir.z).normalized() * clampf(knock * 0.3, 5.0, 13.0) + Vector3.UP * clampf(knock * 0.16, 4.0, 7.0))
	return true


func worth(f: Foe, flags: int, _dir: Vector3) -> float:
	if flags & Foe.RAM:
		return CRACKED if f.back else SHELL
	return SOFT if f.state == S.FLAT else 1.0


## All these feet. And then, all at once, nothing.
func draw(_dt: float) -> void:
	_hums.share(folk, mine, 40.0, func(f: Foe) -> Vector2:
		var pace := flat(f.vel).length() if f.state == S.MOVE else 0.0
		return Vector2(clampf(pace / 12.0, 0.0, 1.0), 0.85 + minf(pace, 22.0) * 0.014 + (f.id % 5) * 0.03))


func clear() -> void:
	_next.clear()
	_hums.quiet()


func lights(on: bool) -> void:
	if not on:
		return
	var now := Net.now()
	var heard := 0
	for f in horde.list:
		if f.kind != self or not f.alive:
			continue
		if horde.multiplayer.is_server():
			f.scared = now + randf_range(PANIC.x, PANIC.y)
			f.veer = randf_range(-0.5, 0.5)
			f.mad = false
			if f.state == S.WINDUP:
				horde._go(f, S.MOVE)
		if heard < 3 and f.show.distance_to(Game.cam.global_position) < 45.0:
			heard += 1
			Sfx.at("roach_growl", f.centre(), 4.0, randf_range(1.15, 1.35))
	Sfx.at("roach_scatter", Game.cam.global_position)


func clip(f: Foe, _speed: float, _dt: float) -> StringName:
	match f.state:
		S.FLAT:
			f.back = true
			f.rate = 1.5 + 0.9 * sin(f.t * 5.0 + f.id)
			return &"run"
		S.HELD:
			f.rate = 0.9 + 0.5 * sin(f.t * 3.0 + f.id)       # Scrabbling for a better hold.
			return &"walk"
	return &""


func lie(f: Foe, xf: Transform3D, _dt: float) -> Transform3D:
	if f.state == S.FLAT:
		# Over, and it rocks: then with one jerk back on its feet.
		var over := smoothstep(0.0, 1.0, clampf((f.t - (ON_BACK - TURN)) / TURN, 0.0, 1.0))
		var roll := PI * (1.0 - over) + sin(f.t * 11.0 + f.id) * 0.16 * (1.0 - over)
		var spin := Basis(Vector3.UP, sin(f.t * 1.7 + f.id) * 0.5 * (1.0 - over))
		xf.basis = xf.basis * spin * Basis(Vector3.BACK, roll)
		xf.origin.y += (BACK_HIGH * 0.5 * (1.0 - cos(roll)) + sin(over * PI) * 0.7) * f.size
	return xf
