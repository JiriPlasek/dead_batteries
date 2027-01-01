extends Node
## Fire, frost, acid, electricity: is everything made of what its card says, does a shield take its quarter once, and only from
## that, and does the Gas Mask keep its word?
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/elements.gd
## GUARDS weapons/ core/element.gd core/content.gd arena/cars.gd :: -t 300
const AT := Vector3(-40.0, 0.0, 60.0)
var bad := 0
var seen: Dictionary[int, int] = {}    ## What the hits of the last seconds were made of, and how many of each.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	Net.by_steps = true
	Game.arena.open(0)
	Net.host(false)
	Game.run.start(0)
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO:
		await get_tree().process_frame
	Game.run.set_physics_process(false)
	Game.run.set_process(false)
	Game.driver.car = null
	Game.horde.struck.connect(func(_f: Foe, _d: float, flags: int, _slot: int) -> void:
		var e := Element.of(flags)
		seen[e] = seen.get(e, 0) + 1)
	await _guns()
	await _bat()
	await _things()
	await _shields()
	await _guest()
	await _mask()
	print("ELEMENTS ", "all good" if bad == 0 else "%d bad" % bad)
	get_tree().quit()


func _ok(good: bool, what: String) -> void:
	print("  ", "ok   " if good else "BAD  ", what)
	bad += int(not good)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func _with(items: Dictionary, gun := "nail_gun", mk := 1, special := "") -> void:
	var c := Game.my_car()
	c.build.items.clear()
	for k: String in items:
		c.build.items[k] = items[k]
	c.build.guns.resize(1)
	c.build.guns[0].id = gun
	c.build.guns[0].mk = mk
	if special != "":
		c.build.special = special
	Game.cars.tell_build(0)
	c.safe = 99.0                                  # The crowd bites, and a dead car hits nobody.


## People who stand where they are put and can take anything.
func _crowd(n: int, away := 9.0, hp := 1.0e6) -> Array[Foe]:
	var c := Game.my_car()
	var out: Array[Foe] = []
	for i in n:
		var a := TAU * i / n
		var f := Game.horde.spawn("shambler", Game.arena.map.data.on_ground(c.global_position.x + sin(a) * away, c.global_position.z - cos(a) * away))
		f.max_hp = hp
		f.hp = hp
		f.state = Foe.S.MOVE
		f.t = 9.0
		out.append(f)
	return out


func _names() -> String:
	var out: PackedStringArray = []
	for e: int in seen:
		out.append("%d x %s" % [seen[e], Element.title(e) if e != Element.NONE else "nothing special"])
	return ", ".join(out) if not out.is_empty() else "no hits"


## Fires for a while at somebody close by and looks at every hit.
func _guns() -> void:
	print("-- guns")
	for g: Content.Gun in Content.guns.values():
		if g.special:
			continue
		for mk: int in [1, 5]:
			Game.horde.wipe()
			Game.shots.shots.clear()
			Game.shots.zones.clear()
			var c := Game.my_car()
			_with({}, g.id, mk)
			c = Game.my_car()
			c.build.crit = 0.0
			c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z) + Vector3.UP * 0.6))
			await _frames(16)
			var them := _crowd(5, 9.0)
			await _frames(9)                               # The horde sorts itself into its grid every few ticks.
			seen.clear()
			for i in 300:
				for k in them.size():
					them[k].stun = 1.0
				c.control.aim = them[0].centre()
				c.control.fire = true
				await _frames(1)
			c.control.fire = false
			await _frames(60)
			# Fires, puddles and whatever else is left behind are allowed to be made of something of their own; none of today's are.
			_ok(seen.size() == 1 and seen.has(g.element), "%-22s Mk %d: %s" % [g.name, mk, _names()])


## "Every 10th shot hits for triple and, unless it is a flame or a beam, sends them flying."
func _bat() -> void:
	print("-- the Rounders Bat")
	for g: Content.Gun in Content.guns.values():
		if g.special or g.kind == "hole":
			continue
		Game.horde.wipe()
		Game.shots.shots.clear()
		Game.shots.zones.clear()
		_with({"bat": 1}, g.id)
		var c := Game.my_car()
		c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z) + Vector3.UP * 0.6))
		await _frames(16)
		c.build.crit = 0.0
		var here := Game.arena.map.data.on_ground(c.global_position.x, c.global_position.z - (4.5 if g.kind == "pellets" else 9.0))
		var f := Game.horde.spawn("shambler", here)
		f.max_hp = 1.0e6
		f.hp = 1.0e6
		f.state = Foe.S.MOVE
		f.t = 9.0
		await _frames(12)
		var home: Array[int] = [0]
		var on := func(o: Foe, _d: float, flags: int, _slot: int) -> void:
			if o == f and flags & Foe.HOME:
				home[0] += 1
		Game.horde.struck.connect(on)
		c.arsenal.barrels[0].count = 7                        # The third one from here.
		var flew := 0.0
		for i in 720:
			# Big guns push people over with every shot. That is not what this is about.
			if home[0] > 0 and f.state == Foe.S.THROWN:
				flew = maxf(flew, f.vel.length())
			elif home[0] == 0 or f.state != Foe.S.DOWN:
				f.stun = 1.0
				f.state = Foe.S.MOVE
				f.pos = here
				f.vel = Vector3.ZERO
			c.control.aim = f.centre()
			c.control.fire = home[0] == 0
			c.safe = 99.0
			await _frames(1)
		c.control.fire = false
		Game.horde.struck.disconnect(on)
		await _frames(30)
		if g.kind in ["flame", "beam", "lens"]:
			_ok(home[0] == 0, "%-22s keeps them on the ground" % g.name)
		else:
			# Under the Finger there is only one way to go, and that is up.
			_ok(home[0] > 0 and flew > (9.0 if g.kind == "finger" else 20.0), "%-22s away at %.0f m/s" % [g.name, flew])


func _things() -> void:
	print("-- specials")
	for id: String in ["special_rockets", "special_blades", "special_stomper", "special_freezer", "special_coffin", "special_subwoofer"]:
		Game.horde.wipe()
		Game.shots.shots.clear()
		Game.shots.zones.clear()
		_with({}, "nail_gun", 1, id)
		var c := Game.my_car()
		c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z) + Vector3.UP * 0.6))
		await _frames(16)
		var them := _crowd(6, 4.5)
		await _frames(9)
		seen.clear()
		c.arsenal.do_special(them[0].centre())
		await _frames(330)
		_ok(seen.size() == 1 and seen.has(Content.guns[id].element), "%-22s %s" % [Content.guns[id].name, _names()])
	print("-- what things from the shop do by themselves")
	for how: Array in [["earls_smoke", {"earls_smoke": 1}, Element.FIRE], ["knife_drawer", {"knife_drawer": 1}, Element.NONE], ["gnome", {"gnome": 1}, Element.NONE],
			["missile_board", {"missile_board": 1}, Element.NONE]]:
		Game.horde.wipe()
		Game.shots.shots.clear()
		Game.shots.zones.clear()
		_with(how[1])
		var c := Game.my_car()
		c.place(Transform3D(Basis.IDENTITY, Game.arena.map.data.on_ground(AT.x, AT.z) + Vector3.UP * 0.6))
		_crowd(6, 3.0 if how[0] != "missile_board" else 12.0)
		seen.clear()
		await _frames(1100 if how[0] in ["missile_board", "gnome"] else 260)
		_ok(seen.size() == 1 and seen.has(how[2]), "%-22s %s" % [how[0], _names()])
	# Frayed Wiring: the hit itself is what it is, what jumps on is electric.
	Game.horde.wipe()
	_with({"frayed_wiring": 1})
	var three := _crowd(3, 3.0)
	await _frames(9)
	seen.clear()
	Arsenal.strike(0, three[0], 100.0, Foe.CRIT, Vector3.ZERO, 0.0)
	_ok(seen.get(Element.NONE, 0) == 1 and seen.get(Element.ELECTRIC, 0) == 2, "frayed_wiring          %s" % _names())
	# What lies on the ground
	for kind: String in Shots.GROUND:
		Game.horde.wipe()
		Game.shots.zones.clear()
		_with({})
		var f := _crowd(1, 9.0)[0]
		await _frames(9)
		seen.clear()
		Game.shots.zone(kind, f.pos, 3.0, 1.2, 20.0, 0, true)
		await _frames(100)
		_ok(seen.size() == 1 and seen.has(Shots.GROUND[kind]) and (f.burn > 0.0) == (kind in ["fire", "molten"]), "a puddle of %-10s %s%s" % [kind, _names(), ", and they burn" if f.burn > 0.0 else ""])
	Game.shots.zones.clear()


func _lost(f: Foe, dmg: float, flags: int) -> float:
	var had := f.hp
	Game.horde.hit(f, dmg, flags, Vector3.ZERO, 0.0, 0)
	return had - f.hp


func _shields() -> void:
	print("-- shields")
	Game.horde.wipe()
	_with({})
	Game.horde.set_physics_process(false)
	var def := Content.enemies["shambler"]
	var was := def.resists
	def.resists = Element.FIRE
	var f := _crowd(1, 9.0, 5000.0)[0]
	_ok(is_equal_approx(_lost(f, 100.0, Element.FIRE_HIT), 75.0), "100 of fire against a shield from fire: 75")
	_ok(is_equal_approx(_lost(f, 100.0, 0), 100.0), "100 of nothing special: 100")
	_ok(is_equal_approx(_lost(f, 100.0, Element.ELECTRIC_HIT), 100.0), "100 of electricity: 100")
	_lost(f, 100.0, Element.FIRE_HIT | Foe.IGNITE | Foe.BLEED)
	_ok(is_equal_approx(f.burn_dps, 35.0) and is_equal_approx(f.bleed_dps, 20.0), "the fire it starts and the wound it makes count from the whole hit: %.1f and %.1f a second" % [f.burn_dps, f.bleed_dps])
	var had := f.hp
	f.bleed = 0.0
	Game.horde._conditions(f, 1.0)
	_ok(is_equal_approx(had - f.hp, 26.25), "one second of burning: %.2f" % (had - f.hp))
	f.burn = 0.0
	f.bleed = 3.0
	had = f.hp
	Game.horde._conditions(f, 1.0)
	_ok(is_equal_approx(had - f.hp, 20.0), "one second of bleeding: %.2f" % (had - f.hp))
	def.resists = was
	# A boss
	Game.horde.wipe()
	var b := Boss.make(0)
	Game.arena.add_child(b)
	b.wake(Net.now() - 100.0)
	b.fight()
	await _frames(2)
	b.resists = Element.ELECTRIC
	var p := b.parts[0]
	var hp := b.hp
	b.take(p.foe, 100.0, Element.ELECTRIC_HIT, Vector3.ZERO, 0)
	var first := hp - b.hp
	hp = b.hp
	b.take(p.foe, 100.0, 0, Vector3.ZERO, 0)
	_ok(is_equal_approx(first / (hp - b.hp), 0.75), "a boss with a shield: %.0f instead of %.0f" % [first, hp - b.hp])
	b.resists = Element.FIRE
	b._dot = 0.0
	b.take(p.foe, 100.0, Element.FIRE_HIT | Foe.IGNITE, Vector3.ZERO, 0)
	_ok(is_equal_approx(b._dot, 18.75), "what goes on burning on it: %.2f of 25" % b._dot)
	b.queue_free()
	Game.boss = null
	await _frames(9)
	Game.horde.set_physics_process(true)


## What a guest sends is taken for what it is, and nonsense is thrown away.
func _guest() -> void:
	print("-- hits from a guest")
	Game.horde.wipe()
	Game.horde.set_physics_process(false)
	var pl := Net.Player.new()
	pl.peer = multiplayer.get_remote_sender_id()   # Nobody is calling, so this is who the call will seem to come from.
	Net.players[5] = pl
	var def := Content.enemies["shambler"]
	var was := def.resists
	def.resists = Element.ELECTRIC
	var f := _crowd(1, 9.0, 5000.0)[0]
	for how: Array in [[Element.ELECTRIC, 0, 75.0], [Element.NONE, 0, 100.0], [Element.FIRE, Foe.PIERCE_SHIELD | Foe.HALVED, 100.0], [6, 0, 0.0]]:
		var o := StreamPeerBuffer.new()
		o.put_u16(f.id)
		o.put_half(100.0)
		o.put_u16(how[1])
		o.put_u8(how[0])
		for i in 3:
			o.put_8(0)
		o.put_half(0.0)
		o.put_u8(5)
		_ok(o.get_size() == Horde.HIT_BYTES, "%d bytes" % o.get_size())
		var had := f.hp
		seen.clear()
		Game.horde._hits_in(o.data_array)
		_ok(is_equal_approx(had - f.hp, how[2]), "100 of %s: %.0f" % [Element.title(how[0]) if how[0] <= Element.ELECTRIC else "something that does not exist", had - f.hp])
	def.resists = was
	Net.players.erase(5)
	Game.horde.wipe()
	Game.horde.set_physics_process(true)


func _mask() -> void:
	print("-- the Gas Mask")
	for n: int in [0, 1, 2]:
		_with({"gas_mask": n} if n > 0 else {})
		var c := Game.my_car()
		c.refresh(true)
		var line := "     %d of them, %.0f health:" % [n, c.max_hp()]
		var good := true
		for e in 5:
			c.safe = 0.0
			c.hp = c.max_hp()
			Game.cars.hurt(0, 10.0, c.global_position, "spitter", Vector3.ZERO, e)
			var lost := c.max_hp() - c.hp
			line += "  %s %.0f" % [Element.title(e) if e != Element.NONE else "nothing special", lost]
			good = good and is_equal_approx(lost, 0.0 if n > 0 and e in [Element.FIRE, Element.ACID] else 10.0)
		_ok(good, line.strip_edges())
		for kind: String in ["acid", "fire"]:
			c.hp = c.max_hp()
			c.slowed = 0.0
			c.safe = 0.0
			Game.shots.zones.clear()
			Game.shots.zone(kind, c.global_position, 5.0, 1.0, 10.0, -1, true, "spitter")
			var slow := 0.0
			for i in 60:
				await _frames(1)
				slow = maxf(slow, c.slowed)
			_ok((slow > 0.0) == (kind == "acid" and n == 0) and (c.hp < c.max_hp()) == (n == 0), "standing in %s: %s, %s" % [kind, "slowed" if slow > 0.0 else "not slowed", "hurt" if c.hp < c.max_hp() else "not hurt"])
			if n == 0:
				_ok(Game.cars.why == "spitter" and Game.cars.made == Shots.GROUND[kind], "...and it says whose it was and what it was: %s, %s" % [Content.culprit(Game.cars.why), Element.title(Game.cars.made)])
	Game.shots.zones.clear()
	_with({})
