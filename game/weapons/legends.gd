class_name Legends
## The big silly ones: things that need more than a bullet.

static func fire(a: Arsenal, g: Content.Gun, m: Build.Mount, b: Arsenal.Barrel, from: Vector3, dir: Vector3, dmg: float) -> void:
	pass


## Open Casket: lands, drags them in, slams shut.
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
