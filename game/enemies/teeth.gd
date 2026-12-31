class_name Teeth
extends FloorKind
## Wind-up teeth, as big as the car. Somebody has dropped them; the key turns; and then for seven seconds they come hopping
## at you like mad and bite into the bumper. After that the spring has run down. There they stand with their mouth open,
## and wind themselves up again: that is the moment.

## What is told to everybody: wound up, and when it is going to run down.
enum { GOES }

const MAD := Vector2(6.0, 8.0)         ## Seconds they go on for.
const WIND := 3.4                      ## Seconds they stand there after that...
const FIRST := 1.6                     ## ...and by so much less the first time.
const HOP := 0.38                      ## Seconds from one hop to the next...
const TOUCH := 0.14                    ## ...and the share of them for which it is on the ground.
const JUMP := 21.0                     ## How fast they are when they go for the bumper...
const AHEAD := 0.6                     ## ...and it is where that will be so many seconds from now that counts.
const TURNS := 0.5                     ## One at a time: seconds before the next one goes for the same car.
const SOFT := 2.0                      ## What a hit is worth while they stand there...
const SHUT := 0.7                      ## ...and what it is worth while they do not.

var bitten := 0                        ## For tests.
var run_down := 0
var _next: Dictionary[int, float] = {}
var _told := 0                         ## How often somebody here has been told when to hit them.


func _init() -> void:
	own_way = true
	# On the back bumper left and right, on the front one, and on both sills: facing the car, all of them.
	seats = [[Vector3(-0.32, 0.36, 0.02), 0.12, 0.0], [Vector3(0.34, 0.36, 0.02), -0.12, 0.0], [Vector3(0.0, 0.34, -0.02), PI, 0.0],
		[Vector3(-0.02, 0.3, 0.12), -PI * 0.5, 0.0], [Vector3(0.02, 0.3, 0.12), PI * 0.5, 0.0]]


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> bool:
	match f.state:
		S.RISE:
			if f.t > Horde.RISE_SECS:
				horde._go(f, S.SPENT)
				f.t = FIRST
			return true
		S.SPENT:
			f.vel = f.vel.move_toward(Vector3.ZERO, 26.0 * dt)
			horde._step(f, dt)
			if f.stun > 0.0 or f.frost > 0.0 or horde.calm:
				f.t = minf(f.t, WIND - 0.7)
			elif f.t > WIND:
				_let_go(f, now)
			return true
		S.DOWN:
			if now > f.due and f.t > 0.6:
				_stop(f)
				return true
	if f.rides >= 0:
		if now > f.due:
			# It has nothing left to hold on with.
			var c := Game.cars.get_car(f.rides)
			horde.riders.let_go(f)
			var out := f.pos - c.global_position if c else Vector3.ZERO
			out.y = 0.0
			horde.throw(f, out.normalized() * 4.0 + Vector3.UP * 4.0 + (c.linear_velocity * 0.45 if c else Vector3.ZERO))
		return false
	if f.state == S.MOVE and now > f.due:
		_stop(f)
		return true
	if f.frost > 0.0 or f.stun > 0.0:
		return false
	match f.state:
		S.WINDUP:
			f.vel = f.vel.move_toward(Vector3.ZERO, 60.0 * dt)
			horde._face_target(f, dt)
			horde._step(f, dt)
			if now >= f.ready_at:
				var c := Game.cars.get_car(f.target)
				f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)
				if c and c.alive:
					spring(f, c, JUMP, 1.0)
				else:
					horde._go(f, S.MOVE)
			return true
		S.MOVE:
			return _hop(f, dt, now)
	return false


func _let_go(f: Foe, now: float) -> void:
	f.due = now + randf_range(MAD.x, MAD.y)
	f.ready_at = now + 0.5
	f.last_try = f.pos
	f.stuck_t = 0.0
	horde._go(f, S.MOVE)
	folk.tell(f, GOES, f.due)


func _stop(f: Foe) -> void:
	run_down += 1
	f.vel *= 0.3
	horde._go(f, S.SPENT)


## It wants to get at the car, but it is only a spring: every hop goes somewhere else, and only on the whole does it come nearer.
func _hop(f: Foe, dt: float, now: float) -> bool:
	var c := horde._target(f, now)
	if c == null:
		return false
	var to := c.global_position - f.pos
	var near := flat(to).length()
	var way := flat(to + c.linear_velocity * clampf(near / 34.0, 0.0, 0.9))
	var d := way.length()
	var x := beat_at(f, now)
	if f.beat != int(x):
		f.beat = int(x)
		var wild := clampf((d - 3.0) / 14.0, 0.12, 1.0)
		f.veer = randf_range(-0.8, 0.8) * wild
		if randf() < 0.2:
			f.veer = (1.1 if randf() < 0.5 else -1.1) * wild
	if now >= f.ready_at and not horde.calm and absf(to.y) < 5.0 and near > 1.0 and now > _next.get(c.slot, -9.0) \
			and flat(to + c.linear_velocity * AHEAD).length() < f.def.reach + 1.2 and not horde._blocked_between(f.pos, c.global_position):
		_next[c.slot] = now + TURNS
		horde._wind(f, c, now, Horde.How.LEAP, f.def.windup)
		return true
	horde._travel(f, dt, c, way, d, to.y, f.def.speed, f.veer)
	# A spring does not get going, it goes.
	var pace := flat(f.vel).length()
	if pace > 0.5:
		var want := f.def.speed * (0.3 if x - floorf(x) < TOUCH else 1.1) * (0.5 if f.slow > 0.0 else 1.0) * (0.25 if f.stuck > 0.0 else 1.0)
		f.vel.x *= want / pace
		f.vel.z *= want / pace
	horde._step(f, dt)
	return true


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

## Which hop it is in, and how far. The same on every machine.
static func beat_at(f: Foe, now: float) -> float:
	return now / HOP + fmod(f.id * 0.618034, 1.0) + 1.0


func told(f: Foe, what: int, at: float, _p: Vector3) -> void:
	if what == GOES:
		f.due = at


func worth(f: Foe, flags: int, _dir: Vector3) -> float:
	if f.state == S.SPENT or f.state == S.DOWN:
		return SOFT
	return 1.0 if flags & Foe.DOT else SHUT


func landed(_f: Foe, _c: Car) -> void:
	bitten += 1


## Everybody finds this out sooner or later. Rather sooner.
func stopped(f: Foe) -> void:
	var c := Game.my_car()
	if _told < 3 and c and Game.hud and f.show.distance_to(c.global_position) < 26.0:
		_told += 1
		Game.hud.word(f.show + Vector3.UP * 3.0, "RUN DOWN: HIT IT NOW!", Color(1.0, 0.82, 0.35))


func fell(f: Foe, _flags: int, dir: Vector3, power: float) -> bool:
	var m := f.node as TeethModel
	if m == null:
		return false
	f.node = null
	m.burst(horde.data, dir, power)
	return true


func clear() -> void:
	_next.clear()
	TeethModel.sweep_up()
