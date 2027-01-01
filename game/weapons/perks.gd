class_name Perks
## What items do in a fight. Numbers are in core/content.gd; this is where they turn into something happening.
## Everything here runs on the machine that owns the car.

## Written down but not built yet: never offered until they work.
const LATER: Array[String] = []

static var _depth := 0                    ## Explosions that cause explosions stop somewhere.


## How much harder a hit lands because of who, where and when.
static func power(c: Car, f: Foe, flags: int) -> float:
	var b := c.build
	var k := b.dmg if flags & Foe.RAM == 0 else 1.0
	if not c.grounded:
		if b.car == "widowmaker":
			k *= 1.2
		k *= 1.0 + b.fx("air_dmg")
	if b.fx("full_power") > 0.0 and c.battery > b.battery * 0.7:
		k *= 1.0 + b.fx("full_power")
	if b.fx("hoard") > 0.0 and Game.run:
		k *= 1.0 + minf(b.fx("hoard") * floorf(Game.run.money_of(c.slot) / 100.0), 0.6 * maxf(1.0, b.count("hoard")))
	if b.fx("bull") > 0.0 and flags & Foe.RAM and c.speed_total() > 34.0:
		k *= 1.0 + 0.6 * b.fx("bull")
	# These two help everybody.
	for o: Car in Game.cars.all.values():
		if not o.alive:
			continue
		if o.build.fx("marked") > 0.0 and o.global_position.distance_squared_to(f.show) < 484.0:
			k *= 1.0 + o.build.fx("marked")
		if o.build.fx("headlight") > 0.0:
			var to := f.show - o.global_position
			if to.length_squared() < 1600.0 and to.normalized().dot(-o.global_basis.z) > 0.86:
				k *= 1.0 + o.build.fx("headlight")
	return k


static func after_hit(c: Car, f: Foe, dmg: float, flags: int) -> void:
	var b := c.build
	if _depth > 0:
		return
	if flags & Foe.CRIT and b.fx("arc") > 0.0:
		_depth += 1
		var seen := {f.id: true}
		var at := f.centre()
		for i in int(b.fx("arc")):
			var o := Game.horde.nearest(at, 9.0, seen)
			if o == null:
				break
			seen[o.id] = true
			Game.vfx.beam(at, o.centre(), 0.12, Color(0.55, 0.8, 1.0), 0.12, 0.6)
			# Half of what the hit came to. Everything the car adds is in there already.
			Game.horde.hit(o, dmg * 0.5, Foe.PIERCE_SHIELD | Element.ELECTRIC_HIT, (o.centre() - at).normalized(), b.knock, c.slot)
		Sfx.at("zap", at, -8.0)
		_depth -= 1


static func killed(c: Car, f: Foe, flags: int) -> void:
	var b := c.build
	var p := f.centre()
	if b.fx("spree") > 0.0 and c.arsenal:
		c.arsenal.spree = mini(c.arsenal.spree + 1, 10)
		c.arsenal.spree_t = 5.0
	if flags & Foe.RAM and b.fx("ram_heal") > 0.0:
		Game.cars.heal(c.slot, b.fx("ram_heal"))
	if b.fx("share_heal") > 0.0:
		for o: Car in Game.cars.all.values():
			if o.alive and o.global_position.distance_squared_to(c.global_position) < 400.0:
				Game.cars.heal(o.slot, 2.0 * b.fx("share_heal"))
	if _depth < 2 and b.fx("kill_boom") > 0.0 and randf() < b.fx("kill_boom"):
		_depth += 1
		Game.cars.tell_boom(p, 4.5 * b.aoe, c.slot)
		Game.shots.blast(p, 4.5 * b.aoe, 30.0 + f.max_hp * 0.4, 9.0, c.slot)
		_depth -= 1
	# What was on it goes on: with the chemistry set both, with the best torch only the fire.
	var on := flags & (Foe.IGNITE | Foe.BLEED) if b.fx("contagion") > 0.0 else (flags & Foe.IGNITE if b.mark("hairspray_torch") >= 5 else 0)
	if _depth < 2 and on:
		_depth += 1
		for o in Game.horde.near(p, 6.0):
			Arsenal.strike(c.slot, o, 8.0, on | (Element.FIRE_HIT if on & Foe.IGNITE else 0), Vector3.UP, 0.0)
		_depth -= 1
	c.charge(CarTuning.KILL_GAIN_BIG if f.elite else CarTuning.KILL_GAIN)


## Being hit. Returns what is left of the damage.
static func soften(c: Car, dmg: float, element := Element.NONE) -> float:
	var b := c.build
	if b.fx("dodge") > 0.0 and randf() < minf(b.fx("dodge"), 0.4):
		if c.slot == Net.my_slot and Game.hud:
			Game.hud.word(c.global_position + Vector3.UP * 2.0, "QUACK", Color(1.0, 0.85, 0.2))
		return 0.0
	if b.fx("hazmat") > 0.0 and element in [Element.FIRE, Element.ACID]:
		return 0.0
	dmg *= 1.0 - b.armour
	if b.fx("last_stand") > 0.0 and c.hp < c.max_hp() * 0.35:
		dmg *= 1.0 - minf(b.fx("last_stand"), 0.6)
	if b.fx("bull") > 0.0 and c.boosting:
		dmg *= Build.bull_hide(b.fx("bull"))
	return dmg


## Drove into somebody. `p` is where.
static func rammed(c: Car, p: Vector3) -> void:
	var b := c.build
	if c.flipping > 0.0 and b.fx("flip_batt") > 0.0:
		c.charge(b.fx("flip_batt"))
	if b.fx("ram_boom") > 0.0 and _depth == 0 and Net.now() > c.gadgets.boom_at and (c.boosting or c.speed_total() > 34.0):
		c.gadgets.boom_at = Net.now() + 0.45
		_depth += 1
		Game.cars.tell_boom(p, 5.5 * b.aoe, c.slot)
		Game.shots.blast(p, 5.5 * b.aoe, b.fx("ram_boom"), 14.0, c.slot, Foe.LIFT)
		_depth -= 1


static func was_hit(c: Car, dmg: float) -> void:
	if dmg > 3.0 and c.build.fx("stun_wave") > 0.0 and randf() < c.build.fx("stun_wave"):
		Game.vfx.shock(c.global_position, 12.0, Color(0.7, 0.75, 0.8), 0.45)
		for f in Game.horde.near(c.global_position, 11.0):
			Arsenal.strike(c.slot, f, 12.0, Foe.STUN | Foe.BLAST, (f.show - c.global_position).normalized(), 5.0)


static func landed(c: Car, drop: float) -> void:
	if c.build.fx("landing") > 0.0 and drop > 3.0:
		var n := c.build.fx("landing")
		Game.cars.tell_shock(c.slot, 6.0 + minf(drop, 20.0) * 0.4)
		Game.shots.blast(c.global_position, (6.0 + minf(drop, 20.0) * 0.4) * c.build.aoe, (18.0 + minf(drop, 25.0) * 4.0) * n, 10.0, c.slot)
