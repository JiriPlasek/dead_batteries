extends Node
## Which script eats the frame? Runs a busy wave and switches parts off one at a time.  --bots=5 --foes=80


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Net.host(false)
	for i in int(App.opt("bots", "5")):
		Net.add_bot()
	Game.run.start(0)
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, 3, 900.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	var want := int(App.opt("foes", "80"))
	await _wait(200)
	var arenas: Dictionary[String, Callable] = {
		"everything": func(_on: bool) -> void: pass,
		"horde think": func(on: bool) -> void: Game.horde.set_physics_process(on),
		"horde look": func(on: bool) -> void: Game.horde.set_process(on),
		"loot physics": func(on: bool) -> void: Game.loot.set_physics_process(on),
		"loot look": func(on: bool) -> void: Game.loot.set_process(on),
		"shots": func(on: bool) -> void: _both(Game.shots, on),
		"cars node": func(on: bool) -> void: _both(Game.cars, on),
		"bots": func(on: bool) -> void:
			for c: Car in Game.cars.all.values():
				for n in c.get_children():
					if n is BotDriver:
						_both(n, on),
		"arsenals": func(on: bool) -> void:
			for c: Car in Game.cars.all.values():
				_both(c.arsenal, on),
		"car fx": func(on: bool) -> void:
			for c: Car in Game.cars.all.values():
				for n in c.get_children():
					if n is CarFx:
						_both(n, on),
		"car bodies": func(on: bool) -> void:
			for c: Car in Game.cars.all.values():
				c.set_physics_process(on)
				c.freeze = not on,
		"vfx": func(on: bool) -> void: _both(Game.vfx, on),
		"hud": func(on: bool) -> void:
			_both(Game.hud, on)
			Game.hud.visible = on,
		"camera": func(on: bool) -> void: _both(Game.cam, on),
		"paint": func(on: bool) -> void: _both(Game.arena.paint, on),
		"map": func(on: bool) -> void: _both(Game.arena.map, on),
		"run": func(on: bool) -> void: _both(Game.run, on),
		"everything again": func(_on: bool) -> void: pass,
	}
	for k in arenas:
		while Game.horde.count() < want:
			var c: Car = Game.cars.all.values().pick_random()
			var p := Game.horde.spot_near(c.global_position, 20.0, 60.0)
			if p != Vector3.INF:
				Game.horde.spawn(["shambler", "sprinter", "bloater", "gunhand"].pick_random(), p)
		await _wait(10)
		arenas[k].call(false)
		await _wait(5)
		var t0 := Time.get_ticks_usec()
		var f0 := Engine.get_physics_frames()
		var pr := 0.0
		var ph := 0.0
		var n := 100
		for i in n:
			await get_tree().process_frame
			pr += Performance.get_monitor(Performance.TIME_PROCESS)
			ph += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
		var el := (Time.get_ticks_usec() - t0) / 1000.0
		print("%-17s frame %6.2f ms  physics steps/frame %.2f  physics step %5.2f ms  process %5.2f ms  foes %d drops %d" % [k, el / n, float(Engine.get_physics_frames() - f0) / n, ph * 1000.0 / n, pr * 1000.0 / n,
			Game.horde.count(), Game.loot.drops.size()])
		arenas[k].call(true)
	get_tree().quit()


func _both(n: Node, on: bool) -> void:
	n.set_process(on)
	n.set_physics_process(on)


func _wait(n: int) -> void:
	for i in n:
		await get_tree().process_frame
