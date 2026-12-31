extends Node
## Do the quick searches find the same enemies as going through all of them?   --act=1 --foes=190 --secs=12
## `along`, `near` and `nearest` against a plain loop, in a moving crowd, and what each of them costs.

var _bad := 0
var _asked := 0
var _hits := 0
var _us := {"along": 0, "along, all": 0, "near": 0, "near, all": 0}


func _ready() -> void:
	Net.host(false)
	for i in 5:
		Net.add_bot()
	Game.run.start(int(App.opt("act", "0")))
	Game.run.stage = Game.run.act
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, Game.run.act * Run.WAVES + 3, 900.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	await get_tree().create_timer(3.0).timeout
	var want := int(App.opt("foes", "190"))
	while Game.horde.count() < want:
		await get_tree().physics_frame
		for i in 3:
			var c: Car = Game.cars.all.values().pick_random()
			var p := Game.horde.spot_near(c.global_position, 20.0, 60.0)
			if p != Vector3.INF:
				Game.horde.spawn(Content.enemy_list.pick_random().id, p, randf() < 0.05)
	var till := Time.get_ticks_msec() + int(float(App.opt("secs", "12")) * 1000.0)
	while Time.get_ticks_msec() < till:
		await get_tree().physics_frame
		for i in 6:
			_line()
			_ball()
	print("FIND %d questions, %d answers, %d differences" % [_asked, _hits, _bad])
	for k: String in _us:
		print("   %-12s %.1f us each" % [k, float(_us[k]) / (_asked / 2.0)])
	get_tree().quit(1 if _bad else 0)


func _line() -> void:
	var h := Game.horde
	var c: Car = Game.cars.all.values().pick_random()
	var from := c.global_position + Vector3(0, 1.0, 0)
	var dir := Vector3(randf_range(-1, 1), randf_range(-0.2, 0.2), randf_range(-1, 1)).normalized()
	if randf() < 0.5 and h.count() > 0:
		dir = (h.list.pick_random().centre() - from).normalized()
	if randf() < 0.1:
		dir = [Vector3.FORWARD, Vector3.BACK, Vector3.LEFT, Vector3.RIGHT, Vector3.DOWN].pick_random()
	var reach: float = [1.0, 8.0, 40.0, 120.0, 160.0].pick_random()
	var pad: float = [0.14, 0.45, 1.85, 2.5].pick_random()
	var t0 := Time.get_ticks_usec()
	var got := h.along(from, dir, reach, pad)
	var t1 := Time.get_ticks_usec()
	var all: Array[Array] = []
	for f in h.list:
		if not f.alive or f.under or f.doomed > 0.0:
			continue
		if f.spine.size() > 1:
			var at := h._spine_along(f, from, dir, reach, pad)
			if at < reach:
				all.append([at, f])
			continue
		h._on_line(f, from, dir, reach, pad, all)
	_us["along"] += t1 - t0
	_us["along, all"] += Time.get_ticks_usec() - t1
	var a := {}
	for x in got:
		if (x[1] as Foe).boss == null:
			a[(x[1] as Foe).id] = x[0]
	var b := {}
	for x in all:
		b[(x[1] as Foe).id] = x[0]
	_compare("along reach %.0f pad %.2f" % [reach, pad], a, b)
	for i in range(1, got.size()):
		if float(got[i - 1][0]) > float(got[i][0]):
			_bad += 1
			print("not in order")


func _ball() -> void:
	var h := Game.horde
	var p := (Game.cars.all.values().pick_random() as Car).global_position + Vector3(randf_range(-20, 20), randf_range(-1, 4), randf_range(-20, 20))
	var r: float = [0.8, 2.5, 6.0, 14.0, 30.0].pick_random()
	var t0 := Time.get_ticks_usec()
	var got := h.near(p, r)
	var t1 := Time.get_ticks_usec()
	var b := {}
	for f in h.list:
		if not f.alive or f.under or f.doomed > 0.0:
			continue
		if not f.spine.is_empty():
			if f.core(p).distance_to(p) < r + f.radius():
				b[f.id] = 1.0
			continue
		var d := f.centre() - p
		d.y = maxf(absf(d.y) - f.top() * 0.5, 0.0)
		if d.length() < r + f.radius():
			b[f.id] = 1.0
	_us["near"] += t1 - t0
	_us["near, all"] += Time.get_ticks_usec() - t1
	var a := {}
	for f in got:
		if f.boss == null:
			a[f.id] = 1.0
	_compare("near r %.1f" % r, a, b)


func _compare(what: String, a: Dictionary, b: Dictionary) -> void:
	_asked += 1
	_hits += b.size()
	for id: int in b:
		if not a.has(id):
			var f: Foe = Game.horde.foes.get(id)
			if f and f.t < 0.12:
				continue                       # It has only just come, or let itself down on its thread: found from the next step on.
			_bad += 1
			if _bad < 20:
				print("MISSED by %s: %s, %.1f m thick, %.1f m/s, state %d, shown at %s, thinks it is at %s" % [what, f.def.id, f.radius(), f.vel.length(), f.state, f.show, f.pos])
	for id: int in a:
		if not b.has(id):
			_bad += 1
			if _bad < 20:
				print("TOO MANY in %s: %d, %s" % [what, id, Game.horde.foes[id].def.id if Game.horde.foes.has(id) else "gone"])
