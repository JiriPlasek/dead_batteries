class_name CrowdBaker
## Turns an animated character into something a MultiMesh can draw: the mesh with bone numbers in CUSTOM0 and weights in
## CUSTOM1, plus a picture holding every bone of every frame. Run by tools/dev/bake.gd; the game only loads the result.

const OUT := "res://assets/characters/baked/"
const FPS := 30.0
## So many triangles are left of somebody far away. Thin legs, feelers and wings are the first to go: these need more.
const FAR := 900
const FAR_MORE: Dictionary[String, int] = {"fly": 1300, "rat": 1300, "roach": 1300}
## Body parts that can come off, in the order of their bits.
const PARTS: Array[String] = ["torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"]


static func part_of(bone: String) -> int:
	var b := bone.to_lower()
	if b.contains("head") or b.contains("neck") or b.contains("jaw") or b.contains("hat") or b.contains("eye"):
		return 1
	if b.contains("weapon"):
		return 3                           # What somebody holds goes wherever the arm goes.
	if b.contains("shield"):
		return 2
	var left := b.begins_with("left") or b.ends_with("_l") or b.ends_with(".l") or b.contains("_l_")
	var right := b.begins_with("right") or b.ends_with("_r") or b.ends_with(".r") or b.contains("_r_")
	if b.contains("upperarm") or b.contains("lowerarm") or b.contains("hand") or b.contains("finger") or b.contains("thumb") or b.contains("forearm") or b.contains("arm"):
		return 2 if left else (3 if right else 0)
	if b.contains("leg") or b.contains("foot") or b.contains("toe") or b.contains("thigh") or b.contains("calf"):
		return 4 if left else (5 if right else 0)
	return 0


static func bake(id: String, glb: String) -> Dictionary:
	var root := (load(glb) as PackedScene).instantiate() as Node3D
	var sk: Skeleton3D = root.find_children("*", "Skeleton3D", true, false)[0]
	var ap: AnimationPlayer = root.find_children("*", "AnimationPlayer", true, false)[0]
	Engine.get_main_loop().root.add_child(root)
	var mi: MeshInstance3D = null
	for n in sk.find_children("*", "MeshInstance3D", true, false):
		if mi == null or (n as MeshInstance3D).mesh.get_faces().size() > mi.mesh.get_faces().size():
			mi = n
	var skin := mi.skin
	var binds := skin.get_bind_count()
	var bone_of := PackedInt32Array()
	for i in binds:
		var b := skin.get_bind_bone(i)
		bone_of.append(b if b >= 0 else sk.find_bone(skin.get_bind_name(i)))
	var part := PackedInt32Array()
	for i in binds:
		part.append(part_of(sk.get_bone_name(bone_of[i])))

	# Mesh
	var src := mi.mesh as ArrayMesh
	var out := ArrayMesh.new()
	var xf := sk.global_transform.affine_inverse() * mi.global_transform
	var mats: Array[String] = []
	var tris := 0
	var middles: Array[Vector4] = []       # What hangs on each bone: the sum of its corners, and how many there are.
	middles.resize(binds)
	for s in src.get_surface_count():
		var a := src.surface_get_arrays(s)
		var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		var vc: int = (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var per := bones.size() / vc
		var c0 := PackedByteArray()
		var c1 := PackedByteArray()
		var col := PackedColorArray()
		c0.resize(vc * 4)
		c1.resize(vc * 4)
		col.resize(vc)
		for v in vc:
			var pick: Array[Vector2] = []
			for k in per:
				pick.append(Vector2(weights[v * per + k], bones[v * per + k]))
			pick.sort_custom(func(p: Vector2, q: Vector2) -> bool: return p.x > q.x)
			var sum := 0.0
			for k in 4:
				sum += pick[k].x if k < pick.size() else 0.0
			var left := 255
			for k in 4:
				var w := pick[k] if k < pick.size() else Vector2.ZERO
				var q := roundi(w.x / maxf(sum, 0.0001) * 255.0) if k < 3 else left
				q = clampi(q, 0, left)
				left -= q
				c0[v * 4 + k] = int(w.y)
				c1[v * 4 + k] = q
			var main := int(pick[0].y)
			var at: Vector3 = (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)[v]
			middles[main] += Vector4(at.x, at.y, at.z, 1.0)
			# Which part this corner belongs to, for taking it off.
			col[v] = Color((part[int(pick[0].y)] + 0.5) / 8.0, 1.0, 1.0, 1.0)
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		b[Mesh.ARRAY_VERTEX] = a[Mesh.ARRAY_VERTEX]
		b[Mesh.ARRAY_NORMAL] = a[Mesh.ARRAY_NORMAL]
		b[Mesh.ARRAY_TANGENT] = a[Mesh.ARRAY_TANGENT]
		b[Mesh.ARRAY_TEX_UV] = a[Mesh.ARRAY_TEX_UV]
		b[Mesh.ARRAY_INDEX] = a[Mesh.ARRAY_INDEX]
		b[Mesh.ARRAY_COLOR] = col
		b[Mesh.ARRAY_CUSTOM0] = c0
		b[Mesh.ARRAY_CUSTOM1] = c1
		var fmt := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b, [], {}, fmt)
		mats.append(src.surface_get_material(s).resource_name if src.surface_get_material(s) else "body")
		tris += (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3

	# Animation
	var info := {"anims": {}, "bones": binds, "mats": mats, "tris": tris}
	var rows: Array[PackedByteArray] = []
	var bounds := AABB()
	var names := ap.get_animation_list()
	names.sort()
	for n in names:
		if n == "RESET":
			continue
		var len_ := ap.get_animation(n).length
		var frames := maxi(2, roundi(len_ * FPS) + 1)
		info["anims"][n] = {"at": rows.size(), "n": frames, "len": len_}
		sk.reset_bone_poses()              # A bone that rests for a whole clip has no track in it: it would keep the pose of the clip before.
		ap.play(n)
		for f in frames:
			ap.seek(len_ * f / (frames - 1), true)
			sk.force_update_all_bone_transforms()
			var row := PackedByteArray()
			row.resize(binds * 3 * 8)
			for i in binds:
				var m := sk.get_bone_global_pose(bone_of[i]) * skin.get_bind_pose(i) * xf
				bounds = bounds.expand(m.origin) if bounds.size != Vector3.ZERO else AABB(m.origin, Vector3.ONE * 0.01)
				for r in 3:
					var o := (i * 3 + r) * 8
					row.encode_half(o, m.basis[0][r])
					row.encode_half(o + 2, m.basis[1][r])
					row.encode_half(o + 4, m.basis[2][r])
					row.encode_half(o + 6, m.origin[r])
			rows.append(row)
	var data := PackedByteArray()
	for r in rows:
		data.append_array(r)
	info["rows"] = rows.size()
	out.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 5, 6))
	# Where gibs of each part turn around.
	var piv := {}
	for i in binds:
		var p: String = PARTS[part[i]]
		if not piv.has(p):
			var o := sk.get_bone_global_rest(bone_of[i]).origin
			piv[p] = [o.x, o.y, o.z, i]
	info["pivots"] = piv
	# Where the middle of each bone's flesh is at rest, for whoever wants to know where a head, a trap or a claw is right now.
	var limbs := {}
	for i in binds:
		if middles[i].w > 0.0:
			var q := middles[i] / middles[i].w
			limbs[sk.get_bone_name(bone_of[i])] = [snappedf(q.x, 0.001), snappedf(q.y, 0.001), snappedf(q.z, 0.001), i]
	info["limbs"] = limbs
	DirAccess.make_dir_recursive_absolute(OUT)
	ResourceSaver.save(out, OUT + id + ".mesh.res", ResourceSaver.FLAG_COMPRESS)
	ResourceSaver.save(_lighter(out, FAR_MORE.get(id, FAR)), OUT + id + ".far.res", ResourceSaver.FLAG_COMPRESS)
	var img := Image.create_from_data(binds * 3, rows.size(), false, Image.FORMAT_RGBAH, data)
	ResourceSaver.save(img, OUT + id + ".anim.res", ResourceSaver.FLAG_COMPRESS)
	var f := FileAccess.open(OUT + id + ".json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, " "))
	f.close()
	root.queue_free()
	return info


## The same corners with fewer triangles, for the ones far away.
static func _lighter(m: ArrayMesh, budget: int) -> ArrayMesh:
	var out := ArrayMesh.new()
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s)
		var im := ImporterMesh.new()
		var plain := []
		plain.resize(Mesh.ARRAY_MAX)
		for k: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_INDEX]:
			plain[k] = a[k]
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, plain)
		im.generate_lods(25.0, 60.0, [])
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for l in im.get_surface_lod_count(0):
			var li := im.get_surface_lod_indices(0, l)
			idx = li
			if li.size() / 3 <= budget:
				break
		a[Mesh.ARRAY_INDEX] = idx
		var fmt := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, fmt)
	out.custom_aabb = m.custom_aabb
	print("  far version: %d tris" % (out.surface_get_array_index_len(0) / 3))
	return out
