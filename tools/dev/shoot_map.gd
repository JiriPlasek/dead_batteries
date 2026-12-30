extends Node
## Photographs a map from several places.  --map=desert --only=2,3

const VIEWS: Array[Array] = [
	["overview", Vector3(-190, 150, 230), Vector3(10, -10, -10)],
	["town", Vector3(-52, 7, 26), Vector3(10, 2, -14)],
	["road", Vector3(-10, 3.0, 5.0), Vector3(60, 2, -9)],
	["canyon", Vector3(122, 3, 30), Vector3(140, -8, -30)],
	["canyon_in", Vector3(138, -9, 14), Vector3(139, -4, -40)],
	["quarry", Vector3(-70, 8, 176), Vector3(-134, -14, 122)],
	["lake", Vector3(-58, 4, 176), Vector3(30, 4, 150)],
	["mesa", Vector3(96, 8, -120), Vector3(160, 14, -152)],
	["rim", Vector3(-176, 6, -14), Vector3(-226, 12, -60)],
	["tunnel", Vector3(-70, -9, 87), Vector3(-20, -8, 64)],
	["top", Vector3(0, 480, 1), Vector3(0, 0, 0)],
	["mouth_q", Vector3(-116, -7, 124), Vector3(-90, -7, 100)],
	["mouth_c", Vector3(136, -7, 6), Vector3(118, -8, 22)],
	["window", Vector3(22, 7, 72), Vector3(8, 0, 56)],
	["motel", Vector3(52, 9, 140), Vector3(92, 1, 100)],
	["drive_in", Vector3(-34, 8, -156), Vector3(24, 6, -174)],
]


func _ready() -> void:
	var id := App.opt("map", "desert")
	var t := Time.get_ticks_msec()
	for i in Content.ACTS.size():
		if Content.ACTS[i]["id"] == id:
			Game.arena.open(i)
	var m := Game.arena.map
	print("map built in %d ms; missing models: %s" % [Time.get_ticks_msec() - t, m.missing])
	var cam := Camera3D.new()
	cam.fov = 70
	cam.far = 1500.0
	get_tree().root.add_child(cam)
	cam.current = true
	var only := App.opt("only")
	for i in VIEWS.size():
		if only != "" and not only.split(",").has(str(i)) and not only.split(",").has(VIEWS[i][0]):
			continue
		var from: Vector3 = VIEWS[i][1]
		var to: Vector3 = VIEWS[i][2]
		if App.has("ground"):
			from.y += m.data.height(from.x, from.z)
		cam.look_at_from_position(from, to)
		cam.reset_physics_interpolation()
		Game.arena.cam.global_position = from
		for k in 40:
			await get_tree().process_frame
		await App.shot("%s/map_%s_%s.jpg" % [App.opt("out", "C:/github/personal/dead_batteries/shots/dev"), id, VIEWS[i][0]])
		print("%s: %d draws, %.2fM tris, gpu %.1f ms" % [VIEWS[i][0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6,
			RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
	get_tree().quit()


func _enter_tree() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
