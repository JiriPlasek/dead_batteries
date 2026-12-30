extends Node
## Prints the node tree, surfaces and animations of a model.  -- --dev-script=<this> --file=res://...

func _ready() -> void:
	for f in App.opt("file").split(","):
		var s: PackedScene = load(f)
		if s == null:
			print("cannot load ", f)
			continue
		print("== ", f)
		var n := s.instantiate()
		_dump(n, 0)
		n.free()
	get_tree().quit()


func _dump(n: Node, d: int) -> void:
	var t := "  ".repeat(d) + n.name + " : " + n.get_class()
	if n is Node3D:
		var x := (n as Node3D).transform
		if x != Transform3D.IDENTITY:
			t += " @%.2v" % x.origin
			if not x.basis.is_equal_approx(Basis.IDENTITY):
				t += " rot %.1v scale %.2v" % [x.basis.get_euler() * 57.29578, x.basis.get_scale()]
	if n is MeshInstance3D:
		var m := (n as MeshInstance3D).mesh
		t += " aabb %s" % m.get_aabb()
		for i in m.get_surface_count():
			var mat := m.surface_get_material(i)
			t += "\n" + "  ".repeat(d + 2) + "[%d] %s tris %d fmt %x" % [i, mat.resource_name if mat else "-",
				(m as ArrayMesh).surface_get_array_index_len(i) / 3, (m as ArrayMesh).surface_get_format(i)]
	if n is Skeleton3D:
		var sk := n as Skeleton3D
		t += " bones %d:" % sk.get_bone_count()
		for i in sk.get_bone_count():
			t += " " + sk.get_bone_name(i)
	if n is AnimationPlayer:
		for a in (n as AnimationPlayer).get_animation_list():
			t += "\n" + "  ".repeat(d + 2) + "anim %s %.2fs" % [a, (n as AnimationPlayer).get_animation(a).length]
	print(t)
	for c in n.get_children():
		_dump(c, d + 1)
