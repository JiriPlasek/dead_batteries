extends Node
## Does everything the Landlord does keep its word? Who gets out of the ring is not hit, who stands in a shadow is not seen, and
## where the red carpet lies is where he goes. In numbers, without a picture.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 560 tools/dev/rent.gd [--only=gas,look,bots,stand,way,lure,out,loose,duck,end] [--log]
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
	var parts: Dictionary[String, Callable] = {"gas": _gas, "look": _look, "bots": _bots, "stand": _stand, "way": _way, "lure": _lure, "out": _out, "loose": _loose, "duck": _duck, "end": _end}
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


func _mow_at(c: Car) -> void:
	boss.go("mow", c)


func _mowing() -> bool:
	return boss.move.kind == "mow"


## Whoever is on him, under him or next to him when he gets up is rid of him in time, and nobody is hurt by that.
func _stand() -> void:
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	_drivers(false)
	_rest(false)
	var hurt := 0
	var close := 0
	var n := 0
	var hp: Dictionary[int, float] = {}
	var note := func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why in ["mower", "estate"]:
			hp[slot] = float(hp.get(slot, 0.0)) + dmg
	Game.cars.hurt_by.connect(note)
	for k in 5:
		await _down()
		var mid := boss.pos
		for i in cars.size():
			var a := TAU * (i + k * 0.37) / cars.size()
			var r: float = [3.0, 9.0, 16.0, 26.0][i]
			var p := mid + Vector3(r, 0.0, 0.0).rotated(Vector3.UP, a)
			# Every other one up on his roofs.
			p.y = (boss._xf * Vector3(0.0, 9.0, 0.0)).y + 6.0 if (i + k) % 2 == 0 and r < 20.0 else Game.ground(p) + 0.5
			cars[i].place(Transform3D(Basis(Vector3.UP, a), p))
			if not cars[i].alive:
				Game.cars.revive(cars[i].slot, 1.0)
		await _secs(0.5)
		hp.clear()
		_mow_at(cars[0])
		var t0 := boss.move.t0
		drive = func() -> void:
			for c in cars:
				c.hp = c.full_hp()
				c.control.clear()
		await _until(t0 + Mower.UP)
		for c in cars:
			n += 1
			if hp.has(c.slot):
				hurt += 1
				print("      %d was hurt by it: %.0f" % [c.slot, hp[c.slot]])
			if boss._mow.sees(c, Net.now()).x < Mower.WIDE:
				close += 1
				print("      %d is still %.1f m from the middle" % [c.slot, boss._mow.sees(c, Net.now()).x])
		drive = Callable()
	Game.cars.hurt_by.disconnect(note)
	_ok(hurt == 0 and close == 0, "%d cars on him, under him and around him when he gets up: %d hurt, %d not clear of him" % [n, hurt, close])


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
	health = 0.3
	var pilot := boss.pilot
	var top: TopPilot = boss._top
	var n := 0
	var hit := 0
	var safe := 0
	var short := 0.0
	for k in 400:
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
		await _down(l)
		if top == null:
			_mow_at(me)
			top = boss._top
			await _down(l)
		if top.shut(l.move_toward(p, 20.0)):
			continue
		n += 1
		_put(Vector3(p.x, 0.0, p.y))
		_fresh()
		drive = func() -> void: me.control.clear()
		_mow_at(me)
		var t0 := boss.move.t0
		while _mowing() and Net.now() < t0 + 30.0 and top.bounced == 0:
			await get_tree().physics_frame
		hit += 1 if top.lured > 0 else 0
		safe += 1 if blows == 0 else 0
		short += top.spin
		if App.has("log"):
			print("      behind a wall %.0f m away, he at %s and it at %s: knocked %d times, %d on purpose, after %.1f s, %d blows" % [wall, l, p.round(), top.bounced, top.lured, Net.now() - t0, blows])
	drive = Callable()
	health = 0.6
	_ok(n >= 4 and hit >= n * 0.6, "somebody behind something tall: in %d of %d cases he runs into it, and %d of them had not been hit by then" % [hit, n, safe])


## A car that has just got the front edge of the carpet under its wheels, so many metres from the middle of it. Which of them get out?
func _out() -> void:
	_drivers(false)
	_rest(false)
	var cars: Array[Car] = []
	cars.assign(Game.cars.all.values())
	var cut: Dictionary[int, bool] = {}
	var note := func(slot: int, _dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "mower":
			cut[slot] = true
	Game.cars.hurt_by.connect(note)
	var sum: Dictionary[String, Array] = {}
	# What there is to try: how it stands or drives, with the nitro or without, and how far from the middle.
	var todo: Array = []
	for round_ in int(App.opt("rounds", "2")):
		for style: String in ["still", "across", "along", "towards"]:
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
						or way.nearest(p, now, now + Mower.SHOWN - 0.05).x < Mower.WIDE - 1.0 or not boss.pilot._flat(p, 6.0, 1.6) or not boss.pilot._flat(p + out * 14.0, 9.0, 1.6) or not boss.pilot._flat(p + out * 26.0, 7.0, 2.0):
					continue
				var t: Array = todo.pop_at(k)
				t.append(p)
				tried[c.slot] = t
				side[c.slot] = out
				var nose: Vector2 = {"still": out, "across": out, "along": fwd, "towards": -fwd}[t[0]]
				c.place(Transform3D(Basis(Vector3.UP, atan2(-nose.x, -nose.y)), Game.arena.map.data.on_ground(p.x, p.y) + Vector3.UP * 0.4), Vector3(nose.x, 0.0, nose.y) * (0.0 if t[0] == "still" else 24.0))
				break
		if tried.is_empty():
			continue
		cut.clear()
		drive = func() -> void:
			for c in cars:
				c.battery = 100.0
				c.hp = c.full_hp()
				if not tried.has(c.slot):
					continue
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


## His blades, on their own.
func _loose() -> void:
	_drivers(false)
	_rest(true)
	var hits := {"stays": 0, "jumps": 0, "leaves": 0}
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
			await _until(t0 + 2.0)
			drive = Callable()
			if blows > 0:
				hits[how] += 1
		boss._mow.stop()
	_ok(n >= 4 and hits["stays"] == n and hits["jumps"] == 0 and hits["leaves"] == 0, "a loose blade, %d times: hits %d who stay, %d who jump and %d who drive off" % [n, hits["stays"], hits["jumps"], hits["leaves"]])
	health = 0.6


## The computer drivers, while he mows: do they get out of his way more often than somebody who does not care?
func _duck() -> void:
	_rest(false)
	_drivers(true)
	me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-190.0, -196.0) + Vector3.UP))
	health = 0.3
	var got: Array = [0, 0.0]
	var count := func(slot: int, dmg: float, _from: Vector3) -> void:
		if Game.cars.why == "mower" and slot != me.slot:
			got[0] += 1
			got[1] += dmg / Game.cars.get_car(slot).full_hp()
	Game.cars.hurt_by.connect(count)
	var secs := 0.0
	for k in 3:
		boss.hp = boss.max_hp * health
		await _down()
		for c: Car in Game.cars.all.values():
			if c != me:
				c.place(Transform3D(Basis(Vector3.UP, randf() * TAU), _field(30.0) + Vector3.UP * 0.5))
		_mow_at(Game.cars.nearest_alive(boss.pos))
		var t0 := Net.now()
		while _mowing() and Net.now() < t0 + 60.0:
			await get_tree().physics_frame
		secs += Net.now() - t0
	Game.cars.hurt_by.disconnect(count)
	health = 0.6
	_drivers(false)
	_ok(got[1] < 6.0, "three computer drivers, %.0f s of it: run over %d times, %.2f cars each" % [secs, got[0], got[1] / 3.0])


## The end of him in the middle of a turn.
func _end() -> void:
	_drivers(false)
	_rest(true)
	health = 0.0
	_put(_field(30.0))
	await _down()
	_mow_at(me)
	await _until(boss.move.t0 + Mower.UP + 5.0)
	var fast := boss._mow.way.pace(Net.now()).length()
	var was := boss._xf.origin
	var leap := 0.0
	boss.hp = 0.0
	boss._check()
	_ok(boss.dead and boss.move.kind == "keel", "dies at %.0f m/s" % fast)
	var before := was
	while Net.now() < boss._died + Landlord.KEEL + 0.5:
		await get_tree().physics_frame
		leap = maxf(leap, boss._xf.origin.distance_to(before))
		before = boss._xf.origin
	var end := boss.move.at
	_ok(leap < 0.9, "goes over %.0f m further on, no step longer than %.2f m" % [was.distance_to(end), leap])
	_ok(absf(boss.pos.y - end.y - Rim.high(Rim.REST) + Rim.SUNK) < 0.05 and boss.pilot._flat(Vector2(end.x, end.z), 18.0, 3.1), "and lies where there is room")
	await _secs(6.0)
