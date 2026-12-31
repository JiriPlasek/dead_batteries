class_name ChaseCam
extends Camera3D
## Follows a car, looks where the player looks, and tells the main gun where the middle of the screen is pointing.

const DIST := 6.9
const HEIGHT := 1.7
const MIDDLE := 0.52 * CarModels.SIZE     ## From the car's feet to the point it turns about.
const PITCH_MIN := -1.25
const PITCH_MAX := 0.95

var target: Car
var yaw := 0.0
var pitch := -0.16
var aim_point := Vector3.ZERO
var aim_normal := Vector3.UP
var aim_foe: Foe
## Where the reticle is on screen, 0..1.
var enabled := true
var locked := false                ## Cutscenes and menus take over the camera.
var look_back := false
var zoom := 0.0

var _focus := Vector3.ZERO
var _lift := Vector3.UP
var _dist := DIST
var _fov := 72.0
var _idle := 9.0
var _shake := 0.0
var _shake_dir := Vector3.ZERO
var _seed := randf() * 100.0
var _kick := Vector2.ZERO
var _query := PhysicsRayQueryParameters3D.new()
var _roll := 0.0
var _dip := 0.0


func _init() -> void:
	near = 0.12
	far = 1400.0
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_query.collision_mask = 1 | 4 | Boss.DECK
	process_priority = 50


func follow(car: Car) -> void:
	target = car
	yaw = car.global_basis.get_euler().y
	pitch = -0.16
	_focus = car.global_position + car.global_basis.y * MIDDLE * car.big
	_lift = Vector3.UP
	_dist = _far(car)


## A bigger car needs more room in the picture, though not as much more as it is bigger: one should notice.
func _far(car: Car) -> float:
	return DIST * sqrt(car.big)


## Where this camera would be behind a car that somebody has just put down: for whoever comes flying in from outside.
func standard(car: Car) -> Transform3D:
	var xf := car.get_global_transform_interpolated()
	var y := atan2(xf.basis.z.x, xf.basis.z.z)
	var b := Basis.from_euler(Vector3(-0.16, y, 0.0))
	var big := car.def.size.y - 1.25 * CarModels.SIZE
	return Transform3D(b, xf.origin + xf.basis.y * MIDDLE * car.big + Vector3.UP * (HEIGHT + big * 0.8) + b.z * _far(car))


func shake(amount: float, from := Vector3.INF) -> void:
	if from != Vector3.INF:
		amount *= clampf(1.0 - global_position.distance_to(from) / 70.0, 0.0, 1.0)
	_shake = minf(1.0, _shake + amount)


func kick(up: float, side := 0.0) -> void:
	_kick += Vector2(up, side)


## The camera sinks a little when the car hits the ground.
func dip(amount: float) -> void:
	_dip = maxf(_dip, amount)


func _unhandled_input(e: InputEvent) -> void:
	if not enabled or locked or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return
	if e is InputEventMouseMotion:
		var m := (e as InputEventMouseMotion).screen_relative
		var k := 0.0019 * Settings.pct("game/mouse_sens") * (_fov / 72.0)
		turn(-m.x * k, -m.y * k * (-1.0 if Settings.on("game/invert_y") else 1.0))
		if m.length() > 0.5:
			_idle = 0.0


func turn(dyaw: float, dpitch: float) -> void:
	yaw = wrapf(yaw + dyaw, -PI, PI)
	pitch = clampf(pitch + dpitch, PITCH_MIN, PITCH_MAX)


func _process(dt: float) -> void:
	if target == null or locked:
		return
	_idle += dt
	if enabled:
		var s := Input.get_vector(&"look_left", &"look_right", &"look_up", &"look_down", 0.12)
		if s.length() > 0.01:
			var k := Settings.pct("game/pad_sens")
			s = s.normalized() * pow(s.length(), 1.7)
			turn(-s.x * 3.6 * k * dt, -s.y * 2.3 * k * dt * (-1.0 if Settings.on("game/invert_y") else 1.0))
			_idle = 0.0
	var follow_mode := Settings.num("game/cam_follow")
	var vel := target.linear_velocity
	var flat := Vector2(vel.x, vel.z).length()
	if (follow_mode == 2 or (follow_mode == 1 and Inputs.using_pad)) and _idle > 0.7 and flat > 6.0 and target.alive:
		var want := atan2(-vel.x, -vel.z)
		var k := clampf((_idle - 0.7) * 1.4, 0.0, 1.0) * clampf(flat / 22.0, 0.0, 1.0)
		yaw = lerp_angle(yaw, want, 1.0 - exp(-2.8 * k * dt))
		pitch = lerpf(pitch, clampf(-0.16 + atan2(vel.y, flat) * 0.4, -0.6, 0.35), 1.0 - exp(-1.6 * k * dt))

	var xf := target.get_global_transform_interpolated()
	var p := xf.origin + xf.basis.y * MIDDLE * target.big
	# The focus trails a little: speed is felt as distance.
	_focus = _focus.lerp(p, 1.0 - exp(-24.0 * dt))
	if _focus.distance_to(p) > 6.0:
		_focus = p - (p - _focus).normalized() * 6.0
	var sp := clampf(vel.length() / 55.0, 0.0, 1.3)
	var y := yaw + (PI if look_back else 0.0)
	var b := Basis.from_euler(Vector3(pitch, y, 0.0))
	var want_d := (_far(target) + sp * 1.6 + (1.1 if target.boosting else 0.0)) * (1.0 - zoom * 0.35)
	var big := target.def.size.y - 1.25 * CarModels.SIZE
	# On a wall or a ceiling the camera leans away from it. Straight up would be inside the wall.
	var lean := Vector3.UP
	if target.grounded and xf.basis.y.y < 0.85:
		lean = (Vector3.UP + xf.basis.y * 1.35).normalized()
	_lift = _lift.lerp(lean, 1.0 - exp(-7.0 * dt))
	_focus = _open(p, _focus, 0.3)
	var head := _open(_focus, _focus + _lift * (HEIGHT + big * 0.8), 0.4)
	var d := _clear(head, b.z, want_d)
	_dist = d if d < _dist else lerpf(_dist, d, 1.0 - exp(-5.0 * dt))
	_dip = lerpf(_dip, 0.0, 1.0 - exp(-9.0 * dt))
	var pos := head + b.z * _dist - Vector3.UP * _dip * 2.0

	_fov = lerpf(_fov, Settings.num("video/fov") + (7.0 if target.boosting else 0.0) + 5.0 * sp - zoom * 20.0, 1.0 - exp(-6.0 * dt))
	fov = _fov
	_kick = _kick.lerp(Vector2.ZERO, 1.0 - exp(-13.0 * dt))
	_roll = lerpf(_roll, clampf(-target.sideways * 0.0016, -0.03, 0.03) if target.grounded else 0.0, 1.0 - exp(-4.0 * dt))
	var n := _tremble(dt)
	global_transform = Transform3D(Basis.from_euler(Vector3(pitch + _kick.x + n.x * 0.05, y + _kick.y + n.y * 0.05, _roll + n.z * 0.045)), pos + b * n * 0.35)
	_find_aim()


## For scenes that are directed: stands where it is told and still feels the ground shake.
func film(from: Vector3, to: Vector3, fov_: float, dt: float) -> void:
	var n := _tremble(dt)
	fov = fov_
	_fov = fov_
	var b := Basis.looking_at((to - from).normalized())
	global_transform = Transform3D(b * Basis.from_euler(Vector3(n.x, n.y, n.z) * 0.035), from + b * n * 0.25)


func _tremble(dt: float) -> Vector3:
	var s := _shake * _shake * Settings.pct("access/shake")
	var t := Time.get_ticks_msec() * 0.001
	_shake = maxf(0.0, _shake - dt * 1.7)
	return Vector3(_wob(t, 0.0), _wob(t, 7.3), _wob(t, 13.1)) * s


func _wob(t: float, k: float) -> float:
	return sin(t * 41.0 + k + _seed) * 0.6 + sin(t * 67.0 + k * 2.1) * 0.4


## As far as one gets from a towards b before there is a wall.
func _open(a: Vector3, b: Vector3, gap: float) -> Vector3:
	var way := (b - a).normalized()
	_query.from = a
	_query.to = b + way * gap
	var hit := get_world_3d().direct_space_state.intersect_ray(_query)
	return b if hit.is_empty() else a + way * maxf(0.0, a.distance_to(hit["position"]) - gap)


## Pulls the camera in front of walls. Five feelers, so corners do not poke through the picture.
func _clear(from: Vector3, back: Vector3, want: float) -> float:
	var space := get_world_3d().direct_space_state
	var best := want
	var right := back.cross(Vector3.UP).normalized()
	for o: Vector3 in [Vector3.ZERO, right * 0.45, -right * 0.45, Vector3.UP * 0.3, Vector3.DOWN * 0.4]:
		_query.from = from
		_query.to = from + back * (want + 0.4) + o
		var hit := space.intersect_ray(_query)
		if not hit.is_empty():
			best = minf(best, maxf(0.7, from.distance_to(hit["position"]) - 0.45))
	return best


func _find_aim() -> void:
	var f := -global_basis.z
	var from := global_position + f * (_dist + 0.5)
	_query.from = from
	_query.to = from + f * 320.0
	var hit := get_world_3d().direct_space_state.intersect_ray(_query)
	if hit.is_empty():
		aim_point = _query.to
		aim_normal = -f
	else:
		aim_point = hit["position"]
		aim_normal = hit["normal"]
	# Close enough counts: the gun goes for whoever is under the reticle, or nearly.
	aim_foe = null
	if Game.horde:
		var mode := Settings.num("game/aim_assist")
		var help := 1.0 if mode == 2 or (mode == 1 and Inputs.using_pad) else 0.0
		var reach := minf(from.distance_to(aim_point), 160.0)
		var best := 1e9
		for h: Array in Game.horde.along(from, f, reach, 0.35 + help * 1.5):
			var fo: Foe = h[1]
			if fo.broad:
				break                     # The gun goes for the very spot. Whoever is behind it is safe.
			var d := float(h[0])
			var off := (fo.centre() - (from + f * (fo.centre() - from).dot(f))).length()
			var score := off * 6.0 + d * 0.25
			if d > 1.0 and score < best:
				best = score
				aim_foe = fo
		if aim_foe:
			var straight := from + f * (aim_foe.centre() - from).dot(f)
			aim_point = straight.lerp(aim_foe.centre(), 0.85)
