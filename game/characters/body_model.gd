class_name BodyModel
extends Node3D
## Somebody with a skeleton: the mesh comes from a GLB, what it is made of from the JSON next to it. Moves only when told
## to, so that whoever owns it can bend a bone after the animation has had its say.

var id := ""
var skel: Skeleton3D
var anim: AnimationPlayer
var info: Dictionary = {}
var meshes: Dictionary[String, MeshInstance3D] = {}
var clip := ""
var _bones: Dictionary[String, int] = {}

static var _mats: Dictionary[String, Material] = {}


static func exists(dir: String, id_: String) -> bool:
	return ResourceLoader.exists(dir + id_ + ".glb") and FileAccess.file_exists(dir + id_ + ".json")


static func make(dir: String, id_: String) -> BodyModel:
	if not exists(dir, id_):
		return null
	var m := BodyModel.new()
	m.id = id_
	m.name = id_.to_pascal_case()
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(dir + id_ + ".json"))
	m.info = v if v is Dictionary else {}
	var root := (load(dir + id_ + ".glb") as PackedScene).instantiate() as Node3D
	m.add_child(root)
	for n in root.find_children("*", "Skeleton3D", true, false):
		m.skel = n
	for n in root.find_children("*", "AnimationPlayer", true, false):
		m.anim = n
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		m.meshes[str(mi.name)] = mi
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			var k := src.resource_name.get_slice(".", 0) if src else ""
			var mat := _material(dir, id_, k, m.info)
			if mat:
				mi.set_surface_override_material(i, mat)
	for n in root.find_children("*", "Node3D", true, false):
		(n as Node3D).physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	Vfx.keep_marks_off(root)
	if m.anim:
		m.anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		for c in m.anim.get_animation_list():
			var d := m.clip_info(c)
			m.anim.get_animation(c).loop_mode = Animation.LOOP_LINEAR if bool(d.get("loop", false)) else Animation.LOOP_NONE
	return m


static func _material(dir: String, id_: String, k: String, info_: Dictionary) -> Material:
	var key := id_ + "/" + k
	if _mats.has(key):
		return _mats[key]
	var all: Dictionary = info_.get("materials", {})
	if not all.has(k):
		return null
	var d: Dictionary = all[k]
	var m := ORMMaterial3D.new()
	m.albedo_texture = _tex(dir, d.get("diff"))
	var nor := _tex(dir, d.get("nor"))
	if nor:
		m.normal_enabled = true
		m.normal_texture = nor
	m.orm_texture = _tex(dir, d.get("arm"))
	var glow := _tex(dir, d.get("emit"))
	if glow:
		m.emission_enabled = true
		m.emission_texture = glow
		m.emission = Color.WHITE
		m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	if str(d.get("alpha", "opaque")) == "cutout":
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.4
		m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	if bool(d.get("double_sided", false)):
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	match str(d.get("kind", "")):
		"hair":
			# White hair is not a lamp.
			m.albedo_color = Color.WHITE * float({"father_mike": 0.78, "pat": 0.86}.get(id_, 1.0))
			m.albedo_color.a = 1.0
		"skin":
			# Light that comes back out of the skin, redder than it went in. The engine's own way of doing this looks the same
			# from here, but makes it load a second set of shaders for everything there is: four seconds at every start.
			m.backlight_enabled = true
			m.backlight = Color(0.2, 0.05, 0.03)
		"plastic":
			m.clearcoat_enabled = true
			m.clearcoat = 0.25
			m.clearcoat_roughness = 0.35
	_mats[key] = m
	return m


static func _tex(dir: String, file: Variant) -> Texture2D:
	if file == null or str(file) == "":
		return null
	var p := dir + str(file).get_file()
	return load(p) if ResourceLoader.exists(p) else null


# --- Bones --------------------------------------------------------------------------------------------------------------------

func bone(n: String) -> int:
	if not _bones.has(n):
		_bones[n] = skel.find_bone(n)
	return _bones[n]


## Where a bone is in the world, scale and all.
func at(b: int) -> Transform3D:
	return skel.global_transform * skel.get_bone_global_pose(b) if b >= 0 else skel.global_transform


func spot(n: String) -> Vector3:
	return at(bone(n)).origin


## Turns a bone by a rotation given in world space, on top of what the animation did.
func bend(b: int, q: Quaternion) -> void:
	if b < 0:
		return
	var world := skel.global_basis.orthonormalized()
	var here := skel.get_bone_global_pose(b).basis.orthonormalized()
	var turned := world.inverse() * Basis(q) * world * here
	var up := skel.get_bone_parent(b)
	var parent := skel.get_bone_global_pose(up).basis.orthonormalized() if up >= 0 else Basis.IDENTITY
	skel.set_bone_pose_rotation(b, (parent.inverse() * turned).get_rotation_quaternion())


## Where a bone is, as the skeleton sees it.
func pose_of(n: String) -> Transform3D:
	return skel.get_bone_global_pose(bone(n))


## Puts a bone somewhere, whatever it hangs on.
func put(n: String, where: Transform3D) -> void:
	var b := bone(n)
	var up := skel.get_bone_parent(b)
	skel.set_bone_pose(b, skel.get_bone_global_pose(up).affine_inverse() * where if up >= 0 else where)


# --- Clips --------------------------------------------------------------------------------------------------------------------

func has(c: String) -> bool:
	return anim != null and anim.has_animation(c)


func clip_info(c: String) -> Dictionary:
	var all: Dictionary = info.get("clips", {})
	return all.get(c, {})


## When the nth thing happens in a clip.
func when(c: String, n: int, or_else: float) -> float:
	var all: Array = clip_info(c).get("events", [])
	return float((all[n] as Dictionary).get("time", or_else)) if n < all.size() else or_else


## A place with a name, as seen from the bone it sits on.
func mark(n: String) -> Vector3:
	var all: Dictionary = info.get("points", {})
	if not all.has(n):
		return Vector3.ZERO
	var d: Dictionary = all[n]
	var p: Array = d["at_rest"]
	var b := bone(str(d["bone"]))
	var here := (get_child(0) as Node3D).transform
	var up := skel.get_parent()
	var to := skel.transform
	while up is Node3D and up != get_child(0) and up != self:
		to = (up as Node3D).transform * to
		up = up.get_parent()
	if skel != get_child(0):
		to = here * to
	return (to * skel.get_bone_global_rest(b)).affine_inverse() * Vector3(float(p[0]), float(p[1]), float(p[2]))


func secs(c: String) -> float:
	return anim.get_animation(c).length if has(c) else 1.0


func play(c: String, blend := 0.2, speed := 1.0, from := 0.0) -> void:
	if not has(c):
		return
	clip = c
	anim.play(c, blend, speed)
	anim.seek(minf(from, anim.get_animation(c).length), false)


## Straight into a pose, nothing in between.
func pose(c: String, t := 0.0) -> void:
	if not has(c):
		return
	clip = c
	anim.play(c, 0.0, 1.0)
	anim.seek(t, true)


func speed(v: float) -> void:
	if anim:
		anim.speed_scale = v


func advance(dt: float) -> void:
	if anim:
		anim.advance(dt)


# --- Measuring ----------------------------------------------------------------------------------------------------------------

## The capsule that fits what hangs on one bone: [end, end, radius], in the bone's own space.
func fit(mi: MeshInstance3D, b: int) -> Array:
	var box := AABB()
	var first := true
	var skin := mi.skin
	for s in mi.mesh.get_surface_count():
		var arr := mi.mesh.surface_get_arrays(s)
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var bi: PackedInt32Array = arr[Mesh.ARRAY_BONES]
		var bw: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
		if bi.is_empty():
			continue
		var per := bi.size() / v.size()
		for i in v.size():
			var bestw := 0.0
			var bestb := -1
			for k in per:
				if bw[i * per + k] > bestw:
					bestw = bw[i * per + k]
					bestb = bi[i * per + k]
			if bestb < 0 or bind_bone(skin, bestb) != b:
				continue
			var p := skin.get_bind_pose(bestb) * v[i]
			if first:
				box = AABB(p, Vector3.ZERO)
				first = false
			else:
				box = box.expand(p)
	if first:
		return []
	var h := box.size * 0.5
	var ax := box.get_longest_axis_index()
	var o1 := h[(ax + 1) % 3]
	var o2 := h[(ax + 2) % 3]
	var r := lerpf(minf(o1, o2), maxf(o1, o2), 0.6)
	var along := Vector3.ZERO
	along[ax] = maxf(h[ax] - r, 0.0)
	return [box.get_center() - along, box.get_center() + along, r]


## The bone one mesh hangs on, for meshes that follow a single one.
func owner_of(mi: MeshInstance3D) -> int:
	var arr := mi.mesh.surface_get_arrays(0)
	var bi: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var bw: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var sum: Dictionary[int, float] = {}
	for i in range(0, mini(bi.size(), 4000)):
		sum[bi[i]] = float(sum.get(bi[i], 0.0)) + bw[i]
	var best := -1
	var most := 0.0
	for k: int in sum:
		if sum[k] > most:
			most = sum[k]
			best = k
	return bind_bone(mi.skin, best) if best >= 0 else -1


func bind_bone(skin: Skin, bind: int) -> int:
	var n := skin.get_bind_name(bind)
	return skel.find_bone(n) if n != &"" else skin.get_bind_bone(bind)


## Where the vertices of a mesh on a single bone are right now.
func loose_at(mi: MeshInstance3D, b: int) -> Transform3D:
	for i in mi.skin.get_bind_count():
		if bind_bone(mi.skin, i) == b:
			return at(b) * mi.skin.get_bind_pose(i)
	return at(b)
