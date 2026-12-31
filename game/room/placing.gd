class_name Placing
extends Node
## Everybody puts their own car on the table, by hand. The hand follows the mouse, the feet follow the hand. Whoever has
## let go dives after their car and may drive; the others' hands keep coming out of the sky.

const SECS := 14.0                         ## Then the car is put down where the hand happens to be.
const NEAR := 0.94                         ## How far from the feet the hand can go...
const FAR := 1.42                          ## ...and how far the shortest arm reaches.
const HOVER := 0.10
const EYE := Vector3(0.0, 0.37, 0.40)      ## From the hand to the eyes...
const DOWN := 0.58                         ## ...and how far down they look.
const DOWN_SECS := 0.26
const FLICK_AT := 0.23                     ## From here on the fingers let go, one of them finds the switch...
const FLICK_RATE := 1.55                   ## ...a bit quicker than it was filmed...
const SWITCH_AT := FLICK_AT + 0.733 / FLICK_RATE           ## ...and this long after the click it clicks as well.
const DIVE_AT := 0.80
const DIVE_SECS := 0.85
const GONE_AT := 1.35                      ## The hand is out of the way.
const SEND_EVERY := 8                      ## Physics ticks between two messages about a hand.
const COME_SECS := 1.05                    ## From wherever the camera was into my own eyes. The hand listens from the start.
const COME_ARC := 0.16
const HURRY := 3.2                         ## How much quicker people walk round the table when their car is on the floor.

enum H { HOLD, DOWN, DONE }

class Put:
	var slot := 0
	var state := H.HOLD
	var t := 0.0
	var s := 0.0
	var depth := 1.25
	var spot := Vector3.ZERO                 ## On the map, in its own metres: where the car would go right now.
	var at := Vector3.ZERO                   ## The hand, in the room's metres.
	var fresh := true
	var car: CarVisual
	var big := 1.0                           ## How much bigger it is than it was built.
	var tall := 0.01                         ## From its wheels to its middle, on the table.
	var long := 0.04                         ## Nose to tail, on the table.
	var nose := 0.0                          ## How far its nose points away from where its owner looks. A wrist only turns so far.
	var on := false                          ## Switched on.
	var bot := false
	var think := 0.0
	var goal := Vector2.ZERO
	var seated := false
	var clicked := false
	var until := 0.0                         ## Then it is put down where the hand happens to be.
	var build: Build
	var fell := false                        ## It has been on the table before. Somebody found the edge.

var puts: Dictionary[int, Put] = {}
var diving := false
var _dive := 0.0
var _dive_from := Transform3D.IDENTITY
var _dive_fov := 60.0
var _eye := Transform3D.IDENTITY
var _eye_fresh := true
var glide := false                         ## The camera is in the room already and goes from there. Otherwise it is a cut.
var _come := 1.0
var _come_from := Transform3D.IDENTITY
var _come_fov := 58.0
var _tick := 0
var _ring: MeshInstance3D
var _moved := 0.0


func _init() -> void:
	name = "Placing"
	Game.placing = self
	# Before the people move: an arm that is late lets the car float beside the hand.
	process_priority = -10


func _ready() -> void:
	Net.player_left.connect(func(slot: int, _who: String) -> void: _drop(slot))


# --- Beginning and end ---------------------------------------------------------------------------------------------------------

## These people have a car in their hand now. On every machine. `near`: it fell off there, so that is where it comes back
## to first, and whoever it belongs to hurries round the table.
func begin(slots: Array[int], until: float, near := Vector3.INF) -> void:
	for s in slots:
		if puts.has(s) or not Net.players.has(s):
			continue
		var pl := Net.players[s]
		var q := Game.crew.seat(s, pl.human)
		var p := Put.new()
		p.slot = s
		p.s = q.s
		p.until = until
		if near.is_finite():
			var w := Crew.whence(Room.on_table(near))
			p.fell = true
			p.s = fposmod(w.x, Crew.ONCE)
			p.depth = clampf(w.y, NEAR, FAR)
			q.haste = HURRY
			if s == Net.my_slot:
				# Nobody watches themselves run.
				q.s = p.s
				q.want = p.s
				q.speed = 0.0
		p.spot = _free(_map_at(p))
		var build := Game.run.first_build(s)
		p.build = build
		p.big = build.size
		var size := (CarModels.info(pl.car)["size"] as Vector3) * p.big
		p.tall = size.y * 0.5 * Room.SCALE
		p.long = size.z * Room.SCALE
		p.nose = deg_to_rad(q.person.prop_fact(q.person.own("car"), "nose_deg", 0.0))
		p.bot = pl.bot
		p.think = randf_range(0.3, 1.0)
		p.goal = Vector2(p.s, p.depth)
		p.car = CarVisual.make(pl.car, pl.worn)
		p.car.bolt(build)
		p.car.shrink_lights(Room.SCALE)
		p.car.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		Game.crew.add_child(p.car)
		puts[s] = p
		q.bending = true
		q.held = p.car
		q.eyes = s == Net.my_slot
		q.flick = -1.0
		q.lift = 0.0
		q.person.fingers = q.person.own("grip_car")
		q.person.fingers_t = 0.0
		q.person.wide = clampf((size.x * Room.SCALE * Crew.IN_HAND - 0.032) / 0.010, 0.0, 1.0)
		q.base = "idle_stand" if q.eyes else q.person.own("grip_car")
		q.person.play(q.base, 0.3)
		if s == Net.my_slot:
			_eye_fresh = true
			_moved = 0.0
			_come = 0.0 if glide else 1.0
			_come_from = Game.room.cam.global_transform
			_come_fov = Game.room.cam.fov
			_make_ring()
			Sfx.ui("car_pickup_from_box", -3.0)


func clear() -> void:
	for s: int in puts.keys():
		_drop(s)
	diving = false
	if _ring:
		_ring.visible = false


func _drop(slot: int) -> void:
	if not puts.has(slot):
		return
	var p := puts[slot]
	if p.car:
		p.car.queue_free()
	puts.erase(slot)
	var q: Crew.Seat = Game.crew.seats.get(slot)
	if q:
		q.haste = 1.0
		q.bending = false
		q.held = null
		q.eyes = false
		q.base = "idle_controller"
		if q.person:
			q.person.fingers = ""
			q.person.wide = 0.0
			q.person.headless(false)
			q.person.play(q.base, 0.4)


## I still have my car in my hand, or am on my way after it.
func mine() -> bool:
	return puts.has(Net.my_slot) or diving


func holding(slot: int) -> bool:
	return puts.has(slot) and not puts[slot].seated


## What is on the car in somebody's hand. Null: they hold none.
func build_of(slot: int) -> Build:
	return puts[slot].build if holding(slot) else null


## The table has other plans: whoever still holds their car lets go of it now.
func hurry() -> void:
	for p: Put in puts.values():
		if p.state == H.HOLD:
			p.until = minf(p.until, Net.now())
			p.clicked = true
			p.think = 0.0


func waiting() -> int:
	var n := 0
	for p: Put in puts.values():
		n += 0 if p.seated else 1
	return n


# --- Where it would go ---------------------------------------------------------------------------------------------------------

static func _map_at(p: Put) -> Vector3:
	var r := Room.off_table(Crew.over(p.s, p.depth, Room.TABLE_Y))
	return Vector3(r.x, 0.0, r.z)


## The nearest place where a car can stand: on the ground, not in a wall, not on somebody else.
func _free(p: Vector3) -> Vector3:
	var d := Game.arena.map.data
	for ring in 12:
		var n := 1 if ring == 0 else 6 + ring * 3
		for i in n:
			var a := TAU * i / n + ring * 0.7
			var q := p + Vector3(cos(a), 0, sin(a)) * ring * 2.5
			if absf(Crew.whence(Room.on_table(q)).y - (NEAR + FAR) * 0.5) < (FAR - NEAR) * 0.5 + 0.03 and _fits(d, q):
				q.y = d.height(q.x, q.z)
				return q
	return Vector3(p.x, d.height(p.x, p.z), p.z)


func _fits(d: MapData, q: Vector3) -> bool:
	if not d.inside(q.x, q.z, 22.0) or d.normal(q.x, q.z).y < 0.86:
		return false
	for o: Vector2 in [Vector2.ZERO, Vector2(2.2, 0), Vector2(-2.2, 0), Vector2(0, 2.2), Vector2(0, -2.2)]:
		if d.is_blocked(q.x + o.x, q.z + o.y) or d.is_hole(q.x + o.x, q.z + o.y):
			return false
	for c: Car in Game.cars.all.values():
		if Vector2(c.global_position.x - q.x, c.global_position.z - q.z).length() < 6.0:
			return false
	return Game.horde.flow == null or Game.horde.flow.on_land(q.x, q.z)


## Standing on the ground there, pointing the way the hand let go of it.
func stand(s: float, spot: Vector3, nose: float) -> Transform3D:
	var up := Game.arena.map.data.normal(spot.x, spot.z)
	var b := Crew.way(s).basis * Basis(Vector3.UP, nose)
	var x := b.x
	return Transform3D(Basis(x, up, x.cross(up)).orthonormalized(), spot)


# --- Moving the hand --------------------------------------------------------------------------------------------------------------

func _unhandled_input(e: InputEvent) -> void:
	var p: Put = puts.get(Net.my_slot)
	if p == null or p.state != H.HOLD or not listening():
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var m := (e as InputEventMouseMotion).screen_relative * 0.0011 * Settings.pct("game/mouse_sens")
		_shove(p, m.x, -m.y)


func listening() -> bool:
	return Game.room.shown and not Game.main.menu.visible and not Game.main.chat.typing()


func _shove(p: Put, right: float, deeper: float) -> void:
	# At a corner the hand turns on the spot while the feet go the long way round it.
	p.s = fposmod(p.s + clampf(right, -0.25, 0.25), Crew.ONCE)
	p.depth = clampf(p.depth + deeper, NEAR, FAR)
	_moved += absf(right) + absf(deeper)


func _physics_process(dt: float) -> void:
	if puts.is_empty():
		return
	_tick += 1
	var me: Put = puts.get(Net.my_slot)
	if me and me.state == H.HOLD:
		if listening():
			var v := Input.get_vector(&"steer_left", &"steer_right", &"brake", &"throttle", 0.15)
			if Inputs.using_pad:
				v = Vector2(Input.get_axis(&"steer_left", &"steer_right"), -Input.get_axis(&"pitch_down", &"pitch_up"))
			if v.length() > 0.05:
				_shove(me, v.x * 1.5 * dt, v.y * 0.8 * dt)
			if Input.is_action_just_pressed(&"fire") or Input.is_action_just_pressed(&"jump") or Input.is_action_just_pressed(&"ready"):
				me.clicked = true
		me.spot = _free(_map_at(me))
		if me.clicked or Net.now() > me.until:
			_down.rpc(me.slot, me.s, me.depth, me.spot)
		elif Net.online and _tick % SEND_EVERY == 0:
			_hand.rpc(me.slot, me.s, me.depth)
	if multiplayer.is_server():
		_bots(dt)
	for p: Put in puts.values():
		if p.state != H.HOLD:
			p.t += dt
			if p.t >= DOWN_SECS and not p.seated:
				p.seated = true
				_seat(p)
			if p.t >= SWITCH_AT and not p.on:
				p.on = true
				_noise("car_switch_click", p)
				_noise("car_motor_start", p)
			if p.t >= GONE_AT:
				p.state = H.DONE
	for s: int in puts.keys():
		if puts[s].state == H.DONE:
			_drop(s)


## Bots take a look round, change their mind once, and let go. Somebody whose time is up gets help from the host.
func _bots(dt: float) -> void:
	for p: Put in puts.values():
		if p.state != H.HOLD:
			continue
		if not p.bot:
			if Net.now() > p.until + 1.5:
				_down.rpc(p.slot, p.s, p.depth, _free(_map_at(p)))
			continue
		p.think -= dt
		p.s = fposmod(p.s + clampf(Crew.between(p.s, p.goal.x), -0.9 * dt, 0.9 * dt), Crew.ONCE)
		p.depth = move_toward(p.depth, p.goal.y, 0.5 * dt)
		if _tick % SEND_EVERY == 0 and Net.online:
			_hand.rpc(p.slot, p.s, p.depth)
		if p.think <= 0.0:
			if p.clicked:
				_down.rpc(p.slot, p.s, p.depth, _free(_map_at(p)))
				p.think = 99.0
			else:
				p.goal = Vector2(p.s + randf_range(-0.7, 0.7), randf_range(NEAR + 0.1, FAR - 0.1))
				p.think = randf_range(1.3, 3.4)
				p.clicked = true


@rpc("any_peer", "call_remote", "unreliable_ordered", 1)
func _hand(slot: int, s: float, depth: float) -> void:
	var p: Put = puts.get(slot)
	if p == null or p.state != H.HOLD or not _may(slot) or not is_finite(s) or not is_finite(depth):
		return
	p.s = fposmod(s, Crew.ONCE)
	p.depth = clampf(depth, NEAR, FAR)


@rpc("any_peer", "call_local", "reliable")
func _down(slot: int, s: float, depth: float, spot: Vector3) -> void:
	var p: Put = puts.get(slot)
	if p == null or p.state != H.HOLD or not _may(slot) or not spot.is_finite() or not is_finite(s) or not is_finite(depth):
		return
	p.s = fposmod(s, Crew.ONCE)
	p.depth = clampf(depth, NEAR, FAR)
	p.spot = spot
	p.state = H.DOWN
	p.t = 0.0


## The owner may say so, and so may the host.
func _may(slot: int) -> bool:
	var from := multiplayer.get_remote_sender_id()
	return from in [0, 1] or (Net.players.has(slot) and Net.players[slot].peer == from)


## The wheels touch the ground: from now on it is a car like any other.
func _seat(p: Put) -> void:
	var xf := stand(p.s, p.spot, p.nose)
	Game.run.seat(p.slot, Transform3D(xf.basis, xf.origin + Vector3.UP * 0.55))
	_noise("car_place_on_table" if p.slot == Net.my_slot or Game.crew.big else "car_set_down", p)
	if Game.crew.big:
		Game.vfx.smoke(p.spot + Vector3.UP * 0.4, 2.2, 0.5)


## My own hand is close to my ears, the others are across the table, and for whoever drives already they are thunder.
func _noise(id: String, p: Put) -> void:
	if Game.crew.big:
		Sfx.at(id, p.spot + Vector3.UP, 2.0)
	elif p.slot == Net.my_slot:
		Sfx.ui(id)
	else:
		Sfx.at(id, Room.on_table(p.spot))


# --- What it looks like ------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if puts.is_empty() and not diving:
		return
	for p: Put in puts.values():
		_show(p, dt)
	if Game.room.shown:
		_look(dt)


func _show(p: Put, dt: float) -> void:
	var q: Crew.Seat = Game.crew.seats.get(p.slot)
	if q == null:
		return
	var d := Game.arena.map.data
	var m := _map_at(p)
	if p.state == H.HOLD and p.slot != Net.my_slot:
		p.spot = Vector3(m.x, d.height(m.x, m.z), m.z)
	# Where there was no room for a car the hand went for the next best place, and the feet go with it.
	q.want = p.s if Vector2(m.x - p.spot.x, m.z - p.spot.z).length() < 1.0 else Crew.whence(Room.on_table(p.spot)).x
	var ground := Room.on_table(p.spot)
	var low := smoothstep(0.0, DOWN_SECS, p.t) if p.state != H.HOLD else 0.0
	var big := lerpf(Crew.IN_HAND, 1.0, low)
	var want := ground + Vector3.UP * lerpf(HOVER, p.tall, low)
	if p.fresh:
		p.at = want + Vector3.UP * 0.1
		p.fresh = false
	var k := 1.0 - exp(-dt * (13.0 if p.state == H.HOLD else 60.0))
	p.at = p.at.lerp(want, k)
	var up := smoothstep(DIVE_AT, GONE_AT, p.t) if p.state != H.HOLD else 0.0
	q.hand = p.at
	q.lift = up * 0.35
	q.flick = (p.t - FLICK_AT) * FLICK_RATE if p.state != H.HOLD and p.t > FLICK_AT else -1.0
	if q.person and q.flick >= 0.0:
		q.person.fingers = q.person.own("flick_switch")
		q.person.fingers_t = q.flick
		q.person.wide = move_toward(q.person.wide, 0.0, dt * 6.0)
	q.look = p.at
	p.car.visible = not p.seated
	if p.fell and p.slot != Net.my_slot:
		# On their way round the table it stays in their pocket.
		q.bending = absf(Crew.between(q.s, q.want)) < 0.9
		p.car.visible = p.car.visible and q.bending
	var held := Crew.way(q.s).basis * Basis(Vector3.UP, p.nose)
	q.turned = Basis(held.get_rotation_quaternion().slerp(stand(p.s, p.spot, p.nose).basis.get_rotation_quaternion(), low))
	q.held_size = Room.SCALE * CarModels.SIZE * p.big * big
	q.held_half = p.tall * big
	q.held_long = p.long * big
	if p.slot == Net.my_slot and Game.room.shown:
		_my_eyes(q, ground, dt)
	if p.slot == Net.my_slot and _ring:
		_ring.visible = p.state == H.HOLD and Game.room.shown
		if _ring.visible:
			var n := d.normal(p.spot.x, p.spot.z)
			var x := Vector3.RIGHT.slide(n).normalized()
			var beat := 1.0 + 0.06 * sin(Time.get_ticks_msec() * 0.006)
			_ring.transform = Transform3D(Basis(x, n, x.cross(n)).scaled(Vector3.ONE * beat), ground + n * 0.0025)


## The eyes hang behind and above the hand, wherever it goes.
func _my_eyes(q: Crew.Seat, ground: Vector3, dt: float) -> void:
	var w := Crew.way(q.s).basis
	var from := ground + Vector3.UP * HOVER + w * EYE
	var want := Transform3D(w * Basis(Vector3.RIGHT, -DOWN), from)
	if _eye_fresh:
		_eye = want.translated(w * Vector3(0.0, 0.25, 0.30))
		_eye_fresh = false
	var k := 1.0 - exp(-dt * 7.0)
	_eye = Transform3D(Basis(_eye.basis.get_rotation_quaternion().slerp(want.basis.get_rotation_quaternion(), k)), _eye.origin.lerp(want.origin, k))
	q.eye = _eye.origin


## Out of my own eyes, and after my car once it is down.
func _look(dt: float) -> void:
	var cam := Game.room.cam
	var me: Put = puts.get(Net.my_slot)
	if diving:
		_dive += dt / DIVE_SECS
		var c := Game.my_car()
		if c == null or _dive >= 1.0:
			diving = false
			Game.main.to_table()
			return
		_follow_down(cam, c)
		return
	if me == null:
		return
	var q: Crew.Seat = Game.crew.seats.get(Net.my_slot)
	if q == null or q.person == null:
		return
	cam.free = true
	if _come < 1.0:
		_come_home(cam, q, dt)
	else:
		q.person.headless(true)
		cam.global_transform = _eye
		cam.fov = 58.0
	cam.blur(cam.global_position.distance_to(q.hand), 0.07)
	# So that one can see what one is so proud of.
	Game.room.spotlight(_eye.origin + _eye.basis * Vector3(-0.35, 0.30, 0.10), q.hand, 0.42)
	if me.seated and Game.run.phase == Run.P.RISE:
		# Something is getting up over there, and everybody is looking at it already.
		Game.room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
		_drop(me.slot)
		Game.main.to_table()
		return
	if me.state != H.HOLD and me.t >= DIVE_AT and me.seated:
		Game.room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
		diving = true
		_dive = 0.0
		_dive_from = cam.global_transform
		_dive_fov = cam.fov
		Sfx.ui("camera_dive")


## Into my own head, from wherever the camera has been looking at us. The head makes room just before it arrives.
func _come_home(cam: RoomCam, q: Crew.Seat, dt: float) -> void:
	_come = minf(1.0, _come + minf(dt, 0.04) / COME_SECS)
	var k := smoothstep(0.0, 1.0, _come)
	var at := _come_from.origin.lerp(_eye.origin, k) + Vector3.UP * COME_ARC * sin(PI * k)
	cam.global_transform = Transform3D(Basis(_come_from.basis.get_rotation_quaternion().slerp(_eye.basis.get_rotation_quaternion(), smoothstep(0.1, 1.0, k))), at)
	cam.fov = lerpf(_come_fov, 58.0, k)
	q.person.headless(at.distance_to(_eye.origin) < 0.55)


## From the eyes to just behind the car. The closer, the slower, so that it feels like one steady fall.
func _follow_down(cam: RoomCam, c: Car) -> void:
	var k := smoothstep(0.0, 1.0, _dive)
	var end := chase(c)
	var mid := Room.on_table(c.get_global_transform_interpolated().origin)
	var a := _dive_from.origin - mid
	var b := end.origin - mid
	var far := exp(lerpf(log(a.length()), log(b.length()), k))
	cam.global_transform = Transform3D(Basis(_dive_from.basis.get_rotation_quaternion().slerp(end.basis.get_rotation_quaternion(), smoothstep(0.15, 1.0, k))),
		mid + a.normalized().slerp(b.normalized(), k) * far)
	cam.fov = lerpf(_dive_fov, float(Settings.num("video/fov")), k)
	cam.blur(far, lerpf(0.09, 0.03, k))


## Where the camera of whoever drives this car is, seen from the room.
static func chase(c: Car) -> Transform3D:
	var t := Game.cam.standard(c)
	return Transform3D(t.basis, Room.on_table(t.origin))


## Behind the loading screen.
func rehearse(on_: bool) -> void:
	_make_ring()
	_ring.visible = on_
	_ring.position = Vector3(0.0, Room.RIM_Y + 0.1, 0.0)


func _make_ring() -> void:
	if _ring == null:
		_ring = MeshInstance3D.new()
		var t := TorusMesh.new()
		t.inner_radius = 0.0325
		t.outer_radius = 0.0355
		t.rings = 48
		t.ring_segments = 6
		_ring.mesh = t
		_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		Game.room.add_child(_ring)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Net.colour(Net.my_slot) * 1.6
	_ring.material_override = m
	_ring.scale = Vector3(1, 0.3, 1)
