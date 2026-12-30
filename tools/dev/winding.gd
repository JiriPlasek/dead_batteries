extends Node
## Do the faces of the crowd models look the way their normals say, and are they closed?  --ids=shambler,...


func _ready() -> void:
	var dir := DirAccess.open(CrowdBaker.OUT)
	var ids: Array[String] = []
	for f in dir.get_files():
		if f.ends_with(".mesh.res") or f.ends_with(".mesh.res.remap"):
			ids.append(f.get_slice(".", 0))
	for id in ids:
		for kind: String in [".mesh.res", ".far.res"]:
			var p := CrowdBaker.OUT + id + kind
			if not ResourceLoader.exists(p):
				continue
			var m: ArrayMesh = load(p)
			var good := 0
			var bad := 0
			var edges := {}
			var where := {}
			for s in m.get_surface_count():
				var a := m.surface_get_arrays(s)
				var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
				var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
				var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
				for i in range(0, ix.size(), 3):
					var x := v[ix[i]]
					var y := v[ix[i + 1]]
					var z := v[ix[i + 2]]
					var g := (z - x).cross(y - x)           # Front faces run clockwise.
					var avg := n[ix[i]] + n[ix[i + 1]] + n[ix[i + 2]]
					if g.dot(avg) >= 0.0:
						good += 1
					else:
						bad += 1
						var part := int(c[ix[i]].r * 8.0)
						where[part] = where.get(part, 0) + 1
					for k in 3:
						var e0 := v[ix[i + k]].snapped(Vector3.ONE * 0.0005)
						var e1 := v[ix[i + (k + 1) % 3]].snapped(Vector3.ONE * 0.0005)
						var key := [e0, e1] if e0 < e1 else [e1, e0]
						edges[key] = edges.get(key, 0) + 1
			var open := 0
			for k: Array in edges:
				if edges[k] == 1:
					open += 1
			print("%-16s %-10s good %5d bad %5d %s  open edges %d of %d" % [id, kind, good, bad, where, open, edges.size()])
	get_tree().quit()
