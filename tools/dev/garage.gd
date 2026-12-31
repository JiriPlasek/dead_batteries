extends Node
## All cars side by side with guns on, near and far, to compare before and after a change to their looks.  --name=garage --blood=0


func _ready() -> void:
	Game.arena.open(0)
	if App.has("special"):
		await _specials()
		return
	var ids: Array[String] = []
	ids.assign(Content.car_ids() + ["rustler", "wreck"])
	var guns: Array = Content.guns.keys().filter(func(g: String) -> bool: return GunModel.exists(g))
	var t0 := Time.get_ticks_msec()
	var i := 0
	var o := Vector3(-70, 0, 4)
	for id in ids:
		var v := CarVisual.make(id)
		var b := Build.start(id) if Content.cars.has(id) else null
		if b:
			for k in int(App.opt("guns", "3")):
				var m := Build.Mount.new()
				m.id = str(guns[(i * 3 + k) % guns.size()])
				m.mk = 1 + k
				b.guns.append(m)
			v.bolt(b)
		v.scale = Vector3.ONE * CarModels.SIZE
		Game.arena.add_child(v)
		var p := o + Vector3((i % 4) * 3.6 - 5.4, 0, (i / 4) * 4.6)
		p.y = Game.arena.map.data.height(p.x, p.z) + 0.32
		v.global_position = p
		v.rotation.y = 0.75
		v._shade(&"blood", float(App.opt("blood", "0")))
		i += 1
	print("cars %d ms" % (Time.get_ticks_msec() - t0))
	var cam := Camera3D.new()
	cam.fov = 40.0
	get_tree().root.add_child(cam)
	cam.current = true
	var g := Game.arena.map.data.height(o.x, o.z)
	for view: Array in [["", Vector3(0, 4.6, 15.5), Vector3(0, 0.4, 1.6)], ["_far", Vector3(0, 14, 60), Vector3(0, 0, 0)]]:
		cam.look_at_from_position(o + Vector3(0, g, 0) + view[1], o + Vector3(0, g, 0) + view[2])
		Game.arena.cam.global_position = cam.global_position
		for k in 40:
			await get_tree().process_frame
		await App.shot("C:/github/personal/dead_batteries/shots/dev/%s%s.jpg" % [App.opt("name", "garage"), view[0]])
	get_tree().quit()


## Every car from behind with its own special on the back, with and without a fourth gun on top.
func _specials() -> void:
	var o := Vector3(-70, 0, 4)
	var i := 0
	for id in Content.car_ids():
		for four: bool in [false, true]:
			var v := CarVisual.make(id)
			var b := Build.start(id)
			for g: String in ["saw_launcher", "boomstick", "glue_gun"] if four else []:
				var m := Build.Mount.new()
				m.id = g
				m.mk = 1
				b.guns.append(m)
			v.bolt(b)
			v.scale = Vector3.ONE * CarModels.SIZE
			Game.arena.add_child(v)
			var p := o + Vector3((i % 4) * 3.4 - 5.1, 0, (i / 4) * 4.2 - 2.0)
			p.y = Game.arena.map.data.height(p.x, p.z) + 0.32
			v.global_position = p
			v.rotation.y = PI + 0.6
			i += 1
	var cam := Camera3D.new()
	cam.fov = 38.0
	get_tree().root.add_child(cam)
	cam.current = true
	var g := Game.arena.map.data.height(o.x, o.z)
	cam.look_at_from_position(o + Vector3(0, g + 6.0, 17.5), o + Vector3(0, g + 0.4, 2.2))
	Game.arena.cam.global_position = cam.global_position
	for k in 40:
		await get_tree().process_frame
	await App.shot("C:/github/personal/dead_batteries/shots/dev/specials.jpg")
	get_tree().quit()
