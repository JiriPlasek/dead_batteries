extends Node
## Those who live on the floor, one kind after the other in front of a car. Checks the trick of each of them by numbers.
##   GODOT_ARGS="--headless --fixed-fps 120" bash tools/dev/run.sh -t 300 tools/dev/folk.gd [--who=roach,spider] [--car=repo] [--wave=9]
## Prints one line for every check, GOOD or BAD, and how many were bad. folkshow.gd takes the pictures.

var me: Car
var data: MapData
var horde: Horde
var at := Vector3.ZERO                 ## The middle of the widest open place there is...
var room := 0.0                        ## ...and how far one can go from there in every direction.
var bad := 0
var hurt := 0.0                        ## What my car has lost since somebody last asked.
var blows: Array[float] = []           ## When that was.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless"
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	Game.run.start(2)
	await _secs(1.0)
	Game.driver.car = null
	Game.run.stage = 2
	Game.run._go(Run.P.WAVE, int(App.opt("wave", "9")), 9000.0)
	await _secs(0.3)
	horde = Game.horde
	data = Game.arena.map.data
	me = Game.my_car()
	Game.cars.hurt_by.connect(func(slot: int, much: float, _from: Vector3) -> void:
		if slot == me.slot:
			hurt += much
			blows.append(Net.now())
			me.hp = me.max_hp())
	_widest()
	print("the widest place: %.0v, %.0f m to all sides" % [at, room])
	for who in App.opt("who", "roach").split(","):
		await _empty()
		await call("_" + who)
	print("FOLK %d bad" % bad)
	get_tree().quit()


func _secs(s: float) -> void:
	for i in ceili(s * 120.0):
		await get_tree().physics_frame


func _tell(good: bool, what: String) -> void:
	print("%s  %s" % ["GOOD" if good else "BAD ", what])
	bad += 0 if good else 1


## Where nothing is in the way for as far as possible.
func _widest() -> void:
	var flow := horde.flow
	for gx in range(-180, 181, 10):
		for gz in range(-180, 181, 10):
			if not flow.on_land(gx, gz) or not flow.can_stand(gx, gz):
				continue
			var y := data.height(gx, gz)
			var r := 60.0
			for a in 24:
				var d := Vector2.from_angle(a * TAU / 24.0)
				var k := 2.0
				while k < r:
					var x := gx + d.x * k
					var z := gz + d.y * k
					if data.is_blocked(x, z) or data.is_hole(x, z) or not data.inside(x, z, 12.0) or absf(data.height(x, z) - y) > 1.2:
						r = k
						break
					k += 2.0
			if r > room:
				room = r
				at = Vector3(gx, y, gz)


## Nobody about, and the car stands in the middle.
func _empty() -> void:
	var d := Game.run.director
	d._pool.clear()
	d._rushes.clear()
	d._guests.clear()
	horde.wipe()
	horde.folk.clear()
	await _secs(0.3)
	_park(at)
	me.safe = 0.0
	await _secs(0.4)
	hurt = 0.0
	blows.clear()


func _park(p: Vector3, yaw := 0.0, speed := 0.0) -> void:
	me.control.clear()
	var b := Basis(Vector3.UP, yaw)
	me.place(Transform3D(b, data.on_ground(p.x, p.z) + Vector3.UP * 0.5), -b.z * speed)
	me.riders.clear()


func _put(id: String, x: float, z: float) -> Foe:
	var f := horde.spawn(id, data.on_ground(at.x + x, at.z + z))
	return f


func _up(f: Foe) -> void:
	f.state = Foe.S.MOVE
	f.t = 0.0
	f.ready_at = 0.0


static func _flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


# --- Cockroaches ------------------------------------------------------------------------------------------------------------------

func _roach() -> void:
	var folk := horde.folk
	# Do they run and stop, all together?
	var them: Array[Foe] = []
	for i in 16:
		var a := i * TAU / 16.0
		them.append(_put("roach", cos(a) * (room - 4.0), sin(a) * (room - 4.0)))
	await _secs(1.2)
	horde.calm = true
	var going := 0
	var still := 0
	var top := 0.0
	var most := 0
	var least := 99
	for k in 240:
		var now := 0
		for f in them:
			if f.state != Foe.S.MOVE:
				continue
			var v := Vector2(f.vel.x, f.vel.z).length()
			top = maxf(top, v)
			going += 1 if v > 2.0 else 0
			still += 1 if v < 0.2 else 0
			now += 1 if v > 2.0 else 0
		if k > 60:
			most = maxi(most, now)
			least = mini(least, now)
		await _secs(0.0167)
	var share := float(going) / maxi(going + still, 1)
	_tell(share > 0.45 and share < 0.75 and least <= 2 and most >= 13, "roaches run %d %% of the time, up to %.1f m/s; at one moment %d of 16 run, at another %d" % [roundi(share * 100.0), top, most, least])
	horde.calm = false

	# They jump on, and hold on.
	hurt = 0.0
	var t0 := Net.now()
	var on := 0
	while Net.now() < t0 + 12.0:
		await _secs(0.1)
		on = maxi(on, me.riders.size())
	_tell(on >= 2, "up to %d on the parked car, %.1f health lost a second" % [on, hurt / 12.0])

	# The light goes on while some of them sit there.
	folk.dark = false
	horde.lights(false)
	await _secs(3.0)
	_tell(folk.dark, "dark")
	var dist: Array[float] = []
	var riding := me.riders.size()
	t0 = Net.now()
	horde.lights(true)
	await _secs(0.4)
	var let_go := riding - me.riders.size()
	for f in them:
		dist.append(_flat(f.pos, me.global_position))
	await _secs(2.6)
	var away := 0
	var gain := 0.0
	for i in them.size():
		var d := _flat(them[i].pos, me.global_position)
		gain += d - dist[i]
		away += 1 if d > 14.0 else 0
	_tell(let_go == riding and away >= 14, "light on: %d of %d let go, after 3 s %d of 16 are more than 14 m away (%.1f m further on average)" % [let_go, riding, away, gain / 16.0])
	var back := 0.0
	while Net.now() < t0 + 8.0 and them.any(func(f: Foe) -> bool: return f.alive and f.scared > Net.now()):
		await _secs(0.05)
	back = Net.now() - t0
	_tell(back > 3.0 and back < 4.3, "the last of them has got over it after %.1f s" % back)

	# Being run over: really, by a car.
	await _empty()
	them.clear()
	folk.roaches.got_up = 0
	var from := at + Vector3(0, 0, room - 6.0)
	for i in 24:
		var f := _put("roach", randf_range(-0.7, 0.7), room - 16.0 - i * minf((room * 2.0 - 22.0) / 24.0, 3.0))
		_up(f)
		f.stun = 9.0
		them.append(f)
	me.build.ram = 1.6                      # What somebody has on it by now.
	_park(from, 0.0, 38.0)
	me.control.throttle = 1.0
	await _secs(2.4)
	me.control.clear()
	var dead := them.filter(func(f: Foe) -> bool: return not f.alive).size()
	var hard := them.filter(func(f: Foe) -> bool: return f.id % Roaches.HARD == 0).size()
	var on_back := them.filter(func(f: Foe) -> bool: return f.alive and f.back).size()
	_tell(dead >= 12 and on_back >= 5, "run over: %d dead, %d of the %d hard ones on their backs" % [dead, on_back, hard])
	_park(at + Vector3(room - 4.0, 0, 0))
	await _secs(2.6)
	_tell(folk.roaches.got_up == on_back, "%d got up again" % folk.roaches.got_up)
	var twice := 0
	for f in them:
		if f.alive and f.back:
			horde.hit(f, 9999.0, Foe.RAM, Vector3(0, 0.2, -1).normalized(), 30.0, me.slot)
			twice += 1 if f.alive else 0
	_tell(twice == 0, "nobody does it twice")


# --- Spiders ----------------------------------------------------------------------------------------------------------------------

## One that hangs there, with its thread. Nobody is under it yet.
func _hanging() -> Foe:
	var f := _put("spider", 0.0, 0.0)
	var s := horde.folk.spiders
	horde.calm = true
	var t0 := Net.now()
	while Net.now() < t0 + 6.0 and (f.state != Foe.S.HANG or f.pos.y - s._lines[f.id].foot.y > Spiders.HIGH + 0.4):
		await _secs(0.02)
	return f


func _spider() -> void:
	var s := horde.folk.spiders
	var f := await _hanging()
	var l: Spiders.Line = s._lines.get(f.id)
	if f.state != Foe.S.HANG or l == null:
		_tell(false, "it does not hang anywhere (state %d)" % f.state)
		return
	_tell(l.top.y - l.foot.y > Spiders.LOW_CEILING and Game.trails._sm.visible_instance_count >= 4, "hangs %.1f m high on a thread %.1f m long, %.0f m from the car, after %.1f s" % [
		f.pos.y - l.foot.y, l.top.y - f.pos.y, _flat(l.foot, me.global_position), f.t])

	# Whoever stays under it.
	var off := 0.0
	var late := 0.0
	var got := 0
	var warned := 99.0
	for k in 5:
		await _empty()
		f = await _hanging()
		l = s._lines[f.id]
		_park(l.foot + Vector3(2.5, 0.0, 1.0))
		hurt = 0.0
		me.webbed = 0.0
		horde.calm = false
		while l.go <= 0.0 and f.t < 9.0:
			await _secs(0.0084)
		var t0 := Net.now()
		while f.state == Foe.S.HANG and Net.now() < t0 + 3.0:
			await _secs(0.0084)
		warned = minf(warned, l.land - t0)
		late = maxf(late, absf(Net.now() - l.land))
		off = maxf(off, _flat(f.show, l.to))
		await _secs(0.1)
		got += 1 if hurt > 0.0 and me.webbed > 2.0 else 0
		off = maxf(off, _flat(f.show, l.to))
	_tell(got == 5 and off < 0.2 and warned > 1.0 and late < 0.1, "dropped on a car that stays: %d of 5 hit and webbed; mark to spider %.2f m at most; %.2f s of warning at least, down within %.2f s of the time announced" % [got, off, warned, late])

	# Whoever drives on as soon as the mark is there.
	got = 0
	for k in 5:
		await _empty()
		f = await _hanging()
		l = s._lines[f.id]
		_park(l.foot + Vector3(1.5, 0.0, 0.0))
		hurt = 0.0
		horde.calm = false
		while l.go <= 0.0 and f.t < 9.0:
			await _secs(0.0084)
		await _secs(0.25)                       # How long it takes somebody to notice.
		me.control.throttle = 1.0
		me.control.boost = true
		await _secs(1.4)
		me.control.clear()
		got += 1 if hurt > 0.0 else 0
		horde.wipe()
	_tell(got == 0, "whoever steps on it a quarter of a second after the mark: %d of 5 hit" % got)

	# Whoever drives through under it without looking.
	got = 0
	var fell := 0
	for k in 6:
		await _empty()
		f = await _hanging()
		l = s._lines[f.id]
		var a := atan2(l.foot.x - at.x, l.foot.z - at.z)
		var from := l.foot + Vector3(sin(a), 0.0, cos(a)) * -34.0
		if data.is_blocked(from.x, from.z) or not horde.flow.can_stand(from.x, from.z):
			from = l.foot + Vector3(sin(a), 0.0, cos(a)) * -22.0
		_park(from, a + PI, 29.0)               # Not faster and not slower than it can.
		me.control.throttle = 1.0
		hurt = 0.0
		horde.calm = false
		var t0 := Net.now()
		while Net.now() < t0 + 2.6 and hurt <= 0.0:
			await _secs(0.02)
			f.ready_at = Net.now() + 9.0          # Only from above, this time.
			if l.go > 0.0 and absf(Net.now() - l.land) < 0.012:
				var ahead := me.global_basis.inverse() * (l.to - me.global_position)
				print('   car at %.1f m/s, the spider lands %.1f m in front of its middle, %.1f m beside; gap %.2f' % [me.speed, -ahead.z, ahead.x, Horde.car_gap(me, l.to + Vector3.UP * 0.4)])
		got += 1 if hurt > 0.0 else 0
		fell += 1 if l.go > 0.0 else 0
		me.control.clear()
	_tell(fell >= 5 and got >= fell - 1 and got >= 4, "driving straight on under it: it fell %d of 6 times and hit %d" % [fell, got])

	# Shot off its thread.
	await _empty()
	f = await _hanging()
	l = s._lines[f.id]
	horde.hit(f, f.max_hp * 0.2, 0, Vector3(0, 0.2, -1).normalized(), 2.0, me.slot)
	var t1 := Net.now()
	while f.state != Foe.S.FLAT and Net.now() < t1 + 4.0:
		await _secs(0.02)
	var fall := Net.now() - t1
	var soft := horde.folk.spiders.worth(f, 0, Vector3.ZERO)
	while f.state == Foe.S.FLAT and Net.now() < t1 + 8.0:
		await _secs(0.02)
	_tell(fall < 1.6 and soft > 1.4 and f.alive and f.state == Foe.S.MOVE and not s._lines.has(f.id), "shot off its thread: on its back after %.2f s, up again after %.2f s, hits count %.1f times until then" % [fall, Net.now() - t1, soft])

	# From the ground.
	await _empty()
	f = _put("spider", 0.0, -16.0)
	horde.calm = false
	await _secs(0.1)
	f.pos = data.on_ground(at.x, at.z - 16.0)
	f.show = f.pos
	_up(f)
	hurt = 0.0
	var t2 := Net.now()
	var wind := 0.0
	var start := Vector3.ZERO
	var d := 0.0
	while Net.now() < t2 + 9.0 and hurt <= 0.0:
		var before := Net.now()
		await _secs(0.0084)
		if f.state == Foe.S.WINDUP:
			wind += Net.now() - before
			start = f.pos
			d = _flat(f.pos, me.global_position)
	_tell(hurt > 0.0 and d < Spiders.LEAP + 0.1 and d > 5.0 and wind > 0.4, "on the ground: %.1f s until it had the car, %.2f s of warning, jumped from %.1f m" % [Net.now() - t2, wind, d])

	# The web.
	var secs: Array[float] = []
	var pace: Array[float] = []
	for how in 3:
		await _empty()
		_park(at + Vector3(0, 0, room - 5.0), 0.0, 18.0)
		me.webbed = Spiders.WEB if how > 0 else 0.0
		me.control.throttle = 1.0
		me.battery = 100.0
		me.control.boost = how == 2
		var t3 := Net.now()
		await _secs(1.0)
		pace.append(me.speed)
		while me.webbed > 0.0 and Net.now() < t3 + 6.0:
			_park(at + Vector3(0, 0, room - 5.0), 0.0, 18.0)
			me.control.throttle = 1.0
			me.control.boost = how == 2
			me.battery = 100.0
			for i in 50:
				if me.webbed > 0.0:
					await _secs(0.0084)
		secs.append(Net.now() - t3)
		me.control.clear()
	_tell(secs[1] > 2.7 and secs[1] < 3.4 and secs[2] < 1.4 and pace[1] < pace[0] * 0.8, "the web: %.1f m/s after a second instead of %.1f; gone after %.1f s, with nitro after %.1f s" % [pace[1], pace[0], secs[1], secs[2]])
