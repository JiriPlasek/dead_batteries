extends Node
## Drives a car through cones and barrels and sets off an explosion between them.   tools/dev/run.sh tools/dev/litter.gd
##   --act=1 --only=lander,sign_queue: only these   --glass: through the windows of the control tower

var opt: Dictionary[String, String] = {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		opt[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.host(false)
	Game.run.start(int(opt.get("act", "0")))
	Game.hud.visible = false
	Game.horde.calm = true
	await _secs(1.0)
	Game.horde.clear()
	Game.driver.car = null
	var c := Game.my_car()
	c.control.clear()
	var l := Game.arena.map.litter
	print("things: ", l.things.size())
	var cam := Camera3D.new()
	cam.fov = 60
	get_tree().root.add_child(cam)
	cam.current = true
	var n := 0
	if opt.has("glass"):
		await _glass(c, cam)
		get_tree().quit()
		return
	var kinds := PackedStringArray(["traffic_cone", "drum_barrel", "hay_bale", "tyre_stack", "pallet_stack", "barrier_plastic", "cable_spool"])
	if opt.has("only"):
		kinds = opt["only"].split(",")
	for kind in kinds:
		var t: Litter.Thing = null
		for x in l.things:
			if x.kind == kind:
				t = x
				break
		if t == null:
			print("none of ", kind)
			continue
		var d := Vector3(1, 0, 0).rotated(Vector3.UP, 0.6 + n)
		# From the side that is free.
		for k in 12:
			var e := Vector3(1, 0, 0).rotated(Vector3.UP, TAU * k / 12.0)
			var q := t.p - e * 16.0
			if absf(Game.ground(q) - Game.ground(t.p)) < 0.6 and not Game.horde.data.is_blocked(q.x, q.z) and not Game.horde.data.is_blocked(t.p.x - e.x * 8.0, t.p.z - e.z * 8.0) and absf(Game.ground(t.p - e * 8.0) - Game.ground(t.p)) < 0.4:
				d = e
				break
		var from := t.p - d * 16.0
		from.y = Game.ground(from) + 0.7
		c.place(Transform3D(Basis(Vector3.UP, atan2(-d.x, -d.z)), from), d * 26.0)
		c.control.throttle = 1.0
		var side := d.cross(Vector3.UP)
		cam.look_at_from_position(t.p + side * 9.0 + Vector3.UP * 3.2 - d * 2.0, t.p + d * 3.0 + Vector3.UP * 0.8)
		cam.reset_physics_interpolation()
		var was := t.p
		var v0 := 0.0
		var peak := 0.0
		var hit := false
		for i in 200:
			await get_tree().physics_frame
			peak = maxf(peak, t.p.y - was.y)
			if t.moving and not hit:
				hit = true
				v0 = c.speed_total()
			if i == 86:
				await App.shot("C:/github/personal/dead_batteries/shots/dev/litter_%d.jpg" % n)
		await _secs(3.0)
		print("%s: hit %s, flew %.1f m, %.1f m high, lies %.2f over the ground, still moving %s, car %.1f then %.1f m/s" % [kind, hit, was.distance_to(t.p), peak, t.p.y - t.low() - Game.ground(t.p), t.moving, v0, c.speed_total()])
		c.control.clear()
		n += 1
	if opt.has("only"):
		get_tree().quit()
		return
	var b: Litter.Thing = l.things.filter(func(x: Litter.Thing) -> bool: return x.kind == "drum_barrel")[3]
	var many := l.things.filter(func(x: Litter.Thing) -> bool: return x.p.distance_to(b.p) < 12.0).size()
	cam.look_at_from_position(b.p + Vector3(11, 5, 11), b.p + Vector3.UP * 2.0)
	c.place(Transform3D(Basis.IDENTITY, b.p + Vector3(60, 5, 0)), Vector3.ZERO)
	await _secs(0.4)
	Game.vfx.explosion(b.p + Vector3(0.6, 0, 0.4), 6.0)
	await _secs(0.35)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/litter_%d.jpg" % n)
	print("explosion next to %d things, in motion: %d" % [many, l._go.size()])
	l.tidy()
	await _secs(0.2)
	print("tidied: ", l.things.all(func(x: Litter.Thing) -> bool: return x.p.distance_to(x.home * x.mid) < 0.01))
	cam.fov = 70
	cam.look_at_from_position(Vector3(-96, 13, -92), Vector3(-60, 24, -102))
	await _secs(0.3)
	await App.shot("C:/github/personal/dead_batteries/shots/dev/litter_%d.jpg" % (n + 1))
	get_tree().quit()


func _glass(c: Car, cam: Camera3D) -> void:
	var mid: Vector3 = Game.arena.map.glass._panes.keys()[0]
	print("panes: ", (Game.arena.map.glass._panes[mid] as Array).size(), " round ", mid)
	var d := Vector3(cos(deg_to_rad(18.5)), 0, -sin(deg_to_rad(18.5))).rotated(Vector3.UP, deg_to_rad(45.0))
	c.place(Transform3D(Basis.looking_at(d), mid - d * 34.0 + Vector3.UP * 1.0), d * 52.0)
	cam.look_at_from_position(mid + d.cross(Vector3.UP) * 19.0 + Vector3.UP * 2.0 + d * 4.0, mid + d * 3.0)
	cam.reset_physics_interpolation()
	for i in 150:
		await get_tree().physics_frame
		if i in [66, 78, 90, 108, 130]:
			await App.shot("C:/github/personal/dead_batteries/shots/dev/glass_%03d.jpg" % i)
	var broken := (Game.arena.map.glass._panes[mid] as Array).filter(func(p: Glass.Pane) -> bool: return not p.node.visible).size()
	print("broken: ", broken, ", car at ", c.global_position, " with ", snappedf(c.speed_total(), 0.1), " m/s, hp ", c.hp, " of ", c.max_hp())
	Game.arena.map.tidy()
	print("whole again: ", (Game.arena.map.glass._panes[mid] as Array).all(func(p: Glass.Pane) -> bool: return p.node.visible))


func _secs(t: float) -> void:
	for i in int(t * Engine.physics_ticks_per_second):
		await get_tree().physics_frame
