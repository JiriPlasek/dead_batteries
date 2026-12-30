extends Node
## Times every system by calling it by hand.  --bots=5 --foes=80 --secs=8

var _phys: Array[Array] = []
var _proc: Array[Array] = []
var _on := false
var _ticks := 0
var _frames := 0
var _phys_total := 0
var _want := 80


func _ready() -> void:
	process_physics_priority = -1000
	process_priority = -1000
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Net.host(false)
	for i in int(App.opt("bots", "5")):
		Net.add_bot()
	_want = int(App.opt("foes", "80"))
	Game.run.start(0)
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, 3, 900.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	await get_tree().create_timer(4.0).timeout
	_take("horde", Game.horde)
	_take("loot", Game.loot)
	_take("shots", Game.shots)
	_take("cars", Game.cars)
	_take("run", Game.run)
	_take("vfx", Game.vfx)
	_take("hud", Game.hud)
	_take("cam", Game.cam)
	_take("paint", Game.arena.paint)
	_take("arena", Game.arena)
	_take("map", Game.arena.map)
	for c: Car in Game.cars.all.values():
		_take("car", c)
		_take("arsenal", c.arsenal)
		for n in c.get_children():
			if n is BotDriver:
				_take("bot", n)
			elif n is CarFx:
				_take("car fx", n)
	_on = true
	var t0 := Time.get_ticks_usec()
	var e0 := Engine.get_physics_frames()
	await get_tree().create_timer(float(App.opt("secs", "8"))).timeout
	_on = false
	var el := (Time.get_ticks_usec() - t0) / 1000.0
	print("%.1f fps, %.2f physics steps per frame, foes %d, drops %d" % [_frames * 1000.0 / el, float(Engine.get_physics_frames() - e0) / _frames, Game.horde.count(), Game.loot.drops.size()])
	_print("PHYSICS, ms per step", _phys, _ticks)
	_print("PROCESS, ms per frame", _proc, _frames)
	get_tree().quit()


func _take(id: String, n: Node) -> void:
	if n.has_method("_physics_process") and n.is_physics_processing():
		_phys.append([id, n, 0])
		n.set_physics_process(false)
	if n.has_method("_process") and n.is_processing():
		_proc.append([id, n, 0])
		n.set_process(false)


func _print(title: String, rows: Array[Array], n: int) -> void:
	var sum := {}
	var total := 0
	for r in rows:
		sum[r[0]] = int(sum.get(r[0], 0)) + int(r[2])
		total += int(r[2])
	var keys := sum.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return sum[a] > sum[b])
	print(title, "  total %.2f" % (total / 1000.0 / n))
	for k: String in keys:
		print("   %-10s %.3f" % [k, sum[k] / 1000.0 / n])


func _physics_process(dt: float) -> void:
	if not _on:
		return
	_ticks += 1
	if Game.horde.count() < _want and _ticks % 8 == 0:
		var c: Car = Game.cars.all.values().pick_random()
		var p := Game.horde.spot_near(c.global_position, 20.0, 60.0)
		if p != Vector3.INF:
			Game.horde.spawn(["shambler", "sprinter", "bloater", "gunhand"].pick_random(), p)
	for r in _phys:
		var t := Time.get_ticks_usec()
		(r[1] as Node).call(&"_physics_process", dt)
		r[2] = int(r[2]) + Time.get_ticks_usec() - t


func _process(dt: float) -> void:
	if not _on:
		return
	_frames += 1
	for r in _proc:
		var t := Time.get_ticks_usec()
		(r[1] as Node).call(&"_process", dt)
		r[2] = int(r[2]) + Time.get_ticks_usec() - t
