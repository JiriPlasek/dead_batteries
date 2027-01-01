extends Node
## Holds every car to its card. What stands there under "Always" has to happen, as much and as often as it says: the numbers this
## test expects are read from the card. The things from the shop that heal are in it too.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/promises.gd [--only=repo,mr_drippy,sprinkler,…]
## For friends at other computers: promises_net.sh.
## GUARDS car/habits.gd car/car.gd arena/cars.gd core/content.gd run/build.gd :: -t 560

var bad := 0
var me: Car
var friend: Car
var far: Car
var at := Vector3.ZERO


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(5)
	Net.by_steps = true
	Net.host(false)
	Net.add_bot()
	Net.add_bot()
	Game.run.start(0)
	await _secs(0.5)
	Game.driver.car = null
	at = Game.my_car().global_position
	var parts: Dictionary[String, Callable] = {"repo": _repo, "widowmaker": _widowmaker, "fat_tony": _fat_tony, "mr_drippy": _mr_drippy, "last_ride": _last_ride,
		"low_life": _low_life, "sprinkler": _sprinkler, "tea": _tea, "petrol": _petrol}
	for id in Content.car_ids():
		_ok(parts.has(id), "%s is in this test" % Content.cars[id].name)
	for part in parts:
		if not App.has("only") or part in App.opt("only", "").split(","):
			print("-- %s%s" % [part, ": " + Content.words(Content.cars[part].passive) if Content.cars.has(part) else ""])
			await parts[part].call()
	print("PROMISES ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _ok(good: bool, what: String) -> void:
	print("  %s %s" % ["ok  " if good else "BAD ", what])
	if not good:
		bad += 1


func _secs(t: float) -> void:
	for i in roundi(t * 120.0):
		await get_tree().physics_frame


## The n-th number that looks like this on the card of a car, or `none`.
static func _says(id: String, like: String, none := 0.0) -> float:
	var r := RegEx.new()
	r.compile(like)
	var m := r.search(Content.cars[id].passive)
	return float(m.get_string(1)) if m else none


## Me and two others, in the cars they are asked for, and a wave that is a long way off.
func _sit(mine: String, theirs := "repo", near := 10.0, crowd := 9) -> void:
	var run := Game.run
	run._go(Run.P.WAVE, 1, 900.0)
	run.set_physics_process(false)
	Game.horde.wipe()
	await _secs(0.2)
	me = Game.cars.spawn(0, Build.start(mine), _place(0.0))
	friend = Game.cars.spawn(1, Build.start(theirs), _place(near))
	far = Game.cars.spawn(2, Build.start(theirs), _place(60.0))
	for b in get_tree().root.find_children("*", "BotDriver", true, false):
		(b as BotDriver).car = null
		b.process_mode = Node.PROCESS_MODE_DISABLED
	Game.horde.calm = false
	while Game.horde.count() < crowd:
		var p := Game.horde.spot_near(at, 150.0, 190.0)
		if p.is_finite():
			Game.horde.spawn("shambler", p, false)
		await get_tree().physics_frame
	await _secs(0.4)
	for c: Car in [me, friend, far]:
		c.safe = 99.0
		c.control.clear()


func _place(off: float) -> Transform3D:
	var p := at + Vector3(off, 0.0, 0.0)
	p.y = Game.ground(p) + 0.5
	return Transform3D(Basis.IDENTITY, p)


## A piece of a fight in which everybody stays where they are, and nobody is running away. Or everybody is: whoever cannot be
## hurt is not counted as running, so they can be for as long as that takes.
func _fight(secs: float, flat := false) -> void:
	for c: Car in [me, friend, far]:
		c.safe = 0.0 if flat else 99.0
	for i in roundi(secs * 120.0):
		for s in 3:
			Game.run.nerve.quiet[s] = 99.0 if flat else 0.0
		Game.run.nerve.watch(1.0 / 120.0)
		Game.run.habits.watch()
		for f: Foe in Game.horde.list:
			f.state = Foe.S.DOWN
			f.t = 1.0
		await get_tree().physics_frame


func _half() -> Array[float]:
	var out: Array[float] = []
	for c: Car in [me, friend, far]:
		c.hp = c.max_hp() * 0.5
		out.append(c.hp)
	return out


## What it has won, in health.
func _won(c: Car, had: float) -> float:
	return c.hp - had


## What it has to be after so many seconds. The first half second may be from before: nobody watches while things are put in place.
func _near(got: float, rate: float, secs: float) -> bool:
	return absf(got - rate * secs) <= rate * 0.55 + 0.01


func _mr_drippy() -> void:
	await _sit("mr_drippy")
	var reach := _says("mr_drippy", "\\{(\\d+)m\\}", 18.0)
	var aid := _says("mr_drippy", "heal ([\\d.]+) health a second")
	var own := _says("mr_drippy", "itself ([\\d.]+)")
	_ok(aid > 0.0 and own > 0.0, "the card says %.1f a second, and %.1f for the van" % [aid, own])
	var had := _half()
	await _fight(30.0)
	_ok(_near(_won(friend, had[1]), aid, 30.0), "a friend ten metres away: %+.1f in 30 s" % _won(friend, had[1]))
	_ok(_won(far, had[2]) == 0.0, "sixty metres away: %+.1f" % _won(far, had[2]))
	_ok(_near(_won(me, had[0]), own, 30.0), "the van itself: %+.1f" % _won(me, had[0]))
	for off: float in [reach - 0.6, reach + 0.8]:
		friend.place(_place(off))
		await _secs(0.3)
		had = _half()
		await _fight(5.0)
		_ok((_won(friend, had[1]) > 0.0) == (off < reach), "%.1f m from the van: %+.1f" % [friend.global_position.distance_to(me.global_position), _won(friend, had[1])])
	friend.place(_place(10.0))
	await _secs(0.3)
	var lights := me.find_children("HealLight", "", true, false)
	_ok(lights.size() == 1, "there is a light round the van")
	if lights.size() == 1:
		await _fight(1.0)
		var light := lights[0] as HealLight
		_ok(light.shown() > 0.5, "it is on (%.2f)" % light.shown())
		_ok(absf(light.reaches() - reach) < 0.01, "and as wide as it says, %.1f m" % light.reaches())
	# Always means always.
	had = _half()
	await _fight(10.0, true)
	_ok(friend.going_flat and _near(_won(friend, had[1]), aid, 10.0), "while they are running away: %+.1f in 10 s" % _won(friend, had[1]))
	Game.horde.wipe()
	had = _half()
	await _fight(10.0)
	_ok(Game.horde.count() == 0 and _near(_won(friend, had[1]), aid, 10.0), "with nobody else on the table: %+.1f" % _won(friend, had[1]))
	# Two vans do not do twice as much.
	far = Game.cars.spawn(2, Build.start("mr_drippy"), _place(-8.0))
	await _secs(0.3)
	had = _half()
	await _fight(30.0)
	_ok(_near(_won(friend, had[1]), aid, 30.0), "two vans: %+.1f in 30 s, the same" % _won(friend, had[1]))
	_ok(_near(_won(me, had[0]), aid, 30.0), "and each is a friend of the other: %+.1f" % _won(me, had[0]))
	Game.run._go(Run.P.SHOP, 1, 900.0)
	had = _half()
	await _fight(10.0)
	_ok(_near(_won(friend, had[1]), aid, 10.0), "while everybody is in the shop: %+.1f in 10 s" % _won(friend, had[1]))
	_ok(lights.size() != 1 or (lights[0] as HealLight).shown() > 0.5, "and the light is on")
	me.alive = false
	far.alive = false
	had = _half()
	await _fight(5.0)
	_ok(_won(friend, had[1]) == 0.0, "dead vans do not heal anybody")
	_ok(lights.size() != 1 or (lights[0] as HealLight).shown() < 0.01, "and their light is out")
	me.alive = true
	far.alive = true
	friend.hp = friend.max_hp() - 0.5
	await _fight(4.0)
	_ok(absf(friend.hp - friend.max_hp()) < 0.001, "nobody gets more than full (%.2f of %.2f)" % [friend.hp, friend.max_hp()])


func _last_ride() -> void:
	await _sit("last_ride")
	var n := roundi(_says("last_ride", "Every (\\d+)", 25.0))
	var gun := me.arsenal
	me.control.aim = me.global_position - me.global_basis.z * 20.0
	await _press(me)
	_ok(gun.special_stock == 0, "the special has been used")
	await _press(me)
	var cool := gun.special_cool
	_ok(gun.special_stock == 0 and cool > 5.0, "and has to charge (%.1f s)" % cool)
	gun.special_cool = 500.0
	await _kill(n - 1, me)
	var used := await _uses(me)
	_ok(used == 0, "%d kills: nothing yet" % (n - 1))
	await _kill(1, me)
	used = await _uses(me)
	_ok(used == 1, "%d kills: the next one is free, although it has not charged" % n)
	_ok(gun.special_stock == 0 and gun.special_cool > 400.0, "and that has not cost anything")
	used = await _uses(me)
	_ok(used == 0, "once")
	gun.special_stock = 1
	await _kill(n, me)
	used = await _uses(me)
	_ok(used == 1 and gun.special_stock == 1, "with one in stock the free one goes first (%d left)" % gun.special_stock)
	friend.arsenal.special_stock = 0
	friend.arsenal.special_cool = 500.0
	await _kill(n, friend)
	used = await _uses(friend)
	_ok(used == 0, "nobody else gets that")


func _press(c: Car) -> void:
	c.control.special_pressed = true
	await _secs(0.1)


## How many specials go off when somebody presses once.
func _uses(c: Car) -> int:
	var n: Array[int] = [0]
	var haste := c.build._fx.get("special_haste", 0.0) as float
	c.build._fx["special_haste"] = 0.3
	c.arsenal.haste = 0.0
	await _press(c)
	if c.arsenal.haste > 3.0:
		n[0] += 1
	c.build._fx["special_haste"] = haste
	await _secs(0.3)
	return n[0]


func _kill(n: int, c: Car) -> void:
	var left := n
	while left > 0:
		var who: Array[Foe] = []
		while who.size() < mini(left, 30):
			var p := Game.horde.spot_near(at, 60.0, 110.0)
			if p.is_finite():
				who.append(Game.horde.spawn("shambler", p, false))
		await _secs(0.15)
		for f in who:
			Game.horde.hit(f, 15000.0, 0, Vector3.UP, 1.0, c.slot)
		left -= who.size()
		await _secs(0.3)


func _low_life() -> void:
	await _sit("low_life")
	for id: String in ["low_life", "repo"]:
		me = Game.cars.spawn(0, Build.start(id), _place(0.0))
		await _secs(0.5)
		me.safe = 99.0
		var jumps: Array[String] = []
		var heard := func(kind: String) -> void: jumps.append(kind)
		me.jumped.connect(heard)
		for i in 4:
			me.control.jump = true
			me.control.jump_pressed = true
			await _secs(0.08)
			me.control.jump = false
			await _secs(0.16)
		me.jumped.disconnect(heard)
		_ok(jumps.size() == (3 if id == "low_life" else 2), "%s jumps %d times" % [id, jumps.size()])
		await _secs(2.5)
		# A flip forwards, and a whole turn on the way down from somewhere high. Standing about fills the battery too: that is taken off.
		var idle := await _gains(func() -> void: await _secs(2.2))
		var flip := await _gains(func() -> void:
			me.control.jump = true
			me.control.jump_pressed = true
			await _secs(0.08)
			me.control.jump = false
			await _secs(0.1)
			me.control.pitch = -1.0
			me.control.throttle = 1.0
			me.control.jump = true
			me.control.jump_pressed = true
			await _secs(0.05)
			me.control.clear()
			await _secs(1.97))
		await _back()
		var up := _place(0.0)
		var turned: Array[float] = [0.0]
		var spin := await _gains(func() -> void:
			me.place(Transform3D(up.basis, up.origin + Vector3.UP * 26.0))
			for i in 264:
				me.control.yaw = 1.0 if turned[0] < TAU * 0.9 else 0.0
				await get_tree().physics_frame
				turned[0] += absf(me.angular_velocity.y) / 120.0 if me.air_time > 0.05 else 0.0)
		print("       %s: standing %+.1f, a flip %+.1f, %.2f turns in the air %+.1f" % [id, idle, flip, turned[0] / TAU, spin])
		if id == "low_life":
			_ok(flip > idle + 4.0, "a flip charges the battery")
			_ok(turned[0] > TAU * 0.9 and spin > idle + 6.0, "and so does a whole turn in the air")
		else:
			_ok(flip < idle + 1.0 and spin < idle + 1.0, "not for other cars")
		await _back()


func _back() -> void:
	me.control.clear()
	me.place(_place(0.0))
	await _secs(0.6)


func _gains(what: Callable) -> float:
	me.battery = me.build.battery * 0.3
	var had := me.battery
	for s in 3:
		Game.run.nerve.quiet[s] = 0.0
	me.going_flat = false
	await what.call()
	return me.battery - had


func _repo() -> void:
	var more := 1.0 + _says("repo", "(\\d+)%") / 100.0
	await _sit("repo", "widowmaker")
	_ok(more > 1.0, "the card says x%.2f" % more)
	var paid: Array[float] = [0.0, 0.0]
	for round_ in 2:
		for i in 2:
			Game.loot.clear()
			for k in 20:
				var who: Array[Foe] = []
				while who.size() < 2:
					var p := Game.horde.spot_near(at, 110.0, 160.0)
					if p.is_finite():
						who.append(Game.horde.spawn("sheriff", p, true))
				await _secs(0.12)
				for f in who:
					Game.horde.hit(f, 15000.0, 0, Vector3.UP, 1.0, i)
					Game.horde.hit(f, 15000.0, 0, Vector3.UP, 1.0, i)
				await _secs(0.25)
				for d: Loot.Drop in Game.loot.drops.values():
					if d.kind == Loot.Kind.COIN:
						paid[i] += d.value
				Game.loot.clear()
	_ok(absf(paid[0] / maxf(paid[1], 1.0) - more) < 0.06, "elites: $%.0f for The Repo, $%.0f for somebody else, x%.2f" % [paid[0], paid[1], paid[0] / maxf(paid[1], 1.0)])
	if Content.cars["repo"].passive.to_lower().contains("boss"):
		for act in 2:
			Game.run.stop()
			Game.cars.clear()
			Game.run.start(act)
			await _secs(0.5)
			await _sit("repo", "widowmaker")
			var boss := Game.boss
			var with_: float = boss.call("_pay")
			me = Game.cars.spawn(0, Build.start("widowmaker"), _place(0.0))
			var without: float = boss.call("_pay")
			_ok(absf(with_ / without - more) < 0.01, "%s pays x%.2f with a Repo at the table" % [boss.get_script().get_global_name(), with_ / without])
		Game.run.stop()
		Game.cars.clear()
		Game.run.start(0)
		await _secs(0.5)


func _widowmaker() -> void:
	var more := 1.0 + _says("widowmaker", "(\\d+)%") / 100.0
	await _sit("widowmaker")
	var f := Game.horde.list[0]
	var low := Perks.power(me, f, 0)
	me.place(Transform3D(Basis.IDENTITY, _place(0.0).origin + Vector3.UP * 12.0))
	await _secs(0.4)
	var high := Perks.power(me, f, 0)
	_ok(absf(high / low - more) < 0.001, "in the air every hit does x%.2f" % (high / low))
	var best := Content.car_ids().filter(func(id: String) -> bool: return Content.cars[id].air >= Content.cars["widowmaker"].air)
	_ok(best == ["widowmaker"], "nobody else turns as well up there %s" % [best])


func _fat_tony() -> void:
	await _sit("fat_tony")
	_ok(is_equal_approx(me.build.ram, 2.0 * friend.build.ram), "rams for x%.1f" % (me.build.ram / friend.build.ram))
	var went: Array[float] = []
	for c: Car in [me, friend]:
		c.shove(Vector3.RIGHT * 10.0)
		await _secs(0.03)
		went.append(c.linear_velocity.length())
	_ok(went[0] < went[1] * 0.8, "the same shove: %.1f m/s, %.1f for The Repo" % [went[0], went[1]])
	var heavy := Content.car_ids().filter(func(id: String) -> bool: return Content.cars[id].mass >= Content.cars["fat_tony"].mass)
	_ok(heavy == ["fat_tony"], "nobody is heavier %s" % [heavy])


func _give(c: Car, id: String, n := 1) -> bool:
	if not Content.items.has(id):
		_ok(false, "%s is not for sale" % id)
		return false
	c.build.items[id] = n
	c.build.recompute()
	print("       %s: %s %s" % [Content.items[id].name, Content.words(Content.items[id].text), Build.again(id, n)])
	return true


func _sprinkler() -> void:
	await _sit("repo")
	if not _give(me, "sprinkler"):
		return
	var had := _half()
	await _kill(9, me)
	var mine := me.hp - had[0]
	_ok(mine > 0.5 and mine < 4.0, "nine kills: %+.1f for me" % mine)
	_ok(absf(friend.hp - had[1] - mine) < 0.01, "%+.1f for a friend next to me" % (friend.hp - had[1]))
	_ok(far.hp == had[2], "%+.1f for one sixty metres away" % (far.hp - had[2]))


func _tea() -> void:
	await _sit("repo")
	if not _give(me, "tea"):
		return
	var want := float(Content.items["tea"].mods["brew"])
	_ok(Content.items["tea"].text.contains("%.1f health a second" % want), "the card says so: %s" % Content.items["tea"].text)
	var had := _half()
	await _fight(60.0)
	_ok(_near(_won(me, had[0]), want, 60.0), "a minute of fighting: %+.1f" % _won(me, had[0]))
	_ok(_won(friend, had[1]) == 0.0, "nothing for anybody else")
	had = _half()
	await _fight(15.0, true)
	_ok(me.going_flat and _near(_won(me, had[0]), want, 15.0), "the same while running away: %+.1f in 15 s" % _won(me, had[0]))
	Game.run._go(Run.P.SHOP, 1, 900.0)
	had = _half()
	await _fight(15.0)
	_ok(_near(_won(me, had[0]), want, 15.0), "and in the shop: %+.1f" % _won(me, had[0]))
	_give(me, "tea", 2)
	had = _half()
	await _fight(15.0)
	_ok(_near(_won(me, had[0]), want * 2.0, 15.0), "two pots, twice as much: %+.1f" % _won(me, had[0]))


func _petrol() -> void:
	await _sit("repo")
	if not _give(me, "petrol"):
		return
	var want := float(Content.items["petrol"].mods["siphon"])
	_ok(Content.items["petrol"].text.contains("heals %d, at most once every %d seconds" % [roundi(want), roundi(Habits.GULP)]), "the card says so: %s" % Content.items["petrol"].text)
	var f := Game.horde.list[0]
	f.max_hp = 1e9
	f.hp = 1e9
	var had := _half()
	# Hitting somebody all the time, for twenty seconds.
	for i in 240:
		Arsenal.strike(0, f, 1.0, 0, Vector3.UP, 0.0)
		await _secs(1.0 / 12.0)
	var got := _won(me, had[0])
	_ok(absf(got / want - 20.0 / Habits.GULP) <= 1.0, "twenty seconds of hitting somebody: %+.1f, %.0f each time" % [got, want])
	had = _half()
	await _secs(6.0)
	_ok(_won(me, had[0]) == 0.0, "nothing without hitting anybody")
	had = _half()
	Arsenal.strike(0, f, 1.0, Foe.DOT, Vector3.UP, 0.0)
	_ok(_won(me, had[0]) == 0.0, "what goes on burning does not count")
