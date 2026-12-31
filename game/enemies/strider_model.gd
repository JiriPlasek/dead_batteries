class_name StriderModel
extends MachineModel
## Nine metres on three legs. Every machine walks it by itself: the host only says where its middle is and which way it
## looks. The legs are bent so that the feet stand where they were put, and whoever is under one when it comes down is
## hurt on his own screen.

const TALL := 5.86                     ## How high the hips are when it stands up straight.
const SPREAD := 2.35                   ## So far from its place a foot may stand, in the model's own metres.

class Leg:
	var upper: Node3D
	var lower: Node3D
	var foot: Node3D
	var hip := Vector3.ZERO            ## Where things are in the model at rest.
	var knee := Vector3.ZERO
	var ankle := Vector3.ZERO
	var home := Vector3.ZERO           ## Under the body, flat on the ground.
	var out := Vector3.ZERO            ## Which way the knee bends.
	var u := 1.0
	var l := 1.0
	var rest_u := Basis.IDENTITY
	var rest_l := Basis.IDENTITY
	# In the world
	var at := Vector3.ZERO
	var from := Vector3.ZERO
	var to := Vector3.ZERO
	var t := 1.0                       ## 1: stands. Below: on its way.
	var secs := 0.4
	var bent := Vector3.ZERO           ## Where its knee is now, in the world.
	var up := Vector3.UP

var legs: Array[Leg] = []
var head: Node3D
var _head_rest := Vector3.ZERO
var _high := 1.0
var _there := false
var _sway := Vector3.ZERO
var _look := Vector2.ZERO
var _tilt := Basis.IDENTITY
var _fall := Vector3.ZERO
var _size := 1.0
var _yaw := 0.0
var _was := Foe.S.RISE
var _ray: AudioStreamPlayer3D
var _low := 0.0


func fit() -> void:
	head = body.find_child("head", true, false)
	_head_rest = head.position
	for i in range(1, 4):
		var g := Leg.new()
		g.upper = body.find_child("leg_%d_upper" % i, true, false)
		g.lower = body.find_child("leg_%d_lower" % i, true, false)
		g.foot = body.find_child("leg_%d_foot" % i, true, false)
		g.hip = g.upper.position
		g.knee = g.hip + g.lower.position
		g.ankle = g.knee + g.foot.position
		g.home = Vector3(g.ankle.x, 0.0, g.ankle.z)
		g.out = Vector3(g.knee.x - g.hip.x, 0.0, g.knee.z - g.hip.z).normalized()
		g.u = g.hip.distance_to(g.knee)
		g.l = g.knee.distance_to(g.ankle)
		var side := (g.knee - g.hip).cross(g.ankle - g.knee).normalized()
		g.rest_u = _frame(g.knee - g.hip, side).inverse()
		g.rest_l = _frame(g.ankle - g.knee, side).inverse()
		legs.append(g)


func _ready() -> void:
	super()
	_ray = Sfx.loop3d("beam_loop", self, 4.0)


static func _frame(along: Vector3, side: Vector3) -> Basis:
	var x := along.normalized()
	return Basis(x, side, x.cross(side))


# --- Walking ----------------------------------------------------------------------------------------------------------

func pose(f: Foe, data: MapData, dt: float) -> void:
	_size = f.size
	_yaw = f.show_yaw
	var turn := Basis(Vector3.UP, _yaw)
	_v = _v.lerp(Vector3(f.vel.x, 0.0, f.vel.z), 1.0 - exp(-5.0 * dt))
	var ground := f.show
	if f.state == Foe.S.RISE:
		_drop_in(f, data, turn)
		_was = f.state
		return
	if not _there or _was == Foe.S.RISE:
		_stand(ground, turn, data)
		if _was == Foe.S.RISE:
			_touch_down(f)
	_was = f.state
	var hurt := f.stun > 0.0 or f.frost > 0.0
	if not hurt:
		_walk(f, ground, turn, data, dt)
	# Up straight to shoot, lower to walk, on its knees when it has been hit.
	var want := 0.90 if f.ray_slot >= 0 else (0.60 if hurt else 0.80 - minf(_v.length() * 0.008, 0.05))
	_high = lerpf(_high, want, 1.0 - exp(-(9.0 if hurt else 3.0) * dt))
	var mid := Vector3.ZERO
	var level := 0.0
	for g in legs:
		mid += g.at / 3.0
		level += (g.to.y if g.t < 1.0 else g.at.y) / 3.0
	_low = lerpf(_low, level, 1.0 - exp(-5.0 * dt))
	var off := mid - ground
	off.y = 0.0
	_sway = _sway.lerp(off * 0.32, 1.0 - exp(-6.0 * dt))
	var now := Net.now() + f.id
	var lean := _v * 0.018 - _sway * 0.05
	var tip := Basis(Vector3(lean.z, 0.0, -lean.x).normalized(), lean.length()) if lean.length() > 0.001 else Basis.IDENTITY
	if hurt:
		tip = Basis(Vector3.FORWARD, sin(now * 17.0) * 0.05) * tip
	_tilt = _tilt.slerp(tip, 1.0 - exp(-7.0 * dt)).orthonormalized()
	_hang(Vector3(ground.x + _sway.x, _low + TALL * _size * (_high + 0.012 * sin(now * 1.7)), ground.z + _sway.z), _tilt * turn)
	_turn_head(f, dt)
	_bend()
	if loop:
		Sfx.level(loop, 0.75, 0.62 + _v.length() * 0.02)
	var burning := f.ray_slot >= 0 and Net.now() > f.ray_t0
	Sfx.level(_ray, 1.0 if burning else 0.0, 0.8)
	_smoke -= dt
	if f.hp < f.max_hp * 0.5 and _smoke < 0.0:
		_smoke = 0.08
		Game.vfx.smoke(f.centre(), 1.0, 0.3)
		if f.hp < f.max_hp * 0.25 and randf() < 0.3:
			Game.vfx.sparks(f.centre(), Vector3.UP, 3)


## The hips at a place in the world. Everything else hangs from them.
func _hang(hips: Vector3, b: Basis) -> void:
	basis = b.scaled(Vector3.ONE * _size)
	position = hips - basis * Vector3(0.0, TALL, 0.0)


func _stand(ground: Vector3, turn: Basis, data: MapData) -> void:
	_there = true
	_low = ground.y
	for g in legs:
		var p := ground + turn * g.home * _size
		g.at = _ground(data, p)
		g.to = g.at
		g.t = 1.0


func _ground(data: MapData, p: Vector3) -> Vector3:
	return Vector3(p.x, data.height(p.x, p.z), p.z)


func _walk(f: Foe, ground: Vector3, turn: Basis, data: MapData, dt: float) -> void:
	var moving := 0
	var worst: Leg = null
	var need := 0.55 * _size
	var speed := _v.length()
	for g in legs:
		if g.t < 1.0:
			g.t = minf(g.t + dt / g.secs, 1.0)
			var k := smoothstep(0.0, 1.0, g.t)
			g.at = g.from.lerp(g.to, k) + Vector3.UP * sin(PI * minf(g.t * 1.08, 1.0)) * 1.5 * _size
			if g.t >= 1.0:
				g.at = g.to
				g.up = data.normal(g.at.x, g.at.z)
				_foot_down(f, g)
			elif g.t < 0.62:
				moving += 1
			continue
		# How far behind it is, the more so when the body is leaving it.
		var gap := g.at - (ground + turn * g.home * _size)
		gap.y = 0.0
		var behind := gap.length() + maxf(-gap.dot(_v) / maxf(speed, 1.0), 0.0) * 0.7
		if behind > need:
			need = behind
			worst = g
	if worst == null or moving > 0:
		return
	var g := worst
	g.secs = clampf(0.56 - speed * 0.030, 0.30, 0.56)
	g.from = g.at
	g.t = 0.0
	var home := ground + _v * g.secs + turn * g.home * _size
	var to := home + (_v * 0.30).limit_length(SPREAD * _size)
	# Somebody small is right there. It would be a shame not to.
	if not Game.horde.calm:
		var best := 4.0 * _size
		for c in Game.cars.alive_cars():
			var p := c.global_position + c.linear_velocity * g.secs * 0.6
			var d := Vector2(p.x - home.x, p.z - home.z).length()
			if d < best and absf(p.y - ground.y) < 2.5:
				best = d
				to = home + (Vector3(p.x, home.y, p.z) - home).limit_length(SPREAD * 1.25 * _size)
	g.to = _ground(data, to)


func _foot_down(f: Foe, g: Leg) -> void:
	var p := g.at
	Sfx.at("giant_step", p, -9.0, 1.55)
	Game.cam.shake(0.13, p)
	for i in 7:
		var a := TAU * i / 7.0 + randf()
		Game.vfx.dust(p + Vector3(cos(a), 0.15, sin(a)) * 0.7 * _size, Vector3(cos(a), 0.12, sin(a)) * 4.0, 0.9, 0.5, 0.5)
	for c: Car in Game.cars.all.values():
		if c.mine and c.alive and Horde.car_gap(c, p + Vector3.UP * 0.3) < 0.85 * _size:
			var away := c.global_position - p
			away.y = 0.0
			Game.cars.hurt(c.slot, f.def.dmg * Game.horde.dmg_scale, p + Vector3.UP * 4.0, f.def.id, away.normalized() * 8.0 + Vector3.UP * 5.0)
			Sfx.at("crash_heavy", p)


## Down from somewhere above, legs pulled in, until there is ground.
func _drop_in(f: Foe, data: MapData, turn: Basis) -> void:
	var k := clampf(f.t / Horde.RISE_SECS, 0.0, 1.0)
	var high := (1.0 - k * k) * 75.0
	_high = 0.9
	_low = f.show.y
	_tilt = Basis.IDENTITY
	_hang(f.show + Vector3.UP * (high + TALL * _size * 0.9), turn)
	for g in legs:
		var tuck := lerpf(0.35, 1.0, smoothstep(0.75, 1.0, k))
		g.at = f.show + turn * (g.home * tuck) * _size + Vector3.UP * (high + (1.0 - tuck) * 3.2 * _size)
		g.up = Vector3.UP
	if not _there:
		_there = true
		Game.vfx.warn(_ground(data, f.show), 3.6 * _size, Horde.RISE_SECS - f.t)
		Sfx.at("whoosh_heavy", f.show, 8.0, 0.6)
	_bend()


func _touch_down(f: Foe) -> void:
	_high = 0.52
	Sfx.at("giant_step", f.show, 0.0, 1.0)
	Sfx.at("crash_heavy", f.show, 0.0, 0.7)
	Game.cam.shake(0.7, f.show)
	Game.vfx.shock(f.show, 7.0, Color(1.0, 0.85, 0.6, 0.6), 0.4)
	for g in legs:
		Game.vfx.dirt(g.at + Vector3.UP * 0.2, Vector3.UP * 5.0, 6)
	for c: Car in Game.cars.all.values():
		if c.mine and c.alive and Horde.car_gap(c, f.show + Vector3.UP) < 3.4 * _size:
			Game.cars.hurt(c.slot, f.def.dmg * 1.4 * Game.horde.dmg_scale, f.show, f.def.id, (c.global_position - f.show).normalized() * 9.0 + Vector3.UP * 7.0)


func _turn_head(f: Foe, dt: float) -> void:
	var to := Vector3.ZERO
	if f.ray_slot >= 0:
		to = f.ray_end
	else:
		var c := Game.cars.nearest_alive(f.show, 90.0)
		if c:
			to = c.middle()
	var want := Vector2.ZERO
	if to != Vector3.ZERO:
		var l := global_transform.affine_inverse() * to - Vector3(0.0, 8.1, 0.0)
		want = Vector2(clampf(atan2(-l.x, -l.z), -2.4, 2.4), clampf(atan2(l.y, Vector2(l.x, l.z).length()), -0.95, 0.35))
	_look.x = rotate_toward(_look.x, want.x, (6.0 if f.ray_slot >= 0 else 1.9) * dt)
	_look.y = move_toward(_look.y, want.y, (5.0 if f.ray_slot >= 0 else 1.2) * dt)
	head.rotation = Vector3(_look.y, _look.x, 0.0)


# --- Legs -------------------------------------------------------------------------------------------------------------

## Bends all three so that the feet are where they should be.
func _bend() -> void:
	var into := transform.affine_inverse()
	var flat := Basis(Vector3.UP, _yaw)
	var mine := basis.orthonormalized().inverse()
	for g in legs:
		var foot := mine * (Basis(Quaternion(Vector3.UP, g.up)) * flat)
		var a := into * g.at + foot * Vector3(0.0, g.ankle.y, 0.0)
		var line := a - g.hip
		var d := clampf(line.length(), absf(g.u - g.l) + 0.05, g.u + g.l - 0.01)
		var dir := line.normalized()
		var pole := (g.out + Vector3.UP * 0.55).normalized()
		pole = (pole - dir * pole.dot(dir)).normalized()
		var x := (g.u * g.u - g.l * g.l + d * d) / (2.0 * d)
		var h := sqrt(maxf(g.u * g.u - x * x, 0.0))
		var up := dir * x + pole * h
		var down := dir * d - up
		var side := pole.cross(dir).normalized()
		var bu := _frame(up, side) * g.rest_u
		var bl := _frame(down, side) * g.rest_l
		g.upper.basis = bu
		g.lower.basis = bu.inverse() * bl
		g.foot.basis = bl.inverse() * foot
		g.bent = transform * (g.hip + up)


## Where one of the shins touches this car, or INF.
func leg_at(c: Car) -> Vector3:
	var best := Vector3.INF
	var bd := 0.75 * _size
	var mid := c.middle()
	for g in legs:
		if g.t < 1.0 and g.at.y > g.to.y + 1.6:
			continue
		var q := Geometry3D.get_closest_point_to_segment(mid, g.at, g.bent)
		var d := Horde.car_gap(c, q)
		if d < bd:
			bd = d
			best = q
	return best


# --- Coming down --------------------------------------------------------------------------------------------------------

func dead() -> void:
	super()
	Sfx.level(_ray, 0.0)


## Shot. From now on it falls by itself.
func give_in(dir: Vector3) -> void:
	_fall = Vector3(dir.x, 0.0, dir.z).normalized() if Vector2(dir.x, dir.z).length() > 0.2 else Basis(Vector3.UP, _yaw).z
	_sway = position + basis * Vector3(0.0, TALL, 0.0)
	if not _there:
		_stand(position, Basis(Vector3.UP, _yaw), Game.horde.data)
	for g in legs:
		if g.t < 1.0:
			g.at = g.to
			g.t = 1.0
	Sfx.at("giant_groan", position + Vector3.UP * 6.0, 0.0, 1.7)


## k from 0 to 1: knees first, then over to one side, then it is on the ground.
func fold(k: float, dt: float) -> void:
	var data := Game.horde.data
	var hips := _sway + _fall * (3.2 * _size * k * k)
	var low := data.height(hips.x, hips.z) + 1.15 * _size
	hips.y = lerpf(_sway.y, low, k * k * (1.0 + 0.6 * (1.0 - k)))
	var over := Vector3(_fall.z, 0.0, -_fall.x)
	_hang(hips, Basis(over, 0.55 * k * k) * Basis(Vector3.UP, _yaw + 0.25 * k))
	head.rotation = Vector3(lerpf(head.rotation.x, 0.5, 1.0 - exp(-4.0 * dt)), head.rotation.y, 0.25 * k)
	_bend()
	if randf() < dt * 30.0:
		Game.vfx.sparks(hips + Vector3(randf_range(-1.5, 1.5), randf_range(-0.5, 2.0), randf_range(-1.5, 1.5)), Vector3.UP, 4)
