extends Node
## Photographs one effect a few frames apart.  --fx=explosion|blood|fire|nitro|shock|muzzle|slam --name=x
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	Net.host(false)
	var a := Game.arena
	a.open(0)
	Game.horde.calm = true
	var at := Vector3(-150, 0, -30)
	at.y = a.map.data.height(at.x, at.z)
	var c := a.cars.spawn(0, Build.start(App.opt("car", "repo")), Transform3D(Basis(Vector3.UP, 0.9), at + Vector3(0, 0.8, 7)))
	c.safe = 1e9
	Game.driver.car = null
	a.cam.locked = true
	a.cam.current = true
	a.cam.fov = 50.0
	a.cam.look_at_from_position(at + Vector3(6.0, 3.2, 17), at + Vector3(0, 1.8, 0))
	if a.cam.global_position.y < Game.ground(a.cam.global_position) + 1.0:
		a.cam.global_position.y = Game.ground(a.cam.global_position) + 2.0
	for t in 60:
		await get_tree().process_frame
	for fx in App.opt("fx", "explosion,blood,fire,nitro").split(","):
		match fx:
			"explosion":
				Game.vfx.explosion(at + Vector3.UP, float(App.opt("r", "6")))
			"big":
				Game.vfx.explosion(at + Vector3.UP, 11.0)
			"blood":
				for i in 4:
					var f := Game.horde.spawn(["shambler", "bloater", "sprinter", "gunhand"][i], at + Vector3(i * 2.2 - 3.0, 0, 0))
					f.state = Foe.S.MOVE
				for t in 40:
					await get_tree().process_frame
				for f in Game.horde.list.duplicate() as Array[Foe]:
					Game.horde.hit(f, 9999.0, Foe.BLAST if f.id % 2 == 0 else Foe.RAM, Vector3(0.4, 0.3, 0.6).normalized(), 14.0, 0)
			"fire":
				for i in 40:
					Game.vfx.flame(at + Vector3(randf_range(-1, 1), 0.3, randf_range(-1, 1)), 1.0, Vector3.UP * 2.0)
			"shock":
				Game.vfx.shock(at, 9.0, Color(1.0, 0.8, 0.55), 0.45)
			"nitro":
				c.control.boost = true
				c.control.throttle = 1.0
			"slam":
				c.place(Transform3D(Basis(Vector3.UP, 0.9), at + Vector3(0, 9, 3)), Vector3(0, -30, 0))
				c.slamming = true
		var n := int(App.opt("n", "6"))
		for i in n:
			for t in int(App.opt("step", "7")):
				await get_tree().process_frame
			if fx == "blood" and i == n - 1:
				for t in 90:
					await get_tree().process_frame
				a.cam.look_at_from_position(at + Vector3(2.0, 2.2, 7), at + Vector3(0.5, 0.4, 0))
				await get_tree().process_frame
			await App.shot(OUT + "fx_%s_%d.jpg" % [fx, i])
		c.control.boost = false
		for t in 100:
			await get_tree().process_frame
	get_tree().quit()
