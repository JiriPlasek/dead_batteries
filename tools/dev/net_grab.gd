extends Node
## Is a wave as hard for a guest as for the host? Everybody parks in the middle of it: who gets grabbed, how much does it hurt,
## and does a flip shake them off? Several copies of this play together, see net_grab.sh.
##   --role=host|client --port=27200 --humans=3 --name=A --act=0 --wave=3 --secs=40

var role := ""
var who := ""
var hurt: Dictionary[String, float] = {}
var bites := 0
var flips := 0
var most := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	who = App.opt("name", role)
	Profile.data["name"] = who
	Profile.data["car"] = App.opt("car", "repo")
	Net.join_failed.connect(func(why: String) -> void:
		print(who, " JOIN FAILED ", why)
		get_tree().quit(1))
	Net.session_ended.connect(func(why: String) -> void: print(who, " SESSION ENDED ", why))
	Game.cars.hurt_by.connect(func(slot: int, much: float, _from: Vector3) -> void:
		if slot == Net.my_slot:
			hurt[Game.cars.why] = hurt.get(Game.cars.why, 0.0) + much
			bites += 1
			Game.my_car().hp = Game.my_car().max_hp())
	var port := int(App.opt("port", "27200"))
	var secs := float(App.opt("secs", "40"))
	var act := int(App.opt("act", "0"))
	if role == "host":
		print("host ", error_string(Net.host(true, port)))
		while Net.humans() < int(App.opt("humans", "3")):
			await get_tree().process_frame
		await get_tree().create_timer(0.5).timeout
		Game.run.start(act)
		while Game.run.phase in [Run.P.PLACE, Run.P.INTRO, Run.P.IDLE]:
			await get_tree().process_frame
		Game.run.stage = act                    # As if they had played the acts before it.
		Game.run._go(Run.P.WAVE, act * 4 + int(App.opt("wave", "3")), secs)
	else:
		Net.join("127.0.0.1", port)
		await Net.joined
		print(who, " joined as ", Net.my_slot)
	Game.run.stage = act
	while Game.my_car() == null or Game.run.phase != Run.P.WAVE or Game.run.wave < act * 4 + 1:
		await get_tree().create_timer(0.4).timeout
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
	Game.driver.car = null
	var c := Game.my_car()
	c.control.clear()
	# In a row, thirty metres apart, so that everybody has their own crowd.
	var at := Vector3(clampf(c.global_position.x, -120.0, 60.0) + 30.0 * Net.my_slot, 0, c.global_position.z)
	c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(at.x, at.z) + Vector3.UP * 1.2), Vector3.ZERO)
	var t0 := Net.now()
	var next := t0 + 4.0
	var seen := 0
	var was := c.global_position
	var told := 0.0
	while Net.now() < t0 + secs - 4.0 and Net.online:
		await get_tree().physics_frame
		if not is_instance_valid(c):
			print("%s GRAB lost the car at %.1f, it was at %s (%s)" % [who, Net.now() - t0, was.round(), Game.cars.why])
			break
		if Net.now() > told:
			told = Net.now() + 1.0
			print("%s AT %.1f %s hp %d" % [who, Net.now() - t0, c.global_position.round(), roundi(c.hp)])
		was = c.global_position
		most = maxi(most, c.riders.size())
		if c.riders.size() > 0 and seen == 0:
			seen = Engine.get_physics_frames()
			print("%s GRABBED at %.1f by %s" % [who, Net.now() - t0, c.riders[0].def.id])
		# Three seconds of it, then a somersault.
		if seen > 0 and Engine.get_physics_frames() - seen > 360:
			var had := c.riders.size()
			flips += 1
			c.control.jump = true
			c.control.jump_pressed = true
			await _ticks(12)
			c.control.jump = false
			await _ticks(6)
			c.control.pitch = -1.0
			c.control.throttle = 1.0
			c.control.jump = true
			c.control.jump_pressed = true
			await _ticks(10)
			c.control.clear()
			await _ticks(60)
			print("%s FLIP %d: %d on the car before, %d after" % [who, flips, had, c.riders.size()])
			await _ticks(60)
			seen = 0
		if Net.now() > next:
			next += 6.0
			var h := Game.horde
			print("%s GRAB %d|hp %.3f|hits %.3f|calm %s|foes %d|on me %d" % [who, roundi(Net.now() - t0), h.hp_scale, h.dmg_scale, h.calm, h.count(), c.riders.size()])
	var sum := 0.0
	var line: Array[String] = []
	for k in hurt:
		sum += hurt[k]
		line.append("%s %d" % [k, roundi(hurt[k])])
	print("%s HURT %d in %d hits, at most %d on the car: %s" % [who, roundi(sum), bites, most, ", ".join(line)])
	while Game.run.phase == Run.P.WAVE and Net.online:
		await get_tree().process_frame
	await get_tree().create_timer(1.0).timeout
	var pts: Array[String] = []
	for s in 8:
		if Game.run.scores.has(s):
			pts.append("%d: %d kills %d damage" % [s, Game.run.scores[s].kills, roundi(Game.run.scores[s].dmg)])
	print("%s in the shop: calm %s, %s" % [who, Game.horde.calm, "; ".join(pts)])
	if role == "host":
		await get_tree().create_timer(3.0).timeout
	print(who, " done")
	get_tree().quit()


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame
