class_name FloorFolk
extends Node
## Those who live on the floor: act three. Each kind has a file of its own, this is where the horde asks for them. The rules
## are those of the horde: the host decides who does what, everybody shows it, and what it does to a car is judged on the
## machine that drives the car.

var horde: Horde
var dark := false                      ## The big lamp is off.
var kinds: Dictionary[String, FloorKind] = {}      ## By the brain in their definition.
var roaches := Roaches.new()
var spiders := Spiders.new()
var soldiers := Soldiers.new()
var teeth := Teeth.new()
var flies := Flies.new()
var rats := Rats.new()


static func make(horde_: Horde) -> FloorFolk:
	var n := FloorFolk.new()
	n.name = "FloorFolk"
	n.horde = horde_
	n.kinds = {"roach": n.roaches, "spider": n.spiders, "squad": n.soldiers, "teeth": n.teeth, "fly": n.flies, "rat": n.rats}
	for k: FloorKind in n.kinds.values():
		k.horde = horde_
		k.folk = n
	return n


func clear() -> void:
	dark = false
	for k: FloorKind in kinds.values():
		k.clear()


## Host: everybody is to know that this one does something, where, and when it begins.
func tell(f: Foe, what: int, at := 0.0, p := Vector3.ZERO) -> void:
	horde.tell_worm(f, what, at, p)


## Something about this one is decided where the car is that has to do with it. The host has to know.
func ask(f: Foe, what: int, p := Vector3.ZERO) -> void:
	if multiplayer.is_server():
		f.kind.asked(f, what, p)
	else:
		_asked.rpc_id(1, f.id, what, p)


@rpc("any_peer", "call_remote", "reliable", 2)
func _asked(id: int, what: int, p: Vector3) -> void:
	var f: Foe = horde.foes.get(id)
	if multiplayer.is_server() and f and f.alive and f.kind and p.is_finite():
		f.kind.asked(f, what, p)


## Host. Only a change counts: the first lamp of the evening scares nobody.
func lights(on: bool) -> void:
	if multiplayer.is_server() and dark == on:
		_lights.rpc(on)


@rpc("authority", "call_local", "reliable", 2)
func _lights(on: bool) -> void:
	dark = not on
	for k: FloorKind in kinds.values():
		k.lights(on)


func _physics_process(dt: float) -> void:
	if horde.data == null or Engine.get_physics_frames() % 2 != 0:
		return
	for k: FloorKind in kinds.values():
		k.mine.clear()
	for f in horde.list:
		if f.kind:
			f.kind.mine.append(f)
	for k: FloorKind in kinds.values():
		k.tick(dt * 2.0)


## What is left of them, drawn together with those who are still alive.
func bodies(dt: float, eye: Vector3, look: Vector3) -> void:
	for k: FloorKind in kinds.values():
		k.bodies(dt, eye, look)


func _process(dt: float) -> void:
	if horde.data == null:
		return
	for k: FloorKind in kinds.values():
		k.draw(dt)
