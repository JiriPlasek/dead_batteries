class_name Litter
extends Node3D
## Cones, barrels, tyres and hay standing about. A car that hits one sends it flying and does not feel a thing; explosions
## scatter them. Only for the eyes, so every machine does this for itself and nothing of it goes over the network.

## heft: how much of the car's speed it takes along. r: half its width; 0 for things that are longer than wide, which are hit
## where they are hit. Sounds at the hit. puff: what comes out of it.
const KINDS: Dictionary[String, Dictionary] = {
	"traffic_cone": {"r": 0.24, "heft": 1.2, "snd": "bullet_impact_dirt", "pitch": 0.7, "db": 2.0},
	"drum_barrel": {"r": 0.32, "heft": 1.05, "snd": "crash_light", "pitch": 1.5, "db": -3.0},
	"barrier_plastic": {"r": 0.7, "heft": 0.9, "snd": "crate_land", "pitch": 1.1, "db": -4.0},
	"tyre_stack": {"r": 0.5, "heft": 0.8, "snd": "land_soft", "pitch": 0.9, "db": 3.0},
	"hay_bale": {"r": 0.9, "heft": 0.55, "snd": "land_soft", "pitch": 0.7, "db": 3.0},
	"pallet_stack": {"r": 0.7, "heft": 0.75, "snd": "crate_land", "pitch": 0.95, "db": -3.0},
	"cable_spool": {"r": 0.8, "heft": 0.6, "snd": "crate_land", "pitch": 0.75, "db": -2.0},
	"fence_military": {"r": 0.0, "heft": 0.7, "snd": "parry_clang", "pitch": 0.6, "db": -4.0},
	"crate_area_a": {"r": 0.68, "heft": 0.8, "snd": "crate_land", "pitch": 1.0, "db": -2.0},
	"crate_area_b": {"r": 0.0, "heft": 0.7, "snd": "crate_land", "pitch": 0.85, "db": -2.0},
	"crate_area_c": {"r": 0.66, "heft": 0.8, "snd": "crate_land", "pitch": 1.05, "db": -2.0},
	"cryo_tank": {"r": 0.75, "heft": 0.6, "snd": "glass_tinkle", "pitch": 0.7, "db": 2.0, "puff": "goo"},
	"lander": {"r": 2.4, "heft": 0.7, "snd": "crash_light", "pitch": 0.7, "db": 0.0},
	"moon_flag": {"r": 0.3, "heft": 1.1, "snd": "ping", "pitch": 0.8, "db": -4.0},
	"film_lamp": {"r": 0.8, "heft": 0.9, "snd": "glass_tinkle", "pitch": 0.9, "db": 1.0},
	"camera_crane": {"r": 0.0, "heft": 0.4, "snd": "crash_light", "pitch": 0.8, "db": -1.0},
	"director_chair": {"r": 0.4, "heft": 1.2, "snd": "crate_land", "pitch": 1.4, "db": -5.0},
}
const SIGN := {"r": 0.0, "heft": 1.1, "snd": "parry_clang", "pitch": 1.3, "db": -8.0}
const CELL := 16.0
const SEEN := 130.0
const GRAVITY := 22.0
const WIDEST := 7.2                    ## Nothing can touch a car whose middle is further away than this.

class Thing:
	var kind := ""
	var about: Dictionary = {}         ## Its line in KINDS.
	var node: Node3D
	var home := Transform3D.IDENTITY
	var half := Vector3.ONE            ## Of its box.
	var mid := Vector3.ZERO            ## The middle of the box as seen from the node.
	var p := Vector3.ZERO              ## The middle, in the world.
	var b := Basis.IDENTITY
	var vel := Vector3.ZERO
	var spin := Vector3.ZERO
	var rest := 0.0                    ## Not to be hit again for so long.
	var slow := 0.0
	var moving := false
	var cell := Vector2i.ZERO

	## How far it reaches down the way it is turned.
	func low() -> float:
		return absf(b.x.y) * half.x + absf(b.y.y) * half.y + absf(b.z.y) * half.z

	func show() -> void:
		node.transform = Transform3D(b, p - b * mid)

	## The point of its box that is nearest to somewhere.
	func nearest(to: Vector3) -> Vector3:
		return p + b * ((to - p) * b).clamp(-half, half)

var things: Array[Thing] = []
var _cells: Dictionary[Vector2i, Array] = {}
var _go: Array[Thing] = []             ## Those in motion.
var _data: MapData


## The line for a kind; all the signs share one. Empty when it is not something that can be knocked over.
static func about(kind: String) -> Dictionary:
	return KINDS.get(kind, SIGN if kind.begins_with("sign_") else {})


## `breathe` may wait for the next picture between two of them. What shines among them is given to `lamps`.
func fill(data: MapData, lamps: Lamps, breathe: Callable) -> void:
	_data = data
	var models: Dictionary[String, Node3D] = {}
	for a: Array in data.layout.get("litter", []):
		var kind := str(a[0])
		var path := "res://assets/structures/%s.glb" % kind
		if about(kind).is_empty() or not ResourceLoader.exists(path) or MapData.up_the_edge(float(a[1]), float(a[2])) > 6.0:
			continue
		if not models.has(kind):
			models[kind] = await _model(path, breathe)
		_put(kind, models[kind], float(a[1]), float(a[2]), float(a[3]), float(a[4]) if a.size() > 4 and a[4] != null else NAN)
		lamps.take(things[things.size() - 1].node)
		await breathe.call()
	for k in models:
		models[k].free()


## Dressed, without its collision, and with the shadow in one piece.
static func _model(path: String, breathe: Callable) -> Node3D:
	var n: Node3D = (load(path) as PackedScene).instantiate()
	for c in n.find_children("*_col", "MeshInstance3D", true, false):
		c.free()
	var sh := MeshInstance3D.new()
	sh.mesh = await GameMap.shadow_of(n, null, breathe)
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	Surfaces.dress(n)
	for c in n.find_children("*", "MeshInstance3D", true, false):
		(c as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.add_child(sh)
	return n


func _put(kind: String, model: Node3D, x: float, z: float, yaw: float, y: float) -> void:
	var t := Thing.new()
	t.kind = kind
	t.about = about(kind)
	t.node = model.duplicate(0)              # Not from its file, or the pieces taken out above come back.
	var box := AABB()
	for c in t.node.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		# Moving things are on layer 2, so marks on the ground do not paint them.
		mi.layers = 2
		mi.visibility_range_end = SEEN
		mi.visibility_range_end_margin = 10.0
		if box.size == Vector3.ZERO:
			box = mi.transform * mi.get_aabb()
		else:
			box = box.merge(mi.transform * mi.get_aabb())
	t.half = box.size * 0.5
	t.mid = box.get_center()
	var up := _data.normal(x, z) if is_nan(y) else Vector3.UP
	var basis_ := Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, deg_to_rad(yaw))
	t.home = Transform3D(basis_, Vector3(x, _data.height(x, z) if is_nan(y) else y, z))
	add_child(t.node)
	things.append(t)
	_home(t)


func _home(t: Thing) -> void:
	t.b = t.home.basis
	t.p = t.home * t.mid
	t.vel = Vector3.ZERO
	t.spin = Vector3.ZERO
	t.moving = false
	t.rest = 0.0
	t.show()
	t.node.reset_physics_interpolation()
	_file(t)


func _file(t: Thing) -> void:
	var c := Vector2i(floori(t.p.x / CELL), floori(t.p.z / CELL))
	if c == t.cell and _cells.has(c) and (_cells[c] as Array).has(t):
		return
	if _cells.has(t.cell):
		(_cells[t.cell] as Array).erase(t)
	t.cell = c
	(_cells.get_or_add(c, []) as Array).append(t)


## Somebody has been round and put everything back.
func tidy() -> void:
	_go.clear()
	for t in things:
		_home(t)


## An explosion.
func blow(at: Vector3, radius: float) -> void:
	var n := ceili(radius / CELL)
	var c := Vector2i(floori(at.x / CELL), floori(at.z / CELL))
	for x in range(c.x - n, c.x + n + 1):
		for z in range(c.y - n, c.y + n + 1):
			for t: Thing in _cells.get(Vector2i(x, z), []):
				var away := t.p - at
				var d := away.length()
				if d < radius:
					var k := 1.0 - d / radius
					away.y = 0.0
					var heft: float = t.about["heft"]
					_kick(t, (away.normalized() * (6.0 + 14.0 * k) + Vector3.UP * (4.0 + 9.0 * k)) * heft)


func _kick(t: Thing, v: Vector3) -> void:
	t.vel = v
	# What is long turns slowly.
	t.spin = Vector3(randf_range(-1, 1), randf_range(-0.6, 0.6), randf_range(-1, 1)).normalized() * clampf(v.length() * 0.55, 2.0, 14.0) * clampf(1.6 / t.half.length(), 0.28, 1.0)
	t.rest = 0.2
	t.slow = 0.0
	if not t.moving:
		t.moving = true
		_go.append(t)


func _physics_process(dt: float) -> void:
	if Game.cars:
		# Everybody every other step.
		var turn := Engine.get_physics_frames() % 2
		for c: Car in Game.cars.all.values():
			if c.slot % 2 == turn:
				_meet(c)
	for i in range(_go.size() - 1, -1, -1):
		if not _step(_go[i], dt):
			_go[i].moving = false
			_go.remove_at(i)


func _meet(c: Car) -> void:
	var at := c.global_position
	var x0 := floori((at.x - WIDEST) / CELL)
	var x1 := floori((at.x + WIDEST) / CELL)
	var z0 := floori((at.z - WIDEST) / CELL)
	var z1 := floori((at.z + WIDEST) / CELL)
	for x in range(x0, x1 + 1):
		for z in range(z0, z1 + 1):
			for t: Thing in _cells.get(Vector2i(x, z), []):
				if t.rest > 0.0 or absf(t.p.x - at.x) > WIDEST or absf(t.p.z - at.z) > WIDEST:
					continue
				var k := t.about
				var r := float(k["r"])
				var there := t.p
				if r == 0.0:
					r = 0.2
					there = t.nearest(c.middle())
				var gap := Horde.car_gap(c, there)
				if gap > r:
					continue
				var v := c.linear_velocity
				var fast := v.length()
				var away := there - c.middle()
				away.y = 0.0
				away = away.normalized() if away.length_squared() > 0.01 else -c.global_basis.z
				if fast < 2.5:
					t.p += away * (r - gap)
					t.show()
					continue
				var heft: float = k["heft"]
				_kick(t, (v * randf_range(0.85, 1.15) + away * fast * 0.22 + Vector3.UP * (1.5 + fast * randf_range(0.1, 0.22))) * heft)
				Sfx.at(str(k["snd"]), there, float(k["db"]) + clampf((fast - 20.0) * 0.25, -8.0, 3.0), float(k["pitch"]) * randf_range(0.92, 1.08))
				if t.kind == "hay_bale":
					Game.vfx.smoke(there, 1.8, 0.5, Color(0.75, 0.62, 0.3), v * 0.3)
				elif k.get("puff", "") == "goo":
					Game.vfx.blood(there, v * 0.35 + Vector3.UP * 3.0, 16, "slime")
					Game.vfx.smoke(there, 2.4, 0.4, Color(0.75, 0.9, 0.85), v * 0.2)
				else:
					Game.vfx.dust(there - Vector3.UP * t.half.y, Vector3.UP + v * 0.08, 0.8, 0.45)


func _step(t: Thing, dt: float) -> bool:
	t.rest = maxf(0.0, t.rest - dt)
	t.vel.y -= GRAVITY * dt
	var next := t.p + t.vel * dt
	var space := get_world_3d().direct_space_state
	if t.vel.length_squared() > 9.0:
		var far := t.vel.normalized() * minf(t.half.x, t.half.z) * 0.6
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(t.p, next + far, 1))
		if hit:
			var n: Vector3 = hit["normal"]
			if n.y < 0.6:
				t.vel = t.vel.bounce(n) * 0.4
				next = t.p
				_knock(t)
	var low := t.low()
	var down := space.intersect_ray(PhysicsRayQueryParameters3D.create(next + Vector3.UP * 0.8, next - Vector3.UP * (low + 0.4), 1))
	if down:
		var y := (down["position"] as Vector3).y
		if next.y - low < y:
			next.y = y + low
			if t.vel.y < -2.0:
				_knock(t)
				t.vel.y = -t.vel.y * 0.35
				t.vel.x *= 0.72
				t.vel.z *= 0.72
				t.spin = t.spin * 0.6 + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * absf(t.vel.y) * 0.5
			else:
				t.vel.y = 0.0
				var drag := exp(-3.2 * dt)
				t.vel.x *= drag
				t.vel.z *= drag
				t.spin *= exp(-5.0 * dt)
				# On its feet or flat on one of its sides, whichever is nearer; a flat thing would rather lie.
				var up: Vector3 = down["normal"]
				var side := 0
				var best := -1.0
				for i in 3:
					var how := absf(t.b[i].dot(up)) / sqrt(t.half[i])
					if how > best:
						best = how
						side = i
				var from := t.b[side].normalized()
				var turn := Quaternion(from, up * signf(from.dot(up)))
				t.b = (Basis(Quaternion.IDENTITY.slerp(turn, 1.0 - exp(-9.0 * dt))) * t.b).orthonormalized()
				if t.vel.length_squared() < 0.5:
					t.slow += dt
	elif next.y < _data.height(next.x, next.z) - 25.0 or not _data.inside(next.x, next.z, -20.0):
		return false
	var w := t.spin.length()
	if w > 0.05:
		t.b = (Basis(t.spin / w, w * dt) * t.b).orthonormalized()
	t.p = next
	t.show()
	_file(t)
	return t.slow < 0.5


func _knock(t: Thing) -> void:
	var hard := t.vel.length()
	if hard > 4.0:
		var k := t.about
		Sfx.at(str(k["snd"]), t.p, float(k["db"]) - 8.0 + minf(hard * 0.3, 6.0), float(k["pitch"]) * randf_range(0.9, 1.15))
