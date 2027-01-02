extends Node
## Pictures of Mr Drippy's light: from behind the van, from above, and from behind a friend who stands in it. Needs a window.
##   GODOT_ARGS="--fixed-fps 30" tools/dev/run.sh -r 1920x1080 tools/dev/drippyshow.gd --act=0 --out=.cache/shots/drippy

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = true
	var act := int(App.opt("act", "0"))
	var out := App.opt("out", "../.cache/shots/drippy")
	Profile.data["car"] = "mr_drippy"
	Net.host(false)
	Net.add_bot()
	Game.run.start(act)
	await _secs(0.5)
	Game.driver.car = null
	var at := Game.my_car().global_position
	at.y = Game.ground(at)
	Game.run._go(Run.P.WAVE, 1, 900.0)
	Game.run.set_physics_process(false)
	var van := Game.cars.spawn(0, Build.start("mr_drippy"), Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.6))
	var p := at + Vector3(7, 0, -6)
	p.y = Game.ground(p) + 0.6
	var friend := Game.cars.spawn(1, Build.start("repo"), Transform3D(Basis(Vector3.UP, 0.7), p))
	for b in get_tree().root.find_children("*", "BotDriver", true, false):
		(b as BotDriver).car = null
	for i in 14:
		var q := Game.horde.spot_near(at, 26.0, 60.0)
		if q.is_finite():
			Game.horde.spawn("shambler" if act == 0 else "infected", q, false)
	Game.hud._title_t = 99.0
	var eyes: Array[Array] = [[Vector3(0, 5.2, 13), Vector3(0, 1.2, -4)], [Vector3(16, 26, 26), Vector3(0, 0, 0)], [p - at + Vector3(4.5, 4.0, 8.5), p - at + Vector3(0, 1, -2)]]
	for n in eyes.size():
		Game.cam.locked = true
		Game.cam.look_at_from_position(at + (eyes[n][0] as Vector3), at + (eyes[n][1] as Vector3))
		Game.cam.fov = 62.0
		van.hp = van.max_hp() * 0.5
		friend.hp = friend.max_hp() * 0.4
		await _secs(1.5)
		var last := float(Game.run.habits.served.get(0, 0.0))
		while is_equal_approx(float(Game.run.habits.served.get(0, 0.0)), last):
			await _secs(1.0 / 60.0)
		await _secs(0.15)
		await App.shot("%s_%d_%d.png" % [out, act, n])
	# Without anybody who needs it.
	friend.hp = friend.max_hp()
	van.hp = van.max_hp()
	await _secs(6.0)
	await App.shot("%s_%d_quiet.png" % [out, act])
	get_tree().quit()


func _secs(t: float) -> void:
	for i in maxi(1, roundi(t * 120.0)):
		for c: Car in Game.cars.all.values():
			c.safe = 99.0
		for f in Game.horde.list:
			f.stuck = 1.0
		Game.run.nerve.watch(1.0 / 120.0)
		Game.run.habits.watch()
		await get_tree().physics_frame
