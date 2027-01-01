extends Node
## What the edge of the table looks like when somebody tries to hide there: enemies on the ramp, in a corner and coming over the top, seen by
## the driver and from the side. And a car that lies on its roof and is rolled back on its wheels.
##   GODOT_ARGS="--fixed-fps 60" tools/dev/run.sh -t 400 tools/dev/edge_shots.gd [--act=0] [--only=ramp,corner,top,roof] [--out=<folder>/edge]
var me: Car
var eye := Camera3D.new()
var out := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(5)
	out = App.opt("out", "C:/github/personal/dead_batteries/.cache/shots/edge")
	Net.by_steps = true
	Net.host(false)
	Game.run.start(int(App.opt("act", "0")))
	await _secs(0.6)
	me = Game.my_car()
	Game.driver.car = null
	me.control.clear()
	Game.run._go(Run.P.WAVE, 1, 900.0)
	await _secs(3.0)
	Game.run.set_physics_process(false)
	add_child(eye)
	eye.fov = 62.0
	eye.far = 1500.0
	var spots: Dictionary[String, Vector2] = {"ramp": Vector2(211.0, 60.0), "corner": Vector2(203.0, 203.0), "top": Vector2(229.0, 40.0)}
	for k in spots:
		if _wanted(k):
			await _crowd(k, spots[k])
	if _wanted("roof"):
		await _roof()
	print("EDGE pictures in ", out)
	get_tree().quit()


func _wanted(k: String) -> bool:
	return not App.has("only") or k in App.opt("only", "").split(",")


func _under(x: float, z: float) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(Vector3(x, 60.0, z), Vector3(x, -30.0, z), 1)
	var hit := me.get_world_3d().direct_space_state.intersect_ray(ray)
	return hit["position"] if not hit.is_empty() else Vector3(x, 0.0, z)


func _crowd(k: String, at: Vector2) -> void:
	Game.horde.wipe()
	var p := _under(at.x, at.y)
	var o := Vector3(signf(at.x), 0.0, 0.0) if k != "corner" else Vector3(1, 0, 1).normalized()
	var up := (_under(at.x + o.x, at.y + o.z) - _under(at.x - o.x, at.y - o.z)).cross(o.cross(Vector3.UP)).normalized()
	if up.y < 0.0:
		up = -up
	var nose := o.cross(Vector3.UP).normalized()
	var right := nose.cross(up).normalized()
	me.place(Transform3D(Basis(right, up, -(up.cross(right))).orthonormalized(), p + up * 0.4))
	await _secs(1.0)
	for i in 16:
		var q := Game.horde.spot_near(MapData.held(me.global_position, 185.0), 6.0, 26.0)
		if q != Vector3.INF:
			Game.horde.spawn("shambler" if i % 2 else "sprinter", q)
	for n in 4:
		for i in 12:
			me.hp = me.max_hp()
			me.battery = 0.0
			await _secs(0.12)
		if n == 1:
			Game.cam.current = true
			await _secs(0.1)
			await App.shot("%s_%s_driver.jpg" % [out, k])
			eye.global_position = me.global_position - o * 17.0 + nose * 12.0 + Vector3.UP * 9.0
			eye.look_at(me.global_position + Vector3.UP)
			eye.current = true
			await _secs(0.1)
		if n >= 1:
			await App.shot("%s_%s_%d.jpg" % [out, k, n])
	Game.cam.current = true


func _roof() -> void:
	Game.horde.wipe()
	var p := Game.arena.map.data.on_ground(100.0, 60.0)
	me.place(Transform3D(Basis(Vector3.FORWARD, PI), p + Vector3.UP * 1.0))
	await _secs(0.5)
	eye.global_position = p + Vector3(5.0, 3.0, 6.0)
	eye.look_at(p + Vector3.UP * 0.6)
	eye.current = true
	await App.shot("%s_roof_0.jpg" % out)
	me.control.steer = 1.0
	for n in 5:
		await _secs(0.12)
		await App.shot("%s_roof_%d.jpg" % [out, n + 1])
	me.control.clear()


func _secs(t: float) -> void:
	var ticks := maxi(roundi(t * Engine.physics_ticks_per_second), 1)
	for i in ticks:
		await get_tree().physics_frame
