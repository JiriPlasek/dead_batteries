class_name Rehearsal
extends Node3D
## What a graphics card has never drawn it has to learn on the spot, and the picture stands still for that long: a tenth of
## a second, or several when the shaders that come with the game are not made for this card. So whatever is going to turn
## up is held in front of the camera once, as a speck nobody can see. It is out of sight at first: meanwhile the other
## cores work out how to draw it, and nobody has to wait for them.

const AWAY := 1.5                      ## Metres in front of the camera.
const SPECK := 0.00002
const AT_ONCE := 3                     ## New ones per picture.
const SOAK := 24                       ## So many pictures out of sight...
const SHOWN := 4                       ## ...and so many in sight.
const LOOK_MS := 1.0                   ## Milliseconds of every picture that go into finding things.

## What has had its turn already.
static var _known: Dictionary[String, bool] = {}

var _roots: Array[Node] = []
var _mine: Array[Node] = []            ## Made for this only. They go when it is over.
var _todo: Array[GeometryInstance3D] = []
var _on: Array[Array] = []             ## [node, how many pictures it has been here]


## Everything that can be seen below these. `mine` are thrown away afterwards.
static func of(roots: Array[Node], mine: Array[Node] = []) -> Rehearsal:
	var r := Rehearsal.new()
	r._roots.assign(roots)
	r._roots.append_array(mine)
	r._mine = mine
	return r


func _init() -> void:
	name = "Rehearsal"
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true


func _exit_tree() -> void:
	for n in _mine:
		if is_instance_valid(n) and not n.is_inside_tree():
			n.free()
	_mine.clear()


func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	global_transform = cam.global_transform * Transform3D(Basis.from_scale(Vector3.ONE * SPECK), Vector3(0, 0, -AWAY))
	var until := Time.get_ticks_usec() + int(LOOK_MS * 1000.0)
	while not _roots.is_empty() and Time.get_ticks_usec() < until:
		_open(_roots.pop_back())
	for i in range(_on.size() - 1, -1, -1):
		_on[i][1] += 1
		var n: GeometryInstance3D = _on[i][0]
		if int(_on[i][1]) == SOAK:
			n.visible = true
		elif int(_on[i][1]) >= SOAK + SHOWN:
			n.queue_free()
			_on.remove_at(i)
	for i in mini(AT_ONCE, _todo.size()):
		var n: GeometryInstance3D = _todo.pop_back()
		n.visible = false
		add_child(n)
		_on.append([n, 0])
	if _roots.is_empty() and _todo.is_empty() and _on.is_empty():
		queue_free()


func _open(n: Node) -> void:
	if not is_instance_valid(n):
		return
	_roots.append_array(n.get_children())
	var g := n as GeometryInstance3D
	if g == null:
		return
	var out: GeometryInstance3D = null
	var mesh: Mesh = null
	if g is MeshInstance3D:
		mesh = (g as MeshInstance3D).mesh
		if mesh == null or _seen(g, mesh):
			return
		var m := MeshInstance3D.new()
		m.mesh = mesh
		for i in mesh.get_surface_count():
			m.set_surface_override_material(i, (g as MeshInstance3D).get_surface_override_material(i))
		out = m
	elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh:
		var from := (g as MultiMeshInstance3D).multimesh
		mesh = from.mesh
		if mesh == null or _seen(g, mesh):
			return
		var mm := MultiMesh.new()
		mm.transform_format = from.transform_format
		mm.use_colors = from.use_colors
		mm.use_custom_data = from.use_custom_data
		mm.mesh = mesh
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D.IDENTITY)
		var m := MultiMeshInstance3D.new()
		m.multimesh = mm
		out = m
	else:
		return
	out.name = g.name if g.name else &"Unnamed"
	out.material_override = g.material_override
	out.material_overlay = g.material_overlay
	out.cast_shadow = g.cast_shadow
	out.transparency = g.transparency
	out.layers = 0xfffff
	_todo.append(out)


## The same material on the same kind of mesh needs to be shown once only.
static func _seen(g: GeometryInstance3D, mesh: Mesh) -> bool:
	var key := "%d %d %d %d " % [0 if g is MeshInstance3D else 1, g.cast_shadow, _id(g.material_override), _id(g.material_overlay)]
	for i in mesh.get_surface_count():
		var m: Material = null
		if g is MeshInstance3D:
			m = (g as MeshInstance3D).get_surface_override_material(i)
		if m == null:
			m = mesh.surface_get_material(i)
		key += "%d:%x " % [_id(m), (mesh as ArrayMesh).surface_get_format(i) if mesh is ArrayMesh else 0]
	if _known.has(key):
		return true
	_known[key] = true
	return false


static func _id(m: Material) -> int:
	return m.get_instance_id() if m else 0
