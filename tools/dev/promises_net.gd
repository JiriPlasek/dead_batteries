extends Node
## Mr Drippy and the Garden Sprinkler between computers: everybody's own machine has to heal their car. promises.gd does the
## rest on one. Started three times by promises_net.sh: the host, the van, and a friend of both.
##   --role=host|client --name=host|van|friend --port=27200

const SECS := 30.0

var who := ""
var bad := 0
var ticks := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	who = App.opt("name", "host")
	Profile.data["name"] = who
	Profile.data["car"] = "mr_drippy" if who == "van" else "repo"
	Net.join_failed.connect(func(why: String) -> void:
		print(who, " JOIN FAILED ", why)
		get_tree().quit(1))
	var port := int(App.opt("port", "27200"))
	var host := App.opt("role", "host") == "host"
	if host:
		Net.host(true, port)
		while Net.humans() < 3:
			await get_tree().process_frame
		await _secs(0.5)
		Game.run.start(0)
		while Game.run.phase in [Run.P.PLACE, Run.P.INTRO, Run.P.IDLE]:
			await get_tree().process_frame
	else:
		Net.join("127.0.0.1", port)
		await Net.joined
	while Game.my_car() == null or Game.run.phase == Run.P.PLACE:
		await _secs(0.3)
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
	Game.driver.car = null
	if host:
		while Game.cars.alive_cars().size() < 3:
			await _secs(0.3)
		Game.run._go(Run.P.WAVE, 1, 900.0)
		Game.run.set_physics_process(false)
		ticks = true
		Game.horde.wipe()
		await _secs(0.5)
		await _crowd(9)
		Game.run._go(Run.P.WAVE, 2, 900.0)
	await _wave(2)
	# Everybody in the light.
	var c := Game.my_car()
	await _park(c, 7.0 * Net.my_slot)
	var got := await _gain(c, SECS)
	if who == "van":
		_ok(got > 2.0 and got < 5.5, "the van heals itself a little: +%.1f%% in %.0f s" % [got, SECS])
	else:
		_ok(absf(got - 10.0) < 1.6, "a friend in its light: +%.1f%% in %.0f s, the card says 10%%" % [got, SECS])
	if host:
		await _secs(3.0)
		Game.run._go(Run.P.WAVE, 3, 900.0)
	await _wave(3)
	# The van is a long way off now, and the host has the sprinkler.
	await _park(c, 70.0 if who == "van" else 7.0 * Net.my_slot)
	if host:
		c.build.items["sprinkler"] = 1
		Game.cars.tell_build(0)
		await _secs(2.0)
	else:
		await _secs(2.0)
	c.hp = c.max_hp() * 0.5
	var had := c.hp
	if host:
		for n in 3:
			for f in await _crowd(10):
				Game.horde.hit(f, 15000.0, 0, Vector3.UP, 1.0, 0)
			await _secs(0.5)
	else:
		await _secs(7.0)
	await _secs(2.0)
	var wet := c.hp - had
	if who == "van":
		_ok(wet < c.max_hp() * 0.025, "too far away to get wet: %+.1f" % wet)
	else:
		_ok(wet >= 9.0 and wet <= 11.0, "thirty of the host's kills: %+.1f, the card says 10" % wet)
	print("%s PROMISES %s" % [who, "all good" if bad == 0 else "%d PROBLEMS" % bad])
	await _secs(6.0 if host else 0.5)
	get_tree().quit(1 if bad else 0)


func _ok(good: bool, what: String) -> void:
	print("  %s %s: %s" % ["ok  " if good else "BAD ", who, what])
	if not good:
		bad += 1


func _secs(t: float) -> void:
	await get_tree().create_timer(t).timeout


func _wave(n: int) -> void:
	while Game.run.wave != n or Game.run.phase != Run.P.WAVE:
		await get_tree().process_frame
	await _secs(0.5)


func _park(c: Car, off: float) -> void:
	c.control.clear()
	c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(-20.0 + off, 30.0) + Vector3.UP * 0.6), Vector3.ZERO)
	c.safe = 99.0
	await _secs(2.0)


func _gain(c: Car, secs: float) -> float:
	# From one helping to the same one later, whenever this machine got here.
	while fmod(Net.now(), Habits.EVERY) < 1.0 or fmod(Net.now(), Habits.EVERY) > 2.0:
		await get_tree().process_frame
	c.hp = c.max_hp() * 0.5
	var had := c.hp
	await _secs(secs)
	return (c.hp - had) / c.max_hp() * 100.0


func _crowd(n: int) -> Array[Foe]:
	var out: Array[Foe] = []
	while out.size() < n:
		var p := Game.horde.spot_near(Vector3(-20, 0, 30), 130.0, 180.0)
		if p.is_finite():
			out.append(Game.horde.spawn("shambler", p, false))
		await get_tree().physics_frame
	await _secs(0.5)
	return out


## The host's run stands still, so that nobody else comes. What it would do for the cars is done here.
func _physics_process(dt: float) -> void:
	var c := Game.my_car()
	if c:
		c.safe = 99.0
	if not ticks:
		return
	Game.run.nerve.watch(dt)
	Game.run.habits.watch()
	for f in Game.horde.list:
		f.stuck = 1.0
