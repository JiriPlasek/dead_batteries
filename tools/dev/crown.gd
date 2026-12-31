extends Node
## The cap of the best driver in pictures: on every car, from thirty metres, on my own car wherever I look, and on its way
## from one car to the next. And in numbers: how much room there is between it and the crosshair.
##   tools/dev/run.sh -t 100 -r 1280x720 tools/dev/crown.gd [--act=0] [--only=cars,far,mine,flight,room]
const OUT := "../shots/dev/crown_%s.jpg"
var _out := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	_out = ProjectSettings.globalize_path("res://").path_join(OUT).simplify_path()
	var only := App.opt("only", "cars,far,mine,flight,room").split(",")
	Net.host(false)
	var ids := Content.car_ids()
	for i in 7:
		Net.add_bot()
	for i in Net.players.size():
		Net.players[i].car = ids[i % ids.size()]
	Game.run.start(int(App.opt("act", "0")))
	while Game.my_car() == null:
		await get_tree().physics_frame
	await _secs(1.0)
	# Nobody counts, nobody drives, nobody comes.
	Game.run.board.set_physics_process(false)
	Game.run.set_process(false)
	Game.run.set_physics_process(false)
	Game.horde.clear()
	Game.main.ui.visible = false
	for b in Game.run.bots:
		b.queue_free()
	Game.run.bots.clear()
	Game.driver.set_process(false)
	Game.driver.set_physics_process(false)
	await _secs(0.5)
	var x0 := float(App.opt("x", "-30"))
	var z0 := float(App.opt("z", "-60"))
	for s: int in Game.cars.all:
		var c := Game.cars.all[s]
		c.control.clear()
		var at := Vector3(x0 + s * 7.0, 0.0, z0)
		at.y = Game.arena.map.data.height(at.x, at.z) + 0.6
		c.place(Transform3D(Basis(Vector3.UP, 0.5), at))
	await _secs(1.5)
	var cam := Game.cam
	var board := Game.run.board
	for s: int in Game.cars.all:
		board.crown = s
		var c := Game.cars.all[s]
		await _secs(1.9)
		var p := c.global_position + Vector3.UP * 1.1
		if "cars" in only:
			cam.locked = true
			cam.fov = 40.0
			cam.look_at_from_position(p + Vector3(3.6, 1.5, 5.4), p)
			await _secs(0.15)
			await App.shot(_out % ("car_%d_%s" % [s, c.build.car]))
		if "far" in only and s < 3:
			cam.locked = true
			cam.fov = 72.0
			cam.look_at_from_position(p + Vector3(9.0, 4.0, 28.5), p)
			await _secs(0.15)
			await App.shot(_out % ("far_%d" % s))
		cam.locked = false
	if "flight" in only:
		board.crown = 1
		cam.locked = true
		cam.fov = 60.0
		await _secs(2.0)
		var p := (Game.cars.all[1].global_position + Game.cars.all[4].global_position) * 0.5
		cam.look_at_from_position(p + Vector3(0.0, 4.5, 21.0), p + Vector3.UP * 3.0)
		await _secs(0.2)
		board.crown = 4
		for i in 6:
			await _secs(0.17)
			await App.shot(_out % ("flight_%d" % i))
		cam.locked = false
	if "mine" in only or "room" in only:
		var car := Game.my_car()
		for id in ids:
			var b := Build.start(id)
			var at := car.global_transform
			Game.cars.spawn(Net.my_slot, b, at)
			car = Game.my_car()
			cam.follow(car)
			board.crown = Net.my_slot
			await _secs(1.7)
			for pitch: float in [-0.16, -0.6, 0.0, 0.3]:
				cam.pitch = pitch
				await _secs(0.35)
				if "mine" in only and (id == ids[0] or id == "mr_drippy") :
					await App.shot(_out % ("mine_%s_%d" % [id, roundi(pitch * 100.0)]))
				# The cap on the screen, in parts of its height below the crosshair.
				var cap := Game.arena.get_node("BottleCap") as BottleCap
				var mi := cap._cap.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
				var box := mi.get_aabb()
				var top := 1.0e9
				for k in 8:
					top = minf(top, cam.unproject_position(mi.global_transform * box.get_endpoint(k)).y)
				var h := float(get_viewport().get_visible_rect().size.y)
				print("ROOM %s, looking %d deg: the cap ends %.1f%% of the picture below the crosshair" % [id, roundi(rad_to_deg(pitch)), (top / h - 0.5) * 100.0])
	get_tree().quit()


func _secs(t: float) -> void:
	await get_tree().create_timer(t).timeout
