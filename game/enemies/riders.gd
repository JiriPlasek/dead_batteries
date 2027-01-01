class_name Riders
extends Node
## Those who have got hold of a car and will not let go: they drag along behind it, bite, and make it slower.
## Whether somebody gets a hand on a car is decided on the machine that drives it, and so is what shakes him off. The host
## gives out the places. From then on everybody sees him hanging there.

const BITE := 0.5                      ## Seconds between two bites.
const DRAG := 0.2                      ## What each of them takes off a car's speed, as a share of what glue does.
const REST := 0.45                     ## One at a time: seconds before the next one can hold on to the same car.
const FIRM := 0.35                     ## This long everybody holds on, whatever the car does.
const SPIN := 3.3                      ## Turning this fast on the spot throws them off, one after the other.
const FAST := 43.0                     ## ...and so does the wind at full nitro.

## Where their feet are, in metres from the bodywork, which way they face and how far they lean over it.
## Behind left, behind right, on the bonnet, left door, right door.
const TALL: Array[Array] = [
	[Vector3(-0.34, 0.02, 1.32), 0.16, -1.2], [Vector3(0.36, 0.02, 1.25), -0.16, -1.2], [Vector3(0.0, 0.34, -0.80), PI, -1.08],
	[Vector3(-0.92, 0.0, 0.35), -1.75, -0.74], [Vector3(0.92, 0.0, 0.35), 1.75, -0.74]]
## The same for whatever has four legs or more: these sit on the car.
const LOW: Array[Array] = [
	[Vector3(-0.1, 0.42, -0.18), 0.1, -0.12], [Vector3(0.12, 0.08, 0.55), -0.1, -0.75], [Vector3(0.0, 0.36, 0.40), PI, 0.1],
	[Vector3(-0.42, 0.18, 0.0), -1.5, -0.85], [Vector3(0.42, 0.18, 0.0), 1.5, -0.85]]
## Insects climb. Belly to the metal, head up: on the boot, up the back, on the bonnet and up both doors.
const CLIMB: Array[Array] = [
	[Vector3(-0.06, 0.66, -0.66), 0.12, 0.12], [Vector3(0.2, 0.5, 0.22), -0.12, 0.88], [Vector3(0.05, 0.5, 0.62), PI + 0.15, 0.24],
	[Vector3(-0.2, 0.5, 0.12), -1.45, 0.86], [Vector3(0.2, 0.5, -0.06), 1.45, 0.86]]
## Those who hang on by their teeth: where these are, on the edge of the bodywork. The rest of them trails behind.
const JAWS: Array[Array] = [
	[Vector3(-0.30, 0.62, -0.06), 0.2, -0.72], [Vector3(0.32, 0.62, -0.06), -0.2, -0.72], [Vector3(0.0, 0.80, 0.86), 0.0, -1.22],
	[Vector3(0.05, 0.52, 0.15), -1.05, -0.72], [Vector3(-0.05, 0.52, 0.15), 1.05, -0.72]]
const BEHIND: Array[float] = [1.0, 1.0, -1.0, 0.0, 0.0]
const BESIDE: Array[float] = [0.0, 0.0, 0.0, -1.0, 1.0]

var horde: Horde
var _next: Dictionary[int, float] = {}     ## Per car of mine: when the next one may hold on.
var _whirl: Dictionary[int, float] = {}    ## ...and for how long it has been spinning, or flying along.
var held := 0                              ## How often somebody has got hold of a car, for tests.


func _init() -> void:
	name = "Riders"


## How many fit on a car.
static func room(c: Car) -> int:
	return 4 if c.def.mass > 1.5 else 3


## Where he hangs, seen from the car, and how.
static func place(f: Foe, c: Car, now: float) -> Transform3D:
	var h := c.def.size * 0.5
	var by_teeth := f.def.jaws != Vector3.ZERO
	var s: Array = (f.kind.seats if f.kind and not f.kind.seats.is_empty() else (JAWS if by_teeth else (CLIMB if f.def.stuff == "bug" else (LOW if f.def.height < 1.3 else TALL))))[f.seat]
	var off: Vector3 = s[0]
	# Behind means behind the bumper, beside means beside the doors, whatever the size of the car.
	var p := Vector3(off.x + BESIDE[f.seat] * h.x, off.y * (h.y / 0.36), off.z + BEHIND[f.seat] * h.z)
	var wild := now * 9.0 + f.id
	var much := f.kind.shakes if f.kind else 1.0
	var jerk := (sin(wild) * 0.07 + sin(wild * 2.3) * 0.04) * much
	var b := Basis(Vector3.UP, float(s[1]) + sin(wild * 0.7) * 0.12 * much) * Basis(Vector3.RIGHT, float(s[2]) + jerk)
	if by_teeth:
		p -= b * (f.def.jaws * f.size)
	return Transform3D(b, p)


# --- On the machine that drives the car -----------------------------------------------------------------------------------------

## Somebody touches it. True when he gets hold of it.
func grab(f: Foe, c: Car) -> bool:
	var now := Net.now()
	if not f.def.grabs or f.rides >= 0 or c.riders.size() >= room(c) or c.flipping > 0.0 or c.slamming or c.safe > 0.0 or c.hauler or horde.calm \
			or now < _next.get(c.slot, -9.0):
		return false
	_next[c.slot] = now + REST
	if multiplayer.is_server():
		_seat(f, c.slot)
	else:
		_got_hold.rpc_id(1, f.id, c.slot)
	return true


func _physics_process(dt: float) -> void:
	if horde.data == null or Engine.get_physics_frames() % 2 != 0:
		return
	if Net.online and multiplayer.is_server() and Engine.get_physics_frames() % 120 == 0:
		# Said again every second, for those who have only just come, or have not heard anything for a while. Without it they
		# would see somebody sit there who does not bite and cannot be shaken off.
		for f in horde.list:
			if f.rides >= 0:
				horde.tell_ride(f, f.rides, f.seat)
	dt *= 2.0
	for c: Car in Game.cars.all.values():
		if c.riders.is_empty():
			_whirl[c.slot] = 0.0
			continue
		c.slowed = maxf(c.slowed, minf(DRAG * c.riders.size(), 0.6))
		if not c.mine or not c.alive:
			continue
		for f in c.riders:
			f.gnaw -= dt
			if f.gnaw <= 0.0:
				f.gnaw = BITE * randf_range(0.8, 1.2)
				Game.cars.hurt(c.slot, f.def.hold * BITE * horde.dmg_scale, f.show, f.def.id)
				horde.view.bit(f, c)
				if not c.alive or c.riders.is_empty():
					break
		if c.riders.is_empty() or c.riders[c.riders.size() - 1].t < FIRM:
			continue
		if c.flipping > 0.0 or c.slamming:
			_off(c, true)
			continue
		var on := absf(c.angular_velocity.y) > SPIN and c.grounded or c.speed_total() > FAST
		_whirl[c.slot] = _whirl.get(c.slot, 0.0) + dt if on else maxf(0.0, _whirl.get(c.slot, 0.0) - dt)
		if _whirl[c.slot] > 0.42:
			_whirl[c.slot] = 0.12
			_off(c, false)


func _off(c: Car, whole: bool) -> void:
	horde.view.shook(c, c.riders.size() if whole else 1)
	if multiplayer.is_server():
		_throw(c.slot, whole)
	else:
		_shaken.rpc_id(1, c.slot, whole)


# --- On the host -----------------------------------------------------------------------------------------------------------------

func _owns(slot: int) -> bool:
	return Net.players.has(slot) and Net.players[slot].peer == multiplayer.get_remote_sender_id()


@rpc("any_peer", "call_remote", "reliable", 2)
func _got_hold(id: int, slot: int) -> void:
	if multiplayer.is_server() and _owns(slot) and horde.foes.has(id):
		_seat(horde.foes[id], slot)


@rpc("any_peer", "call_remote", "reliable", 2)
func _shaken(slot: int, whole: bool) -> void:
	if multiplayer.is_server() and _owns(slot):
		_throw(slot, whole)


func _seat(f: Foe, slot: int) -> void:
	var c := Game.cars.get_car(slot)
	if c == null or not c.alive or not f.alive or f.rides >= 0 or f.stun > 0.0 or f.frost > 0.0:
		return
	var taken: Dictionary[int, bool] = {}
	for o in horde.list:
		if o.rides == slot:
			taken[o.seat] = true
	if taken.size() >= room(c):
		return
	# Wherever he is, the closest free place.
	var l := c.global_transform.affine_inverse() * f.pos
	var h := c.def.size * 0.5
	var best := -1
	var bd := 1e9
	for s in TALL.size():
		if taken.has(s):
			continue
		var at := Vector3((BESIDE[s] + (0.5 if s == 1 else (-0.5 if s == 0 else 0.0))) * h.x, 0.0, BEHIND[s] * h.z)
		var d := Vector2(l.x - at.x, l.z - at.z).length()
		if d < bd:
			bd = d
			best = s
	f.state = Foe.S.HELD
	f.t = 0.0
	f.rides = slot
	f.seat = best
	held += 1
	horde.tell_ride(f, slot, best)


## Host: lets go by himself, because the car is dead, the wave is over, or he has other problems.
func let_go(f: Foe) -> void:
	if f.rides < 0:
		return
	horde.tell_ride(f, -1, 0)
	horde._unseat(f)
	f.lunge_at = Net.now() + randf_range(2.5, 4.5)
	f.ready_at = Net.now() + 1.2


func _throw(slot: int, whole: bool) -> void:
	var c := Game.cars.get_car(slot)
	if c == null:
		return
	var them := horde.list.filter(func(f: Foe) -> bool: return f.rides == slot)
	if not whole and them.size() > 1:
		them = [them[0]]
	for f: Foe in them:
		let_go(f)
		var out := f.pos - c.global_position
		out.y = 0.0
		out = out.normalized() if out.length() > 0.1 else -c.global_basis.z
		horde.throw(f, c.linear_velocity * 0.35 + out * randf_range(8.0, 13.0) + Vector3.UP * randf_range(6.0, 10.0))
		horde.shaken_off(f, slot, out)


## Host, every time he thinks: he goes where the car goes.
func carry(f: Foe) -> void:
	var c := Game.cars.get_car(f.rides)
	if c == null or not c.alive or horde.calm or f.stun > 0.0 or f.frost > 0.0:
		let_go(f)
		if c and c.alive:
			horde.throw(f, Vector3(randf_range(-3, 3), 5.0, randf_range(-3, 3)))
		else:
			f.state = Foe.S.DOWN
			f.t = 0.0
		return
	f.pos = c.global_transform * place(f, c, 0.0).origin
	f.pos.y = maxf(f.pos.y, c.global_position.y)
	f.vel = c.linear_velocity
	f.yaw = atan2(c.global_basis.z.x, c.global_basis.z.z)
