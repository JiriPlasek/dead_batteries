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
var limbs: Dictionary = {}                             ## The middle of what hangs on each bone, at rest, and the bone's number.
var pace_walk := 1.5                                   ## At this speed no foot slides when it walks...
var pace_run := 5.0                                    ## ...and at this one when it runs.
var near := MultiMeshInstance3D.new()
var far := MultiMeshInstance3D.new()
var shade := MultiMeshInstance3D.new()                 ## The shadows of those who are near, from the light version: the sun draws every one of them four times.
var buf_n := PackedFloat32Array()
var buf_f := PackedFloat32Array()
var n := 0
var nf := 0
var height := 1.8
var _lying := Quaternion(0.0, 0.0, 0.0, 2.0)            ## Not worked out yet.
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
	limbs = info.get("limbs", {})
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
	line.set_shader_parameter("thin", _thin())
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
		pace_walk = maxf(_pace(clips, "walk", pace_walk), 0.2)
		pace_run = maxf(_pace(clips, "run", pace_run), pace_walk)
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


static func _pace(clips: Dictionary, clip: String, otherwise: float) -> float:
	return float((clips.get(clip, {}) as Dictionary).get("speed_mps", otherwise))


## Does somebody of size 1 run at this speed, or does he only walk? Whichever of the two is closer to how it was made. Who is
## at it already goes on with it for a little longer, or he would hop from one to the other.
func hurries(speed: float, already: bool) -> bool:
	return runs and speed > sqrt(pace_walk * pace_run) * (0.86 if already else 1.14)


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


## Where a limb is at a frame, in the model's own space: the middle of what can be seen of it.
func limb(which: String, frame: float) -> Vector3:
	var a: Array = limbs.get(which, [])
	if a.is_empty():
		return Vector3(0.0, height * 0.5, 0.0)
	return spot(which, Vector3(a[0], a[1], a[2]), frame)


## The same for any place on that limb. `p` is where it is while the model stands the way it was made.
func spot(which: String, p: Vector3, frame: float) -> Vector3:
	var a: Array = limbs.get(which, [])
	if a.is_empty():
		return p
	var y := clampi(int(frame), 0, img.get_height() - 1)
	return _bone(int(a[3]), y, p).lerp(_bone(int(a[3]), mini(y + 1, img.get_height() - 1), p), fposmod(frame, 1.0))


## Which bones are legs and feelers, for those who have more than four of them.
func _thin() -> int:
	var bits := 0
	if limbs.has("LeftMidUpper"):
		for k: String in limbs:
			for w: String in ["Arm", "Hand", "Leg", "Foot", "Mid", "Rear", "Feeler"]:
				if k.contains(w):
					bits |= 1 << int((limbs[k] as Array)[3])
	return bits


func _bone(b: int, y: int, p: Vector3) -> Vector3:
	var o := Vector3.ZERO
	for r in 3:
		var c := img.get_pixel(b * 3 + r, y)
		o[r] = c.r * p.x + c.g * p.y + c.b * p.z + c.a
	return o


## How the body has turned by the time it lies there dead, compared with when it stood: on its back, on its side, legs up.
func lying() -> Quaternion:
	if _lying.w > 1.5:
		var b := int((pivots.get(CrowdBaker.PARTS[0], [0, 1, 0, 0]) as Array)[3])
		var d := anim(&"death_back")
		_lying = (_turn(b, int(d.x + d.y)) * _turn(b, int(anim(&"idle").x)).inverse()).get_rotation_quaternion()
	return _lying


func _turn(b: int, y: int) -> Basis:
	var r: Array[Color] = []
	for k in 3:
		r.append(img.get_pixel(b * 3 + k, y))
	return Basis(Vector3(r[0].r, r[1].r, r[2].r), Vector3(r[0].g, r[1].g, r[2].g), Vector3(r[0].b, r[1].b, r[2].b)).orthonormalized()


func anim(n: StringName, fallback: StringName = &"walk") -> Vector3:
	return anims.get(n, anims.get(fallback, Vector3(0, 1, 1)))
