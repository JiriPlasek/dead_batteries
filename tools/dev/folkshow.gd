extends Node
## Those who live on the floor, photographed from the player's camera while they do what they do.
##   bash tools/dev/run.sh -t 300 tools/dev/folkshow.gd [--who=roach,spider] [--hud] [--wave=8] [--every=0.25] [--n=12]
## The pictures are shots/dev/folk_<who>_<what>_<nn>.jpg. tools/dev/sheet.py puts several of them on one sheet.
const OUT := "C:/github/personal/dead_batteries/shots/dev/folk_"

var me: Car
var data: MapData
var horde: Horde
var at := Vector3.ZERO
var room := 0.0
var _k: Dictionary[String, int] = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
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
	await App.shot("%s%s_%02d.jpg" % [OUT, what, k])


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
