extends Node
## Sizes of every building block: the box, and how high the solid part is on a grid seen from above.  --ids=a,b  --grid=1

func _ready() -> void:
	var dir := "res://assets/structures/"
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".glb"):
			continue
		var id := f.get_basename()
		if App.has("ids") and not App.opt("ids").split(",").has(id):
			continue
		var n: Node3D = (load(dir + f) as PackedScene).instantiate()
		var box := AABB()
		var first := true
		var tris := 0
		var faces := PackedVector3Array()
		var cols := PackedStringArray()
		for c in n.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			var t := mi.transform
			var p := mi.get_parent()
			while p != n and p is Node3D:
				t = (p as Node3D).transform * t
				p = p.get_parent()
			if str(mi.name).ends_with("_col"):
				cols.append(str(mi.name))
				for v in mi.mesh.get_faces():
					faces.append(t * v)
				continue
			var b := t * mi.get_aabb()
			box = b if first else box.merge(b)
			first = false
			for s in mi.mesh.get_surface_count():
				tris += (mi.mesh.surface_get_array_index_len(s) / 3)
		print("%-20s x %6.2f..%6.2f  y %6.2f..%6.2f  z %6.2f..%6.2f  %6d tris  col %s" % [id, box.position.x, box.end.x, box.position.y, box.end.y, box.position.z, box.end.z, tris, ",".join(cols)])
		if App.has("grid"):
			var step := float(App.opt("grid"))
			var tm := TriangleMesh.new()
			if faces.is_empty():
				for c in n.find_children("*", "MeshInstance3D", true, false):
					var mi := c as MeshInstance3D
					for v in mi.mesh.get_faces():
						faces.append(mi.transform * v)
			tm.create_from_faces(faces)
			var z := box.position.z
			var head := "        "
			var x0 := box.position.x
			while x0 <= box.end.x + 0.01:
				head += "%5.1f " % x0
				x0 += step
			print(head)
			while z <= box.end.z + 0.01:
				var line := "%6.1f: " % z
				var x := box.position.x
				while x <= box.end.x + 0.01:
					var hit := tm.intersect_ray(Vector3(x + 0.01, box.end.y + 5.0, z + 0.01), Vector3.DOWN)
					line += "  .   " if hit.is_empty() else "%5.1f " % (hit["position"] as Vector3).y
					x += step
				print(line)
				z += step
		n.free()
	get_tree().quit()
