extends Node
## Off the edge of the table and back by hand: in a wave, in the shop, while a boss gets up, when he dies, when nobody
## clicks, and when the others are all lying about.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/falls.gd --by-hand
##   tools/dev/run.sh -t 200 tools/dev/falls.gd --by-hand --look [--act=1]     pictures of the table with a fight on it
## GUARDS room/placing.gd run/run.gd arena/cars.gd car/player_driver.gd :: -t 300 --by-hand
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless"
	if App.has("look"):
		await _look(int(App.opt("act", "0")))
	else:
		await _alone()
		await _in_company()
		print("FALLS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _begin(bots: int, act := 0) -> void:
	Game.arena.open(act)
	Net.host(false)
	for i in bots:
		Net.add_bot()
	Game.run.start(act)
	Game.main.menu.visible = false
	Game.main.menu_changed()
	Game.placing.hurry()
	await _until(func() -> bool: return Game.run.phase == Run.P.INTRO and not Game.room.shown, 12.0, "my car is on the table")


func _fall(at := Vector3(247.0, 1.0, 31.0)) -> void:
	Game.my_car().place(Transform3D(Basis.IDENTITY, at))
	await _until(func() -> bool: return Game.placing.holding(0), 1.0, "it fell off and is in my hand")


func _back(secs := 3.0) -> void:
	Game.placing.puts[0].clicked = true
	await _until(func() -> bool: return Game.my_car() != null and not Game.room.shown, secs, "it is back and I am behind it")


func _alone() -> void:
	print("-- alone, in a wave")
	await _begin(0)
	var c := Game.my_car()
	c.build.items["eat_me"] = 1
	c.build.items["manhole"] = 1
	Game.cars.tell_build(0)
	await _frames(5)
	Game.run._go(Run.P.WAVE, 0, 100.0)
	await _frames(240)
	c = Game.my_car()
	c.hp = 90.0
	c.battery = 41.0
	c.arsenal.special_stock = 0
	c.arsenal.special_cool = 9.0
	c.lives_used = 1
	var most := c.max_hp()
	await _fall()
	_ok(Game.cars.all.is_empty() and Game.room.shown and not Game.driver.active, "no car on the table, eyes over the table")
	var p := Game.placing.puts[0]
	_ok(p.spot.distance_to(Vector3(190.0, p.spot.y, 31.0)) < 32.0, "the hand is where it fell off (%s)" % p.spot)
	var had := Game.run.money_of(0)
	Game.run.income(10, 0)
	_ok(Game.run.money_of(0) > had, "coins still count")
	await _frames(300)
	_ok(Game.horde.count() > 0, "the wave goes on without me (%d of them)" % Game.horde.count())
	await _back()
	c = Game.my_car()
	if c == null:
		return
	_ok(absf(c.hp - (90.0 - most * Cars.FALL_COST)) < 1.5, "it cost %.0f of 90 health" % (90.0 - c.hp))
	_ok(c.battery >= 40.0 and c.battery < 75.0, "nitro as it was (%.0f)" % c.battery)
	_ok(c.build.count("eat_me") == 1 and c.build.slams() and is_equal_approx(c.big, c.build.size) and c.big > 1.1, "everything is still bolted on, size %.2f" % c.big)
	_ok(c.lives_used == 1 and (c.arsenal.special_stock == 1 or c.arsenal.special_cool < 7.0), "the special went on charging (%.1f)" % c.arsenal.special_cool)
	_ok(Game.driver.car == c and Game.driver.active and Game.cam.enabled and not Game.cam.locked, "keys and mouse are mine again")
	_ok(Game.main.hud.visible, "and I can see how I am doing")

	print("-- nobody clicks")
	await _fall(Vector3(-20.0, 1.0, -246.0))
	await _until(func() -> bool: return Game.my_car() != null, Run.PICK_SECS + 2.0, "it is put down for me")
	await _until(func() -> bool: return not Game.room.shown, 3.0, "and I am behind it")

	print("-- the wave ends while I hold it")
	await _fall()
	Game.run._go(Run.P.SHOP, 0, 600.0)
	await _frames(30)
	_ok(not Game.main.shop.is_open(), "no shop without a car")
	await _back()
	await _until(func() -> bool: return Game.main.shop.is_open(), 6.0, "the shop opens once I am back")
	var sh: Shop = Game.run.shops[0]
	var before := sh.offers.map(func(o: Shop.Offer) -> String: return o.id)
	Game.main.shop.shut()
	await _frames(5)
	await _fall()
	await _back()
	await _frames(60)
	_ok(sh.offers.map(func(o: Shop.Offer) -> String: return o.id) == before, "nobody gets new offers for driving off the table")
	_ok(not Game.main.shop.is_open(), "and the counter does not open again by itself")

	print("-- the boss gets up while I hold it")
	await _fall()
	Game.run._go(Run.P.RISE, 3, Game.boss.wake_secs())
	await _until(func() -> bool: return Game.my_car() != null and not Game.room.shown, 1.0, "it is down at once and I can see him")
	_ok(Game.cam.locked, "he has the camera")
	await _until(func() -> bool: return Game.run.phase == Run.P.BOSS, 30.0, "he is up")
	await _frames(20)
	_ok(Game.driver.active and Game.cam.enabled and not Game.cam.locked, "keys and mouse are mine again")
	Game.my_car().safe = 1e9

	print("-- the boss dies while I hold it")
	await _fall()
	await _frames(120)
	Game.run.boss_died()
	await _until(func() -> bool: return Game.my_car() != null, 1.0, "it is down at once")
	await _until(func() -> bool: return Game.main.spoils.is_open(), 20.0, "the loot is laid out")
	await _frames(30)
	_ok(not Game.room.shown and not Game.driver.active, "the keys belong to the loot")
	Net.leave()
	Game.run.stop()
	await _frames(30)


func _in_company() -> void:
	print("-- the others are down")
	await _begin(1)
	Game.run._go(Run.P.WAVE, 0, 100.0)
	await _frames(60)
	Game.run.spares = 0
	await _until(func() -> bool: return Game.cars.get_car(1) != null, 20.0, "the bot has put its car down")
	await _fall()
	Game.cars.get_car(1).safe = 0.0
	for i in 2:                               # One blow never takes all of it.
		Game.cars.hurt(1, 1e6, Vector3.ZERO, "wall")
	await _frames(60)
	_ok(not Game.cars.get_car(1).alive, "the bot is down")
	await _frames(400)
	_ok(Game.run.phase == Run.P.WAVE, "as long as I have mine in my hand it is not over")
	await _back()
	_ok(Game.run.phase == Run.P.WAVE, "still not")
	Game.my_car().safe = 0.0
	for i in 2:
		Game.cars.hurt(0, 1e6, Vector3.ZERO, "wall")
	await _until(func() -> bool: return Game.run.phase == Run.P.OVER, 5.0, "now it is")
	Net.leave()
	Game.run.stop()
	await _frames(30)


# --- Pictures -------------------------------------------------------------------------------------------------------------------

func _look(act: int) -> void:
	await _begin(2, act)
	Game.run._go(Run.P.WAVE, 2 + act * 4, 100.0)
	for i in 70:
		await _frames(12)
		if Game.horde.count() < 60:
			var at := Vector3(randf_range(120.0, 185.0), 0.0, randf_range(-20.0, 80.0))
			var spot := Game.horde.spot_near(at, 0.0, 20.0)
			if spot != Vector3.INF:
				Game.horde.spawn(Game.run.director._pool[randi() % Game.run.director._pool.size()].id, spot)
	await _fall()
	await _frames(100)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/falls_%d_a.png" % act)
	await _frames(120)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/falls_%d_b.png" % act)
	Game.placing.puts[0].clicked = true
	await _frames(20)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/falls_%d_c.png" % act)
	await _frames(200)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/falls_%d_d.png" % act)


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
