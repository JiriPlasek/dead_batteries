extends Node
## Lets bots play a whole act, shop and boss included, and writes down how it went. For the balance of things.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 1500 tools/dev/act.gd --people=4 --seed=1 [--from=boss --money=900] [--stage=0]
##   --act=1 starts with the second act, with what --money=1500 buys in the shops of the act before. --act=2 starts with the third,
##   and --money=6500 is what both acts before have paid. --acts=2 plays two of them, and everybody is given one of the boss's
##   things in between, but --without=rent_book. --absent=strider,rat: these do not come at all.
##   --until=boss: only the waves.
##   --endless: there is always another spare battery. Every wave gets played in every run that way, and what counts is how often
##   everybody was down at once.
##   What is bought beforehand comes with --crates=1 in every round, because that is about what people find on the map.
var hurt_by: Dictionary[String, float] = {}
var dead: Dictionary[String, int] = {} ## How many of each kind.
var run_prizes: Array = []
var downs := 0
var t0 := 0.0
var phase_t := 0.0
var shots := 0
var hits := 0
var feel: Dictionary[int, Array] = {}  ## Per car: samples, speed, health share, enemies within 9 m, time spent dead.
var healed := 0.0
var last: Array[Array] = []
var trail: Dictionary[int, Array] = {}
var _next := 0.0
var _count_at := 0.0
var _move_t0 := -1.0
var still: Dictionary[int, int] = {}
var _floor: Dictionary[String, int] = {}
var stood := 0
var wipes := 0
var jumped: Dictionary[String, int] = {}   ## Who was suddenly somewhere else. Nobody is allowed to, except for a grey's sidestep.
var _was: Dictionary[int, Vector3] = {}
const PLENTY := 99


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = OS.has_feature("headless") or DisplayServer.get_name() == "headless"
	var people := int(App.opt("people", "4"))
	Profile.data["car"] = App.opt("car", "repo")
	for id in App.opt("absent", "").split(",", false):
		Content.enemies[id].from_wave = 99
	Net.host(false)
	for i in people - 1:
		Net.add_bot()
	var first := int(App.opt("act", "0"))
	Game.run.start(first)
	var run := Game.run
	while Game.my_car() == null: # With --full everybody puts their car down by hand first.
		await get_tree().physics_frame
	_take_wheel()
	Game.cars.went_down.connect(func(slot: int, _why: String) -> void:
		downs += 1
		var c := Game.cars.all[slot]
		# The last seconds of a car, blow by blow.
		print("      %.0f s: %s down at (%.0f, %.1f, %.0f) %.1f over the ground, up %.1f, wheels %s, wall %s, trail %s, %.0f m/s, crowd %d. %s" % [Net.now() - phase_t, c.build.car,
			c.global_position.x, c.global_position.y, c.global_position.z, c.global_position.y - Game.ground(c.global_position), c.global_basis.y.y, c.grounded, _wall(c.global_position),
			" ".join((trail.get(slot, []) as Array).slice(-16).map(func(p: Vector2) -> String: return "%.0f,%.0f" % [p.x, p.y])), c.speed_total(), Game.horde.near(c.global_position, 12.0).size(),
			" ".join(last.filter(func(a: Array) -> bool: return a[0] == slot and Net.now() - a[1] < 9.0).map(func(a: Array) -> String: return "%s:%.0f@%.1f" % [a[2], a[3], a[1] - Net.now()]))]))
	Game.cars.hurt_by.connect(func(slot: int, dmg: float, _from: Vector3) -> void:
		hurt_by[Game.cars.why] = float(hurt_by.get(Game.cars.why, 0.0)) + dmg
		last.append([slot, Net.now(), Game.cars.why, dmg])
		if last.size() > 400:
			last = last.slice(200))
	Game.horde.struck.connect(func(_f: Foe, _d: float, fl: int, slot: int) -> void:
		if slot >= 0 and fl & Foe.DOT == 0:
			hits += 1)
	Game.horde.died.connect(func(f: Foe, _s: int, _fl: int) -> void:
		dead[f.def.id] = int(dead.get(f.def.id, 0)) + 1)
	Game.loot.collected.connect(func(kind: int, _slot: int, _v: int) -> void:
		if kind == Loot.Kind.HEAL:
			healed += 1.0)
	await get_tree().create_timer(0.5).timeout
	if App.has("stage"):
		run.stage = int(App.opt("stage"))
	if first > 0:
		# What they earned in the acts before is spent in the shops of those acts, and every boss left something behind.
		for a in first:
			run.stage = a
			await _shopping(roundi(float(App.opt("money", "1500")) * (1.0 if first == 1 else [0.38, 0.62][a])))
			run_prizes.clear()
			for s: int in Game.cars.builds:
				_prize(s)
		run.stage = first
		if App.opt("from") != "boss":
			run._go(Run.P.INTRO, run.stage * Run.WAVES, 2.0)
	if App.opt("from") == "boss":
		await _shopping(int(App.opt("money", "900")))
		run._go(Run.P.RISE, run.stage * Run.WAVES + 3, Game.boss.wake_secs() if Game.boss else 1.0)
	var began := Time.get_ticks_msec()
	var was := -1
	t0 = Net.now()
	var acts := int(App.opt("acts", "1"))
	while run.phase != Run.P.OVER and Net.now() - t0 < 1500.0 * acts and not (App.opt("until") == "boss" and run.phase in [Run.P.RISE, Run.P.BOSS]):
		_take_wheel()
		if App.has("endless") and run.spares != PLENTY:
			if run.spares > PLENTY / 2:
				wipes += 1
				print("      %.0f s: everybody down%s" % [Net.now() - phase_t, ", boss %.0f%%" % (Game.boss.share() * 100.0) if Game.boss and Game.boss.awake else ""])
			run.spares = PLENTY
		if run.phase != was:
			_report(was)
			was = run.phase
			phase_t = Net.now()
			if App.has("endless"):
				# Whoever really gets this far has been down once at the most. The dents of more than that are nobody's.
				for c: Car in Game.cars.all.values():
					c.dents = mini(c.dents, 1)
			if was == Run.P.SHOP:
				await _shop()
				run.say_ready()
		if run.phase == Run.P.SPOILS:
			acts -= 1
			if acts <= 0:
				break
			print("ACT %d done after %.0f s of game" % [run.act + 1, Net.now() - run.began])
			for s: int in Game.cars.builds:
				_prize(s)
			run.act_done()
			was = -1
			await get_tree().physics_frame
			continue
		if App.has("census") and run.fighting() and Net.now() > _count_at:
			_count_at = Net.now() + 10.0
			_census()
		if run.fighting() and Net.now() > _next:
			_next = Net.now() + 0.25
			if App.has("census") and Game.boss and Game.boss.awake and Game.boss.move.t0 != _move_t0:
				_move_t0 = Game.boss.move.t0
				print("      %3.0f s: %s, %.0f %% left, he has cost %.0f: %s" % [Net.now() - phase_t, Game.boss.move.kind, Game.boss.share() * 100.0,
					hurt_by.values().reduce(func(a: float, b: float) -> float: return a + b, 0.0), str(hurt_by).replace("\"", "")])
			for s: int in Game.cars.all:
				var c := Game.cars.all[s]
				var a: Array = feel.get_or_add(s, [0, 0.0, 0.0, 0.0, 0.0])
				a[0] += 1
				var p0 := Vector2(c.global_position.x, c.global_position.z)
				if c.alive:
					var tr: Array = trail.get_or_add(s, [])
					if tr.size() > 8 and (tr[-8] as Vector2).distance_to(p0) < 2.0 and (tr[-4] as Vector2).distance_to(p0) < 2.0:
						still[s] = int(still.get(s, 0)) + 1
						if still[s] == 1:
							_why_still(c)
					else:
						still[s] = 0
				if c.alive:
					(trail.get_or_add(s, []) as Array).append(p0)
					a[1] += c.speed_total()
					a[2] += c.hp / c.max_hp()
					a[3] += Game.horde.near(c.global_position, 9.0).size()
				else:
					a[4] += 1.0
		await get_tree().physics_frame
	_report(was)
	print("stood still %d times" % stood)
	print("ACT people %d seed %s: %s in %.0f s of game, %.0f s of clock" % [people, App.opt("seed", "1"), "WON" if run.phase == Run.P.SPOILS else "LOST in wave %d phase %d" % [run.wave + 1, was], Net.now() - run.began, (Time.get_ticks_msec() - began) * 0.001])
	for s: int in Game.cars.builds:
		var bd := Game.cars.builds[s]
		print("   %d %-12s guns %s items %d" % [s, bd.car, bd.guns.map(func(m: Build.Mount) -> String: return "%s:%d" % [m.id, m.mk]), bd.items.size()])
	get_tree().quit()


## Nobody walks nine metres between two looks at him. Who digs, or comes down on a thread, may.
func _physics_process(_dt: float) -> void:
	var now: Dictionary[int, Vector3] = {}
	for f in Game.horde.list:
		now[f.id] = f.pos
		if f.def.brain in ["burrow", "rat", "spider"] or f.boss or not _was.has(f.id):
			continue
		var d := f.pos.distance_to(_was[f.id])
		if d > 9.0:
			var what := f.def.id + (" (sidestep)" if f.def.blinks and d < 24.0 else "")
			jumped[what] = int(jumped.get(what, 0)) + 1
	_was = now


## --census: who is about, how far from the nearest car, how fast, and what they are doing.
func _census() -> void:
	var by: Dictionary[String, Array] = {}
	for f in Game.horde.list:
		var a: Array = by.get_or_add(f.def.id, [0, 0.0, 0.0, 0, {}])
		a[0] += 1
		var c := Game.cars.nearest_alive(f.pos)
		a[1] += c.global_position.distance_to(f.pos) if c else 0.0
		a[2] += Vector2(f.vel.x, f.vel.z).length()
		a[3] += 1 if f.far else 0
		a[4][f.state] = int(a[4].get(f.state, 0)) + 1
	print("      %3.0f s: %s" % [Net.now() - phase_t, ";  ".join(by.keys().map(func(k: String) -> String:
		return "%s %d, %.0f m off, %.1f m/s, far off %d, does %s" % [k, by[k][0], by[k][1] / by[k][0], by[k][2] / by[k][0], by[k][3], by[k][4]]))])


## A bot that has not got anywhere for two seconds: what does it think it is doing?
func _why_still(c: Car) -> void:
	stood += 1
	if stood > 40:
		return
	for x in c.get_children():
		if x is BotDriver:
			var b := x as BotDriver
			var p := c.global_position
			var hits := ""
			for i in 8:
				var a := TAU * i / 8.0
				var from := p + Vector3.UP * 0.8
				var h := c.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3(-sin(a), 0, -cos(a)) * 6.0, 1))
				hits += "." if not h else str(roundi(from.distance_to(h["position"])))
			print("      still: %s at %.1f,%.1f,%.1f yaw %.0f up %.1f grounded %s, goal %.0f m off%s, foe %s, thr %.1f st %.1f, back %.1f out %.1f, hold %.1f, danger %s, walls [%s], blocked %s" % [c.build.car, p.x, p.y, p.z,
				rad_to_deg(c.global_rotation.y), c.global_basis.y.y, c.grounded, b.goal.distance_to(p), " (deep)" if b.goal.y < Game.ground(b.goal) - 2.0 else "", b.foe.def.id if b.foe else "-",
				c.control.throttle, c.control.steer, b._back, b._out_t, b._hold, Game.vfx.danger(p), hits, Game.horde.data.is_blocked(p.x, p.z)])


## What an act before this one would have bought: four rounds in the shop, a quarter of the money in each.
func _shopping(money: int) -> void:
	var run := Game.run
	for k in Run.WAVES:
		for s: int in run.earned:
			run.earned[s] += money / Run.WAVES
			run.crates[s] = int(run.crates.get(s, 0)) + int(App.opt("crates", "1"))
		run._go(Run.P.SHOP, run.stage * Run.WAVES + k, 20.0)
		await _shop()


## One of the things a boss leaves behind.
func _prize(slot: int) -> void:
	var n := run_prizes.size()
	if n == 0:
		run_prizes = Content.TROPHIES[clampi(Game.run.act if Game.run.phase == Run.P.SPOILS else Game.run.stage, 0, Content.TROPHIES.size() - 1)].duplicate()
		run_prizes.erase(App.opt("without", ""))
		run_prizes.shuffle()
		n = run_prizes.size()
	var id := str(run_prizes.pop_back())
	Game.cars.builds[slot].add_item(id)
	Game.cars.all[slot].refresh()


## My own counter: the same thing the bots do.
func _shop() -> void:
	await get_tree().create_timer(4.0).timeout
	Game.run.shops[Net.my_slot].shop_like_a_bot()
	await get_tree().create_timer(1.0).timeout


func _wall(p: Vector3) -> bool:
	for i in 8:
		var a := TAU * i / 8.0
		if Game.horde.data.is_blocked(p.x + cos(a) * 2.5, p.z + sin(a) * 2.5):
			return true
	return false


func _kills() -> int:
	var n := 0
	for s: Run.Score in Game.run.scores.values():
		n += s.kills
	return n


func _report(p: int) -> void:
	if p < 0 or p == Run.P.INTRO or p == Run.P.SHOP or p == Run.P.RISE:
		return
	var run := Game.run
	var top := hurt_by.keys()
	top.sort_custom(func(a: String, b: String) -> bool: return hurt_by[a] > hurt_by[b])
	var boss := Game.boss
	print("phase %d wave %d: %.0f s, kills %d, money %d, downs %d, spares %d%s, hurt by %s" % [p, run.wave + 1, Net.now() - phase_t,
		_kills(), run.earned[0], downs, run.spares if not App.has("endless") else PLENTY - wipes,
		", boss %.0f%% of %.0f" % [boss.share() * 100.0, boss.max_hp] if p == Run.P.BOSS and boss else "",
		", ".join(top.slice(0, 9).map(func(k: String) -> String: return "%s %.0f" % [k, hurt_by[k]]))])
	hurt_by.clear()
	print("    fell: ", ", ".join(dead.keys().map(func(k: String) -> String: return "%s %d" % [k, dead[k]])))
	dead.clear()
	print("    jumped: ", jumped)
	jumped.clear()
	var line := "   "
	for s: int in feel:
		var a: Array = feel[s]
		var up := maxf(a[0] - a[4], 1.0)
		line += "  %s %.0f m/s, health %.0f%%, crowd %.1f, dead %.0f%%, kills %d, dmg %.0f;" % [Game.cars.builds[s].car, a[1] / up, a[2] / up * 100.0, a[3] / up, a[4] / maxf(a[0], 1) * 100.0, run.score(s).kills, run.score(s).dmg]
	print(line, "  heals %d, foes %d, holds on cars %d of %d tries" % [healed, Game.horde.count(), Game.horde.riders.held, Game.horde.lunges])
	print("    everybody has: ", ", ".join(Game.cars.builds.values().map(func(b: Build) -> String:
		return "%.0f health, %d%% armour%s" % [b.max_hp, roundi(b.armour * 100.0), ", the rent book" if b.count("rent_book") > 0 else ""])))
	if run.act == 2:
		_on_the_floor()
	feel.clear()
	healed = 0.0


## What those of act three have tried since the last report, and what came of it.
func _on_the_floor() -> void:
	var k := Game.horde.folk
	var now: Dictionary[String, int] = {"spiders let go": k.spiders.drops, "hit": k.spiders.hits, "were shot down": k.spiders.shot_down, "volleys": k.soldiers.volleys, "shots": k.soldiers.shots,
		"teeth ran down": k.teeth.run_down, "bit": k.teeth.bitten, "flies got out of the way": k.flies.slipped, "rat bit": k.rats.bites, "swung": k.rats.swings, "ran": k.rats.runs,
		"into a wall": k.rats.walls, "and hit": k.rats.bitten + k.rats.swept + k.rats.trampled, "roaches got up again": k.roaches.got_up}
	print("    on the floor: ", ", ".join(now.keys().map(func(w: String) -> String: return "%s %d" % [w, now[w] - int(_floor.get(w, 0))])))
	_floor = now


## A bot drives the host's car. Every act begins with a new car, so this has to be looked after all the time.
func _take_wheel() -> void:
	var me := Game.my_car()
	if me == null or me.has_meta(&"botched"):
		return
	me.set_meta(&"botched", true)
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
