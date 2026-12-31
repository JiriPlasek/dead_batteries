extends Node
## Beaten in the second act, and straight on again: the first map has to be built once more. How long does that hold
## people up, depending on how quickly they press the button? Needs a real picture, headless runs build nothing ahead.
##   tools/dev/run.sh -t 300 tools/dev/again.gd --by-hand [--act=1]
const WAITS: Array[float] = [0.6, 3.0, 8.0]
var run: Run
var _stalls: Node
var _doing := "start"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(4)
	_stalls = (load("C:/github/personal/dead_batteries/tools/dev/stalls.gd") as GDScript).new() as Node
	_stalls.set(&"over", 150.0)
	_stalls.set(&"note", func() -> String: return _doing)
	add_child(_stalls)
	Net.host(false)
	run = Game.run
	for wait in WAITS:
		_doing = "getting into act 2"
		run.start(1)
		await _until(func() -> bool: return run.phase == Run.P.WAVE and Game.my_car() != null, 90.0)
		await _secs(3.0)
		_doing = "dying"
		for t in 400:
			run.spares = 0
			for s: int in Game.cars.all:
				var c: Car = Game.cars.all[s]
				if c.alive:
					c.safe = 0.0
					Game.cars.hurt(s, 9999.0, c.global_position + Vector3.UP, "test")
			if run.phase == Run.P.OVER:
				break
			await _secs(0.1)
		_doing = "results"
		await _secs(wait)
		print("-- again %.1f s after the defeat, act 1 ready: %s" % [wait, Game.arena.prepared(0)])
		_doing = "again"
		var t0 := Time.get_ticks_msec()
		run.start(0)
		var t1 := Time.get_ticks_msec()
		await get_tree().process_frame
		await get_tree().process_frame
		print("   the call took %d ms, the second picture after %d ms" % [t1 - t0, Time.get_ticks_msec() - t0])
		await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 60.0)
		print("   cars on the table after %d ms" % (Time.get_ticks_msec() - t0))
		await _secs(3.0)
	print("AGAIN done")
	get_tree().quit()


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _until(what: Callable, longest: float) -> void:
	var t := Time.get_ticks_msec()
	while not what.call():
		if Time.get_ticks_msec() - t > longest * 1000.0:
			print("   NOT in %d s: phase %d" % [int(longest), run.phase])
			return
		await get_tree().process_frame
