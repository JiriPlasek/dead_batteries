extends Node
## What each of the Landlord's moves costs a car that stands still, drives straight on, goes in circles, swerves, or is driven by a bot.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 900 tools/dev/toll.gd [--what=guns,stamp,...] [--how=stand,line,circle,swerve,bot] [--times=4] [--people=1]
var boss: Landlord
var me: Car
var bot: BotDriver
var how := ""
var cost := 0.0
var hits := 0
var _t := 0.0
var _turn := 1.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "3")))
	Net.by_steps = true
	Profile.data["car"] = "repo"
	Net.host(false)
	for i in int(App.opt("people", "1")) - 1:
		Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	Game.driver.car = null
	me = Game.my_car()
	boss = Game.boss as Landlord
	Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().physics_frame
	Game.horde.calm = true
	Game.horde.wipe()
	boss._free = INF
	Game.cars.hurt_by.connect(func(slot: int, amount: float, _from: Vector3) -> void:
		if slot == me.slot:
			cost += amount
			hits += 1)
	var times := int(App.opt("times", "4"))
	var ways := App.opt("how", "stand,line,circle,swerve,bot").split(",")
	print("damage scale %.2f, health %.0f. What one go of it costs (and in how many hits):" % [Game.horde.dmg_scale, me.max_hp()])
	var head := "%-10s" % ""
	for w in ways:
		head += "%14s" % w
	print(head)
	for k: String in App.opt("what", "cruise,guns,carousel,beam,stamp,mail,doors,fall,thump,roll,post").split(","):
		var line := "%-10s" % k
		for w in ways:
			cost = 0.0
			hits = 0
			for i in times:
				await _once(k, w)
			line += "%8.0f (%3.1f)" % [cost / times, float(hits) / times]
		print(line)
	get_tree().quit()


func _once(k: String, w: String) -> void:
	how = w
	_t = randf() * 10.0
	Game.horde.wipe()
	if not me.alive:
		Game.cars.revive(me.slot, 1.0)
	if boss.down and k not in ["thump", "roll", "post", "rest"]:
		return
	var a := randf() * TAU
	var at := boss.pos + Vector3(cos(a), 0.0, sin(a)) * randf_range(20.0, 34.0)
	at = Vector3(clampf(at.x, -180.0, 180.0), 0.0, clampf(at.z, -180.0, 180.0))
	var md := Game.arena.map.data
	me.place(Transform3D(Basis(Vector3.UP, randf() * TAU), md.on_ground(at.x, at.z) + Vector3.UP), Vector3.ZERO)
	if w == "bot" and bot == null:
		bot = BotDriver.new()
		bot.car = me
		add_child(bot)
	elif w != "bot" and bot:
		bot.free()
		bot = null
	for i in 90:
		await get_tree().physics_frame
	if k == "fall":
		boss._come_down()
		while boss.move.kind == "glide" and boss._t < boss.move.secs:
			await get_tree().physics_frame
		if boss.move.kind == "glide":
			boss._come_down()
	else:
		boss.go(k, me)
	boss._free = INF
	var m := boss.move
	var until := m.t0 + m.secs / m.tempo + 1.5
	while Net.now() < until:
		Game.cars.heal(me.slot, 9999.0)
		if not me.alive:
			Game.cars.revive(me.slot, 1.0)
		await get_tree().physics_frame


func _physics_process(dt: float) -> void:
	if me == null or how in ["", "bot"]:
		return
	_t += dt
	me.control.boost = false
	me.control.jump = false
	me.control.throttle = 0.0 if how == "stand" else 1.0
	match how:
		"stand", "line":
			me.control.steer = 0.0
		"circle":
			me.control.steer = 0.5
		"swerve":
			if fmod(_t, 1.1) < dt:
				_turn = -_turn if randf() < 0.8 else _turn
			me.control.steer = _turn * 0.8
			me.control.boost = fmod(_t, 4.0) < 0.8
	# Whoever drives straight on turns round before the edge of the table.
	if how == "line" and maxf(absf(me.global_position.x), absf(me.global_position.z)) > 170.0 and me.global_position.dot(me.linear_velocity) > 0.0:
		me.control.steer = 1.0


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
