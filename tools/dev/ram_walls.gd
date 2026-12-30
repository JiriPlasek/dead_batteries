extends Node
## Throws cars about inside the storm drain and at structures and counts how many end up inside a wall.  --rounds=20 --car=low_life
## Run headless with GODOT_ARGS="--headless --fixed-fps 120".

var rng := RandomNumberGenerator.new()


func _ready() -> void:
	rng.seed = int(App.opt("seed", "3"))
	Game.arena.open(0)
	var d := Game.arena.map.data
	var r := float(d.layout["tunnel"]["radius"])
	var total := d.tunnel_s[d.tunnel_s.size() - 1]
	var cars: Array[Car] = []
	var bots: Array[BotDriver] = []
	for i in 8:
		var c := Car.new()
		Game.arena.add_child(c)
		c.setup(i, Build.start(App.opt("car", Content.car_ids()[i % Content.car_ids().size()])), true)
		c.collision_mask = 1 | 4
		c.collision_layer = 0
		cars.append(c)
	var bad := 0
	var n := 0
	for round_ in int(App.opt("rounds", "20")):
		var from: Array[Vector3] = []
		var fast: Array[Vector3] = []
		for c in cars:
			var s := rng.randf_range(12.0, total - 12.0)
			var p := d.tunnel_pos(s) + Vector3(0, r, 0) + Vector3(rng.randf_range(-1, 1), rng.randf_range(-2, 2), rng.randf_range(-1, 1))
			var v := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized() * rng.randf_range(15.0, 70.0)
			var b := Basis.from_euler(Vector3(rng.randf_range(-3, 3), rng.randf_range(-3, 3), rng.randf_range(-3, 3)))
			c.control.clear()
			c.hp = 1e6
			c.place(Transform3D(b, p), v)
			from.append(p)
			fast.append(v)
		var out: Array[bool] = [false, false, false, false, false, false, false, false]
		for t in 360:
			await get_tree().physics_frame
			for i in 8:
				var c := cars[i]
				if t % 20 == 0:
					c.control.throttle = 1.0 if rng.randf() < 0.8 else -1.0
					c.control.steer = rng.randf_range(-1, 1)
					c.control.boost = rng.randf() < 0.6
					c.control.jump_pressed = rng.randf() < 0.4
					c.control.pitch = rng.randf_range(-1, 1)
					c.control.use = rng.randf() < 0.2
					c.battery = 100.0
				if out[i]:
					continue
				# Nearest point of the axis
				var p := c.global_position + c.global_basis.y * 0.5
				var best := 1e9
				var at := 0.0
				for k in range(0, int(total), 2):
					var q := d.tunnel_pos(k) + Vector3(0, r, 0)
					if q.distance_squared_to(p) < best:
						best = q.distance_squared_to(p)
						at = k
				if at > 6.0 and at < total - 6.0 and best > (r + 0.05) * (r + 0.05):
					var w: Array = d.layout["tunnel"]["window"]
					if Vector2(p.x - w[0], p.z - w[1]).length() < 7.0:
						out[i] = true          # Flew out through the window: fair.
						continue
					out[i] = true
					bad += 1
					print("round %d car %d (%s) out after %.2f s, %.2f m from the axis, thrown at %.0f m/s, now %s up %.2f" % [round_, i, c.build.car, t / 120.0, sqrt(best), fast[i].length(), c.linear_velocity, c.global_basis.y.y])
		n += 8
	print("RAM %d of %d went through a wall" % [bad, n])
	get_tree().quit()
