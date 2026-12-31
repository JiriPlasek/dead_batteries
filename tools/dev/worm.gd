extends Node
## The worm from the side: how it comes out, looks about, bites, dives and dies.
##   tools/dev/run.sh -t 200 tools/dev/worm.gd [--at=-60,-30] [--how=topple|blast|none] [--far=17] [--high=5] [--every=0.3] [--secs=12] [--die=8] [--near=5: how far the car stands from where it comes up]
const OUT := "C:/github/personal/dead_batteries/shots/dev/worm_%02d.jpg"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Profile.data["car"] = "repo"
	Net.host(false)
	Game.run.start(0)
	await get_tree().create_timer(1.0).timeout
	Game.driver.car = null
	var d := Game.run.director
	Game.run._go(Run.P.WAVE, 2, 900.0)
	d._pool.clear()
	d._rushes.clear()
	d._guests.clear()
	await get_tree().create_timer(0.3).timeout
	Game.horde.wipe()
	await get_tree().create_timer(0.4).timeout
	var me := Game.my_car()
	me.safe = 0.0
	var p := App.opt("at", "-60,-30").split(",")
	var data := Game.arena.map.data
	var at := data.on_ground(float(p[0]), float(p[1]))
	me.place(Transform3D(Basis(Vector3.UP, 0.6), at + Vector3.UP * 0.6), Vector3.ZERO)
	var f := Game.horde.spawn("bait", data.on_ground(at.x - 26.0, at.z + 6.0))
	var cam := Game.arena.cam
	cam.locked = true
	var far := float(App.opt("far", "17"))
	var every := float(App.opt("every", "0.3"))
	var secs := float(App.opt("secs", "12"))
	var die := float(App.opt("die", "8"))
	var near := float(App.opt("near", "5"))
	var t := 0.0
	var k := 0
	var up := false
	var dead := false
	var look := at
	Game.hud.visible = false
	while t < secs:
		var m := f.node as BaitModel if f.alive else null
		if m and m.burst_at != INF:
			look = m.spot
			if Net.now() > m.burst_at + 0.8 and not up:
				up = true
				# Back a little, so that it has to reach for it.
				var out := Vector3(0.45, 0.0, -0.9).normalized() * near
				me.place(Transform3D(Basis(Vector3.UP, 0.4), data.on_ground(look.x + out.x, look.z + out.z) + Vector3.UP * 0.5), Vector3.ZERO)
		cam.look_at_from_position(look + Vector3(far * 0.75, float(App.opt("high", "5")), far * 0.65), look + Vector3.UP * 3.6)
		await get_tree().create_timer(every).timeout
		t += every
		await App.shot(OUT % k)
		k += 1
		if m:
			print("%4.1f s  %s out %.2f  p %.2v open %.2f hp %d  car hp %d at %.1f m, spine %d" % [t, Foe.S.find_key(f.state), m.grown(Net.now()), m._p, m._open, f.hp, me.hp, me.global_position.distance_to(m.spot), f.spine.size()])
		me.hp = me.max_hp()
		if t > die and not dead and f.alive and App.opt("how", "topple") != "none" and f.state == Foe.S.STRIKE:
			dead = true
			if App.opt("how", "topple") == "blast":
				Game.horde.hit(f, 9999.0, Foe.BLAST, Vector3(0.5, 0.4, -0.6).normalized(), 40.0, 0)
			else:
				Game.horde.hit(f, 9999.0, Foe.RAM, Vector3(-0.6, 0.0, -0.5).normalized(), 4.0, 0)
	get_tree().quit()
