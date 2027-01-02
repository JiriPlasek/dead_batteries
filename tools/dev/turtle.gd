extends Node
## How long does a car lie on its roof, and what does the player's pressing do about it? On a flat plate, standing and sliding.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 200 tools/dev/turtle.gd [--cars=repo,fat_tony] [--items=eat_me:3] [--log]
## Measured with the released 0.4.3 (repo): see docs/DESIGN.md, "On its roof".
## GUARDS car/car.gd car/car_tuning.gd :: -t 200

const HOWS: Array[String] = ["nothing", "steer", "drift + steer", "jump"]
## What is asked of each, in seconds until it stands on its wheels: lying there, and arriving at 20 m/s.
const MOST: Dictionary[String, float] = {"nothing": 1.9, "steer": 1.1, "drift + steer": 0.7, "jump": 1.0}

var car: Car
var bad := 0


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
	for id: String in App.opt("cars", "repo,fat_tony,low_life").split(","):
		car = Car.new()
		world.add_child(car)
		var b := Build.start(id)
		for k: String in App.opt("items", "").split(",", false):
			b.items[k.get_slice(":", 0)] = int(k.get_slice(":", 1))
		b.recompute()
		car.setup(0, b, true)
		for lies: String in ["on its roof", "on its side"]:
			for fast: float in [0.0, 20.0]:
				for how in HOWS:
					for side: float in [1.0, -1.0] if how.contains("steer") else [1.0]:
						await _try(id, lies, fast, how, side)
		await _turn_in_air(id)
		car.queue_free()
		await get_tree().physics_frame
	print("TURTLE ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _try(id: String, lies: String, fast: float, how: String, side: float) -> void:
	var c := car.control
	c.clear()
	var tip := PI if lies == "on its roof" else PI * 0.5 * side
	car.place(Transform3D(Basis(Vector3.BACK, tip), Vector3(0.0, 1.0 if lies == "on its roof" else 0.8, 0.0)), Vector3(0.0, -2.0, -fast))
	for i in 24:
		await get_tree().physics_frame             # It has come down, and lies there.
	var from := car.global_basis.y.y
	var t := 0.0
	var high := 0.0
	var spun := 0.0
	while t < 6.0:
		if how.contains("steer"):
			c.steer = side
			c.slide = how.begins_with("drift")
			c.yaw = 0.0 if c.slide else c.steer
			c.roll = c.steer if c.slide else 0.0
		c.jump_pressed = how == "jump" and t == 0.0
		await get_tree().physics_frame
		t += 1.0 / 120.0
		high = maxf(high, car.global_position.y)
		spun += absf(car.angular_velocity.dot(car.global_basis.y)) / 120.0
		if App.has("log") and roundi(t * 120.0) % 12 == 0:
			print("      %.2f up %.2f at %.2f m, rolls %.1f, turns %.1f, v %.1f, wheels %d" % [t, car.global_basis.y.y, car.global_position.y, car.angular_velocity.dot(car.global_basis.z),
				car.angular_velocity.dot(car.global_basis.y), car.linear_velocity.length(), car.wheels_down])
		if car.global_basis.y.y > 0.8 and car.wheels_down >= 3:
			break
	var good := t <= (MOST[how] + (0.25 if fast > 0.0 else 0.0)) * sqrt(car.big)
	if not good:
		bad += 1
	print("  %s %-9s %s (%.2f), %2.0f m/s, %-14s %s: %s, up to %.1f m, %.0f degrees about itself" % ["ok  " if good else "BAD ", id, lies, from, fast, how,
		("left" if side < 0.0 else "right") if how.contains("steer") else "", "on its wheels after %.2f s" % t if t < 6.0 else "still there after 6 s", high, rad_to_deg(spun)])
	c.clear()


## Half a turn in the air, for comparison: drift and steer roll it, as they always have.
func _turn_in_air(id: String) -> void:
	var c := car.control
	c.clear()
	car.place(Transform3D(Basis.IDENTITY, Vector3(0.0, 60.0, 0.0)))
	await get_tree().physics_frame
	var t := 0.0
	while t < 2.0 and car.global_basis.y.y > -0.95:
		c.steer = 1.0
		c.slide = true
		c.yaw = 0.0
		c.roll = 1.0
		await get_tree().physics_frame
		t += 1.0 / 120.0
	print("       %-9s half a roll in the air takes %.2f s" % [id, t])
	c.clear()
