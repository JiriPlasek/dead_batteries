extends Node
## What a full table costs. Filled up with enemies before it starts to count.   --act=1 --wave=3 --bots=7 --foes=190 --secs=10
## Times every system by calling it by hand, so nothing else should run on the computer meanwhile.
## Only some of them, to see what each kind costs:  --mix=roach  or  --mix=roach,roach,spider

## Who they are, act by act. The big ones of act three are put there once, two of them.
const MIX: Array[String] = ["shambler shambler shambler shambler shambler shambler sprinter sprinter coyote gunhand bloater",
	"skitterer skitterer skitterer skitterer infected infected infected infected grey spitter",
	"roach roach roach roach roach roach roach roach spider spider rifleman rifleman rifleman rifleman rifleman bazooka teeth fly fly"]

var _phys: Array[Array] = []
var _proc: Array[Array] = []
var _on := false
var _ticks := 0
var _frames := 0
var _phys_total := 0
var _want := 80
var _end := 0                          ## When the last node was done with the last step, or 0 after a frame.
var _gap := 0
var _gaps := 0
var _draw_from := 0
var _draw_us := 0
var _t0 := 0
var _all := PackedFloat32Array()       ## Every tick, scripts and engine together, ms.
var _pics := PackedFloat32Array()      ## Every picture, start to start, ms.
var _pic0 := 0
var _foes := 0.0
var _mix: Array[String] = []


class Last extends Node:
	var p: Node

	func _init() -> void:
		process_physics_priority = 1000
		process_priority = 1000

	func _physics_process(_dt: float) -> void:
		p._end = Time.get_ticks_usec()

	func _process(_dt: float) -> void:
		p._end = 0
		p._draw_from = Time.get_ticks_usec()


func _ready() -> void:
	process_physics_priority = -1000
	process_priority = -1000
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Net.host(false)
	for i in int(App.opt("bots", "5")):
		Net.add_bot()
	_want = int(App.opt("foes", "80"))
	Game.run.start(int(App.opt("act", "0")))
	Game.run.stage = Game.run.act
	_mix.assign(App.opt("mix", MIX[Game.run.act].replace(" ", ",")).split(","))
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, Game.run.act * Run.WAVES + int(App.opt("wave", "3")), 900.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	await get_tree().create_timer(3.0).timeout
	for i in 2 if Game.run.act == 2 and App.opt("mix", "") == "" else 0:
		Game.horde.spawn("rat", Game.horde.spot_near(me.global_position, 25.0, 60.0))
	while Game.horde.count() < _want:
		await get_tree().physics_frame
		for i in 3:
			_one_more()
	await get_tree().create_timer(3.0).timeout
	_take("horde", Game.horde)
	_take("loot", Game.loot)
	_take("shots", Game.shots)
	_take("rounds", Game.rounds)
	_take("trails", Game.trails)
	_take("stunts", Game.stunts)
	_take("folk", Game.horde.folk)
	_take("view", Game.horde.view)
	_take("sfx", get_node("/root/Sfx"))
	_take("net", get_node("/root/Net"))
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
	var last := Last.new()
	last.p = self
	add_child(last)
	_on = true
	var t0 := Time.get_ticks_usec()
	var e0 := Engine.get_physics_frames()
	await get_tree().create_timer(float(App.opt("secs", "8"))).timeout
	_on = false
	var el := (Time.get_ticks_usec() - t0) / 1000.0
	var vp := get_viewport().get_viewport_rid()
	print("render cpu %.2f gpu %.2f, draws %d" % [RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu(), RenderingServer.viewport_get_measured_render_time_gpu(vp),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	print("%.1f fps, %.2f physics steps per frame, foes %d, drops %d" % [_frames * 1000.0 / el, float(Engine.get_physics_frames() - e0) / _frames, Game.horde.count(), Game.loot.drops.size()])
	print("engine and car bodies between two steps %.2f ms, from the last script of a frame to the next frame %.2f ms" % [_gap / 1000.0 / maxi(_gaps, 1), _draw_us / 1000.0 / maxi(_frames, 1)])
	var sum := 0.0
	for x in _all:
		sum += x
	_all.sort()
	_pics.sort()
	print("TICK act %d wave %d, %d cars, %.0f enemies on average: %.1f ms on average, half under %.1f, 95 %% under %.1f, worst %.1f (%d ticks); %.0f fps, 95 %% of pictures under %.0f ms, %.2f steps a picture, game runs at %.0f %% of real time" % [
		Game.run.act + 1, Game.run.wave + 1, Game.cars.all.size(), _foes / maxi(_ticks, 1), sum / maxi(_all.size(), 1), _all[_all.size() / 2], _all[int(_all.size() * 0.95)], _all[_all.size() - 1], _all.size(),
		_frames * 1000.0 / el, _pics[int(_pics.size() * 0.95)], float(_ticks) / _frames, _ticks / 120.0 / (el * 0.001) * 100.0])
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
	var u := Time.get_ticks_usec()
	if _t0 > 0:
		_all.append((u - _t0) * 0.001)
	_t0 = u
	_foes += Game.horde.count()
	if _end > 0:
		_gap += Time.get_ticks_usec() - _end
		_gaps += 1
	elif _draw_from > 0:
		_draw_us += Time.get_ticks_usec() - _draw_from
		_draw_from = 0
	if Game.horde.count() < _want and _ticks % 8 == 0:
		_one_more()
	for r in _phys:
		var t := Time.get_ticks_usec()
		(r[1] as Node).call(&"_physics_process", dt)
		r[2] = int(r[2]) + Time.get_ticks_usec() - t


func _process(dt: float) -> void:
	if not _on:
		return
	_frames += 1
	var u := Time.get_ticks_usec()
	if _t0 > 0:
		_all.append((u - _t0) * 0.001)
		_t0 = 0
	if _pic0 > 0:
		_pics.append((u - _pic0) * 0.001)
	_pic0 = u
	for r in _proc:
		var t := Time.get_ticks_usec()
		(r[1] as Node).call(&"_process", dt)
		r[2] = int(r[2]) + Time.get_ticks_usec() - t


func _one_more() -> void:
	var c: Car = Game.cars.all.values().pick_random()
	var p := Game.horde.spot_near(c.global_position, 20.0, 60.0)
	if p != Vector3.INF:
		Game.horde.spawn(_mix.pick_random(), p)
