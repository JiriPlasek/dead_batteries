extends Node
## Where does the frame go? Holds one view and switches parts of the game off one at a time.


func _ready() -> void:
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Net.host(false)
	Game.run.start(0)
	var me := Game.my_car()
	Game.driver.car = null
	me.safe = 1e9
	Game.run._go(Run.P.WAVE, 1, 400.0)
	Game.horde.calm = true
	for i in 60:
		var p := me.global_position + Vector3(randf_range(-25, 25), 0, randf_range(-45, -8))
		p.y = Game.ground(p)
		Game.horde.spawn(["shambler", "sprinter", "bloater", "gunhand"].pick_random(), p)
	Game.cam.yaw = 0.0
	await _wait(150)
	var steps: Dictionary[String, Callable] = {
		"everything": func(_on: bool) -> void: pass,
		"no paint": func(on: bool) -> void: Game.arena.paint.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED,
		"no vfx": func(on: bool) -> void: Game.vfx.visible = on,
		"no crowd": func(on: bool) -> void: Game.horde.visible = on,
		"no loot": func(on: bool) -> void: Game.loot.visible = on,
		"no car": func(on: bool) -> void: Game.cars.visible = on,
		"no props": func(on: bool) -> void:
			for n in Game.arena.map.visual.get_children():
				if n is MultiMeshInstance3D:
					(n as Node3D).visible = on,
		"no hud": func(on: bool) -> void: Game.hud.visible = on,
		"no fog": func(on: bool) -> void: Settings.put("video/fog", on),
		"no ssao": func(on: bool) -> void: Settings.put("video/ssao", on),
		"no ssil": func(on: bool) -> void: Settings.put("video/ssil", on),
		"no msaa": func(on: bool) -> void: Settings.put("video/aa", 3 if on else 1),
		"low shadows": func(on: bool) -> void: Settings.put("video/shadows", 2 if on else 0),
		"no map": func(on: bool) -> void: Game.arena.map.visible = on,
		"everything again": func(_on: bool) -> void: pass,
	}
	for k in steps:
		steps[k].call(false)
		await _wait(20)
		var g := 0.0
		var c := 0.0
		var t0 := Time.get_ticks_usec()
		for i in 90:
			await get_tree().process_frame
			g += RenderingServer.viewport_get_measured_render_time_gpu(vp)
			c += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
		print("%-18s gpu %5.2f  render cpu %5.2f  frame %5.2f  process %5.2f  physics %5.2f  draws %d prims %dk" % [k, g / 90, c / 90, (Time.get_ticks_usec() - t0) / 90000.0,
			Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
		steps[k].call(true)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/cost.jpg")
	get_tree().quit()


func _wait(n: int) -> void:
	for i in n:
		await get_tree().process_frame
