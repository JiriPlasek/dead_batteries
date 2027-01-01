class_name Car
extends RigidBody3D
## An RC car. The player who owns it simulates it here; everybody else sees it move along the states they receive.
## The body is handled by hand (custom integrator): four springs, a steering model and Rocket League style air control.

signal jumped(kind: String)
signal landed(fall_speed: float, drop: float)
signal slammed(power: float)
signal bumped(strength: float, where: Vector3, normal: Vector3)
signal crashed(speed: float, lost: float, where: Vector3)       ## Into something that did not give way: how fast it was, how much of that is gone.
signal flipped(dir: Vector3)
signal downed
signal revived

const T := preload("res://car/car_tuning.gd")

class Wheel:
	var at := Vector3.ZERO
	var radius := 0.4
	var hit := false
	var dist := 0.0
	var squash := 0.0
	var last := 0.0
	var point := Vector3.ZERO
	var normal := Vector3.UP
	var spin := 0.0
	var front := false

var slot := 0
var build: Build
var def: Content.CarDef
var control := CarInput.new()
var look: Dictionary = {}
var big := 1.0                      ## How much bigger or smaller it is than it was built. Everything it is measured with follows.

## True on the machine that decides what this car does.
var mine := false
var alive := true

var hp := 120.0
var shield := 0.0
var battery := 100.0
var battery_free := 0.0            ## Seconds of free nitro (pickups, items).
var going_flat := false            ## It has run away for too long (Nerve).
var dents := 0                     ## Times it has gone down since somebody last beat them out. It can take less for each.

var grounded := false
var fresh := false                     ## Just put down somewhere and not on its wheels yet: the keys don't tip it over.
var wheels_down := 0
var ground_normal := Vector3.UP
var speed := 0.0                    ## Along the nose, signed.
var sideways := 0.0
var air_time := 0.0
var turned := Vector3.ZERO         ## How far it has turned about its own axes since it left the ground. What a flip does by itself is not in it.
var top_height := 0.0
var sliding := false
var boosting := false
var flipping := 0.0
var slamming := false
var stunned := 0.0
var slowed := 0.0                   ## 0..1, from glue, acid and tractor beams.
var hover := false
var safe := 0.0                     ## Seconds in which nothing hurts.
var last_hurt := -99.0
var airbags := 0
var lives_used := 0                 ## Calls from the payphone in this act.
var down_t := 0.0                   ## Seconds since the battery died.
var revive := 0.0                   ## How far the jump start has got, 0..1.
var helped := 0                     ## How many friends are inside the circle of this dead car.
var arsenal: Arsenal
var gadgets: Gadgets
var steer_now := 0.0
var in_pipe := false
var beamed := 0.0                   ## Seconds since a shaft of light last had it, counted down.
var hauler: Foe                     ## The saucer whose beam has hold of it.
var riders: Array[Foe] = []         ## Who has got hold of it and will not let go.
var light_at := Vector3.INF         ## The middle of the light that is carrying it off, and there is a way out of. INF: none.
var deck: Deck                      ## What it stands on, when that is going somewhere by itself.
var clamped := 0.0                  ## Seconds until the clamp on its wheel comes off.
var webbed := 0.0                   ## Seconds until the last thread of a spider's web tears.
var crash_at := 0.0                 ## From when on the next wall hurts again.
var bend := 0.0                     ## How quickly its way is turning, in rad/s. Whoever shoots at it counts on that.
var _heading := 0.0

var wheels: Array[Wheel] = []
var cols := CollisionShape3D.new()

var _jump_t := -1.0
var _since_jump := 9.0
var _coyote := 0.0
var _air_jumps := 1
var _grip := T.GRIP
var _flip_axis := Vector3.ZERO
var _flip_t := 0.0
var _flip_vy := 0.0
var _boost_rest := 9.0
var _lying := 0.0                       ## Seconds on its roof or its side,
var _bed := Vector3.UP                 ## the slope of what it is lying on,
var _over := 0.0                       ## and how long it still takes to roll off it.
var _over_spin := Vector3.ZERO
var _over_done := false                ## It has just done that. The same key does not go on turning it in the air.
var _prev_v := Vector3.ZERO
var _slam_from := 0.0
var _want_xf: Transform3D
var _want_v := Vector3.ZERO
var _teleport := false
var _push := Vector3.ZERO
var _spin_push := Vector3.ZERO
var _query := PhysicsRayQueryParameters3D.new()
var _level_n := Vector3.UP
var _level_t := 0.0
var _rot_idle := 0.0
var _thud := 0.0
## Per unit of mass. Shrinks with the square of the size.
const INERTIA := Vector3(1.6, 1.8, 0.75) * T.SIZE * T.SIZE
var _iinv := Vector3.ONE / INERTIA
var _damp := 1.0                       ## Softer springs want less damping.
var _last_ground := Vector3.ZERO
var _free_ground := Vector3.INF
var _last_ground_t := 0.0
var _net: Array[Dictionary] = []
var _off_deck := 0.0


func _init() -> void:
	collision_layer = 2
	collision_mask = 1 | 2 | 4 | Boss.SOLID | Boss.DECK
	custom_integrator = true
	continuous_cd = true
	can_sleep = false
	contact_monitor = true
	max_contacts_reported = 6
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0, 0.52 * T.SIZE, 0)
	var pm := PhysicsMaterial.new()
	pm.friction = 0.12
	pm.bounce = 0.18
	physics_material_override = pm
	add_child(cols)


func setup(slot_: int, build_: Build, mine_: bool) -> void:
	slot = slot_
	mine = mine_
	name = "Car%d" % slot
	build = build_
	wheels.clear()
	for k: String in ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]:
		var w := Wheel.new()
		w.front = k.begins_with("wheel_f")
		wheels.append(w)
	_measure(build.size)
	freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	freeze = not mine
	_query.collision_mask = 1 | 4 | Boss.DECK
	_query.exclude = [get_rid()]
	_query.hit_back_faces = true
	refresh(true)


## Everything about the car that has a length or a weight, for a car this much bigger than it was built. It has to sit on
## its springs, turn and tip over the way it always did, only larger.
func _measure(k: float) -> void:
	big = k
	def = Content.cars[build.car] if k == 1.0 else Content.cars[build.car].scaled(k)
	mass = 10.0 * def.mass
	inertia = INERTIA * k * k * mass
	_iinv = Vector3.ONE / (INERTIA * k * k)
	_damp = 1.0 / sqrt(k)
	center_of_mass = Vector3(0, 0.52 * T.SIZE * k, 0)
	var info := CarModels.info(build.car)
	var names: Array[String] = ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]
	for i in wheels.size():
		wheels[i].at = (info["wheels"][names[i]] as Vector3) * k
		wheels[i].radius = float(info["radius"]) * k
		wheels[i].last = 0.0
	cols.shape = CarModels.hull(build.car, k)


## Call after anything changed in the build.
func refresh(full := false) -> void:
	var old := hp / maxf(max_hp(), 1.0)
	build.recompute()
	if not is_equal_approx(build.size, big):
		_measure(build.size)
	hp = max_hp() if full else clampf(maxf(hp, 0.0), 0.0, max_hp())
	if not full and old >= 0.999:
		hp = max_hp()
	battery = build.battery if full else minf(battery, build.battery)
	_air_jumps = air_jumps()


## What it has left and what it has used up, for the car that is put down in its place...
func left_over() -> Dictionary:
	return {"hp": hp, "battery": battery, "airbags": airbags, "lives": lives_used, "dents": dents, "at": Net.now(),
		"stock": arsenal.special_stock if arsenal else 1, "cool": arsenal.special_cool if arsenal else 0.0,
		"toll": arsenal.toll if arsenal else 0, "gift": arsenal.gift if arsenal else false}


## ...which goes on where the other one stopped. Its special has been charging in the meantime.
func take_over(d: Dictionary) -> void:
	dents = int(d["dents"])
	hp = clampf(float(d["hp"]), 1.0, max_hp())
	battery = minf(float(d["battery"]), build.battery)
	airbags = int(d["airbags"])
	lives_used = int(d["lives"])
	if arsenal:
		arsenal.special_stock = mini(int(d["stock"]), arsenal.special_max())
		arsenal.special_cool = maxf(0.0, float(d["cool"]) - (Net.now() - float(d["at"])))
		arsenal.toll = int(d["toll"])
		arsenal.gift = bool(d["gift"])


## Once a tick, for every car at the table, whoever drives it: is it going round in circles?
func watch_way(dt: float) -> void:
	var v := Vector2(linear_velocity.x, linear_velocity.z)
	var now := atan2(-v.x, -v.y)
	var turns := clampf(angle_difference(_heading, now) / maxf(dt, 0.001), -2.6, 2.6) if v.length() > 5.0 and alive else 0.0
	_heading = now
	bend = lerpf(bend, turns, 1.0 - exp(-6.0 * dt))


## How far from here it will be so many seconds from now if nobody does anything about it. `round_`: how much of a turn whoever
## is asking takes into account, from nothing (they think it goes straight on) to 1.
func soon(secs: float, round_ := 1.0) -> Vector3:
	var out := linear_velocity * secs
	var a := clampf(bend * round_ * secs, -2.4, 2.4) * 0.5
	if absf(a) < 0.02:
		return out
	var flat := Vector3(out.x, 0.0, out.z).rotated(Vector3.UP, a) * (sin(a) / a)      # The chord of the arc.
	return Vector3(flat.x, out.y, flat.z)


## Half way up the bodywork: where people aim.
func middle() -> Vector3:
	return global_position + global_basis.y * def.size.y * 0.5


func max_hp() -> float:
	return full_hp() * (1.0 - dented())


## What it could take without a dent in it.
func full_hp() -> float:
	return build.max_hp if build else 100.0


## The share of its health that is gone until somebody repairs it.
func dented() -> float:
	return minf(Difficulty.at().dent * dents, T.MOST_DENTED)


## How long somebody has to stand in the circle with their cables. It takes longer every time, until the dents are beaten out.
func jump_secs() -> float:
	return Difficulty.at().revive_secs * (1.0 + Difficulty.at().tired * clampi(dents - 1, 0, 4))


func air_jumps() -> int:
	return 1 + int(build.fx("air_jumps")) + (1 if build.car == "low_life" else 0)


# --- Being moved by the game ------------------------------------------------------------------------------------------

func place(xf: Transform3D, v := Vector3.ZERO) -> void:
	_want_xf = xf
	_want_v = v
	_teleport = true
	if not mine or freeze:
		global_transform = xf
	reset_physics_interpolation()
	air_time = 0.0
	flipping = 0.0
	slamming = false
	fresh = true


## An outside push: explosions, hooves, somebody bigger. v is a change of speed for a car of mass 1.
func shove(v: Vector3, spin := Vector3.ZERO) -> void:
	_push += v / sqrt(def.mass)
	_spin_push += spin


# --- Simulation -------------------------------------------------------------------------------------------------------

func _integrate_forces(s: PhysicsDirectBodyState3D) -> void:
	if not mine:
		return
	var dt := s.step
	if _teleport:
		_teleport = false
		turned = Vector3.ZERO
		s.transform = _want_xf
		s.linear_velocity = _want_v
		s.angular_velocity = Vector3.ZERO
		_prev_v = _want_v
		for w in wheels:
			w.last = 0.0
		return
	var xf := s.transform
	var v := s.linear_velocity
	var av := s.angular_velocity
	var up := xf.basis.y
	var fwd := -xf.basis.z
	_contacts(s, v)

	v.y -= T.GRAVITY * dt * _gravity_scale(v)
	v = _lifted(v, xf.origin, dt)
	light_at = Vector3.INF
	if hauler:
		v = _hauled(v, xf.origin, dt)
	elif Game.boss:
		v = Game.boss.pull(self, v, xf.origin, dt)
	v += _push
	av += _spin_push
	_push = Vector3.ZERO
	_spin_push = Vector3.ZERO
	stunned = maxf(0.0, stunned - dt)
	slowed = maxf(0.0, slowed - dt * 1.2)
	clamped = maxf(0.0, clamped - dt)
	webbed = maxf(0.0, webbed - dt * (3.0 if boosting or flipping > 0.0 else 1.0))
	_since_jump += dt

	# On something that moves, everything from here on is as seen from there.
	var ride := Vector3.ZERO
	var turning := Vector3.ZERO
	if deck:
		_off_deck += dt
		if not is_instance_valid(deck) or not deck.is_inside_tree() or _off_deck > 0.12:
			deck = null
		else:
			ride = deck.pace(xf.origin)
			turning = deck.turning()
			v -= ride
			av -= turning

	var c := control
	if not alive or stunned > 0.0:
		c = _idle
		c.jump_pressed = false

	# Springs
	var space := s.get_space_state()
	var com := xf * center_of_mass
	wheels_down = 0
	var nsum := Vector3.ZERO
	var psum := Vector3.ZERO
	var jumping := _since_jump < 0.09
	for w in wheels:
		var top := xf * (w.at + Vector3(0, T.RAY_UP * big, 0))
		var reach := (T.RAY_UP + T.DROOP) * big + w.radius
		_query.from = top
		_query.to = top - up * reach
		var hit := space.intersect_ray(_query)
		w.hit = false
		if hit.is_empty() or jumping:
			w.squash = move_toward(w.squash, -T.DROOP * big, dt * 4.0)
			w.last = 0.0
			continue
		var n: Vector3 = hit["normal"]
		if n.dot(up) < 0.0:
			n = -n
		if n.dot(up) < 0.25:
			w.last = 0.0
			continue
		var p: Vector3 = hit["position"]
		w.dist = top.distance_to(p)
		w.squash = (T.RAY_UP + T.SAG) * big + w.radius - w.dist
		w.point = p
		w.normal = n
		if w.squash > -T.DROOP * big * 0.35:
			w.hit = true
			wheels_down += 1
			if hit["collider"] is Deck:
				deck = hit["collider"]
				_off_deck = 0.0
			nsum += n
			psum += p
		if w.squash > 0.0:
			var arm := p - com
			var pv := (v + av.cross(arm)).dot(n)
			var f := T.SPRING / big * 0.25 * minf(w.squash, T.TRAVEL * big) - (T.DAMP_IN if pv < 0.0 else T.DAMP_OUT) * _damp * 0.25 * pv
			if w.squash > T.TRAVEL * big * 0.8 and pv < 0.0:
				f -= pv * 9.0
			f = maxf(f, 0.0)
			v += n * f * dt
			av += _inv_inertia(xf.basis, arm.cross(n * f)) * dt

	var was := grounded
	grounded = wheels_down >= 3 or (wheels_down == 2 and was)
	if wheels_down > 0:
		ground_normal = ground_normal.lerp((nsum / wheels_down).normalized(), 0.55).normalized()

	if grounded and not was:
		_on_land(v, xf)
	if grounded:
		fresh = false
		_over = 0.0
		_over_done = false
		air_time = 0.0
		turned = Vector3.ZERO
		_coyote = T.COYOTE
		top_height = xf.origin.y
		if _since_jump > 0.12:
			_air_jumps = air_jumps()
		flipping = 0.0
		if ground_normal.y > 0.75 and speed_total() > 1.0 and deck == null:
			_last_ground = xf.origin
			if speed_total() > 9.0 and Engine.get_physics_frames() % 30 == slot and Game.arena and Game.arena.map and Game.horde.flow.on_land(xf.origin.x, xf.origin.z) \
					and absf(xf.origin.y - Game.ground(xf.origin)) < 1.5:
				_free_ground = xf.origin
	else:
		air_time += dt
		_coyote -= dt
		top_height = maxf(top_height, xf.origin.y)

	# No sweep test on the ground: where the bend of a ramp presses a fast car down, the sweep can catch an edge with the
	# belly of the car and throw it up.
	var sweep := air_time > 0.15
	if continuous_cd != sweep:
		set_deferred("continuous_cd", sweep)
	speed = v.dot(fwd)
	sideways = v.dot(xf.basis.x)
	boosting = false

	if grounded and _since_jump > 0.09:
		_drive(v, av, xf, c, dt)
		v = _v
		av = _av
	else:
		_fly(v, av, xf, c, dt)
		v = _v
		av = _av

	_get_up(s, v, av, xf, c, dt)           # First: on its roof a jump is not a jump, it would only press it down.
	v = _v
	av = _av
	_jumps(v, av, xf, c, dt)
	v = _v
	av = _av
	_battery(dt, c)

	# A slam ends planted on the ground, not bouncing off it.
	if _thud > 0.0:
		_thud -= dt
		if v.y > 0.0 and _since_jump > 0.2:
			v.y *= 0.55

	v += ride
	av += turning
	if v.length() > T.HARD_SPEED:
		v = v.normalized() * T.HARD_SPEED
	if av.length() > 14.0:
		av = av.normalized() * 14.0
	if not v.is_finite() or not av.is_finite():
		v = Vector3.ZERO
		av = Vector3.ZERO
	s.linear_velocity = v
	s.angular_velocity = av
	_prev_v = v
	c.jump_pressed = false


var _v := Vector3.ZERO
var _av := Vector3.ZERO
var _idle := CarInput.new()


func speed_total() -> float:
	return linear_velocity.length()


func _inv_inertia(b: Basis, t: Vector3) -> Vector3:
	return b * ((b.transposed() * t) * _iinv)


const BEAM_SPEED := 31.0
const BEAM_PULL := 74.0


## In a shaft of light: up, and towards the middle of it.
func _lifted(v: Vector3, at: Vector3, dt: float) -> Vector3:
	beamed = maxf(0.0, beamed - dt)
	if Game.arena == null or Game.arena.map == null:
		return v
	var b := Game.arena.map.data.beam_at(at)
	if b.is_empty():
		return v
	beamed = 0.25
	var to := Vector3(float(b["x"]) - at.x, 0.0, float(b["z"]) - at.z)
	var side := Vector3(v.x, 0.0, v.z).lerp(to * 2.5, 1.0 - exp(-5.0 * dt))
	return Vector3(side.x, move_toward(v.y, BEAM_SPEED, BEAM_PULL * dt), side.z)


const HAUL := 13.0                  ## How hard a saucer pulls towards the middle of its light. Nitro is stronger and a flip is quicker.
const BREAK_OUT := 24.0             ## What nitro is worth on top in there.


## Off the ground, whether it likes it or not. Whoever gets out of the middle is rid of it.
func _hauled(v: Vector3, at: Vector3, dt: float) -> Vector3:
	var to := hauler.show - at
	var side := Vector3(to.x, 0.0, to.z)
	light_at = hauler.show
	if not alive or not hauler.alive or hauler.doomed > 0.0 or hauler.grip != slot or hauler.stun > 0.0 or hauler.frost > 0.0 \
			or Net.now() > hauler.grip_till or side.length() > Horde.BEAM_OUT or slamming:
		hauler = null
		light_at = Vector3.INF
		return v
	beamed = 0.25
	var along := Vector3(v.x, 0.0, v.z).move_toward(Vector3(hauler.vel.x, 0.0, hauler.vel.z) + side * 1.7, HAUL * dt)
	return Vector3(along.x, move_toward(v.y, clampf((to.y - 4.2) * 1.8, -5.0, 9.0), 52.0 * dt), along.z)


func _gravity_scale(v: Vector3) -> float:
	var w := 1.0
	if Game.arena and Game.arena.map:
		w = Game.arena.map.data.weight(global_position)
		if Game.boss:
			w *= Game.boss.weight(global_position)
	if slamming:
		w = 1.0
	if flipping > 0.0 and _flip_t < 0.22:
		return 0.15 * w
	if hover or (build and build.fx("float") > 0.0 and control.jump and v.y < 0.0 and not grounded and not slamming):
		return 0.32 * w
	return w


func _drive(v: Vector3, av: Vector3, xf: Transform3D, c: CarInput, dt: float) -> void:
	var n := ground_normal
	var fwd := (-xf.basis.z - n * (-xf.basis.z).dot(n)).normalized()
	var right := fwd.cross(n).normalized()
	var vf := v.dot(fwd)
	var vr := v.dot(right)
	if webbed > 0.0:
		slowed = maxf(slowed, minf(0.3 + webbed * 0.14, 0.7))
	var top := T.SPEED * build.speed * (1.0 - slowed * 0.6)
	var max_boost := T.BOOST_SPEED * lerpf(1.0, build.speed, 0.6)

	# Along the nose
	var a := 0.0
	var push := c.throttle
	if c.boost and battery > 0.5 and alive:
		boosting = true
		if push > -0.1:
			push = 1.0
	if absf(push) > 0.02:
		if vf * push < -0.4:
			a = signf(push) * T.BRAKE
		else:
			var x := absf(vf) / top
			var pull := T.ACCEL * build.accel * (1.0 - 0.72 * clampf(x / 0.86, 0.0, 1.0))
			if x > 0.86:
				pull *= clampf((1.0 - x) / 0.14, 0.0, 1.0)
			a = push * pull
			if push < 0.0 and vf < -15.0:
				a = 0.0
		if absf(vf) > top and vf * push > 0.0 and not boosting:
			a = -signf(vf) * 5.0
	else:
		a = -signf(vf) * minf(T.COAST, absf(vf) / dt * 0.5)
	if boosting and vf < max_boost:
		a += T.BOOST_ACCEL * build.accel * clampf((max_boost - vf) / 5.0, 0.0, 1.0)
	vf += a * dt

	# Sideways
	sliding = c.slide and absf(vf) + absf(vr) > 4.0
	if sliding:
		_grip = T.GRIP_SLIDE
	else:
		_grip = move_toward(_grip, T.GRIP, (T.GRIP - T.GRIP_SLIDE) / T.GRIP_RETURN * dt)
	var before := vr
	vr *= exp(-_grip * dt)
	# What grip takes from the side it gives to the front, so leaving a slide is an exit, not a stop.
	if absf(vf) > 3.0 and c.throttle > 0.1:
		vf += signf(vf) * (absf(before) - absf(vr)) * 0.42
	var vn := v.dot(n)
	v = fwd * vf + right * vr + n * vn

	# Hold on to walls and loops
	var steep := 1.0 - n.y
	v -= n * (T.STICK + T.STICK_WALL * steep * clampf(v.length() / 11.0, 0.0, 1.0)) * dt

	# Steering
	steer_now = move_toward(steer_now, c.steer, dt * 9.0)
	var k := T.curvature(absf(vf)) * build.turn
	if sliding:
		k *= lerpf(T.SLIDE_TURN_SLOW, T.SLIDE_TURN, smoothstep(9.0, 22.0, absf(vf)))
	var want := -steer_now * vf * k
	if clamped > 0.0:
		slowed = maxf(slowed, 0.85)
		want -= 0.045 * vf              # It drags on that side: the clamp is on the front right wheel.
	if build.fx("tipsy") > 0.0 and absf(vf) > 8.0:
		want += sin(Time.get_ticks_msec() * 0.0011 + slot) * 0.16 * minf(build.fx("tipsy"), 3.0)
	var yaw := av.dot(n)
	yaw += (want - yaw) * (1.0 - exp(-T.STEER_RATE * (0.55 if sliding else 1.0) * dt))
	# Keep the wheels flat on whatever they stand on
	var rest := av - n * av.dot(n)
	rest += xf.basis.y.cross(n) * 34.0 * dt
	rest *= exp(-5.5 * dt)
	av = n * yaw + rest
	_v = v
	_av = av


func _fly(v: Vector3, av: Vector3, xf: Transform3D, c: CarInput, dt: float) -> void:
	sliding = false
	_grip = T.GRIP
	steer_now = move_toward(steer_now, c.steer, dt * 9.0)
	var fwd := -xf.basis.z
	if c.boost and battery > 0.5 and alive and not slamming:
		boosting = true
		var cap := T.BOOST_SPEED * lerpf(1.0, build.speed, 0.6)
		var add := fwd * T.AIR_BOOST * lerpf(1.0, build.air, 0.5) * dt
		var nv := v + add
		if nv.length() > cap and nv.length() > v.length():
			nv = nv.normalized() * maxf(v.length(), cap)
		v = nv
		if light_at != Vector3.INF:
			# The light carries it, so nitro has nothing else to do than to get it out: along the ground, where the nose points.
			var out := Vector3(fwd.x, 0.0, fwd.z)
			if out.length() < 0.35:
				out = Vector3(xf.origin.x - light_at.x, 0.0, xf.origin.z - light_at.z)
			v += out.normalized() * BREAK_OUT * dt
	v += fwd * c.throttle * T.AIR_THROTTLE * dt

	if flipping > 0.0:
		_flip_t += dt
		flipping -= dt
		if _flip_t < 0.16:
			v.y = lerpf(v.y, _flip_vy, 1.0 - exp(-22.0 * dt))
		av = _flip_axis * (TAU / T.DODGE_TIME) * (1.0 if flipping > 0.0 else 0.12)
	elif _over > 0.0:
		_over -= dt
		av = _over_spin * (1.0 if _over > 0.0 else 0.1)
	elif slamming:
		v.y = maxf(minf(v.y, -20.0) - 160.0 * dt, -T.SLAM_SPEED)
		var tilt := xf.basis.y.cross(Vector3.UP)
		av += (tilt * 80.0 - av * 14.0) * dt
	else:
		var b := xf.basis
		var p := av.dot(b.x)
		var y := av.dot(b.y)
		var r := av.dot(b.z)
		var A := build.air
		var pitch := 0.0 if light_at != Vector3.INF and boosting else c.pitch
		var yaw := c.yaw
		var roll := c.roll
		if _over_done and absf(c.steer) < 0.2:
			_over_done = false
		if _over_done or wheels_down >= 2 and xf.basis.y.dot(ground_normal) > 0.7:
			yaw = 0.0                      # Two wheels are down and the others are about to be.
			roll = 0.0
		p += (pitch * T.PITCH * A - p * T.PITCH_DAMP * (1.0 - absf(pitch))) * dt
		y += (-yaw * T.YAW * A - y * T.YAW_DAMP * (1.0 - absf(yaw))) * dt
		r += (-roll * T.ROLL * A - r * lerpf(T.ROLL_STOP, T.ROLL_DAMP, minf(absf(roll) * 2.0, 1.0))) * dt
		var most := T.MAX_SPIN * maxf(1.0, A)
		var tumble := Vector2(p, y).limit_length(most)
		r = clampf(r, -T.MAX_ROLL * maxf(1.0, A), T.MAX_ROLL * maxf(1.0, A))
		av = b.x * tumble.x + b.y * tumble.y + b.z * r
		turned += Vector3(tumble.x, tumble.y, r) * dt
		_rot_idle = _rot_idle + dt if absf(pitch) + absf(yaw) + absf(roll) < 0.12 else 0.0
		if (Settings.on("game/air_assist") or slot != Net.my_slot) and _rot_idle > 0.12 and alive:
			_level_t -= dt
			if _level_t <= 0.0:
				_level_t = 0.05
				_level_n = _landing_normal(v, xf.origin)
			var k := clampf((_rot_idle - 0.12) * 4.0, 0.0, 1.0)
			var tilt := xf.basis.y.cross(_level_n)
			if xf.basis.y.dot(_level_n) < -0.7:
				tilt = xf.basis.z
			var flat := av - xf.basis.y * av.dot(xf.basis.y)
			av += (tilt * T.LEVEL_FORCE - flat * T.LEVEL_DAMP) * k * dt
	_v = v
	_av = av


## The slope of the ground this jump is going to end on.
func _landing_normal(v: Vector3, from: Vector3) -> Vector3:
	var space := get_world_3d().direct_space_state
	var p := from
	var t := 0.0
	while t < 1.6:
		var q := p + v * 0.16
		v.y -= T.GRAVITY * 0.16
		_query.from = p
		_query.to = q
		var hit := space.intersect_ray(_query)
		if not hit.is_empty():
			var n: Vector3 = hit["normal"]
			return n if n.y > -0.2 else Vector3.UP
		p = q
		t += 0.16
	return Vector3.UP


func _jumps(v: Vector3, av: Vector3, xf: Transform3D, c: CarInput, dt: float) -> void:
	var up := xf.basis.y
	if _jump_t >= 0.0:
		_jump_t += dt
		if c.jump and _jump_t < T.JUMP_HOLD_TIME and not grounded:
			v += up * T.JUMP_HOLD * build.jump * dt
		elif _jump_t > 0.05:
			_jump_t = -1.0
	if c.jump_pressed and alive and not slamming:
		if (grounded or _coyote > 0.0) and _since_jump > 0.15:
			v += (ground_normal * 0.75 + up * 0.25).normalized() * T.JUMP * sqrt(build.jump)
			_since_jump = 0.0
			_jump_t = 0.0
			_coyote = 0.0
			grounded = false
			jumped.emit("jump")
		elif not grounded and _air_jumps > 0 and flipping <= 0.0:
			_air_jumps -= 1
			var stick := Vector2(c.steer, c.pitch)
			if stick.length() > 0.4:
				_flip(v, xf, stick.normalized())
				v = _v
			else:
				v.y = maxf(v.y, v.y * 0.35)
				v += up * T.SECOND_JUMP * sqrt(build.jump) * (1.0 + 0.2 * maxf(build.count("antigrav") - 1.0, 0.0))
				_since_jump = 0.0
				jumped.emit("double")
	if c.use_pressed and build.slams() and not grounded and not slamming and alive and air_time > 0.12 and _air_height(xf.origin) > 1.8:
		if battery >= T.SLAM_COST * 0.5:
			battery = maxf(0.0, battery - T.SLAM_COST)
			slamming = true
			_slam_from = xf.origin.y
			flipping = 0.0
			v = Vector3(v.x * 0.45, minf(v.y, 0.0), v.z * 0.45)
			jumped.emit("slam")
	_v = v
	_av = av


func _flip(v: Vector3, xf: Transform3D, stick: Vector2) -> void:
	# stick.y > 0 is nose up (backwards).
	var f := -xf.basis.z
	f.y = 0.0
	f = f.normalized() if f.length() > 0.1 else Vector3.FORWARD
	var r := f.cross(Vector3.UP)
	var dir := (r * stick.x - f * stick.y).normalized()
	var along := Vector3(v.x, 0, v.z).dot(dir)
	var gain := T.DODGE_SPEED
	if along < -4.0:
		gain *= 1.3
	v += dir * gain
	flipping = T.DODGE_TIME
	_flip_t = 0.0
	_flip_vy = maxf(v.y * 0.25, 0.8)
	_flip_axis = Vector3.UP.cross(dir).normalized()
	_v = v
	flipped.emit(dir)
	jumped.emit("flip")


## On its roof, or on its side, it is of no use to anybody. Steering rolls it over to that side, quicker with the drift key
## held, a jump does it in the air, and whoever does nothing is back on the wheels after a moment as well. It makes no
## difference how fast it slides along on its roof meanwhile.
func _get_up(s: PhysicsDirectBodyState3D, v: Vector3, av: Vector3, xf: Transform3D, c: CarInput, dt: float) -> void:
	_v = v
	_av = av
	if grounded or not alive or flipping > 0.0 or _over > 0.0 or slamming:
		_lying = 0.0
		return
	var up := xf.basis.y
	var bed := Vector3.ZERO
	for i in s.get_contact_count():
		var n := s.get_contact_local_normal(i)
		if n.y > bed.y:
			bed = n
	if bed.y < 0.35 and s.get_contact_count() > 0 and v.length() < 4.0:
		bed = Vector3.UP                   # Wedged in between two things.
	if bed != Vector3.ZERO and up.dot(bed) < 0.55:
		_lying += dt
		_bed = bed
	elif c.jump_pressed and up.y < 0.55 and _air_height(xf.origin) < def.size.y + 0.7:
		_lying = dt                        # About to lie there, or in the middle of a bounce.
		_bed = Vector3.UP
	else:
		_lying = maxf(0.0, _lying - dt * 2.0)
	if _lying <= 0.0 or up.dot(_bed) > 0.7:
		return
	var how := Vector2.ZERO
	if c.jump_pressed:
		how = T.OVER_JUMP
		c.jump_pressed = false
	elif absf(c.steer) > 0.35 and _lying > 0.04:
		how = T.OVER_DRIFT if c.slide else T.OVER_STEER
	elif _lying > T.OVER_WAIT:
		how = T.OVER_ALONE
	else:
		return
	# Round its own nose, the short way. Flat on its back both are as long, and the player says which.
	var fwd := -xf.basis.z
	var axis := fwd
	var angle := 0.0
	if absf(fwd.dot(_bed)) < 0.75:
		angle = up.signed_angle_to((_bed - fwd * _bed.dot(fwd)).normalized(), fwd)
		if absf(angle) > 2.2 and absf(c.steer) > 0.35 and signf(angle) != signf(c.steer):
			angle += TAU * signf(c.steer)
	else:
		axis = up.cross(_bed).normalized()           # It stands on its nose, or on its tail.
		angle = up.angle_to(_bed)
	_over = how.x * lerpf(0.35, 1.0, minf(absf(angle) / PI, 1.0))
	_over_spin = axis * (angle / _over)
	_over_done = true
	_lying = 0.0
	_since_jump = 0.0
	_v = v + _bed * maxf(how.y * sqrt(big) * lerpf(0.6, 1.0, minf(absf(angle) / PI, 1.0)) - v.dot(_bed), 0.0)
	_av = _over_spin
	jumped.emit("over")


func _air_height(p: Vector3) -> float:
	_query.from = p
	_query.to = p + Vector3.DOWN * 60.0
	var hit := get_world_3d().direct_space_state.intersect_ray(_query)
	return 60.0 if hit.is_empty() else p.y - (hit["position"] as Vector3).y


func _on_land(v: Vector3, xf: Transform3D) -> void:
	var fall := -_prev_v.dot(ground_normal)
	var drop := top_height - xf.origin.y
	if slamming:
		_slam_done(xf.origin.y)
	if air_time > 0.12:
		landed.emit(fall, drop)


func _slam_done(y: float) -> void:
	slamming = false
	_thud = 0.16
	slammed.emit(clampf((_slam_from - y) / 14.0, 0.25, 2.2))


func _battery(dt: float, c: CarInput) -> void:
	battery_free = maxf(0.0, battery_free - dt)
	if boosting:
		_boost_rest = 0.0
		if battery_free <= 0.0:
			battery = maxf(0.0, battery - T.BOOST_COST * build.boost_cost * dt)
	else:
		_boost_rest += dt
		if _boost_rest > T.TRICKLE_DELAY and not going_flat:
			charge((T.TRICKLE if Game.run.fighting() else T.TRICKLE_QUIET) * dt)
	if going_flat:
		return                            # Showing off does not help either. Hitting somebody does.
	if sliding and absf(sideways) > 5.0 and grounded:
		charge(T.SLIDE_GAIN * clampf(absf(sideways) / 14.0, 0.3, 1.2) * dt)
	charge(build.fx("batt_regen") * dt)


func charge(amount: float) -> void:
	battery = clampf(battery + amount, 0.0, build.battery)


func _contacts(s: PhysicsDirectBodyState3D, v: Vector3) -> void:
	var n := s.get_contact_count()
	if n == 0:
		return
	var dv := (v - _prev_v)
	if slamming and v.y > -6.0 and air_time > 0.1:
		_slam_done(s.transform.origin.y)
	if dv.length() > 5.0:
		bumped.emit(dv.length(), s.get_contact_local_position(0), s.get_contact_local_normal(0))
	var fast := _prev_v.length()
	if fast >= T.CRASH_SPEED and not in_pipe:
		for i in n:
			var into := -_prev_v.dot(s.get_contact_local_normal(i))
			# What it stands on does not count, nor what it only scrapes along, nor whatever moves: a boss does his own hurting.
			var what := s.get_contact_collider_object(i)
			if into > T.CRASH_INTO and absf(s.get_contact_local_normal(i).y) < 0.6 and what is StaticBody3D and not what is AnimatableBody3D:
				crashed.emit(fast, into, s.get_contact_local_position(i))
				break


## Where it last drove freely, on ground from which there is a way to everywhere else.
func free_spot() -> Vector3:
	return _free_ground


## Somewhere safe to come back to after leaving the table.
func safe_spot() -> Vector3:
	return _last_ground


# --- Seen from elsewhere ------------------------------------------------------------------------------------------------

## A state from the owner: t (host time), p, q, v, w and flags. Kept for a moment and played back slightly late.
func push_state(d: Dictionary) -> void:
	if not _net.is_empty() and float(d["t"]) <= float(_net[_net.size() - 1]["t"]):
		return
	_net.append(d)
	while _net.size() > 12:
		_net.pop_front()


func net_gap() -> float:
	return 99.0 if _net.is_empty() else Net.now() - float(_net[_net.size() - 1]["t"])


func _physics_process(dt: float) -> void:
	if mine:
		_last_ground_t += dt
		return
	_play_back(dt)


func _play_back(_dt: float) -> void:
	if _net.is_empty():
		return
	var t := Net.now() - 0.09
	var a: Dictionary = _net[0]
	var b: Dictionary = _net[_net.size() - 1]
	for i in range(_net.size() - 1, 0, -1):
		if float(_net[i - 1]["t"]) <= t:
			a = _net[i - 1]
			b = _net[i]
			break
	var ta := float(a["t"])
	var tb := float(b["t"])
	var pos: Vector3
	var rot: Quaternion
	var vel: Vector3
	if t <= tb and tb > ta:
		var k := clampf((t - ta) / (tb - ta), 0.0, 1.0)
		var d := tb - ta
		var pa: Vector3 = a["p"]
		var pb: Vector3 = b["p"]
		if pa.distance_squared_to(pb) > 900.0:
			pos = pb
			reset_physics_interpolation()
		else:
			pos = pa.cubic_interpolate(pb, pa - (a["v"] as Vector3) * d, pb + (b["v"] as Vector3) * d, k)
		rot = (a["q"] as Quaternion).slerp(b["q"], k)
		vel = (a["v"] as Vector3).lerp(b["v"], k)
	else:
		var over := clampf(t - tb, 0.0, 0.22)
		vel = b["v"]
		pos = (b["p"] as Vector3) + vel * over
		rot = b["q"]
	global_transform = Transform3D(Basis(rot), pos)
	linear_velocity = vel
	var f := int(b["f"])
	var was_down := grounded
	grounded = f & 1 != 0
	boosting = f & 2 != 0
	sliding = f & 4 != 0
	if grounded and not was_down and air_time > 0.15:
		landed.emit(maxf(0.0, -_prev_v.y), maxf(0.0, top_height - pos.y))
	_prev_v = vel
	top_height = pos.y if grounded else maxf(top_height, pos.y)
	slamming = f & 16 != 0
	in_pipe = f & 32 != 0
	clamped = 0.3 if f & 64 != 0 else maxf(0.0, clamped - _dt)
	webbed = 0.3 if f & 128 != 0 else maxf(0.0, webbed - _dt)
	steer_now = float(b["s"])
	dents = int(b["d"])
	if alive:
		hp = maxf(float(b["hp"]), 1.0)
	battery = float(b["b"])
	speed = vel.dot(-global_transform.basis.z)
	sideways = vel.dot(global_transform.basis.x)
	air_time = 0.0 if grounded else air_time + _dt
	for w in wheels:
		w.hit = grounded
		w.squash = (T.SAG if grounded else -T.DROOP) * big


func flags() -> int:
	return (1 if grounded else 0) | (2 if boosting else 0) | (4 if sliding else 0) | (8 if alive else 0) | (16 if slamming else 0) | (32 if in_pipe else 0) \
		| (64 if clamped > 0.0 else 0) | (128 if webbed > 0.0 else 0)
