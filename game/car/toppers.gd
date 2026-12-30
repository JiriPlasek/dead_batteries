class_name Toppers
## Things on aerials.

static func make(id: String) -> Node3D:
	if id == "":
		return null
	var root := Node3D.new()
	var rod := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.008
	cm.bottom_radius = 0.014
	cm.height = 0.9
	cm.radial_segments = 6
	rod.mesh = cm
	rod.position.y = 0.45
	rod.material_override = CarVisual.part_material("metal")
	root.add_child(rod)
	var top := Node3D.new()
	top.position.y = 0.9
	root.add_child(top)
	match id:
		"flag":
			var f := MeshInstance3D.new()
			var p := PrismMesh.new()
			p.size = Vector3(0.34, 0.5, 0.012)
			f.mesh = p
			f.rotation = Vector3(0, PI * 0.5, PI * 0.5)
			f.position = Vector3(0, -0.16, 0.26)
			f.material_override = Surfaces.get_material("plastic_orange")
			top.add_child(f)
		"dice":
			for s: float in [-1.0, 1.0]:
				var d := MeshInstance3D.new()
				var b := BoxMesh.new()
				b.size = Vector3.ONE * 0.2
				d.mesh = b
				d.position = Vector3(0.1 * s, -0.1 - 0.07 * s, 0.05 * s)
				d.rotation = Vector3(0.4 * s, 0.7, 0.3)
				d.material_override = CarVisual.part_material("white")
				top.add_child(d)
		"crown":
			for i in 7:
				var c := MeshInstance3D.new()
				var pr := PrismMesh.new()
				pr.size = Vector3(0.11, 0.2, 0.02)
				c.mesh = pr
				var a := TAU * i / 7.0
				c.position = Vector3(sin(a) * 0.13, 0.08, cos(a) * 0.13)
				c.rotation.y = a
				c.material_override = CarVisual.part_material("brass")
				top.add_child(c)
		_:
			var m := Props.mesh(id) if Props.has(id) else null
			if m:
				var mi := MeshInstance3D.new()
				mi.mesh = m
				var bb := m.get_aabb()
				var s := 0.42 / maxf(bb.size.length() * 0.6, 0.001)
				mi.scale = Vector3.ONE * s
				mi.position = Vector3(-bb.get_center().x * s, -bb.position.y * s, -bb.get_center().z * s)
				top.add_child(mi)
	return root
