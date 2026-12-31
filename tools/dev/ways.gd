extends Node
## Do bots get where they want to go? Sends eight at a time to places all over the map and lists those that never arrive.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 600 tools/dev/ways.gd [--rounds=5] [--seed=1] [--from=x,z --to=x,z]
var cars: Array[Car] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = DisplayServer.get_name() == "headless"
	Net.host(false)
	for i in 7:
		Net.add_bot()
	Game.run.start(0)
	Game.horde.calm = true
	Game.run._go(Run.P.SHOP, 0, 100000.0)
	Game.driver.car = null
	var b := BotDriver.new()
	b.car = Game.my_car()
	Game.my_car().add_child(b)
	await _secs(1.0)
	Game.horde.clear()
	for c: Car in Game.cars.all.values():
		cars.append(c)
	var flow := Game.horde.flow
	var fixed := App.has("from")
	var bad := 0
	var all := 0
	var ratio := 0.0
	for r in (1 if fixed else int(App.opt("rounds", "5"))):
		var to: Array[Vector3] = []
		var from: Array[Vector3] = []
		var due: Array[float] = []
		var there: Array[float] = []
		for i in cars.size():
			var a := _spot(flow)
			var z := _spot(flow)
			while a.distance_to(z) < 60.0:
				z = _spot(flow)
			if fixed:
				a = _at(App.opt("from")) + Vector3(randf_range(-3, 3), 0, randf_range(-3, 3))
				z = _at(App.opt("to"))
			from.append(a)
			to.append(z)
			var long := 0.0
			var w := flow.way(a, z)
			for k in w.size() - 1:
				long += w[k].distance_to(w[k + 1])
			due.append(long)
			there.append(-1.0)
			cars[i].place(Transform3D(Basis(Vector3.UP, randf() * TAU), a + Vector3.UP), Vector3.ZERO)
			var d := _driver(cars[i])
			d.mood = 1e9
			d.foe = null
			d.goal = z
			d._way_t = 0.0
		var t := 0.0
		var trail: Array[PackedVector2Array] = []
		for i in cars.size():
			trail.append(PackedVector2Array())
		while t < 75.0 and there.has(-1.0):
			await _secs(0.25)
			t += 0.25
			for i in cars.size():
				var p := cars[i].global_position
				trail[i].append(Vector2(p.x, p.z))
				if there[i] < 0.0 and Vector2(p.x - to[i].x, p.z - to[i].z).length() < 9.0:
					there[i] = t
				cars[i].hp = cars[i].max_hp()
		for i in cars.size():
			all += 1
			var ok := there[i] >= 0.0
			if ok:
				ratio += due[i] / there[i]
				if fixed:
					print("  there after %.0f s, %.0f m" % [there[i], due[i]])
			else:
				bad += 1
				print("  NOT THERE %s: from %.0f,%.0f to %.0f,%.0f (%.0f m of way), ends at %.0f,%.1f,%.0f; last: %s" % [cars[i].build.car, from[i].x, from[i].z, to[i].x, to[i].z, due[i],
					cars[i].global_position.x, cars[i].global_position.y, cars[i].global_position.z,
					" ".join(Array(trail[i].slice(-40)).filter(func(_q: Vector2) -> bool: return randf() < 0.5).map(func(q: Vector2) -> String: return "%.0f,%.0f" % [q.x, q.y]))])
	print("WAYS %d of %d arrived, %.1f m/s on average" % [all - bad, all, ratio / maxf(1.0, all - bad)])
	get_tree().quit()


func _driver(c: Car) -> BotDriver:
	for x in c.get_children():
		if x is BotDriver:
			return x
	return null


func _at(s: String) -> Vector3:
	var n := s.split_floats(",")
	return Vector3(n[0], Game.horde.data.height(n[0], n[1]), n[1]) if n.size() == 2 else Vector3(n[0], n[1], n[2])


func _spot(flow: Flow) -> Vector3:
	while true:
		var i := randi() % (Flow.G * Flow.G)
		if flow.land[i] == 1:
			var c := Flow.centre(i)
			return Vector3(c.x, Game.horde.data.height(c.x, c.y), c.y)
	return Vector3.ZERO


func _secs(t: float) -> void:
	for i in int(t * Engine.physics_ticks_per_second):
		await get_tree().physics_frame
