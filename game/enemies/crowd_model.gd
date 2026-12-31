class_name CrowdModel
extends RefCounted
## One look of a crowd enemy: baked mesh, bone picture, and the buffers that draw all of them at once.

const FLOATS := 20

var id := ""
var mesh: ArrayMesh
var far_mesh: ArrayMesh
var mat: ShaderMaterial
var outline: ShaderMaterial
var anims: Dictionary[StringName, Vector3] = {}        ## first row, last frame, seconds
var events: Dictionary[StringName, float] = {}         ## When a blow lands, a stick leaves the hand.
var swings: Array[StringName] = []                     ## Its blows. Not the same one every time.
var runs := false                                      ## Has a way of running, not only of walking.
var muzzle := Vector3.ZERO                             ## Where what it shoots or spits comes out.
var pivots: Dictionary = {}
var near := MultiMeshInstance3D.new()
var far := MultiMeshInstance3D.new()
var shade := MultiMeshInstance3D.new()                 ## The shadows of those who are near, from the light version: the sun draws every one of them four times.
var buf_n := PackedFloat32Array()
var buf_f := PackedFloat32Array()
var n := 0
var nf := 0
var height := 1.8
var img: Image                     ## Bones of every frame, for knowing where a part is when it comes off.

static var _cache: Dictionary[String, CrowdModel] = {}


static func exists(id_: String) -> bool:
	return ResourceLoader.exists(CrowdBaker.OUT + id_ + ".mesh.res")


static func fetch(id_: String) -> CrowdModel:
	if _cache.has(id_):
		return _cache[id_]
	var m := CrowdModel.new()
	m.id = id_
	if not exists(id_):
		_cache[id_] = null
		return null
	m._load()
	_cache[id_] = m
	return m


static func show_lines(yes: bool) -> void:
	for m: CrowdModel in _cache.values():
		if m:
			m.mat.next_pass = m.outline if yes else null


func _load() -> void:
	mesh = load(CrowdBaker.OUT + id + ".mesh.res")
	far_mesh = load(CrowdBaker.OUT + id + ".far.res") if ResourceLoader.exists(CrowdBaker.OUT + id + ".far.res") else mesh
	img = load(CrowdBaker.OUT + id + ".anim.res")
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CrowdBaker.OUT + id + ".json"))
	for k: String in info["anims"]:
		var a: Dictionary = info["anims"][k]
		anims[StringName(k)] = Vector3(a["at"], int(a["n"]) - 1, a["len"])
	runs = anims.has(&"run")
	for k: StringName in [&"attack", &"attack2", &"bash"]:
		if anims.has(k):
			swings.append(k)
	pivots = info.get("pivots", {})
	mat = ShaderMaterial.new()
	mat.shader = preload("res://enemies/crowd.gdshader")
	mat.set_shader_parameter("bones", ImageTexture.create_from_image(img))
	mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	var pv: Array[Vector4] = []
	for p in CrowdBaker.PARTS:
		var a: Array = pivots.get(p, [0, 1, 0, 0])
		pv.append(Vector4(a[0], a[1], a[2], a[3] if a.size() > 3 else 0))
	mat.set_shader_parameter("pivots", pv)
	var line := ShaderMaterial.new()
	line.shader = preload("res://enemies/crowd_line.gdshader")
	line.set_shader_parameter("bones", mat.get_shader_parameter("bones"))
	line.set_shader_parameter("pivots", pv)
	outline = line
	mat.next_pass = line if Outline.on() else null
	var dir := "res://assets/characters/crowd/"
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(dir + id + ".json"))
	if j is Dictionary:
		height = float((j as Dictionary).get("height_m", 1.8))
		var out: Dictionary = (j as Dictionary).get("muzzle", {})
		for k: String in ["throw", "shoot"]:
			if out.has(k):
				muzzle = Vector3(out[k][0], out[k][1], out[k][2])
		var clips: Dictionary = (j as Dictionary).get("clips", {})
		for k: String in clips:
			if (clips[k] as Dictionary).get("event_s") != null:
				events[StringName(k)] = float(clips[k]["event_s"])
		var ms: Dictionary = (j as Dictionary).get("materials", {})
		if not ms.is_empty():
			var d: Dictionary = ms.values()[0]
			for k: String in ["diff", "nor", "arm"]:
				var f := dir + str(d.get(k, ""))
				if ResourceLoader.exists(f):
					mat.set_shader_parameter("t_" + k, load(f))
	for e: Array in [[near, mesh, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF], [far, far_mesh, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF],
			[shade, far_mesh, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY]]:
		var mi: MultiMeshInstance3D = e[0]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = e[1]
		mi.multimesh = mm
		mi.material_override = mat
		mi.custom_aabb = AABB(Vector3(-300, -60, -300), Vector3(600, 260, 600))
		mi.cast_shadow = e[2]
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		mi.layers = 2                         # Marks on the ground do not paint them.


func begin() -> void:
	n = 0
	nf = 0


func add(xf: Transform3D, col: Color, cust: Color, distant: bool) -> void:
	var i := (nf if distant else n) * FLOATS
	var b := buf_f if distant else buf_n
	if i + FLOATS > b.size():
		b.resize(maxi(b.size() * 2, FLOATS * 16))
	var x := xf.basis.x
	var y := xf.basis.y
	var z := xf.basis.z
	var o := xf.origin
	b[i] = x.x
	b[i + 1] = y.x
	b[i + 2] = z.x
	b[i + 3] = o.x
	b[i + 4] = x.y
	b[i + 5] = y.y
	b[i + 6] = z.y
	b[i + 7] = o.y
	b[i + 8] = x.z
	b[i + 9] = y.z
	b[i + 10] = z.z
	b[i + 11] = o.z
	b[i + 12] = col.r
	b[i + 13] = col.g
	b[i + 14] = col.b
	b[i + 15] = col.a
	b[i + 16] = cust.r
	b[i + 17] = cust.g
	b[i + 18] = cust.b
	b[i + 19] = cust.a
	if distant:
		buf_f = b
		nf += 1
	else:
		buf_n = b
		n += 1


func finish() -> void:
	_push(near.multimesh, buf_n, n)
	_push(shade.multimesh, buf_n, n)
	_push(far.multimesh, buf_f, nf)
	near.visible = n > 0
	shade.visible = n > 0
	far.visible = nf > 0


func _push(mm: MultiMesh, b: PackedFloat32Array, count: int) -> void:
	if count == 0:
		return
	var cap := b.size() / FLOATS
	if mm.instance_count != cap:
		mm.instance_count = cap
	mm.buffer = b
	mm.visible_instance_count = count


## Where a body part's joint is, in the model's own space, at a frame.
func joint(part: int, frame: float) -> Vector3:
	var a: Array = pivots.get(CrowdBaker.PARTS[part], [0, 1, 0, 0])
	var b := int(a[3]) * 3
	var y := clampi(int(frame), 0, img.get_height() - 1)
	var p := Vector3(a[0], a[1], a[2])
	var o := Vector3.ZERO
	for r in 3:
		var c := img.get_pixel(b + r, y)
		o[r] = c.r * p.x + c.g * p.y + c.b * p.z + c.a
	return o


func anim(n: StringName, fallback: StringName = &"walk") -> Vector3:
	return anims.get(n, anims.get(fallback, Vector3(0, 1, 1)))
