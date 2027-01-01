class_name RatHole
extends Node3D
## Where the rat comes up through the floor of the shop, or goes back under it. The lino there is older than its owner and as stiff
## as slate: first it rises like a lid and cracks from the middle outwards, then it breaks open along these cracks. As soon as the
## rat is through, what was below falls in behind it, so that nobody ever drives across a hole. The plates stay standing round it
## until somebody gets at them. How far each of them stands open is worked out in the shader.

const STAYS := 24.0
const SHUTS := 2.5
const COMES := 0.2                     ## Seconds until all of it is there: until then it is the floor.
const HOLDS := 0.15                    ## So far it opens before it breaks. 1: as far as it goes, 2: flat on the floor outside.
const CAVES := 0.85                    ## Seconds after that until it falls in...
const FALLS := 0.45                    ## ...and until it has.
const HALF := Vector2(2.1, 3.1)        ## Half as wide and half as long as the hole is.
const THICK := 0.17
const PLATES := 11
const ROWS := 6

enum { PLATE, TIP, LOOSE, HOLE, CRACK }     ## As in the shader.

static var _mesh: ArrayMesh
static var _rubble: ArrayMesh          ## What lies round it...
static var _filling: ArrayMesh         ## ...and in it...
static var _shade: ArrayMesh           ## ...and how dark it is below all that.
static var _mat: ShaderMaterial
static var _of: Material               ## The floor whose pictures are in there.

var t := 0.0
var _heaves := 0.0                     ## For so long it holds.
var _since := -1.0                     ## Seconds since it broke. Below zero: it still holds.
var _from := 0.0
var _inwards := false
var _pressed := 0.0
var _size := 1.0
var _plates := MeshInstance3D.new()
var _rest := MeshInstance3D.new()
var _fill := MeshInstance3D.new()
var _dark := MeshInstance3D.new()

## What the shader wants to know about every corner, see there.
class Sheet:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	var c0 := PackedFloat32Array()
	var c1 := PackedFloat32Array()
	var hangs := Color()
	var bends := Color()

	## Three corners, whichever way round they are given: `face` is where they look. `layer`: 1 the print, 0 the felt.
	func tri(p: Array[Vector3], face: Vector3, side: float, was: Array[Vector2] = [], layer: Array[float] = []) -> void:
		var turn := (p[1] - p[0]).cross(p[2] - p[0]).dot(face) > 0.0
		for i: int in ([0, 2, 1] if turn else [0, 1, 2]):
			v.append(p[i])
			n.append(face)
			c.append(Color(side, clampf(1.0 + p[i].y / THICK, 0.0, 1.0) if layer.is_empty() else layer[i], bends.b))
			uv.append(Vector2(p[i].x, p[i].z) if was.is_empty() else was[i])
			for x: float in [hangs.r, hangs.g, hangs.b, hangs.a]:
				c0.append(x)
			for x: float in [bends.r, bends.g, bends.b, bends.a]:
				c1.append(x)

	func quad(a: Vector3, b: Vector3, c_: Vector3, d: Vector3, face: Vector3, side: float) -> void:
		tri([a, b, c_], face, side)
		tri([a, c_, d], face, side)


## `heaves`: so many seconds something pushes from below before somebody says burst().
static func make(p: Vector3, up: Vector3, yaw: float, size: float, heaves := 0.0) -> RatHole:
	if _mesh == null:
		_mesh = _build()
		_scatter()
	_look_at_floor()
	var h := RatHole.new()
	h._heaves = heaves
	h._size = size
	h._plates.mesh = _mesh
	h._plates.material_override = _mat
	h._plates.custom_aabb = AABB(Vector3(-7.0, -1.0, -8.0), Vector3(14.0, 5.0, 16.0))
	h._rest.mesh = _rubble
	h._fill.mesh = _filling
	h._dark.mesh = _shade
	h._dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	h.add_child(h._plates)
	for m: MeshInstance3D in [h._rest, h._fill, h._dark]:
		m.scale = Vector3.ONE * 0.001
		h.add_child(m)
	h.put(p, up, yaw)
	h._show(0.0, 1.0)
	return h


func put(p: Vector3, up: Vector3, yaw: float) -> void:
	position = p
	basis = Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, yaw).scaled(Vector3.ONE * _size)
	_plates.set_instance_shader_parameter(&"place", Vector4(p.x, p.z, cos(yaw) * _size, sin(yaw) * _size))


## It cannot take any more. Inwards: somebody has gone down through it, and all of it with him.
func burst(inwards := false) -> void:
	_inwards = inwards
	_since = 0.0
	_from = HOLDS if t > 0.0 else 0.0


func _process(dt: float) -> void:
	t += dt
	if _since < 0.0:
		var k := clampf(t / maxf(_heaves, 0.01), 0.0, 1.0)
		_show(HOLDS * k * k, maxf(1.0 - t / COMES, clampf(t - _heaves - 1.0, 0.0, 1.0)))
		if t > _heaves + 2.0:
			queue_free()                         # Nobody has come after all.
		return
	_since += dt
	var gone := clampf((_since - STAYS) / SHUTS, 0.0, 1.0)
	if gone >= 1.0:
		queue_free()
		return
	var open := 1.0 - (1.0 - _from) * exp(-15.0 * _since) * cos(24.0 * _since)
	if _inwards:
		open = lerpf(_from, -1.0, 1.0 - exp(-22.0 * _since))
	elif _pressed > 0.0 or _since > 0.8 and _driven_over():
		if _pressed == 0.0:
			Sfx.at("lino_burst" if Sfx.has("lino_burst") else "plastic_break", position, -12.0, 1.35)
		_pressed = minf(_pressed + dt * 9.0, 1.0)
		open += _pressed
	_show(open, gone)
	_rest.scale = Vector3.ONE * clampf(_since / 0.1, 0.001, 1.0)
	_rest.position.y = -0.7 * gone
	_dark.scale = _rest.scale
	_dark.transparency = gone
	var full := smoothstep(CAVES, CAVES + FALLS, _since)
	if full <= 0.0:
		return
	if _fill.scale.x < 1.0:
		_fill.scale = Vector3.ONE
		for i in 9:
			var a := TAU * i / 9.0
			Game.vfx.dust(global_transform * Vector3(cos(a) * 1.3, 0.1, sin(a) * 2.1), Vector3.UP * randf_range(0.4, 1.8), 1.9, 0.5, 1.1)
	_fill.position.y = -0.6 * (1.0 - full) - 0.7 * gone
	_plates.set_instance_shader_parameter(&"full", full)


func _show(open: float, fade: float) -> void:
	_plates.set_instance_shader_parameter(&"open", open)
	_plates.set_instance_shader_parameter(&"fade", fade)


func _driven_over() -> bool:
	for c: Car in Game.cars.all.values():
		var off := c.global_position - position
		if absf(off.y) < 1.8 and Vector2(off.x, off.z).length() < (HALF.y + 1.2) * _size:
			return true
	# The one who has made it stands right in the middle of it. Straight ahead nothing is in its way, but round it goes through them.
	for f: Foe in Game.horde.folk.rats.mine:
		for p in f.spine:
			var q := to_local(p)
			if not f.under and absf(q.x) > 0.9 and Vector2(q.x / 3.3, q.z / 4.2).length_squared() < 1.0:
				return true
	return false


## The plates are pieces of the floor of this map, in the place where they were.
static func _look_at_floor() -> void:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = preload("res://enemies/rat_hole.gdshader")
		_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
		_mat.set_shader_parameter("half_size", HALF)
	var of: ShaderMaterial = Game.arena.map.ground_mat if Game.arena and Game.arena.map else null
	if of == _of:
		return
	_of = of
	var lino: Texture2D = of.get_shader_parameter("lino_d") if of else null
	_mat.set_shader_parameter("lino_on", 1.0 if lino else 0.0)
	for k: String in ["lino_d", "lino_n", "rug_d", "m_splat", "m_marks", "m_masks"]:
		_mat.set_shader_parameter(k, of.get_shader_parameter(k) if lino else null)
	if lino:
		for k: String in ["rug", "seams"]:
			var v: Variant = of.get_shader_parameter(k)
			_mat.set_shader_parameter(k, v if v != null else RenderingServer.shader_get_parameter_default(of.shader.get_rid(), StringName(k)))


## The next act has a floor of its own.
static func forget() -> void:
	_mat = null
	_of = null


# --- Made once, and always the same: nobody counts the pieces -------------------------------------------------------------------------

static func _build() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var o := Sheet.new()
	# Where the edge is, where they all meet, and on what line it tears from the one to the other.
	var mid := Vector2(0.2, -0.3)
	var rim: Array[Vector2] = []
	var tears: Array[PackedVector2Array] = []
	for i in PLATES:
		var a := TAU * (i + rng.randf_range(-0.27, 0.27)) / PLATES
		rim.append(Vector2(cos(a), sin(a)) * HALF * rng.randf_range(0.93, 1.1))
		var tear := PackedVector2Array()
		var side := (mid - rim[i]).orthogonal().normalized()
		for k in ROWS + 1:
			var u := float(k) / ROWS
			tear.append(rim[i].lerp(mid, u) + side * rng.randf_range(-0.2, 0.2) * sin(u * PI))
		tears.append(tear)
	for i in PLATES:
		var j := (i + 1) % PLATES
		var out := (rim[i] + rim[j]).normalized()
		# Whoever comes out walks over those in front of him. The others stand up, some more and some less.
		var lean := rng.randf_range(2.55, 2.85) if out.y < -0.72 else rng.randf_range(1.0, 2.05)
		_plate(o, tears[i], tears[j], mid, lean, rng.randf_range(0.04, 0.24), rng.randi_range(3, ROWS), rng)
		# What is below it.
		o.hangs = Color()
		o.bends = Color(0.0, 0.0, 0.5, HOLE)
		o.tri([_flat(mid, 0.03), _flat(rim[i], 0.03), _flat(rim[j], 0.03)], Vector3.UP, 1.0)
		if rng.randf() < 0.75:
			_crack(o, rim[i], (rim[i] - mid).normalized().rotated(rng.randf_range(-0.4, 0.4)), rng.randf_range(0.9, 2.7), rng)
	for i in 10:
		var a := rng.randf() * TAU
		_shard(o, Vector2(cos(a), sin(a)) * (HALF + Vector2.ONE * rng.randf_range(0.5, 2.0)), rng.randf_range(0.28, 0.75), i % 2 == 0, rng)
	var all := []
	all.resize(Mesh.ARRAY_MAX)
	all[Mesh.ARRAY_VERTEX] = o.v
	all[Mesh.ARRAY_NORMAL] = o.n
	all[Mesh.ARRAY_COLOR] = o.c
	all[Mesh.ARRAY_TEX_UV] = o.uv
	all[Mesh.ARRAY_CUSTOM0] = o.c0
	all[Mesh.ARRAY_CUSTOM1] = o.c1
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, all, [], {},
		(Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	return m


static func _flat(p: Vector2, y := 0.0) -> Vector3:
	return Vector3(p.x, y, p.y)


## One piece of the lid, between two tears. It hangs on the rim, and at row `ends` it has broken off.
static func _plate(o: Sheet, left: PackedVector2Array, right: PackedVector2Array, mid: Vector2, lean: float, bend: float, ends: int, rng: RandomNumberGenerator) -> void:
	var way := (right[0] - left[0]).orthogonal().normalized()
	if way.dot(mid - left[0]) < 0.0:
		way = -way
	o.hangs = Color(left[0].x, left[0].y, way.x, way.y)
	var down := Vector3.DOWN * THICK
	var chance := rng.randf()
	for k in ROWS:
		var a := _flat(left[k])
		var b := _flat(right[k])
		var c := _flat(right[k + 1])
		var d := _flat(left[k + 1])
		o.bends = Color(lean, bend, chance, PLATE if k < ends else TIP)
		o.quad(a, b, c, d, Vector3.UP, 1.0)
		if k >= ends:
			continue
		o.quad(a + down, b + down, c + down, d + down, Vector3.DOWN, 0.0)
		var centre := (a + b + c + d) * 0.25
		_wall(o, a, d, centre)
		_wall(o, b, c, centre)
	if ends < ROWS:
		# It has not broken off in a straight line.
		o.bends = Color(lean, bend, chance, PLATE)
		var a := _flat(left[ends])
		var b := _flat(right[ends])
		var c := a.lerp(b, rng.randf_range(0.25, 0.75)) + _flat(way) * rng.randf_range(0.15, 0.55)
		o.tri([a, b, c], Vector3.UP, 1.0)
		o.tri([a + down, b + down, c + down], Vector3.DOWN, 0.0)
		_wall(o, a, c, (a + b) * 0.5)
		_wall(o, c, b, (a + b) * 0.5)


## As thick as the lino is, from one corner to the next, looking away from the middle of the piece.
static func _wall(o: Sheet, a: Vector3, b: Vector3, centre: Vector3) -> void:
	var face := (b - a).cross(Vector3.UP).normalized()
	if face.dot((a + b) * 0.5 - centre) < 0.0:
		face = -face
	if face != Vector3.ZERO:
		o.quad(a, b, b + Vector3.DOWN * THICK, a + Vector3.DOWN * THICK, face, 0.5)


## The floor round it has got something as well: a tear that runs on and ends somewhere.
static func _crack(o: Sheet, from: Vector2, dir: Vector2, long: float, rng: RandomNumberGenerator) -> void:
	o.hangs = Color(from.x, 0.045, from.y, 0.0)
	o.bends = Color(0.0, 0.0, rng.randf(), CRACK)
	var side := dir.orthogonal()
	var p := from
	var w := 0.09
	for k in 4:
		var q := from + dir * long * (k + 1) * 0.25 + side * rng.randf_range(-0.08, 0.08) * long
		var u := [0.055, 0.04, 0.02, 0.0][k] as float
		o.quad(_flat(p - side * w, 0.045), _flat(p + side * w, 0.045), _flat(q + side * u, 0.045), _flat(q - side * u, 0.045), Vector3.UP, 0.5)
		p = q
		w = u


## A piece of the lid that lies about, one way up or the other.
static func _shard(o: Sheet, at: Vector2, r: float, printed: bool, rng: RandomNumberGenerator) -> void:
	var n := rng.randi_range(4, 6)
	var was := Vector2(rng.randf_range(-1.2, 1.2), rng.randf_range(-1.8, 1.8))
	var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(0.02, 0.17) + (0.0 if printed else PI))
	var top: Array[Vector3] = []
	var low: Array[Vector3] = []
	var flat: Array[Vector2] = []
	var least := 9.0
	for i in n:
		var a := TAU * (i + rng.randf_range(-0.3, 0.3)) / n
		var p := Vector2(cos(a), sin(a)) * r * rng.randf_range(0.6, 1.2)
		flat.append(was + p)
		top.append(b * _flat(p, THICK * 0.5))
		low.append(b * _flat(p, -THICK * 0.5))
		least = minf(least, minf(top[i].y, low[i].y))
	var to := _flat(at, 0.03 - least)
	for i in n:
		top[i] += to
		low[i] += to
	o.hangs = Color(at.x * 0.3, 1.2, at.y * 0.3, 0.0)
	o.bends = Color(0.0, 0.0, rng.randf(), LOOSE)
	for i in range(1, n - 1):
		var f: Array[Vector2] = [flat[0], flat[i], flat[i + 1]]
		o.tri([top[0], top[i], top[i + 1]], b.y, 1.0, f)
		o.tri([low[0], low[i], low[i + 1]], -b.y, 0.0, f)
	for i in n:
		var j := (i + 1) % n
		var face := b.y.cross(top[j] - top[i]).normalized()
		if face.dot((top[i] + top[j]) * 0.5 - to) < 0.0:
			face = -face
		var f: Array[Vector2] = [flat[i], flat[j], flat[j]]
		o.tri([top[i], top[j], low[j]], face, 0.5, f, [1.0, 1.0, 0.0])
		f = [flat[i], flat[j], flat[i]]
		o.tri([top[i], low[j], low[i]], face, 0.5, f, [1.0, 0.0, 0.0])


## What the lino was glued to: old screed. It crumbles.
static func _scatter() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var dark := SurfaceTool.new()
	dark.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 40:
		var a := rng.randf() * TAU
		var far := pow(rng.randf(), 2.0) * 2.6
		var big := rng.randf_range(0.3, 0.52) if i < 7 else rng.randf_range(0.08, 0.24)
		var at := Vector2(cos(a), sin(a)) * (HALF * 1.02 + Vector2.ONE * far)
		_lump(st, at, big, 0.0, rng)
		_shadow(dark, at, big * 0.5, big * 1.9, 0.75)
	_rubble = _stone(st)
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var there: Array[Vector3] = []
	for i in 72:
		# The big ones first, and every one of them where there is most room left.
		var big := lerpf(0.62, 0.2, sqrt(i / 72.0)) * rng.randf_range(0.85, 1.15)
		var best := Vector2.ZERO
		var room := -9.0
		for k in 12:
			var p := Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * (HALF - Vector2.ONE * big * 0.45)
			var free := 9.0
			for o in there:
				free = minf(free, Vector2(o.x, o.y).distance_to(p) - (o.z + big) * 0.8)
			if free > room:
				room = free
				best = p
		there.append(Vector3(best.x, best.y, big))
		_lump(st, best, big, rng.randf_range(-0.16, -0.04), rng)
	_filling = _stone(st)
	# Where the floor ends it is darker all round, plates or not.
	for i in 28:
		var a := Vector2.from_angle(TAU * i / 28.0)
		var b := Vector2.from_angle(TAU * (i + 1) / 28.0)
		_dim(dark, [a * HALF * 0.94, b * HALF * 0.94, b * (HALF + Vector2.ONE * 1.5)], [0.6, 0.6, 0.0])
		_dim(dark, [a * HALF * 0.94, b * (HALF + Vector2.ONE * 1.5), a * (HALF + Vector2.ONE * 1.5)], [0.6, 0.0, 0.0])
	_shade = dark.commit()
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	_shade.surface_set_material(0, m)


static func _stone(st: SurfaceTool) -> ArrayMesh:
	st.generate_tangents()
	var m := st.commit()
	m.surface_set_material(0, Surfaces.get_material("concrete_dirty"))
	return m


## Round and dark in the middle.
static func _shadow(st: SurfaceTool, at: Vector2, inner: float, outer: float, much: float) -> void:
	for i in 9:
		var a := Vector2.from_angle(TAU * i / 9.0)
		var b := Vector2.from_angle(TAU * (i + 1) / 9.0)
		_dim(st, [at, at + a * inner, at + b * inner], [much, much, much])
		_dim(st, [at + a * inner, at + b * inner, at + b * outer], [much, much, 0.0])
		_dim(st, [at + a * inner, at + b * outer, at + a * outer], [much, 0.0, 0.0])


static func _dim(st: SurfaceTool, p: Array[Vector2], much: Array[float]) -> void:
	for i in 3:
		st.set_color(Color(0.0, 0.0, 0.0, much[i]))
		st.add_vertex(_flat(p[i], 0.05))


## A piece of a slab: flat on top, as it was poured, and broken all round. `low`: how deep it lies.
static func _lump(st: SurfaceTool, at: Vector2, big: float, low: float, rng: RandomNumberGenerator) -> void:
	var n := rng.randi_range(5, 7)
	var tilt := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(0.05, 0.45)) * Basis(Vector3.UP, rng.randf() * TAU)
	var high := big * rng.randf_range(0.42, 0.85)
	var p: Array[Vector3] = []
	var least := 9.0
	for i in n * 2 + 1:
		var a := TAU * (i % n + rng.randf_range(-0.28, 0.28)) / n
		var r := big * rng.randf_range(0.75, 1.1) * (1.0 if i < n else rng.randf_range(0.62, 0.92))
		var q := Vector3(cos(a) * r, 0.0 if i < n else high * rng.randf_range(0.82, 1.1), sin(a) * r)
		if i == n * 2:
			q = Vector3(0.0, high, 0.0)
		p.append(tilt * q)
		least = minf(least, p[i].y)
	var to := _flat(at, low - least - big * 0.08)
	var tone := rng.randf()
	for i in n:
		var j := (i + 1) % n
		for t3: Array in [[i, j, n + j], [i, n + j, n + i], [n + i, n + j, n * 2]]:
			var q: Array[Vector3] = [p[int(t3[0])], p[int(t3[1])], p[int(t3[2])]]
			var face := (q[1] - q[0]).cross(q[2] - q[0]).normalized()
			if face.dot((q[0] + q[1] + q[2]) / 3.0 - tilt * Vector3(0.0, high * 0.45, 0.0)) < 0.0:
				face = -face
			else:
				q = [q[0], q[2], q[1]]
			var u := face.cross(Vector3.UP if absf(face.y) < 0.9 else Vector3.RIGHT).normalized()
			for c in q:
				st.set_normal(face)
				st.set_color(Color(rng.randf_range(0.55, 1.0), 0.7, tone))
				st.set_uv(Vector2(c.dot(u), c.dot(face.cross(u))) + Vector2.ONE * tone * 4.0)
				st.add_vertex(to + c)
