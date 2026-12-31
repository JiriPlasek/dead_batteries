extends RefCounted
## Writes down everything that would be in the picture right now, so that sketch.py can draw it on the processor. For looking
## at poses, distances and lines while the graphics card belongs to somebody else: no fog, no lamps, no smoke.
##   var sketch: GDScript = load("<folder>/tools/dev/sketch.gd") ... sketch.take("<name>")
##   python tools/dev/sketch.py <name> [<name> ...]          -> .cache/sketch/out/<name>.png, in the copy this lies in

const WIDE := 70.0

static var folder := ProjectSettings.globalize_path("res://").path_join("../.cache/sketch/").simplify_path() + "/"
static var _models: Dictionary[String, bool] = {}


class Parcel:
	var data := PackedByteArray()
	var info := {}

	func put(name: String, bytes: PackedByteArray, kind: String, wide: int) -> Dictionary:
		var d := {"at": data.size(), "len": bytes.size(), "type": kind, "wide": wide}
		if name != "":
			info[name] = d
		data.append_array(bytes)
		return d

	func save(path: String) -> void:
		DirAccess.make_dir_recursive_absolute(path.get_base_dir())
		var f := FileAccess.open(path + ".json", FileAccess.WRITE)
		f.store_string(JSON.stringify(info))
		f.close()
		f = FileAccess.open(path + ".bin", FileAccess.WRITE)
		f.store_buffer(data)
		f.close()


static func take(name: String, from := Transform3D.IDENTITY, fov := 0.0) -> void:
	var p := Parcel.new()
	var cam := Game.cam as Camera3D
	var eye := cam.global_transform if fov <= 0.0 else from
	p.info["cam"] = _flat(eye)
	p.info["fov"] = cam.fov if fov <= 0.0 else fov
	var crowd: Array[Dictionary] = []
	for m: CrowdModel in Game.horde.view.models.values():
		for e: Array in [[m.buf_n, m.n], [m.buf_f, m.nf]]:
			var n: int = e[1]
			if n > 0:
				_model(m)
				var b: PackedFloat32Array = (e[0] as PackedFloat32Array).slice(0, n * CrowdModel.FLOATS)
				var d := p.put("", b.to_byte_array(), "f4", CrowdModel.FLOATS)
				d["model"] = m.id
				crowd.append(d)
	p.info["crowd"] = crowd
	var things: Array[Dictionary] = []
	for v: CarVisual in Game.cars.visuals.values():
		_thing(p, things, v)
	for f in Game.horde.list:
		if f.node:
			_thing(p, things, f.node)
	for w in Game.horde.view.wrecks:
		_thing(p, things, w.node)
	p.info["things"] = things
	var t := Game.trails
	p.put("strips", t._s.slice(0, t._sm.visible_instance_count * Trails.SIZE_S).to_byte_array(), "f4", Trails.SIZE_S)
	p.put("dots", t._d.slice(0, t._dm.visible_instance_count * Trails.SIZE_D).to_byte_array(), "f4", Trails.SIZE_D)
	var beams := PackedFloat32Array()
	for s in Game.vfx._segs:
		beams.append_array([s.a.x, s.a.y, s.a.z, s.b.x, s.b.y, s.b.z, s.width, s.col.r, s.col.g, s.col.b])
	p.put("beams", beams.to_byte_array(), "f4", 10)
	var marks := PackedFloat32Array()
	for w in Game.vfx._warns:
		if w.left > 0.0:
			var at := w.rim.global_position
			marks.append_array([at.x, at.y, at.z, w.radius, 1.0 - w.left / w.secs, w.rim.modulate.r, w.rim.modulate.g, w.rim.modulate.b])
	p.put("marks", marks.to_byte_array(), "f4", 8)
	# The ground around what the picture is of.
	var data := Game.arena.map.data
	var mid := eye.origin - eye.basis.z * WIDE * 0.4
	var high := PackedFloat32Array()
	var n := int(WIDE * 2.0) + 1
	for z in n:
		for x in n:
			var gx := floorf(mid.x) - WIDE + x
			var gz := floorf(mid.z) - WIDE + z
			high.append_array([data.height(gx, gz), 1.0 if data.is_blocked(gx, gz) else 0.0])
	p.put("ground", high.to_byte_array(), "f4", 2)
	p.info["ground_at"] = [floorf(mid.x) - WIDE, floorf(mid.z) - WIDE, n]
	p.save(folder + name)


static func _flat(x: Transform3D) -> Array[float]:
	return [x.basis.x.x, x.basis.y.x, x.basis.z.x, x.origin.x, x.basis.x.y, x.basis.y.y, x.basis.z.y, x.origin.y, x.basis.x.z, x.basis.y.z, x.basis.z.z, x.origin.z]


static func _model(m: CrowdModel) -> void:
	if _models.has(m.id):
		return
	_models[m.id] = true
	var p := Parcel.new()
	var a := m.mesh.surface_get_arrays(0)
	p.put("v", (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array(), "f4", 3)
	p.put("uv", (a[Mesh.ARRAY_TEX_UV] as PackedVector2Array).to_byte_array(), "f4", 2)
	p.put("i", (a[Mesh.ARRAY_INDEX] as PackedInt32Array).to_byte_array(), "i4", 3)
	p.put("b", a[Mesh.ARRAY_CUSTOM0], "u1", 4)
	p.put("w", a[Mesh.ARRAY_CUSTOM1], "u1", 4)
	p.put("bones", m.img.get_data(), "f2", 4)
	p.info["rows"] = m.img.get_height()
	p.info["cols"] = m.img.get_width()
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/crowd/" + m.id + ".json"))
	p.info["diff"] = str(((j as Dictionary).get("materials", {}) as Dictionary).values()[0]["diff"])
	p.save(folder + "model_" + m.id)


static func _thing(p: Parcel, out: Array[Dictionary], root: Node3D) -> void:
	for mi in PartPack.pieces(root):
		if not mi.is_visible_in_tree() or mi.mesh == null:
			continue
		var xf := mi.global_transform
		for s in mi.mesh.get_surface_count():
			var a := mi.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = xf * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
			var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(v.size()))
			var d := {"v": p.put("", v.to_byte_array(), "f4", 3), "i": p.put("", idx.to_byte_array(), "i4", 3)}
			if PartPack.stuff(mi.mesh, s) == "parts" and a[Mesh.ARRAY_TEX_UV2] != null:
				# The joined ones carry their colours where others have the places on a texture.
				var c := PackedFloat32Array()
				var u: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
				var w: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
				for i in u.size():
					c.append_array([u[i].x, u[i].y, w[i].x])
				d["c"] = p.put("", c.to_byte_array(), "f4", 3)
			var m := mi.get_active_material(s)
			var tint := Color(0.4, 0.4, 0.4)
			if m is ShaderMaterial:
				for k: String in ["a", "tint"]:
					var got: Variant = (m as ShaderMaterial).get_shader_parameter(k)
					if got is Color:
						tint = got
			elif m is BaseMaterial3D:
				tint = (m as BaseMaterial3D).albedo_color
			d["tint"] = [tint.r, tint.g, tint.b]
			out.append(d)
