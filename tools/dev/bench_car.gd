extends Node
## Measures how the car behaves on a flat plate. Run headless with --fixed-fps 120.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 200 tools/dev/bench_car.gd [--cars=repo,fat_tony] [--items=eat_me:3,manhole:1]

var car: Car
var log_: Array[String] = []


func _ready() -> void:
	var world := Node3D.new()
	add_child(world)
	var ground := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(4000, 2, 4000)
	cs.shape = box
	cs.position.y = -1
	ground.add_child(cs)
	world.add_child(ground)
	for id: String in App.opt("cars", "repo").split(","):
		car = Car.new()
		world.add_child(car)
		var b := Build.start(id)
		for k: String in App.opt("items", "").split(",", false):
			b.items[k.get_slice(":", 0)] = int(k.get_slice(":", 1))
		b.recompute()
		car.setup(0, b, true)
		await _bench(id)
		car.queue_free()
		await get_tree().physics_frame
	get_tree().quit()


func _reset(p := Vector3(0, 0.2, 0), v := Vector3.ZERO) -> void:
	car.control.clear()
	car.place(Transform3D(Basis.IDENTITY, p), v)
	car.battery = 100.0
	await _wait(0.6)


func _wait(s: float) -> void:
	for i in int(s * 120.0):
		await get_tree().physics_frame


func _bench(id: String) -> void:
	var c := car.control
	await _reset()
	var ymin := 9.0
	var ymax := -9.0
	for i in 60:
		await get_tree().physics_frame
		ymin = minf(ymin, car.global_position.y)
		ymax = maxf(ymax, car.global_position.y)
	print("[%s] rest y %.3f jitter %.5f wheels %d" % [id, car.global_position.y, ymax - ymin, car.wheels_down])

	c.throttle = 1.0
	var t := 0.0
	var marks := {10.0: 0.0, 20.0: 0.0, 28.0: 0.0}
	while t < 5.0:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		for m: float in marks:
			if marks[m] == 0.0 and car.speed >= m:
				marks[m] = t
	print("  throttle: 10 m/s %.2fs, 20 m/s %.2fs, 28 m/s %.2fs, top %.1f" % [marks[10.0], marks[20.0], marks[28.0], car.speed])
	var x0 := car.global_position
	c.throttle = -1.0
	t = 0.0
	while car.speed > 0.5 and t < 4.0:
		await get_tree().physics_frame
		t += 1.0 / 120.0
	print("  brake from top: %.2fs, %.1f m" % [t, x0.distance_to(car.global_position)])

	await _reset()
	c.boost = true
	t = 0.0
	var b50 := 0.0
	while t < 3.2:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		if b50 == 0.0 and car.speed > 50.0:
			b50 = t
	print("  nitro: 50 m/s %.2fs, top %.1f, battery left %.0f" % [b50, car.speed, car.battery])

	for sp: float in [10.0, 20.0, 30.0]:
		for slide: bool in [false, true]:
			await _reset(Vector3(0, 0.2, 0), Vector3(0, 0, -sp))
			c.throttle = 0.6
			c.steer = 1.0
			c.slide = slide
			await _wait(0.5)
			var a := car.global_basis.get_euler().y
			var s0 := car.linear_velocity.length()
			await _wait(0.25)
			var w := absf(wrapf(car.global_basis.get_euler().y - a, -PI, PI)) / 0.25
			print("  turn at %.0f %s: speed %.1f, %.0f deg/s, radius %.1f m, sideways %.1f" % [sp, "slide" if slide else "grip", s0, rad_to_deg(w), s0 / maxf(w, 0.01), car.sideways])

	for hold: float in [0.02, 0.3]:
		await _reset()
		c.jump = true
		c.jump_pressed = true
		var top := 0.0
		t = 0.0
		while t < 2.5:
			await get_tree().physics_frame
			t += 1.0 / 120.0
			if t > hold:
				c.jump = false
			top = maxf(top, car.global_position.y)
			if t > 0.3 and car.grounded:
				break
		print("  jump (hold %.2f): %.2f m high, %.2f s in the air" % [hold, top, t])
	await _reset()
	c.jump = true
	c.jump_pressed = true
	await _wait(0.25)
	c.jump = false
	await _wait(0.1)
	c.jump_pressed = true
	var hi := 0.0
	t = 0.35
	while t < 4.0:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		hi = maxf(hi, car.global_position.y)
		if t > 0.6 and car.grounded:
			break
	print("  double jump: %.2f m, %.2f s" % [hi, t])

	await _reset(Vector3(0, 0.2, 0), Vector3(0, 0, -20))
	c.throttle = 1.0
	c.jump = true
	c.jump_pressed = true
	await _wait(0.12)
	c.jump = false
	c.pitch = -1.0
	c.jump_pressed = true
	await get_tree().physics_frame
	await get_tree().physics_frame
	c.pitch = 0.0
	var sp0 := car.speed_total()
	t = 0.0
	var lowest_up := 1.0
	while t < 2.0:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		lowest_up = minf(lowest_up, car.global_basis.y.y)
		if t > 0.4 and car.grounded:
			break
	print("  front flip: speed %.1f, lands after %.2fs upright %.2f (turned over: %s), speed after %.1f" % [sp0, t, car.global_basis.y.y, lowest_up < -0.8, car.speed])

	await _reset()
	c.jump = true
	c.jump_pressed = true
	await _wait(0.2)
	c.jump = false
	await _wait(0.1)
	c.jump_pressed = true
	await _wait(0.35)
	c.use_pressed = true
	await get_tree().physics_frame
	await get_tree().physics_frame
	c.use_pressed = false
	var got := [0.0]
	car.slammed.connect(func(p: float) -> void: got[0] = p, CONNECT_ONE_SHOT)
	await _wait(1.0)
	print("  slam power %.2f, settled y %.3f up %.2f" % [got[0], car.global_position.y, car.global_basis.y.y])

	car.control.clear()
	car.place(Transform3D(Basis(Vector3.FORWARD, PI), Vector3(0, 1.6, 0)))
	await _wait(3.0)
	print("  dropped on its roof: up after 3 s = %.2f" % car.global_basis.y.y)

	# Fly: hold the nose up on nitro
	await _reset(Vector3(0, 0.2, 0), Vector3(0, 0, -25))
	c.jump = true
	c.jump_pressed = true
	c.boost = true
	c.pitch = 0.75
	await _wait(0.32)
	c.pitch = 0.0
	hi = 0.0
	for i in 240:
		await get_tree().physics_frame
		hi = maxf(hi, car.global_position.y)
	print("  2.3 s of flying on nitro: %.1f m high, speed %.1f, battery %.0f" % [hi, car.speed_total(), car.battery])
