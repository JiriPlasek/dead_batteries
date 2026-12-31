extends Node
## Cars on the Landlord, in his light and under him: does anybody slide off, fall through, get stuck?
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 600 tools/dev/ride.gd [--what=hang,cruise,...]
var boss: Landlord
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "3")))
	Net.by_steps = OS.has_feature("headless") or DisplayServer.get_name() == "headless"
	Profile.data["car"] = "repo"
	Net.host(false)
	for i in 7:
		Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	Game.driver.car = null
	for c: Car in Game.cars.all.values():
		for n in c.get_children():
			if n is BotDriver:
				n.process_mode = Node.PROCESS_MODE_DISABLED
		_idle(c)
	boss = Game.boss as Landlord
	var all := "hang,cruise,carousel,lurch,shake,ring,beam,nitro,flip,fall,roll,thump"
	var what := App.opt("what", all).split(",")
	Game.horde.calm = true
	Game.horde.wipe()
	if "hang" in what:
		await _park("hang", 5.0)
	Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().physics_frame
	boss._free = INF
	await _secs(2.0)
	for k: String in what:
		match k:
			"cruise", "carousel", "lurch", "shake":
				await _park(k, 5.0)
			"ring":
				await _circle()
			"beam", "nitro", "flip":
				await _light(k)
			"fall":
				await _under()
			"roll", "thump":
				await _down(k)
	print("RIDE done, %d bad" % bad)
	get_tree().quit()


func _idle(c: Car) -> void:
	c.control.throttle = 0.0
	c.control.steer = 0.0
	c.control.boost = false
	c.control.jump = false


func _all() -> Array[Car]:
	var out: Array[Car] = []
	for c: Car in Game.cars.all.values():
		if not c.alive:
			Game.cars.revive(c.slot, 1.0)
		Game.cars.heal(c.slot, 9999.0)
		c.clamped = 0.0
		_idle(c)
		out.append(c)
	return out


## Eight places on his roofs, and how far each car has slid on them after a while.
func _park(kind: String, secs: float) -> void:
	var cars := _all()
	var spots: Array[Vector3] = []
	for i in 8:
		var a := TAU * i / 8.0 + 0.2
		var r := 20.3 if i % 2 == 0 else 15.0
		spots.append(Vector3(cos(a) * r, 3.4 if i % 2 == 0 else 7.2, sin(a) * r))
	for i in cars.size():
		var d: Deck = boss._band if i % 2 == 0 else boss._house
		var xf := d.now
		cars[i].place(Transform3D(xf.basis * Basis(Vector3.UP, 0.7 * i), xf * spots[i]), d.pace(xf * spots[i]))
	await _ticks(100)
	var at: Array[Vector3] = []
	for i in cars.size():
		var d: Deck = boss._band if i % 2 == 0 else boss._house
		at.append(d.now.affine_inverse() * cars[i].global_position)
	if kind != "hang":
		if kind == "lurch":
			boss._do("lurch", 3.4, 0.2, PackedVector3Array(), 0, 1.0)
		else:
			boss.go(kind, cars[0])
		boss._free = INF
		if boss.move.kind == "cruise":
			boss.pilot.goal = Vector2(boss.pos.x + 60.0, boss.pos.z)
	var off := 0
	var line := ""
	var left: Array[String] = ["", "", "", "", "", "", "", ""]
	for k in int(secs * 120.0):
		await get_tree().physics_frame
		for i in cars.size():
			var d: Deck = boss._band if i % 2 == 0 else boss._house
			var q := d.now.affine_inverse() * cars[i].global_position
			if left[i] == "" and (Vector2(q.x, q.z).length() > 23.2 or q.y < 1.0):
				left[i] = "@%.1fs r%.0f y%.1f hp%.0f" % [k / 120.0, Vector2(q.x, q.z).length(), q.y, cars[i].hp]
	for i in cars.size():
		var d: Deck = boss._band if i % 2 == 0 else boss._house
		var q := d.now.affine_inverse() * cars[i].global_position
		var up_there := Vector2(q.x, q.z).length() < 23.2 and q.y > 1.0
		off += 0 if up_there else 1
		line += " %s%.1f%s" % ["ring " if i % 2 == 0 else "house ", at[i].distance_to(q), "" if up_there else "(off%s)" % left[i]]
		if not up_there and at[i].y < 1.0:
			line += "(never on)"
		_sane(cars[i])
	print("%-9s %.1f s, he went %.0f m: slid%s;  %d of 8 came off" % [kind, secs, boss.flight.place(boss._pt).distance_to(boss._home) if boss.awake else 0.0, line, off])
	if kind in ["hang", "cruise"] and off > 0:
		bad += 1
	if kind == "shake" and off < 5:
		bad += 1
	await _settle()


## Once round on the ring, at the wheel.
func _circle() -> void:
	var cars := _all()
	var c := cars[0]
	var d := boss._band
	c.place(Transform3D(d.now.basis * Basis(Vector3.UP, 0.0), d.now * Vector3(20.3, 3.4, 0.0)), d.pace(d.now * Vector3(20.3, 3.4, 0.0)))
	await _ticks(80)
	var turned := 0.0
	var was := atan2(d.now.affine_inverse().basis.z.x, 0.0)
	var q := d.now.affine_inverse() * c.global_position
	was = atan2(q.z, q.x)
	var secs := 0.0
	while secs < 16.0:
		q = d.now.affine_inverse() * c.global_position
		if Vector2(q.x, q.z).length() > 23.5 or q.y < 0.5:
			break
		var a := atan2(q.z, q.x)
		turned += wrapf(a - was, -PI, PI)
		was = a
		# Forward is -z: at (r, 0) that is against the clock seen from above.
		var ahead := Vector3(cos(a - 0.28), 0.0, sin(a - 0.28)) * 20.3
		var to := c.global_basis.inverse() * (d.now * Vector3(ahead.x, 2.9, ahead.z) - c.global_position)
		c.control.steer = clampf(atan2(-to.x, -to.z) * 2.2, -1.0, 1.0)
		var own := (c.linear_velocity - d.pace(c.global_position)).length()
		c.control.throttle = 0.5 if own < 9.0 else 0.0
		await get_tree().physics_frame
		secs += 1.0 / 120.0
	print("ring      went round %.0f degrees in %.1f s, then %s" % [rad_to_deg(turned), secs, "still on it" if secs >= 16.0 else "off at r %.1f y %.1f" % [Vector2(q.x, q.z).length(), q.y]])
	_idle(c)
	await _settle()


## Eight cars in the light: `beam` waits for what comes, `nitro` and `flip` try to get out.
func _light(kind: String) -> void:
	var cars := _all()
	boss.go("cruise", cars[0])
	boss._free = INF
	await _ticks(60)
	boss.go("beam", cars[0])
	boss._free = INF
	await _ticks(90)
	var hp: Array[float] = []
	for i in cars.size():
		var a := TAU * i / 8.0
		var p := boss.pos + Vector3(cos(a), 0.0, sin(a)) * (2.5 + 0.6 * i)
		p.y = Game.ground(p) + 0.5
		cars[i].place(Transform3D(Basis(Vector3.UP, atan2(-cos(a), -sin(a))), p), Vector3.ZERO)
		hp.append(cars[i].hp)
	var got: Array[float] = []
	got.resize(cars.size())
	got.fill(-1.0)
	var high: Array[float] = []
	high.resize(cars.size())
	high.fill(0.0)
	for k in 9 * 120:
		for i in cars.size():
			var c := cars[i]
			high[i] = maxf(high[i], c.global_position.y - Game.ground(c.global_position))
			if got[i] < 0.0 and c.clamped > 0.0:
				got[i] = k / 120.0
			if kind == "nitro":
				c.control.throttle = 1.0
				c.control.boost = k > 60 and k < 200
			elif kind == "flip" and c.beamed > 0.0:
				c.control.throttle = 1.0
				c.control.jump = k % 40 < 8
		await get_tree().physics_frame
	var n := 0
	var line := ""
	for i in cars.size():
		_idle(cars[i])
		n += 1 if got[i] >= 0.0 else 0
		line += " %s/%.0fm/%.0fhp" % ["free" if got[i] < 0.0 else "%.1fs" % got[i], high[i], hp[i] - cars[i].hp]
		_sane(cars[i])
	print("%-9s %d of 8 repossessed:%s" % [kind, n, line])
	if kind == "beam" and n < 5 or kind == "nitro" and n > 3:
		bad += 1
	await _settle()


## He comes down on eight parked cars.
func _under() -> void:
	var cars := _all()
	boss._come_down()
	if boss.move.kind == "glide":
		boss._free = INF
		await _until(boss.move.t0 + boss.move.secs)
		boss._come_down()
	boss._free = INF
	var g: Vector3 = boss.move.pts[1]
	_spread(cars, g)
	await _until(boss.move.t0 + Landlord.DROP - 0.1)
	_spread(cars, g)
	await _watch("fall", cars, boss.move.secs - Landlord.DROP + 0.5, [g])
	await _settle()


func _down(kind: String) -> void:
	if not boss.down:
		boss.tell("down", [])
	var cars := _all()
	boss.go(kind, cars[0])
	boss._free = INF
	var m := boss.move
	print("  %s: %.1f s from %s%s" % [m.kind, m.secs, m.at.snapped(Vector3.ONE), " to %s" % m.pts[0].snapped(Vector3.ONE) if m.kind == "roll" else ""])
	var spots: Array[Vector3] = [m.at]
	if m.kind == "roll":
		spots = [m.at.lerp(m.pts[0], 0.4), m.pts[0]]
	_spread(cars, spots[0], 4.0, 0, 4)
	_spread(cars, spots[spots.size() - 1], 14.0, 4, 8)
	await _watch(kind, cars, m.secs + 0.5, spots)
	await _settle()


func _spread(cars: Array[Car], g: Vector3, wide := 15.0, from := 0, to := 8) -> void:
	for i in range(from, to):
		var a := TAU * i / (to - from) + 0.4
		var p := g + Vector3(cos(a), 0.0, sin(a)) * wide * (0.35 + 0.65 * ((i * 3) % 8) / 7.0)
		p.y = Game.ground(p) + 0.5
		cars[i].place(Transform3D(Basis(Vector3.UP, a), p), Vector3.ZERO)


## How long each of them sat under him with no room, and what it cost.
func _watch(kind: String, cars: Array[Car], secs: float, _spots: Array) -> void:
	var tight: Array[float] = []
	tight.resize(cars.size())
	tight.fill(0.0)
	var hp: Array[float] = []
	var from: Array[Vector3] = []
	for c in cars:
		hp.append(c.hp)
		from.append(c.global_position)
	var fast := 0.0
	for k in int(secs * 120.0):
		await get_tree().physics_frame
		for i in cars.size():
			if boss._ghost.has(cars[i].slot):
				tight[i] += 1.0 / 120.0
			fast = maxf(fast, cars[i].linear_velocity.length())
	var line := ""
	for i in cars.size():
		var air := boss._air_over(cars[i].global_position + Vector3.UP * 0.4)
		line += " %.1fs/%.0fm/%.0fhp%s" % [tight[i], from[i].distance_to(cars[i].global_position), hp[i] - cars[i].hp, "" if air > 0.6 or not cars[i].alive else "(NO ROOM %.1f)" % air]
		if air <= 0.6 and cars[i].alive:
			bad += 1
		_sane(cars[i])
	print("%-9s no room for/thrown/hurt:%s;  fastest %.0f m/s" % [kind, line, fast])


func _sane(c: Car) -> void:
	var p := c.global_position
	var g := Game.ground(p)
	if not p.is_finite() or absf(p.x) > 230.0 or absf(p.z) > 230.0 or p.y < g - 4.0 and not Game.horde.data.is_hole(p.x, p.z) and Game.arena.map.data.buried(p):
		bad += 1
		print("   LOST: %s at %s, ground %.1f" % [c.build.car, p, g])


func _settle() -> void:
	for c: Car in Game.cars.all.values():
		_idle(c)
	await _ticks(60)


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _until(t: float) -> void:
	while Net.now() < t:
		await get_tree().physics_frame


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
