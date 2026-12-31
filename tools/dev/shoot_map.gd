extends Node
## Photographs a map from several places.  --map=desert --only=2,3   --at=x,y,z --to=x,y,z for one picture from anywhere

const VIEWS: Dictionary[String, Array] = {
	"desert": [
		["overview", Vector3(-190, 150, 230), Vector3(10, -10, -10)],
		["edge_w", Vector3(-150, 5, -21), Vector3(-224, 6, -37)], ["edge_e", Vector3(172, 5, -33), Vector3(224, 6, -40)],
		["edge_s", Vector3(20, 8, 150), Vector3(50, 10, 224)], ["edge_n", Vector3(60, 8, -140), Vector3(40, 12, -224)],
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
		["painter", Vector3(-22, 6, 190), Vector3(18, 2, 206)],
	],
	# Here in the base's own axes: u along the runway, height over the ground, v to the right of it.
	"area": [
		["overview", Vector3(-250, 150, 120), Vector3(20, -10, 0)],
		["start", Vector3(-216, 3.4, 0), Vector3(-150, 2, 0)],
		["edge_n", Vector3(70, 8, -150), Vector3(120, 12, -224)], ["edge_e", Vector3(150, 8, 20), Vector3(224, 12, 10)],
		["edge_w", Vector3(-150, 8, 20), Vector3(-224, 12, 6)],
		["gap", Vector3(-20, 14, 26), Vector3(52, -4, -6)],
		["trench", Vector3(40, -4, -40), Vector3(40, -5, 60)],
		["trench_up", Vector3(34, 3, 60), Vector3(42, -2, 140)],
		["apron", Vector3(-20, 9, 4), Vector3(-90, 4, -60)],
		["hill", Vector3(-110, 9, -140), Vector3(0, 10, -200)],
		["dishes", Vector3(0, 26, -140), Vector3(0, 12, -200)],
		["huts", Vector3(70, 8, -34), Vector3(150, 2, -66)],
		["depot", Vector3(78, 12, 30), Vector3(140, 4, 110)],
		["silo", Vector3(-62, 16, 58), Vector3(-98, -4, 98)],
		["pit", Vector3(-98, -12, 106), Vector3(-98, -9, 70)],
		["saucer", Vector3(-14, 12, 96), Vector3(44, 4, 126)],
		["bank", Vector3(24, 5, 214), Vector3(40, 2, 170)],
		["moon", Vector3(-120, 6, 30), Vector3(-172, 3, 62)],
		["gate", Vector3(-58, 7, 190), Vector3(-40, 3, 226)],
		["court", Vector3(34, 1, -138), Vector3(-4, 0, -147)],
		["tunnel", Vector3(-97, -11, 40), Vector3(-92, -11, 0)],
		["north", Vector3(80, 9, -80), Vector3(118, 2, -112)],
		["helipad", Vector3(156, 10, 14), Vector3(190, 2, 42)],
		["back", Vector3(230, 6, 6), Vector3(120, 3, -4)],
		["painter", Vector3(-112, 7, -139), Vector3(-116, 2, -174)],
		["core", Vector3(36, -1, 48), Vector3(44, -3, 72)],
		["film", Vector3(-152, 6, 22), Vector3(-176, 3, 62)],
		["tower", Vector3(52, 24, -8), Vector3(72, 20, -22)],
		["rim_lamps", Vector3(150, 20, 126), Vector3(158, 20, 150)],
		["signs", Vector3(-196, 2.6, -6), Vector3(-176, 1.5, -16)],
		["top", Vector3(0, 480, 1), Vector3(0, 0, 0)],
	],
	"floor": [
		["overview", Vector3(-200, 150, 200), Vector3(10, -10, -10)],
		["top", Vector3(0, 480, 1), Vector3(0, 0, 0)],
		["start", Vector3(-150, 15, 160), Vector3(-90, 3, 100)],
		["heap", Vector3(-60, 14, 116), Vector3(-150, 4, 156)],
		["drain", Vector3(-150, 2, 92), Vector3(-60, -2, 92)],
		["gully", Vector3(96, 10, 60), Vector3(138, -3, 92)],
		["table", Vector3(-170, 12, 60), Vector3(-120, 14, -20)],
		["under_table", Vector3(-120, 8, 60), Vector3(-120, 8, -60)],
		["records", Vector3(-20, 14, -20), Vector3(-74, 3, -50)],
		["arena", Vector3(-50, 16, 20), Vector3(60, 2, -40)],
		["dock", Vector3(120, 8, -20), Vector3(194, 4, -30)],
		["track", Vector3(30, 22, -150), Vector3(110, 6, -190)],
		["track_s", Vector3(100, 14, -70), Vector3(140, 5, -140)],
		["counter", Vector3(20, 14, -70), Vector3(-40, 12, -140)],
		["behind", Vector3(80, 10, -184), Vector3(-40, 8, -176)],
		["fan", Vector3(-120, 12, -100), Vector3(-162, 6, -144)],
		["radiator", Vector3(-160, 12, 20), Vector3(-224, 20, -14)],
		["rug", Vector3(-20, 16, 200), Vector3(60, 2, 150)],
		["fort", Vector3(20, 10, 130), Vector3(80, 8, 152)],
		["lamp", Vector3(130, 14, 140), Vector3(176, 20, 184)],
		["socket", Vector3(150, 14, 10), Vector3(224, 20, -60)],
	],
}
const S2 := 0.70710678


static func _turn(p: Vector3) -> Vector3:
	return Vector3(S2 * (p.x + p.z), p.y, S2 * (p.z - p.x))


func _vec(s: String) -> Vector3:
	var a := s.split_floats(",")
	return Vector3(a[0], a[1], a[2])


func _ready() -> void:
	var id := App.opt("map", "desert")
	var t := Time.get_ticks_msec()
	for i in Content.ACTS.size():
		if Content.ACTS[i]["id"] == id:
			Game.arena.open(i)
	var m := Game.arena.map
	print("map built in %d ms; missing models: %s" % [Time.get_ticks_msec() - t, m.missing])
	var cam := Camera3D.new()
	cam.fov = float(App.opt("fov", "70"))
	cam.far = 1500.0
	get_tree().root.add_child(cam)
	cam.current = true
	var only := App.opt("only")
	var views: Array = VIEWS[id]
	if App.has("at"):
		views = [["here", _vec(App.opt("at")), _vec(App.opt("to"))]]
		only = ""
	for i in views.size():
		if only != "" and not only.split(",").has(str(i)) and not only.split(",").has(views[i][0]):
			continue
		var from: Vector3 = views[i][1]
		var to: Vector3 = views[i][2]
		if id == "area":
			from = _turn(from)
			to = _turn(to)
		if App.has("ground"):
			from.y += m.data.height(from.x, from.z)
		cam.look_at_from_position(from, to)
		cam.reset_physics_interpolation()
		Game.arena.cam.global_position = from
		for k in 40:
			await get_tree().process_frame
		await App.shot("%s/map_%s_%s.jpg" % [App.opt("out", "C:/github/personal/dead_batteries/shots/dev"), id, views[i][0]])
		print("%s: %d draws, %.2fM tris, gpu %.1f ms" % [views[i][0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6,
			RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
	get_tree().quit()


func _enter_tree() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
