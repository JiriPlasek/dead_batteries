extends Node
## Is there a place where nobody comes? Puts the car on the ramp at the edge of the table, in its corners and just in front of
## them, and lets eight of them loose thirty metres away. They have to get to it, all of them, and do it some harm.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 560 tools/dev/corner.gd [--act=0] [--only=walk,ledge,fly,lie,boss] [--spot=-212,40] [--log]
## GUARDS enemies/flow.gd enemies/foe.gd enemies/horde.gd enemies/rim.gd maps/game_map.gd maps/map_data.gd maps/area maps/desert :: -t 560
var bad := 0
var me: Car
var hurt := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(5)
	Net.by_steps = true
	Net.host(false)
	Game.run.start(int(App.opt("act", "0")))
	await _secs(0.5)
	me = Game.my_car()
	Game.driver.car = null
	me.control.clear()
	Game.cars.hurt_by.connect(func(_s: int, dmg: float, _from: Vector3) -> void: hurt += dmg)
	Game.run._go(Run.P.WAVE, 1, 900.0)
	await _secs(0.3)
	Game.run.set_physics_process(false)                # Only those who are asked come.
	var parts: Dictionary[String, Callable] = {"walk": _walk, "ledge": _ledge, "fly": _fly, "lie": _lie, "boss": _boss}
	for part in parts:
		if not App.has("only") or part in App.opt("only", "").split(","):
			await parts[part].call()
	print("CORNER ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


## The ground as the wheels find it.
func _under(x: float, z: float) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(Vector3(x, 60.0, z), Vector3(x, -30.0, z), 1)
	var hit := me.get_world_3d().direct_space_state.intersect_ray(ray)
	return hit["position"] if not hit.is_empty() else Vector3(x, 0.0, z)


## Along the edge, so that it stays where it is put.
func _park(x: float, z: float) -> Vector3:
	var at := _under(x, z)
	var yaw := 0.0 if absf(x) > absf(z) + 20.0 else PI * 0.5
	if absf(absf(x) - absf(z)) <= 20.0:
		yaw = PI * 0.25 * signf(-x * z)
	var out := Vector3(signf(x) if absf(x) > 190.0 else 0.0, 0.0, signf(z) if absf(z) > 190.0 else 0.0).normalized()
	var up := (_under(x + out.x, z + out.z) - _under(x - out.x, z - out.z)).cross(out.cross(Vector3.UP)).normalized()
	if up.y < 0.0:
		up = -up
	var nose := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var right := nose.cross(up).normalized()
	me.place(Transform3D(Basis(right, up, -(up.cross(right))).orthonormalized(), at + up * 0.35))
	return at


const EDGE: Array[Vector2] = [Vector2(206.0, 60.0), Vector2(210.0, 60.0), Vector2(213.0, -90.0), Vector2(-212.0, 40.0), Vector2(20.0, 212.0), Vector2(-60.0, -213.0),
	Vector2(203.0, 203.0), Vector2(-203.0, 203.0), Vector2(203.0, -203.0), Vector2(-203.0, -203.0), Vector2(196.0, 200.0), Vector2(-207.0, 192.0)]


func _walk() -> void:
	print("-- on foot")
	for at in EDGE:
		if App.has("spot") and not at.is_equal_approx(Vector2(App.opt("spot").get_slice(",", 0).to_float(), App.opt("spot").get_slice(",", 1).to_float())):
			continue
		Game.horde.wipe()
		await _secs(0.3)
		var p := _park(at.x, at.y)
		await _secs(1.2)
		var n := 0
		for i in 60:
			if n == 8:
				break
			var q := Game.horde.spot_near(me.global_position, 26.0, 36.0)
			if q != Vector3.INF:
				Game.horde.spawn("shambler" if i % 2 else "sprinter", q)
				n += 1
		hurt = 0.0
		var near: Dictionary[int, bool] = {}
		# Nobody is put down in front of the car any more, and some have a whole rock to go round. Who is not there by then is stuck.
		for i in 24 * 30:
			if near.size() == n and i > 24 * 8:
				break
			me.hp = me.max_hp()
			me.safe = 0.0
			me.battery = 0.0
			for f in Game.horde.list:
				if f.pos.distance_to(me.global_position) < 3.6:
					near[f.id] = true
			if App.has("log") and i % 48 == 0:
				print("      %4.1f s: %s" % [i / 24.0, Game.horde.list.map(func(f: Foe) -> String: return "%s %.0f/%.1f/%.0f s%d" % [f.def.id.left(3), f.pos.x, f.pos.y, f.pos.z, f.state])])
			await _ticks(5)
		var far := 0.0
		for f in Game.horde.list:
			far = maxf(far, f.pos.distance_to(me.global_position))
			if App.has("log"):
				print("      %s at %s, %.1f m off, state %d" % [f.def.id, f.pos.snappedf(0.1), f.pos.distance_to(me.global_position), f.state])
		_ok(near.size() >= n - 1 and hurt > 10.0, "car at %s (%.1f m up): %d of %d came, %.0f health; the furthest is %.1f m off" % [p.snappedf(0.1), me.global_position.y, near.size(), n, hurt, far])


## On top of the edge. They climb over it from outside, and when the car is gone they come down again on their own.
func _ledge() -> void:
	print("-- on top of the edge")
	for at: Vector2 in [Vector2(229.0, 40.0), Vector2(-60.0, -229.0), Vector2(213.0, 213.0), Vector2(-214.0, -212.0)]:
		Game.horde.wipe()
		await _secs(0.3)
		var up := _under(at.x, at.y)
		me.place(Transform3D(Basis(Vector3.UP, 0.0 if absf(at.x) > absf(at.y) + 20.0 else PI * 0.5), up + Vector3.UP * 0.4))
		await _secs(1.0)
		for i in 12:
			var q := Game.horde.spot_near(MapData.held(me.global_position, 185.0), 4.0, 22.0)
			if q != Vector3.INF:
				Game.horde.spawn("shambler" if i % 2 else "sprinter", q)
		hurt = 0.0
		var climbed: Dictionary[int, bool] = {}
		for i in 24 * 14:
			me.hp = me.max_hp()
			me.safe = 0.0
			me.battery = 0.0
			for f in Game.horde.list:
				if Game.arena.map.data.on_ledge(f.pos) and f.pos.distance_to(me.global_position) < 6.0:
					climbed[f.id] = true
			if i % 48 == 0 and App.has("log"):
				print("      %4.1f s: %s" % [i / 24.0, Game.horde.list.map(func(f: Foe) -> String: return "%.0f/%.0f/%.0f %d" % [f.pos.x, f.pos.y, f.pos.z, f.state])])
			await _ticks(5)
		_ok(up.y > 22.0 and me.global_position.y > 22.0 and climbed.size() >= 5 and hurt > 10.0, "car at %s: %d of 12 came over the edge, %.0f health" % [up.snappedf(0.1), climbed.size(), hurt])
		me.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(signf(at.x) * 150.0, signf(at.y) * 20.0) + Vector3.UP))
		var left := 99
		var t := 0.0
		while t < 9.0 and left > 0:
			me.hp = me.max_hp()
			await _secs(0.5)
			t += 0.5
			left = Game.horde.list.filter(func(f: Foe) -> bool: return f.alive and Game.arena.map.data.on_ledge(f.pos)).size()
		_ok(left == 0, "car gone: %d still up there after %.1f s, %d alive" % [left, t, Game.horde.list.size()])


## Those in the air, and those who shoot, may keep their distance, but they have to be able to hurt it.
func _fly() -> void:
	print("-- in the air, or from afar")
	var who: Array[String] = ["abductor", "spitter"]
	if Game.arena.map.data.id == "desert":
		who = ["buzzard", "gunhand", "dynamite_dan", "rustler", "bait"]
	for id in who:
		for at: Vector2 in [Vector2(213.0, 60.0), Vector2(203.0, -203.0), Vector2(-229.0, 20.0)]:
			if absf(at.x) > 220.0 and not (Content.enemies[id] as Content.EnemyDef).flies:
				continue
			Game.horde.wipe()
			await _secs(0.3)
			_park(at.x, at.y)
			await _secs(1.0)
			var n := 0
			while n < 3:
				var q := Game.horde.spot_near(MapData.held(me.global_position, 200.0), 30.0, 45.0)
				if q == Vector3.INF:
					await _ticks(2)
					continue
				Game.horde.spawn(id, q)
				n += 1
			hurt = 0.0
			for i in 24 * 14:
				me.hp = me.max_hp()
				me.safe = 0.0
				await _ticks(5)
			_ok(hurt > 5.0, "%s at %s: %.0f health in 14 s" % [id, at, hurt])


## What falls down there lies on the ramp, not under it.
func _lie() -> void:
	print("-- what lies there")
	for at in EDGE:
		var low := _under(at.x, at.y)
		_ok(absf(Game.ground(low) - low.y) < 0.35, "the ground at %s is at %.2f and the books say %.2f" % [at, low.y, Game.ground(low)])


## Whoever parks in a corner has the boss to reckon with as well, even if he himself does not come all the way.
func _boss() -> void:
	print("-- the boss")
	Game.horde.wipe()
	Game.run.set_physics_process(true)
	Game.run._go(Run.P.BOSS, Game.run.act * Run.WAVES + 3, 9999.0)
	for i in 120:
		if Game.boss and Game.boss.awake:
			break
		await _secs(0.25)
	if Game.boss == null:
		_ok(false, "there is no boss")
		return
	Game.run.set_physics_process(false)
	for at: Vector2 in [Vector2(213.0, 60.0), Vector2(203.0, -203.0), Vector2(-229.0, 20.0)]:
		if absf(at.x) > 220.0:
			me.place(Transform3D(Basis.IDENTITY, _under(at.x, at.y) + Vector3.UP * 0.4))
		else:
			_park(at.x, at.y)
		await _secs(0.5)
		hurt = 0.0
		var close := 999.0
		for i in 24 * 30:
			Game.horde.wipe()
			me.hp = me.max_hp()
			me.safe = 0.0
			me.battery = 0.0
			Game.boss.hp = maxf(Game.boss.hp, Game.boss.max_hp * 0.9) if "hp" in Game.boss else 0.0
			close = minf(close, Game.boss.hub.distance_to(me.global_position))
			await _ticks(5)
		_ok(hurt > 40.0, "%s with the car at %s: %.0f health in 30 s, never closer than %.0f m" % [Game.boss.get_script().get_global_name(), at, hurt, close])


func _ok(good: bool, what: String) -> void:
	print("  ok   " if good else "  BAD  ", what)
	if not good:
		bad += 1


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _secs(t: float) -> void:
	await _ticks(roundi(t * 120.0))
