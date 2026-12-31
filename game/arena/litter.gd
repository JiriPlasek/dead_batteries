class_name Litter
extends Node3D
## Cones, barrels, tyres and hay standing about. A car that hits one sends it flying and does not feel a thing; explosions
## scatter them. Only for the eyes, so every machine does this for itself and nothing of it goes over the network.

## heft: how much of the car's speed it takes along. r: half its width. Sounds at the hit.
const KINDS: Dictionary[String, Dictionary] = {
	"traffic_cone": {"r": 0.24, "heft": 1.2, "snd": "bullet_impact_dirt", "pitch": 0.7, "db": 2.0},
	"drum_barrel": {"r": 0.32, "heft": 1.05, "snd": "crash_light", "pitch": 1.5, "db": -3.0},
	"barrier_plastic": {"r": 0.7, "heft": 0.9, "snd": "crate_land", "pitch": 1.1, "db": -4.0},
	"tyre_stack": {"r": 0.5, "heft": 0.8, "snd": "land_soft", "pitch": 0.9, "db": 3.0},
	"hay_bale": {"r": 0.9, "heft": 0.55, "snd": "land_soft", "pitch": 0.7, "db": 3.0},
	"pallet_stack": {"r": 0.7, "heft": 0.75, "snd": "crate_land", "pitch": 0.95, "db": -3.0},
	"cable_spool": {"r": 0.8, "heft": 0.6, "snd": "crate_land", "pitch": 0.75, "db": -2.0},
}
const CELL := 16.0
const SEEN := 130.0
const GRAVITY := 22.0

class Thing:
	var kind := ""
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

var things: Array[Thing] = []
var _cells: Dictionary[Vector2i, Array] = {}
var _go: Array[Thing] = []             ## Those in motion.
var _data: MapData


## `breathe` may wait for the next picture between two of them.
func fill(data: MapData, breathe: Callable) -> void:
	_data = data
	var models: Dictionary[String, Node3D] = {}
	for a: Array in data.layout.get("litter", []):
		var kind := str(a[0])
		var path := "res://assets/structures/%s.glb" % kind
		if not KINDS.has(kind) or not ResourceLoader.exists(path):
			continue
		if not models.has(kind):
			models[kind] = await _model(path, breathe)
		_put(kind, models[kind], float(a[1]), float(a[2]), float(a[3]), float(a[4]) if a.size() > 4 and a[4] != null else NAN)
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
					var heft: float = KINDS[t.kind]["heft"]
					_kick(t, (away.normalized() * (6.0 + 14.0 * k) + Vector3.UP * (4.0 + 9.0 * k)) * heft)


func _kick(t: Thing, v: Vector3) -> void:
	t.vel = v
	t.spin = Vector3(randf_range(-1, 1), randf_range(-0.6, 0.6), randf_range(-1, 1)).normalized() * clampf(v.length() * 0.55, 2.0, 14.0)
	t.rest = 0.2
	t.slow = 0.0
	if not t.moving:
		t.moving = true
		_go.append(t)


func _physics_process(dt: float) -> void:
	if Game.cars:
		for c: Car in Game.cars.all.values():
			_meet(c)
	for i in range(_go.size() - 1, -1, -1):
		if not _step(_go[i], dt):
			_go[i].moving = false
			_go.remove_at(i)


func _meet(c: Car) -> void:
	var at := c.global_position
	var x0 := floori((at.x - 2.6) / CELL)
	var x1 := floori((at.x + 2.6) / CELL)
	var z0 := floori((at.z - 2.6) / CELL)
	var z1 := floori((at.z + 2.6) / CELL)
	for x in range(x0, x1 + 1):
		for z in range(z0, z1 + 1):
			for t: Thing in _cells.get(Vector2i(x, z), []):
				if t.rest > 0.0 or absf(t.p.x - at.x) > 3.4 or absf(t.p.z - at.z) > 3.4:
					continue
				var k: Dictionary = KINDS[t.kind]
				var gap := Horde.car_gap(c, t.p)
				if gap > float(k["r"]):
					continue
				var v := c.linear_velocity
				var fast := v.length()
				var away := t.p - c.middle()
				away.y = 0.0
				away = away.normalized() if away.length_squared() > 0.01 else -c.global_basis.z
				if fast < 2.5:
					t.p += away * (float(k["r"]) - gap)
					t.show()
					continue
				var heft: float = k["heft"]
				_kick(t, (v * randf_range(0.85, 1.15) + away * fast * 0.22 + Vector3.UP * (1.5 + fast * randf_range(0.1, 0.22))) * heft)
				Sfx.at(str(k["snd"]), t.p, float(k["db"]) + clampf((fast - 20.0) * 0.25, -8.0, 3.0), float(k["pitch"]) * randf_range(0.92, 1.08))
				if t.kind == "hay_bale":
					Game.vfx.smoke(t.p, 1.8, 0.5, Color(0.75, 0.62, 0.3), v * 0.3)
				else:
					Game.vfx.dust(t.p - Vector3.UP * t.half.y, Vector3.UP + v * 0.08, 0.8, 0.45)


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
				# On its side or on its feet, whichever is nearer.
				var up: Vector3 = down["normal"]
				var stand := t.b.y.dot(up)
				var to := up * signf(stand) if absf(stand) > 0.72 else (t.b.y - up * stand).normalized()
				var turn := Quaternion(t.b.y.normalized(), to.normalized()) if t.b.y.normalized().dot(to) > -0.999 else Quaternion.IDENTITY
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
		var k: Dictionary = KINDS[t.kind]
		Sfx.at(str(k["snd"]), t.p, float(k["db"]) - 8.0 + minf(hard * 0.3, 6.0), float(k["pitch"]) * randf_range(0.9, 1.15))
