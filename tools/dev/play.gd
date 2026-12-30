extends Node
## Plays a real run with a bot at the wheel and photographs it.
##   --secs=60 --every=6 --bots=0 --act=0 --wave=0 --car=repo --hud=1 --gun=saw_launcher:3 --item=airbag --name=play --god=1

var _gpu := 0.0
var _frames := 0
var _worst := 0.0
var _cpu := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "4")))
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("bots", "0")):
		Net.add_bot()
	var t0 := Time.get_ticks_msec()
	Game.run.start(int(App.opt("act", "0")))
	print("run started in %d ms" % (Time.get_ticks_msec() - t0))
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
	Game.hud.visible = App.opt("hud", "1") == "1"
	if App.has("gun"):
		for g in App.opt("gun").split(","):
			var id := g.get_slice(":", 0)
			for k in int(g.get_slice(":", 1)) if g.contains(":") else 1:
				me.build.add_gun(id, me.build.slot_for_gun(id))
	if App.has("item"):
		for g in App.opt("item").split(","):
			me.build.add_item(g)
	Game.cars.builds[Net.my_slot] = me.build
	Game.cars.tell_build(Net.my_slot)
	if App.has("wave"):
		Game.run._go(Run.P.WAVE, int(App.opt("wave")), 75.0)
	var secs := float(App.opt("secs", "40"))
	var every := float(App.opt("every", "5"))
	var next := every
	var n := 0
	var t := 0.0
	var last := Time.get_ticks_usec()
	var log_t := 0.0
	while t < secs:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		var dt := (now - last) * 0.000001
		last = now
		t += dt
		if App.opt("god", "0") == "1" and me and me.alive:
			me.hp = maxf(me.hp, me.max_hp() * 0.5)
		if t > 3.0:
			_frames += 1
			_gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
			_cpu += dt * 1000.0
			_worst = maxf(_worst, dt * 1000.0)
		# The camera looks where the bot is going.
		var c := Game.cam
		if me and is_instance_valid(me):
			var v := me.linear_velocity
			if Vector2(v.x, v.z).length() > 4.0:
				c.yaw = lerp_angle(c.yaw, atan2(-v.x, -v.z), 1.0 - exp(-2.0 * dt))
			c.pitch = lerpf(c.pitch, -0.14, 1.0 - exp(-2.0 * dt))
		log_t += dt
		if log_t > 5.0:
			log_t = 0.0
			var coins := 0
			var near := 1e9
			for d: Loot.Drop in Game.loot.drops.values():
				if d.kind == Loot.Kind.COIN:
					coins += 1
					near = minf(near, d.pos.distance_to(me.global_position))
			print("coins %d nearest %.1f others %d" % [coins, near, Game.loot.drops.size() - coins])
			print("t %5.1f phase %d wave %d foes %3d kills %3d money %4d hp %5.1f y %5.1f speed %4.1f fps %d draws %d" % [t, Game.run.phase, Game.run.wave, Game.horde.count(),
				Game.run.score(0).kills, Game.run.money_of(0), me.hp if is_instance_valid(me) else -1.0, me.global_position.y, me.speed_total(), Engine.get_frames_per_second(),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
		if t > next:
			next += every
			await App.shot("C:/github/personal/dead_batteries/shots/dev/%s_%02d.jpg" % [App.opt("name", "play"), n])
			n += 1
			last = Time.get_ticks_usec()
	print("avg frame %.1f ms, gpu %.1f ms, worst %.1f ms over %d frames" % [_cpu / maxf(_frames, 1), _gpu / maxf(_frames, 1), _worst, _frames])
	get_tree().quit()
