extends Node
## Takes the shop's pictures: every gun from the game's own model, every item from its scan in .cache/dl/ph_items.
##   tools/dev/run.sh -r 640x640 tools/dev/icons.gd [--only=id,id] [--out=C:/...]
## tools/pictures.py then trims, shades and shrinks them into game/assets/icons/.

## yaw, pitch, roll of the object in degrees, zoom.
const VIEW: Dictionary[String, Vector4] = {
	"tape": Vector4(30, 38, 0, 1.0), "smokes": Vector4(200, 20, 8, 1.0), "tetanus": Vector4(90, 30, 35, 1.0), "sofa_change": Vector4(35, 40, 0, 1.0),
	"marked_cards": Vector4(35, 38, 0, 1.0), "bull_bar": Vector4(70, 60, 40, 1.0), "fridge_magnet": Vector4(35, 10, -25, 1.0), "tape_measure": Vector4(30, 30, 0, 1.0),
	"bat": Vector4(20, 20, 50, 1.0), "prybar": Vector4(20, 70, 40, 1.0), "plunger": Vector4(20, 10, 30, 1.0), "steel_toes": Vector4(70, 20, 40, 1.0),
	"katana": Vector4(90, 20, 25, 1.0), "manhole": Vector4(-8, 58, 0, 1.0), "knife_drawer": Vector4(80, 60, 40, 1.0), "saucer_tap": Vector4(120, 20, 20, 1.0),
	"earls_boot": Vector4(118, 14, 0, 1.0), "earls_hat": Vector4(148, 16, -8, 1.0), "earls_smoke": Vector4(60, 24, 28, 1.0),
	"tea": Vector4(-24, 24, 0, 1.0),
}

## Sets come laid out in a row. What is wanted of them, and where it stands: [piece, where, turned by].
const LAID: Dictionary[String, Array] = {
	"tea": [["tea_set_01_teapot_01", Vector3.ZERO, 90.0], ["tea_set_01_teapot_01_lid", Vector3(0, 0.0015, 0), 90.0],
		["tea_set_01_saucer_circular_03", Vector3(0.075, 0, 0.145), 0.0], ["tea_set_01_cup_small_01", Vector3(0.075, 0.008, 0.145), 150.0]],
}

## Trophies are cut off the man himself: whole pieces, and what hangs on these bones of the rest of him. His cigarette is
## too small in the game for a close look: tools/blender/earls_smoke.py makes that picture.
const OFF_EARL: Dictionary[String, Array] = {
	"earls_hat": [["plate_hat"], []], "earls_boot": [["plate_shin_r"], ["foot_r"]]}

var vp := SubViewport.new()
var stage := Node3D.new()
var cam := Camera3D.new()
var out := ""


func _ready() -> void:
	out = App.opt("out", ProjectSettings.globalize_path("res://").path_join("../.cache/icons_raw"))
	DirAccess.make_dir_recursive_absolute(out)
	vp.size = Vector2i(640, 640)
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_8X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var pano := PanoramaSkyMaterial.new()
	pano.panorama = ImageTexture.create_from_image(_studio())
	sky.sky_material = pano
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.5
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.ssao_enabled = true
	env.ssao_radius = 0.25
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	for l: Array in [[Vector3(-38, 40, 0), 3.4, Color(1.0, 0.93, 0.82), true], [Vector3(-12, -130, 0), 2.2, Color(0.75, 0.85, 1.0), false], [Vector3(-60, 170, 0), 1.0, Color(1.0, 0.8, 0.6), false]]:
		var d := DirectionalLight3D.new()
		d.rotation_degrees = l[0]
		d.light_energy = l[1]
		d.light_color = l[2]
		d.shadow_enabled = l[3]
		d.directional_shadow_max_distance = 30.0
		vp.add_child(d)
	vp.add_child(stage)
	cam.fov = 24.0
	vp.add_child(cam)
	cam.current = true
	var only := App.opt("only").split(",", false)
	var n := 0
	for id: String in Content.guns:
		if (only.is_empty() or id in only) and GunModel.exists(id):
			await _take(id, GunModel.make(id, 1), Vector4(-52, 18, 0, 1.0))
			n += 1
	if (only.is_empty() or "crate" in only) and ResourceLoader.exists("res://assets/pickups/crate.glb"):
		var box := (load("res://assets/pickups/crate.glb") as PackedScene).instantiate() as Node3D
		Bench._dress(box)
		await _take("crate", box, Vector4(-28, 24, 0, 1.0))
		n += 1
	for id: String in Content.items:
		if not only.is_empty() and id not in only:
			continue
		var node := _off_earl(id) if OFF_EARL.has(id) else _scan(Content.items[id].model)
		if node == null:
			print("NO MODEL ", id)
			continue
		if LAID.has(id):
			_lay(node, LAID[id])
		await _take(id, node, VIEW.get(id, Vector4(-35, 22, 0, 1.0)))
		n += 1
	print("ICONS ", n)
	get_tree().quit()


func _lay(set_: Node3D, want: Array) -> void:
	for n in set_.find_children("*", "MeshInstance3D", true, false):
		var used := false
		for w: Array in want:
			if str(n.name) == w[0]:
				used = true
				(n as Node3D).position = w[1]
				(n as Node3D).rotation_degrees.y = w[2]
		if not used:
			n.free()


func _scan(model: String) -> Node3D:
	if model in ["battery_aa", "battery_d"]:
		return (load("res://assets/pickups/%s.glb" % model) as PackedScene).instantiate() as Node3D
	var p := ProjectSettings.globalize_path("res://").path_join("../.cache/dl/ph_items/%s/%s.gltf" % [model, model]).simplify_path()
	if not FileAccess.file_exists(p):
		return null
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(p, st) != OK:
		return null
	return doc.generate_scene(st) as Node3D


func _off_earl(id: String) -> Node3D:
	var body := BodyModel.make("res://assets/characters/", "big_earl")
	var root := Node3D.new()
	for n: String in OFF_EARL[id][0]:
		var mi: MeshInstance3D = body.meshes[n]
		_stand_alone(root, mi, mi.mesh)
	for n: String in OFF_EARL[id][1]:
		var mi: MeshInstance3D = body.meshes["shell_body"]
		var b := body.bone(n)
		if b < 0:
			print("no bone ", n)
			continue
		var cut := ArrayMesh.new()
		for s in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(s)
			var bi: PackedInt32Array = arr[Mesh.ARRAY_BONES]
			var bw: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
			var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var per := bi.size() / vs.size()
			var on := PackedByteArray()
			on.resize(vs.size())
			for i in vs.size():
				var most := 0.0
				var who := -1
				for k in per:
					if bw[i * per + k] > most:
						most = bw[i * per + k]
						who = bi[i * per + k]
				on[i] = 1 if who >= 0 and body.bind_bone(mi.skin, who) == b else 0
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
			var keep := PackedInt32Array()
			for t in range(0, idx.size(), 3):
				if on[idx[t]] + on[idx[t + 1]] + on[idx[t + 2]] > 0:
					keep.append_array([idx[t], idx[t + 1], idx[t + 2]])
			if keep.is_empty():
				continue
			# Only the corners that are used: the camera frames all of them.
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for i in keep:
				st.set_normal((arr[Mesh.ARRAY_NORMAL] as PackedVector3Array)[i])
				st.set_uv((arr[Mesh.ARRAY_TEX_UV] as PackedVector2Array)[i])
				st.add_vertex(vs[i])
			st.index()
			st.generate_tangents()
			st.commit(cut)
			cut.surface_set_material(cut.get_surface_count() - 1, mi.get_surface_override_material(s))
		if cut.get_surface_count() > 0:
			var out_ := MeshInstance3D.new()
			out_.mesh = cut
			root.add_child(out_)
	body.queue_free()
	return root


func _stand_alone(root: Node3D, mi: MeshInstance3D, mesh: Mesh) -> void:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	for s in mesh.get_surface_count():
		m.set_surface_override_material(s, mi.get_surface_override_material(s))
	root.add_child(m)


func _studio() -> Image:
	var img := Image.create(512, 256, false, Image.FORMAT_RGBF)
	for y in 256:
		for x in 512:
			var u := x / 512.0
			var v := y / 256.0
			var c := Color(0.16, 0.15, 0.14).lerp(Color(0.05, 0.045, 0.04), v)
			# Soft boxes: a big one overhead, a tall strip on each side.
			for b: Array in [[0.5, 0.10, 0.34, 0.10, 5.0], [0.12, 0.42, 0.05, 0.22, 7.0], [0.78, 0.40, 0.035, 0.20, 6.0], [0.42, 0.52, 0.02, 0.10, 2.5]]:
				var dx := absf(u - float(b[0])) / float(b[2])
				var dy := absf(v - float(b[1])) / float(b[3])
				var k := 1.0 - smoothstep(0.86, 1.08, maxf(dx, dy))
				c += Color(1.0, 0.97, 0.92) * float(b[4]) * k
			img.set_pixel(x, y, c)
	return img


func _take(id: String, node: Node3D, view: Vector4) -> void:
	for c in stage.get_children():
		c.queue_free()
	var pivot := Node3D.new()
	stage.add_child(pivot)
	pivot.add_child(node)
	await get_tree().process_frame
	var box := _box(node, Transform3D.IDENTITY)
	node.position -= box.get_center()
	var size := box.size.length()
	pivot.scale = Vector3.ONE * (2.0 / maxf(size, 0.0001))
	pivot.rotation_degrees = Vector3(0, view.x, 0)
	pivot.basis = Basis(Vector3.FORWARD, deg_to_rad(-view.z)) * pivot.basis
	var dir := Basis(Vector3.RIGHT, deg_to_rad(-view.y)) * Vector3.BACK
	cam.look_at_from_position(dir * 5.4, Vector3.ZERO)
	# Fit what is really seen, not the box around it.
	await get_tree().process_frame
	var r := _spread(node)
	cam.fov = clampf(rad_to_deg(atan(r * 1.06)) * 2.0 / view.w, 4.0, 40.0)
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(out.path_join(id + ".png"))


func _box(n: Node, _xf: Transform3D) -> AABB:
	var got := AABB()
	var first := true
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		var a := (n as Node3D).global_transform.affine_inverse() * mi.global_transform * mi.get_aabb()
		got = a if first else got.merge(a)
		first = false
	return got


## Half the angle needed to see every corner of every part, as a tangent.
func _spread(n: Node) -> float:
	var inv := cam.global_transform.affine_inverse()
	var r := 0.0
	var lo := Vector2(9, 9)
	var hi := Vector2(-9, -9)
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var vs: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			var step := maxi(1, vs.size() / 1500)
			for i in range(0, vs.size(), step):
				var q := inv * (mi.global_transform * vs[i])
				var p := Vector2(q.x, q.y) / maxf(-q.z, 0.01)
				lo = lo.min(p)
				hi = hi.max(p)
	# Turn the camera to the middle of what is there.
	var mid := (lo + hi) * 0.5
	cam.global_basis = cam.global_basis * Basis(Vector3.UP, -atan(mid.x)) * Basis(Vector3.RIGHT, atan(mid.y))
	r = maxf(hi.x - lo.x, hi.y - lo.y) * 0.5
	return r
