extends Node
## Does everything the Landlord does keep its word? Who gets out of the ring is not hit, who stands in a shadow is not seen, and
## where the red carpet lies is where he goes. In numbers, without a picture.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 560 tools/dev/rent.gd [--only=gas,look,bots,stand,way,lure,out,loose,duck,several,twice,green,dizzy,sheds,down,reach,end] [--greens=40] [--log]
## All of it takes longer than one run may take: sh tools/dev/rent.sh
var bad := 0
var me: Car
var boss: Landlord
var lost := 0.0                        ## Health, since it was last set to nothing.
var blows := 0
var shot: Dictionary[int, bool] = {}   ## Who got it, in the last inspection.
var health := 0.6                      ## Of him: he gets no weaker than this.
var drive := Callable()                ## What the car does, every tick.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "5")))
	Net.by_steps = true
	Net.host(false)
	for i in 3:
		Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	me = Game.my_car()
	Game.driver.car = null
	boss = Game.boss as Landlord
	Game.horde.calm = true
	Game.horde.wipe()
	Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().physics_frame
	boss._free = INF
	Game.run.set_physics_process(false)                # Nobody goes flat, and it is never over.
	Game.cars.hurt_by.connect(func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "inspection":
			shot[slot] = true
		if slot == me.slot and Game.cars.why in ["gas", "inspection", "mower"]:
			lost += dmg
			blows += 1)
	_rest(true)
	print("sting %.2f, a car takes %.0f" % [Boss.sting(), me.full_hp()])
	var parts: Dictionary[String, Callable] = {"gas": _gas, "look": _look, "bots": _bots, "stand": _stand, "way": _way, "lure": _lure, "out": _out, "loose": _loose, "duck": _duck, "several": _several, "twice": _twice, "green": _green, "dizzy": _dizzy, "sheds": _sheds, "down": _comes_down, "reach": _reach, "end": _end}
	for part in parts:
		if not App.has("only") or part in App.opt("only", "").split(","):
			print("-- ", part)
			var since := Time.get_ticks_msec()
			await parts[part].call()
			print("   (%.0f s)" % ((Time.get_ticks_msec() - since) * 0.001))
			_rest(true)
	print("RENT ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _physics_process(_dt: float) -> void:
	if me == null or boss == null or not is_instance_valid(me):
		return
	for c: Car in Game.cars.all.values():
		c.battery = 100.0
		c.safe = 0.0
		if c != me and c.alive:
			c.hp = c.full_hp()
	if drive.is_valid():
		drive.call()
	# He is not the one who is being measured, and nobody dies here.
	boss._pest = INF
	boss.hp = maxf(boss.hp, boss.max_hp * health)


## The bots stand aside, or they take part.
func _rest(yes: bool) -> void:
	for c: Car in Game.cars.all.values():
		if c != me:
			c.freeze = yes
			if yes:
				c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-196.0 + c.slot * 5.0, -196.0) + Vector3.UP))


func _fresh() -> void:
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)
	me.hp = me.full_hp()
	lost = 0.0
	blows = 0
	shot.clear()


func _put(at: Vector3, yaw := 0.0, v := Vector3.ZERO) -> void:
	at.y = Game.ground(at) + 0.5
	me.place(Transform3D(Basis(Vector3.UP, yaw), at), v)
	me.control.clear()


## Somewhere open.
func _field(room: float) -> Vector3:
	var data := Game.arena.map.data
	if room > 20.0:
		# One of his places, but one where nothing lies about that stops a car.
		var flat := boss.pilot.lands.filter(func(q: Vector2) -> bool: return boss.pilot._flat(q, LandlordPilot.ROOM, 1.6))
		var l := (flat if not flat.is_empty() else boss.pilot.lands).pick_random() as Vector2
		return data.on_ground(l.x, l.y)
	for i in 4000:
		var p := Vector3(randf_range(-180, 180), 0, randf_range(-180, 180))
		if not Game.arena.map.flow.on_land(p.x, p.z) or not boss.pilot._flat(Vector2(p.x, p.z), room, 1.6):
			continue
		p.y = data.height(p.x, p.z)
		return p
	return Vector3.ZERO


## Him too, without waiting for him to get there.
func _hang(at: Vector2) -> void:
	at = at.clamp(Vector2.ONE * -LandlordPilot.EDGE, Vector2.ONE * LandlordPilot.EDGE)
	boss.flight.stand(Vector3(at.x, boss.pilot.hover(at.x, at.y), at.y), 0.0, Net.now())
	boss.pilot.goal = at
	boss.move.kind = "cruise"


## The same, so that he can see the car from there.
func _hang_over(at: Vector3, far: float) -> void:
	var turn := randf() * TAU
	for i in 12:
		var p := Vector2(at.x, at.z) + Vector2(far, 0.0).rotated(turn + TAU * i / 12.0)
		_hang(p)
		if absf(p.x) < 180.0 and absf(p.y) < 180.0 and not boss._eyes.blocked(Vector3(p.x, boss.pilot.hover(p.x, p.y) - 10.8, p.y), at + Vector3.UP * 0.8):
			return


# --- Gas ----------------------------------------------------------------------------------------------------------------------

const WAYS: Array[String] = ["still", "straight", "circle", "weave", "right"]

## Four cars at once, each of them with an idea of its own, and a bill for every one of them as if it were alone.
func _gas() -> void:
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	var wrong := 0                      # Hit without touching the ring, or the other way round.
	var out: Dictionary[String, Array] = {}
	for w in WAYS:
		out[w] = [0, 0, 0.0]
	# Whoever does the right thing, but was nearly standing when the ring came: that is the same as standing still.
	out["slow"] = [0, 0, 0.0]
	var fast: Dictionary[GasBill.Bottle, float] = {}
	_rest(false)
	_drivers(false)
	var taken: Dictionary[int, float] = {}
	var note := func(slot: int, dmg: float, _from: Vector3) -> void: taken[slot] = float(taken.get(slot, 0.0)) + dmg
	Game.cars.hurt_by.connect(note)
	for n in 16:
		var ways: Dictionary[int, String] = {}
		var at: Array[Vector3] = []
		for i in cars.size():
			var p := _field(30.0)
			while at.any(func(q: Vector3) -> bool: return q.distance_to(p) < 45.0):
				p = _field(30.0)
			at.append(p)
			ways[cars[i].slot] = WAYS[(n + i) % WAYS.size()]
			p.y = Game.ground(p) + 0.5
			cars[i].place(Transform3D(Basis(Vector3.UP, randf() * TAU), p))
		_hang(Vector2.ZERO)
		drive = func() -> void:
			for c in cars:
				c.battery = 100.0
				c.safe = 0.0
				c.hp = c.full_hp()
				match ways[c.slot]:
					"still": c.control.clear()
					"straight": _steer(c, 0.0, 1.0)
					"circle": _steer(c, 0.4, 1.0)
					"weave": _steer(c, 0.9 if fmod(Net.now(), 1.1) < 0.55 else -0.9, 1.0 if fmod(Net.now(), 1.7) < 1.1 else -0.4)
					"right": _dodge(c)
		var bill: Array[PackedVector3Array] = [PackedVector3Array()]
		for c in cars:
			bill[0].append_array(GasBill.address([c]))
		boss._do("gas", 5.6, 0.9, bill[0], 0.0, 1.0)
		boss._free = INF
		var t0 := boss.move.t0
		taken.clear()
		while Net.now() < t0 + 6.0:
			var due: Array[GasBill.Bottle] = []
			for b in boss._gas.bottles:
				if b.to != Vector3.INF and not fast.has(b):
					fast[b] = Game.cars.get_car(b.slot).linear_velocity.length()
				if b.to != Vector3.INF and b.hits - Net.now() < 0.02:
					due.append(b)
			await get_tree().physics_frame
			await get_tree().process_frame
			for b in due:
				if b in boss._gas.bottles:
					continue
				var c := Game.cars.get_car(b.slot)
				var hit := float(taken.get(c.slot, 0.0)) > 20.0
				var o := out["slow" if ways[c.slot] == "right" and fast[b] < 18.0 else ways[c.slot]]
				o[1] += 1
				o[2] += float(taken.get(c.slot, 0.0)) / c.full_hp()
				var d := c.global_position - b.to
				var flat := Vector2(d.x, d.z).length()
				if hit and ways[c.slot] == "right" and App.has("log"):
					var near := ""
					for a in 12:
						var q := _from_above(c.global_position) + Vector2(5.0, 0.0).rotated(TAU * a / 12.0)
						near += "#" if boss.pilot.top_at(q.x, q.y) > Game.arena.map.data.height(q.x, q.y) + 0.9 else "."
					print("      right, bill %d: %.1f m from the middle of it, %.0f m/s, fell %.2f s ago, edge %.0f m, something low round it %s, hp taken %.0f, others near %s" % [b.i, flat, c.linear_velocity.length(), Net.now() - b.st, MapData.up_the_edge(c.global_position.x, c.global_position.z), near, float(taken.get(c.slot, 0.0)),
						cars.filter(func(x: Car) -> bool: return x != c and x.global_position.distance_to(c.global_position) < 12.0).map(func(x: Car) -> String: return ways[x.slot])])
				if hit:
					o[0] += 1
					# It may have been the one next to it, in the same moment.
					if not due.any(func(x: GasBill.Bottle) -> bool: return Horde.car_gap(c, Vector3(x.to.x, c.middle().y, x.to.z)) <= GasBill.WIDE * 0.97 and absf(c.global_position.y - x.to.y) <= 4.6):
						wrong += 1
						print("      %s hit at %.2f m without touching the ring" % [ways[c.slot], flat])
				elif flat < 4.6 and absf(d.y) < 4.0 and c.alive:
					wrong += 1
					print("      %s %.2f m from the middle and nothing happened (%.1f up)" % [ways[c.slot], flat, d.y])
			taken.clear()
		drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	for w: String in out:
		out[w][2] /= maxf(out[w][1] / 4.0, 1.0)
		print("   %-9s %2d of %2d hit, %.2f cars for a bill" % [w, out[w][0], out[w][1], out[w][2]])
	_ok(wrong == 0, "what the ring says is what happens (%d times not)" % wrong)
	_ok(out["still"][0] >= out["still"][1] * 0.5, "standing still is wrong")
	_ok(out["straight"][0] + out["circle"][0] >= (out["straight"][1] + out["circle"][1]) * 0.22, "so is going on as before, straight on or in circles")
	_ok(out["right"][0] <= out["right"][1] * 0.1, "but there is a way out")


func _steer(c: Car, a: float, go: float, nitro := false) -> void:
	c.control.clear()
	c.control.steer = a
	c.control.throttle = go
	c.control.boost = nitro


## Sees a ring, needs 0.35 s, and then does whatever gets it furthest away from there: on with the nitro, or hard on the brakes.
func _dodge(c: Car) -> void:
	var p := c.global_position
	var v := Vector2(c.linear_velocity.x, c.linear_velocity.z)
	var fwd := Vector2(-c.global_basis.z.x, -c.global_basis.z.z).normalized()
	for b in boss._gas.bottles:
		if b.slot != c.slot or b.to == Vector3.INF or Net.now() < b.st + 0.35:
			continue
		var left := maxf(b.hits - Net.now(), 0.02)
		var to := Vector2(b.to.x - p.x, b.to.z - p.z)
		var fast := v.length()
		var stop := minf(left, fast / 62.0)
		var on := (v * left + fwd * 13.0 * left * left - to).length()
		var off := (v * stop * 0.5 - to).length()
		if off > on:
			_steer(c, 0.0, -1.0 if fast > 2.0 else 0.0)
		else:
			_steer(c, 0.0, 1.0, true)
		return
	_steer(c, 0.3, 1.0)


func _drivers(yes: bool) -> void:
	for d in get_tree().root.find_children("*", "", true, false):
		if d is BotDriver:
			d.set_physics_process(yes)


# --- The inspection -----------------------------------------------------------------------------------------------------------

func _look() -> void:
	var full := me.full_hp()
	# In the open.
	var at := _field(26.0)
	await _inspected(at, Vector3.INF, 1)
	_ok(blows == 1 and absf(lost - full * 0.9) < full * 0.02, "in the open: %.0f %% of a car" % (100.0 * lost / full))
	# Behind whatever he thinks they could hide behind, all over the table.
	var held := 0
	var n := 0
	var none := 0
	var swings := 0.0
	for i in int(App.opt("looks", "25")):
		var p := _field(6.0)
		_put(p)
		_hang(Vector2(p.x, p.z) + Vector2(randf_range(12.0, 70.0), 0.0).rotated(randf() * TAU))
		await _ticks(6)
		if not boss.inspect([me]):
			none += 1
			continue
		n += 1
		boss._free = INF
		_fresh()
		var m := boss.move
		var meant_ := boss._will_be(boss._post, m.t0 + Inspection.shot_at(m)) + Vector3.UP * Landlord.SEES.y
		await _until(m.t0 + m.num + 0.5)
		_put(boss._eyes.marks[0].spot)
		drive = func() -> void: _steer(me, 0.0, 0.0 if me.speed < 1.0 else -signf(me.linear_velocity.dot(-me.global_basis.z)))
		await _until(m.t0 + Inspection.shot_at(m) - 0.02)
		var meant: Vector3 = meant_
		var eye := boss._xf * Landlord.SEES
		swings = maxf(swings, eye.distance_to(meant))
		var say := "seen %s from the place, %.0f m from his eye, which is %s from where it was reckoned with; from there it would have been %s, and the place %s" % [(me.global_position - boss._eyes.marks[0].spot).snappedf(0.1), eye.distance_to(me.middle()), (eye - meant).snappedf(0.1),
			"dark" if boss._eyes.blocked(meant, me.middle()) else "lit, too", "dark" if boss._eyes.blocked(eye, boss._eyes.marks[0].spot + Vector3.UP * 0.8) else "lit"]
		await _until(m.t0 + Inspection.shot_at(m) + 0.2)
		if blows == 0:
			held += 1
		else:
			print("      ", say)
		if blows > 0 and boss._eyes.marks[0].seen == false:
			bad += 1
			print("   BAD hit although he was not seen")
		drive = Callable()
	_ok(held == n and n >= 10, "%d of %d places to hide hold, in %d cases there was none; his eye is %.1f m from where it was reckoned with at most" % [held, n, none, swings])
	# Somebody in front, somebody beside the line, and somebody behind a wall.
	await _company()
	# On the run from light to shadow and back: it counts where they are in that moment.
	await _edge()
	# Nowhere to go: nobody is looked at.
	var lonely := 0
	var wrongly := 0
	for i in 400:
		var p := _field(14.0)
		_put(p)
		var eye := p + Vector3(40.0, 16.0, 0.0).rotated(Vector3.UP, randf() * TAU)
		if i % 20 == 0:
			await get_tree().physics_frame
		me.global_position = p
		var spot := boss._eyes.shelter(eye, me)
		if spot == Vector3.INF:
			lonely += 1
		elif not boss._eyes.blocked(eye, spot + Vector3.UP * 0.7) or spot.distance_to(p) > 31.0:
			wrongly += 1
	_ok(wrongly == 0, "looked for cover from 400 open places: none in %d of them, wrong in %d" % [lonely, wrongly])
	# A lurch in between, and nobody is shot.
	at = _field(20.0)
	_put(at)
	_hang(Vector2(at.x + 40.0, at.z))
	await _ticks(5)
	if boss.inspect([me]):
		boss._free = INF
		_fresh()
		await _until(boss.move.t0 + boss.move.num + 1.5)
		boss._do("lurch", 3.4, 0.2, PackedVector3Array(), 0, 1.0)
		boss._free = INF
		await _secs(4.0)
		_ok(blows == 0, "a boiler less in the middle of it, and he forgets what he was doing")


## Looks at the car there, which goes to `hide` when the light is on.
func _inspected(at: Vector3, hide: Vector3, _n: int) -> void:
	_put(at)
	_hang_over(at, 42.0)
	await _ticks(6)
	_fresh()
	_force([me], [hide])
	var m := boss.move
	await _until(m.t0 + m.num + 0.4)
	if hide != Vector3.INF:
		_put(hide)
	await _until(m.t0 + Inspection.shot_at(m) + 0.3)


## Without asking whether there is somewhere to go.
func _force(cars: Array, spots: Array) -> void:
	var pts := PackedVector3Array()
	for i in cars.size():
		pts.append(Vector3((cars[i] as Car).slot, Difficulty.at().look_secs, 0.0))
		pts.append(spots[i])
	boss._post = Vector2(boss.pos.x, boss.pos.z)
	boss._do("inspect", Inspection.DARK + Difficulty.at().look_secs + Inspection.AFTER, 0.3, pts, Inspection.DARK, 1.0)
	boss._free = INF


func _company() -> void:
	var friend: Car = null
	for c: Car in Game.cars.all.values():
		if c != me:
			friend = c
	var at := _field(26.0)
	for where: Array in [["between him and the car", 5.0, 0.0, true], ["a car's length beside the line", 5.0, 3.6, false], ["behind it", -4.0, 0.0, false]]:
		_put(at)
		_hang_over(at, 42.0)
		await _ticks(6)
		_fresh()
		friend.freeze = true
		_force([me], [Vector3.INF])
		var m := boss.move
		await _until(m.t0 + m.num + 2.0)
		var eye := boss._xf * Landlord.SEES
		var d := eye - me.middle()
		var p := me.global_position + Vector3(d.x, 0.0, d.z).normalized() * float(where[1]) + Vector3(-d.z, 0.0, d.x).normalized() * float(where[2])
		# On the line, so as high as that is there.
		p.y = me.global_position.y + maxf(d.y * float(where[1]) / Vector2(d.x, d.z).length(), 0.0)
		friend.place(Transform3D(Basis.IDENTITY, p))
		await _until(m.t0 + Inspection.shot_at(m) + 0.3)
		if App.has("log"):
			print("      friend %.2f m from the line, alive %s, safe %.1f, in the open %s" % [Geometry3D.get_closest_point_to_segment(friend.middle(), eye, me.middle()).distance_to(friend.middle()), friend.alive, friend.safe, not boss._eyes.blocked(eye, friend.middle())])
		_ok(blows == 1 and shot.has(friend.slot) == bool(where[3]), "a friend %s: the one meant %s, the friend %s" % [where[0], "hit" if blows else "not hit", "hit" if shot.has(friend.slot) else "not hit"])
		if not friend.alive:
			Game.cars.revive(friend.slot, 1.0)
	friend.freeze = true
	friend.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-196.0 + friend.slot * 5.0, -196.0) + Vector3.UP))


func _edge() -> void:
	var wrong := 0
	var seen := 0
	var n := 0
	for i in 14:
		var p := _field(6.0)
		_put(p)
		_hang(Vector2(p.x, p.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _ticks(6)
		if not boss.inspect([me]):
			continue
		boss._free = INF
		n += 1
		_fresh()
		var m := boss.move
		var w: Inspection.Mark = boss._eyes.marks[0]
		await _until(m.t0 + Inspection.shot_at(m) - 0.45)
		# Out of the shadow at full speed, or into it.
		var out := (w.aim - w.spot)
		out.y = 0.0
		out = out.normalized() if out.length() > 1.0 else Vector3.RIGHT
		_put(w.spot + out * (0.0 if i % 2 == 0 else 12.0), atan2(-out.x, -out.z) + (0.0 if i % 2 == 0 else PI), out * (26.0 if i % 2 == 0 else -26.0))
		var was := true
		while Net.now() < m.t0 + Inspection.shot_at(m) + 0.2:
			if blows == 0 and Net.now() <= m.t0 + Inspection.shot_at(m):
				was = not boss._eyes.blocked(boss._xf * Landlord.SEES, me.middle())
			await get_tree().physics_frame
		seen += 1 if blows else 0
		if (blows > 0) != w.seen:
			wrong += 1
		if App.has("log"):
			print("      blows %d, he saw %s, the last look before said %s, alive %s, move %s u %.2f" % [blows, w.seen, was, me.alive, boss.move.kind, Net.now() - m.t0])
	_ok(wrong == 0 and n > 5, "on the run through the edge of the shadow %d times: %d seen, %d times something else than what he saw" % [n, seen, wrong])


# --- The computer drivers -----------------------------------------------------------------------------------------------------

func _bots() -> void:
	_rest(false)
	_drivers(true)
	var hid := 0
	var all := 0
	var far := 0.0
	for i in 24:
		if all >= 12:
			break
		for c: Car in Game.cars.all.values():
			if c != me:
				c.freeze = false
				var p := _field(6.0)
				c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), p + Vector3.UP * 0.6))
				c.hp = c.full_hp()
		var c0: Car = Game.cars.all.values().filter(func(c: Car) -> bool: return c != me)[i % 3]
		await _ticks(3)                # A car is only where one puts it after the next tick.
		_hang(Vector2(c0.global_position.x, c0.global_position.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _secs(0.5)
		if not boss.inspect([c0]):
			if App.has("log"):
				print("      no: alive %s, at %s, he %.0f m away" % [c0.alive, c0.global_position.round(), Vector2(boss.pos.x - c0.global_position.x, boss.pos.z - c0.global_position.z).length()])
			continue
		boss._free = INF
		all += 1
		var m := boss.move
		var w: Inspection.Mark = boss._eyes.marks[0]
		if App.has("log"):
			var d: BotDriver = null
			for q in get_tree().root.find_children("*", "", true, false):
				if q is BotDriver and (q as BotDriver).car == c0:
					d = q
			for k in 9:
				await _secs(0.5)
				print("        %.1f s: %s %.0f m/s, hides %s, goal %.1f m off, place %.1f m off, thr %.1f st %.1f, out %.1f back %.1f" % [Net.now() - m.t0, c0.global_position.snappedf(0.1), c0.speed, d._hides, d.goal.distance_to(c0.global_position), w.spot.distance_to(c0.global_position), c0.control.throttle, c0.control.steer, d._out_t, d._back])
		await _until(m.t0 + Inspection.shot_at(m) - 0.02)
		far += c0.global_position.distance_to(w.spot)
		await _until(m.t0 + Inspection.shot_at(m) + 0.2)
		hid += 0 if w.seen else 1
		if App.has("log"):
			print("      %s, %.1f m from the place, %s" % ["seen" if w.seen else "hidden", c0.global_position.distance_to(w.spot), c0.global_position.snappedf(0.1)])
		if not c0.alive:
			Game.cars.revive(c0.slot, 1.0)
	_ok(hid > all * 0.55, "computer drivers hide in %d of %d cases, %.1f m from the place on average" % [hid, all, far / maxf(all, 1.0)])


# --- Little helpers -----------------------------------------------------------------------------------------------------------

func _ok(yes: bool, what: String) -> void:
	if not yes:
		bad += 1
	print("   ", "ok  " if yes else "BAD ", what)


func _until(t: float) -> void:
	while Net.now() < t:
		await get_tree().physics_frame


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _secs(s: float) -> void:
	await _ticks(roundi(s * 120.0))


# --- The top ------------------------------------------------------------------------------------------------------------------

## Down, without the way there: he lies at a place where he could have come down.
func _down(at := Vector2.INF) -> void:
	# Only then does he know from where he can get away again: see _come_down.
	boss._ready_to_mow()
	boss._top.finish()
	if at == Vector2.INF:
		at = boss.pilot.lands.pick_random()
	var g := Game.arena.map.data.on_ground(at.x, at.y)
	boss._mow.way.clear()
	boss._do("fall", Landlord.DROP + Landlord.WOBBLE + 0.4, 0.0, PackedVector3Array([Vector3.ZERO, g]), 0.0, 1.0)
	boss.move.t0 -= Landlord.DROP + Landlord.WOBBLE
	boss.move.at = g
	boss._free = INF
	await _ticks(3)


## Nothing in the way of a car that goes `on` while it thinks and then sideways, out of there: not even a low box.
func _drivable(p: Vector2, out: Vector2, on: Vector2) -> bool:
	for k in range(0, 15):
		for side: float in [-2.0, 0.0, 2.0]:
			for from: Vector2 in ([p] if on == Vector2.ZERO else [p, p + on * 9.0, p + on * 18.0, p + on * 27.0]):
				var q := from + out * (k * 2.0) + out.orthogonal() * side
				if not Game.arena.map.flow.can_stand(q.x, q.y) or Game.arena.map.data.is_blocked(q.x, q.y) or boss.pilot.top_at(q.x, q.y) > Game.arena.map.data.height(q.x, q.y) + 0.9:
					return false
	return true


static func _from_above(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


func _mow_at(c: Car) -> void:
	boss.go("mow", c)


func _mowing() -> bool:
	return boss.move.kind == "mow"


## Whoever is on him, under him or next to him when he gets up is rid of him in time, however heavy, and nobody is hurt by that, or comes
## down where his blades are going to be a moment later.
func _stand() -> void:
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	_drivers(false)
	_rest(false)
	var hurt := 0
	var close := 0
	var ahead := 0
	var n := 0
	var hp: Dictionary[int, float] = {}
	var note := func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why in ["mower", "estate"]:
			hp[slot] = float(hp.get(slot, 0.0)) + dmg
	Game.cars.hurt_by.connect(note)
	var were: Array[Content.CarDef] = []
	for c in cars:
		were.append(c.def)
	for k in int(App.opt("stands", "10")):
		await _down()
		var mid := boss.pos
		for i in cars.size():
			var a := TAU * (i + k * 0.37) / cars.size()
			var r: float = [3.0, 9.0, 16.0, 26.0][i]
			var p := mid + Vector3(r, 0.0, 0.0).rotated(Vector3.UP, a)
			# Every other one up on his roofs.
			p.y = (boss._xf * Vector3(0.0, 9.0, 0.0)).y + 6.0 if (i + k) % 2 == 0 and r < 20.0 else Game.ground(p) + 0.5
			# The lightest and the heaviest there are, in turn.
			cars[i].def = Content.cars[["fat_tony", "widowmaker", "repo"][(i + k) % 3]]
			cars[i].place(Transform3D(Basis(Vector3.UP, a), p))
			if not cars[i].alive:
				Game.cars.revive(cars[i].slot, 1.0)
		await _secs(0.5)
		hp.clear()
		_mow_at(cars[0])
		var t0 := boss.move.t0
		var trail: Dictionary[int, String] = {}
		drive = func() -> void:
			for c in cars:
				c.hp = c.full_hp()
				c.control.clear()
				if Engine.get_physics_frames() % 24 == 0:
					trail[c.slot] = "%s %.1f/%.1f" % [trail.get(c.slot, ""), boss._mow.sees(c, Net.now()).x, c.global_position.y - Game.ground(c.global_position)]
		await _until(t0 + Mower.UP)
		for c in cars:
			n += 1
			var who := "%d, weight %.2f," % [c.slot, c.def.mass]
			if hp.has(c.slot):
				hurt += 1
				print("      %s was hurt by it: %.0f" % [who, hp[c.slot]])
			if boss._mow.sees(c, Net.now()).x < Mower.WIDE:
				close += 1
				print("      %s is still %.1f m from the middle; every fifth of a second, far from him and up:%s" % [who, boss._mow.sees(c, Net.now()).x, trail.get(c.slot, "")])
				continue
			var near := boss._mow.way.nearest(_from_above(c.global_position), Net.now(), Net.now() + 1.0)
			if near.x < Mower.WIDE:
				ahead += 1
				print("      %s lies %.1f m from the middle of his way, %.1f s before he is there" % [who, near.x, near.y])
		drive = Callable()
	for i in cars.size():
		cars[i].def = were[i]
	Game.cars.hurt_by.disconnect(note)
	_ok(hurt == 0 and close == 0, "%d cars on him, under him and around him when he gets up: %d hurt, %d not clear of him" % [n, hurt, close])
	_ok(ahead == 0, "%d of them have come down where his blades are within a second" % ahead)


## Where he goes: where the carpet lay, never off the table, never through anything tall, never standing still.
func _way() -> void:
	_drivers(false)
	_rest(false)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	var spins: Array[float] = []
	var knocks: Array[int] = []
	var own := 0                       # Knocks nobody had a hand in.
	var worst := 0.0
	var out := -999.0
	var through := 0
	var crawls := 0
	var ticks := 0
	var fastest := 0.0
	var tight := INF
	var ends := 0
	var costs := 0.0
	var places: Array[int] = [0, 0, 0]
	var met: Array = [0]
	var note := func(slot: int, _dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "mower":
			met[0] += 1
	Game.cars.hurt_by.connect(note)
	drive = func() -> void:
		for c in cars:
			c.battery = 100.0
			if not c.alive:
				Game.cars.revive(c.slot, 1.0)
			c.hp = c.full_hp()
			_steer(c, sin(Net.now() * 0.6 + c.slot * 2.0) * 0.6, 1.0)
			if c.speed < 2.0 and c.grounded:
				_steer(c, 0.8, -1.0)
	for k in int(App.opt("spins", "4")):
		await _down()
		health = [0.5, 0.3, 0.1][k % 3]
		boss.hp = boss.max_hp * health
		for c in cars:
			var p := _field(30.0)
			c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), p + Vector3.UP * 0.5))
		_mow_at(cars[k % cars.size()])
		var t0 := boss.move.t0
		var told: Array[Vector3] = []
		var next := 0.0
		var seen := 0
		var diary := ""
		var data := Game.arena.map.data
		while _mowing():
			await get_tree().physics_frame
			var now := boss._pt
			if Net.now() > next:
				next = Net.now() + 0.1
				for s: float in [0.3, 0.8, Mower.SHOWN]:
					var q := boss._mow.way.place(now + s)
					told.append(Vector3(q.x, now + s, q.y))
			if App.has("log") and Engine.get_physics_frames() % 24 == 0 and not boss._mow.way.pieces.is_empty():
				var l := boss._mow.way.last()
				diary += "%s%s%s " % [["A", "O", "H"][boss._top.does], "w" if boss._top.wild else "", str(boss._top._way_on(l.at, l.yaw)) + ("" if boss._top._plan.is_empty() else "+")]
				if boss._top.bounced > seen:
					seen = boss._top.bounced
					print("      %.1f s: knocked at %s, %d of %d on purpose, %s" % [now - t0, l.at.round(), boss._top.lured, seen, diary.right(90)])
			var p := Vector2(boss.pos.x, boss.pos.z)
			for i in range(told.size() - 1, -1, -1):
				if told[i].y <= now:
					worst = maxf(worst, Vector2(told[i].x, told[i].z).distance_to(boss._mow.way.place(told[i].y)))
					told.remove_at(i)
			ticks += 1
			if ticks % 6 == 0:
				for c in cars:
					var q := Vector2(c.global_position.x, c.global_position.z)
					places[0] += 1
					places[1] += 1 if MapData.up_the_edge(q.x, q.y) > -36.0 else 0
					for a in 8:
						var w := q + Vector2(12.0, 0.0).rotated(TAU * a / 8.0)
						if boss.pilot.top_at(w.x, w.y) > data.height(w.x, w.y) + 9.0:
							places[2] += 1
							break
			out = maxf(out, MapData.up_the_edge(p.x, p.y))
			if boss.pilot.top_at(p.x, p.y) > data.height(p.x, p.y) + 8.0:
				through += 1
			var fast := boss._mow.way.pace(now).length()
			fastest = maxf(fastest, fast)
			if now > t0 + Mower.UP + 0.9 and fast < 17.0:
				crawls += 1
			for piece in boss._mow.way.pieces:
				if absf(piece.bend) > 0.0001:
					tight = minf(tight, 1.0 / absf(piece.bend))
			if now > t0 + 60.0:
				break
		spins.append(boss._mow.way.stops() - t0 - Mower.UP)
		knocks.append(boss._top.bounced)
		own += boss._top.bounced - boss._top.lured
		var end := Vector2(boss.move.at.x, boss.move.at.z)
		if boss.move.kind == "dizzy" and boss.pilot._flat(end, 18.0, 4.6):
			ends += 1
		else:
			print("      he lies at %s, and there is something in the way" % end.round())
		await _until(boss._free - 0.5)
	drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	health = 0.6
	print("   spins of %s s, thrown back %s times, up to %.0f m/s, bends down to %.0f m, %d cars run over" % [str(spins.map(func(x: float) -> float: return snappedf(x, 0.1))), str(knocks), fastest, tight, met[0]])
	print("   cars near the edge %.0f %% of the time, near something tall %.0f %%" % [100.0 * places[1] / places[0], 100.0 * places[2] / places[0]])
	print("   ", boss._top.knows())
	# How often that is over many of them says topway.gd.
	_ok(own * 3 <= spins.size() and spins.min() > 11.0 and spins.reduce(func(a: float, b: float) -> float: return a + b) / spins.size() > 14.0, "he spins for about sixteen seconds, and runs into things by himself %d times" % own)
	_ok(worst < 1.0, "the carpet is never wrong by more than %.2f m" % worst)
	_ok(out < -10.0, "he stays on the table: his middle never further out than %.0f m before the edge" % -out)
	_ok(through == 0, "he goes through nothing tall (%d of %d ticks)" % [through, ticks])
	_ok(crawls == 0, "he never stands still (%d of %d ticks)" % [crawls, ticks])
	_ok(ends == spins.size(), "%d of %d times he falls over where there is room" % [ends, spins.size()])


## Somebody parks behind something tall, and he has them in front of him. That has to cost him.
func _lure() -> void:
	_drivers(false)
	_rest(true)
	# Nobody else to go for: the others stand in a corner he cannot get to, and would keep him busy.
	for c: Car in Game.cars.all.values():
		c.alive = c == me
	health = 0.3
	var pilot := boss.pilot
	var top: TopPilot = boss._top
	var n := 0
	var hit := 0
	var safe := 0
	var short := 0.0
	if top == null:
		await _down()
		_mow_at(me)
		top = boss._top
		await _down()
	# Places like that are rare among those where he may come down, but looking for them costs next to nothing.
	for k in 6000:
		if n >= 5:
			break
		var l := pilot.lands.pick_random() as Vector2
		var p := l + Vector2(randf_range(55.0, 75.0), 0.0).rotated(randf() * TAU)
		if not Game.arena.map.data.inside(p.x, p.y, 24.0) or not pilot._flat(p, 5.0, 1.6) or not Game.arena.map.flow.on_land(p.x, p.y):
			continue
		# A wall close to the car, and room for him up to there.
		var wall := 0.0
		for s in range(6, 24, 3):
			var q := p.move_toward(l, s)
			if wall == 0.0 and pilot.top_at(q.x, q.y) > Game.arena.map.data.height(q.x, q.y) + 9.0:
				wall = s
		if wall == 0.0:
			continue
		if top.shut(l.move_toward(p, 20.0)):
			continue
		await _down(l)
		n += 1
		_put(Vector3(p.x, 0.0, p.y))
		_fresh()
		drive = func() -> void: me.control.clear()
		_mow_at(me)
		var t0 := boss.move.t0
		var diary := ""
		while _mowing() and Net.now() < t0 + 30.0 and top.bounced == 0:
			await get_tree().physics_frame
			if Engine.get_physics_frames() % 36 == 0 and top.way.last():
				diary += "%s%s%d/%.0f " % [["A", "O", "H"][top.does], "w" if top.wild else "", top.mark, top.way.last().at.distance_to(p)]
		hit += 1 if top.lured > 0 else 0
		safe += 1 if blows == 0 else 0
		short += top.spin
		if App.has("log"):
			print("      behind a wall %.0f m away, he at %s and it at %s: knocked %d times, %d on purpose, after %.1f s, %d blows" % [wall, l, p.round(), top.bounced, top.lured, Net.now() - t0, blows])
			if top.lured == 0:
				print("         what he was after, and how far it was: ", diary)
	drive = Callable()
	health = 0.6
	for c: Car in Game.cars.all.values():
		c.alive = true
	_ok(n >= 4 and hit >= n * 0.6, "somebody behind something tall: in %d of %d cases he runs into it, and %d of them had not been hit by then" % [hit, n, safe])


## A car that has just got the front edge of the carpet under its wheels, so many metres from the middle of it. Which of them get out?
func _out() -> void:
	_drivers(false)
	_rest(false)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	var cut: Dictionary[int, bool] = {}
	var tries := {}                     # Who tries it right now, and since when.
	var soonest := [99.0]
	var clear: Dictionary[int, float] = {}    # Who has been off the carpet since, and when that was.
	var note := func(slot: int, _dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "mower":
			if tries.has(slot) and not cut.has(slot) and (App.has("log") or tries[slot][0] != "towards"):
				var c := Game.cars.get_car(slot)
				var t: Array = tries[slot]
				var d := _from_above(c.global_position) - (t[4] as Vector2)
				var w := (t[5] as Vector2)
				print("      %s %s %.1f m off: hit after %.2f s, %.1f m from his middle; it has come %.1f m towards him and %.1f m aside, %.0f m/s now" % [t[0], "with nitro" if t[1] else "without", absf(t[2]), boss._pt - float(t[6]), _from_above(c.global_position).distance_to(boss._mow.way.place(boss._pt)), -d.dot(w), d.dot(w.orthogonal()) * signf(t[2]), c.linear_velocity.length()], ", and had been off the carpet %.2f s after it came" % clear[slot] if clear.has(slot) else "")
			if tries.has(slot) and not cut.has(slot) and tries[slot][0] == "towards":
				soonest[0] = minf(soonest[0], boss._pt - float(tries[slot][6]))
			cut[slot] = true
	Game.cars.hurt_by.connect(note)
	var sum: Dictionary[String, Array] = {}
	# What there is to try: how it stands or drives, with the nitro or without, and how far from the middle.
	var todo: Array = []
	for round_ in int(App.opt("rounds", "2")):
		for style: String in App.opt("styles", "still,across,along,towards").split(","):
			for nitro: bool in [true, false]:
				for x: float in [0.5, -3.0, 10.0, -16.0]:
					todo.append([style, nitro, x * (1.0 if randf() < 0.5 else -1.0)])
	todo.shuffle()
	health = float(App.opt("health", "0.3"))
	var spin := 0
	var until := Net.now() + float(App.opt("patience", "260"))
	while not todo.is_empty() and Net.now() < until:
		if not _mowing() or boss._mow.way.stops() < INF or boss._mow.way.end() < Net.now() + Mower.SHOWN:
			boss.hp = boss.max_hp * health
			await _down()
			spin += 1
			_rest(true)
			me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-190.0, -196.0) + Vector3.UP))
			_mow_at(cars[0])
			await _until(boss.move.t0 + Mower.UP + 0.9)
			_rest(false)
			continue
		await _ticks(4)
		var now := boss._pt
		var way := boss._mow.way
		var tip := way.place(now + Mower.SHOWN)
		var v := way.pace(now + Mower.SHOWN)
		if v.length() < 20.0:
			continue
		var fwd := v.normalized()
		var tried: Dictionary[int, Array] = {}
		var side: Dictionary[int, Vector2] = {}
		for c in cars:
			for k in todo.size():
				var x: float = todo[k][2]
				var p := tip + fwd * sqrt(Mower.WIDE * Mower.WIDE - x * x) + fwd.orthogonal() * x
				var out := fwd.orthogonal() * signf(x)
				if tried.values().any(func(o: Array) -> bool: return (o[3] as Vector2).distance_to(p) < 6.0) or not Game.arena.map.data.inside(p.x, p.y, 20.0) \
						or way.nearest(p, now, now + Mower.SHOWN - 0.05).x < Mower.WIDE - 1.0 or not boss.pilot._flat(p, 6.0, 1.6) or not boss.pilot._flat(p + out * 14.0, 9.0, 1.6) or not boss.pilot._flat(p + out * 26.0, 7.0, 2.0) \
						or not _drivable(p, out, fwd * ({"along": 1.0, "towards": -1.0}.get(todo[k][0], 0.0) as float)):
					continue
				var t: Array = todo.pop_at(k)
				t.append_array([p, p, fwd, now])
				tried[c.slot] = t
				tries[c.slot] = t
				side[c.slot] = out
				var nose: Vector2 = {"still": out, "across": out, "along": fwd, "towards": -fwd}[t[0]]
				c.place(Transform3D(Basis(Vector3.UP, atan2(-nose.x, -nose.y)), Game.arena.map.data.on_ground(p.x, p.y) + Vector3.UP * 0.4), Vector3(nose.x, 0.0, nose.y) * (0.0 if t[0] == "still" else 24.0))
				break
		if tried.is_empty():
			continue
		cut.clear()
		clear.clear()
		tries.clear()
		tries.merge(tried)
		drive = func() -> void:
			for c in cars:
				c.battery = 100.0
				c.hp = c.full_hp()
				if not tried.has(c.slot):
					continue
				if not clear.has(c.slot) and way.nearest(_from_above(c.global_position), Net.now(), Net.now() + Mower.SHOWN).x > Mower.WIDE + 1.0:
					clear[c.slot] = Net.now() - now
				if Net.now() < now + 0.35:
					_steer(c, 0.0, 0.0 if tried[c.slot][0] == "still" else 1.0)
					continue
				var out: Vector2 = side[c.slot]
				var nose := -c.global_basis.z
				var err := angle_difference(atan2(-nose.x, -nose.z), atan2(-out.x, -out.y))
				_steer(c, clampf(-err * 2.5, -1.0, 1.0), 1.0, tried[c.slot][1] and absf(err) < 0.5)
				c.control.slide = absf(err) > 0.9 and c.speed > 10.0
		await _secs(Mower.SHOWN + 1.0)
		drive = Callable()
		for slot: int in tried:
			var key := "%-8s %s, %4.1f m off the middle" % [tried[slot][0], "with nitro   " if tried[slot][1] else "without nitro", absf(float(tried[slot][2]))]
			var a: Array = sum.get_or_add(key, [0, 0])
			a[1] += 1
			a[0] += 0 if cut.has(slot) else 1
	Game.cars.hurt_by.disconnect(note)
	var keys := sum.keys()
	keys.sort()
	var with := [0, 0]
	var without := [0, 0]
	for k: String in keys:
		print("   %s: %d of %d get out" % [k, sum[k][0], sum[k][1]])
		if k.begins_with("towards"):
			continue
		if k.contains("with nitro"):
			with[0] += sum[k][0]
			with[1] += sum[k][1]
		elif k.contains("10.0") or k.contains("16.0"):
			without[0] += sum[k][0]
			without[1] += sum[k][1]
	health = 0.6
	_ok(todo.size() < 8, "enough places to try it (%d left, %d spins)" % [todo.size(), spin])
	_ok(with[0] == with[1], "with the nitro %d of %d get off the carpet" % with)
	_ok(without[0] == without[1], "without it %d of %d, from everywhere but the middle third" % without)
	# Not judged: at 24 m/s towards each other the time it lies there is over after half of it, and nobody can turn in that.
	print("   who drives straight at him with 24 m/s gets %.2f s at the least" % soonest[0])


## His blades, on their own.
func _loose() -> void:
	_drivers(false)
	_rest(true)
	var hits := {"stays": 0, "jumps": 0, "leaves": 0}
	var wide := 0.0                     # How far from where it counts it is drawn.
	var n := 0
	health = 0.3
	for k in 12:
		await _down()
		var at := Vector2(boss.pos.x, boss.pos.z)
		var d := Vector2.ZERO
		var p := at
		for i in 24:
			d = Vector2.RIGHT.rotated(TAU * i / 24.0 + k)
			p = at + d * 52.0
			if boss.pilot._flat(p, 7.0, 1.6) and boss.pilot._flat(p + d.orthogonal() * 10.0, 6.0, 1.6) and boss.pilot._flat(at + d * 34.0, 6.0, 2.6):
				break
			p = at
		if p == at:
			continue
		n += 1
		for how: String in hits:
			_put(Vector3(p.x, 0.0, p.y), randf() * TAU)
			_fresh()
			await _ticks(20)
			var t0 := Net.now() + Mower.WAITS
			boss.tell("loose", [t0, k % 6, at + d * 20.0, atan2(-d.x, -d.y), 60.0])
			drive = func() -> void:
				me.control.clear()
				if how == "jumps" and me.grounded and boss._mow.jumps(me, boss._pt):
					me.control.jump = true
					me.control.jump_pressed = true
				elif how == "jumps" and not me.grounded:
					me.control.jump = true
				elif how == "leaves" and Net.now() > t0 - Mower.WAITS + 0.35:
					_steer(me, 0.0, 1.0)
			if how == "leaves":
				me.place(Transform3D(Basis(Vector3.UP, atan2(-d.orthogonal().x, -d.orthogonal().y)), me.global_position))
			var start := me.global_position
			var high := 0.0
			var off := 0.0
			while Net.now() < t0 + 2.0:
				var before := me.global_position
				await get_tree().physics_frame
				if blows == 0:
					high = maxf(high, me.global_position.y - Game.ground(me.global_position))
				elif start != Vector3.INF:
					if how != "stays":
						for r in boss._mow.runaways:
							print("      %s, %.2f s after it set off: %.1f m from its middle, %.1f m up, highest before that %.1f, %.0f m/s, %.1f m from where it stood, ground %.1f" % [how, boss._pt - r.t0, _from_above(before).distance_to(r.place(boss._pt)), before.y - Game.ground(before), high, me.linear_velocity.length(), _from_above(before).distance_to(_from_above(start)), Game.ground(before)])
					start = Vector3.INF
				for r in boss._mow.runaways:
					if r.node and Net.now() > r.t0 + 0.05 and Net.now() < r.t0 + r.far / Mower.RUNS - 0.05:
						off = maxf(off, _from_above(r.node.global_position).distance_to(r.place(Net.now())))
			wide = maxf(wide, off)
			drive = Callable()
			if blows > 0:
				hits[how] += 1
		boss._mow.stop()
	_ok(n >= 4 and hits["stays"] == n and hits["jumps"] == 0 and hits["leaves"] == 0, "a loose blade, %d times: hits %d who stay, %d who jump and %d who drive off" % [n, hits["stays"], hits["jumps"], hits["leaves"]])
	_ok(wide < 0.7, "it is drawn where it counts: %.2f m off at most" % wide)
	health = 0.6


## The computer drivers, while he mows: do they get out of his way?
func _duck() -> void:
	_rest(false)
	me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-190.0, -196.0) + Vector3.UP))
	health = 0.3
	_drivers(true)
	var a := [0, 0.0, 0.0]
	var count := func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "mower" and slot != me.slot:
			a[0] += 1
			a[1] += dmg / Game.cars.get_car(slot).full_hp()
	Game.cars.hurt_by.connect(count)
	for k in 4:
		boss.hp = boss.max_hp * health
		await _down()
		for c: Car in Game.cars.all.values():
			if c != me:
				c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), _field(30.0) + Vector3.UP * 0.5))
		await _ticks(3)
		_mow_at(Game.cars.nearest_alive(boss.pos))
		var t0 := Net.now()
		while _mowing() and Net.now() < t0 + 60.0:
			await get_tree().physics_frame
		a[2] += Net.now() - t0
	Game.cars.hurt_by.disconnect(count)
	health = 0.6
	_drivers(false)
	# They still drive at him more than people will. How much that costs them is for tools/balance/bosses.sh to say; here they only have to get
	# out of his way most of the times he comes for them, and that is four or five times in a spin.
	_ok(a[0] < 24, "three computer drivers, %.0f s of it: run over %d times in twelve spins, %.2f cars each" % [a[2], a[0], a[1] / 3.0])


# --- More than one at a time --------------------------------------------------------------------------------------------------

## Two are looked at together. The one who hides gets away with it, and the other one does not.
func _several() -> void:
	var say := ""
	for people in range(1, 9):
		say += str(Inspection.how_many(people))
	_ok(say == "11222333", "looked at together among one to eight people: %s" % " ".join(say.split("")))
	_rest(false)
	_drivers(false)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	var got: Dictionary[int, float] = {}
	var note := func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "inspection":
			got[slot] = float(got.get(slot, 0.0)) + dmg
	Game.cars.hurt_by.connect(note)
	drive = func() -> void:
		for c in cars:
			c.control.clear()
	var tries := 0
	var two := 0
	var wrong := 0
	var late := 0.0
	for i in 40:
		if two >= 7:
			break
		tries += 1
		var mid := _field(6.0)
		for c in cars:
			if not c.alive:
				Game.cars.revive(c.slot, 1.0)
			c.hp = c.full_hp()
			var p := mid
			for k in 30:
				p = Game.arena.map.data.on_ground(mid.x + randf_range(-32.0, 32.0), mid.z + randf_range(-32.0, 32.0))
				if Game.arena.map.flow.can_stand(p.x, p.z) and not Game.arena.map.data.is_blocked(p.x, p.z):
					break
			c.place(Transform3D(Basis.IDENTITY, p + Vector3.UP * 0.5))
		_hang(Vector2(mid.x, mid.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _ticks(12)
		if not boss.inspect(cars) or boss._eyes.marks.size() < 2:
			continue
		two += 1
		boss._free = INF
		got.clear()
		var m := boss.move
		await _until(m.t0 + m.num + 0.4)
		var a: Inspection.Mark = boss._eyes.marks[0]
		var b: Inspection.Mark = boss._eyes.marks[1]
		var ca := Game.cars.get_car(a.slot)
		ca.place(Transform3D(Basis.IDENTITY, a.spot + Vector3.UP * 0.4))
		await _until(m.t0 + Inspection.shot_at(m) - 0.05)
		late = maxf(late, absf(a.charge - b.charge))
		await _until(m.t0 + Inspection.shot_at(m) + 0.15)
		for w: Inspection.Mark in [a, b]:
			if w.seen != got.has(w.slot):
				wrong += 1
		if got.has(a.slot):
			wrong += 1
			print("      %d was hit where it should be safe" % a.slot)
		if App.has("log"):
			print("      %d at its place: %s, %d in the open: %s, hit: %s" % [a.slot, "seen" if a.seen else "hidden", b.slot, "seen" if b.seen else "hidden", got])
	drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	_ok(two >= 5 and wrong == 0 and late == 0.0, "two at once in %d of %d cases, %d times something else than what he saw" % [two, tries, wrong])
	_rest(true)


## Below 70 % once is not enough for him. The second time he looks from round the corner, 1.2 s after the first shot.
func _twice() -> void:
	_rest(true)
	var was := health
	var n := 0
	var again := 0
	var held := 0
	var same := 0
	var gap := Vector2(99.0, 0.0)
	health = 0.6
	for i in 40:
		if n >= 8:
			break
		boss.hp = boss.max_hp * health
		var p := _field(6.0)
		_put(p)
		_hang(Vector2(p.x, p.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _ticks(6)
		if not boss.inspect([me]):
			continue
		n += 1
		boss._free = INF
		_fresh()
		var m := boss.move
		var first: Inspection.Mark = boss._eyes.marks[0]
		drive = func() -> void: me.control.clear()
		await _until(m.t0 + m.num + 0.4)
		_put(first.spot)
		var shot_ := m.t0 + Inspection.shot_at(m)
		await _until(shot_ + 0.4)
		if boss.move == m or boss.move.kind != "inspect":
			continue
		again += 1
		boss._free = INF
		_fresh()
		var m2 := boss.move
		var on := m2.t0 + m2.num - shot_
		gap = Vector2(minf(gap.x, on), maxf(gap.y, on))
		var second: Inspection.Mark = boss._eyes.marks[0]
		await _until(m2.t0 + m2.num + 0.4)
		same += 1 if first.spot.distance_to(second.spot) < 2.0 else 0
		_put(second.spot)
		await _until(m2.t0 + Inspection.shot_at(m2) - 0.02)
		var off := Vector2(boss.pos.x, boss.pos.z).distance_to(boss._post)
		await _until(m2.t0 + Inspection.shot_at(m2) + 0.3)
		held += 1 if blows == 0 else 0
		if App.has("log"):
			print("      the second place is %.0f m from the first one, he %.1f m from where he wanted to be, the car %.1f m, %s" % [first.spot.distance_to(second.spot), off, me.global_position.distance_to(second.spot), "holds" if blows == 0 else "does not hold"])
		await _until(m2.t0 + Inspection.shot_at(m2) + 0.5)
		if boss.move.kind == "inspect" and boss.move != m2:
			bad += 1
			print("   BAD a third time")
	drive = Callable()
	_ok(n >= 6 and again >= n * 0.6, "below 70 %% he looks again in %d of %d cases" % [again, n])
	_ok(held == again, "%d of %d second places hide somebody, %d of them are the first one" % [held, again, same])
	_ok(again > 0 and gap.x > 1.1 and gap.y < 1.35, "%.2f to %.2f s from the shot to the next light" % [gap.x, gap.y])
	# Above it once will do.
	health = 0.8
	boss.hp = boss.max_hp * health
	var more := 0
	for i in 12:
		var p := _field(6.0)
		_put(p)
		_hang(Vector2(p.x, p.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _ticks(6)
		if boss.inspect([me]):
			more += 1 if boss._twice else 0
	_ok(more == 0, "above it once is enough")
	boss.move.kind = "cruise"
	boss._eyes.stop()
	health = was


## What is painted green on the ground is what people go by. Somebody reads it half a second after the light is on, drives into the middle of
## the next patch, and stays there. And his eye has to be where he meant to look from.
func _green() -> void:
	_rest(true)
	var was := health
	health = 0.8
	var n := 0
	var hit := 0
	var thin := 0
	var beside := 0.0
	var above := 0.0
	var far := PackedFloat32Array()
	var tries := 0
	var want := int(App.opt("greens", "12"))
	while n < want and tries < want * 3:
		tries += 1
		boss.hp = boss.max_hp * health
		var p := _field(6.0)
		_put(p)
		_hang(Vector2(p.x, p.z) + Vector2(randf_range(20.0, 75.0), 0.0).rotated(randf() * TAU))
		await _ticks(6)
		if not boss.inspect([me]):
			continue
		boss._free = INF
		_fresh()
		var m := boss.move
		var shot_ := m.t0 + Inspection.shot_at(m)
		var meant := boss._will_be(boss._post, shot_)
		# With a foot on the brake: the edge of the table is a slope.
		drive = func() -> void: _steer(me, 0.0, 0.0 if me.speed < 1.0 else -signf(me.linear_velocity.dot(-me.global_basis.z)))
		await _until(m.t0 + m.num + 0.5)
		var to := _middle_of_the_green()
		if to == Vector3.INF:
			thin += 1
			await _until(shot_ + 0.3)
			continue
		n += 1
		far.append(_from_above(to).distance_to(_from_above(me.global_position)))
		_put(to)
		await _until(shot_ - 0.01)
		var eye := boss.pos
		beside = maxf(beside, _from_above(eye).distance_to(_from_above(meant)))
		above = maxf(above, absf(eye.y - meant.y))
		await _until(shot_ + 0.3)
		if blows > 0:
			hit += 1
			print("      hit at %s, %.1f m from the middle of the green; his eye %.1f m beside where he meant to be, %.1f m above it" % [me.global_position.round(), _from_above(to).distance_to(_from_above(me.global_position)), _from_above(eye).distance_to(_from_above(meant)), eye.y - meant.y])
	drive = Callable()
	far.sort()
	_ok(n >= want * 0.6 and hit == 0, "in the middle of the green: hit %d of %d times (the next patch is %.0f m away on average, %.0f at most; %d times there was none wide enough)" % [hit, n, far[far.size() / 2], far[-1], thin])
	_ok(beside < 1.0 and above < 1.0, "his eye is %.1f m beside and %.1f m above or below where he meant to look from, at most" % [beside, above])
	boss.move.kind = "cruise"
	boss._eyes.stop()
	health = was


## The nearest place with green all round it for more than the length of a car, as it is painted now.
func _middle_of_the_green() -> Vector3:
	var s := boss._eyes._shade
	var c := me.global_position
	var best := Vector3.INF
	var least := 1e9
	var reach := roundi(Shade.ROUND) - 3
	for oz in range(-reach, reach + 1):
		for ox in range(-reach, reach + 1):
			var x := roundi(c.x) + ox
			var z := roundi(c.z) + oz
			var d := Vector2(ox, oz).length()
			if d > reach or d >= least or Game.arena.map.data.is_blocked(x, z) or not Game.arena.map.flow.can_stand(x, z) or Game.arena.map.data.normal(x, z).y < 0.96:
				continue           # On the edge of the table a car slides out of it again, brakes or not.
			var all := true
			for k in 49:
				if s._dark[posmod(z + k / 7 - 3, Shade.N) * Shade.N + posmod(x + k % 7 - 3, Shade.N)] == 0:
					all = false
					break
			if all:
				least = d
				best = Vector3(x, 0.0, z)
	return best


# --- When he has no more spin -------------------------------------------------------------------------------------------------

## Cuts his spin short, so that one does not have to wait for it, and waits until he runs down.
func _run_out() -> void:
	await _until(boss.move.t0 + Mower.UP + 1.2)
	boss._top.spin = 0.4
	while _mowing():
		await get_tree().physics_frame


## A fight must not stand still. In one of them a computer driver kept going back to the same corner for seven minutes because its friend
## lay on the other side of it. Can people get out of there, and is there always somewhere they can drive to and shoot at him from?
const CORNER := Vector2(43.0, -130.0)

func _reach() -> void:
	_drivers(false)
	_rest(true)
	health = 0.3
	var got := 0
	for i in 8:
		var a := TAU * i / 8.0
		me.place(Transform3D(Basis(Vector3.UP, a), Vector3(CORNER.x, Game.ground(Vector3(CORNER.x, 0.0, CORNER.y)) + 0.9, CORNER.y)))
		_fresh()
		drive = func() -> void: _steer(me, 0.0, 1.0, true)
		await _secs(2.0)
		got += 1 if _from_above(me.global_position).distance_to(CORNER) > 12.0 else 0
	drive = Callable()
	print("   straight on with the nitro out of the corner: %d of 8 ways are open" % got)
	_ok(got >= 2, "nobody is held in that corner")
	# What can be got to on wheels the crowd knows, too.
	var land := Game.arena.map.flow
	var friend := land.nearest_land(62.0, -134.0)
	print("   in the corner one is on ground that hangs together with the rest: %s; the friend lies %.1f m from some" % [land.on_land(CORNER.x, CORNER.y), friend.distance_to(Vector2(62.0, -134.0))])
	_ok(friend.distance_to(Vector2(62.0, -134.0)) < Cars.REVIVE_REACH, "and the friend could be got to")
	var near := 0
	var hit := 0
	var n := int(App.opt("reaches", "10"))
	var far: Array[float] = []
	for k in n:
		boss._falls = 0
		await _down()
		var at := CORNER if k % 2 == 0 else boss.pilot.lands.pick_random() as Vector2
		_put(Vector3(at.x, 0.0, at.y))
		drive = func() -> void:
			me.control.clear()
			me.hp = me.full_hp()
		_mow_at(me)
		await _run_out()
		await _until(boss.move.t0 + Mower.DOWN + 0.1)
		var mid := _from_above(boss.pos)
		far.append(snappedf(mid.distance_to(at), 1.0))
		# From where one gets at some part of him with the gun everybody begins with.
		var best := Vector3.INF
		var what: Foe = null
		var spots := 0
		for i in 48:
			var q := mid + Vector2(32.0 - 4.0 * (i / 24), 0.0).rotated(TAU * i / 24.0)
			if not Game.arena.map.data.inside(q.x, q.y) or not land.on_land(q.x, q.y):
				continue
			var from := Game.arena.map.data.on_ground(q.x, q.y) + Vector3.UP * 1.7
			for part in boss.parts:
				if part.foe.alive and not part.foe.broad and from.distance_to(part.foe.show) < me.build.guns[0].def().range_m * 0.85 and Game.horde.clear_line(from, part.foe.centre()):
					spots += 1
					if what == null or from.distance_to(part.foe.show) < best.distance_to(what.show):
						best = from
						what = part.foe
					break
		if spots == 0:
			print("      he lies at %s, and there is nowhere to shoot at him from" % mid)
			continue
		near += 1
		boss.hp = boss.max_hp
		var to := _from_above(what.centre()) - _from_above(best)
		_put(best, atan2(-to.x, -to.y))
		drive = func() -> void:
			me.control.clear()
			me.hp = me.full_hp()
			me.control.aim = what.centre()
			me.control.fire = true
		await _secs(3.0)
		hit += 1 if boss.hp < boss.max_hp - 1.0 else 0
		if boss.hp >= boss.max_hp - 1.0:
			print("      he lies at %s, shot at from %s with %s, and nothing came of it" % [mid, best, me.build.guns[0].id])
	drive = Callable()
	health = 0.6
	_ok(near == n and hit == n, "wherever he lies (%s m away) one can drive to where he can be shot at, %d of %d times, and it hurts him, %d times" % [far, near, n, hit])


## How long he lies there, what a hit is worth, and what the people in him throw out of the windows.
func _dizzy() -> void:
	_drivers(false)
	_rest(true)
	health = 0.3
	boss._falls = 0
	await _down()
	var eye := boss.worth(boss._eye.foe)
	var hull := boss.worth(boss._hull.foe)
	var tower := boss.worth(boss._towers[0].part.foe)
	var lies: Array[float] = []
	var out := [0, 0, 0]               # Pieces of furniture, how many hit somebody who stands there, and somebody who leaves the ring.
	var beside := [false, 0]           # There was room for it beside the carpet, and how often there was.
	var note := func(slot: int, _dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "tenants" and slot == me.slot:
			out[1] += 1
		elif Game.cars.why in ["mower", "estate"] and slot == me.slot and boss.move.kind == "dizzy":
			var q := Vector2(me.global_position.x, me.global_position.z)
			print("      hurt by the %s %.2f s into it, %.1f m from where he comes down, %s beside the carpet" % [Game.cars.why, boss._since(boss._pt), q.distance_to(Vector2(boss.move.at.x, boss.move.at.z)), "really" if beside[0] else "not"])
			out[2] += 1 if beside[0] else 0
	Game.cars.hurt_by.connect(note)
	_put(_field(30.0))
	_mow_at(me)
	for k in 6:
		await _run_out()
		var m := boss.move
		if m.kind != "dizzy":
			break
		# Just off the carpet where he comes down, and in front of his windows afterwards.
		var p := Vector3.ZERO
		beside[0] = false
		for i in 72:
			p = m.at + Vector3(Mower.WIDE + 3.5 + i / 24, 0.0, 0.0).rotated(Vector3.UP, TAU * i / 24.0)
			if boss.pilot._flat(Vector2(p.x, p.z), 4.0, 1.6) and boss._mow.way.nearest(Vector2(p.x, p.z), boss._pt, m.t0 + Mower.DOWN).x > Mower.WIDE + 2.0:
				beside[0] = true
				beside[1] += 1
				break
		_put(p)
		_fresh()
		drive = func() -> void: me.control.clear()
		await _until(m.t0 + Mower.DOWN - 0.05)
		if k == 0:
			_ok(not boss.dizzy() and boss.spinning(), "until he lies he is still spinning")
		await _until(m.t0 + Mower.DOWN + 0.1)
		if k == 0:
			_ok(boss.dizzy() and not boss.spinning() and boss._house.collision_layer == Boss.DECK, "then he lies there, and one can drive on him")
			_ok(is_equal_approx(boss.worth(boss._hull.foe), hull * 1.0 / 0.65) and is_equal_approx(boss.worth(boss._towers[0].part.foe), tower * 1.5) and boss.worth(boss._eye.foe) >= eye, "a hit is worth %.2f on the hull (%.2f before), %.2f on a house (%.2f), %.1f in the eye (%.1f)" % [boss.worth(boss._hull.foe), hull, boss.worth(boss._towers[0].part.foe), tower, boss.worth(boss._eye.foe), eye])
		while boss.move == m:
			await get_tree().physics_frame
		out[0] += boss._count if boss.move.kind != "mow" else 0
		lies.append(boss.move.t0 - m.t0 - Mower.DOWN)
		out[0] += int(m.num)
	drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	var want := [6.5, 6.0, 5.5, 5.0, 4.5, 4.5]
	var off := 0.0
	for i in lies.size():
		off = maxf(off, absf(lies[i] - float(want[i])))
	_ok(lies.size() == 6 and off < 0.12, "he lies there for %s s" % str(lies.map(func(x: float) -> float: return snappedf(x, 0.1))))
	_ok(out[2] == 0 and beside[1] >= 4, "whoever stands beside the carpet is not hurt when he falls over (%d times, %d tries)" % [out[2], beside[1]])
	_ok(out[1] >= 6, "%d pieces of furniture in six times, %d of them hit somebody who just stands there" % [out[0], out[1]])
	health = 0.6


## Below a fifth of his health he loses his blades while he spins: how many, when, and where they go.
func _sheds() -> void:
	_drivers(false)
	_rest(false)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	drive = func() -> void:
		for c in cars:
			if not c.alive:
				Game.cars.revive(c.slot, 1.0)
			c.hp = c.full_hp()
			_steer(c, sin(Net.now() * 0.6 + c.slot * 2.0) * 0.6, 1.0)
	for c in cars:
		c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), _field(30.0) + Vector3.UP * 0.5))
	health = 0.25
	boss.hp = boss.max_hp * health
	await _down()
	_mow_at(me)
	await _until(boss.move.t0 + Mower.UP + 4.0)
	_ok(boss._mow.lost.is_empty(), "above a fifth of his health he keeps his blades")
	health = 0.15
	boss.hp = boss.max_hp * health
	var at: Array[float] = []
	var short := INF
	var through := 0
	var far_off := 0.0
	var spins := 0
	while spins < 2:
		var had := boss._mow.lost.size()
		await get_tree().physics_frame
		if boss._mow.lost.size() > had:
			var r: Mower.Runaway = boss._mow.runaways[boss._mow.runaways.size() - 1]
			if had > 0:
				at.append(r.t0)
			short = minf(short, r.t0 - Net.now())
			far_off = maxf(far_off, absf(boss._mow.way.place(r.t0).distance_to(r.from) - Mower.WIDE + Mower.RUNAWAY))
			for k in 30:
				var p := r.from + TopWay.toward(r.yaw) * r.far * k / 29.0
				if boss.pilot.top_at(p.x, p.y) > Game.arena.map.data.height(p.x, p.y) + 4.5 or MapData.up_the_edge(p.x, p.y) > 6.0:
					through += 1
					break
		if not _mowing():
			_ok(boss._mow.lost.size() in [3, 4], "spin %d: %d blades off, %d left" % [spins + 1, boss._mow.lost.size(), Mower.BLADES - boss._mow.lost.size()])
			spins += 1
			while spins < 2 and not _mowing():
				await get_tree().physics_frame
			if spins < 2:
				_ok(boss._mow.lost.is_empty(), "and when he stands up again all of them are back")
	drive = Callable()
	_ok(short > Mower.WAITS - 0.05 and far_off < 1.0, "each of them is shown %.2f s before it sets off, from his rim (%.1f m off)" % [short, far_off])
	_ok(through == 0, "and none of them goes through anything")
	health = 0.6


## Half of him is gone: he makes for somewhere he can come down, and sends one more bill if that is far.
func _comes_down() -> void:
	_drivers(false)
	_rest(true)
	var was := health
	health = 0.45
	var idle := 0.0
	var took := 0.0
	var bills := 0
	var far := 0.0
	var good := 0
	for n in 4:
		boss.down = false
		boss.hp = boss.max_hp * health
		_put(_field(6.0))
		# As far away from every such place as he gets.
		var best := Vector2.ZERO
		for i in 200:
			var p := Vector2(randf_range(-170, 170), randf_range(-170, 170))
			if boss.pilot.land_near(Vector3(p.x, 0.0, p.y)).distance_to(p) > boss.pilot.land_near(Vector3(best.x, 0.0, best.y)).distance_to(best):
				best = p
		_hang(best)
		var seen := ""
		far = maxf(far, boss.pilot.land_near(Vector3(best.x, 0.0, best.y)).distance_to(best))
		boss._last = ""
		boss._free = Net.now()
		var t0 := Net.now()
		while boss.move.kind != "fall" and Net.now() < t0 + 60.0:
			_fresh()
			bills += 1 if boss.move.kind == "gas" and boss._since(Net.now()) < 1.0 / 120.0 else 0
			if not seen.ends_with(boss.move.kind):
				seen += " %.1f %s" % [Net.now() - t0, boss.move.kind]
			if boss.move.kind == "glide":
				idle = maxf(idle, boss._since(Net.now()))
			await get_tree().physics_frame
		took = maxf(took, Net.now() - t0)
		print("      ", seen, " fall, from %.0f m" % boss.pilot.land_near(Vector3(best.x, 0.0, best.y)).distance_to(best))
		var g: Vector3 = boss.move.pts[1]
		good += 1 if boss.move.kind == "fall" and boss.pilot.lands.has(Vector2(g.x, g.z)) else 0
		await _until(boss.move.t0 + boss.move.secs)
		boss._free = INF
	health = was
	_ok(good == 4 and took < 30.0, "up to %.0f m away from everywhere he can lie: he comes down in such a place after %.0f s at most" % [far, took])
	_ok(idle < 9.0, "with bills and mail on the way he does nothing but glide for %.0f s of it" % idle)


## The end of him, whatever he is doing down there: over he goes, in one piece, and nobody is hurt by it any more.
func _end() -> void:
	_drivers(false)
	_rest(true)
	var hurt := [0]
	var note := func(_slot: int, _dmg: float, _from: Vector3) -> void:
		# A car that is put down next to something and bumps into it is not his fault.
		if boss.dead and Game.cars.why != "wall":
			hurt[0] += 1
			print("      %s hurts somebody when it is over" % Game.cars.why)
	Game.cars.hurt_by.connect(note)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	for how: String in ["getting up", "running down", "lying there", "spinning"]:
		health = 0.3
		boss.hp = boss.max_hp * health
		await _down()
		_put(_field(30.0))
		_mow_at(me)
		match how:
			"getting up":
				await _until(boss.move.t0 + 0.9)
			"spinning":
				await _until(boss.move.t0 + Mower.UP + 5.0)
			_:
				await _run_out()
				await _until(boss.move.t0 + (0.7 if how == "running down" else Mower.DOWN + 2.0))
		# Somebody is under him, and somebody is where he is going to be.
		for i in 2:
			var c := cars[i]
			if c.alive:
				c.freeze = false
				c.hp = c.full_hp()
				c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(boss.pos.x + 14.0 - 28.0 * i, boss.pos.z) + Vector3.UP * 0.5))
		var fast := boss._mow.way.pace(Net.now()).length() if boss.spinning() else 0.0
		var was := boss._xf.origin
		var leap := 0.0
		health = 0.0
		boss.hp = 0.0
		boss._check()
		_ok(boss.dead and boss.move.kind == ("drop" if how == "lying there" else "keel"), "%s: dies at %.0f m/s" % [how, fast])
		var before := was
		while Net.now() < boss._died + Landlord.KEEL + 0.8:
			await get_tree().physics_frame
			leap = maxf(leap, boss._xf.origin.distance_to(before))
			before = boss._xf.origin
		var end := boss.move.at
		_ok(leap < 0.9, "goes over %.0f m further on, no step longer than %.2f m" % [Vector2(was.x, was.z).distance_to(Vector2(end.x, end.z)), leap])
		_ok(absf(boss.pos.y - end.y - Rim.high(Rim.REST) + Rim.SUNK) < 0.15 and boss.pilot._flat(Vector2(end.x, end.z), 18.0, 3.1 if how == "spinning" else 4.6), "and lies where there is room")
		if how != "spinning":
			# Not for him.
			boss.dead = false
			boss.hp = boss.max_hp * 0.3
			for i in 2:
				if not cars[i].alive:
					Game.cars.revive(cars[i].slot, 1.0)
	Game.cars.hurt_by.disconnect(note)
	_ok(hurt[0] == 0, "nobody is hurt by him when he is dead (%d times)" % hurt[0])
	await _secs(6.0)
