extends Node
## The rules that came with the three settings, one after the other: a wave ends when they are dead, whoever runs away goes flat,
## whoever drives in circles is shot at where the circle goes, going down leaves a dent, no single blow kills a healthy car, and
## a boss loses his patience, and the book is kept.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/hard.gd [--level=norm] [--act=0]
##       [--only=bell,flat,circles,blows,temper,book] [--trace]      (trace: how the car in the circle drives)
## GUARDS run/difficulty.gd run/director.gd enemies/horde.gd enemies/foe.gd enemies/boss.gd arena/cars.gd :: -t 400
var bad := 0
var me: Car


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	Net.by_steps = true
	Net.host(false)
	_ok(Difficulty.now == Difficulty.index_of(App.opt("level", "norm")), "the table plays %s" % Difficulty.at().name)
	var d := Career.of(Difficulty.at().id)
	d["runs"] = 3
	d["wins"] = 0
	d["best"] = 1
	d["fast"] = 0
	_lessons()
	Game.run.start(int(App.opt("act", "0")))
	await _secs(0.5)
	_hands_off()
	var parts: Dictionary[String, Callable] = {"bell": _bell, "flat": _flat, "circles": _circles, "blows": _blows, "book": _book, "temper": _temper}
	for part in parts:
		if not App.has("only") or part in App.opt("only", "").split(","):
			await parts[part].call()
	print("HARD ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


## Whatever can take a car apart has a name and a hint, and both fit on the screen.
func _lessons() -> void:
	print("-- what one can learn")
	var all: Array[String] = []
	for e in Content.enemy_list:
		if e.act < Content.ACTS_BUILT:
			all.append(e.id)
	for cause: String in Content.CULPRITS:
		all.append(cause)
	var none := all.filter(func(c: String) -> bool: return Content.lesson(c) == "")
	_ok(none.is_empty(), "%d ways to go, and a hint for every one of them %s" % [all.size(), none if none else ""])
	var long := all.filter(func(c: String) -> bool: return Look.hand.get_string_size(Content.lesson(c), HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x > 1500.0)
	_ok(long.is_empty(), "none of them is too long for one line %s" % [long if long else ""])
	var s := Autopsy.shares({"gunhand": 50.0, "wall": 20.0, "sheriff": 15.0, "coyote": 10.0, "bait": 5.0}, 4)
	_ok(s.size() == 4 and s[0][0] == "Gunhand" and absf(float(s[0][1]) - 0.5) < 0.001 and s[3][0] == "The rest" and absf(float(s[3][1]) - 0.15) < 0.001, "the shares add up: %s" % [s])


## Nobody drives: the car does what the test says.
func _hands_off() -> void:
	me = Game.my_car()
	Game.driver.car = null
	me.control.clear()


func _bell() -> void:
	print("-- the bell")
	var run := Game.run
	run._go(Run.P.WAVE, 0, 1.5)
	await _secs(1.0)
	me.safe = 99.0
	# Twelve of them at the other end of the table, three of which cannot walk.
	for i in 12:
		var p := Game.horde.spot_near(me.global_position, 150.0, 190.0)
		Game.horde.spawn(["shambler", "gunhand", "sprinter", "buzzard"][i % 4], p)
	await _secs(0.8)
	_ok(run.after_the_bell() and run.phase == Run.P.WAVE, "the time is up and the wave is not over (%d left)" % Game.horde.count())
	var n := Game.horde.count()
	await _secs(3.0)
	_ok(Game.horde.count() <= n, "nobody new comes (%d)" % Game.horde.count())
	_ok(Game.horde.list.all(func(f: Foe) -> bool: return f.mad), "all of them are angry")
	await _secs(Director.CALM_DOWN + 1.0)
	var far := 0.0
	for f in Game.horde.list:
		far = maxf(far, f.pos.distance_to(me.global_position))
	_ok(far < 95.0, "nobody has to go looking: the furthest is %.0f m off" % far)
	var s0 := Game.horde.dmg_scale
	_ok(s0 > run._sting * 1.05, "and they hit harder by the second (x%.2f)" % (s0 / run._sting))
	# One that cannot get anywhere at all.
	for f: Foe in Game.horde.list.duplicate():
		Game.horde.hit(f, 99999.0, 0, Vector3.UP, 1.0, 0)
	await _secs(0.3)
	await _until(func() -> bool: return Game.horde.count() == 0, 2.0, "all dead")
	await _until(func() -> bool: return run.phase == Run.P.SHOP, 2.0, "and now the shop opens")
	_ok(is_equal_approx(Game.horde.dmg_scale, Game.horde.dmg_scale) and not run.after_the_bell(), "the bell has stopped")
	# Somebody who has got lost does not keep everybody waiting.
	run._go(Run.P.WAVE, 1, 1.0)
	await _secs(0.2)
	var lost := Game.horde.spawn("shambler", Game.horde.spot_near(me.global_position, 100.0, 120.0))
	var t0 := Net.now() + 0.8
	await _until(func() -> bool:
		for x: Foe in Game.horde.list.duplicate():
			if x != lost:
				Game.horde.hit(x, 99999.0, 0, Vector3.UP, 1.0, 0)
			elif x.pos.distance_to(me.global_position) < 90.0:
				x.pos = Game.horde.spot_near(me.global_position, 105.0, 140.0)     # Wherever he is fetched to, he falls down another hole.
				x.show = x.pos
				x.state = Foe.S.MOVE
				x.t = 9.0
		return run.phase == Run.P.SHOP, Director.GIVE_UP + 12.0, "one who never arrives goes home")
	_ok(Net.now() - t0 > Director.GIVE_UP - 2.0, "after %.0f s, not earlier" % (Net.now() - t0))


func _flat() -> void:
	print("-- running away")
	var run := Game.run
	var level := Difficulty.at()
	run._go(Run.P.WAVE, 1, 500.0)
	run.set_physics_process(false)                     # Only those who are asked come.
	Game.horde.wipe()
	await _secs(0.4)
	_far_away(10)
	await _secs(0.3)
	me.safe = 0.0
	me.hp = me.max_hp()
	me.battery = me.build.battery
	run.nerve.clear()
	var t := 0.0
	while t < level.nerve - 1.0:
		_hold_them()
		run.nerve.watch(1.0 / 120.0)
		await get_tree().physics_frame
		t += 1.0 / 120.0
	_ok(not me.going_flat and me.hp >= me.max_hp() - 0.5, "%.0f s of nothing: no harm done yet" % t)
	_ok(run.nerve.left(0) < Nerve.WARN, "but it says so (%.1f s)" % run.nerve.left(0))
	while t < level.nerve + 1.5:
		_hold_them()
		run.nerve.watch(1.0 / 120.0)
		await get_tree().physics_frame
		t += 1.0 / 120.0
	_ok(me.going_flat and me.battery < me.build.battery - 20.0, "then the battery goes (%.0f of %.0f)" % [me.battery, me.build.battery])
	while t < level.nerve + 40.0:
		_hold_them()
		run.nerve.watch(1.0 / 120.0)
		await get_tree().physics_frame
		t += 1.0 / 120.0
	_ok(me.alive and me.hp >= me.max_hp() - 0.01, "and that is all it costs: %.0f of %.0f health after %.0f s" % [me.hp, me.max_hp(), t])
	_ok(me.battery <= 0.0, "there is nothing left in it")
	me.control.boost = true
	await _secs(0.3)
	_ok(not me.boosting, "so there is no nitro")
	me.control.boost = false
	run.nerve.quiet[0] = level.nerve + 1.0
	run.nerve.watch(0.01)
	_ok(me.going_flat, "flat again")
	Game.horde.hit(Game.horde.list[0], 5.0, 0, Vector3.UP, 1.0, 0)
	run.nerve.watch(0.01)
	_ok(not me.going_flat and run.nerve.left(0) > level.nerve - 0.1, "one hit, and it runs again")
	# Down a pipe nobody can get at them. That is no place to shoot from.
	var d := Game.arena.map.data
	if d.tunnel.size() > 4:
		me.safe = 0.0
		me.place(Transform3D(Basis.IDENTITY, d.tunnel_pos(d.tunnel_s[d.tunnel_s.size() / 2])), Vector3.ZERO)
		run.nerve.clear()
		t = 0.0
		while t < Nerve.DEEP + level.nerve + 1.0 and not me.going_flat:
			_hold_them()
			me.hp = me.max_hp()
			if fmod(t, 0.5) < 1.0 / 120.0:
				Game.horde.hit(Game.horde.list[0], 1.0, 0, Vector3.UP, 1.0, 0)
			run.nerve.watch(1.0 / 120.0)
			await get_tree().physics_frame
			t += 1.0 / 120.0
		_ok(me.in_pipe and run.nerve.no_signal(0) and me.going_flat and t > level.nerve, "in a pipe it goes flat after %.0f s, shooting or not" % t)
		me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(0.0, 30.0) + Vector3.UP), Vector3.ZERO)
		await _secs(0.3)
		run.nerve.watch(0.01)
		Game.horde.hit(Game.horde.list[0], 1.0, 0, Vector3.UP, 1.0, 0)
		run.nerve.watch(0.01)
		_ok(not me.going_flat, "and outside again one hit is enough")
	# With nearly all of them dead nobody is running away from anything.
	while Game.horde.count() >= Nerve.ENOUGH:
		Game.horde.hit(Game.horde.list[0], 99999.0, 0, Vector3.UP, 1.0, 0)
		await _secs(0.15)
	run.nerve.quiet[0] = 50.0
	run.nerve.watch(0.01)
	_ok(not me.going_flat, "with %d left it does not count" % Game.horde.count())
	run.set_physics_process(true)


## Once round in a circle was enough to be missed by everybody. Somebody who watches knows where a circle goes.
## Somewhere flat with nothing in the way for thirty metres.
func _car_park() -> Vector3:
	var data := Game.arena.map.data
	var best := Vector3.ZERO
	var least := 1e9
	for x in range(-150, 151, 15):
		for z in range(-150, 151, 15):
			var bad := 0.0
			for i in 60:
				var q := Vector2(x, z) + Vector2.from_angle(i * 2.4) * sqrt(i / 60.0) * 32.0
				bad += 100.0 if data.is_blocked(q.x, q.y) or data.is_hole(q.x, q.y) else (1.0 - data.normal(q.x, q.y).y) * 30.0 + absf(data.height(q.x, q.y) - data.height(x, z)) * 0.2
			# And nothing one could run into, neither on the circle to the left nor on the one to the right.
			for i in 192 if bad < least else 0:
				var mid := data.on_ground(x, z) + Vector3(13.1 * (1.0 if i % 2 else -1.0), 0.7, 0.0)
				var out := 11.9 + 0.6 * (i / 2 % 4)
				var a := TAU * (i / 8) / 24.0
				if me.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(mid + Vector3.RIGHT.rotated(Vector3.UP, a) * out, mid + Vector3.RIGHT.rotated(Vector3.UP, a + TAU / 24.0) * out, 1)):
					bad += 20.0
			if bad < least:
				least = bad
				best = data.on_ground(x, z)
	return best


func _circles() -> void:
	print("-- driving in circles")
	if Game.run.phase != Run.P.WAVE:
		Game.run._go(Run.P.WAVE, 0, 900.0)
		await _secs(0.2)
	Game.horde.wipe()
	Game.run.set_physics_process(false)
	me.safe = 99.0
	var at := _car_park()
	for side: float in [1.0, -1.0]:
		# Slow enough to stay in the one flat place there is: a circle of some 15 m.
		me.place(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.6), Vector3.FORWARD * 14.0)
		me.control.steer = 0.8 * side
		await _at_one_speed(1.2)
		var curve := me.global_position + me.soon(0.8)
		var straight := me.global_position + me.soon(0.8, 0.0)
		for i in 8:
			await _at_one_speed(0.1)
			if App.has("trace"):
				print("   %.1f s: %s, %.1f m/s, turning %.2f, %s%s" % [1.3 + i * 0.1, me.global_position.snapped(Vector3.ONE * 0.1), me.speed_total(), me.bend, "on the ground" if me.grounded else "in the air",
					", %s" % [me.get_colliding_bodies()] if me.get_contact_count() > 0 else ""])
		var off := curve.distance_to(me.global_position)
		_ok(off < 3.0 and straight.distance_to(me.global_position) > off * 2.0, "%s round: %.1f m beside where it was going to be, %.1f m for somebody who thinks it goes straight on" % ["left" if side > 0.0 else "right", off,
			straight.distance_to(me.global_position)])
	me.control.clear()
	me.place(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.6), Vector3.ZERO)
	await _secs(0.8)
	_ok(me.soon(1.0).length() < 1.0 and absf(me.bend) < 0.1, "a car that stands still stays where it is")
	_ok(is_equal_approx(Game.horde.bends, Difficulty.at().bends), "they count on %.0f %% of a turn" % (Game.horde.bends * 100.0))
	_ok(Difficulty.spares() == Difficulty.at().spares.x, "alone: %d spare" % Difficulty.spares())
	var s := Net.add_bot()
	await _secs(0.2)
	_ok(Difficulty.spares() == Difficulty.at().spares.y, "with somebody there to help: %d" % Difficulty.spares())
	Net.remove_player(s)
	await _secs(0.2)
	Game.run.set_physics_process(true)


## As somebody does who goes round and round something: always as fast.
func _at_one_speed(secs: float) -> void:
	var until := Net.now() + secs
	while Net.now() < until:
		me.control.throttle = 0.6 if me.speed_total() < 17.0 else 0.0
		await get_tree().physics_frame


func _blows() -> void:
	print("-- blows and dents")
	var level := Difficulty.at()
	Game.horde.wipe()
	Game.run.set_physics_process(false)
	me.dents = 0
	me.hp = me.max_hp()
	me.safe = 0.0
	me.airbags = 0
	Game.cars.hurt(0, 9999.0, me.global_position + Vector3.UP, "earl")
	_ok(me.alive and me.hp > me.full_hp() * 0.25, "the worst blow there is does not kill a healthy car (%.0f of %.0f left)" % [me.hp, me.max_hp()])
	Game.cars.hurt(0, 9999.0, me.global_position + Vector3.UP, "earl")
	_ok(not me.alive, "two of them do")
	_ok(me.dents == 1, "that is a dent")
	var first := me.jump_secs()
	me.dents = 3
	var third := me.jump_secs()
	me.dents = 1
	_ok(is_equal_approx(first, level.revive_secs) and is_equal_approx(third, level.revive_secs * (1.0 + 2.0 * level.tired)), "the first jump-start takes %.1f s, the third %.1f s" % [first, third])
	await _secs(0.2)
	Game.cars.revive(0, level.revive_hp)
	await _secs(0.1)
	_ok(is_equal_approx(me.max_hp(), me.full_hp() * (1.0 - level.dent)), "it can take %.0f of %.0f now" % [me.max_hp(), me.full_hp()])
	_ok(absf(me.hp - me.max_hp() * level.revive_hp) < 0.6, "and gets up with %.0f" % me.hp)
	me.dents = 50
	_ok(me.max_hp() >= me.full_hp() * (1.0 - CarTuning.MOST_DENTED) - 0.1, "never less than half (%.0f)" % me.max_hp())
	me.hp = me.max_hp()
	Game.run.set_physics_process(true)
	Game.run._go(Run.P.SHOP, 1, 500.0)
	await _secs(0.3)
	var shop: Shop = Game.run.shops[0]
	Game.run.earned[0] = 5000
	var price := shop.repair_price()
	_ok(level.dent == 0.0 or price > 0, "a car full of dents can be repaired even with a full bar ($%d)" % price)
	if price > 0:
		_ok(shop.repair() and me.dents == 0 and is_equal_approx(me.hp, me.full_hp()), "and then it is as good as new")


## After four minutes of it a boss has had enough, and the fight finds an end one way or the other.
func _temper() -> void:
	print("-- his patience")
	var run := Game.run
	run.stop()
	await _secs(0.5)
	run.start(int(App.opt("act", "0")))
	await _secs(0.5)
	_hands_off()
	Game.horde.wipe()
	run._go(Run.P.RISE, run.stage * Run.WAVES + Run.WAVES - 1, 1.0)
	await _until(func() -> bool: return Game.boss != null and Game.boss.awake, 20.0, "he is up")
	var b := Game.boss
	if b == null:
		return
	me.safe = 9999.0
	await _secs(0.5)
	var sting := Boss.sting()
	_ok(is_equal_approx(b.fed_up(), 1.0) and b.too_long() == 0.0, "he is patient at first")
	var felt := await _one_hit(b)
	run.starts = Net.now() - Boss.PATIENCE + 1.0
	await _secs(0.5)
	_ok(is_equal_approx(b.fed_up(), 1.0), "and after %.0f s still" % (Net.now() - run.starts))
	run.starts = Net.now() - Boss.PATIENCE - 60.0
	await _secs(0.1)
	_ok(absf(b.fed_up() - 1.0 - Boss.TEMPER) < 0.01, "a minute later everything is worth %.2f" % b.fed_up())
	_ok(absf(Boss.sting() / sting - b.fed_up()) < 0.01, "what he does: %.2f and then %.2f" % [sting, Boss.sting()])
	var now := await _one_hit(b)
	_ok(absf(now / felt - b.fed_up()) < 0.02, "and what is done to him: %.0f and then %.0f" % [felt, now])
	b.hp = 0.0
	b._check()
	_ok(b.too_long() == 0.0, "the dead are patient")
	await _secs(1.0)


## What a hit of 100 on his first piece takes off him.
func _one_hit(b: Boss) -> float:
	await get_tree().physics_frame
	var hp := b.hp
	Game.horde.hit(b.parts[0].foe, 100.0, 0, Vector3.UP, 0.0, 0)
	return hp - b.hp


func _book() -> void:
	print("-- the book")
	var run := Game.run
	var id := Difficulty.at().id
	_ok(int(Career.of(id)["runs"]) == 4, "this run has been counted (%d)" % int(Career.of(id)["runs"]))
	run._go(Run.P.WAVE, 3, 30.0)
	await _secs(0.3)
	_ok(run.reached == 3, "wave four is step 3 (%d)" % run.reached)
	run._go(Run.P.OVER, 3, 0.0)
	await _secs(0.3)
	_ok(int(Career.of(id)["best"]) == 3 and int(Career.of(id)["runs"]) == 4 and int(Career.of(id)["wins"]) == 0, "lost: furthest is %s" % Career.place(Career.of(id)["best"]))
	_ok(Career.medal() == 0, "no medal for that")
	run.start(0)
	await _secs(0.4)
	_ok(run.best_before == 3, "the next one knows how far the last one got")
	run._go(Run.P.WAVE, 0, 30.0)
	await _secs(0.2)
	_ok(int(Career.of(id)["runs"]) == 4, "a run that has only just begun does not count yet")
	run.stage = Content.ACTS_BUILT - 1
	run.act = Content.ACTS_BUILT - 1
	run._go(Run.P.RISE, run.stage * Run.WAVES + 3, 5.0)
	await _secs(0.2)
	run.act_done()
	await _secs(0.4)
	_ok(run.won and run.phase == Run.P.OVER, "won")
	_ok(run.counts() and int(Career.of(id)["wins"]) == 1, "which goes into the book (%d)" % int(Career.of(id)["wins"]))
	_ok(str(Career.plate(id).get("name", "")) == str(Profile.data["name"]) and str(Career.plate(id)["car"]) != "", "with a plate: %s" % [Career.plate(id)])
	_ok(Career.medal() == (Difficulty.now if Difficulty.at().counts else 0), "medal %d" % Career.medal())
	print("      ", Career.in_words(Difficulty.at()))
	run.go_on()
	await _secs(0.5)
	_ok(not run.won and run.stage == Content.ACTS_BUILT, "they go on")
	run.won = true
	run._go(Run.P.OVER, run.stage * Run.WAVES, 0.0)
	await _secs(0.3)
	_ok(int(Career.of(id)["wins"]) == 1, "and one evening is one win, however long they go on")


## So many of them, as far off as the table allows.
func _far_away(n: int) -> void:
	for i in n:
		Game.horde.spawn("shambler", Game.horde.spot_near(me.global_position, 120.0, 190.0))


## ...and they stay there.
func _hold_them() -> void:
	for f in Game.horde.list:
		f.stuck = 1.0
		if f.pos.distance_to(me.global_position) < 60.0:
			f.pos = Game.horde.spot_near(me.global_position, 120.0, 190.0)


func _ok(good: bool, what: String) -> void:
	print("  %s %s" % ["ok " if good else "BAD", what])
	if not good:
		bad += 1


func _secs(t: float) -> void:
	await get_tree().create_timer(t, true, true).timeout


func _until(done: Callable, secs: float, what: String) -> void:
	var t := 0.0
	while t < secs and not done.call():
		await get_tree().physics_frame
		t += 1.0 / 120.0
	_ok(done.call(), what + " (%.1f s)" % t)
