extends Node
## Wakes the boss of an act and photographs what he does, from the side, next to a parked car for size.
##   --what=rise,stomp,kick,...   (default: everything)   --shots=6   --people=1   --share=1.0   --dist=34 --height=9
const OUT := "C:/github/personal/dead_batteries/shots/dev/boss/"
var boss: Earl
var watch := false
var eye := Vector3.ZERO
var look := Vector3.ZERO


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	seed(int(App.opt("seed", "3")))
	DirAccess.make_dir_recursive_absolute(OUT)
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("people", "1")) - 1:
		Net.add_bot()
	Game.run.start(0)
	await _secs(1.0)
	Game.driver.car = null
	var run := Game.run
	boss = Game.boss as Earl
	if boss == null:
		print("nobody on the plinth")
		get_tree().quit()
		return
	var all := "rise,stomp,kick,punch,lasso,gun,flick,hat,laugh,stagger,walk,fall,crawl,slam_l,slam_r,die"
	var what := App.opt("what", all).split(",")
	var me := Game.my_car()
	Game.cars.all[me.slot].global_position = Vector3(20, 1.0, -58)
	if "rise" in what:
		run._go(Run.P.RISE, 3, boss.wake_secs())
		var n := int(App.opt("rise-shots", "15"))
		for i in n:
			await _until(boss._rise0 + boss.wake_secs() * (i + 0.4) / n)
			await App.shot(OUT + "rise_%02d.jpg" % i)
		while run.phase == Run.P.RISE:
			await get_tree().process_frame
	else:
		run._go(Run.P.RISE, 3, 0.05)
		while run.phase != Run.P.BOSS:
			await get_tree().process_frame
	Game.horde.calm = true
	Game.horde.wipe()
	Game.hud.visible = App.has("hud")
	print("boss: hp %.0f, speed %.1f, crawl %.1f, muzzle %s" % [boss.max_hp, boss._speed, boss._crawls, boss._tip])
	for p in boss.parts:
		print("  %-12s r %.2f  len %.2f  at %s  %s" % [p.id, p.r, p.a.distance_to(p.b) * Earl.SCALE, p.foe.show.snapped(Vector3.ONE * 0.1), "plate" if p.plate else ""])
	watch = true
	boss.hp = boss.max_hp * float(App.opt("share", "1.0"))
	for k: String in what:
		if k == "rise":
			continue
		await _show(k, me)
	print("done, ", Engine.get_frames_per_second(), " fps")
	get_tree().quit()


func _show(k: String, me: Car) -> void:
	boss._free = INF
	Game.cars.heal(me.slot, 999.0)
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)
	var f := Vector3(-sin(boss.yaw), 0, -cos(boss.yaw))
	var far := {"gun": 30.0, "flick": 26.0, "hat": 28.0, "walk": 60.0, "crawl": 40.0, "lasso": 14.0, "punch": 14.0}.get(k, 9.0) as float
	var at := boss.pos + f * far + Vector3(-f.z, 0, f.x) * 2.0
	me.place(Transform3D(Basis(Vector3.UP, boss.yaw + PI * 0.5), Game.arena.map.data.on_ground(at.x, at.z) + Vector3.UP * 0.8), Vector3.ZERO)
	_stand(far)
	await _secs(0.5)
	var secs := 0.0
	match k:
		"stagger":
			boss._do("stagger", boss.body.secs("stagger"), boss.yaw, 0.1, PackedVector3Array(), 0.0, 1.0)
		"fall":
			boss._do("fall", boss.body.secs("kneel_fall") + 0.7, boss.yaw, 0.2, PackedVector3Array(), 0.0, 1.0)
		"walk", "crawl":
			var pace := boss._crawls if k == "crawl" else boss._speed
			var way := boss._way(me.global_position, 7.5, pace * 3.4)
			boss._do(k, 3.4, boss.yaw, 0.05, way)
			print("  way of %d points" % way.size())
		"die":
			boss.hp = 0.0
			boss._check()
			secs = boss.body.secs(boss._last_clip()) + 0.8
		_:
			boss.go(k, me)
	var m := boss.move
	if secs == 0.0:
		secs = m.secs / m.tempo + 0.5
	boss._free = INF
	var n := int(App.opt("shots", "8"))
	var hp := me.hp
	for i in n:
		await _until(m.t0 + secs * (i + 0.5) / n)
		await App.shot(OUT + "%s_%02d.jpg" % [k, i])
	print("%-8s %.2f s, hurt the car by %.0f, %d fps" % [k, secs, hp - me.hp, Engine.get_frames_per_second()])
	await _secs(0.4)


## Stays where it is during a move, on whichever side has nothing in the way.
func _process(_dt: float) -> void:
	if not watch:
		return
	Game.cam.locked = true
	Game.cam.film(eye, look, float(App.opt("fov", "50")), 0.0)


func _stand(far: float) -> void:
	var d := float(App.opt("dist", "26"))
	var f := Vector3(-sin(boss.yaw), 0, -cos(boss.yaw))
	look = boss.pos + f * minf(far * 0.4, 9.0) + Vector3.UP * (7.0 if not boss.down else 3.5)
	var best := -1.0
	for a: float in [0.9, -0.9, 0.6, -0.6, 1.3, -1.3]:
		var p := boss.pos + f.rotated(Vector3.UP, a) * d + Vector3.UP * float(App.opt("height", "6"))
		p.y = maxf(p.y, Game.ground(p) + 2.0)
		var q := PhysicsRayQueryParameters3D.create(boss.pos + Vector3.UP * 8.0, p, 1)
		var hit := Game.arena.get_world_3d().direct_space_state.intersect_ray(q)
		var free := 1e3 if hit.is_empty() else (hit["position"] as Vector3).distance_to(boss.pos)
		if free > best + 1.0:
			best = free
			eye = p


func _until(t: float) -> void:
	while Net.now() < t:
		await get_tree().process_frame


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
