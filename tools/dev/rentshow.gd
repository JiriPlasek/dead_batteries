extends Node
## Wakes the Landlord and photographs what he does, with a parked car for size.
##   --what=hang,rise,cruise,guns,carousel,beam,stamp,mail,doors,shake,lurch,fall,rest,thump,roll,post,die   (default: all of it)
##   --shots=6   --people=1   --share=1.0   --dist=52 --height=10 --side=0.7 --fov=62   --drive=1 lets the car move about by itself
##   --chase=1: from behind the car, the way it is played
const OUT := "C:/github/personal/dead_batteries/shots/dev/rent/"
var boss: Landlord
var watch := false
var me: Car
var fixed := Vector3.INF


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	seed(int(App.opt("seed", "3")))
	DirAccess.make_dir_recursive_absolute(OUT)
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("people", "1")) - 1:
		Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	if not App.has("drive"):
		Game.driver.car = null
	var run := Game.run
	boss = Game.boss as Landlord
	if boss == null:
		print("nobody is hanging there")
		get_tree().quit()
		return
	var all := "hang,rise,cruise,guns,carousel,beam,stamp,mail,doors,shake,lurch,fall,rest,thump,roll,post,die"
	var what := App.opt("what", all).split(",")
	me = Game.my_car()
	var b := Basis(Vector3.UP, boss._home_yaw)
	var at := boss._home + b * Vector3(4.0, 0.0, -30.0)
	at.y = Game.ground(at) + 0.8
	me.place(Transform3D(b, at), Vector3.ZERO)
	Game.horde.calm = true
	Game.horde.wipe()
	if "hang" in what:
		for i in 4:
			var from := boss._home + b * Vector3(30.0 + i * 4.0, 3.0 + i * 2.0, -70.0 - i * 30.0)
			from.y = maxf(from.y, Game.ground(from) + 2.0)
			Game.cam.locked = true
			for k in 4:
				Game.cam.film(from, boss.pos, 58.0, 0.0)
				await get_tree().process_frame
			await App.shot(OUT + "hang_%02d.jpg" % i)
	if "rise" in what:
		run._go(Run.P.RISE, 7, boss.wake_secs())
		var n := int(App.opt("rise-shots", "16"))
		for i in n:
			await _until(boss._rise0 + boss.wake_secs() * (i + 0.4) / n)
			await App.shot(OUT + "rise_%02d.jpg" % i)
		while run.phase == Run.P.RISE:
			await get_tree().process_frame
	else:
		run._go(Run.P.RISE, 7, 0.05)
		while run.phase != Run.P.BOSS:
			await get_tree().process_frame
	Game.horde.calm = true
	Game.horde.wipe()
	Game.hud.visible = App.has("hud")
	print("boss: hp %.0f, %d places to lie down, %d parts, pose %s" % [boss.max_hp, boss.pilot.lands.size(), boss.parts.size(), boss.pos.snapped(Vector3.ONE * 0.1)])
	for p in boss.parts:
		print("  %-10s r %.2f  at %s  %s" % [p.id, p.r, p.foe.show.snapped(Vector3.ONE * 0.1), "plate" if p.plate else ""])
	watch = not App.has("chase")
	boss.hp = boss.max_hp * float(App.opt("share", "1.0"))
	for k: String in what:
		if k not in ["rise", "hang"]:
			await _show(k)
	print("done, ", Engine.get_frames_per_second(), " fps")
	get_tree().quit()


func _show(k: String) -> void:
	boss._free = INF
	Game.cars.heal(me.slot, 999.0)
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)
	fixed = Vector3.INF
	var m := boss.move
	var secs := 0.0
	var hp := me.hp
	match k:
		"cruise":
			boss._do("cruise", 5.0, 0.0)
		"lurch":
			boss.tell("plate", [0, Vector3.UP])
			boss.broke(boss.parts[0])
		"tower":
			boss.tell("plate", [10, Vector3.UP])
			boss.broke(boss.parts[10])
			boss._do("rest" if boss.down else "cruise", 2.0, 0.0)
		"fall":
			boss._come_down()
			if boss.move.kind == "glide":
				print("  glides for %.1f s" % boss.move.secs)
				await _until(boss.move.t0 + boss.move.secs)
				boss._come_down()
			fixed = boss.move.pts[1]
		"die":
			boss.hp = 0.0
			boss._check()
			secs = boss.bury_secs()
		"clamp":
			var was := watch
			watch = false
			boss._caught.append(me)
			await _secs(1.2)
			for i in 4:
				var b := me.global_basis
				var from := me.global_position + b * Vector3(2.6 - i * 0.6, 1.0, -2.6 - i * 0.4)
				Game.cam.locked = true
				for j in 3:
					Game.cam.film(from, me.global_position + b * Vector3(0.4, 0.3, -0.6), 50.0, 0.0)
					await get_tree().process_frame
				await App.shot(OUT + "clamp_%02d.jpg" % i)
			watch = was
			return
		"wheel":
			# The clamp alone, without paper and thunder.
			var was2 := watch
			watch = false
			boss._do("cruise", 60.0, 0.0)
			var here := boss._home + Vector3(-52.0, 0.0, 52.0)
			me.place(Transform3D(Basis(Vector3.UP, 2.6), Game.arena.map.data.on_ground(here.x, here.z) + Vector3.UP * 0.6), Vector3.ZERO)
			await _secs(1.5)
			for i in 6:
				me.clamped = 4.0
				var b := me.global_basis
				var off: Array[Vector3] = [Vector3(2.4, 0.7, -2.2), Vector3(2.9, 0.5, -0.8), Vector3(0.8, 0.6, -3.2), Vector3(3.6, 1.6, -3.0), Vector3(1.9, 0.35, -1.5), Vector3(0.0, 2.4, 5.6)]
				var from := me.global_position + b * off[i]
				Game.cam.locked = true
				for j in 3:
					Game.cam.film(from, me.global_position + b * Vector3(0.3, 0.2, -0.6), 46.0, 0.0)
					await get_tree().process_frame
				await App.shot(OUT + "wheel_%02d.jpg" % i)
			watch = was2
			return
		_:
			boss.go(k, me)
	m = boss.move
	if m.kind == "roll":
		fixed = (m.at + m.pts[0]) * 0.5
	if secs == 0.0:
		secs = m.secs / m.tempo + 0.3
	boss._free = INF
	var n := int(App.opt("shots", "8"))
	for i in n:
		await _until(m.t0 + secs * (i + 0.5) / n)
		await App.shot(OUT + "%s_%02d.jpg" % [k, i])
	print("%-8s %.2f s, hurt the car by %.0f, he is at %s (%.0f over the ground), %d fps" % [k, secs, hp - me.hp, boss.pos.snapped(Vector3.ONE), boss.pos.y - Game.ground(boss.pos), Engine.get_frames_per_second()])
	await _until(m.t0 + secs + 0.2)


func _process(_dt: float) -> void:
	if boss == null or not is_instance_valid(boss):
		return
	if boss.awake and not App.has("drive") and me.alive and not boss.down:
		me.freeze = false
	if not watch:
		return
	var mid := boss.pos if fixed == Vector3.INF else fixed + Vector3.UP * 8.0
	var d := float(App.opt("dist", "52"))
	var a := float(App.opt("side", "0.7"))
	var from := mid + Vector3(sin(a) * d, 0.0, cos(a) * d)
	from.y = Game.ground(from) + float(App.opt("height", "10"))
	Game.cam.locked = true
	Game.cam.film(from, mid + Vector3.DOWN * (6.0 if fixed == Vector3.INF else 2.0), float(App.opt("fov", "62")), 0.0)


func _until(t: float) -> void:
	while Net.now() < t:
		await get_tree().process_frame


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
