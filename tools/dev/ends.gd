extends Node
## What comes after the last boss, after a defeat in the second act, and what if somebody turns up while the table changes.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 900 tools/dev/ends.gd --by-hand
## GUARDS run/run.gd room/scene_change.gd room/finale.gd main.gd :: -t 560 --by-hand
var run: Run
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(5)
	Net.by_steps = DisplayServer.get_name() == "headless"
	Net.host(false)
	Net.add_bot()
	run = Game.run

	print("-- act 1, boss dead, a bot turns up while the table changes")
	run.start(0)
	await _until(func() -> bool: return Game.my_car() != null, 40.0, "first cars")
	_give(0, "boomstick")
	print("   on my car: ", Game.cars.builds[0].pack())
	await _boss_dies()
	await _until(func() -> bool: return run.phase == Run.P.CHANGE, 90.0, "the table changes")
	await _secs(1.5)
	var late := Net.add_bot()
	print("   bot %d came during phase %d" % [late, run.phase])
	await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 60.0, "act 2 begins")
	_is("act", run.act, 1)
	_is("stage", run.stage, 1)
	_is("map", Game.arena.map.id, "area")
	_is("wave", run.wave, Run.WAVES)
	await _secs(1.0)
	_is("cars", Game.cars.all.size(), 3)
	print("   on my car: ", Game.cars.builds[0].pack())
	_is("the late bot has a car", Game.cars.all.has(late), true)
	_is("my boomstick came along", Game.cars.builds[0].has_gun("boomstick"), true)
	_is("everybody has a bot at the wheel", run.bots.size(), 2)

	print("-- act 2, boss dead, going on")
	await _boss_dies()
	await _until(func() -> bool: return run.phase == Run.P.OVER, 120.0, "results")
	_is("won", run.won, true)
	await _secs(2.0)
	run.go_on()
	await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 90.0, "Arizona again")
	_is("act", run.act, 0)
	_is("stage", run.stage, 2)
	_is("map", Game.arena.map.id, "desert")
	_is("wave", run.wave, 2 * Run.WAVES)
	_is("boss is back", Game.boss != null and not Game.boss.dead, true)
	_is("my boomstick came along", Game.cars.builds[0].has_gun("boomstick"), true)
	await _until(func() -> bool: return run.phase == Run.P.WAVE, 40.0, "first wave")
	await _secs(6.0)
	print("   %d enemies after six seconds, at most %d" % [Game.horde.count(), run.director.ceiling()])
	_is("there are enemies", Game.horde.count() > 0, true)

	print("-- everybody dies, back to the lobby")
	await _all_die()
	_is("won", run.won, false)
	run.to_lobby()
	await _until(func() -> bool: return run.phase == Run.P.IDLE, 20.0, "lobby")
	await _secs(1.0)
	_is("cars gone", Game.cars.all.size(), 0)

	print("-- straight into act 2, defeat there, again from the start")
	run.start(1)
	run.stage = 1
	await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 60.0, "act 2")
	_is("map", Game.arena.map.id, "area")
	await _until(func() -> bool: return run.phase == Run.P.WAVE, 40.0, "first wave")
	await _secs(3.0)
	await _all_die()
	run.to_lobby()
	await _until(func() -> bool: return run.phase == Run.P.IDLE, 20.0, "lobby")
	await _secs(2.0)
	print("   on the table in the lobby: %s, act 1 ready: %s" % [Game.arena.map.id, Game.arena.prepared(0)])
	var t := Time.get_ticks_msec()
	run.start(0)
	await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 60.0, "act 1 again")
	print("   that took %.1f s of real time" % ((Time.get_ticks_msec() - t) * 0.001))
	_is("act", run.act, 0)
	_is("stage", run.stage, 0)
	_is("map", Game.arena.map.id, "desert")
	_is("wave", run.wave, 0)
	_is("money", run.money_of(0), 0)
	_is("guns", Game.cars.builds[0].guns.filter(func(m: Variant) -> bool: return m != null).size(), 1)
	_is("spare batteries", run.spares, Difficulty.spares())
	print("ENDS %d bad" % bad)
	get_tree().quit()


func _boss_dies() -> void:
	run._go(Run.P.RISE, run.stage * Run.WAVES + 3, 0.05)
	await _until(func() -> bool: return run.phase == Run.P.BOSS, 20.0, "the boss is up")
	Game.driver.car = null
	await _secs(1.0)
	Game.boss.hp = 0.0
	Game.boss._check()
	await _until(func() -> bool: return run.phase == Run.P.SPOILS, 60.0, "loot")
	await _until(func() -> bool: return run.spoils.state == Spoils.S.VOTE, 60.0, "the vote")
	for k: int in Net.players:
		run.spoils._vote(k, (k + 1) % run.spoils.prizes.size() if run.spoils.dale == k % run.spoils.prizes.size() else k % run.spoils.prizes.size(), true)
	run.spoils._bots.clear()
	await _until(func() -> bool:
		if run.spoils.state == Spoils.S.FIGHT:
			for x: Fighter in Game.fight.all.values():
				if x.bot == null:
					x.bot = FightBot.new(x, 0.6, 0.5)
		return run.phase != Run.P.SPOILS, 200.0, "everybody has their share")


func _all_die() -> void:
	for k in 4:
		for s: int in Game.cars.all.keys():
			if Game.cars.all[s].alive:
				Game.cars.all[s].safe = 0.0
				for i in 2:                               # One blow never takes all of it.
					Game.cars.hurt(s, 9999.0, Vector3.ZERO, "test", Vector3.ZERO)
		await _secs(2.5)
		if run.phase == Run.P.OVER:
			break
	await _until(func() -> bool: return run.phase == Run.P.OVER, 30.0, "defeat")


func _give(slot: int, gun: String) -> void:
	var b := Game.cars.builds[slot]
	b.add_gun(gun, b.slot_for_gun(gun))
	b.recompute()
	Game.cars.tell_build(slot)


func _is(what: String, got: Variant, want: Variant) -> void:
	var ok := str(got) == str(want)
	if not ok:
		bad += 1
	print("   %s %s: %s%s" % ["ok " if ok else "BAD", what, got, "" if ok else ", should be %s" % want])


func _until(there: Callable, secs: float, what: String) -> void:
	var t := Net.now()
	while not there.call():
		if run.phase == Run.P.PLACE and Game.placing.puts.has(0):
			Game.placing.puts[0].clicked = true
		if Net.now() - t > secs:
			bad += 1
			print("   BAD %s: not after %.0f s, phase %d" % [what, secs, run.phase])
			return
		await get_tree().physics_frame
	print("   %s after %.1f s" % [what, Net.now() - t])


func _secs(s: float) -> void:
	var t := Net.now()
	while Net.now() - t < s:
		await get_tree().physics_frame
