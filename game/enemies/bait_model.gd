class_name BaitModel
extends MachineModel
## A worm as long as a bus with a fishing hook through its neck. There is only one thing it can do, and that is bend. So
## all of it is worked out from two questions: how far is it out of its hole, and how sharply does it bend at which height
## above it. Coming out, looking about, snapping at somebody and lying there dead are answers to these.

const HOME := "res://assets/characters/machines/"
const LONG := 10.0                     ## Metres from its foot to its mouth.
const JOINTS := 12
const BONE := LONG / JOINTS
const OUT_SECS := 0.55
const IN_SECS := 0.9
const REAR := 0.75                     ## It pulls its head back this long before it bites.
const STAY := 0.28                     ## Its head stays down this long after a bite.
const BACK := 0.65
const LOW := 0.6                       ## So much of it always stays in the ground.
const FALLS := 1.75                    ## Seconds from its last breath until it hits the ground.
const LIES := 9.0
const PULLED := 4.5                    ## Seconds it takes whatever is down there to have it back.
const STEP := 1.5                      ## Metres between two heaps of the ridge it leaves.
const HEAPS := 12

## How it has to bend to put its mouth somewhere: for one height each and 3 to 9 metres away the lean at the hole, how
## sharply it bends there and at the mouth, and how much of it stays in the ground. Worked out beforehand by .cache/py/worm_reach.py.
const HIGH: Array[float] = [-2.0, 0.8, 3.5, 7.0]
const REACH: Array[Array] = [
	[[0.27, 0.45, 0.55, 2.08], [0.60, 0.46, 0.30, 3.19], [0.50, 0.45, 0.15, 2.30], [0.36, 0.45, 0.09, 1.19], [0.38, 0.43, 0.04, 0.42], [0.47, 0.43, -0.07, 0.0], [0.66, 0.48, -0.27, 0.0]],
	[[0.42, 0.46, 0.62, 6.08], [0.31, 0.45, 0.29, 4.86], [0.14, 0.41, 0.27, 3.34], [0.17, 0.35, 0.24, 2.01], [0.24, 0.31, 0.18, 0.99], [0.38, 0.29, 0.09, 0.33], [0.60, 0.31, -0.08, 0.0]],
	[[0.02, 0.30, 0.17, 5.03], [0.06, 0.29, 0.17, 4.12], [0.10, 0.28, 0.16, 3.10], [0.15, 0.26, 0.13, 2.08], [0.25, 0.25, 0.07, 1.21], [0.38, 0.25, -0.01, 0.47], [0.61, 0.27, -0.17, 0.0]],
	[[0.0, 0.0, 0.38, 1.83], [0.0, 0.03, 0.33, 1.16], [0.03, 0.07, 0.26, 0.52], [0.26, 0.07, 0.14, 0.25], [0.60, 0.09, -0.05, 0.0], [0.65, 0.16, -0.08, 0.0], [0.82, 0.24, -0.11, 0.0]]]
const NEAREST := 3.0
const FURTHEST := 9.0

## Where it came through. Stays open for as long as somebody stands in it, and a while longer.
class Pit:
	extends Node3D
	var t := 0.0
	var shut := -1.0                   ## Seconds until it falls in. Below zero: not yet.
	var size := 1.0
	var flat := Basis.IDENTITY

	func _process(dt: float) -> void:
		t += dt
		if shut >= 0.0:
			shut += dt
		var gone := clampf((shut - 14.0) / 3.0, 0.0, 1.0)
		if gone >= 1.0:
			queue_free()
			return
		var k := 1.0 - pow(1.0 - clampf(t / 0.18, 0.0, 1.0), 3.0)
		transform.basis = flat * Basis.from_scale(Vector3(lerpf(0.35, 1.0, k), k * (1.0 - gone) + 0.02, lerpf(0.35, 1.0, k)) * size)

## Three metres of it on their way through the air.
class Lump:
	extends Node3D
	var v := Vector3.ZERO
	var axis := Vector3.RIGHT
	var spin := 0.0
	var t := 0.0
	var still := false

	func _process(dt: float) -> void:
		t += dt
		if t > 13.0:
			queue_free()
			return
		if still:
			if t > 10.0:
				position.y -= dt * 0.7
			return
		v.y -= 22.0 * dt
		position += v * dt
		basis = Basis(axis, spin * dt) * basis
		if randf() < dt * 40.0:
			Game.vfx.drip(position, v * 0.3)
		var g := Game.ground(position) + 0.75 * basis.get_scale().x
		if position.y < g and v.y < 0.0:
			position.y = g
			Sfx.at("worm_squelch", position, 3.0)
			Game.vfx.blood(position, Vector3.UP * 4.0, 14, "flesh")
			Game.arena.stain(position, 3.2, v, "flesh")
			if v.y < -7.0:
				v = Vector3(v.x * 0.5, -v.y * 0.25, v.z * 0.5)
				spin *= 0.4
			else:
				still = true
				# However it came down: it ends up on its side, along the slope.
				var along := basis.z
				along.y = 0.0
				along = along.normalized() if along.length() > 0.1 else Vector3.FORWARD
				var n := Game.horde.data.normal(position.x, position.z)
				along = (along - n * along.dot(n)).normalized()
				basis = Basis(n.cross(along).normalized(), n, along).scaled(Vector3.ONE * basis.get_scale().x)
				position.y -= 0.75 * basis.get_scale().x

var bm: BodyModel
var burst_at := INF                    ## On the clock everybody shares: when it comes through, goes back down, and bites.
var dive_at := INF
var bite_at := -INF
var bite_to := Vector3.ZERO
var spot := Vector3.ZERO               ## Where it is coming through, or has.
var spine: PackedVector3Array = []     ## Along its middle, as much of it as there is above the ground. In the world.
var hits := 0
var _p := Vector4(0.0, 0.0, 0.0, LONG)  ## Lean at the hole, bend there, bend at the mouth, metres in the ground.
var _from := Vector4.ZERO
var _to := Vector4.ZERO
var _set := -INF                       ## The bite _from and _to are for.
var _dir := PackedFloat32Array()       ## Which way each joint bends. Those further up follow later.
var _r: Array[Basis] = []
var _j := PackedVector3Array()
var _rest: Array[Quaternion] = []
var _bone := PackedInt32Array()
var _lobe := PackedInt32Array()
var _line := PackedInt32Array()
var _hang: Array[Vector3] = [Vector3.DOWN, Vector3.DOWN, Vector3.DOWN]
var _eye := Vector3.ZERO
var _open := 0.0
var _life := 0.0
var _sore := 0.0                       ## Has just been hurt badly: it writhes.
var _mat: ORMMaterial3D
var _was := 0                          ## Burst, bite and landing are announced once each.
var _pit: Pit
var _mound: Node3D
var _heaps: Array[Node3D] = []
var _heap_t := PackedFloat32Array()
var _heap := 0
var _last_heap := Vector3.INF
var _wall: AnimatableBody3D
var _dead_at := INF
var _lie := PackedFloat32Array()
var _lie_dir := 0.0
var _size := 1.0
var _rumble := 0.0
var _hp := 1.0


## Everything it needs that is not its body.
static func _thing(id_: String) -> Node3D:
	var n := (load(HOME + id_ + ".glb") as PackedScene).instantiate() as Node3D
	for c in n.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if id_ in ["bait_hole", "bait_mound"]:
			mi.set_surface_override_material(0, Surfaces.get_material("bait_soil"))
			mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		else:
			mi.set_surface_override_material(0, _skin())
	n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	Vfx.keep_marks_off(n)
	return n


## The skin of the whole one is the skin of its pieces.
static func _skin() -> Material:
	return BodyModel._material(HOME, "bait", "body", {"materials": {"body": {"diff": "bait_body_diff.jpg", "nor": "bait_body_nor.png", "arm": "bait_body_arm.jpg", "kind": "skin"}}})


func fit() -> void:
	bm = body as BodyModel
	for i in JOINTS:
		_bone.append(bm.bone("b%d" % i))
		_dir.append(0.0)
		_r.append(Basis.IDENTITY)
		_j.append(Vector3(0.0, i * BONE, 0.0))
	for i in range(1, 6):
		var b := bm.bone("lobe_%d" % i)
		_lobe.append(b)
		_rest.append(bm.skel.get_bone_rest(b).basis.get_rotation_quaternion())
	for i in range(1, 4):
		_line.append(bm.bone("hook_line_%d" % i))
	_mat = _skin().duplicate() as ORMMaterial3D
	_mat.emission_enabled = true
	_mat.emission = Color(1.0, 0.72, 0.6)
	_mat.emission_energy_multiplier = 0.0
	for mi: MeshInstance3D in bm.meshes.values():
		mi.set_surface_override_material(0, _mat)
		mi.extra_cull_margin = 6.0
	body.visible = false
	_mound = _thing("bait_mound")
	_mound.top_level = true
	_mound.visible = false
	add_child(_mound)
	for i in HEAPS:
		var h := _thing("bait_mound")
		h.top_level = true
		h.visible = false
		add_child(h)
		_heaps.append(h)
		_heap_t.append(9.0)
	_wall = AnimatableBody3D.new()
	_wall.sync_to_physics = false
	_wall.collision_layer = 0
	_wall.collision_mask = 0
	_wall.top_level = true
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.95
	cap.height = 5.0
	cs.shape = cap
	cs.position = Vector3(0.0, 1.6, 0.0)
	_wall.add_child(cs)
	add_child(_wall)


func _ready() -> void:
	loop = Sfx.loop3d("worm_rumble_loop", _mound)
	Sfx.level(loop, 0.0)


func _exit_tree() -> void:
	if _pit and is_instance_valid(_pit) and _pit.shut < 0.0:
		_pit.shut = 0.0


# --- What it is told ------------------------------------------------------------------------------------------------------------

## It is going to come through here, at that time.
func mark(p: Vector3, at: float) -> void:
	spot = p
	burst_at = at
	dive_at = INF
	bite_at = -INF
	_was = 0
	_p = Vector4(0.0, 0.0, 0.0, LONG)
	var left := at - Net.now()
	Game.vfx.warn(p, Burrow.WIDE, left)
	Sfx.at("worm_hiss", p, -6.0, 0.6)


func bite(p: Vector3, at: float) -> void:
	bite_to = p
	bite_at = at
	Sfx.at("worm_hiss", mouth(), 2.0)


func dive(at: float) -> void:
	dive_at = at
	bite_at = -INF
	if grown(at) > 0.3:
		Sfx.at("worm_dive", spot + Vector3.UP, 1.0)


## How much of it is above the ground, 0 to 1.
func grown(now: float) -> float:
	if now < burst_at:
		return 0.0
	if now >= dive_at:
		return 1.0 - pow(clampf((now - dive_at) / IN_SECS, 0.0, 1.0), 1.8)
	return 1.0 - pow(1.0 - clampf((now - burst_at) / OUT_SECS, 0.0, 1.0), 2.6)


func mouth() -> Vector3:
	return transform * (_j[JOINTS - 1] + _r[JOINTS - 1] * Vector3(0.0, 0.7, 0.0))


func muzzle(fallback: Vector3) -> Vector3:
	return mouth() if body.visible else fallback


# --- Every frame --------------------------------------------------------------------------------------------------------------------

func pose(f: Foe, data: MapData, dt: float) -> void:
	var now := Net.now()
	_size = f.size
	_catch_up(f, now)
	var hold := f.frost > 0.0
	_life += 0.0 if hold else (dt * 0.35 if f.stun > 0.0 else dt)
	if f.hp < _hp - f.max_hp * 0.07:
		_sore = 1.0
	_hp = f.hp
	_sore = maxf(0.0, _sore - dt * 1.6)
	_mat.emission_energy_multiplier = f.flash * 0.55
	var out := grown(now)
	_dig(f, data, now, dt, out)
	body.visible = out > 0.0
	if out <= 0.0:
		spine = []
		_wall.collision_layer = 0
		return
	if not hold:
		_bend_live(f, now, dt)
	_shape(spot, dt, f.show_yaw, 26.0 if now > bite_at - 0.3 and now < bite_at + STAY else 7.0)
	_moments(now, dt)
	_keep_out(now)


## Somebody who has just joined, or a message that came late: then what it is doing says where it must be.
func _catch_up(f: Foe, now: float) -> void:
	match f.state:
		Foe.S.STRIKE:
			if burst_at == INF or now > dive_at + IN_SECS:
				spot = f.show
				burst_at = now - OUT_SECS
				dive_at = INF
				_was = 1
				_dig_pit()
		Foe.S.DOWN:
			if dive_at == INF:
				dive_at = now
		Foe.S.MOVE, Foe.S.RISE:
			if burst_at != INF and now > (dive_at + IN_SECS if dive_at != INF else burst_at + 2.5):
				burst_at = INF
				dive_at = INF
				if _pit and is_instance_valid(_pit):
					_pit.shut = maxf(_pit.shut, 0.0)
					_pit = null


## The ridge in the sand while it is on its way.
func _dig(f: Foe, data: MapData, now: float, dt: float, out: float) -> void:
	var travels := out <= 0.0
	var p := f.show
	p.y = data.height(p.x, p.z)
	var pace := Vector2(f.vel.x, f.vel.z).length()
	var open := not data.is_hole(p.x, p.z) and not data.is_blocked(p.x, p.z)
	_mound.visible = travels and open
	var near := burst_at - now if burst_at != INF else 9.0
	if travels:
		var n := data.normal(p.x, p.z)
		var shake := 0.05 + (0.16 if near < 1.2 else 0.0)
		var b := Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, f.show_yaw)
		b = b * Basis.from_euler(Vector3(randf_range(-shake, shake), randf_range(-shake, shake), randf_range(-shake, shake)))
		var big := f.size * (1.15 if near < 1.2 else clampf(0.75 + pace * 0.02, 0.75, 1.1))
		_mound.global_transform = Transform3D(b.scaled(Vector3(big, big * (1.35 if near < 1.2 else 1.0), big)), p)
		if open and _last_heap.distance_to(p) > STEP:
			_last_heap = p
			_heap = (_heap + 1) % HEAPS
			_heap_t[_heap] = 0.0
			_heaps[_heap].global_transform = Transform3D((Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, randf() * TAU)).scaled(Vector3.ONE * f.size * randf_range(0.6, 0.85)), p)
			_heaps[_heap].visible = true
		if open and randf() < dt * (18.0 + pace):
			var at := p + Vector3(randf_range(-0.8, 0.8), 0.3, randf_range(-0.8, 0.8))
			Game.vfx.dust(at, Vector3.UP * randf_range(1.0, 3.0), randf_range(1.0, 1.9), 0.55, 0.9)
			if randf() < 0.4:
				Game.vfx.dirt(at, Vector3.UP * (6.0 if near < 1.2 else 3.5), 2)
	for i in HEAPS:
		if _heap_t[i] < 3.0:
			_heap_t[i] += dt
			_heaps[i].global_position.y -= dt * 0.33
			if _heap_t[i] >= 3.0:
				_heaps[i].visible = false
	# One feels it before one sees it.
	Sfx.level(loop, (1.35 if near < 1.2 else 1.0) if travels else 0.0, 0.85 + pace * 0.008 + (0.25 if near < 1.2 else 0.0))
	_rumble -= dt
	if travels and _rumble < 0.0 and Game.cam:
		_rumble = 0.12
		var d := Game.cam.global_position.distance_to(p)
		if d < 38.0:
			Game.cam.shake((0.13 if near < 1.2 else 0.05) * (1.0 - d / 38.0))


## What it does with itself while it is up.
func _bend_live(f: Foe, now: float, dt: float) -> void:
	if now >= dive_at:
		var w := maxf(_p.w, LONG * (1.0 - grown(now)))
		_p = _p.lerp(Vector4(0.0, 0.0, 0.02, 0.0), 1.0 - exp(-8.0 * dt))
		_p.w = w
		_open = move_toward(_open, 0.0, dt * 5.0)
		return
	if now > bite_at - REAR and now < bite_at + STAY + BACK and f.stun <= 0.0:
		_snap(now)
		return
	var rise := grown(now)
	# It looks at somebody: the closer he is, the further down.
	var c := Game.cars.nearest_alive(spot)
	var down := smoothstep(26.0, 7.0, c.global_position.distance_to(spot)) if c else 0.0
	var idle := Vector4(-0.16 + 0.05 * sin(_life * 0.9), -0.03 + 0.025 * sin(_life * 1.3), 0.30 + 0.12 * down + 0.05 * sin(_life * 0.7 + 1.0), LOW)
	var want := 0.32 + 0.22 * sin(_life * 1.9)
	if f.stun > 0.0:
		idle = Vector4(0.12, 0.06, 0.40, LOW + 0.5)
		want = 0.6
	elif now < burst_at + 1.1:
		want = 1.15                                     # Out it comes, mouth first.
	var w := _p.w
	_p = _p.lerp(idle, 1.0 - exp(-dt * (2.4 if rise < 1.0 else 4.0)))
	_p.w = LONG * (1.0 - rise) if rise < 1.0 and LONG * (1.0 - rise) > LOW else lerpf(w, idle.w, 1.0 - exp(-4.0 * dt))
	_open = move_toward(_open, want, dt * 6.0)


## Back with the head, and then all at once down on somebody.
func _snap(now: float) -> void:
	var t := now - (bite_at - REAR)
	if _set != bite_at:
		_set = bite_at
		_from = _p
		var to := (bite_to - spot) / _size
		_to = bend_for(Vector2(to.x, to.z).length(), to.y + 0.55)
	var back := Vector4(-0.26, -0.13, 0.36, lerpf(LOW, _to.w, 0.55) + 0.5)
	if t < 0.56:
		_p = _from.lerp(back, smoothstep(0.0, 0.5, t))
		_open = lerpf(_open, 1.2, 0.12)
	elif t < REAR:
		_p = back.lerp(_to, pow((t - 0.56) / (REAR - 0.56), 2.2))
	elif t < REAR + STAY:
		_p = _to
		_p.y += 0.02 * sin(now * 60.0) * (1.0 - (t - REAR) / STAY)
		_open = lerpf(1.2, 0.05, clampf((t - REAR) / 0.07, 0.0, 1.0))
	else:
		_p = _to.lerp(Vector4(-0.16, -0.03, 0.38, LOW), smoothstep(0.0, BACK, t - REAR - STAY))
		_open = 0.1


## For a mouth so many metres away and so high above the hole.
static func bend_for(d: float, h: float) -> Vector4:
	var x := clampf(d, NEAREST, FURTHEST) - NEAREST
	var i := mini(int(x), REACH[0].size() - 2)
	var k := 0
	while k < HIGH.size() - 2 and h > HIGH[k + 1]:
		k += 1
	var y := clampf((h - HIGH[k]) / (HIGH[k + 1] - HIGH[k]), 0.0, 1.0)
	var out := Vector4.ZERO
	for c in 4:
		out[c] = lerpf(lerpf(REACH[k][i][c], REACH[k][i + 1][c], x - i), lerpf(REACH[k + 1][i][c], REACH[k + 1][i + 1][c], x - i), y)
	return out


# --- Bending ------------------------------------------------------------------------------------------------------------------------

## How far from upright it is at this height above its hole.
func _turned(x: float) -> float:
	if x <= 0.0:
		return 0.0
	var live := _p.x * smoothstep(0.0, 1.4, x) + _p.y * x + (_p.z - _p.y) * x * x / (2.0 * LONG)
	if _lie.is_empty():
		return live
	var at := minf(x / 0.5, _lie.size() - 1.001)
	var i := int(at)
	return lerpf(live, lerpf(_lie[i], _lie[i + 1], at - i), _fallen)


var _fallen := 0.0


## Puts every joint where it belongs, and the line with the lead on it where that hangs.
func _shape(at: Vector3, dt: float, yaw: float, quick: float) -> void:
	basis = Basis.IDENTITY.scaled(Vector3.ONE * _size)
	position = at + Vector3.DOWN * _p.w * _size
	var b := Basis.IDENTITY
	var p := Vector3.ZERO
	spine.clear()
	var wild := _sore * 0.16
	for i in JOINTS:
		_dir[i] = lerp_angle(_dir[i], yaw, 1.0 - exp(-dt * quick * (1.0 - 0.055 * i)))
		var x := i * BONE - _p.w
		var turn := _turned(x + BONE * 0.5) - _turned(x - BONE * 0.5)
		var side := 0.0
		if x > 0.0:
			side = (0.045 * sin(_life * 1.7 - i * 0.55) + wild * sin(_life * 24.0 - i * 0.9)) * (1.0 - _fallen)
			turn += (0.03 * sin(_life * 2.3 - i * 0.7 + 1.0)) * (1.0 - _fallen)
			if _fallen > 0.0:
				side += _fallen * 0.13 * sin(i * 0.75 + _lie_dir * 3.0)
		var c := cos(_dir[i])
		var s := sin(_dir[i])
		var q := Quaternion(Vector3(c, 0.0, -s), -turn) * Quaternion(Vector3(-s, 0.0, -c), side)
		_j[i] = p
		if x > -BONE * 0.6:
			spine.append(transform * p)
		b = b * Basis(q)
		_r[i] = b
		bm.skel.set_bone_pose_rotation(_bone[i], q)
		p += b.y * BONE
	spine.append(transform * p)
	for i in _lobe.size():
		bm.skel.set_bone_pose_rotation(_lobe[i], _rest[i] * Quaternion(Vector3.RIGHT, _open + 0.07 * sin(_life * 7.0 + i * 1.3)))
	var eye := transform * (_j[8] + _r[8] * Vector3(-1.03, 2.05, 0.82))
	var v := (eye - _eye) / maxf(dt, 0.004)
	_eye = eye
	var above := _r[8]
	for i in 3:
		var want := (Vector3.DOWN - v.limit_length(30.0) * 0.05).normalized()
		_hang[i] = _hang[i].lerp(want, 1.0 - exp(-dt * (11.0 - 3.0 * i))).normalized()
		var q := Quaternion(Vector3.DOWN, (above.inverse() * _hang[i]).normalized())
		bm.skel.set_bone_pose_rotation(_line[i], q)
		above = above * Basis(q)


# --- Moments ------------------------------------------------------------------------------------------------------------------------

func _dig_pit() -> void:
	if _pit and is_instance_valid(_pit):
		_pit.shut = maxf(_pit.shut, 0.0)
	_pit = Pit.new()
	_pit.add_child(_thing("bait_hole"))
	_pit.size = _size
	var n := Game.horde.data.normal(spot.x, spot.z)
	_pit.flat = Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, randf() * TAU)
	get_parent().add_child(_pit)
	_pit.global_position = spot


func _moments(now: float, dt: float) -> void:
	if _was < 1:
		_was = 1
		_dig_pit()
		Sfx.at("worm_burst", spot + Vector3.UP * 2.0, 3.0)
		Game.cam.shake(1.0, spot)
		var up := spot + Vector3.UP * 0.4
		for i in 5:
			Game.vfx.dirt(up + Vector3(randf_range(-1.4, 1.4), 0.0, randf_range(-1.4, 1.4)), Vector3(randf_range(-4, 4), randf_range(9, 17), randf_range(-4, 4)), 7)
		Game.vfx.chunks("rock", up, Vector3.UP * 11.0, 16)
		for i in 12:
			var d := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 12.0)
			Game.vfx.dust(up + d * 1.6, d * randf_range(5.0, 9.0) + Vector3.UP * 1.5, randf_range(2.2, 3.6), 0.6, 1.3)
		Game.vfx.shock(spot, Burrow.WIDE * 1.9, Color(1.0, 0.86, 0.62, 0.7), 0.4)
		if Game.arena.map and Game.arena.map.litter:
			Game.arena.map.litter.blow(spot, 11.0)
	elif now < burst_at + OUT_SECS and randf() < dt * 60.0:
		Game.vfx.dirt(spot + Vector3.UP * 0.3, Vector3(randf_range(-3, 3), randf_range(6, 12), randf_range(-3, 3)), 3)
	if bite_at > 0.0:
		if _was < 2 and now >= bite_at - 0.3 and now < bite_at:
			_was = 2
			Sfx.at("worm_lunge", mouth(), 3.0)          # The slap is 0.3 seconds into it.
		elif now >= bite_at and _was < 3 and now < bite_at + 0.5:
			_was = 3
			var g := Vector3(bite_to.x, Game.ground(bite_to), bite_to.z)
			if absf(bite_to.y - g.y) < 1.8:
				Game.vfx.dirt(g + Vector3.UP * 0.2, Vector3.UP * 7.0, 12)
				Game.vfx.shock(g, 4.0, Color(1.0, 0.86, 0.62, 0.6), 0.3)
			Game.cam.shake(0.45, bite_to)
		elif now > bite_at + 0.6 and _was == 3:
			_was = 1
	if now >= dive_at and _was < 4:
		_was = 4
	if now >= dive_at and randf() < dt * 45.0:
		Game.vfx.dirt(spot + Vector3(randf_range(-1.5, 1.5), 0.3, randf_range(-1.5, 1.5)), Vector3.UP * 4.0, 2)
	# It drools.
	if randf() < dt * (2.0 + 7.0 * _open):
		Game.vfx.drip(mouth(), Vector3.DOWN, "glue")


## Nobody drives through its neck. But nobody is stuck inside it either.
func _keep_out(now: float) -> void:
	var on := now > burst_at + 0.4 and now < dive_at + 0.25
	if on and _wall.collision_layer == 0:
		for c: Car in Game.cars.all.values():
			if c.mine and Vector2(c.global_position.x - spot.x, c.global_position.z - spot.z).length() < 2.6 * _size and c.global_position.y < spot.y + 6.0:
				return
		_wall.global_position = spot
		_wall.reset_physics_interpolation()
	_wall.collision_layer = Boss.SOLID if on else 0


# --- The end of it --------------------------------------------------------------------------------------------------------------------

func dead() -> void:
	over = true
	Sfx.level(loop, 0.0)
	Outline.around(body, null)
	_mat.emission_energy_multiplier = 0.0
	_wall.collision_layer = 0


## Looks after itself from here on, and is gone when there is nothing left to see.
func die(dir: Vector3, flags: int, power: float) -> void:
	dead()
	var now := Net.now()
	var out := grown(now)
	_dead_at = now
	if out < 0.25:
		body.visible = false
		Sfx.at("worm_squelch", _mound.global_position, 2.0)
		return
	var gore := Settings.num("access/gore")
	Sfx.at("worm_die", spot + Vector3.UP * 4.0, 4.0)
	if gore > 0:
		for p in spine:
			Game.vfx.blood(p, dir * 5.0 + Vector3.UP * 3.0, 8, "flesh")
	if gore == 2 and (flags & Foe.BLAST and power > 14.0 or flags & Foe.FREEZE):
		_to_pieces(dir * minf(power * 0.4, 12.0))
		return
	_lie_dir = atan2(-dir.x, -dir.z) if Vector2(dir.x, dir.z).length() > 0.25 else _dir[4]
	# It comes to lie on whatever ground there is in that direction.
	var data := Game.horde.data
	var way := Vector3(-sin(_lie_dir), 0.0, -cos(_lie_dir))
	_lie.clear()
	var h0 := data.height(spot.x, spot.z)
	for i in 22:
		var x := i * 0.5 + 0.35
		var d := maxf(x - 1.3, 0.0) * _size
		var a := spot + way * d
		var b := a + way * 0.7
		var slope := atan2(data.height(b.x, b.z) - data.height(a.x, a.z), 0.7) if d > 0.0 else 0.0
		_lie.append(smoothstep(0.0, 2.3, x) * (PI * 0.5 - clampf(slope, -0.7, 0.6)) + (0.10 if x > 1.2 and x < 3.0 else 0.0))
	_was = 10
	set_process(true)


## Something went off inside it, or next to it.
func _to_pieces(fling: Vector3) -> void:
	body.visible = false
	Sfx.at("gib_splat", spot + Vector3.UP * 3.0, 4.0, 0.7)
	Sfx.at("worm_squelch", spot + Vector3.UP * 3.0, 4.0, 0.8)
	Game.cam.shake(0.7, spot)
	for i in 3:
		var at := spine[mini(3 + i * 3, spine.size() - 1)]
		var l := Lump.new()
		l.add_child(_thing("bait_piece"))
		l.basis = Basis(Quaternion(Vector3.BACK, (spine[mini(4 + i * 3, spine.size() - 1)] - at + Vector3(0.01, 0.02, 0.0)).normalized())).scaled(Vector3.ONE * _size * (1.0 - 0.08 * i))
		l.v = fling * randf_range(0.4, 1.0) + Vector3(randf_range(-6, 6), randf_range(7, 13), randf_range(-6, 6))
		l.axis = Vector3(randf_range(-1, 1), randf_range(-0.3, 0.3), randf_range(-1, 1)).normalized()
		l.spin = randf_range(3.0, 7.0)
		get_parent().add_child(l)
		l.global_position = at
		Game.vfx.chunks("meat", at, fling + Vector3.UP * 6.0, 7)
		Game.vfx.blood(at, fling + Vector3.UP * 4.0, 24, "flesh")
	var stump := _thing("bait_cut")
	stump.name = "stump"
	stump.top_level = true
	add_child(stump)
	stump.global_transform = Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * _size), spot + Vector3.UP * 0.35)
	Game.arena.stain(spot, 6.0, Vector3.ZERO, "flesh")
	_was = 20


func _process(dt: float) -> void:
	if _dead_at == INF:
		return
	var t := Net.now() - _dead_at
	if _was < 10:
		# Never came up again: the ground settles over it.
		_mound.global_position.y -= dt * 0.8
		for h in _heaps:
			h.global_position.y -= dt * 0.33
		if t > 3.0:
			queue_free()
		return
	if _was >= 20:
		var stump := get_node_or_null("stump") as Node3D
		if stump and t < 3.5 and randf() < dt * 50.0 * (1.0 - t / 3.5):
			Game.vfx.blood(stump.global_position + Vector3.UP * 0.8, Vector3.UP * randf_range(5.0, 11.0) * (1.0 - t / 4.5), 5, "flesh")
		if stump and t > LIES:
			stump.global_position.y -= dt * 0.6
		if t > LIES + 3.0:
			queue_free()
		return
	_life += dt * maxf(0.0, 1.0 - t * 0.35)
	_sore = maxf(0.0, 1.0 - t * 0.45)
	if t < 0.5:
		# One last look at the sky.
		_p = _p.lerp(Vector4(0.0, 0.0, 0.03, LOW), 1.0 - exp(-9.0 * dt))
		_open = move_toward(_open, 1.25, dt * 8.0)
	_fallen = pow(clampf((t - 0.45) / (FALLS - 0.45), 0.0, 1.0), 2.3)
	if t > FALLS and t < FALLS + 0.35:
		_fallen = 1.0 - 0.05 * sin((t - FALLS) / 0.35 * PI)
	if t > 1.2:
		_open = lerpf(_open, 0.75 + 0.12 * sin(t * 9.0) * maxf(0.0, 1.0 - t * 0.2), 1.0 - exp(-5.0 * dt))
	if t > LIES:
		# Whatever is down there wants it back.
		var k := clampf((t - LIES) / PULLED, 0.0, 1.0)
		_p.w = maxf(_p.w, lerpf(LOW, LONG + 1.0, k * k))
		if _was < 12:
			_was = 12
			Sfx.at("worm_squelch", spot, 4.0, 0.7)
		if randf() < dt * 14.0:
			Game.vfx.dirt(spot + Vector3(randf_range(-1.2, 1.2), 0.3, randf_range(-1.2, 1.2)), Vector3.UP * 2.0, 1)
		if randf() < dt * 1.6:
			Sfx.at("worm_squelch", spot, 0.0, 0.8)
		if k >= 1.0:
			queue_free()
			return
	_shape(spot, dt, _lie_dir, 5.0)
	if _was < 11 and t > FALLS:
		_was = 11
		Game.cam.shake(0.7, spine[spine.size() / 2])
		for p in spine:
			var g := Vector3(p.x, Game.ground(p), p.z)
			for s: float in [-1.0, 1.0]:
				var d := Vector3(cos(_lie_dir), 0.0, -sin(_lie_dir)) * s
				Game.vfx.dust(g + d + Vector3.UP * 0.3, d * randf_range(3.0, 6.0) + Vector3.UP, randf_range(1.4, 2.4), 0.55, 1.1)
			if randf() < 0.5:
				Game.vfx.dirt(g + Vector3.UP * 0.2, Vector3.UP * 5.0, 3)
		Game.vfx.blood(mouth(), Basis(Vector3.UP, _lie_dir) * Vector3(0.0, 2.0, -7.0), 26, "flesh")
		Game.arena.stain(mouth() + Basis(Vector3.UP, _lie_dir) * Vector3(0.0, 0.0, -1.2), 3.4, Basis(Vector3.UP, _lie_dir) * Vector3.FORWARD, "flesh")


## All of it in one place, so that whoever looks at it once has everything loaded.
func rehearse(at: Vector3) -> void:
	spot = at
	burst_at = Net.now() - 5.0
	_dig_pit()
	for id_: String in ["bait_piece", "bait_cut"]:
		var n := _thing(id_)
		n.top_level = true
		add_child(n)
		n.global_position = at + Vector3(randf_range(-3, 3), 0.5, 3.0)
	_mound.visible = true
	_mound.global_position = at + Vector3(4.0, 0.0, 0.0)
