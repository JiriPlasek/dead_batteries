extends Node
## Prints the nodes of a scene file.  --file=res://...

func _ready() -> void:
	for f in App.opt("file").split(","):
		var root := (load(f) as PackedScene).instantiate()
		print("== ", f)
		_say(root, 0)
		root.free()
	get_tree().quit()


func _say(n: Node, deep: int) -> void:
	var s := "  ".repeat(deep) + "%s (%s)" % [n.name, n.get_class()]
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		var tris := 0
		for i in mi.mesh.get_surface_count():
			tris += mi.mesh.surface_get_array_index_len(i) / 3
		s += " %d surfaces, %d tris, box %s, blend shapes %d, skin %s" % [mi.mesh.get_surface_count(), tris, mi.get_aabb(), mi.get_blend_shape_count(), mi.skin != null]
	elif n is Skeleton3D:
		var sk := n as Skeleton3D
		var names: PackedStringArray = []
		for i in sk.get_bone_count():
			names.append(sk.get_bone_name(i))
		s += " " + ",".join(names)
	elif n is AnimationPlayer:
		var ap := n as AnimationPlayer
		var a := ap.get_animation(ap.get_animation_list()[0])
		s += " root %s, clips %d, first %s: %d tracks, %s %s" % [ap.root_node, ap.get_animation_list().size(), ap.get_animation_list()[0], a.get_track_count(), a.track_get_path(0), a.track_get_path(1)]
	print(s)
	for c in n.get_children():
		_say(c, deep + 1)
