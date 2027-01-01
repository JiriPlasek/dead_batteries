extends Node
## Does the car listen when it should? Goes from the shop into a boss's entrance and on, the way it happens in a run, and
## looks after every change of phase whether the keys and the mouse still reach the car and the camera.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 200 tools/dev/hands.gd
## GUARDS run/run.gd car/player_driver.gd car/car_input.gd car/chase_cam.gd main.gd :: -t 200
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless"
	for act in Content.ACTS_BUILT:
		await _act(act)
	print("HANDS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _act(act: int) -> void:
	Game.arena.open(act)
	Net.host(false)
	Game.run.start(act)
	Game.horde.calm = true
	await _frames(30)
	var me := Game.my_car()
	_ok(me != null, "act %d: I have a car" % (act + 1))
	if me == null:
		return
	me.safe = 1e9
	Game.run._go(Run.P.WAVE, Run.WAVES - 1, 2.0)
	# Nobody goes home when the bell rings, so somebody has to see to it that they are all dead.
	await _until(func() -> bool:
		if Game.run.left() <= 0.0 and Game.run.phase == Run.P.WAVE:
			Game.horde.wipe()
		return Game.main.shop.is_open(), 20.0, "the shop is open")
	_ok(not Game.driver.active, "the keys belong to the shop")
	Game.run._go(Run.P.RISE, Run.WAVES - 1, Game.boss.wake_secs() if Game.boss else 5.0)
	await _frames(10)
	_ok(not Game.main.shop.is_open(), "it closes when the boss gets up")
	await _until(func() -> bool: return Game.run.phase == Run.P.BOSS, 60.0, "the boss is up")
	await _frames(20)
	_ok(Game.driver.active, "the car listens to the keys again")
	_ok(Game.cam.enabled and not Game.cam.locked, "the camera listens to the mouse again")
	Game.run.boss_died()
	await _until(func() -> bool: return Game.main.spoils.is_open(), 30.0, "the loot is laid out")
	_ok(not Game.driver.active, "the keys belong to the loot")
	Net.leave()
	Game.run.stop()
	await _frames(30)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _until(what: Callable, secs: float, words: String) -> void:
	var t := 0.0
	while not what.call() and t < secs:
		await get_tree().physics_frame
		t += 1.0 / 120.0
	_ok(bool(what.call()), "%s (%.1f s)" % [words, t])


func _ok(good: bool, words: String) -> void:
	if not good:
		bad += 1
	print(("  ok   " if good else "  BAD  ") + words)
