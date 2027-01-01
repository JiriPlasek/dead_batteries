extends Node
## Those who live on the floor, photographed from the player's camera while they do what they do.
##   bash tools/dev/run.sh -t 300 tools/dev/folkshow.gd [--who=roach,spider] [--hud] [--dark] [--wave=8] [--every=0.25] [--n=12]
## The pictures are shots/dev/folk_<who>_<what>_<nn>.jpg, with --dark (the lamp is off) folk_dark_<who>_... tools/dev/sheet.py puts
## several of them on one sheet.
## GODOT_ARGS="--fixed-fps 60" and --steps: the game waits while a picture is taken, so that it shows exactly the moment asked for.
## With GODOT_ARGS="--headless --fixed-fps 120" it writes down what is there instead, and pencil.py draws it.
const OUT := "C:/github/personal/dead_batteries/shots/dev/folk_"

var me: Car
var data: MapData
var horde: Horde
var at := Vector3.ZERO
var room := 0.0
var _k: Dictionary[String, int] = {}
var pencil: GDScript = load(App.opt("dev-script", "").get_base_dir() + "/pencil.gd")


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = DisplayServer.get_name() == "headless" or App.has("steps")
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("bots", "0")):
		Net.add_bot()
	Game.run.start(2)
	await _secs(1.0)
	Game.driver.car = null
	Game.run.stage = 2
	Game.run._go(Run.P.WAVE, int(App.opt("wave", "8")), 9000.0)
	await _secs(0.3)
	horde = Game.horde
	data = Game.arena.map.data
	me = Game.my_car()
	Game.cars.hurt_by.connect(func(slot: int, _much: float, _from: Vector3) -> void:
		if slot == me.slot:
			me.hp = me.max_hp())
	if not App.has("hud"):
		Game.hud.visible = false
	if App.has("dark"):
		horde.lights(false)
		if Game.arena.sky.has_method("lamp"):
			Game.arena.sky.call("lamp", false)
			await _secs(6.0)                    # Until one's eyes have got used to it.
	_widest()
	for who in App.opt("who", "roach").split(","):
		await _empty()
		await call("_" + who)
	get_tree().quit()


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout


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


func _empty() -> void:
	var d := Game.run.director
	d._pool.clear()
	d._rushes.clear()
	d._guests.clear()
	horde.wipe()
	horde.folk.clear()
	await _secs(0.3)
	horde.folk.clear()
	horde.view.bodies.clear()
	horde.view.bits.clear()
	_park(at)
	me.safe = 0.0
	Game.cam.locked = false
	Game.cam.follow(me)
	await _secs(0.4)


func _park(p: Vector3, yaw := 0.0, speed := 0.0) -> void:
	me.control.clear()
	var b := Basis(Vector3.UP, yaw)
	me.place(Transform3D(b, data.on_ground(p.x, p.z) + Vector3.UP * 0.5), -b.z * speed)
	Game.cam.yaw = yaw
	Game.cam.pitch = -0.2


func _put(id: String, x: float, z: float) -> Foe:
	return horde.spawn(id, data.on_ground(at.x + x, at.z + z))


func _up(f: Foe) -> void:
	f.state = Foe.S.MOVE
	f.t = 0.0
	f.ready_at = 0.0


func _shot(what: String) -> void:
	var k: int = _k.get(what, 0)
	_k[what] = k + 1
	if DisplayServer.get_name() == "headless":
		pencil.call("take", "%s_%02d" % [what, k])
		return
	await App.shot("%s%s%s_%02d.jpg" % [OUT, "dark_" if App.has("dark") else "", what, k])


## So many pictures, one after the other, of whatever goes on.
func _film(what: String, n: int, every: float) -> void:
	for i in n:
		await _secs(every)
		await _shot(what)


## A camera of my own: from there to there, seen from the car (x right, y up, z behind).
func _from(p: Vector3, to: Vector3, fov := 50.0) -> void:
	Game.cam.locked = true
	var b := Basis(Vector3.UP, me.global_rotation.y)
	Game.cam.film(me.global_position + b * p, me.global_position + b * to, fov, 0.0)


# --- Cockroaches ------------------------------------------------------------------------------------------------------------------

func _roach() -> void:
	# A crowd comes, runs and stops.
	for i in 22:
		_put("roach", randf_range(-14, 14), -26.0 - i * 1.2)
	_park(at + Vector3(0, 0, 4.0))
	Game.cam.pitch = -0.2
	await _film("roach_come", 8, 0.35)
	me.control.throttle = 0.8
	await _film("roach_drive", 5, 0.22)
	me.control.throttle = 0.0
	await _film("roach_on", 6, 0.4)
	# Over they go.
	await _empty()
	for i in 14:
		var f := _put("roach", randf_range(-1.6, 1.6), -14.0 - i * 2.4)
		_up(f)
		f.stun = 9.0
	me.build.ram = 1.6
	_park(at + Vector3(0, 0, 12.0), 0.0, 38.0)
	me.control.throttle = 1.0
	await _film("roach_over", 8, 0.12)
	me.control.clear()
	me.control.throttle = -1.0
	await _secs(0.5)
	me.control.clear()
	_park(at + Vector3(7.0, 0, -22.0), 1.2)
	Game.cam.follow(me)
	Game.cam.pitch = -0.25
	await _film("roach_back", 9, 0.3)
	# The light goes on.
	await _empty()
	for i in 20:
		_up(_put("roach", randf_range(-16, 16), -12.0 - i * 0.9))
	horde.lights(false)
	await _secs(1.2)
	horde.lights(true)
	await _film("roach_light", 6, 0.35)


# --- Spiders ----------------------------------------------------------------------------------------------------------------------

func _hanging(x: float, z: float) -> Foe:
	var f := _put("spider", x, z)
	f.state = Foe.S.MOVE
	await get_tree().physics_frame
	# Not where it likes, but where the camera is.
	var s := horde.folk.spiders
	var foot := data.on_ground(at.x + x, at.z + z)
	var l := s._thread(f, foot)
	f.pos = l.top + Vector3.DOWN * 1.2
	f.show = f.pos
	l.hp = f.hp
	l.last = f.hp
	l.patience = 60.0
	f.vel = Vector3(randf_range(-1.0, 1.0), 0.0, randf_range(-1.0, 1.0))
	horde._go(f, Foe.S.HANG)
	return f


func _spider() -> void:
	horde.calm = true
	_park(at + Vector3(0, 0, 14.0))
	var them: Array[Foe] = []
	for p: Vector2 in [Vector2(-5, -6), Vector2(4, 0), Vector2(0, -16)]:
		them.append(await _hanging(p.x, p.y))
	await _film("spider_hang", 5, 0.55)
	# Off it goes, onto whoever drives through under it.
	horde.calm = false
	me.control.throttle = 0.6
	await _film("spider_drop", 14, 0.16)
	me.control.clear()
	horde.calm = true
	# Shot off its thread.
	await _empty()
	_park(at + Vector3(0, 0, 9.0))
	var f := await _hanging(0.5, -2.0)
	await _secs(3.0)
	horde.hit(f, f.max_hp * 0.22, 0, Vector3(0, 0.2, -1).normalized(), 2.0, me.slot)
	await _film("spider_shot", 7, 0.28)
	# From the ground, and what comes of it.
	await _empty()
	for x: float in [-4.0, 3.0]:
		f = _put("spider", x, -14.0)
		await get_tree().physics_frame
		f.pos = data.on_ground(at.x + x, at.z - 14.0)
		f.show = f.pos
		_up(f)
	horde.calm = false
	await _film("spider_jump", 12, 0.17)
	horde.wipe()
	me.webbed = Spiders.WEB
	me.control.throttle = 1.0
	await _film("spider_web", 6, 0.3)
	me.webbed = Spiders.WEB
	me.control.clear()
	for p: Vector3 in [Vector3(-2.6, 1.7, 3.2), Vector3(2.4, 1.5, -2.8)]:
		me.webbed = Spiders.WEB
		_from(p, Vector3(0.0, 0.4, 0.0))
		await _shot("spider_web_near")
		await _secs(0.2)


# --- Plastic soldiers -------------------------------------------------------------------------------------------------------------

func _men(n: int, x: float, z: float, tube := true, up := true) -> Array[Foe]:
	var them: Array[Foe] = []
	for i in n:
		them.append(_put("rifleman", x + randf_range(-3.0, 3.0), z + randf_range(-3.0, 3.0)))
	if tube:
		them.append(_put("bazooka", x, z))
	await get_tree().physics_frame
	for f in them:
		if up:
			_up(f)
	return them


func _squad() -> void:
	horde.calm = true
	# Somebody has left them lying about.
	_park(at + Vector3(0, 0, 9.0))
	await _men(6, 0.0, -3.0, true, false)
	await _film("squad_rise", 7, 0.13)
	# They come.
	await _empty()
	_park(at + Vector3(0, 0, 40.0))
	var them := await _men(6, 0.0, -14.0)
	await _secs(0.9)
	Game.cam.locked = true
	for i in 3:
		var f := them[0]
		Game.cam.film(f.show + Vector3(5.5, 2.2, 6.5), f.show + Vector3(0, 0.7, -0.5), 55.0, 0.0)
		await _shot("squad_march")
		await _secs(0.12)
	# In line, and what that looks like from the car.
	await _empty()
	_park(at + Vector3(0, 0, 14.0))
	them = await _men(6, 0.0, -9.0)
	horde.calm = false
	var s := horde.folk.soldiers
	var t0 := Net.now()
	while s._orders.is_empty() and Net.now() < t0 + 5.0:
		await _secs(0.02)
	await _film("squad_aim", 5, 0.2)
	await _film("squad_fire", 7, 0.1)
	# The same for somebody who drives past.
	_park(at + Vector3(-22.0, 0, 8.0), -PI * 0.5, 24.0)
	me.control.throttle = 0.7
	Game.cam.follow(me)
	t0 = Net.now()
	while Net.now() < t0 + 5.0 and not s._orders.values().any(func(o: Soldiers.Order) -> bool: return o.point == Vector3.INF and o.at > Net.now()):
		await _secs(0.02)
	_park(at + Vector3(-22.0, 0, 8.0), -PI * 0.5, 24.0)
	me.control.throttle = 0.7
	await _film("squad_past", 8, 0.17)
	# Driven into.
	await _empty()
	horde.calm = true
	them = await _men(6, 0.0, -8.0)
	await _secs(2.2)
	me.build.ram = 1.5
	var mid := Vector3.ZERO
	for f in them:
		mid += f.pos / them.size()
	_park(Vector3(mid.x + 13.0, 0.0, mid.z + 1.2), PI * 0.5 - 0.1, 31.0)
	me.control.throttle = 1.0
	await _film("squad_ram", 9, 0.08)
	me.control.clear()
	_park(Vector3(mid.x + 9.0, 0.0, mid.z + 5.0), PI * 0.5 - 0.4)
	await _film("squad_lie", 4, 0.5)
	# On fire.
	await _empty()
	horde.calm = true
	_park(at + Vector3(0, 0, 3.0))
	them = await _men(4, 0.0, -8.0, false)
	await _secs(1.6)
	for i in 3:
		horde.hit(them[i], 8.0, Foe.IGNITE, Vector3.UP, 0.0, me.slot)
		them[i].hp = [9.0, 40.0, 90.0][i]
	var c := Vector3.ZERO
	for f in them:
		c += f.pos / them.size()
	Game.cam.locked = true
	Game.cam.film(c + Vector3(1.5, 2.3, 7.0), c + Vector3(0, 0.6, 0), 52.0, 0.0)
	await _film("squad_burn", 9, 0.42)


## Thrown about and none the worse for it. And what a fire leaves of them.
func _squad_more() -> void:
	horde.calm = true
	_park(at + Vector3(0, 0, 20.0))
	var them := await _men(4, 0.0, -2.0, true)
	await _secs(1.6)
	var c := Vector3.ZERO
	for f in them:
		c += f.pos / them.size()
	Game.cam.locked = true
	Game.cam.film(c + Vector3(2.0, 2.6, 10.0), c + Vector3(0, 0.8, 0), 56.0, 0.0)
	for f in them:
		horde.throw(f, Vector3(randf_range(-3.0, 3.0), randf_range(8.0, 11.0), randf_range(-3.0, 2.0)))
	await _film("squad_up", 14, 0.16)
	await _empty()
	horde.calm = true
	_park(at + Vector3(0, 0, 20.0))
	them = await _men(3, 0.0, -2.0, false)
	await _secs(1.2)
	c = Vector3.ZERO
	for f in them:
		horde.hit(f, 8.0, Foe.IGNITE, Vector3.UP, 0.0, me.slot)
		f.hp = 14.0
		c += f.pos / them.size()
	Game.cam.locked = true
	Game.cam.film(c + Vector3(1.0, 2.6, 5.0), c, 50.0, 0.0)
	await _film("squad_melt", 8, 0.6)


# --- All six cars, with everybody on them who does that. Needs --bots=5 -------------------------------------------------------------

func _cars() -> void:
	var row: Array[Car] = []
	for c: Car in Game.cars.all.values():
		row.append(c)
		for x in c.get_children():
			if x is BotDriver:
				x.queue_free()
	for who: String in App.opt("ride", "roach,fly,teeth,web").split(","):
		await _empty()
		horde.calm = false
		for i in row.size():
			row[i].control.clear()
			row[i].place(Transform3D(Basis(), data.on_ground(at.x + (i - 2.5) * 6.5, at.z) + Vector3.UP * 0.5), Vector3.ZERO)
			row[i].safe = 0.0
		await _secs(0.6)
		for c in row:
			c.hp = c.max_hp()
			c.webbed = Spiders.WEB if who == "web" else 0.0
			for seat in 5 if who != "web" else 0:
				var f := _put(who, 0.0, -30.0)
				f.state = Foe.S.HELD
				f.t = 0.0
				f.rides = c.slot
				f.seat = seat
				f.due = Net.now() + 99.0
				horde.tell_ride(f, c.slot, seat)
		await _secs(0.9)
		Game.cam.locked = true
		for k in 4:
			var x := -9.75 if k % 2 == 0 else 9.75
			var z := 9.0 if k < 2 else -9.0
			for c in row:
				c.hp = c.max_hp()
				c.webbed = Spiders.WEB if who == "web" else 0.0
			Game.cam.film(at + Vector3(x + 2.0, 4.0, z), at + Vector3(x, 0.6, 0.0), 60.0, 0.0)
			await _secs(0.12)
			await _shot("cars_" + who)


# --- Flies ------------------------------------------------------------------------------------------------------------------------

func _three() -> Array[Foe]:
	horde.calm = true
	var them: Array[Foe] = []
	for k in 3:
		them.append(_put("fly", (k - 1) * 3.0, -minf(room - 3.0, 40.0)))
	await _secs(3.2)
	return them


func _fly() -> void:
	# About the car.
	var them := await _three()
	await _film("fly_about", 10, 0.17)
	# One of them, close by.
	Game.cam.locked = true
	for k in 6:
		var f := them[k % 3]
		var out := (f.show - me.global_position).normalized()
		out.y = 0.0
		Game.cam.film(f.show + out.rotated(Vector3.UP, 0.7) * 3.0 + Vector3.UP * 0.9, f.show + Vector3.UP * 0.5, 50.0, 0.0)
		await _secs(0.03)
		await _shot("fly_near")
		await _secs(0.2)
	# Shot at.
	Game.cam.locked = false
	Game.cam.follow(me)
	await _secs(0.4)
	for k in 3:
		var best := them[0]
		for f in them:
			f.blink_at = 0.0
			if (f.centre() - Game.cam.global_position).normalized().dot(-Game.cam.global_basis.z) > (best.centre() - Game.cam.global_position).normalized().dot(-Game.cam.global_basis.z):
				best = f
		await _shot("fly_dodge")
		me.control.aim = best.centre()
		me.control.fire = true
		await _secs(0.05)
		me.control.fire = false
		await _film("fly_dodge", 4, 0.04)
		await _secs(0.5)
	await _fly_seats()
	# Out of the air.
	await _empty()
	them = await _three()
	for f in them:
		horde.hit(f, 9999.0, 0, (f.centre() - me.middle()).normalized(), 3.0, me.slot)
	await _film("fly_dead", 6, 0.16)
	await _secs(0.8)
	var b := horde.view.bodies[horde.view.bodies.size() - 1]
	Game.cam.locked = true
	Game.cam.film(b.pos + Vector3(1.6, 1.5, 2.0), b.pos, 50.0, 0.0)
	await _secs(0.1)
	await _shot("fly_dead")


## On the car, in every place there is.
func _fly_seats() -> void:
	var them: Array[Foe] = []
	for k in 2:
		await _empty()
		them = await _three()
		var seat: Array = [[0, 1, 2], [3, 4]][k]
		horde.calm = false
		for i in seat.size():
			them[i].state = Foe.S.HELD
			them[i].t = 0.0
			them[i].rides = me.slot
			them[i].seat = seat[i]
			horde.tell_ride(them[i], me.slot, seat[i])
		if k == 1:
			horde.hit(them[2], 9999.0, 0, Vector3.UP, 0.0, me.slot)
		await _secs(0.8)
		await _shot("fly_on")
		for p: Vector3 in [Vector3(2.6, 1.9, 3.4), Vector3(-3.0, 1.4, -2.6), Vector3(0.6, 2.6, -3.2)]:
			_from(p, Vector3(0.0, 0.6, 0.0))
			await _secs(0.1)
			await _shot("fly_on")
		for i in 3:
			var f := them[i % seat.size()]
			var b := Basis(Vector3.UP, f.hang.basis.get_euler().y)
			Game.cam.film(f.show + b * Vector3([2.0, -2.2, 2.6][i], 1.2, [-1.5, -1.0, 0.8][i]), f.show + Vector3.UP * 0.35, 50.0, 0.0)
			await _secs(0.45)
			await _shot("fly_sits")
		Game.cam.locked = false
		Game.cam.follow(me)


# --- The rat ----------------------------------------------------------------------------------------------------------------------

func _a_rat() -> Foe:
	horde.calm = true
	var f := _put("rat", 0.0, 0.0)
	await _secs(Rats.UP_SECS + Rats.OUT_SECS + 0.3)
	_stands_there(f)
	await _secs(0.4)
	_stands_there(f)
	return f


func _stands_there(f: Foe, yaw := 0.0) -> void:
	var m: Rats.Mind = horde.folk.rats._minds[f.id]
	f.pos = at
	f.yaw = yaw
	f.vel = Vector3.ZERO
	f.state = Foe.S.MOVE
	m.lost = true
	m.lost_at = Net.now()


func _rat() -> void:
	# Up through the floor.
	horde.calm = true
	_park(at + Vector3(4.0, 0, 17.0))
	_put("rat", 0.0, 0.0)
	await _secs(0.7)
	await _film("rat_up", 14, 0.11)
	await _empty()
	Game.cam.locked = true
	_put("rat", 0.0, 0.0)
	_park(at + Vector3(0, 0, 24.0))
	Game.cam.film(at + Vector3(11.0, 3.0, 3.0), at + Vector3(0.0, 1.2, 1.0), 60.0, 0.0)
	await _secs(1.3)
	await _film("rat_side", 9, 0.12)
	await _secs(2.0)
	Game.cam.film(at + Vector3(5.5, 3.6, 5.0), at, 50.0, 0.0)
	await _shot("rat_hole")
	# What it looks like, from both sides.
	await _empty()
	Game.cam.locked = true
	_park(at + Vector3(0, 0, 40.0))
	var f := await _a_rat()
	for p: Vector3 in [Vector3(-7.0, 2.4, -7.5), Vector3(7.0, 2.4, -7.5), Vector3(-2.6, 2.2, -8.2), Vector3(0.5, 5.0, 16.0)]:
		_stands_there(f)
		Game.cam.film(at + p, at + Vector3(0, 1.6, -1.0 if p.z < 0.0 else 3.0), 50.0, 0.0)
		await _secs(0.15)
		await _shot("rat_look")
	# It comes, and it runs.
	await _empty()
	_park(at + Vector3(0, 0, -30.0))
	f = await _a_rat()
	_park(at + Vector3(0, 0, -44.0), PI)
	horde.calm = false
	await _film("rat_come", 22, 0.17)


## The floor from close by: it rises, it breaks, somebody drives over what is left. Then the rat goes back down.
func _rat_hole() -> void:
	horde.calm = true
	Game.cam.locked = true
	_park(at + Vector3(0, 0, 40.0))
	Game.cam.film(at + Vector3(7.0, 3.4, 6.0), at + Vector3(0.0, 0.4, 0.0), 50.0, 0.0)
	var f := _put("rat", 0.0, 0.0)
	await _secs(0.2)
	await _film("rat_floor", 5, 0.22)
	await _film("rat_floor", 9, 0.15)
	await _secs(1.2)
	f.pos = at + Vector3(0, 0, -60.0)
	await _secs(0.8)
	await _shot("rat_floor")
	Game.cam.film(at + Vector3(0.5, 7.5, 5.0), at, 50.0, 0.0)
	await _secs(0.1)
	await _shot("rat_floor")
	Game.cam.film(at + Vector3(-3.0, 1.3, 9.0), at + Vector3(0.0, 0.6, 0.0), 50.0, 0.0)
	await _secs(0.1)
	await _shot("rat_floor")
	_park(at + Vector3(0.6, 0, 9.0), 0.0, 12.0)
	Game.cam.film(at + Vector3(7.0, 3.4, 6.0), at + Vector3(0.0, 0.4, 0.0), 50.0, 0.0)
	await _film("rat_floor", 4, 0.22)
	await _empty()
	Game.cam.locked = true
	_park(at + Vector3(0, 0, 40.0))
	f = await _a_rat()
	Game.cam.film(at + Vector3(9.0, 3.4, 5.0), at + Vector3(0.0, 0.8, -2.0), 58.0, 0.0)
	f.state = Foe.S.FLAT
	f.t = 0.0
	await _film("rat_dives", 9, 0.12)
	await _secs(1.0)
	await _shot("rat_dives")


func _rat_bite() -> void:
	var s := horde.folk.rats
	_park(at + Vector3(0, 0, -40.0))
	var f := await _a_rat()
	_park(at + Vector3(0.6, 0, -7.0), PI * 0.5 + 0.4)
	Game.cam.locked = true
	Game.cam.film(at + Vector3(8.5, 2.2, -8.0), at + Vector3(0.0, 1.6, -3.5), 58.0, 0.0)
	_stands_there(f)
	f.target = me.slot
	s._bite(f, s._minds[f.id], Net.now())
	await _film("rat_bite", 10, 0.1)


## From the side, and then from where the player sits: once without and once with a jump.
func _rat_swing() -> void:
	var s := horde.folk.rats
	for k in 3:
		await _empty()
		_park(at + Vector3(0, 0, -40.0))
		var f := await _a_rat()
		_stands_there(f)
		_park(at + Vector3(6.6, 0, 1.0), PI * 0.5 + 0.3)
		Game.cam.locked = k == 0
		if k == 0:
			Game.cam.film(at + Vector3(9.0, 7.0, -13.0), at + Vector3(0.0, 0.6, 1.0), 58.0, 0.0)
		await _secs(0.3)
		_stands_there(f)
		var hits := Net.now() + Rats.SWING_IN
		s._swing(f, s._minds[f.id], Net.now())
		await _secs(0.3)
		for i in 14:
			if k == 2 and Net.now() > hits - 0.5:
				me.control.jump = true
				me.control.jump_pressed = true
			await _film("rat_swing%d" % k, 1, 0.075)
		me.control.clear()


func _rat_end() -> void:
	var s := horde.folk.rats
	_park(at + Vector3(0, 0, 40.0))
	var f := await _a_rat()
	# Into a wall, and what a third of its life costs it.
	_park(at + Vector3(4.0, 0, 16.0))
	horde.hit(f, f.max_hp * 0.4, 0, Vector3.FORWARD, 1.0, me.slot)
	await _film("rat_hurt", 5, 0.12)
	await _secs(1.4)
	_stands_there(f)
	horde.hit(f, 99999.0, 0, Vector3(0.3, 0, -1).normalized(), 9.0, me.slot)
	await _film("rat_dead", 9, 0.17)
	await _secs(1.0)
	Game.cam.locked = true
	Game.cam.film(at + Vector3(-8.0, 4.0, -5.0), at + Vector3(0, 0.8, 0.5), 58.0, 0.0)
	await _secs(0.1)
	await _shot("rat_dead")


# --- Chatterteeth -----------------------------------------------------------------------------------------------------------------

func _teeth() -> void:
	horde.calm = true
	_park(at + Vector3(0, 0, 9.0))
	var f := _put("teeth", 0.0, -2.0)
	Game.cam.locked = true
	Game.cam.film(at + Vector3(2.5, 2.6, 7.5), at + Vector3(0, 1.4, -2.0), 55.0, 0.0)
	await _film("teeth_fall", 6, 0.12)
	# It winds itself up.
	horde.calm = false
	Game.cam.film(f.show + Vector3(2.6, 1.5, -3.2).rotated(Vector3.UP, f.show_yaw), f.show + Vector3(0, 0.6, 0), 50.0, 0.0)
	await _film("teeth_wind", 5, 0.3)
	# Like mad.
	await _empty()
	_park(at + Vector3(0, 0, 16.0))
	for x: float in [-7.0, 1.0, 8.0]:
		f = _put("teeth", x, -12.0)
	await _secs(2.4)
	horde.calm = false
	await _film("teeth_come", 12, 0.16)
	# On the bumper.
	var t0 := Net.now()
	while me.riders.is_empty() and Net.now() < t0 + 8.0:
		await _secs(0.02)
	await _film("teeth_bite", 3, 0.12)
	for p: Vector3 in [Vector3(2.2, 1.6, 4.2), Vector3(-3.4, 1.2, 2.0)]:
		_from(p, Vector3(0.0, 0.5, 0.6))
		await _shot("teeth_near")
		await _secs(0.17)
	Game.cam.locked = false
	Game.cam.follow(me)
	# In pieces.
	await _empty()
	horde.calm = true
	f = _put("teeth", 0.0, 1.0)
	_park(at + Vector3(0, 0, 10.0))
	await _secs(1.6)
	horde.hit(f, 9999.0, Foe.RAM, Vector3(0.2, 0.2, -1.0).normalized(), 18.0, me.slot)
	await _film("teeth_burst", 7, 0.13)


# --- Everybody else, whom the same changes have touched ------------------------------------------------------------------------------

func _others() -> void:
	horde.calm = true
	var ids: Array[String] = ["shambler", "sprinter", "coyote", "bloater", "skitterer", "infected", "grey", "tall_one"]
	var them: Array[Foe] = []
	_park(at + Vector3(0, 0, 18.0))
	for i in ids.size():
		for k in 2:
			var f := _put(ids[i], (i - 3.5) * 2.6, -8.0 - k * 2.5)
			_up(f)
			them.append(f)
	Game.cam.locked = true
	Game.cam.film(at + Vector3(0, 3.0, 13.0), at + Vector3(0, 0.8, 0), 60.0, 0.0)
	await _film("others_walk", 4, 0.3)
	# Three of a kind each: thrown, knocked over, and shot while it ran.
	for id: String in ["shambler", "sprinter", "coyote", "skitterer", "infected", "grey"]:
		await _empty()
		Game.cam.locked = true
		horde.calm = true
		them.clear()
		_park(at + Vector3(0, 0, 30.0))
		for i in 3:
			var f := _put(id, (i - 1) * 3.4, -1.0)
			_up(f)
			f.stun = 99.0
			them.append(f)
		Game.cam.film(at + Vector3(0, 3.0, 7.5), at + Vector3(0, 0.5, -3.0), 60.0, 0.0)
		await _secs(0.3)
		horde._kill(them[0], -1, Foe.RAM, Vector3(0.1, 0.25, -1.0).normalized(), 12.0)
		horde._kill(them[1], -1, 0, Vector3(0.0, 0.0, -1.0), 3.0)
		them[2].vel = Vector3(0, 0, 8.0)
		horde._kill(them[2], -1, 0, Vector3(0.0, 0.0, -1.0), 1.0)
		await _film("others_" + id, 3, 0.3)
		await _secs(1.6)
		await _shot("others_" + id)
