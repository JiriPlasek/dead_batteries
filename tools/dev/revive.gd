extends Node
## A dead friend and the circle around them: pictures from the helper's seat and from the dead one's, and whether what is
## drawn is what counts.  --size is run.sh's -r
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(4)
	Net.host(false)
	Net.add_bot()
	Net.players[1].name = "Petra"
	Game.run.start(0)
	await _secs(1.0)
	Game.run._go(Run.P.WAVE, 0, 600.0)
	Game.horde.calm = true
	Game.run.director = Quiet.new()
	for b in Game.run.bots:
		b.queue_free()
	Game.run.bots.clear()
	await _secs(0.3)
	Game.horde.clear()
	var me := Game.my_car()
	var her := Game.cars.get_car(1)
	Game.driver.car = null
	var d := Game.arena.map.data
	var n := 0
	for spot: Vector2 in [Vector2(-60, 4), Vector2(118, 60), Vector2(-150, 70)]:
		me.control.clear()
		if not her.alive:
			Game.cars.revive(1, 1.0)
			await _secs(0.3)
		her.place(Transform3D(Basis(Vector3.UP, 0.7), d.on_ground(spot.x, spot.y) + Vector3.UP * 1.0))
		_park(me, spot + Vector2(0, 26))
		await _secs(0.3)
		_look(her.global_position)
		await _secs(0.5)
		her.safe = 0.0
		for i in 2:                               # One blow never takes all of it.
			Game.cars.hurt(1, 9999.0, her.global_position + Vector3.UP, "buzzard")
		await _secs(2.8)
		await App.shot(OUT + "revive_%d_far.jpg" % n)
		# How close is close enough?
		var from := her.global_position
		for far: float in [13.0, 11.6, 10.4, 8.0]:
			_park(me, Vector2(from.x, from.z) + Vector2(0, far))
			await _secs(0.35)
			print("spot %d, %.1f m: helped %d, revive %.2f, height %.1f" % [n, far, her.helped, her.revive, me.global_position.y - from.y])
		_look(her.global_position)
		await _secs(0.9)
		await App.shot(OUT + "revive_%d_in.jpg" % n)
		print("   revive %.2f" % her.revive)
		n += 1
	# From the one who lies there.
	if not her.alive:
		Game.cars.revive(1, 1.0)
	await _secs(0.3)
	_park(her, Vector2(me.global_position.x, me.global_position.z) + Vector2(18, -10))
	me.safe = 0.0
	for i in 2:
		Game.cars.hurt(0, 9999.0, me.global_position + Vector3.UP, "buzzard")
	await _secs(2.6)
	await App.shot(OUT + "revive_dead.jpg")
	her.control.clear()
	_park(her, _level(me.global_position, 6.0))
	await _secs(1.6)
	await App.shot(OUT + "revive_dead_helped.jpg")
	print("helped %d, revive %.2f, apart %.1f, her %s alive %s, me %s, down for %.1f" % [me.helped, me.revive, me.global_position.distance_to(her.global_position), her.global_position, her.alive, me.global_position, me.down_t])
	await _secs(2.6)
	print("helped %d, revive %.2f, apart %.1f, her %s alive %s, me %s, down for %.1f, phase %d" % [me.helped, me.revive, me.global_position.distance_to(her.global_position), her.global_position, her.alive, me.global_position, me.down_t, Game.run.phase])
	print("me alive again: ", me.alive, ", rings left: ", Game.cars._rings.size())
	# Full tank, full health: nothing sticks.
	me.hp = me.max_hp()
	me.battery = me.build.battery
	for k: int in [Loot.Kind.HEAL, Loot.Kind.AA, Loot.Kind.D]:
		var q := Vector2(me.global_position.x, me.global_position.z) + Vector2(0, -9)
		Game.loot.drop(k as Loot.Kind, d.on_ground(q.x, q.y) + Vector3.UP * 0.7)
		await _secs(1.4)
		var id: int = Game.loot._next - 1
		var lay: Vector3 = Game.loot.drops[id].pos
		var seen := false
		me.linear_velocity = Vector3.ZERO
		for i in 220:
			me.battery = me.build.battery if k != Loot.Kind.HEAL else me.battery
			var to := lay - me.global_position
			var f := -me.global_basis.z
			me.control.throttle = 1.0 if i < 130 else 0.0
			me.control.steer = clampf(-angle_difference(atan2(-f.x, -f.z), atan2(-to.x, -to.z)) * 2.0, -1, 1) if i < 40 else 0.0
			await get_tree().physics_frame
			if not seen and me.global_position.distance_to(lay) < 2.6:
				seen = true
				await App.shot(OUT + "full_%d.jpg" % k)
		var left := Game.loot.drops.has(id)
		print("full car over kind %d: still there %s, moved %.2f m, car is %.1f m away, came within reach %s" % [k, left, lay.distance_to(Game.loot.drops[id].pos) if left else -1.0, me.global_position.distance_to(lay), seen])
		if k == Loot.Kind.HEAL and left:
			me.hp = me.max_hp() * 0.5
			_park(me, Vector2(lay.x, lay.z) + Vector2(2.0, 0))
			await _secs(0.8)
			print("   hurt car next to it: taken %s, health %.0f%%" % [not Game.loot.drops.has(id), 100.0 * me.hp / me.max_hp()])
			me.hp = me.max_hp()
		_park(me, spot_free(d))
		await _secs(0.4)
	get_tree().quit()


## Somewhere this far away that is about as high.
func _level(p: Vector3, far: float) -> Vector2:
	var best := Vector2(p.x, p.z)
	var bd := 1e9
	for i in 16:
		var q := Vector2(p.x, p.z) + Vector2.from_angle(TAU * i / 16.0) * far
		var off := absf(Game.arena.map.data.height(q.x, q.y) - p.y)
		if off < bd:
			bd = off
			best = q
	return best


func _look(at: Vector3) -> void:
	var to := at - Game.my_car().global_position
	Game.cam.yaw = atan2(-to.x, -to.z)
	Game.cam.pitch = -0.14


func spot_free(_d: MapData) -> Vector2:
	return Vector2(-60, 4)


func _park(c: Car, p: Vector2) -> void:
	var d := Game.arena.map.data
	c.place(Transform3D(Basis.IDENTITY, d.on_ground(p.x, p.y) + Vector3.UP * 0.9))


## By the game's own clock: on a busy computer that one is slower than the one on the wall.
func _secs(s: float) -> void:
	for i in int(s * 120.0):
		await get_tree().physics_frame


class Quiet extends Director:
	func run(_dt: float, _share: float) -> void:
		pass
