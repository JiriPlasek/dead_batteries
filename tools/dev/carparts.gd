extends Node
## What each car consists of: nodes, surfaces, materials, triangles.


func _ready() -> void:
	for id: String in Content.car_ids() + ["rustler", "wreck"]:
		var v := CarVisual.make(id)
		add_child(v)
		var rows := PackedStringArray()
		var n := 0
		for c: Node in v.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			for i in mi.mesh.get_surface_count():
				n += 1
				var m := mi.mesh.surface_get_material(i)
				var a := mi.mesh.surface_get_arrays(i)
				rows.append("%s/%s:%s %d%s" % [mi.get_parent().name, mi.name, m.resource_name if m else "-", (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3 if a[Mesh.ARRAY_INDEX] != null else (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3,
					" col" if a[Mesh.ARRAY_COLOR] != null else ""])
		print(id, "  surfaces ", n, "\n   ", ", ".join(rows))
		v.free()
	get_tree().quit()
