extends Node
## What the picture costs, part by part: hides one thing after the other and says how much less there is to draw then.
##   --act=1 --foes=150 --bots=5 [--depth=2]


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	Net.host(false)
	for i in int(App.opt("bots", "5")):
		Net.add_bot()
	Game.run.start(int(App.opt("act", "0")))
	Game.run.stage = Game.run.act
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, Game.run.act * Run.WAVES + 3, 900.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	await get_tree().create_timer(3.0).timeout
	var want := int(App.opt("foes", "150"))
	while Game.horde.count() < want:
		await get_tree().physics_frame
		for i in 3:
			var c: Car = Game.cars.all.values().pick_random()
			var p := Game.horde.spot_near(c.global_position, 20.0, 60.0)
			if p != Vector3.INF:
				Game.horde.spawn(["shambler", "sprinter", "skitterer", "infected", "grey"].pick_random(), p)
	await get_tree().create_timer(4.0).timeout
	# From here on nothing moves, so that every picture is the same.
	get_tree().paused = true
	for c: Car in Game.cars.all.values():
		c.freeze = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	var base := await _measure()
	print("ALL            draws %d + %d shadow, %d + %d thousand triangles, cpu %.2f ms, gpu %.2f ms" % [base[0], base[1], base[2] / 1000.0, base[3] / 1000.0, base[4], base[5]])
	await _through(Game.arena, int(App.opt("depth", "3")), base, "arena")
	get_tree().quit()


func _through(n: Node, depth: int, base: PackedFloat32Array, way: String) -> void:
	for c in n.get_children():
		if c == self:
			continue
		var is3d := c is Node3D and (c as Node3D).visible
		if is3d and not c is Camera3D:
			(c as Node3D).visible = false
			var m := await _measure()
			(c as Node3D).visible = true
			var less := base[0] - m[0] + base[1] - m[1]
			if absf(less) < 12 and base[2] + base[3] - m[2] - m[3] < 40000.0:
				continue
			print("%-58s draws %5d + %5d shadow, %6.0f + %6.0f thousand triangles, cpu %5.2f ms, gpu %5.2f ms" % ["%s/%s" % [way, c.name],
				base[0] - m[0], base[1] - m[1], (base[2] - m[2]) / 1000.0, (base[3] - m[3]) / 1000.0, base[4] - m[4], base[5] - m[5]])
		if depth > 0 and c.get_child_count() > 0:
			await _through(c, depth - 1, base, "%s/%s" % [way, c.name])


func _measure() -> PackedFloat32Array:
	var vp := get_viewport().get_viewport_rid()
	var out := PackedFloat32Array([0, 0, 0, 0, 0, 0])
	for i in 3:
		await get_tree().process_frame
	var cpu: Array[float] = []
	var gpu: Array[float] = []
	for i in 5:
		await get_tree().process_frame
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu())
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
	cpu.sort()
	gpu.sort()
	out[0] = RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
	out[1] = RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
	out[2] = RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
	out[3] = RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
	out[4] = cpu[1]
	out[5] = gpu[1]
	return out
