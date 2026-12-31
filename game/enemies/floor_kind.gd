class_name FloorKind
extends RefCounted
## One kind of those who live on the floor. Every one of them has a file of its own that builds on this: what it thinks (on
## the host), what everybody sees of it, and what it does to the car of whoever is sitting at this machine.

const S := Foe.S

var horde: Horde
var folk: FloorFolk
var mine: Array[Foe] = []              ## All of this kind there are. Fresh in every tick.
var seats: Array[Array] = []           ## Where these hold on to a car, if it is not where others do: see Riders.
var own_way := false                   ## Comes into the world in a way of its own, not up through the ground.
var shakes := 1.0                      ## How much it is thrown about while it holds on to a car.
var burns := 1.0                       ## How much more a fire does to it than to others.


## Host, twenty times a second. True: that is all for this time. False: the horde carries on with it as with anybody else.
func think(_f: Foe, _dt: float, _now: float) -> bool:
	return false


## Everywhere: something the host has announced with folk.tell.
func told(_f: Foe, _what: int, _at: float, _p: Vector3) -> void:
	pass


## Host: a player's machine has seen this one do something that is decided there.
func asked(_f: Foe, _what: int, _p: Vector3) -> void:
	pass


## Which clip it is in. Whoever answers has to set f.rate as well. Nothing: the usual one for what it is doing.
func clip(_f: Foe, _speed: float, _dt: float) -> StringName:
	return &""


## Where and how it is drawn, given where it would be.
func lie(_f: Foe, xf: Transform3D, _dt: float) -> Transform3D:
	return xf


## How much of a hit counts, on the machine of whoever lands it.
func worth(_f: Foe, _flags: int, _dir: Vector3) -> float:
	return 1.0


## Asked about every hit, when it has been taken off its health. True: that is all it does, even if it ought to have been the
## end of it. Asked on the shooter's machine and on the host, so the answer has to be the same on both.
func spared(_f: Foe, _flags: int, _dir: Vector3, _knock: float) -> bool:
	return false


## Host: how much more it can take than what stands in its definition, when many people are at the table.
func more() -> float:
	return 1.0


## Can a car run it over just now?
func solid(_f: Foe) -> bool:
	return true


## Everywhere: it has got hold of this car. True: the usual noise about that is not wanted.
func seated(_f: Foe, _c: Car) -> bool:
	return false


## It has hit this car, which is one of mine.
func landed(_f: Foe, _c: Car) -> void:
	pass


## It is dead. True: this kind sees to what is left of it, and nobody else has to.
func fell(_f: Foe, _flags: int, _dir: Vector3, _power: float) -> bool:
	return false


## Everywhere, once a picture: what is left of those.
func bodies(_dt: float, _eye: Vector3, _look: Vector3) -> void:
	pass


## Everywhere, sixty times a second.
func tick(_dt: float) -> void:
	pass


## Everywhere, once a picture.
func draw(_dt: float) -> void:
	pass


## The lamp is out, or on again.
func lights(_on: bool) -> void:
	pass


func clear() -> void:
	pass


# --- What several of them do ------------------------------------------------------------------------------------------------------

static func flat(v: Vector3) -> Vector2:
	return Vector2(v.x, v.z)


## Legs, wings, claws: off the ground and at a car, to where it is going to be.
func spring(f: Foe, c: Car, pace: float, lead := 0.7) -> void:
	var aim := c.middle()
	var secs := clampf(flat(aim - f.pos).length() / pace, 0.3, 1.0)
	var to := aim + c.linear_velocity * secs * lead - f.pos
	f.vel = Vector3(to.x / secs, clampf(to.y / secs + 11.0 * secs, 3.0, 17.0), to.z / secs)
	f.yaw = atan2(-to.x, -to.z)
	horde._go(f, S.LEAP)


## Away from the cars by the way they would come. `turn`: not everybody the same way.
func run_off(f: Foe, dt: float, pace: float, turn: float) -> void:
	var dir := -horde.flow.dir(f.pos.x, f.pos.z)
	var c := Game.cars.nearest_alive(f.pos)
	if c and (dir == Vector2.ZERO or c.global_position.distance_squared_to(f.pos) < 500.0):
		dir = (dir * 0.4 + flat(f.pos - c.global_position).normalized()).normalized()
	horde._wish(f, dt, dir.rotated(turn) * pace)
	horde._step(f, dt)
