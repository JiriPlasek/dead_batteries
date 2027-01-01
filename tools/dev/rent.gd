extends Node
## Does everything the Landlord does keep its word? Who gets out of the ring is not hit, who stands in a shadow is not seen, and
## where the red carpet lies is where he goes. In numbers, without a picture.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 560 tools/dev/rent.gd [--only=gas,look,bots] [--log]
var bad := 0
var me: Car
var boss: Landlord
var lost := 0.0                        ## Health, since it was last set to nothing.
var blows := 0
var shot: Dictionary[int, bool] = {}   ## Who got it, in the last inspection.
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
	var parts: Dictionary[String, Callable] = {"gas": _gas, "look": _look, "bots": _bots}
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
	boss.hp = maxf(boss.hp, boss.max_hp * 0.6)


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
		var l := boss.pilot.lands.pick_random() as Vector2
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
	_rest(false)
	_drivers(false)
	var taken: Dictionary[int, float] = {}
	var note := func(slot: int, dmg: float, _from: Vector3) -> void: taken[slot] = float(taken.get(slot, 0.0)) + dmg
	Game.cars.hurt_by.connect(note)
	for n in 10:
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
				if b.to != Vector3.INF and b.hits - Net.now() < 0.02:
					due.append(b)
			await get_tree().physics_frame
			await get_tree().process_frame
			for b in due:
				if b in boss._gas.bottles:
					continue
				var c := Game.cars.get_car(b.slot)
				var hit := float(taken.get(c.slot, 0.0)) > 20.0
				var o := out[ways[c.slot]]
				o[1] += 1
				o[2] += float(taken.get(c.slot, 0.0)) / c.full_hp()
				var d := c.global_position - b.to
				var flat := Vector2(d.x, d.z).length()
				if hit:
					o[0] += 1
					if Horde.car_gap(c, Vector3(b.to.x, c.middle().y, b.to.z)) > GasBill.WIDE * 0.97 or absf(d.y) > 4.6:
						wrong += 1
						print("      %s hit at %.2f m without touching the ring" % [ways[c.slot], flat])
				elif flat < 4.6 and absf(d.y) < 4.0 and c.alive:
					wrong += 1
					print("      %s %.2f m from the middle and nothing happened (%.1f up)" % [ways[c.slot], flat, d.y])
			taken.clear()
		drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	for w in WAYS:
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
	for i in 25:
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
		await _until(m.t0 + m.num + 0.5)
		_put(boss._eyes.marks[0].spot)
		drive = func() -> void: _steer(me, 0.0, 0.0 if me.speed < 1.0 else -signf(me.linear_velocity.dot(-me.global_basis.z)))
		await _until(m.t0 + Inspection.shot_at(m) + 0.2)
		if blows == 0:
			held += 1
		elif App.has("log"):
			var w: Inspection.Mark = boss._eyes.marks[0]
			var eye := Vector3(boss._post.x, boss.pilot.hover(boss._post.x, boss._post.y) - 10.27, boss._post.y)
			print("      seen at %s, %.1f m from the place; his eye is %s from where it should be; from there it would have been %s" % [me.global_position.snappedf(0.1), me.global_position.distance_to(w.spot), (boss._xf * LandlordBody.EYE_LOW - eye).snappedf(0.1),
				"dark" if boss._eyes.blocked(eye, me.middle()) else "lit, too"])
		if blows > 0 and boss._eyes.marks[0].seen == false:
			bad += 1
			print("   BAD hit although he was not seen")
		drive = Callable()
	_ok(held == n and n >= 10, "%d of %d places to hide hold, in %d cases there was none" % [held, n, none])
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
		var eye := boss._xf * LandlordBody.EYE_LOW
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
				was = not boss._eyes.blocked(boss._xf * (LandlordBody.EYE_LOW + Vector3.DOWN * 0.6), me.middle())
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
		if all >= 8:
			break
		for c: Car in Game.cars.all.values():
			if c != me:
				c.freeze = false
				var p := _field(6.0)
				c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), p + Vector3.UP * 0.6))
				c.hp = c.full_hp()
		var c0: Car = Game.cars.all.values().filter(func(c: Car) -> bool: return c != me)[i % 3]
		_hang(Vector2(c0.global_position.x, c0.global_position.z) + Vector2(44.0, 0.0).rotated(randf() * TAU))
		await _secs(0.5)
		if not boss.inspect([c0]):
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
