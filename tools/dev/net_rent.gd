extends Node
## The Landlord between two computers: is a guest where he is, are the rings, the light and the red carpet the same for both, is
## the guest hurt by what it sees and by nothing else, and what about somebody who sits down in the middle of it? Started twice
## by net_rent.sh; both write down what they see four times a second, and net_rent.py puts the two side by side.
##   --role=host|guest --port=27200 --part=whole|late --cue=<a file the host says in what comes next>

const GRID := 0.25

var _cue_file := App.opt("cue", "user://net_rent_cue.txt")
var role := ""
var part := ""
var boss: Landlord
var _next := 0.0
var _hurt: Dictionary[String, int] = {}
var _stay := 0.0
var _scene := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	part = App.opt("part", "whole")
	Profile.data["name"] = role
	Profile.data["car"] = "repo"
	# His two pieces are still being made. Two others under their names will do, for as long as this runs.
	for i in 2:
		Sfx._music_defs["landlord_%d" % (i + 1)] = (Sfx._music_defs["dustin_%d" % (i + 1)] as Dictionary).duplicate(true)
	Net.join_failed.connect(func(why: String) -> void:
		print("BAD join failed ", why)
		get_tree().quit(1))
	Game.cars.hurt_by.connect(_hurts)
	if role == "host":
		await _host()
	elif part == "whole":
		await _joins()
		while Net.online and _cue() != "over":
			await _secs(0.2)
	else:
		await _comes_and_goes()
	print("DONE ", role, " ", JSON.stringify(_hurt))
	get_tree().quit()


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _cue() -> String:
	return FileAccess.get_file_as_string(_cue_file) if FileAccess.file_exists(_cue_file) else ""


func _give(what: String) -> void:
	var f := FileAccess.open(_cue_file, FileAccess.WRITE)
	f.store_string(what)


# --- What one sees ------------------------------------------------------------------------------------------------------------

func _process(_dt: float) -> void:
	boss = Game.boss as Landlord
	if boss == null or Game.run.phase != Run.P.BOSS or not boss.awake:
		_next = 0.0
		return
	for c: Car in Game.cars.all.values():
		if c.mine and c.alive:
			c.battery = 100.0
			c.safe = 0.0
			c.hp = c.full_hp()
	if role == "guest":
		_guest_drives()
	var now := Net.now()
	if _next == 0.0:
		_next = ceilf(now / GRID) * GRID
		print("FIRST ", JSON.stringify({"scene": _cue(), "u": snappedf(boss._since(now), 0.01), "waves": boss._waves.size(), "down": boss.down, "dead": boss.dead}))
	while now >= _next:
		_see(_next)
		_next += GRID


func _v(p: Vector3) -> Array:
	return [snappedf(p.x, 0.001), snappedf(p.y, 0.001), snappedf(p.z, 0.001)]


func _see(t: float) -> void:
	var m := boss.move
	var x := boss.pose_at(t)
	var o := {"t": t, "k": m.kind, "m": snappedf(m.t0, 0.001), "at": _v(x.origin), "up": _v(x.basis.y), "sting": snappedf(Boss.sting(), 0.001), "hp": snappedf(boss.share(), 0.01), "dead": boss.dead}
	if m.kind == "mow" and not boss._mow.way.pieces.is_empty():
		var c: Array = []
		for p in boss._mow.way.ahead(t, Mower.SHOWN, 8):
			c.append([snappedf(p.x, 0.001), snappedf(p.y, 0.001)])
		o["carpet"] = c
	var lost: Array = Array(boss._mow.lost)
	lost.sort()
	o["lost"] = lost
	var gone: Array = []
	for r in boss._mow.runaways:
		if t < r.t0 + r.far / Mower.RUNS - 0.05:
			gone.append([r.i, snappedf(r.place(t).x, 0.001), snappedf(r.place(t).y, 0.001)])
	o["gone"] = gone
	var rings := {}
	for b in boss._gas.bottles:
		if b.to != Vector3.INF and b.hits > t + 0.05:
			rings["%.3f/%d" % [b.of, b.i]] = _v(b.to) + [snappedf(b.hits, 0.001)]
	o["rings"] = rings
	var eyes: Array = []
	for k in boss._eyes.marks:
		eyes.append([k.slot, snappedf(k.spot.x, 0.001), snappedf(k.spot.z, 0.001), snappedf(m.t0 + Inspection.shot_at(m), 0.001)])
	o["eyes"] = eyes
	var stamps: Array = []
	for p: Landlord.Press in boss._presses + ([boss._press] if boss._press else []):
		if p.hits > t + 0.1:
			stamps.append([snappedf(p.hits, 0.001), snappedf(p.at.x, 0.001), snappedf(p.at.z, 0.001), p.says])
	stamps.sort()
	o["stamps"] = stamps
	if boss._score and not boss.dead:
		o["score"] = [boss._score.part, snappedf(boss._score.started, 0.001), snappedf(boss._score.change, 0.001) if boss._score.change < INF else -1.0]
	print("SEE ", JSON.stringify(o))


## Everybody only hurts their own car. What was there to see where it stood?
func _hurts(slot: int, dmg: float, _from: Vector3) -> void:
	if slot != Net.my_slot or boss == null:
		return
	var why := Game.cars.why
	var c := Game.my_car()
	if c == null:
		return
	_hurt[why] = _hurt.get(why, 0) + 1
	var now := Net.now()
	var at := Vector2(c.global_position.x, c.global_position.z)
	var fair := true
	var far := 0.0
	match why:
		"mower":
			far = at.distance_to(boss._mow.way.place(now)) - Mower.WIDE
			for r in boss._mow.runaways:
				if now > r.t0 - 0.05:
					far = minf(far, at.distance_to(r.place(now)) - Mower.RUNAWAY)
			fair = far < 1.5
		"gas":
			far = INF
			for b in boss._gas.bottles:
				if b.to != Vector3.INF and absf(b.hits - now) < 0.2:
					far = minf(far, at.distance_to(Vector2(b.to.x, b.to.z)) - GasBill.WIDE)
			fair = far < 1.0
		"inspection":
			var k := boss._eyes.on(slot)
			fair = k != null and k.seen
	print("HURT ", JSON.stringify({"t": snappedf(now, 0.01), "why": why, "dmg": roundi(dmg), "far": snappedf(far, 0.1), "fair": fair}))


# --- The guest ----------------------------------------------------------------------------------------------------------------

func _joins() -> void:
	Net.join("127.0.0.1", int(App.opt("port", "27200")))
	await Net.joined
	while Game.my_car() == null or Game.run.phase == Run.P.PLACE:
		await get_tree().process_frame
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
		if not Net.online or _cue().begins_with("off") or _cue() == "over":
			return
	Game.driver.car = null
	Game.my_car().control.clear()
	print("SEATED ", _cue())


func _comes_and_goes() -> void:
	while _cue() != "over":
		var c := _cue()
		if not c.begins_with("on ") or c == _scene:
			await get_tree().process_frame
			continue
		_scene = c
		await _joins()
		while _cue() == c:
			await get_tree().process_frame
		Game.main.go_home("")
		await _secs(1.0)


## It gets in the way, where it can be seen and where he is going to be.
func _guest_drives() -> void:
	var c := Game.my_car()
	if c == null or not c.alive:
		return
	c.control.clear()
	var now := Net.now()
	if now < _stay:
		return
	if boss.move.kind == "mow" and boss._since(now) > Mower.UP + 1.0 and not boss._mow.way.pieces.is_empty():
		_stay = now + 3.0
		var w := boss._mow.way.place(now + 1.2)
		_put(c, Vector3(w.x, 0.0, w.y))
	elif boss.move.kind == "cruise":
		_stay = now + 5.0
		for i in 400:
			var p := boss.pos + Vector3(randf_range(25.0, 60.0), 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
			var flow := Game.arena.map.flow
			if Game.arena.map.data.inside(p.x, p.z, 30.0) and flow.can_stand(p.x, p.z) and flow.on_land(p.x, p.z) and not Game.arena.map.data.is_blocked(p.x, p.z):
				_put(c, p)
				break


func _put(c: Car, at: Vector3) -> void:
	c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(at.x, at.z) + Vector3.UP * 0.6), Vector3.ZERO)


# --- The host -----------------------------------------------------------------------------------------------------------------

func _host() -> void:
	_give("wait")
	Net.host(true, int(App.opt("port", "27200")))
	while part == "whole" and Net.humans() < 2:
		await get_tree().process_frame
	await _secs(0.5)
	Game.run.start(1)
	while Game.my_car() == null or Game.run.phase in [Run.P.PLACE, Run.P.INTRO, Run.P.IDLE]:
		await get_tree().process_frame
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
	Game.driver.car = null
	Game.run.stage = 1
	Game.horde.calm = true
	Game.horde.wipe()
	Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().process_frame
	boss = Game.boss as Landlord
	boss._free = INF
	boss._pest = INF
	Game.run.set_physics_process(false)
	await _secs(1.0)
	if part == "whole":
		await _whole()
	else:
		await _late()
	_give("over")
	await _secs(1.5)


func _them() -> Car:
	for c: Car in Game.cars.all.values():
		if not c.mine and c.alive:
			return c
	return Game.my_car()


func _until(u: float) -> void:
	var m := boss.move
	while boss.move == m and boss._since(Net.now()) < u:
		await get_tree().process_frame


## He looks at somebody as soon as there is something to hide behind.
func _looks(c: Car) -> bool:
	for i in 120:
		if boss.move.kind == "cruise" and is_instance_valid(c) and boss.inspect([c]):
			return true
		if c.mine and i % 20 == 19:
			_put(c, _somewhere())
		await _secs(0.25)
	return false


func _somewhere() -> Vector3:
	for i in 400:
		var p := boss.pos + Vector3(randf_range(25.0, 60.0), 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
		var flow := Game.arena.map.flow
		if Game.arena.map.data.inside(p.x, p.z, 30.0) and flow.can_stand(p.x, p.z) and flow.on_land(p.x, p.z) and not Game.arena.map.data.is_blocked(p.x, p.z):
			return p
	return boss.pos


func _cruise() -> void:
	boss._free = INF
	boss._do("cruise", 1.0)
	boss._free = INF


func _falls() -> void:
	while boss.move.kind != "fall":
		boss._come_down()
		boss._free = INF
		await _secs(0.3)
		while boss.move.kind == "glide" and boss._since(Net.now()) < boss.move.secs:
			await get_tree().process_frame


func _spins(left: float) -> void:
	boss.hp = boss.max_hp * left
	boss.go("mow", _them())
	boss._free = INF


func _runs_down() -> void:
	while boss.move.kind == "mow":
		boss._top.spin = minf(boss._top.spin, 0.4)
		await get_tree().process_frame


func _whole() -> void:
	boss.go("gas", _them())
	boss._free = INF
	await _until(boss.move.secs + 1.0)
	_cruise()
	if not await _looks(_them()):
		print("BAD he never looked at anybody")
	boss._free = INF
	await _until(boss.move.secs)
	_cruise()
	boss.hp = boss.max_hp * 0.9
	boss.go("stamp", _them())
	boss._free = INF
	await _until(boss.move.secs)
	await _falls()
	await _until(boss.move.secs)
	await _spins(0.15)
	await _until(12.0)
	await _runs_down()
	await _until(3.0)
	await _spins(0.15)
	await _until(6.0)
	boss.hp = 0.0
	boss._check()
	await _secs(4.0)


## One after the other: it begins, somebody sits down, looks at it for a while and goes again.
func _late() -> void:
	var c := Game.my_car()
	_put(c, _somewhere())
	# The first time somebody comes in everything has to come from the disk, and he is done with that one before they are there.
	boss.hp = boss.max_hp * 0.6
	boss.go("stamp", c)
	boss._free = INF
	await _until(1.0)
	await _guest("stamp", 7.0)
	_cruise()
	boss.hp = boss.max_hp * 0.6
	boss.go("stamp", c)
	boss._free = INF
	await _until(1.0)
	await _guest("stamp again", 5.0)
	_cruise()
	boss.go("gas", c)
	boss._free = INF
	await _until(2.4)
	await _guest("gas", 5.0)
	_cruise()
	if not await _looks(c):
		print("BAD he never looked at anybody")
	boss._free = INF
	await _until(boss.move.num + 0.1)
	await _guest("inspection", 5.0)
	_cruise()
	await _falls()
	await _until(Landlord.DROP - 0.1)
	await _guest("crash", 5.0)
	await _spins(0.15)
	await _until(6.0)
	await _guest("top", 8.0)
	await _runs_down()
	await _until(Mower.DOWN + 0.3)
	await _guest("dizzy", 4.0)
	await _spins(0.15)
	await _until(5.0)
	boss.hp = 0.0
	boss._check()
	await _until(0.3)
	await _guest("dead", 4.0)


func _guest(scene: String, secs: float) -> void:
	_give("on " + scene)
	var t := Net.now()
	while Net.humans() < 2 and Net.now() < t + 20.0:
		await get_tree().process_frame
	if Net.humans() < 2:
		print("BAD nobody comes: ", scene)
		_give("over")
		get_tree().quit(1)
		return
	print("CAME ", scene, " after ", snappedf(Net.now() - t, 0.01), " s, ", boss.move.kind, " ", snappedf(boss._since(Net.now()), 0.01))
	await _secs(secs)
	_give("off " + scene)
	while Net.humans() > 1 and Net.now() < t + 60.0:
		await get_tree().process_frame
	await _secs(0.5)
