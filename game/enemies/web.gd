class_name Web
extends RefCounted
## What a spider leaves on a car: silk drawn tight over the bodywork, and rags of it trailing behind on the ground.
## How it lies on each car has been worked out beforehand (tools/dev/drape.gd), so there is nothing to do when it happens.

const SILK := Color(0.46, 0.44, 0.40, 1.0)    ## For the single threads, which Trails draws.
const ACROSS := 17                     ## So many places in a row from left to right.
const TILE := 3.6                      ## Metres of the model that the picture covers.
const RIM := 0.8                       ## So far from the border it is frayed.
const ROPES := 6                       ## What trails behind is hung on these. As in web.gdshader...
const KNOTS := 7                       ## ...and so many knots on each.
const PIECE := 0.42                    ## Metres from one to the next.
const COMES := 0.14                    ## Seconds until all of it is there.
const FLIES := 0.3                     ## How long it takes to come apart in the end.

## Per kind of car: the shape, and where the ropes are tied. The same for everybody.
static var _laid: Dictionary = {}
static var _sheets: Dictionary[String, ArrayMesh] = {}
static var _ties: Dictionary[String, PackedVector3Array] = {}

var car: Car
var look: CarVisual
var age := 0.0
var _sheet: MeshInstance3D
var _mat: ShaderMaterial
var _rope: Array[PackedVector3Array] = []
var _was: Array[PackedVector3Array] = []


static func make(c: Car, v: CarVisual) -> Web:
	var w := Web.new()
	w.car = c
	w.look = v
	w._sheet = sample(v.car_id)
	w._mat = w._sheet.material_override
	v.body.add_child(w._sheet)
	for i in ROPES:
		# Thrown out behind it: they must not all come down in one place.
		var p := PackedVector3Array([w._tied(i)])
		var way := (c.global_basis.z + c.global_basis.x * randf_range(-0.35, 0.35)).normalized()
		for j in range(1, KNOTS):
			p.append(p[j - 1] + way * PIECE * randf_range(0.6, 0.95))
		w._rope.append(p)
		w._was.append(p.duplicate())
	return w


## One of them, by itself.
static func sample(id: String) -> MeshInstance3D:
	if not _sheets.has(id):
		_lay(id)
	var m := ShaderMaterial.new()
	m.shader = preload("res://enemies/web.gdshader")
	m.set_shader_parameter("silk", preload("res://assets/fx/silk.png"))
	m.set_shader_parameter("piece", Vector2(randf(), randf()))
	var mi := MeshInstance3D.new()
	mi.name = "Web"
	mi.mesh = _sheets[id]
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-6, -4, -6), Vector3(12, 9, 14))
	return mi


func _tied(i: int) -> Vector3:
	return look.body.global_transform * _ties[look.car_id][i]


func whole() -> bool:
	return is_instance_valid(look) and is_instance_valid(_sheet)


## `k`: how much of it is left, 1 to 0. The threads go one after the other, most of them near the end.
func draw(dt: float, k: float) -> void:
	age += dt
	dt = minf(dt, 0.04)
	var fast := clampf(car.speed_total() / 20.0, 0.0, 1.0)
	var side := car.global_basis.x
	var into := look.body.global_transform.affine_inverse()
	var knots := PackedVector3Array()
	for i in ROPES:
		var p := _rope[i]
		var was := _was[i]
		p[0] = _tied(i)
		for j in range(1, KNOTS):
			var now := p[j]
			p[j] += (p[j] - was[j]) * 0.93 + Vector3.DOWN * 15.0 * dt * dt
			p[j] += side * sin(age * 13.0 + i * 1.9 - j * 1.1) * 0.7 * fast * dt
			was[j] = now
			var d := p[j] - p[j - 1]
			var far := d.length()
			var most := PIECE * (0.75 + 0.35 * absf(sin(i * 2.4 + 1.0)))
			if far > most:
				p[j] = p[j - 1] + d * (most / far)
			p[j].y = maxf(p[j].y, Game.ground(p[j]) + 0.05)
		_rope[i] = p
		_was[i] = was
		knots.append_array(into * p)
	_mat.set_shader_parameter("knots", knots)
	_mat.set_shader_parameter("left", minf(1.0 - (1.0 - k) * (1.0 - k) * 0.9, age / COMES))


## The last of it has torn: off it flies.
func tear() -> void:
	Sfx.at("web_tear", car.global_position, 2.0)
	for i in ROPES:
		var p := _rope[i]
		for j in range(0, KNOTS - 1, 2):
			Game.trails.leave(p[j], p[j + 1], 0.008, 0.005, SILK, randf_range(0.2, 0.45), 1.0, 0.0, 0.5)
	if whole():
		var m := _mat
		var t := _sheet.create_tween()
		t.tween_method(func(x: float) -> void: m.set_shader_parameter("burst", x), 0.0, 1.0, FLIES)
		t.tween_callback(_sheet.queue_free)
		_sheet = null


## Gone without a word: the wave is over.
func drop() -> void:
	if is_instance_valid(_sheet):
		_sheet.queue_free()
	_sheet = null


# --- The shape --------------------------------------------------------------------------------------------------------------------

static func _lay(id: String) -> void:
	if _laid.is_empty():
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/vehicles/silk.json"))
		_laid = v["cars"] if v is Dictionary else {"": []}
	var pts := PackedVector3Array()
	var raw: Array = _laid.get(id, [])
	for i in range(0, raw.size(), 3):
		pts.append(Vector3(float(raw[i]), float(raw[i + 1]), float(raw[i + 2])))
	if pts.is_empty():
		pts = _tent(CarModels.raw(id)["size"])
	var rows := pts.size() / ACROSS
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var run := PackedFloat32Array()       # How far it is to here from the nose, for every place of a row.
	run.resize(ACROSS)
	var middle := ACROSS / 2
	var ends := Vector2.ZERO
	for i in rows:
		var u := PackedFloat32Array([0.0])
		for j in ACROSS:
			if j > 0:
				u.append(u[j - 1] + pts[i * ACROSS + j].distance_to(pts[i * ACROSS + j - 1]))
			if i > 0:
				run[j] += pts[i * ACROSS + j].distance_to(pts[(i - 1) * ACROSS + j])
		for j in ACROSS:
			var along := pts[mini(i + 1, rows - 1) * ACROSS + j] - pts[maxi(i - 1, 0) * ACROSS + j]
			var over := pts[i * ACROSS + mini(j + 1, ACROSS - 1)] - pts[i * ACROSS + maxi(j - 1, 0)]
			var n := along.cross(over)
			var rim := minf(minf(u[j], u[ACROSS - 1] - u[j]), run[j]) / RIM
			st.set_normal(n.normalized() if n.length() > 0.0001 else Vector3.UP)
			st.set_uv(Vector2(u[j] - u[middle], run[middle]) / TILE)
			st.set_uv2(Vector2(minf(rim, 1.0), lerpf(1.0, 0.3, minf(rim, 1.0))))
			st.set_color(Color(0, 0, 0, 0))
			st.add_vertex(pts[i * ACROSS + j])
		ends = Vector2(-u[middle], u[ACROSS - 1] - u[middle])
	for i in rows - 1:
		for j in ACROSS - 1:
			var a := i * ACROSS + j
			for k: int in [a, a + 1, a + ACROSS, a + 1, a + ACROSS + 1, a + ACROSS]:
				st.add_index(k)
	# What hangs behind. Where that is, the shader finds out.
	var first := rows * ACROSS
	var wide := (ROPES - 1) * 3 + 1
	var long := (KNOTS - 1) * 2 + 1
	for i in long:
		for j in wide:
			var r := float(j) / (wide - 1)
			var n := float(i) / (long - 1)
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(lerpf(ends.x, ends.y, r), run[middle] + n * (KNOTS - 1) * PIECE / CarModels.SIZE) / TILE)
			st.set_uv2(Vector2(minf(minf(r, 1.0 - r) * 5.0, 1.0), 0.5))
			st.set_color(Color(r, n, 0.0, 1.0))
			st.add_vertex(Vector3.ZERO)
	for i in long - 1:
		for j in wide - 1:
			var a := first + i * wide + j
			for k: int in [a, a + 1, a + wide, a + 1, a + wide + 1, a + wide]:
				st.add_index(k)
	_sheets[id] = st.commit()
	var last := (rows - 1) * ACROSS
	var ties := PackedVector3Array()
	for i in ROPES:
		ties.append(pts[last + roundi(lerpf(1.0, ACROSS - 2.0, float(i) / (ROPES - 1)))])
	_ties[id] = ties


## For a car nobody has laid one on yet: over a box as big as it.
static func _tent(s: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in 12:
		var z := lerpf(-0.5, 0.5, i / 11.0) * s.z
		var high := s.y * (0.95 - 0.35 * pow(absf(i / 5.5 - 1.0), 3.0))
		for j in ACROSS:
			var a := lerpf(PI, 0.0, float(j) / (ACROSS - 1))
			out.append(Vector3(clampf(cos(a) * 1.3, -1.0, 1.0) * s.x * 0.5, lerpf(s.y * 0.3, high, minf(sin(a) * 1.5, 1.0)), z))
	return out
