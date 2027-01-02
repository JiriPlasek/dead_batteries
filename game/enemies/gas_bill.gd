class_name GasBill
extends Node3D
## The Landlord sends the gas bill. Gas bottles with tin fins leave through his chimney, circle over whoever they are meant for
## like vultures, and then come down on one place that is shown in time. The host says who gets which and when, and a moment
## before it hits, where. How a bottle gets there every machine works out for itself: what counts is the ring on the ground.

const MODEL := "res://assets/characters/machines/gas_bottle.glb"
const RISES := 0.9                     ## Seconds up out of the chimney...
const OVER := 1.2                      ## ...and until it has found whom it is looking for.
const LOCK := 0.85                     ## So long before it hits it has made up its mind.
const FIRST := 3.45                    ## From the first one leaving to the first one hitting.
const APART := 0.18                    ## Between two of them leaving...
const EVERY := 0.6                     ## ...and between two of them coming down on the same one.
const HIGH := 18.0                     ## They circle so far over somebody...
const ROUND := 4.6                     ## ...and so wide.
const WIDE := 6.0                      ## The ring on the ground, as it is drawn.
const TELLING := 5.25                  ## The same for the bodywork of a car: who does not touch the ring is not hit.
const HURTS := 15.0                    ## A good third of a car, in the middle of it.
const MOST := 14
const TAIL := 22                       ## Points its trail has...
const TAIL_EVERY := 0.022              ## ...and the time between two of them.
const AMBER := Color(1.0, 0.45, 0.08)

class Bottle:
	var of := 0.0                      ## The bill it belongs to: when that one began...
	var i := 0                         ## ...and the how manieth of it.
	var slot := 0
	var t0 := 0.0
	var hits := 0.0
	var node: Node3D
	var out := false
	var from := Vector3.ZERO
	var up := Vector3.UP
	var mid := Vector3.INF             ## What it circles round.
	var turn := 0.0
	var p := Vector3.ZERO
	var v := Vector3.ZERO
	var to := Vector3.INF              ## INF: it has not made up its mind yet.
	var s := Vector3.ZERO              ## Where it was when it did...
	var sv := Vector3.ZERO             ## ...how fast...
	var st := 0.0                      ## ...and when.
	var tail := PackedVector3Array()
	var tailed := 0.0                  ## Since the last point of it.
	var glow: OmniLight3D              ## On the ground one sees it come, too.
	var hiss: AudioStreamPlayer3D

var bottles: Array[Bottle] = []
var _puff := 0.0
var _asks := PhysicsRayQueryParameters3D.new()


func _init() -> void:
	name = "GasBill"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_asks.collision_mask = 1


# --- Who gets one -------------------------------------------------------------------------------------------------------------

## For each, so many: one person gets four to dodge, and among eight everybody has enough to look at with two.
static func each(people: int) -> int:
	return [4, 4, 3][people] if people < 3 else 2


## Host: who gets one, in the order in which they leave, and how long after the first one each of them hits. As [slot, seconds, 0].
static func address(cars: Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	for k in each(cars.size()):
		for c: Car in cars:
			if out.size() < MOST:
				# Two of them never hit in the same moment, or it sounds like one.
				out.append(Vector3(c.slot, FIRST + k * EVERY + cars.find(c) * 0.07, 0.0))
	return out


## From the first one leaving to the last one hitting.
static func secs_of(to: PackedVector3Array) -> float:
	var most := 0.0
	for p in to:
		most = maxf(most, p.y)
	return most


## Everywhere: they set off.
func send(t0: float, to: PackedVector3Array) -> void:
	for i in to.size():
		var b := Bottle.new()
		b.of = t0
		b.i = i
		b.slot = int(to[i].x)
		b.t0 = t0 + i * APART
		b.hits = t0 + to[i].y
		b.turn = TAU * i / maxf(to.size(), 1.0) + t0
		if b.hits > Net.now() + 0.6:       # Somebody who comes in half way does not get hit by one they have never seen.
			bottles.append(b)


## Everywhere: this one has made up its mind.
func lock(t0: float, i: int, at: Vector3) -> void:
	for b in bottles:
		if b.of == t0 and b.i == i and b.to == Vector3.INF:
			b.to = at
			b.st = maxf(Net.now(), b.hits - LOCK)
			b.s = b.p if b.out else at + Vector3.UP * HIGH
			b.sv = b.v
			Game.vfx.warn(at, WIDE, b.hits - Net.now())
			if b.slot == Net.my_slot:
				Sfx.ui("gas_lock")
			return


func clear() -> void:
	for b in bottles:
		if b.to != Vector3.INF:
			Game.vfx.unwarn(b.to)
		_drop(b)
	bottles.clear()


func _drop(b: Bottle) -> void:
	if b.node:
		b.node.queue_free()
		b.node = null


## Is there one over somebody who does not know yet where it goes?
func hunts(slot: int) -> bool:
	return bottles.any(func(b: Bottle) -> bool: return b.slot == slot and b.out and b.to == Vector3.INF)


# --- Where to (host) ----------------------------------------------------------------------------------------------------------

func decide(now: float, boss: Landlord) -> void:
	for b in bottles:
		if b.to != Vector3.INF or now < b.hits - LOCK - Landlord.LEAD:
			continue
		var at := b.mid - Vector3.UP * HIGH if b.mid != Vector3.INF else boss.pos
		at.y = Game.ground(at)
		var c := Game.cars.get_car(b.slot)
		if c and c.alive:
			# One goes where they will be, the next one where they are, and so on: who keeps changing what they do is fine.
			var nth := floori((b.hits - b.of - FIRST) / EVERY + 0.01)
			at = boss._ahead(c, b.hits - now, randf_range(0.9, 1.03)) if nth % 2 == 0 else boss._ahead(c, 0.0, 1.0)
		boss.tell("gas", [b.of, b.i, _ends(b, at)])


## Roofs count: it goes off at the first solid thing on its way.
func _ends(b: Bottle, at: Vector3) -> Vector3:
	var space := get_world_3d().direct_space_state
	var was := b.p
	if not b.out:
		return at
	for k in range(1, 13):
		var p := _dive(b.p, b.v, at, LOCK, k / 12.0)
		_asks.from = was
		_asks.to = p + (p - was).normalized() * 0.4
		var hit := space.intersect_ray(_asks)
		if not hit.is_empty():
			var where: Vector3 = hit["position"]
			return where if where.y > Game.ground(at) + 1.2 or where.distance_to(at) > 3.0 else at
		was = p
	return at


# --- How it flies -------------------------------------------------------------------------------------------------------------

static func _curve(a: Vector3, va: Vector3, b: Vector3, vb: Vector3, k: float) -> Vector3:
	var k2 := k * k
	var k3 := k2 * k
	return a * (2.0 * k3 - 3.0 * k2 + 1.0) + va * (k3 - 2.0 * k2 + k) + b * (3.0 * k2 - 2.0 * k3) + vb * (k3 - k2)


## Noses over, and straight down, faster and faster.
static func _dive(s: Vector3, sv: Vector3, to: Vector3, secs: float, k: float) -> Vector3:
	return _curve(s, sv * 0.5 * secs, to, Vector3.DOWN * 46.0 * secs, k)


func _climb(b: Bottle, u: float) -> Vector3:
	return b.from + b.up * (25.0 * u - 7.5 * u * u)


func _place(b: Bottle, now: float, dt: float) -> Vector3:
	var c := Game.cars.get_car(b.slot)
	if c and c.alive:
		var want := c.middle() + Vector3.UP * HIGH
		want.y = maxf(want.y, Game.ground(c.global_position) + HIGH)
		b.mid = want if b.mid == Vector3.INF else b.mid.lerp(want, 1.0 - exp(-7.0 * dt))
	elif b.mid == Vector3.INF:
		b.mid = Vector3(b.from.x, Game.ground(b.from) + HIGH, b.from.z)
	if b.to != Vector3.INF:
		return _dive(b.s, b.sv, b.to, maxf(b.hits - b.st, 0.05), clampf((now - b.st) / maxf(b.hits - b.st, 0.05), 0.0, 1.0))
	var u := now - b.t0
	if u < RISES:
		return _climb(b, u)
	var a := b.turn + now * 3.4
	var round_ := b.mid + Vector3(cos(a), 0.18 * sin(a * 2.0), sin(a)) * ROUND
	var k := (u - RISES) / OVER
	if k >= 1.0:
		return round_
	return _curve(_climb(b, RISES), b.up * (25.0 - 15.0 * RISES) * OVER, round_, Vector3(-sin(a), 0.0, cos(a)) * ROUND * 3.4 * OVER, k)


# --- Every frame (everywhere) -------------------------------------------------------------------------------------------------

func run(now: float, dt: float, boss: Landlord) -> void:
	if bottles.is_empty():
		return
	_puff += dt
	var puffs := _puff > 0.05
	if puffs:
		_puff = 0.0
	var ringed: Dictionary[int, bool] = {}
	for i in range(bottles.size() - 1, -1, -1):
		var b := bottles[i]
		if now < b.t0:
			continue
		if not b.out:
			_leaves(b, boss)
		if now >= b.hits:
			if b.to != Vector3.INF:
				_bang(b, boss)
			_drop(b)
			bottles.remove_at(i)
			continue
		var was := b.p
		b.p = _place(b, now, dt)
		if dt > 0.0005:
			b.v = b.v.lerp(((b.p - was) / dt).limit_length(120.0), 0.5)
		_show(b, now, dt, puffs)
		if b.to == Vector3.INF and now > b.t0 + RISES and not ringed.has(b.slot):
			ringed[b.slot] = true
			_ring(b.slot, now)


func _leaves(b: Bottle, boss: Landlord) -> void:
	b.out = true
	b.from = boss._xf * Landlord.CHIMNEY
	b.up = (boss._xf.basis.y + Vector3(sin(b.turn), 0.0, cos(b.turn)) * 0.22).normalized()
	b.p = b.from
	b.v = b.up * 25.0
	b.node = bottle()
	add_child(b.node)
	b.glow = OmniLight3D.new()
	b.glow.position = Vector3(0.0, -2.2, 0.0)
	b.glow.light_color = Color(1.0, 0.55, 0.22)
	b.glow.omni_range = 15.0
	b.glow.visible = false
	b.node.add_child(b.glow)
	b.hiss = Sfx.loop3d("gas_fly_loop", b.node, 0.0)
	Sfx.at("gas_launch", b.from, 2.0)
	Game.vfx.flash(b.from, b.up, 2.6, AMBER)
	for k in 3:
		Game.vfx.smoke(b.from, 2.2, 0.55, Color(0.2, 0.18, 0.16), b.up * randf_range(3.0, 9.0))


func _show(b: Bottle, now: float, dt: float, puffs: bool) -> void:
	var nose := b.v.normalized() if b.v.length() > 1.0 else Vector3.UP
	var side := nose.cross(Vector3.UP if absf(nose.y) < 0.95 else Vector3.RIGHT).normalized()
	var spin := now * (9.0 if b.to != Vector3.INF else 2.5) + b.i
	b.node.global_transform = Transform3D(Basis(nose, spin) * Basis(side, nose, side.cross(nose)), b.p)
	var end := b.p - nose * 1.38
	# Out of the chimney with everything it has, then it saves gas, and the rest of it goes into the last twenty metres.
	var hot := 1.7 if b.to != Vector3.INF else lerpf(1.5, 1.0, smoothstep(0.3, RISES, now - b.t0))
	Game.trails.dot(end, 1.6 * hot, AMBER * 1.3)
	Game.trails.tongue(end, -nose, 3.0 * hot * randf_range(0.8, 1.2), AMBER, 0.03)
	b.tailed += dt
	if b.tailed >= TAIL_EVERY:
		b.tailed = fmod(b.tailed, TAIL_EVERY)
		b.tail.append(end)
		if b.tail.size() > TAIL:
			b.tail.remove_at(0)
	# White in the middle, and orange round it.
	Game.trails.path(b.tail, end, 0.85 * hot, Color(1.0, 0.30, 0.05, 0.0), 0.9)
	Game.trails.path(b.tail, end, 0.28 * hot, Color(1.0, 0.72, 0.40, 0.0), 0.9)
	if puffs:
		Game.vfx.smoke(end - nose * 1.2, 1.3 * hot, 0.42, Color(0.26, 0.24, 0.23), -nose * 3.0)
	if b.glow:
		b.glow.visible = b.to != Vector3.INF
		b.glow.light_energy = randf_range(5.0, 7.0)
	var eye := get_viewport().get_camera_3d()
	var far := eye.global_position.distance_to(b.p) if eye else 50.0
	Sfx.level(b.hiss, 0.55 if b.to == Vector3.INF else 1.0, clampf(0.85 + (0.0 if b.to == Vector3.INF else 0.7) * (1.0 - far / 120.0), 0.8, 1.6))


## Under whoever has some of them over their head. Thin: it only says for whom they are.
func _ring(slot: int, now: float) -> void:
	var c := Game.cars.get_car(slot)
	if c == null or not c.alive:
		return
	const N := 30
	var mid := c.global_position
	var high := mid.y - Game.ground(mid)
	var k := 0.55 + 0.25 * sin(now * 9.0)
	var was := Vector3.INF
	for i in N + 1:
		var a := TAU * i / N + now * 0.8
		var p := Vector3(mid.x + cos(a) * WIDE * 0.93, 0.0, mid.z + sin(a) * WIDE * 0.93)
		p.y = (Game.ground(p) if high < 6.0 else mid.y) + 0.22
		if was != Vector3.INF and i % 3 != 0:
			var d := p - was
			Game.trails.strip(was, p, d, d, 0.16, 0.16, k, k, Color(1.0, 0.42, 0.08, 0.0))
		was = p


func _bang(b: Bottle, boss: Landlord) -> void:
	var at := b.to
	Game.vfx.explosion(at, WIDE, true, Sfx.has("gas_hit"))
	Game.vfx.chunks("metal", at, Vector3.UP * 9.0, 14)
	Sfx.at("gas_hit", at, 2.0)
	boss.squash(at, TELLING, HURTS, 17.0, 11.0, "gas")
	boss.scald(at, WIDE)


# --- What it looks like -------------------------------------------------------------------------------------------------------

## Stands on its valve: +Y is the nose.
static func bottle() -> Node3D:
	if PartPack.exists(MODEL):
		var n := PartPack.open(MODEL)
		for mi in PartPack.pieces(n):
			for i in mi.mesh.get_surface_count():
				var k := PartPack.stuff(mi.mesh, i)
				if k == "parts":
					mi.set_surface_override_material(i, PartPack.material())
				elif CarVisual.PARTS.has(k):
					mi.set_surface_override_material(i, CarVisual.part_material(k))
			mi.set_instance_shader_parameter(&"dirt", 0.0)
			mi.material_overlay = Outline.foe()
		Vfx.keep_marks_off(n)
		return n
	var out := MeshInstance3D.new()
	var c := CapsuleMesh.new()
	c.radius = 0.45
	c.height = 2.6
	c.radial_segments = 16
	c.rings = 4
	out.mesh = c
	out.material_override = Shots._plain(Color("a3200f"), 0.3, 0.5)
	out.layers = 2
	return out
