extends Node
## Enemies shoot at a parked car, seen from the player's camera.  --ids=gunhand,spitter --name=fire --frames=10 --gap=8
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	Net.host(false)
	seed(3)
	var a := Game.arena
	a.open(0)
	var h := Game.horde
	for t in 10:
		await get_tree().process_frame
	var at := Vector3(-150, 0, -30)
	at.y = a.map.data.height(at.x, at.z)
	var c := a.cars.spawn(0, Build.start(App.opt("car", "repo")), Transform3D(Basis(Vector3.UP, 0.9), at + Vector3(0, 0.8, 0)))
	Game.driver.car = null
	c.safe = 0.0
	a.cam.locked = false
	a.cam.current = true
	a.cam.follow(c)
	h.calm = false
	var fwd := -c.global_basis.z
	var side := fwd.cross(Vector3.UP)
	var ids := App.opt("ids", "gunhand,dynamite_dan,sheriff,buzzard").split(",")
	for i in 8:
		var p := c.global_position + fwd * (16.0 + i * 2.0) + side * ((i - 3.5) * 3.0)
		p.y = Game.ground(p)
		var f := h.spawn(ids[i % ids.size()], p, false)
		if f:
			f.state = Foe.S.MOVE
	for t in int(App.opt("wait", "150")):
		await get_tree().physics_frame
		c.hp = c.max_hp()
	for n in int(App.opt("frames", "9")):
		for t in int(App.opt("gap", "10")):
			await get_tree().physics_frame
			c.hp = c.max_hp()
		await App.shot(OUT + "feel_%s_x_%d.jpg" % [App.opt("name", "fire"), n])
	print("FIRE done, shots in the air: ", Game.shots.shots.size())
	get_tree().quit()
