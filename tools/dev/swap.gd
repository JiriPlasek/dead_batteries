extends Node
## Four guns on the car and a fifth one won from a boss: which one comes off? Every answer once, with real presses, and
## what happens when there is none. With a window it photographs the screen.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 200 tools/dev/swap.gd
##   tools/dev/run.sh -t 100 tools/dev/swap.gd --shots=1
## GUARDS run/spoils.gd ui/spoils_ui.gd run/build.gd :: -t 200
const OUT := "C:/github/personal/dead_batteries/shots/dev/spoils_swap_%d.jpg"
var bad := 0
var shots := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless"
	if App.has("shots"):
		await _round("a gun on the side", 2)
	else:
		await _round("a gun on the side", 2)
		await _round("the gun I aim", 0)
		await _round("none of them", -1)
		await _round("the clock decides", -9)
		await _round("the evening goes on in the middle of it", -8)
		await _round("there is room", 1, 2)
		await _round("one I already have", 1, 4, true)
	print("SWAP ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


## `answer`: the mount, -1 to leave everything as it is, -9 to wait for the clock, -8 for the next phase to come first.
func _round(words: String, answer: int, have := 4, twice := false) -> void:
	print(words)
	Net.host(false)
	Game.run.start(0)
	Game.horde.calm = true
	await _frames(20)
	var shop: Shop = Game.run.shops[0]
	for id: String in ["staple_gun", "saw_launcher", "boomstick"].slice(0, have - 1):
		shop.give("gun", id)
	var before := _guns()
	_ok(before.size() == have, "%d guns on the car: %s" % [have, before])
	Game.run._go(Run.P.SPOILS, 0, Run.NO_CLOCK)
	await _frames(5)
	var sp := Game.run.spoils
	var id := "saw_launcher" if twice else "the_finger"
	sp.prizes[1].kind = "gun"
	sp.prizes[1].id = id
	sp.dale = -1
	sp.until = Net.now() + 0.2
	var ui := Game.main.spoils
	await _until(func() -> bool: return ui.is_open() and ui._cards.size() > 1, 5.0, "the loot is laid out")
	await _frames(100)
	ui._cards[1].pressed.emit()
	await _frames(10)
	ui._cards[1].pressed.emit()
	await _until(func() -> bool: return sp.state == Spoils.S.SETTLE, 5.0, "the vote is over")
	var cash := Game.run.money_of(0)
	if have < 4 or twice:
		await _frames(30)
		_ok(sp.swap == "" and sp.thinking.is_empty(), "nobody asks")
		_ok(_guns().size() == mini(have + 1, 4) and _guns().has(id), "it is on the car: %s" % [_guns()])
		await _leaves(8.0)
		return
	_ok(sp.swap == id, "it is not on the car yet")
	_ok(_guns() == before, "nothing has come off yet")
	await _until(func() -> bool: return ui._new != null, 6.0, "the question is asked")
	_ok(not Game.driver.active, "the keys belong to the question")
	await _shoot(1.2)
	var want := before.duplicate()
	match answer:
		-9:
			_ok(ui._least > 0, "the clock would take mount %d" % ui._least)
			want[ui._least] = id
			sp.swap_until = Net.now() + 6.0
			await _shoot(0.6)
			await _until(func() -> bool: return sp.swap == "", 8.0, "the clock has decided")
		-8:
			want[shop.least()] = id
			Game.run._go(Run.P.OVER, 0, Run.NO_CLOCK)
			await _frames(10)
		-1:
			# Nobody is in a hurry when there is nobody else.
			await _frames(120 * 12)
			_ok(sp.state == Spoils.S.SETTLE and sp.swap != "", "it waits for me")
			ui._leave.pressed.emit()
		_:
			ui._mine_now[answer].grab_focus()
			await _shoot(0.4)
			ui._mine_now[answer].pressed.emit()
			want[answer] = id
	await _frames(20)
	_ok(_guns() == want, "now on the car: %s" % [_guns()])
	_ok(Game.run.money_of(0) > cash, "Dale has paid $%d" % (Game.run.money_of(0) - cash))
	_ok(Game.my_car().arsenal.guns.size() == 4 if Game.my_car() and "guns" in Game.my_car().arsenal else true, "all four are bolted on")
	await _shoot(0.5)
	if answer != -8:
		await _leaves(8.0)
	else:
		_ok(ui._new == null and not ui.is_open(), "the question is put away")
		Net.leave()
		Game.run.stop()
		await _frames(20)


func _guns() -> Array[String]:
	var out: Array[String] = []
	for m in (Game.cars.builds[0] as Build).guns:
		out.append(m.id)
	return out


func _leaves(secs: float) -> void:
	await _until(func() -> bool: return Game.run.phase != Run.P.SPOILS, secs, "the evening goes on")
	Net.leave()
	Game.run.stop()
	await _frames(20)


func _shoot(after: float) -> void:
	if App.has("shots"):
		await get_tree().create_timer(after, true, false, true).timeout
		await App.shot(OUT % shots)
		shots += 1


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
