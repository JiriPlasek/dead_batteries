extends Node
## One player of a networked test game.  --role=host|client --port=27200 --humans=2 --bots=0 --secs=40 --name=A [--shots=1] [--late=8] [--quit=20] [--wave=2]

var role := ""
var who := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	who = App.opt("name", role)
	Profile.data["name"] = who
	Profile.data["car"] = App.opt("car", ["repo", "widowmaker", "fat_tony", "mr_drippy"].pick_random())
	Net.join_failed.connect(func(why: String) -> void:
		print(who, " JOIN FAILED ", why)
		get_tree().quit(1))
	Net.session_ended.connect(func(why: String) -> void: print(who, " SESSION ENDED ", why))
	Net.player_joined.connect(func(s: int) -> void: print(who, " sees join ", s))
	Net.player_left.connect(func(s: int, n: String) -> void: print(who, " sees leave ", s, " ", n))
	Game.run.phase_changed.connect(func(p: int) -> void: print(who, " phase ", p, " wave ", Game.run.wave, " left %.1f" % Game.run.left()))
	Game.cars.went_down.connect(func(s: int, c: String) -> void: print(who, " sees down ", s, " ", c))
	Game.cars.came_back.connect(func(s: int) -> void: print(who, " sees back ", s))
	var port := int(App.opt("port", "27200"))
	if role == "host":
		var e := Net.host(true, port)
		print("host ", error_string(e))
		for i in int(App.opt("bots", "0")):
			Net.add_bot()
		while Net.humans() < int(App.opt("humans", "2")):
			await get_tree().process_frame
		await get_tree().create_timer(0.5).timeout
		Game.run.start(0)
		if App.has("wave"):
			Game.run._go(Run.P.WAVE, int(App.opt("wave")), 60.0)
	else:
		await get_tree().create_timer(float(App.opt("late", "1"))).timeout
		Net.join("127.0.0.1", port)
		await Net.joined
		print(who, " joined as ", Net.my_slot)
	while Game.my_car() == null:
		await get_tree().process_frame
	var me := Game.my_car()
	var b := BotDriver.new()
	b.car = me
	me.add_child(b)
	Game.driver.car = null
	var hits: Dictionary[int, Array] = {}
	Game.horde.struck.connect(func(f: Foe, d: float, _fl: int, slot: int) -> void:
		if not hits.has(slot):
			hits[slot] = [0, 0.0]
		hits[slot][0] += 1
		hits[slot][1] += d)
	var fire_t := 0.0
	var last_t := 0.0
	var foe_t := 0.0
	var t0 := Time.get_ticks_msec()
	var next := (floorf(Net.now() / 5.0) + 2.0) * 5.0         # By the shared clock, so that all copies report at the same moment.
	var shot := 4.0
	var n := 0
	while true:
		await get_tree().process_frame
		var t := (Time.get_ticks_msec() - t0) * 0.001
		if is_instance_valid(me):
			fire_t += (t - last_t) if me.control.fire else 0.0
			foe_t += (t - last_t) if b.foe and is_instance_valid(b.foe) and b.foe.alive else 0.0
		last_t = t
		if Net.now() > next:
			print("%s SYNC %d ph %d w %d foes %d coins %d money %s cars %s" % [who, roundi(next), Game.run.phase, Game.run.wave, Game.horde.count(), Game.loot.drops.size(),
				",".join(Game.cars.all.keys().map(func(k: int) -> String: return "%d=%d" % [k, Game.run.money_of(k)])),
				" ".join(Game.cars.all.values().map(func(c: Car) -> String: return "%d:%.1f:%.1f:%.1f:%d:%d" % [c.slot, c.global_position.x, c.global_position.y, c.global_position.z, roundi(c.hp), int(c.alive)]))])
			next += 5.0
			var s := ""
			for k: int in Game.cars.all:
				var c := Game.cars.all[k]
				s += " %d:(%.0f,%.0f,%.0f)%s hp%.0f" % [k, c.global_position.x, c.global_position.y, c.global_position.z, "" if c.alive else "DOWN", c.hp]
			print("%s hits %s  firing %.1f s, has a foe %.1f s of %.1f, fps %d" % [who, hits, fire_t, foe_t, t, Engine.get_frames_per_second()])
			print("%s now %.1f ph %d w %d foes %d kills %d $%d ping %d coins %d |%s" % [who, Net.now(), Game.run.phase, Game.run.wave, Game.horde.count(), Game.run.score(Net.my_slot).kills if Net.my_slot >= 0 else -1,
				Game.run.money_of(Net.my_slot), Net.me().ping_ms if Net.me() else -1, Game.loot.drops.size(), s])
		if is_instance_valid(me) and Game.run.phase != Run.P.IDLE:
			var v := me.linear_velocity
			if Vector2(v.x, v.z).length() > 4.0:
				Game.cam.yaw = lerp_angle(Game.cam.yaw, atan2(-v.x, -v.z), 0.04)
		if App.has("shots") and t > shot:
			shot += 5.0
			await App.shot("C:/github/personal/dead_batteries/shots/dev/net_%s_%d.jpg" % [who, n])
			n += 1
		if App.has("quit") and t > float(App.opt("quit")):
			print(who, " quits on purpose")
			get_tree().quit()
			return
		if t > float(App.opt("secs", "30")):
			break
	print(who, " done, kills ", Game.run.scores.keys().map(func(k: int) -> String: return "%d:%d" % [k, Game.run.score(k).kills]))
	get_tree().quit()
