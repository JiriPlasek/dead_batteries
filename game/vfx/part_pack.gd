class_name PartPack
## Models come with one surface for every kind of stuff: rubber, chrome, black plastic. All of those are the same shader
## with other numbers, so the numbers can sit in the corners of the mesh instead, and a car is drawn in three pieces
## instead of thirty. Its shadow is one piece without any material at all.

## Surfaces that stay on their own: they are repainted while the game runs, or need a shader of their own.
const KEEP: Array[String] = ["paint", "rim", "light_rear", "glass_clear", "led_strip", "strobe_glass", "battery_glow"]

class Group:
	var v := PackedVector3Array()
	var nor := PackedVector3Array()
	var col := PackedColorArray()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var more := PackedVector2Array()
	var idx := PackedInt32Array()

## Models with their pieces already joined, as tools/dev/bake.sh leaves them.
const READY := "res://assets/packed/%s.scn"

static var _ready_made: Dictionary[String, PackedScene] = {}
static var _packed: Dictionary[String, ArrayMesh] = {}
static var _dark: Dictionary[String, ArrayMesh] = {}
static var _mat: ShaderMaterial


static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = preload("res://vfx/car_parts.gdshader")
		_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	return _mat


static func exists(path: String) -> bool:
	return ResourceLoader.exists(READY % path.get_file().get_basename()) or ResourceLoader.exists(path)


## A model in as few pieces as it can be drawn in. Joining them takes a quarter of a second for a car, so it is done
## beforehand; only a model that has changed since the last time is joined here.
static func open(path: String) -> Node3D:
	if not _ready_made.has(path):
		var made := READY % path.get_file().get_basename()
		var fresh := ResourceLoader.exists(made) and (OS.has_feature("template") or FileAccess.get_modified_time(made) >= FileAccess.get_modified_time(path))
		_ready_made[path] = load(made) as PackedScene if fresh else join(path)
	return _ready_made[path].instantiate() as Node3D


static func join(path: String) -> PackedScene:
	var id := path.get_file().get_basename()
	var root := (load(path) as PackedScene).instantiate() as Node3D
	root.scene_file_path = ""
	for mi in pieces(root):
		if mi.mesh is ArrayMesh:
			dress(mi, id, CarVisual.own_tints(id))
	for n in root.find_children("*", "", true, false):
		n.owner = root
	var s := PackedScene.new()
	s.pack(root)
	root.free()
	return s


## What there is to see of a model. The rest of it only throws a shadow.
static func pieces(root: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for n in root.find_children("*", "MeshInstance3D", true, false):
		if (n as MeshInstance3D).cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			out.append(n)
	return out


## The name of what a surface is made of: "chrome", "paint", or "parts" for the packed ones.
static func stuff(mesh: Mesh, i: int) -> String:
	var m := mesh.surface_get_material(i)
	return m.resource_name.get_slice(".", 0).to_lower() if m else "metal"


## tints: other colours than the usual ones, by name. who: for whom, so that the result can be kept.
static func pack(mesh: Mesh, who := "", tints: Dictionary[String, Color] = {}) -> ArrayMesh:
	var key := mesh.resource_path + who
	if mesh.resource_path != "" and _packed.has(key):
		return _packed[key]
	var names: Array[String] = []
	var got: Dictionary[String, Group] = {}
	for i in mesh.get_surface_count():
		if mesh.surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var s := stuff(mesh, i)
		var g := s if s in KEEP else "parts"
		var a := mesh.surface_get_arrays(i)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n := v.size()
		if not got.has(g):
			names.append(g)
			got[g] = Group.new()
		var o := got[g]
		var from := o.v.size()
		o.v.append_array(v)
		o.nor.append_array(a[Mesh.ARRAY_NORMAL])
		var col := PackedColorArray()
		if a[Mesh.ARRAY_COLOR] != null:
			col = a[Mesh.ARRAY_COLOR]
		else:
			col.resize(n)
			col.fill(Color(1.0, 0.0, 0.5))
		o.col.append_array(col)
		var p: Array = CarVisual.PARTS.get(s, CarVisual.PARTS["plastic"])
		var c := (tints[s] if tints.has(s) else Color(str(p[0]))).srgb_to_linear()
		if g == "parts":
			o.uv.append_array(_all(n, Vector2(c.r, c.g)))
			o.uv2.append_array(_all(n, Vector2(c.b, float(p[1]))))
			o.more.append_array(_all(n, Vector2(float(p[2]), float(p[3]))))
		elif a[Mesh.ARRAY_TEX_UV] != null:
			o.uv.append_array(a[Mesh.ARRAY_TEX_UV])
		o.idx.append_array(_corners(a, from))
	var im := ImporterMesh.new()
	for g in names:
		var o := got[g]
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = o.v
		arr[Mesh.ARRAY_NORMAL] = o.nor
		arr[Mesh.ARRAY_COLOR] = o.col
		arr[Mesh.ARRAY_INDEX] = o.idx
		if o.uv.size() == o.v.size():
			arr[Mesh.ARRAY_TEX_UV] = o.uv
		var flags := 0
		if g == "parts":
			arr[Mesh.ARRAY_TEX_UV2] = o.uv2
			arr[Mesh.ARRAY_CUSTOM0] = o.more.to_byte_array().to_float32_array()
			flags = Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		var label := StandardMaterial3D.new()
		label.resource_name = g
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, label, g, flags)
	im.generate_lods(60.0, 25.0, [])
	var out := im.get_mesh()
	if mesh.resource_path != "":
		_packed[key] = out
	return out


## Everything in one surface, positions only.
static func dark(mesh: Mesh) -> ArrayMesh:
	var key := mesh.resource_path
	if key != "" and _dark.has(key):
		return _dark[key]
	var v := PackedVector3Array()
	var nor := PackedVector3Array()
	var idx := PackedInt32Array()
	for i in mesh.get_surface_count():
		if mesh.surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var a := mesh.surface_get_arrays(i)
		var from := v.size()
		v.append_array(a[Mesh.ARRAY_VERTEX])
		nor.append_array(a[Mesh.ARRAY_NORMAL])
		idx.append_array(_corners(a, from))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nor
	arr[Mesh.ARRAY_INDEX] = idx
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr)
	im.generate_lods(60.0, 25.0, [])
	var out := im.get_mesh()
	if key != "":
		_dark[key] = out
	return out


static func _all(n: int, v: Vector2) -> PackedVector2Array:
	var o := PackedVector2Array()
	o.resize(n)
	o.fill(v)
	return o


static func _corners(a: Array, from: int) -> PackedInt32Array:
	var ids := PackedInt32Array()
	if a[Mesh.ARRAY_INDEX] == null:
		ids = PackedInt32Array(range((a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()))
	else:
		ids = a[Mesh.ARRAY_INDEX]
	if from > 0:
		for k in ids.size():
			ids[k] += from
	return ids


## Swaps a mesh for the packed one and hangs its shadow underneath. Whoever opens the model sets the materials.
static func dress(mi: MeshInstance3D, who := "", tints: Dictionary[String, Color] = {}) -> void:
	var before := mi.mesh
	mi.mesh = pack(before, who, tints)
	if mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or mi.mesh.get_surface_count() < 2:
		return
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sh := MeshInstance3D.new()
	sh.name = "Shadow"
	sh.mesh = dark(before)
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	mi.add_child(sh)
