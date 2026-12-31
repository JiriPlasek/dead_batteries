extends Node
## Lets bots play a whole act, shop and boss included, and writes down how it went. For the balance of things.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 1500 tools/dev/act.gd --people=4 --seed=1 [--from=boss --money=900] [--stage=0]
var hurt_by: Dictionary[String, float] = {}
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
var still: Dictionary[int, int] = {}
var stood := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = OS.has_feature("headless") or DisplayServer.get_name() == "headless"
	var people := int(App.opt("people", "4"))
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in people - 1:
		Net.add_bot()
	Game.run.start(0)
	var run := Game.run
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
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
	Game.loot.collected.connect(func(kind: int, _slot: int, _v: int) -> void:
		if kind == Loot.Kind.HEAL:
			healed += 1.0)
	await get_tree().create_timer(0.5).timeout
	if App.has("stage"):
		run.stage = int(App.opt("stage"))
	if App.opt("from") == "boss":
		for s: int in run.earned:
			run.earned[s] = int(App.opt("money", "900"))
		for k in 4:
			run._go(Run.P.SHOP, k, 20.0)
			await _shop()
		run._go(Run.P.RISE, 3, Game.boss.wake_secs())
	var began := Time.get_ticks_msec()
	var was := -1
	t0 = Net.now()
	while run.phase != Run.P.OVER and Net.now() - t0 < 1500.0:
		if run.phase != was:
			_report(was)
			was = run.phase
			phase_t = Net.now()
			if was == Run.P.SHOP:
				await _shop()
				run.say_ready()
		if run.phase == Run.P.SPOILS:
			break
		if run.fighting() and Net.now() > _next:
			_next = Net.now() + 0.25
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
		_kills(), run.earned[0], downs, run.spares,
		", boss %.0f%% of %.0f" % [boss.share() * 100.0, boss.max_hp] if p == Run.P.BOSS and boss else "",
		", ".join(top.slice(0, 9).map(func(k: String) -> String: return "%s %.0f" % [k, hurt_by[k]]))])
	hurt_by.clear()
	var line := "   "
	for s: int in feel:
		var a: Array = feel[s]
		var up := maxf(a[0] - a[4], 1.0)
		line += "  %s %.0f m/s, health %.0f%%, crowd %.1f, dead %.0f%%, kills %d, dmg %.0f;" % [Game.cars.builds[s].car, a[1] / up, a[2] / up * 100.0, a[3] / up, a[4] / maxf(a[0], 1) * 100.0, run.score(s).kills, run.score(s).dmg]
	print(line, "  heals %d, foes %d" % [healed, Game.horde.count()])
	feel.clear()
	healed = 0.0
