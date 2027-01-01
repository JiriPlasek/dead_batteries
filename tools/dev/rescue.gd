extends Node
## How long do bots take to jump-start a friend? Kills my car again and again in a real wave and writes down what the bots do.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/rescue.gd [--act=0] [--wave=0] [--times=8] [--seed=1] [--trace=1]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = DisplayServer.get_name() == "headless"
	Net.host(false)
	for i in 3:
		Net.add_bot()
	var act := int(App.opt("act", "0"))
	var run := Game.run
	run.start(act)
	run.stage = act
	while Game.my_car() == null:
		await get_tree().physics_frame
	var me := Game.my_car()
	Game.driver.car = null
	await _secs(1.0)
	run._go(Run.P.WAVE, act * Run.WAVES + int(App.opt("wave", "0")), 900.0)
	var took: Array[float] = []
	for k in int(App.opt("times", "8")):
		await _secs(6.0)
		for s: int in Game.cars.all:
			if s != 0 and not Game.cars.all[s].alive:
				Game.cars.revive(s, 1.0)
		me.safe = 0.0
		for i in 2:                               # One blow never takes all of it.
			Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
		var t := Net.now()
		var next := 0.0
		while not me.alive and Net.now() - t < 90.0 and run.phase == Run.P.WAVE:
			if App.has("trace") and Net.now() - t >= next:
				next += 3.0
				var line := "   %4.1f s: I lie at %.0f,%.1f,%.0f, %.0f%% " % [Net.now() - t, me.global_position.x, me.global_position.y, me.global_position.z, me.revive * 100.0]
				for b in run.bots:
					var c := b.car
					line += " | %s %s %.0f m, %.0f m/s, hp %.0f%%, goal %.0f m from me, hold %.1f, danger %d" % [c.build.car, "" if c.alive else "DEAD", c.global_position.distance_to(me.global_position), c.speed_total(), 100.0 * c.hp / c.max_hp(),
						b.goal.distance_to(me.global_position), b._hold, Game.horde.near(c.global_position, 9.0).size()]
				print(line)
			await get_tree().physics_frame
		took.append(Net.now() - t)
		print("%d: %s after %.1f s, at (%.0f, %.1f, %.0f)" % [k, "back" if me.alive else "NOT back", took[-1], me.global_position.x, me.global_position.y, me.global_position.z])
		if not me.alive:
			Game.cars.revive(0, 1.0)
	took.sort()
	print("RESCUE median %.1f s, longest %.1f s" % [took[took.size() / 2], took[-1]])
	get_tree().quit()


func _secs(s: float) -> void:
	var t := Net.now()
	while Net.now() - t < s:
		await get_tree().physics_frame
