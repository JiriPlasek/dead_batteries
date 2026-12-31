class_name Legends
## The big silly ones: things that need more than a bullet.
## All of them run on every machine; `a.car.mine` is true where the damage is decided.

const EDGE := 205.0


static func fire(a: Arsenal, g: Content.Gun, m: Build.Mount, b: Arsenal.Barrel, from: Vector3, dir: Vector3, dmg: float, flags: int) -> void:
	match g.kind:
		"finger":
			_finger(a, g, m, from, dir, dmg, flags)
		"lens":
			_lens(a, g, m, b, from, dir, dmg)
		"hole":
			_hole(a, g, m, from, b.aim, dmg)


## The first thing in the way: [where, which enemy or null]. Aiming at the sky means the ground below it.
static func _spot(a: Arsenal, from: Vector3, dir: Vector3, reach: float, pad: float) -> Array:
	var end := from + dir * reach
	var hit := Game.shots._world(from, end)
	if not hit.is_empty():
		end = hit["position"]
	var got := Game.horde.along(from, dir, from.distance_to(end), pad)
	if not got.is_empty():
		return [from + dir * float(got[0][0]), got[0][1]]
	end.x = clampf(end.x, -EDGE, EDGE)
	end.z = clampf(end.z, -EDGE, EDGE)
	if hit.is_empty():
		end.y = Game.ground(end)
	return [end, null]


## Under whom it lands: on the ground, or on top of whatever part of somebody huge was pointed at.
static func _below(at: Vector3, f: Foe) -> Vector3:
	if f and f.boss:
		return f.centre() + Vector3.UP * f.size * 0.7
	return Vector3(at.x, maxf(Game.ground(at), at.y - 3.0), at.z)


# --- The Finger ---------------------------------------------------------------------------------------------------------------

static func _finger(a: Arsenal, g: Content.Gun, m: Build.Mount, from: Vector3, dir: Vector3, dmg: float, flags: int) -> void:
	var c := a.car
	var got := _spot(a, from, dir, g.range_m, 1.1)
	var f: Foe = got[1]
	var at := _below((f.show + f.vel * 0.55) if f and not f.boss else got[0], f)
	var hand := m.mk >= 5
	SkyFinger.poke(at, g.aoe * c.build.aoe * (1.55 if hand else 1.0), dmg * (SkyFinger.HAND if hand else 1.0), g.knock, c, f, 0.62, hand, dir, flags)
	if m.mk >= 3:
		# The second one goes for somebody else.
		var seen := {}
		if f:
			seen[f.id] = true
		var o := Game.horde.nearest(at + dir * 3.0, 15.0, seen)
		var side := Vector3(-dir.z, 0.0, dir.x).normalized()
		var to := _below(o.show + o.vel * 0.7 if o and not o.boss else at + side * 5.0 + dir * 3.0, o)
		SkyFinger.poke(to, g.aoe * c.build.aoe, dmg * 0.8, g.knock, c, o, 0.80, false, dir, flags)


# --- The Magnifying Glass ---------------------------------------------------------------------------------------------------------

## The spot trails behind what you point at and needs half a second to come into focus.
static func _lens(a: Arsenal, g: Content.Gun, m: Build.Mount, b: Arsenal.Barrel, from: Vector3, dir: Vector3, dmg: float) -> void:
	var c := a.car
	var got := _spot(a, from, dir, g.range_m, 0.8)
	var want: Vector3 = got[0]
	if got[1] and not (got[1] as Foe).boss:
		want = _below((got[1] as Foe).show, null)
	var step := 1.0 / g.rate
	if b.last == Vector3.ZERO or b.heat <= 0.0 or b.last.distance_to(want) > 70.0:
		b.last = want
		b.heat = 0.02
	b.last = b.last.move_toward(want, 34.0 * step)
	if got[1] == null or not (got[1] as Foe).boss:
		b.last.y = lerpf(b.last.y, maxf(Game.ground(b.last), minf(want.y, b.last.y)), 0.6)
	b.heat = minf(1.0, b.heat + step * 2.2)
	var focus := b.heat
	var r := g.aoe * c.build.aoe * (1.5 if m.mk >= 3 else 1.0) * lerpf(1.7, 1.0, focus)
	if b.glass == null or not is_instance_valid(b.glass):
		b.glass = SunSpot.new()
		Game.shots.add_child(b.glass)
	b.glass.feed(b.last, r, focus)
	if not c.mine:
		if m.mk >= 5 and b.count % 5 == 0:
			Game.shots.zone("molten", b.last, r * 0.7, 3.0, 0.0, c.slot, false)
		return
	for f in Game.horde.near(b.last + Vector3.UP * 0.6, r):
		var d := maxf((f.show - b.last).length() - f.radius(), 0.0) if not f.boss else maxf(f.skin(b.last), 0.0)
		var k := (0.35 + 0.65 * focus) * (1.0 - 0.5 * clampf(d / r, 0.0, 1.0))
		Arsenal.strike(c.slot, f, dmg * k, Foe.PIERCE_SHIELD | Element.hit(g.element) | (Foe.IGNITE if b.count % 4 == 0 else 0), Vector3.DOWN, 0.0)
	if m.mk >= 5 and b.count % 5 == 0:
		Game.shots.zone("molten", b.last, r * 0.7, 3.0, dmg * 1.6, c.slot, true)


# --- The Plughole ---------------------------------------------------------------------------------------------------------------------

static func _hole(a: Arsenal, g: Content.Gun, m: Build.Mount, from: Vector3, aim: Vector3, dmg: float) -> void:
	var c := a.car
	var reach := clampf(from.distance_to(aim), 6.0, g.range_m)
	var to := from + (aim - from).normalized() * reach
	to.x = clampf(to.x, -EDGE, EDGE)
	to.z = clampf(to.z, -EDGE, EDGE)
	to.y = Game.ground(to)
	var secs := clampf(reach / g.speed, 0.4, 1.7)
	Game.shots.launch("plug", from, (to - from) / secs + Vector3.UP * 11.0 * secs, c.slot, c.mine, g, m.mk, dmg,
		{"grav": 22.0, "life": secs + 0.6, "aoe": g.aoe * c.build.aoe * (1.35 if m.mk >= 3 else 1.0), "size": 0.3})


# --- Open Casket: lands, drags them in, slams shut ----------------------------------------------------------------------------------------

static func coffin(a: Arsenal, from: Vector3, to: Vector3, secs: float, s: Content.Gun) -> void:
	var c := a.car
	Game.shots.launch("coffin", from, (to - from) / secs + Vector3.UP * 11.0 * secs, c.slot, false, s, 1, 0.0, {"grav": 22.0, "life": secs, "aoe": 0.1})
	await a.get_tree().create_timer(secs, false).timeout
	if not is_instance_valid(a) or Game.arena.map == null:
		return
	var radius := s.aoe * c.build.aoe
	Game.vfx.shock(to, radius, Color(0.35, 0.8, 0.45), 0.6)
	if c.mine:
		Game.cars.tell_pull(to, radius, 1.1)
	for i in 10:
		Game.vfx.shock(to, radius * (1.0 - i * 0.09), Color(0.2, 0.7, 0.35, 0.5), 0.25)
		Game.vfx.light(to + Vector3.UP * 1.5, Color(0.3, 1.0, 0.5), 4.0, 12.0, 0.14)
		await a.get_tree().create_timer(0.11, false).timeout
		if not is_instance_valid(a) or Game.arena.map == null:
			return
	Game.vfx.explosion(to + Vector3.UP * 0.5, radius * 0.55)
	if c.mine:
		Game.shots.blast(to + Vector3.UP * 0.5, radius * 0.6, s.dmg, s.knock, c.slot)
