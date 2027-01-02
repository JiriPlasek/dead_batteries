extends Node
## Those who live on the floor, one kind after the other in front of a car. Checks the trick of each of them by numbers.
##   GODOT_ARGS="--headless --fixed-fps 120" bash tools/dev/run.sh -t 300 tools/dev/folk.gd [--who=fair,roach,spider,squad,teeth,fly,rat] [--car=repo] [--wave=9]
## Prints one line for every check, GOOD or BAD, and how many were bad. folkshow.gd takes the pictures.
## GUARDS enemies/floor_ enemies/rat enemies/roach enemies/spider enemies/web enemies/soldier enemies/teeth enemies/flies enemies/foe.gd enemies/horde.gd :: -t 300

const TRIES := 12                      ## So many volleys for each way of getting out of them: with six it was chance that decided.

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
	await _secs(0.1)
	horde.folk.clear()
	await _secs(0.2)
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


# --- All of them ------------------------------------------------------------------------------------------------------------------

## Whoever is healthy survives any single blow, in the last wave, in the weakest car, with any number of people at the table.
## What a volley does to somebody who stands still, a bullet and the rocket, counts as one.
func _fair() -> void:
	var weak := INF
	for c: Content.CarDef in Content.cars.values():
		weak = minf(weak, c.hp)
	var line := ""
	var worst := 0.0
	for n: int in [1, 2, 3, 8]:
		Director.tune(3 * Run.WAVES - 1, n)
		var most := (Content.enemies["rifleman"].shot_dmg + Content.enemies["bazooka"].dmg) * horde.dmg_scale
		var who := "a volley"
		for e in Content.enemy_list:
			var d := maxf(e.dmg, e.shot_dmg) * horde.dmg_scale
			if e.act == 2 and d > most:
				most = d
				who = e.id
		line += "%s%d: %.0f (%s)" % [", " if line != "" else "", n, most, who]
		worst = maxf(worst, most)
	Director.tune(Game.run.wave, 1)
	_tell(worst < weak, "the hardest single blow of the last wave, by how many are playing: %s; the weakest car has %.0f" % [line, weak])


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

	# Being run over: really, by a car. First by one that has nothing on its front, and by the same one again...
	await _over_them(them, 1.0, 30.0)
	var dead := them.filter(func(f: Foe) -> bool: return not f.alive).size()
	var on_back := them.filter(func(f: Foe) -> bool: return f.alive and f.back).size()
	var met := them.filter(func(f: Foe) -> bool: return f.last_hit > 0.0).size()
	_tell(met >= 14 and dead <= 2 and on_back >= met - 3, "run over at 30 m/s by a car as it comes: of %d it hit %d are on their backs, %d dead" % [met, on_back, dead])
	_park(at + Vector3(room - 4.0, 0, 0))
	await _secs(2.6)
	_tell(folk.roaches.got_up >= on_back - 1, "%d of them got up again" % folk.roaches.got_up)
	await _again(them, 30.0)
	var gone := them.filter(func(f: Foe) -> bool: return not f.alive).size()
	_tell(gone >= on_back * 0.6, "run over once more: %d of those %d are dead" % [gone, on_back])
	# ...then by one that somebody has put something on.
	await _over_them(them, 2.6, 42.0)
	var killed := them.filter(func(f: Foe) -> bool: return not f.alive).size()
	var hard := them.filter(func(f: Foe) -> bool: return f.id % Roaches.HARD == 0).size()
	var kick := them.filter(func(f: Foe) -> bool: return f.alive and f.back).size()
	_tell(killed >= 4 and kick >= 4, "at 42 m/s with a ram on it: %d dead, %d on their backs (%d hard ones)" % [killed, kick, hard])
	var twice := 0
	for f in them:
		if f.alive and f.back:
			horde.hit(f, 9999.0, Foe.RAM, Vector3(0, 0.2, -1).normalized(), 30.0, me.slot)
			twice += 1 if f.alive else 0
	_tell(twice == 0, "nobody does it twice")
	me.build.ram = 1.0

	# Straight through the middle of them, with a dozen on each side.
	for pace: float in [14.0, 22.0, 30.0, 44.0]:
		var got := 0
		var cost := 0.0
		for n in 4:
			await _empty()
			for i in 24:
				_up(_put("roach", randf_range(3.0, 14.0) * (1.0 if i % 2 == 0 else -1.0), lerpf(room - 24.0, 8.0 - room, i / 23.0)))
			var sits := horde.riders.held
			hurt = 0.0
			_park(at + Vector3(0, 0, room - 6.0), 0.0, pace)
			var over := Net.now() + (room * 2.0 - 14.0) / pace
			while Net.now() < over:
				me.control.throttle = 1.0 if me.speed < pace else 0.0
				me.control.boost = me.speed < pace - 1.0 and pace > 30.0
				await get_tree().physics_frame
			me.control.clear()
			got += horde.riders.held - sits
			cost += hurt
		_tell(got <= 14, "driven through 24 of them at %.0f m/s, %.0f m far: %.1f get hold of the car, %.0f health" % [pace, room * 2.0 - 14.0, got / 4.0, cost / 4.0])


## Two dozen of them in a row, and a car goes over them.
func _over_them(them: Array[Foe], ram: float, speed: float) -> void:
	await _empty()
	them.clear()
	horde.folk.roaches.got_up = 0
	for i in 24:
		var f := _put("roach", randf_range(-0.7, 0.7), room - 16.0 - i * minf((room * 2.0 - 22.0) / 24.0, 3.0))
		_up(f)
		f.stun = 9.0
		them.append(f)
	me.build.ram = ram
	_park(at + Vector3(0, 0, room - 6.0), 0.0, speed)
	me.control.throttle = 1.0
	await _secs(2.4 * 38.0 / speed)
	me.control.clear()


## The same ones, back in a row.
func _again(them: Array[Foe], speed: float) -> void:
	for i in them.size():
		if them[i].alive:
			them[i].pos = data.on_ground(at.x + randf_range(-0.7, 0.7), at.z + room - 16.0 - i * minf((room * 2.0 - 22.0) / 24.0, 3.0))
			them[i].vel = Vector3.ZERO
			them[i].stun = 9.0
	_park(at + Vector3(0, 0, room - 6.0), 0.0, speed)
	me.control.throttle = 1.0
	await _secs(2.4 * 38.0 / speed)
	me.control.clear()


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
	horde.hit(f, f.max_hp * 0.22, 0, Vector3(0, 0.2, -1).normalized(), 2.0, me.slot)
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


# --- Plastic soldiers -------------------------------------------------------------------------------------------------------------

## A squad with somebody who has the tube, `far` from the middle, on its feet and in one squad.
func _men(n: int, far: float, tube := true) -> Array[Foe]:
	var them: Array[Foe] = []
	for i in n:
		them.append(_put("rifleman", randf_range(-3.0, 3.0), -far + randf_range(-3.0, 3.0)))
	if tube:
		them.append(_put("bazooka", 0.0, -far))
	await _secs(0.1)
	for f in them:
		_up(f)
	return them


func _squad() -> void:
	var s := horde.folk.soldiers
	# The way the director sends them, straight out of the ground: some are on their feet a moment before the others.
	var whole := 0
	for k in 20:
		await _empty()
		horde.calm = false
		for i in 6:
			_put("bazooka" if i == 5 else "rifleman", (i % 3 - 1) * 1.8, -30.0 - 2.0 * (i / 3))
		var since := Net.now()
		while Net.now() < since + 8.0 and not s._squads.values().any(func(q: Soldiers.Squad) -> bool: return q.phase == Soldiers.Phase.AIM):
			await _secs(0.0084)
		for q: Soldiers.Squad in s._squads.values():
			if q.phase == Soldiers.Phase.AIM and q.beside.size() == 6:
				whole += 1
	_tell(whole == 20, "straight out of the ground: %d of 20 squads fire their first volley all together" % whole)
	await _empty()
	# A car that stays where it is.
	horde.calm = false
	var far := minf(room - 3.0, 45.0)
	var them := await _men(6, far)
	var f0 := them[0]
	var t0 := Net.now()
	var aimed := 0.0
	var held := 0.0
	var fired := 0.0
	var ticks := 0
	var last := s.shots
	var bent := 0.0
	var gaps := Vector2(99.0, 0.0)
	var warn := Vector3.INF
	var warned := 0.0
	hurt = 0.0
	while Net.now() < t0 + 14.0 and (fired == 0.0 or Net.now() < fired + 0.3):
		await _secs(0.0084)
		if aimed == 0.0 and s._orders.size() > 0:
			aimed = Net.now()
			var line: Array[Vector2] = []
			for f in them:
				if f.def.id == "rifleman":
					line.append(Vector2(f.pos.x, f.pos.z))
			var a := Vector2.INF
			var b := Vector2.INF
			for p in line:
				for q in line:
					if a == Vector2.INF or p.distance_to(q) > a.distance_to(b):
						a = p
						b = q
			for p in line:
				bent = maxf(bent, absf((p - a).dot((b - a).normalized().orthogonal())))
			line.sort_custom(func(p: Vector2, q: Vector2) -> bool: return p.distance_to(a) < q.distance_to(a))
			for i in line.size() - 1:
				gaps = Vector2(minf(gaps.x, line[i].distance_to(line[i + 1])), maxf(gaps.y, line[i].distance_to(line[i + 1])))
		if held == 0.0 and s._orders.values().any(func(o: Soldiers.Order) -> bool: return o.point != Vector3.INF):
			held = Net.now()
		if s.shots > last:
			ticks += 1
			last = s.shots
			if fired == 0.0:
				fired = Net.now()
	_tell(aimed > 0.0 and aimed - t0 < 7.0 and bent < 0.6 and gaps.x > 1.5, "six and a tube from %.0f m away: in line and shouting after %.1f s; the line is %.2f m out of true, %.1f to %.1f m from man to man" % [far, aimed - t0, bent, gaps.x, gaps.y])
	_tell(ticks == 1 and s.shots == 7 and absf(fired - aimed - Soldiers.AIM_SECS) < 0.05 and fired - held > 0.55, "%d shots in %d tick, %.2f s after the shout; the lines stood still for %.2f s before" % [s.shots, ticks, fired - aimed, fired - held])
	# Where does the rocket come down?
	for w in Game.vfx._warns:
		if w.left > 0.0:
			warn = w.rim.global_position
			warned = w.left
	var rocket: Shots.Shot = null
	for x in Game.shots.shots:
		if x.kind == "rocket":
			rocket = x
	var hit_at := Vector3.INF
	var t1 := Net.now()
	while rocket and Game.shots.shots.has(rocket) and Net.now() < t1 + 3.0:
		hit_at = rocket.pos
		await _secs(0.0084)
	_tell(rocket != null and warn != Vector3.INF and _flat(hit_at, warn) < 1.3, "the rocket comes down %.2f m from the middle of its mark, %.2f s after the mark was there; parked car: %.0f health for all of it" % [_flat(hit_at, warn), warned, hurt])

	# Nobody goes back, ever; and they come closer.
	var way: Array[float] = []
	t1 = Net.now()
	var from := s.volleys
	while Net.now() < t1 + 16.0:
		_park(at)
		await _secs(0.25)
		var d := 0.0
		var n := 0
		for f in them:
			if f.alive and f.state != Foe.S.THROWN:
				d += _flat(f.pos, me.global_position)
				n += 1
		way.append(d / maxi(n, 1))
	var back := 0.0
	var low := 999.0
	for d in way:
		low = minf(low, d)
		back = maxf(back, d - low)
	_tell(back < 2.5 and low < 22.0, "%d volleys in 16 s, one every %.1f s; from %.0f m to %.0f m, never more than %.1f m back" % [s.volleys - from, 16.0 / maxi(s.volleys - from, 1), way[0], way[-1], back])

	# How much of a volley hits somebody who does this or that?
	for how: String in ["drives on", "turns", "brakes", "jumps"]:
		var hits := 0
		var shot := 0
		var worst := 0
		for k in TRIES:
			await _empty()
			horde.calm = true
			them = await _men(5, 24.0, false)
			var t2 := Net.now()
			await _secs(1.2)
			# Across their line of fire, from one side to the other.
			var side := 1.0 if k % 2 == 0 else -1.0
			_park(at + Vector3(-side * minf(room - 4.0, 31.0), 0.0, 4.0), -side * PI * 0.5, 29.0)
			me.control.throttle = 1.0
			horde.calm = false
			for q: Soldiers.Squad in s._squads.values():
				if q.phase == Soldiers.Phase.FORM:
					q.due = 0.0
			var n0 := s.shots
			blows.clear()
			var seen := 0.0
			while Net.now() < t2 + 8.0 and (s.shots == n0 or Net.now() < seen + 1.4):
				await _secs(0.0084)
				var fixed := s._orders.values().any(func(o: Soldiers.Order) -> bool: return o.point != Vector3.INF)
				if seen == 0.0 and fixed:
					seen = Net.now()
				if seen > 0.0 and Net.now() > seen + 0.22:
					# That is how long it takes somebody to see that the lines have stopped.
					match how:
						"turns":
							me.control.steer = 1.0
						"brakes":
							me.control.throttle = -1.0
						"jumps":
							me.control.jump = true
							me.control.jump_pressed = Net.now() < seen + 0.25
				if App.opt("why", "") != "":
					for x in Game.shots.shots:
						if x.by == "rifleman" and absf((x.pos - me.middle()).dot(x.vel.normalized())) < 0.4:
							var off := me.global_basis.inverse() * (x.pos - me.middle())
							print("   %s: car %.1f m/s; shot %.2f in front of its middle, %.2f above" % [how, me.speed, -off.z, off.y])
			me.control.clear()
			hits += blows.size()
			worst = maxi(worst, blows.size())
			shot += s.shots - n0
		var share := hits / float(TRIES)
		var good := share >= 0.7 and share <= 2.6 if how == "drives on" else share <= 1.0
		_tell(good and shot >= TRIES * 4, "whoever %s: %.1f of %.1f shots hit, %d at the worst" % [how, share, shot / float(TRIES), worst])

	# Driven into.
	await _empty()
	horde.calm = true
	them = await _men(6, 24.0, false)
	await _secs(2.6)
	me.build.ram = 1.8
	var mid := Vector3.ZERO
	for f in them:
		mid += f.pos / them.size()
	_park(Vector3(mid.x + 14.0, 0.0, mid.z), PI * 0.5, 31.0)
	me.control.throttle = 1.0
	var dead: Array[float] = []
	var pace := me.speed
	await _secs(1.0)
	pace = me.speed
	me.control.clear()
	await _secs(5.5)
	for b in s.toys.all:
		dead.append(Vector2(b.pos.x - s.toys._from[b].x, b.pos.z - s.toys._from[b].z).length())
	dead.sort()
	var lie := s.toys.all.filter(func(b: ToyBodies.Toy) -> bool: return b.still).size()
	_tell(dead.size() >= 3 and dead[-1] > 12.0 and lie >= dead.size() - 1 and pace > 24.0, "driven into: %d dead, they flew %.0f to %.0f m, %d lie still six seconds later; the car still does %.1f m/s" % [dead.size(), dead[0] if dead.size() else 0.0, dead[-1] if dead.size() else 0.0, lie, pace])

	# On fire.
	await _empty()
	horde.calm = true
	them = await _men(5, 24.0, false)
	await _secs(2.6)
	var hot := them[0]
	var hp := hot.hp
	horde.hit(hot, 8.0, Foe.IGNITE, Vector3.UP, 0.0, me.slot)
	var dps := hot.burn_dps / s.burns
	hot.max_hp = 9999.0
	hot.hp = 9999.0
	horde.calm = false
	var n1 := s.shots
	var volley := s.volleys
	t1 = Net.now()
	while s.volleys == volley and Net.now() < t1 + 5.0:
		await _secs(0.02)
	var burning := hot.burn > 0.0
	var lost := (9999.0 - hot.hp) / maxf(Net.now() - t1, 0.01)
	_tell(burning and s.shots - n1 == 4 and lost > dps * 1.8 and s._soft.get(hot.id, 0.0) > 0.4, "on fire: %d of 5 fire; he loses %.0f a second instead of %.0f and has sunk by %d %%" % [s.shots - n1, lost, dps, roundi(s._soft.get(hot.id, 0.0) * 55.0)])
	hot.hp = 1.0
	await _secs(1.0)
	_tell(not hot.alive and s.toys.all.size() == 1 and s.toys.all[0].puddle, "and then he is a puddle (%.0f health at the start)" % hp)

	# Too close.
	await _empty()
	horde.calm = false
	them = await _men(3, 4.0, false)
	hurt = 0.0
	await _secs(2.5)
	_tell(hurt > 0.0, "right in front of them: %.0f health in 2.5 s, from the bayonet" % hurt)


# --- Flies ------------------------------------------------------------------------------------------------------------------------

## Three of them about the car, which they leave alone for now.
func _three() -> Array[Foe]:
	horde.calm = true
	var them: Array[Foe] = []
	for k in 3:
		them.append(_put("fly", (k - 1) * 3.0, -minf(room - 3.0, 50.0)))
	var t0 := Net.now()
	while Net.now() < t0 + 12.0 and them.any(func(f: Foe) -> bool: return _flat(f.pos, me.global_position) > Flies.NEAR.y + 1.0):
		await _secs(0.02)
	return them


func _gun(id: String) -> void:
	me.build.guns[0].id = id
	me.build.recompute()
	Game.cars.tell_build(me.slot)


func _fly() -> void:
	var s := horde.folk.flies
	var t0 := Net.now()
	var them := await _three()
	var there := Net.now() - t0

	# Where they are, and how they get from one place to the next.
	var far := Vector2(99.0, 0.0)
	var high := Vector2(99.0, 0.0)
	var quick := 0.0
	var still := 0
	var all := 0
	var turns := 0
	var was: Array[int] = [0, 0, 0]
	t0 = Net.now()
	while Net.now() < t0 + 10.0:
		await _secs(0.0084)
		for k in 3:
			var f := them[k]
			var d := _flat(f.pos, me.global_position)
			var h := f.pos.y - data.height(f.pos.x, f.pos.z)
			far = Vector2(minf(far.x, d), maxf(far.y, d))
			high = Vector2(minf(high.x, h), maxf(high.y, h))
			quick = maxf(quick, f.vel.length())
			all += 1
			still += 1 if f.vel.length() < 4.0 else 0
			if f.beat != was[k]:
				turns += 1
				was[k] = f.beat
	# Right over the car is fine, as long as it is over it.
	_tell(there < 6.0 and far.y < 13.0 and high.x > 0.8 and high.y < 5.0 and quick > 15.0 and still > all * 0.2 and still < all * 0.75,
		"there after %.1f s; %.1f to %.1f m from the car, %.1f to %.1f m high, up to %.0f m/s, hanging still %d %% of the time, a new place %.1f times a second" % [
		there, far.x, far.y, high.x, high.y, quick, roundi(still * 100.0 / all), turns / 60.0])

	# One bullet, dead on. And another one right behind it.
	var g: Content.Gun = Content.guns["nail_gun"]
	var gone := 0
	var aside := 99.0
	var second := 0
	var shot := 0
	for k in 40:
		var f: Foe = them[k % 3]
		t0 = Net.now()
		while Net.now() < t0 + 3.0 and (f.beat != 0 or Net.now() < maxf(f.blink_at, f.lunge_end) or f.centre().distance_to(me.middle()) < 4.6):
			await _secs(0.0084)
		var from := me.middle()
		var dir := (f.centre() - from).normalized()
		var hp := f.hp
		me.arsenal._bullet(from, dir, g, 0.5, 0, 0)
		await _secs(0.2)
		if f.hp < hp:
			continue
		gone += 1
		var to := f.centre() - from
		aside = minf(aside, (to - dir * to.dot(dir)).length())
		me.arsenal._bullet(from, to.normalized(), g, 0.5, 0, 0)
		await _secs(0.15)
		second += 1 if f.hp < hp else 0
	for k in 20:
		var f: Foe = them[k % 3]
		await _secs(0.3)
		var hp := f.hp
		me.arsenal._bullet(me.middle(), (f.centre() - me.middle()).normalized(), Content.guns["boomstick"], 0.5, 0, 0)
		await _secs(0.15)
		shot += 1 if f.hp < hp else 0
	_tell(gone >= 30 and gone <= 39 and aside > 1.4 and second >= gone - 1 and shot >= 18, "a bullet dead on: %d of 40 were not there any more, at least %.1f m aside after 0.2 s; right behind it a second one: %d of %d hit; shot: %d of 20 hit" % [gone, aside, second, gone, shot])

	# What it takes to get rid of all three, with an aim as quick as a hand. And if they saw nothing coming?
	for id: String in ["nail_gun", "staple_gun", "boomstick", "hairspray_torch"]:
		var took: Array[float] = []
		for blind in 2:
			await _empty()
			_gun(id)
			them = await _three()
			t0 = Net.now()
			var aim := them[0].centre()
			while Net.now() < t0 + 60.0:
				var best: Foe = null
				for f in them:
					if f.alive and (best == null or f.pos.distance_squared_to(me.global_position) < best.pos.distance_squared_to(me.global_position)):
						best = f
					f.blink_at = 1e9 if blind else f.blink_at
				if best == null:
					break
				aim = aim.lerp(best.centre(), 1.0 - exp(-8.0 * 0.0167))
				me.control.aim = aim
				me.control.fire = true
				await _secs(0.0084)
			me.control.clear()
			took.append(Net.now() - t0)
		_tell(took[0] < 40.0, "all three with the %s: %.1f s; %.1f s if they never got out of the way" % [Content.guns[id].name, took[0], took[1]])
	_gun("nail_gun")

	# The buzzing stops.
	await _empty()
	them = await _three()
	horde.calm = false
	hurt = 0.0
	t0 = Net.now()
	while me.riders.is_empty() and Net.now() < t0 + 15.0:
		await _secs(0.02)
	var first := Net.now() - t0
	if me.riders.is_empty():
		_tell(false, "nobody sat down in 15 s")
		return
	var silent := s._buzz(me.riders[0]).x
	await _secs(1.0)
	hurt = 0.0
	await _secs(6.0)
	var on := me.riders.size()
	_tell(first < 6.0 and silent == 0.0 and on >= 2, "the first one sits down after %.1f s and is silent; %d of them after 7 s, %.1f health a second" % [first, on, hurt / 6.0])
	# Shaken off, it is back in the air before it gets to the floor.
	var sat := me.riders.duplicate()
	horde.riders._off(me, true)
	t0 = Net.now()
	var low := 99.0
	var back := 0.0
	while Net.now() < t0 + 2.0:
		await _secs(0.0084)
		for f: Foe in sat:
			low = minf(low, f.pos.y - data.height(f.pos.x, f.pos.z))
			if f.state != Foe.S.MOVE:
				back = Net.now() - t0
	_tell(low > 0.05 and back < 1.0 and me.riders.is_empty(), "shaken off: all %d fly again after %.2f s, never lower than %.1f m, and leave the car alone for 2 s" % [sat.size(), back, low])

	# Somebody who keeps driving.
	for pace: float in [22.0, 29.0, 44.0]:
		await _empty()
		them = await _three()
		horde.calm = false
		hurt = 0.0
		var r := minf(room - 12.0, 30.0)
		var sits := horde.riders.held
		var a := 0.0
		var gap := 0.0
		t0 = Net.now()
		while Net.now() < t0 + 20.0:
			await _secs(0.0084)
			a += pace / r * 0.0167
			me.place(Transform3D(Basis(Vector3.UP, -a), data.on_ground(at.x + cos(a) * r, at.z + sin(a) * r) + Vector3.UP * 0.1), Basis(Vector3.UP, -a).z * pace)
			for f in them:
				gap = maxf(gap, _flat(f.pos, me.global_position))
			if me.riders.size() == 3:
				horde.riders._off(me, true)
		_tell(true, "a car that goes round at %.0f m/s: they sat down %d times in 20 s, %.0f health; never further away than %.0f m" % [pace, horde.riders.held - sits, hurt, gap])

	# Out of the air.
	await _empty()
	them = await _three()
	var f0 := them[0]
	horde.hit(f0, 9999.0, 0, Vector3(0.2, 0.0, -1.0).normalized(), 2.0, me.slot)
	await _secs(2.5)
	var left := horde.view.bodies.filter(func(b: HordeView.Body) -> bool: return b.model == f0.model and b.t < 3.0)
	var over := 99.0
	for b: HordeView.Body in left:
		over = minf(over, b.pos.y - data.height(b.pos.x, b.pos.z))
	_tell(not f0.alive and left.size() == 1 and over < 0.6, "shot dead: lies on the floor after 2.5 s (%.2f m over it)" % over)


# --- The rat ----------------------------------------------------------------------------------------------------------------------

## One that stands in the middle, looks along the z axis (away from +z), and has just lost everybody: for the next second
## and a half it only stands there.
func _a_rat(yaw := 0.0) -> Foe:
	horde.calm = true
	_park(at + Vector3(0, 0, -30.0))
	var f := _put("rat", 0.0, 0.0)
	await _secs(Rats.UP_SECS + Rats.OUT_SECS + 0.2)
	_stands_there(f, yaw)
	await _secs(0.3)
	_stands_there(f, yaw)
	return f


func _stands_there(f: Foe, yaw := 0.0) -> void:
	var m: Rats.Mind = horde.folk.rats._minds[f.id]
	f.pos = at
	f.yaw = yaw
	f.vel = Vector3.ZERO
	f.state = Foe.S.MOVE
	f.target = -1
	m.lost = true
	m.lost_at = Net.now()
	m.sore_at = -1.0
	m.pain = 0.0


## So far from its hips, that far round: nought is behind it, a quarter turn is its right side.
func _beside(f: Foe, angle: float, far: float) -> Vector3:
	return horde.folk.rats._hips(f) + Vector3(sin(angle), 0.0, cos(angle)).rotated(Vector3.UP, f.yaw) * far


func _rat() -> void:
	for what: String in ["up", "eye", "bite", "trap", "run", "wall", "side", "end"]:
		await _empty()
		await call("_rat_" + what)


## Up through the floor.
func _rat_up() -> void:
	horde.calm = true
	var f := _put("rat", 0.0, -24.0)
	var t0 := Net.now()
	await _secs(0.3)
	var hp := f.hp
	horde.hit(f, 50.0, 0, Vector3.FORWARD, 1.0, me.slot)
	var touched := hp - f.hp
	while f.under and Net.now() < t0 + 5.0:
		await _secs(0.0084)
	var under := Net.now() - t0
	while f.state == Foe.S.RISE and Net.now() < t0 + 6.0:
		await _secs(0.0084)
	_tell(touched == 0.0 and absf(under - Rats.UP_SECS) < 0.1 and f.state == Foe.S.MOVE and horde.worms.has(f), "one hears it for %.2f s, nobody can hit it until then; it stands there after %.2f s, %.0f m from the car" % [under, Net.now() - t0, _flat(f.pos, me.global_position)])
	await _empty()
	hurt = 0.0
	f = _put("rat", 1.0, 0.0)
	await _secs(0.5)
	_park(f.pos + Vector3(1.0, 0.0, 0.0))
	await _secs(1.3)
	_tell(hurt > 5.0, "whoever stands where it comes through: %.0f health" % hurt)


## One eye.
func _rat_eye() -> void:
	var s := horde.folk.rats
	var f := await _a_rat()
	var seen := ""
	var right := 0
	var rows: Array[Array] = [[0.0, "ahead", true], [-90.0, "right", true], [-150.0, "right behind", true], [30.0, "a little left", true], [60.0, "left", false], [120.0, "left behind", false], [180.0, "behind", false]]
	for row: Array in rows:
		var a := deg_to_rad(float(row[0]))
		_park(at + Vector3(-sin(a), 0.0, -cos(a)) * 14.0)
		await _secs(0.05)
		_stands_there(f)
		var c := s._whom(f)
		right += 1 if (c != null) == row[2] else 0
		seen += " %s %s," % [row[1], "yes" if c else "no"]
	_tell(right == rows.size(), "does it see somebody:%s" % seen.trim_suffix(","))

	# Whoever is on its left has peace, as long as he does nothing.
	_park(at + Vector3(-12.0, 0.0, 0.0))
	await _secs(0.05)
	_stands_there(f)
	var t0 := Net.now()
	while Rats.blind(Rats.bearing(f.pos, f.yaw, me.global_position)) and Net.now() < t0 + 12.0:
		await _secs(0.02)
	var peace := Net.now() - t0
	_stands_there(f)
	await _secs(0.2)
	t0 = Net.now()
	var hp := f.hp
	horde.hit(f, 40.0, 0, Vector3.RIGHT, 1.0, me.slot)
	var soft := hp - f.hp
	hp = f.hp
	horde.hit(f, 40.0, 0, Vector3.LEFT, 1.0, me.slot)
	var plain := hp - f.hp
	while Rats.blind(Rats.bearing(f.pos, f.yaw, me.global_position)) and Net.now() < t0 + 12.0:
		await _secs(0.02)
	_tell(peace > 3.5 and absf(soft - 60.0) < 0.5 and absf(plain - 40.0) < 0.5 and Net.now() - t0 > 0.9 and Net.now() - t0 < 2.2,
		"on its left one has %.1f s of peace, a shot of 40 from there takes %.0f and from the right %.0f; after that it has him in its eye again within %.2f s" % [peace, soft, plain, Net.now() - t0])


## Only this one of its tricks, whatever else it would like to do.
func _only(f: Foe, what: int) -> void:
	var m: Rats.Mind = horde.folk.rats._minds[f.id]
	m.bite = 0.0 if what == Rats.BITE else Net.now() + 99.0
	m.swing = 0.0 if what == Rats.SWING else Net.now() + 99.0
	m.run = 0.0 if what == Rats.RUN else Net.now() + 99.0


func _rat_bite() -> void:
	var s := horde.folk.rats
	var gone := 0
	var when := 0.0
	var much := 0.0
	for how in 4:
		await _empty()
		var f := await _a_rat()
		_only(f, Rats.BITE)
		_park(at + Vector3(0, 0, -7.0), [0.0, 0.0, PI * 0.5, -PI * 0.5][how])
		hurt = 0.0
		horde.calm = false
		var n0 := s.bites
		var t0 := Net.now()
		while s.bites == n0 and Net.now() < t0 + 5.0:
			await _secs(0.0084)
		t0 = Net.now()
		if how > 0:
			await _secs(0.35)
			me.control.throttle = 1.0
		while hurt <= 0.0 and Net.now() < t0 + 1.6:
			await _secs(0.0084)
		me.control.clear()
		if how == 0:
			when = Net.now() - t0
			much = hurt
		else:
			gone += 1 if hurt <= 0.0 else 0
	_tell(absf(when - Rats.BITE_IN) < 0.03 and much > 10.0 and gone >= 2, "bite: the teeth meet %.2f s after it draws back, %.0f health; whoever drives off 0.35 s after that starts: %d of 3 get away" % [when, much, gone])


## The trap, all the way round, against somebody who stands there and against somebody who jumps.
func _rat_trap() -> void:
	var s := horde.folk.rats
	var says := ""
	var got := 0
	var over := 0
	# It arrives at these times. Whoever jumps does so a quarter of a second before that.
	var due: Dictionary[int, float] = {90: 1.0, 135: 1.08, 180: 1.15, 225: 1.27, 270: 1.38, 20: 0.88}
	s.cleared = 0
	for deg in due:
		# In front of it stands its own head. Somebody can only be there once that has gone round.
		for jump in 2 if deg != 180 else 1:
			await _empty()
			var f := await _a_rat()
			_park(_beside(f, deg_to_rad(deg), 6.2 if deg != 180 else 25.0))
			await _secs(0.3)
			hurt = 0.0
			var swept := s.swept
			s._swing(f, s._minds[f.id], Net.now())
			var t0 := Net.now()
			var jumped := false
			var there := deg != 180
			while Net.now() < t0 + 2.3 and s.swept == swept:
				await _secs(0.0084)
				if not there and Net.now() > t0 + due[deg] - 0.25:
					there = true
					_park(_beside(f, deg_to_rad(deg), 6.6))
				if jump == 1 and not jumped and Net.now() > t0 + due[deg] - 0.24:
					jumped = true
					me.control.jump = true
					me.control.jump_pressed = true
			me.control.clear()
			if jump == 0:
				got += 1 if s.swept > swept else 0
				says += " %d deg %s" % [deg, ("%.2f s" % (Net.now() - t0)) if s.swept > swept else "missed"]
			else:
				over += 1 if s.swept == swept else 0
	_tell(got == due.size() and over == due.size() - 1, "the trap, hits after:%s (0 is behind it, 90 its right); %d of %d hit where they stood, %d of %d who jumped were not (%d times it went through under the car)" % [says, got, due.size(), over, due.size() - 1, s.cleared])
	await _empty()
	var f := await _a_rat()
	_park(_beside(f, PI, Rats.ROUND * f.size + 1.6))
	await _secs(0.3)
	hurt = 0.0
	s._swing(f, s._minds[f.id], Net.now())
	await _secs(2.2)
	_tell(hurt <= 0.0, "just outside the mark: %.0f health" % hurt)


## It runs somebody down.
func _rat_run() -> void:
	var s := horde.folk.rats
	var got := 0
	var gone := 0
	var top := 0.0
	var warned := 99.0
	var much := 0.0
	for how in 4:
		await _empty()
		var f := await _a_rat()
		_only(f, Rats.RUN)
		_park(at + Vector3(0, 0, -30.0), PI * 0.5)
		hurt = 0.0
		horde.calm = false
		var n0 := s.runs
		var t0 := Net.now()
		while s.runs == n0 and Net.now() < t0 + 6.0:
			await _secs(0.0084)
		t0 = Net.now()
		if how > 0:
			await _secs(0.4 + how * 0.3)
			me.control.throttle = 1.0
			me.control.boost = how == 3
		while Net.now() < t0 + 3.5 and hurt <= 0.0:
			await _secs(0.0084)
			top = maxf(top, f.vel.length())
		me.control.clear()
		if how == 0:
			got = 1 if hurt > 0.0 else 0
			much = hurt
			warned = Net.now() - t0
		else:
			gone += 1 if hurt <= 0.0 else 0
	_tell(got == 1 and gone == 3 and top > 18.0, "it runs at somebody 30 m away with %.0f m/s: he is hit %.1f s after it crouched and loses %.0f health; whoever drives off 0.7, 1.0 or 1.3 s after that: %d of 3 get away" % [top, warned, much, gone])


func _rat_wall() -> void:
	var s := horde.folk.rats
	var wall := Vector3.INF
	var way := Vector3.ZERO
	for k in range(12, 160):
		for a in 48:
			var d := Vector3.FORWARD.rotated(Vector3.UP, TAU * a / 48.0)
			var q := at + d * k
			if wall == Vector3.INF and data.is_blocked(q.x, q.z) and data.is_blocked(q.x + d.x * 2.0, q.z + d.z * 2.0) and not horde._blocked_between(at, at + d * (k - 4.0)):
				wall = q
				way = d
	var f := await _a_rat(Rats._yaw_to(at, wall))
	var m: Rats.Mind = s._minds[f.id]
	f.pos = data.on_ground(wall.x - way.x * 20.0, wall.z - way.z * 20.0)
	_park(f.pos - way * 20.0)
	await _secs(0.05)
	f.yaw = Rats._yaw_to(f.pos, wall)
	var n0 := s.walls
	m.till = Net.now() + 4.0
	horde._go(f, Foe.S.AIM)
	var t0 := Net.now()
	while s.walls == n0 and Net.now() < t0 + 4.0:
		await _secs(0.02)
	var state := f.state
	var far := _flat(f.pos, wall)
	t0 = Net.now()
	while f.state == Foe.S.SPENT and Net.now() < t0 + 4.0:
		await _secs(0.02)
	_tell(s.walls > n0 and state == Foe.S.SPENT and Net.now() - t0 > 1.0, "with a wall in front of it: runs into it, stops %.1f m from it and needs %.1f s to get over that" % [far, Net.now() - t0])


## As solid as a lorry.
func _rat_side() -> void:
	var f := await _a_rat()
	var hp := f.hp
	var says := ""
	var good := true
	for pace: float in [24.0, 5.0]:
		_stands_there(f)
		_park(at + Vector3(16.0, 0.0, 2.0), PI * 0.5, pace)
		me.control.throttle = 1.0 if pace > 10.0 else 0.35
		hurt = 0.0
		hp = f.hp
		var deep := 0.0
		var t0 := Net.now()
		while Net.now() < t0 + (2.0 if pace > 10.0 else 4.0):
			await _secs(0.0084)
			_stands_there(f)
			var q := f.core(me.middle() + Vector3.UP)
			deep = maxf(deep, Rats.FLANK * f.size - Horde.car_gap(me, Vector3(q.x, me.middle().y, q.z)))
		me.control.clear()
		says += " at %.0f m/s: it loses %.0f of %.0f health, the car gets %.2f m into it at most and ends up %.1f m from its middle;" % [pace, hp - f.hp, f.max_hp, deep, _flat(me.global_position, f.core(me.global_position))]
		good = good and deep < 1.0 and me.global_position.x > at.x + 0.5 and (pace < 10.0 or hp > f.hp)
	_tell(good, "driven into its side" + says)


## A third of its life at a time, and then all of it. The small ones had better keep out of the way.
func _rat_end() -> void:
	var s := horde.folk.rats
	var f := await _a_rat()
	var spent := 0
	for k in 2:
		horde.hit(f, f.max_hp * 0.34, 0, Vector3.LEFT, 1.0, me.slot)
		await _secs(0.12)
		spent += 1 if f.state == Foe.S.SPENT else 0
		await _secs(2.0)
	var bugs: Array[Foe] = []
	for k in 8:
		var p := _beside(f, TAU * k / 8.0, 6.3) - at
		var bug := _put("roach", p.x, p.z)
		_up(bug)
		bug.stun = 9.0
		bugs.append(bug)
	await _secs(0.3)
	s._swing(f, s._minds[f.id], Net.now())
	await _secs(2.2)
	var thrown := bugs.filter(func(o: Foe) -> bool: return not o.alive or o.hp < o.max_hp).size()
	horde.hit(f, 99999.0, 0, Vector3.LEFT, 1.0, me.slot)
	await _secs(1.5)
	var lies := s.dead.size()
	await _secs(18.0)
	_tell(spent == 2 and thrown >= 5 and not f.alive and lies == 1 and s.dead.is_empty() and not horde.worms.has(f), "staggers %d times, its trap takes %d of 8 roaches with it, dead it lies there and is gone 18 s later" % [spent, thrown])


# --- Chatterteeth -----------------------------------------------------------------------------------------------------------------

func _teeth() -> void:
	var s := horde.folk.teeth
	# The rhythm. It is not allowed to bite for now.
	horde.calm = false
	var f := _put("teeth", 0.0, -minf(room - 3.0, 50.0))
	var t0 := Net.now()
	var spans: Array[Vector2] = []           # state, seconds
	var was := -1
	var since := t0
	var way := 0.0
	var secs := 0.0
	var off := 0.0
	var n := 0
	var last := f.pos
	while Net.now() < t0 + 26.0 and spans.size() < 6:
		await _secs(0.0084)
		_park(at + Vector3(20.0 * sin(Net.now() * 0.7), 0.0, 0.0))
		f.ready_at = Net.now() + 9.0
		if f.state != was:
			if was >= 0:
				spans.append(Vector2(was, Net.now() - since))
			was = f.state
			since = Net.now()
		if f.state == Foe.S.MOVE:
			way += _flat(f.pos, last)
			secs += 0.0167
			if f.vel.length() > 3.0:
				off += absf(Vector2(f.vel.x, f.vel.z).angle_to(Vector2(me.global_position.x - f.pos.x, me.global_position.z - f.pos.z)))
				n += 1
		last = f.pos
	var text := ""
	for v in spans:
		text += " %s %.1f" % [Foe.S.keys()[int(v.x)], v.y]
	var mad := spans.filter(func(v: Vector2) -> bool: return int(v.x) == Foe.S.MOVE)
	var spent := spans.filter(func(v: Vector2) -> bool: return int(v.x) == Foe.S.SPENT)
	_tell(mad.size() >= 1 and spent.size() >= 2 and (mad[0] as Vector2).y > 5.9 and (mad[0] as Vector2).y < 8.2 and absf((spent[1] as Vector2).y - Teeth.WIND) < 0.2,
		"rhythm:%s s; %.1f m/s while it is wound up, %d degrees beside the way to the car on average" % [text, way / maxf(secs, 0.1), roundi(rad_to_deg(off / maxi(n, 1)))])

	# What a hit is worth.
	var hp := f.hp
	while f.state != Foe.S.MOVE and Net.now() < t0 + 60.0:
		await _secs(0.02)
	hp = f.hp
	horde.hit(f, 10.0, 0, Vector3.FORWARD, 0.0, me.slot)
	var shut := hp - f.hp
	while f.state != Foe.S.SPENT and Net.now() < t0 + 60.0:
		_park(at + Vector3(40.0, 0.0, 0.0))
		f.ready_at = Net.now() + 9.0
		await _secs(0.02)
	hp = f.hp
	horde.hit(f, 10.0, 0, Vector3.FORWARD, 0.0, me.slot)
	_tell(shut < 8.0 and hp - f.hp > 19.0, "a hit of 10 takes %.0f off it while it hops, %.0f when it has run down" % [shut, hp - f.hp])

	# Into the bumper, and off it again when it has run down.
	await _empty()
	horde.calm = false
	f = _put("teeth", 0.0, -30.0)
	t0 = Net.now()
	while f.rides < 0 and Net.now() < t0 + 20.0:
		await _secs(0.02)
	var got := Net.now() - t0
	var held := Net.now()
	hurt = 0.0
	var gap := 0.0
	while f.rides >= 0 and Net.now() < t0 + 40.0:
		await _secs(0.02)
		if Net.now() > held + 0.4:
			gap = maxf(gap, Horde.car_gap(me, me.global_transform * Riders.place(f, me, Net.now()) * (f.def.jaws * f.size)))
	var on := Net.now() - held
	var over := Net.now() - f.due
	while f.state != Foe.S.SPENT and Net.now() < t0 + 45.0:
		await _secs(0.02)
	_tell(got < 12.0 and on > 0.5 and absf(over) < 0.2 and f.state == Foe.S.SPENT and gap < 0.25, "it has the bumper after %.1f s and keeps it for %.1f s, %.1f health a second; its teeth are never more than %.2f m from the metal; it lets go %.2f s after its spring has run down" % [got, on, hurt / maxf(on, 0.1), gap, over])

	# Somebody who keeps driving, with three of them after him.
	await _empty()
	horde.calm = false
	for k in 3:
		_put("teeth", (k - 1) * 12.0, -30.0)
	hurt = 0.0
	blows.clear()
	var bites := horde.riders.held
	var r := minf(room - 12.0, 26.0)
	t0 = Net.now()
	var a := 0.0
	while Net.now() < t0 + 30.0:
		await _secs(0.0084)
		a += 24.0 / r * 0.0167
		var b := Basis(Vector3.UP, -a)
		me.place(Transform3D(b, data.on_ground(at.x + cos(a) * r, at.z + sin(a) * r) + Vector3.UP * 0.1), b.z * -24.0 * -1.0)
	_tell(horde.riders.held - bites >= 1, "three of them after a car that goes round at 24 m/s and never shakes them off: they got hold of it %d times in 30 s, %.0f health" % [horde.riders.held - bites, hurt])

	# And in pieces.
	await _empty()
	await _secs(7.5)
	f = _put("teeth", 0.0, -12.0)
	await _secs(1.5)
	horde.hit(f, 9999.0, Foe.RAM, Vector3(0.2, 0.2, -1.0).normalized(), 25.0, me.slot)
	await _secs(0.5)
	var broken := TeethModel._broken.size()
	var far := 0.0
	if broken > 0:
		for q in TeethModel._broken[0]._pieces:
			far = maxf(far, _flat(q.pos, f.pos))
	await _secs(7.0)
	_tell(broken == 1 and not f.alive and far > 1.0 and TeethModel._broken.is_empty(), "killed: %d pieces after half a second, up to %.1f m away; all gone after 7 s" % [5 if broken else 0, far])
