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
