extends Node
## Photographs named places of a map.  --map=desert --views=name:x,y,z:x,y,z;name:...   heights are above the ground with --ground=1

func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Game.arena.open(int(App.opt("act", "0")))
	var m := Game.arena.map
	print("missing: ", m.missing)
	if App.has("prizes"):
		Game.loot.lay_out(m.data)
		for i in Game.loot.spots.size():
			Game.loot._put(i, i + 1)
	var cam := Camera3D.new()
	cam.fov = float(App.opt("fov", "70"))
	cam.far = 1500.0
	get_tree().root.add_child(cam)
	cam.current = true
	for v in App.opt("views").split(";"):
		var a := v.split(":")
		var p: Array[Vector3] = []
		for k in 2:
			var n := a[k + 1].split_floats(",")
			var q := Vector3(n[0], n[1], n[2])
			if App.has("ground"):
				q.y += m.data.height(q.x, q.z)
			p.append(q)
		cam.look_at_from_position(p[0], p[1])
		cam.reset_physics_interpolation()
		Game.arena.cam.global_position = p[0]
		for k in 30:
			await get_tree().process_frame
		await App.shot("C:/github/personal/dead_batteries/shots/dev/spot_%s.jpg" % a[0])
		print("%s: %d draws, %.2fM tris, gpu %.1f ms" % [a[0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6,
			RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
	get_tree().quit()
