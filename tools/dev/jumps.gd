extends Node
## Drives every named jump of the map with a real car at several speeds and says where it comes down.
##   --act=1  --only=widow,train  --from=-6 --to=8 --step=2  --car=repo  --shots=1 (pictures along the way)  --how=roll|tap|hold|double
##   --run=1: in a real wave, to see whether the money comes  --trace=12: where the car is, every so many steps

var car: Car
var data: MapData


func _ready() -> void:
	Net.host(false)
	var a := Game.arena
	a.open(int(App.opt("act", "0")))
	data = a.map.data
	Game.driver.car = null
	Game.loot.clear()
	Game.loot.lay_out(data)
	if App.has("run"):
		Game.run.start(int(App.opt("act", "0")))
		while Game.run.phase != Run.P.WAVE:
			await get_tree().physics_frame
		Game.run.ends = Net.now() + 36000.0
	for j: Dictionary in data.layout["jumps"]:
		if App.has("only") and not App.opt("only").split(",").has(str(j["id"])):
			continue
		var good := PackedStringArray()
		var v0 := float(j["v"])
		var d := float(App.opt("from", "-6"))
		print("%s (%s), %s at %.0f m/s" % [j["title"], j["id"], App.opt("how", str(j["how"])), v0])
		while d <= float(App.opt("to", "8")) + 0.01:
			var purse := Game.run.money_of(0)
			if App.has("run"):
				Game.stunts.new_wave()
				Game.horde.calm = true
				Game.horde.wipe()
				Game.run.director.purse = -1e9
			var r: Dictionary = await _try(j, v0 + d)
			if App.has("run"):
				await _ticks(80)
				print("   paid %s, money %+d" % [Game.stunts.paid, Game.run.money_of(0) - purse])
			if r["ok"]:
				good.append("%.0f" % (v0 + d))
			print("   v %4.1f: %s left at %5.1f m/s, %.2f s in the air, top %.1f, came down at %s%s%s" % [v0 + d, "OK  " if r["ok"] else "miss", r["lip"], r["air"], r["top"],
				"(%.1f, %.1f, %.1f)" % [r["at"].x, r["at"].y, r["at"].z], "  through" if r["through"] else ("  passed %.1f m from it at (%.1f, %.1f, %.1f)" % [r["nearest"], r["nearest_at"].x, r["nearest_at"].y, r["nearest_at"].z] if float(r["nearest"]) < 1e8 else ""), ("  got " + ",".join(r["got"])) if not r["got"].is_empty() else ""])
			d += float(App.opt("step", "2"))
		print("   works at: ", " ".join(good) if not good.is_empty() else "NOTHING")
	get_tree().quit()


func _try(j: Dictionary, v: float) -> Dictionary:
	var run: Array = j["run"]
	var p0 := Vector2(run[0][0], run[0][1])
	var p1 := Vector2(run[1][0], run[1][1])
	var way := (p1 - p0).normalized()
	var at := Vector3(p0.x, _floor(p0, 60.0) + 0.6, p0.y)
	car = Game.arena.cars.spawn(0, Build.start(App.opt("car", "repo")), Transform3D(Basis(Vector3.UP, atan2(-way.x, -way.y)), at))
	Game.driver.car = null
	Game.arena.cam.follow(car)
	var c := car.control
	c.clear()
	await _ticks(20)
	var lip := Vector2(run[run.size() - 1][0], run[run.size() - 1][1])
	var out := (lip - Vector2(run[run.size() - 2][0], run[run.size() - 2][1])).normalized()
	var how := App.opt("how", str(j["how"]))
	var i := 1
	var t := 0.0
	var left := false
	var air := 0.0
	var top := -99.0
	var speed_at := 0.0
	var through := false
	var nearest := 1e9
	var nearest_at := Vector3.ZERO
	var pressed := -1.0
	var got := PackedStringArray()
	var had := {}
	for k in Game.loot.spots.size():
		had[k] = false
	var shot := 0.0
	var n := 0
	var prev := car.global_position
	while t < 16.0:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		var p := car.global_position
		var q := Vector2(p.x, p.z)
		if App.has("shots") and t > shot:
			shot += 0.33
			await App.shot("C:/github/personal/dead_batteries/shots/dev/jump_%s_%02d.jpg" % [j["id"], n])
			n += 1
		if j.has("through"):
			var w: Array = j["through"]
			through = through or (w.size() == 4 and Stunts.threaded(j, prev, p))
			var gap := p.distance_to(Vector3(w[0], w[1], w[2]))
			if gap < nearest:
				nearest = gap
				nearest_at = p
		for k in Game.loot.spots.size():
			if not had[k] and Horde.car_gap(car, Game.loot.spots[k]) < 1.7:
				had[k] = true
				got.append(["coin", "AA", "D", "HEAL", "CRATE"][Game.loot.spot_kind[k]])
		prev = p
		var passed := (q - lip).dot(out)
		if App.has("trace") and Engine.get_physics_frames() % int(App.opt("trace", "12")) == 0 and passed_lip(q, lip, out) > -float(App.opt("before", "30")):
			print("      %.2f s (%.1f, %.1f, %.1f) %.1f m/s, %.1f m past the lip, %.1f m beside the line, yaw %.0f%s" % [t, p.x, p.y, p.z, car.linear_velocity.length(), passed_lip(q, lip, out), (q - lip).dot(Vector2(-out.y, out.x)), rad_to_deg(car.global_basis.get_euler().y), " ground" if car.grounded else ""])
		if not left:
			while i < run.size() - 1 and q.distance_to(Vector2(run[i][0], run[i][1])) < 9.0:
				i += 1
			var g := Vector2(run[i][0], run[i][1])
			if i == run.size() - 1:
				g = lip + out * maxf(12.0 - absf(minf(passed, 0.0)), 4.0) if passed > -12.0 else lip
			var to := g - q
			var err := angle_difference(car.global_basis.get_euler().y, atan2(-to.x, -to.y))
			c.steer = clampf(-err * 2.5, -1.0, 1.0)
			c.throttle = 1.0 if car.speed < v else 0.0
			c.boost = car.speed < v - 0.6 and v > 27.0 and absf(err) < 0.35 and car.grounded
			car.battery = 100.0
			if passed > -1.0 and how != "roll" and pressed < 0.0 and i >= run.size() - 1:
				pressed = t
				c.jump = true
				c.jump_pressed = true
			if i >= run.size() - 1 and passed > -3.5 and not car.grounded and p.y > float(j.get("lip_y", -99.0)):
				left = true
				speed_at = car.linear_velocity.length()
				air = 0.0
			if passed > 14.0 and i >= run.size() - 1:
				break
		else:
			c.boost = false
			c.throttle = 0.0
			c.steer = 0.0
			# Nose along the flight, wheels down: what a person does without thinking.
			var vel := car.linear_velocity
			var b := car.global_basis
			var want := clampf(asin(clampf(vel.normalized().y, -1.0, 1.0)), -0.5, 0.6)
			c.pitch = clampf((want - asin(clampf(-b.z.y, -1.0, 1.0))) * 2.0 - b.x.dot(car.angular_velocity) * 0.5, -1.0, 1.0) * -1.0 * float(App.opt("pitch", "0"))
			air += 1.0 / 120.0
			top = maxf(top, p.y)
			if (car.grounded or car.get_contact_count() > 0) and air > 0.25:
				break
		if pressed >= 0.0:
			var since := t - pressed
			c.jump = since < {"tap": 0.05, "hold": 0.3, "double": 0.25}.get(how, 0.0)
			if how == "double" and since > 0.45 and since < 0.46 + 1.0 / 120.0:
				c.jump_pressed = true
	var e := car.global_position
	var ok := through and j.has("through")
	if Stunts.inside(j["b"], e):
		ok = left
	c.clear()
	return {"ok": ok, "lip": speed_at, "air": air, "top": top, "at": e, "through": through, "got": got, "nearest": nearest, "nearest_at": nearest_at}


func passed_lip(q: Vector2, lip: Vector2, out: Vector2) -> float:
	return (q - lip).dot(out)


func _ticks(n: int) -> void:
	for k in n:
		await get_tree().physics_frame


func _floor(p: Vector2, from: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, from, p.y), Vector3(p.x, -60, p.y), 1)
	var hit := Game.arena.get_world_3d().direct_space_state.intersect_ray(q)
	return data.height(p.x, p.y) if hit.is_empty() else (hit["position"] as Vector3).y
