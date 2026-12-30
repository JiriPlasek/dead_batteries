extends Node
## The same moment from the player's own camera, before and after a change: car, enemies, things to pick up, gunfire.
##   --name=before [--car=repo] [--guns=nail_gun,...: one series each] [--frames=5] [--day=0]
const OUT := "C:/github/personal/dead_batteries/shots/dev/"

var a: Arena
var h: Horde
var c: Car


func _ready() -> void:
	Net.host(false)
	seed(5)
	a = Game.arena
	a.open(0)
	h = Game.horde
	for t in 20:
		await get_tree().process_frame
	var who := App.opt("name", "feel")
	if App.has("line"):                    # --line=r,g,b,a[,pixels]
		var l := App.opt("line").split_floats(",")
		RenderingServer.global_shader_parameter_set("line_foe", Color(l[0], l[1], l[2], l[3]))
		if l.size() > 4:
			RenderingServer.global_shader_parameter_set("line_px", l[4])
	for id in App.opt("guns", "nail_gun").split(","):
		h.wipe()
		h.clear()
		h.open(a.map.data)
		h.calm = true
		Game.shots.clear()
		Game.loot.clear()
		a.cars.clear()
		await get_tree().process_frame
		var b := Build.start(App.opt("car", "repo"))
		b.guns.clear()
		var m := Build.Mount.new()
		m.id = id
		m.mk = int(App.opt("mk", "1"))
		b.guns.append(m)
		b.recompute()
		var at := Vector3(float(App.opt("x", "-150")), 0, float(App.opt("z", "-30")))
		at.y = a.map.data.height(at.x, at.z)
		c = a.cars.spawn(0, b, Transform3D(Basis(Vector3.UP, float(App.opt("yaw", "0.9"))), at + Vector3(0, 0.8, 0)))
		Game.driver.car = null
		c.control.clear()
		c.safe = 1e9
		a.cam.locked = false
		a.cam.current = true
		a.cam.follow(c)
		for t in 40:
			await get_tree().physics_frame
		var fwd := -c.global_basis.z
		fwd.y = 0.0
		fwd = fwd.normalized()
		var side := fwd.cross(Vector3.UP)
		var kinds: Array[String] = ["shambler", "shambler", "sprinter", "shambler", "gunhand", "bloater", "shambler", "sprinter"]
		var keep := {}
		for i in 16:
			var p := c.global_position + fwd * (9.0 + 3.2 * i) + side * (sin(i * 2.4) * (3.0 + i * 0.6))
			p.y = Game.ground(p)
			var id_ := kinds[i % kinds.size()]
			if not Content.enemies.has(id_):
				id_ = "shambler"
			var f := h.spawn(id_, p, false)
			f.state = Foe.S.MOVE
			f.t = 9.0
			keep[f] = p
		for i in 14:
			var p := c.global_position + fwd * (5.0 + i * 1.4) + side * (4.5 * sin(i * 1.3))
			p.y = Game.ground(p) + 1.5
			Game.loot.spill(p, 3, 1)
		for i in 4:
			var p := c.global_position + fwd * (9.0 + i * 6.0) - side * (5.0 + i)
			p.y = Game.ground(p) + 1.5
			Game.loot.drop([Loot.Kind.AA, Loot.Kind.HEAL, Loot.Kind.D, Loot.Kind.HEAL][i], p)
		var hold := func() -> void:
			for f: Foe in keep:
				if f.alive and f.state == Foe.S.MOVE:
					f.pos = keep[f]
					f.vel = Vector3.ZERO
		for t in 200:
			await get_tree().physics_frame
			hold.call()
		await App.shot(OUT + "feel_%s_%s_still.jpg" % [who, id])
		var aim := c.global_position + fwd * 30.0 + Vector3.UP * 1.0
		c.control.fire = true
		for n in int(App.opt("frames", "5")):
			for t in int(App.opt("gap", "9")):
				await get_tree().physics_frame
				hold.call()
				c.control.aim = aim
			await App.shot(OUT + "feel_%s_%s_%d.jpg" % [who, id, n])
		c.control.fire = false
		await get_tree().process_frame
	print("FEEL done")
	get_tree().quit()
