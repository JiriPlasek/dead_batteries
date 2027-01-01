extends Node
## What hurts whom, in numbers: walls at speed, driving into people, the rules of the house, and whether guns and items do
## what their cards say.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 200 tools/dev/hurts.gd
## GUARDS car/car.gd arena/cars.gd run/house_rules.gd run/build.gd core/content.gd weapons/ :: -t 200
var bad := 0
var wall: StaticBody3D
const AT := Vector3(-40.0, 0.0, 60.0)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.by_steps = true
	Game.arena.open(0)
	Net.host(false)
	Game.run.start(0)
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO:
		await get_tree().process_frame
	# Nothing moves and nobody comes unless this says so.
	Game.run.set_physics_process(false)
	Game.run.set_process(false)
	await _walls()
	await _people()
	await _rules()
	await _promises()
	print("HURTS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _ok(good: bool, what: String) -> void:
	print("  ", "ok   " if good else "BAD  ", what)
	bad += int(not good)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


## A stretch in the air, high above everything, so that no hill has a say in it.
func _hit_wall(speed: float, angle := 0.0, hp := -1.0) -> float:
	var c := Game.my_car()
	var up := Vector3(0, 60, 0)
	if wall == null:
		wall = StaticBody3D.new()
		wall.collision_layer = 1
		var s := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = Vector3(60, 40, 4)
		s.shape = b
		wall.add_child(s)
		Game.arena.add_child(wall)
		wall.global_position = AT + up
	c.refresh(true)
	if hp > 0.0:
		c.hp = hp
	c.safe = 0.0
	c.crash_at = 0.0
	var had := c.hp
	var dir := Vector3(0, 0, -1).rotated(Vector3.UP, angle)
	c.place(Transform3D(Basis(Vector3.UP, angle), AT + up - dir * (6.0 + speed * 0.1)), dir * speed)
	await _frames(60)
	var lost := had - c.hp
	c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z + 40.0) + Vector3.UP * 1.5))
	await _frames(20)
	return lost


func _walls() -> void:
	print("-- walls")
	Game.driver.car = null
	var c := Game.my_car()
	var most := c.max_hp()
	for kmh: float in [60.0, 95.0, 105.0, 130.0, 160.0, 198.0]:
		var lost := await _hit_wall(kmh / 3.6)
		print("     %3.0f km/h straight on: %.1f of %.0f health (%.1f %%)" % [kmh, lost, most, lost / most * 100.0])
		if kmh < 100.0:
			_ok(is_zero_approx(lost), "nothing below 100 km/h")
		else:
			_ok(lost / most > 0.01 and lost / most < 0.055, "a little")
	_ok(await _hit_wall(198.0 / 3.6, 1.45) < 0.1, "scraping along costs nothing")
	c = Game.my_car()
	await _hit_wall(198.0 / 3.6, 0.0, 3.0)
	_ok(c.alive and c.hp >= 1.0, "a wall never finishes a car off (%.1f left)" % c.hp)
	wall.queue_free()
	wall = null


## How fast somebody has to be driven into to fall over, wave by wave.
func _people() -> void:
	print("-- driving into people (The Repo, nothing bought)")
	var c := Game.my_car()
	for w: int in [0, 3]:
		Director.tune(w, 1)
		for e in Content.enemy_list:
			if e.act != 0 or not HordeView.has_look(e):
				continue
			var hp := e.hp * Game.horde.hp_scale
			var line := "     wave %d %-10s %5.0f health, dead at" % [w + 1, e.id, hp]
			for how: Array in [["", 1.0, 0.0], ["  flipping", 1.0, Horde.FLIP_HIT]]:
				var need := maxf(0.0, hp - float(how[2]) * c.build.flip) / (Horde.RAM * c.build.ram * sqrt(c.def.mass))
				line += " %4.0f km/h%s" % [sqrt(need) * 3.6, how[0]]
			print(line)


func _rules() -> void:
	print("-- the rules of the house")
	var c := Game.my_car()
	var at: Vector3 = Game.arena.map.data.on_ground(AT.x, AT.z)
	Director.tune(0, 1)
	c.refresh(true)
	var was: Dictionary[String, float] = await _measure(c, at)
	HouseRules.now = {"foe_hp": 150, "foe_dmg": 200, "hp": 125, "dmg": 50}
	Director.tune(0, 1)
	c.refresh(true)
	var now: Dictionary[String, float] = await _measure(c, at)
	print("     before ", was, "\n     after  ", now)
	_ok(is_equal_approx(now["foe"] / was["foe"], 1.5), "enemies have half as much again")
	_ok(is_equal_approx(now["car"] / was["car"], 1.25), "the car takes a quarter more")
	_ok(absf(now["hit"] / was["hit"] - 0.5) < 0.01, "my hits do half")
	_ok(absf(now["bite"] / was["bite"] - 2.0) < 0.02, "theirs do double")
	_ok(is_equal_approx(now["boss"] / was["boss"], 1.5), "the boss has half as much again")
	HouseRules.now = {}
	Director.tune(0, 1)
	c.refresh(true)
	var again: Dictionary[String, float] = await _measure(c, at)
	_ok(absf(again["foe"] - was["foe"]) < 0.01 and absf(again["hit"] - was["hit"]) < 0.01, "and everything goes back")


func _some(n: int, at: Vector3, hp := 500.0) -> Array[Foe]:
	var out: Array[Foe] = []
	for i in n:
		var f := Game.horde.spawn("shambler", at + Vector3(i * 2.2, 0, 0))
		f.max_hp = hp
		f.hp = hp
		f.state = Foe.S.MOVE
		out.append(f)
	return out


func _with(items: Dictionary, guns: Array = []) -> void:
	var c := Game.my_car()
	c.build.items.clear()
	for k: String in items:
		c.build.items[k] = items[k]
	c.build.guns.resize(1)
	for g: Array in guns:
		var m := Build.Mount.new()
		m.id = g[0]
		m.mk = g[1]
		c.build.guns.append(m)
	Game.cars.tell_build(0)
	c = Game.my_car()
	c.build.crit = 0.0


func _promises() -> void:
	print("-- what the cards say")
	var at: Vector3 = Game.arena.map.data.on_ground(AT.x, AT.z)
	Game.horde.set_physics_process(false)          # Nobody walks, nothing goes out: only the sums.
	# Fire and bleeding
	var dps: Array[Vector2] = []
	for k: Dictionary in [{}, {"chemistry": 1}]:
		Game.horde.wipe()
		_with(k)
		var f := _some(1, at)[0]
		Arsenal.strike(0, f, 100.0, Foe.IGNITE | Foe.BLEED, Vector3.ZERO, 0.0)
		dps.append(Vector2(f.burn_dps, f.bleed_dps))
	_ok(is_equal_approx(dps[1].x / dps[0].x, 2.5) and is_equal_approx(dps[1].y / dps[0].y, 2.5), "Chemistry Set: fire %.0f to %.0f a second, bleeding %.0f to %.0f" % [dps[0].x, dps[1].x, dps[0].y, dps[1].y])
	# What jumps over
	for how: Array in [["chemistry set, on fire", {"chemistry": 1}, [], Foe.IGNITE, true, false], ["chemistry set, bleeding", {"chemistry": 1}, [], Foe.BLEED, false, true],
			["chemistry set, died in the glue", {"chemistry": 1}, [], Foe.STUCK | Foe.DOT, false, false], ["torch Mk V, on fire", {}, [["hairspray_torch", 5]], Foe.IGNITE, true, false],
			["torch Mk V, bleeding", {}, [["hairspray_torch", 5]], Foe.BLEED, false, false], ["torch Mk IV, on fire", {}, [["hairspray_torch", 4]], Foe.IGNITE, false, false]]:
		Game.horde.wipe()
		_with(how[1], how[2])
		var g := _some(2, at)
		Game.horde.set_physics_process(true)
		await _frames(2)                           # Until everybody knows who stands where.
		Game.horde.hit(g[0], 5.0, how[3], Vector3.UP, 0.0, 0)
		Game.horde.hit(g[0], 5000.0, Foe.DOT, Vector3.UP, 0.0, 0)
		await _frames(14)                          # Who died goes out fifteen times a second.
		Game.horde.set_physics_process(false)
		_ok((g[1].burn > 0.0) == bool(how[4]) and (g[1].bleed > 0.0) == bool(how[5]), "%s: the next one %s" % [how[0], "burns" if g[1].burn > 0.0 else ("bleeds" if g[1].bleed > 0.0 else "has nothing")])
	# Glue
	for mk: int in [1, 5]:
		Game.horde.wipe()
		_with({}, [["glue_gun", mk]])
		var f := _some(1, at)[0]
		Game.horde.hit(f, 1.0, Foe.STUCK | Foe.DOT, Vector3.ZERO, 0.0, 0)
		var had := f.hp
		Game.horde.hit(f, 100.0, 0, Vector3.ZERO, 0.0, 0)
		_ok(absf(had - f.hp - (130.0 if mk == 5 else 100.0)) < 0.1, "glue Mk %d: a hit of 100 does %.0f" % [mk, had - f.hp])
	# Frayed Wiring, with a lot of other things on the car
	Game.horde.wipe()
	_with({"frayed_wiring": 1, "adrenaline": 10})
	var three := _some(3, at)
	Arsenal.strike(0, three[0], 100.0, Foe.CRIT, Vector3.ZERO, 0.0)
	_ok(absf((500.0 - three[1].hp) / (500.0 - three[0].hp) - 0.5) < 0.01 and three[2].hp < 500.0, "Frayed Wiring: %.0f to the first, %.0f to the next two" % [500.0 - three[0].hp, 500.0 - three[1].hp])
	# Wasps
	Game.horde.set_physics_process(true)
	for mk: int in [4, 5]:
		Game.horde.wipe()
		_with({})
		await _frames(14)
		var victim := _some(1, at, 5.0)[0]
		await _frames(2)
		var g := Content.guns["wasp_nest"]
		Game.shots.shots.clear()
		Game.shots.launch("wasp", at + Vector3(0, 1.0, 3.0), Vector3(0, 0, -g.speed), 0, true, g, mk, 50.0, {"homing": 9.0, "life": 5.0, "size": 0.5, "child": 0})
		var most := 0
		for i in 60:
			await _frames(1)
			most = maxi(most, 0 if victim.alive else Game.shots.shots.size())
		_ok(not victim.alive and (most > 0) == (mk == 5), "wasp Mk %d: %s after a kill" % [mk, "another wasp" if most > 0 else "no wasp left"])
	Game.shots.shots.clear()
	Game.horde.wipe()
	_with({})


func _measure(c: Car, at: Vector3) -> Dictionary[String, float]:
	var out: Dictionary[String, float] = {}
	Game.horde.wipe()
	await _frames(3)
	var f := Game.horde.spawn("shambler", at)
	out["foe"] = f.max_hp
	Game.horde.hit(f, 4.0, 0, Vector3.FORWARD, 0.0, 0)
	out["hit"] = f.max_hp - f.hp
	out["car"] = c.max_hp()
	c.safe = 0.0
	c.hp = c.max_hp()
	var had := c.hp
	Game.cars.hurt(0, 5.0 * Game.horde.dmg_scale, at, f.def.id)
	out["bite"] = had - c.hp
	c.hp = c.max_hp()
	Game.horde.wipe()
	var b := Boss.make(0)
	Game.arena.add_child(b)
	b.wake(Net.now() - 100.0)
	b.fight()
	out["boss"] = b.max_hp
	b.queue_free()
	Game.boss = null
	await _frames(3)
	return out
