class_name RatHole
extends Node3D
## Where the rat came through the floor. A board of this floor is as wide as a street, so what stands round the hole are
## splinters of one, as long as a car.

const STAYS := 24.0
const SHUTS := 2.5

static var _mesh: ArrayMesh
var t := 0.0
var _flat := Basis.IDENTITY


static func make(p: Vector3, up: Vector3, yaw: float, size: float) -> RatHole:
	var h := RatHole.new()
	h.position = p + up * 0.04
	h._flat = Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, yaw).scaled(Vector3.ONE * size)
	var m := MeshInstance3D.new()
	m.mesh = mesh()
	h.add_child(m)
	h.basis = h._flat * Basis.from_scale(Vector3(0.6, 0.3, 0.6))
	return h


func _process(dt: float) -> void:
	t += dt
	var k := clampf(t / 0.14, 0.0, 1.0)
	var over := 1.0 + 0.25 * sin(clampf(t / 0.3, 0.0, 1.0) * PI)
	var gone := clampf((t - STAYS) / SHUTS, 0.0, 1.0)
	if gone >= 1.0:
		queue_free()
		return
	basis = _flat * Basis.from_scale(Vector3(lerpf(0.6, 1.0, k), lerpf(0.3, 1.0, k) * over * (1.0 - gone) + 0.01, lerpf(0.6, 1.0, k)) * (1.0 - gone * 0.6))


## Made once and always the same: nobody counts splinters.
static func mesh() -> ArrayMesh:
	if _mesh:
		return _mesh
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	# The hole. Black, whatever lamp shines on it.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim: Array[Vector3] = []
	for i in 26:
		var a := TAU * i / 26.0
		var r := rng.randf_range(0.8, 1.06) if i % 2 == 0 else rng.randf_range(0.62, 0.82)
		rim.append(Vector3(cos(a) * 2.0 * r, 0.0, sin(a) * 3.0 * r))
	for i in rim.size():
		for v: Vector3 in [Vector3.ZERO, rim[i], rim[(i + 1) % rim.size()]]:
			st.set_normal(Vector3.UP)
			st.add_vertex(v)
	_mesh = st.commit()
	var dark := StandardMaterial3D.new()
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dark.albedo_color = Color(0.004, 0.003, 0.002)
	_mesh.surface_set_material(0, dark)
	# What is left of the board, bent up and outwards.
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 13:
		var a := TAU * (i + rng.randf_range(-0.25, 0.25)) / 13.0
		var out := Vector3(cos(a), 0.0, sin(a) * 1.2).normalized()
		var lean := rng.randf_range(0.2, 1.15)
		_piece(st, Vector3(cos(a) * 1.85, -0.25, sin(a) * 2.8), (Vector3.UP * cos(lean) + out * sin(lean)).normalized(), out,
			rng.randf_range(1.1, 2.5), rng.randf_range(0.5, 1.1), rng)
	# And a few that lie about, one way up or the other.
	for i in 7:
		var a := rng.randf() * TAU
		var way := Vector3.RIGHT.rotated(Vector3.UP, rng.randf() * TAU)
		_piece(st, Vector3(cos(a) * rng.randf_range(2.9, 4.4), 0.08, sin(a) * rng.randf_range(3.7, 5.2)), way, Vector3.UP if i % 2 else Vector3.DOWN,
			rng.randf_range(0.7, 1.8), rng.randf_range(0.2, 0.55), rng)
	st.generate_tangents()
	st.commit(_mesh)
	_mesh.surface_set_material(1, Surfaces.get_material("plywood"))
	return _mesh


## A piece of a board: torn along the grain, so it ends in several points, and no two are equally long. `face` is where the
## side points that people used to walk on.
static func _piece(st: SurfaceTool, root: Vector3, along: Vector3, face: Vector3, long: float, wide: float, rng: RandomNumberGenerator) -> void:
	var side := along.cross(face).normalized()
	var n := rng.randi_range(2, 4)
	var thick := rng.randf_range(0.11, 0.2)
	var bend := rng.randf_range(0.03, 0.14)
	for i in n:
		var u := (i + 0.5) / n - 0.5
		_splinter(st, root + side * u * wide, (along + side * u * rng.randf_range(-0.15, 0.3)).normalized(), face, long * rng.randf_range(0.45, 1.0),
			wide / n * rng.randf_range(0.95, 1.2), thick * rng.randf_range(0.7, 1.0), bend, rng)


## Wide where it broke off, thin where it ends.
static func _splinter(st: SurfaceTool, root: Vector3, along: Vector3, face: Vector3, long: float, wide: float, thick: float, bend: float, rng: RandomNumberGenerator) -> void:
	var side := along.cross(face).normalized()
	var n := side.cross(along).normalized()
	var tip := rng.randf_range(0.04, 0.22)
	var skew := rng.randf_range(-0.4, 0.4) * wide
	var tone := rng.randf()
	var at: Array[Vector3] = []
	for k in 3:
		var u := [0.0, 0.55, 1.0][k] as float
		var w := [1.0, rng.randf_range(0.7, 0.95), tip][k] as float * wide * 0.5
		var h := lerpf(1.0, 0.3, u) * thick * 0.5
		var c := root + along * long * u + side * skew * u + n * sin(u * 2.0) * bend * long
		at.append_array([c - side * w - n * h, c + side * w - n * h, c + side * w + n * h, c - side * w + n * h] as Array[Vector3])
	for k in 2:
		for e in 4:
			var a := at[k * 4 + e]
			var b := at[k * 4 + (e + 1) % 4]
			# Dark where the floor was, and fresh wood everywhere else.
			_quad(st, a, b, at[k * 4 + 4 + (e + 1) % 4], at[k * 4 + 4 + e], along, 0.05 if e == 2 else 1.0, tone)
	_quad(st, at[8], at[9], at[10], at[11], along, 1.0, tone)


static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, grain: Vector3, clean: float, tone: float) -> void:
	var n := (b - a).cross(d - a)
	if n.length_squared() < 0.0000001:
		return
	n = -n.normalized()
	var across := n.cross(grain).normalized()
	for v: Vector3 in [a, b, c, a, c, d]:
		st.set_normal(n)
		st.set_color(Color(clean, 0.9 * clean, tone))
		st.set_uv(Vector2(v.dot(grain) * 0.7 + tone * 5.0, v.dot(across) * 0.9 + tone * 3.0))
		st.add_vertex(v)
