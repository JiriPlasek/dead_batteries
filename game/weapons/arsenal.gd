class_name Arsenal
extends Node
## A car's guns. On the machine that owns the car they hurt things; everywhere else they only look and sound the part.

class Barrel:
	var cool := 0.0
	var charge := 0.0
	var heat := 0.0
	var count := 0
	var target: Foe
	var look := 0.0
	var aim := Vector3.ZERO
	var loop: AudioStreamPlayer3D
	var loop_id := ""
	var loud := 0.0
	var last := Vector3.ZERO           ## Where the burning spot is (magnifying glass).
	var glass: SunSpot
	var echo := 0.0                    ## Seconds until Player Two pulls the trigger.

const AGAIN := 0.13                    ## Boomstick with both barrels: seconds until the second one.
const HOT := 1.0                       ## A beam that has been on somebody for a while does this much more.

var car: Car
var vis: CarVisual
var barrels: Array[Barrel] = []
var special_cool := 0.0
var special_stock := 1
var toll := 0                         ## Last Ride: how many have paid since the last free one,
var gift := false                     ## and whether the next special is for nothing.
var haste := 0.0                      ## Seconds of extra fire rate left (alarm clock).
var spree := 0                        ## Best of '84
var spree_t := 0.0
var _busy := 0.0                      ## Blades and other specials that take a while.
var _tick := 0.0
var _volley := 0
var _volley_t := 0.0


static func make(c: Car, v: CarVisual) -> Arsenal:
	var a := Arsenal.new()
	a.name = "Arsenal"
	a.car = c
	a.vis = v
	a.rebuild()
	return a


func rebuild() -> void:
	for b in barrels:
		if b.loop:
			b.loop.queue_free()
		if is_instance_valid(b.glass):
			b.glass.queue_free()
	barrels.clear()
	for g in car.build.guns:
		var b := Barrel.new()
		b.aim = car.global_position - car.global_basis.z * 30.0 if car.is_inside_tree() else Vector3.FORWARD * 30.0
		barrels.append(b)


func special() -> Content.Gun:
	return Content.guns.get(car.build.special)


func special_max() -> int:
	return 1 + int(car.build.fx("special_charges"))


func can_special() -> bool:
	return special_stock > 0 or gift


func special_wait() -> float:
	var s := special()
	return s.cooldown / car.build.special_rate if s else 1.0


# --- What a hit does -----------------------------------------------------------------------------------------------------------

## Every hit a player lands goes through here: luck, items and situation decide what it is worth. True if it should kill.
static func strike(slot: int, f: Foe, dmg: float, flags: int, dir: Vector3, knock: float) -> bool:
	var c := Game.cars.get_car(slot)
	if c == null or not f.alive:
		return false
	var b := c.build
	var dot := flags & Foe.DOT != 0
	if not dot:
		dmg *= Perks.power(c, f, flags)
		knock *= b.knock
		if flags & Foe.CRIT == 0 and randf() < b.crit:
			flags |= Foe.CRIT
		if flags & Foe.CRIT:
			dmg *= b.crit_mult
		if b.fx("ignite") > 0.0 and randf() < b.fx("ignite"):
			flags |= Foe.IGNITE
		if b.fx("bleed") > 0.0 and randf() < b.fx("bleed"):
			flags |= Foe.BLEED
	var killed := Game.horde.hit(f, dmg, flags, dir, knock, slot)
	if not dot:
		Perks.after_hit(c, f, dmg, flags)
	return killed


# --- Every tick ----------------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if car == null or Game.horde.data == null or (Engine.get_physics_frames() + car.slot) % 2 != 0:
		return
	dt *= 2.0
	haste = maxf(0.0, haste - dt)
	spree_t = maxf(0.0, spree_t - dt)
	if spree_t <= 0.0:
		spree = 0
	if special_stock < special_max():
		special_cool -= dt
		if special_cool <= 0.0:
			special_stock += 1
			special_cool = special_wait()
			if car.slot == Net.my_slot:
				Sfx.ui("special_ready")
	if car.mine and car.control.special_pressed and car.alive and car.stunned <= 0.0:
		car.control.special_pressed = false
		if can_special():
			use_special()
	car.control.special_pressed = false
	_run_special(dt)
	for i in mini(barrels.size(), car.build.guns.size()):
		_run(i, dt)


func _rate() -> float:
	var r := car.build.rate
	if haste > 0.0:
		r *= 1.0 + car.build.fx("special_haste")
	r *= 1.0 + car.build.fx("spree") * spree
	return r


func _run(i: int, dt: float) -> void:
	var m := car.build.guns[i]
	var g := m.def()
	var b := barrels[i]
	var model: GunModel = vis.guns[i] if i < vis.guns.size() else null
	var from := model.tip() if model else car.global_position + Vector3.UP * 1.6
	var wants := false
	if i == 0:
		b.aim = car.control.aim
		wants = car.control.fire and car.alive and car.stunned <= 0.0
	elif car.alive and car.stunned <= 0.0:
		b.look -= dt
		if b.look <= 0.0 or b.target == null or not b.target.alive or b.target.doomed > 0.0:
			b.look = 0.22
			# Left looks left, right looks right, the back looks back. They swap when nothing is there.
			var side: Vector3 = [Vector3.ZERO, -car.global_basis.x, car.global_basis.x, car.global_basis.z][i]
			b.target = Game.horde.target_for(from, minf(g.range_m, 70.0) * 0.85, side, -0.35, car.slot)
		if b.target:
			b.aim = b.target.centre() + b.target.vel * (from.distance_to(b.target.show) / maxf(g.speed, 30.0)) * (0.9 if g.speed < 100.0 else 0.0)
			wants = from.distance_to(b.aim) < g.range_m
	if model:
		model.aim_at(b.aim, dt, 34.0 if i == 0 else 14.0)
	b.cool -= dt
	var pace := _rate() * (1.0 if i == 0 else Build.SIDE_RATE)
	if g.charge > 0.0:
		var need := g.charge * (0.7 if m.mk >= 3 else 1.0) / pace
		if wants and b.cool <= 0.0:
			if b.charge == 0.0 and model:
				Sfx.at("rail_charge", from)
			b.charge += dt
			if model:
				model.heat = maxf(model.heat, b.charge / need)
			if b.charge < need:
				wants = false
		else:
			b.charge = 0.0
	var step := 1.0 / (Build.quick(g, m.mk) * pace)
	if wants and b.cool <= 0.0:
		b.cool = maxf(b.cool + step, step * 0.4) if b.cool > -step else step
		b.charge = 0.0
		b.count += 1
		_shoot(i, m, g, b, from, model)
		if i == 0 and car.build.fx("echo") > 0.0:
			b.echo = clampf(step * 0.5, 0.035, 0.14)
	elif b.echo > 0.0:
		b.echo -= dt
		if b.echo <= 0.0 and car.alive:
			_shoot(i, m, g, b, from, model, car.build.fx("echo"))
	_drone(b, g, wants and b.cool < step * 1.5, dt)
	if not wants:
		b.heat = maxf(0.0, b.heat - dt * 1.4)


## Guns that hum rather than bang.
func _drone(b: Barrel, g: Content.Gun, on: bool, dt: float) -> void:
	var id: String = {"flame": "torch_loop", "beam": "beam_loop", "lens": "lens_burn_loop", "wasps": "wasps_loop"}.get(g.kind, "")
	if id == "":
		return
	if b.loop == null:
		b.loop = Sfx.loop3d(id, car)
	b.loud = move_toward(b.loud, 1.0 if on else 0.0, dt * 7.0)
	Sfx.level(b.loop, b.loud, 0.92 + b.heat * 0.16)


func _spread(dir: Vector3, degrees: float) -> Vector3:
	if degrees <= 0.0:
		return dir
	var a := randf() * TAU
	var r := deg_to_rad(degrees) * sqrt(randf())
	var side := dir.cross(Vector3.UP).normalized() if absf(dir.y) < 0.95 else Vector3.RIGHT
	var up := side.cross(dir)
	return (dir + (side * cos(a) + up * sin(a)) * tan(r)).normalized()


func _shoot(i: int, m: Build.Mount, g: Content.Gun, b: Barrel, from: Vector3, model: GunModel, part := 1.0) -> void:
	var main := i == 0
	var dir := (b.aim - from).normalized()
	if dir == Vector3.ZERO:
		dir = -car.global_basis.z
	var dmg := g.dmg * Build.MK_DMG[m.mk - 1] * (Build.MAIN_DMG if main else Build.SIDE_DMG) * part
	var flags := 0
	if model:
		model.kick(clampf(g.dmg * g.count * 0.0022, 0.03, 0.26))
	var me := car.slot == Net.my_slot and main
	if g.kind not in ["flame", "beam", "lens", "finger", "wasps"]:
		Sfx.at(g.sfx, from, 0.0 if main else -6.0)
	if car.mine and car.build.fx("tenth") > 0.0 and b.count % 10 == 0:
		dmg *= 1.0 + car.build.fx("tenth")
		if g.kind not in ["flame", "beam", "lens"]:
			flags |= Foe.HOME                   # What pours out all the time would keep everybody in the air.
	match g.kind:
		"bullet":
			if g.id == "nail_gun" and m.mk >= 5 and b.count % 4 == 0:
				flags |= Foe.IGNITE
			if g.id == "staple_gun" and m.mk >= 5:
				flags |= Foe.SLOW
			Game.vfx.flash(from, dir, 0.5 if main else 0.35, g.colour)
			_bullet(from, _spread(dir, g.spread), g, dmg, flags, g.pierce + (1 if g.id == "nail_gun" and m.mk >= 3 else 0))
			if me:
				Game.cam.kick(0.0022, randf_range(-0.0012, 0.0012))
		"pellets":
			Game.vfx.flash(from, dir, 1.3 if main else 0.9, g.colour)
			Game.vfx.sparks(from + dir * 0.4, dir * 2.2, 9 if main else 5, Color(1.0, 0.5, 0.15))
			for k in 3:
				Game.vfx.smoke(from + dir * (0.5 + k * 0.5), 0.45 + k * 0.2, 0.34, Color(0.5, 0.48, 0.45), dir * (4.0 + k * 3.0))
			for k in g.at_once(m.mk):
				_bullet(from, _spread(dir, g.spread), g, dmg, flags, 0)
			if model:
				var out := model.global_basis.x.normalized()
				Game.vfx.casing(from - dir * 0.7 + out * 0.1, out * 3.6 + Vector3.UP * 5.0 + car.linear_velocity * 0.8)
			if m.mk >= 5 and b.count % 3 == 0:
				b.cool = AGAIN
			if car.mine:
				car.shove(-dir * (1.6 if main else 0.5))
			if me:
				Game.cam.kick(0.022, randf_range(-0.006, 0.006))
				Game.cam.shake(0.13)
				Inputs.rumble(0.2, 0.7, 0.1)
		"rocket":
			Game.vfx.flash(from, dir, 0.8, g.colour)
			for k in g.at_once(m.mk):
				Game.shots.launch("rocket", from, _spread(dir, 1.2 + k * 2.5) * g.speed + car.linear_velocity * 0.3, car.slot, car.mine, g, m.mk, dmg,
					{"aoe": g.aoe * car.build.aoe, "child": 4 if m.mk >= 5 else 0, "life": g.range_m / g.speed, "flags": flags})
			if me:
				Game.cam.kick(0.012)
		"mortar":
			Game.vfx.flash(from, dir, 1.4, g.colour)
			for k in g.at_once(m.mk):
				var to := b.aim + (Vector3(randf_range(-3, 3), 0, randf_range(-3, 3)) if k > 0 else Vector3.ZERO)
				var reach := minf(from.distance_to(to), g.range_m)
				to = from + (to - from).normalized() * reach
				var secs := clampf(reach / g.speed, 0.55, 2.2)
				Game.shots.launch("mortar", from, (to - from) / secs + Vector3.UP * 11.0 * secs, car.slot, car.mine, g, m.mk, dmg,
					{"aoe": g.aoe * car.build.aoe, "grav": 22.0, "child": 5 if m.mk >= 5 else 0, "life": 4.0, "flags": flags})
			if me:
				Game.cam.kick(0.02)
				Game.cam.shake(0.12)
		"glob":
			Game.shots.launch("glob", from, _spread(dir, 1.5) * g.speed + Vector3.UP * 2.0, car.slot, car.mine, g, m.mk, dmg,
				{"aoe": g.aoe * car.build.aoe * (1.4 if m.mk >= 3 else 1.0), "grav": 16.0, "size": 0.35, "flags": flags})
		"saw":
			Game.shots.launch("saw", from, dir * g.speed, car.slot, car.mine, g, m.mk, dmg,
				{"pierce": g.pierce + m.mk, "bounces": 2 + (2 if m.mk >= 3 else 0) + (3 if m.mk >= 5 else 0), "size": 0.45, "life": 2.6, "flags": flags | (Foe.BLEED if randf() < 0.5 else 0)})
		"flame":
			_flame(from, dir, g, m, dmg)
		"beam":
			_solder(from, dir, g, m, b, dmg)
		"chain":
			_chain(from, dir, g, m, b, dmg, flags)
		"rail":
			_rail(from, dir, g, m, dmg, flags)
			if me:
				Game.cam.kick(0.035)
				Game.cam.shake(0.3)
				Inputs.rumble(0.5, 1.0, 0.2)
		"papers":
			for k in g.at_once(m.mk):
				Game.shots.launch("papers", from, _spread(dir, 16.0) * g.speed * 0.6 + Vector3.UP * 5.0, car.slot, car.mine, g, m.mk, dmg,
					{"aoe": g.aoe * car.build.aoe, "homing": 5.5, "life": 3.2, "flags": flags | (Foe.HALVED if m.mk >= 5 else 0), "target": b.target if not main else _under(from, dir)})
		"wasps":
			for k in g.at_once(m.mk):
				Game.shots.launch("wasp", from, _spread(dir, 30.0) * g.speed, car.slot, car.mine, g, m.mk, dmg,
					{"homing": 9.0, "life": 5.0, "size": 0.5, "child": 3, "target": _under(from, dir), "flags": flags})
		"finger", "lens", "hole":
			Legends.fire(self, g, m, b, from, dir, dmg, flags)


func _under(from: Vector3, dir: Vector3) -> Foe:
	var got := Game.horde.along(from, dir, 120.0, 2.5)
	return got[0][1] if not got.is_empty() else null


func _world(a: Vector3, b: Vector3) -> Dictionary:
	return Game.shots._world(a, b)


# --- Straight lines ------------------------------------------------------------------------------------------------------------------------

func _bullet(from: Vector3, dir: Vector3, g: Content.Gun, dmg: float, flags: int, pierce: int) -> void:
	var end := from + dir * g.range_m
	var hit := _world(from, end)
	if not hit.is_empty():
		end = hit["position"]
	var line := Game.horde.along(from, dir, from.distance_to(end), 0.14)
	if g.kind == "bullet" and not line.is_empty():
		Game.horde.folk.flies.slips(line, dir, car.mine)      # Shot spreads too far for them.
	Game.rounds.fire(self, g, from, dir, end, hit, line, dmg, flags, pierce)


## One of my rounds has got to somebody.
func arrive(r: Rounds.Round, f: Foe, p: Vector3) -> void:
	if car.mine:
		strike(car.slot, f, r.dmg * (1.0 if r.gone < r.gun.range_m * 0.6 else 0.7), r.flags, r.dir, r.gun.knock)
	_flesh(f, p, r.dir)


## ... or to a wall.
func arrive_world(r: Rounds.Round) -> void:
	if is_instance_valid(r.world["collider"]):
		_hit_world(r.world, r.dir, r.dmg, r.flags, r.gun.knock)


func _flesh(f: Foe, p: Vector3, dir: Vector3) -> void:
	if f.def.stuff == "metal":
		Game.vfx.sparks(p, -dir, 4)
		Sfx.at("bullet_impact_metal", p)
	elif f.def.stuff == "shell":
		if randf() < 0.4:
			Game.vfx.chunks("shell", p, -dir * 4.0, 1)
		Game.vfx.dust(p, -dir * 2.0, 0.6, 0.5, 0.35)
		Sfx.at("block_hit", p, -6.0, randf_range(1.2, 1.5))
	elif f.def.stuff == "plastic":
		Game.vfx.chunks("plastic", p, -dir * 3.0, 1)
		Sfx.at("plastic_hit" if Sfx.has("plastic_hit") else "block_hit", p, -7.0, randf_range(0.95, 1.1) if Sfx.has("plastic_hit") else randf_range(1.7, 2.0))
	elif f.def.brain == "shield" and Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw)).dot(-dir) > 0.45:
		pass
	else:
		Game.vfx.blood(p, dir * 3.0, 4, f.def.stuff)
		Sfx.at("worm_squelch" if f.def.brain == "burrow" else "bullet_impact_flesh", p)


func _hit_world(hit: Dictionary, dir: Vector3, dmg: float, flags: int, knock: float) -> void:
	var o := hit["collider"] as Object
	if o and o.has_method(&"shot_at"):
		if car.mine:
			o.call(&"shot_at", car.slot, dmg, flags, hit["position"], dir, knock)
		Game.vfx.sparks(hit["position"], hit["normal"], 4)
		Sfx.at("bullet_impact_metal", hit["position"])
		return
	if randf() < 0.6:
		Game.vfx.impact(hit["position"], hit["normal"], (hit["normal"] as Vector3).y < 0.4)
		Sfx.at("bullet_impact_dirt", hit["position"], -7.0)


func _rail(from: Vector3, dir: Vector3, g: Content.Gun, m: Build.Mount, dmg: float, flags: int) -> void:
	var end := from + dir * g.range_m
	var hit := _world(from, end)
	if not hit.is_empty():
		end = hit["position"]
		_hit_world(hit, dir, dmg, flags, g.knock)
		Game.vfx.explosion(end, 1.6, false, true)
	Game.vfx.beam(from, end, 1.1, Color(0.1, 0.6, 1.0), 0.42, 0.0)
	Game.vfx.beam(from, end, 0.3, Color(0.45, 0.9, 1.0), 0.55, 0.6)
	Game.trails.leave(from, end, 0.05, 0.05, Color(0.2, 0.7, 1.0, 0.0), 0.75, 1.0, 0.75)
	Game.vfx.flash(from, dir, 1.9, g.colour)
	Game.vfx.light(from.lerp(end, 0.4), g.colour, 5.0, 16.0, 0.2)
	for h: Array in Game.horde.along(from, dir, from.distance_to(end), 0.45):
		if car.mine:
			strike(car.slot, h[1], dmg, flags | Foe.PIERCE_SHIELD | Element.hit(g.element) | (Foe.STUN if m.mk >= 5 else 0), dir, g.knock)
	if car.mine:
		car.shove(-dir * 4.0)
		if m.mk >= 5:
			for k in 5:
				Game.shots.zone("live", from.lerp(end, 0.15 + k * 0.18), 2.0, 2.0, dmg * 0.15, car.slot, true)


func _flame(from: Vector3, dir: Vector3, g: Content.Gun, m: Build.Mount, dmg: float) -> void:
	var reach := g.range_m * (1.35 if m.mk >= 3 else 1.0)
	for k in 3:
		var d := _spread(dir, g.spread * 0.7)
		Game.vfx.flame(from + d * (0.6 + k * 0.7), 0.55 + k * 0.25, d * reach * 1.9 + car.linear_velocity * 0.8, 0.62)
	if randf() < 0.35:
		Game.vfx.light(from + dir * reach * 0.4, Color(1.0, 0.5, 0.2), 3.0, 9.0, 0.12)
	if not car.mine:
		return
	var cone := cos(deg_to_rad(g.spread * 1.5))
	for f in Game.horde.near(from + dir * reach * 0.5, reach * 0.62):
		var to := f.centre() - from
		var d := to.length()
		if d < reach + f.radius() and (d < 2.5 or to.dot(dir) / d > cone - f.radius() / maxf(d, 1.0)) and Game.horde.clear_line(from, f.centre()):
			strike(car.slot, f, dmg, Foe.IGNITE | Foe.PIERCE_SHIELD | Element.hit(g.element), dir, g.knock)


func _solder(from: Vector3, dir: Vector3, g: Content.Gun, m: Build.Mount, b: Barrel, dmg: float) -> void:
	var end := from + dir * g.range_m
	var hit := _world(from, end)
	if not hit.is_empty():
		end = hit["position"]
	var got := Game.horde.along(from, dir, from.distance_to(end), 0.3)
	b.heat = minf(1.0, b.heat + (0.05 if m.mk < 3 else 0.09)) if not got.is_empty() else maxf(0.0, b.heat - 0.05)
	var k := 1.0 + b.heat * HOT
	if m.mk < 5 and not got.is_empty():
		end = from + dir * float(got[0][0])
		got.resize(1)
	for h: Array in got:
		if car.mine:
			strike(car.slot, h[1], dmg * k, Element.hit(g.element) | (Foe.IGNITE if randf() < 0.06 + b.heat * 0.1 else 0), dir, g.knock)
	Game.vfx.beam(from, end, 0.30 + b.heat * 0.26, Color(1.0, 0.24 + b.heat * 0.14, 0.05), 0.09, 0.02)
	Game.trails.dot(from, 0.4 + b.heat * 0.3, Color(1.0, 0.4, 0.1))
	Game.trails.leave(end, end + Vector3.UP * 0.01, 0.55 + b.heat * 0.5, 0.55 + b.heat * 0.5, Color(1.0, 0.35, 0.08, 0.0), 0.07)
	Game.vfx.sparks(end, -dir, 4)
	Game.vfx.light(end - dir * 0.3, g.colour, 1.6 + b.heat * 2.0, 5.0, 0.1)
	if got.is_empty() and not hit.is_empty():
		if hit["collider"] is Object and (hit["collider"] as Object).has_method(&"shot_at"):
			_hit_world(hit, dir, dmg * k, 0, 0.0)


func _chain(from: Vector3, dir: Vector3, g: Content.Gun, m: Build.Mount, b: Barrel, dmg: float, flags: int) -> void:
	var first: Foe = b.target
	if first == null or not first.alive or first.centre().distance_to(from) > g.range_m:
		first = Game.horde.target_for(from, g.range_m, dir, 0.72)
	if first == null:
		var p := from + _spread(dir, 14.0) * randf_range(4.0, 8.0)
		Game.vfx.beam(from, p, 0.10, g.colour, 0.10, 0.7)
		return
	var seen := {}
	var at := from
	var f := first
	for k in g.links(m.mk):
		seen[f.id] = true
		var p := f.centre()
		Game.vfx.beam(at, p, 0.34, Color(0.2, 0.5, 1.0), 0.15, 0.55)
		Game.vfx.beam(at, p, 0.16, Color(0.45, 0.75, 1.0), 0.10, 0.95)
		Game.vfx.sparks(p, Vector3.UP, 3, g.colour)
		if car.mine:
			var dead := strike(car.slot, f, dmg * pow(0.86, k), flags | Foe.PIERCE_SHIELD | Element.hit(g.element) | (Foe.STUN if randf() < 0.12 else 0), (p - at).normalized(), g.knock)
			if dead and m.mk >= 5:
				car.charge(4.0)
		at = p
		f = Game.horde.nearest(p, 10.0, seen)
		if f == null:
			break
	Game.vfx.light(first.centre(), g.colour, 2.5, 8.0, 0.1)


# --- Specials ---------------------------------------------------------------------------------------------------------------------------------

func use_special() -> void:
	var s := special()
	if s == null:
		return
	if gift:
		gift = false
	else:
		if special_stock == special_max():
			special_cool = special_wait()
		special_stock -= 1
	if car.build.fx("special_haste") > 0.0:
		haste = 4.0
	Game.cars.tell_special(car.slot, car.control.aim)


## Runs everywhere. Damage only where the car lives.
func do_special(aim: Vector3) -> void:
	var s := special()
	if s == null:
		return
	var p := car.global_position
	var me := car.slot == Net.my_slot
	match s.id:
		"special_rockets":
			_volley = s.count
			_volley_t = 0.0
		"special_blades":
			_busy = 2.0
			_tick = 0.0
			if car.mine:
				car.shove(-car.global_basis.z * 20.0 * sqrt(car.def.mass) + Vector3.UP * (0.0 if car.grounded else 4.0))
			Sfx.at("shot_saw", p)
		"special_stomper":
			if car.mine:
				Game.shots.blast(p, s.aoe * car.build.aoe, s.dmg * car.build.slam, s.knock, car.slot, Foe.LIFT | Foe.STUN)
				if car.grounded:
					car.shove(Vector3.UP * 7.0 * sqrt(car.def.mass))
			Game.vfx.explosion(p, 6.5, false, true)
			Game.vfx.shock(p, s.aoe * car.build.aoe, Color(1.0, 0.75, 0.45), 0.6)
			Sfx.at("slam_impact", p)
			Game.cam.shake(0.8, p)
		"special_freezer":
			var dir := (aim - p)
			dir.y = 0.0
			dir = dir.normalized()
			Sfx.at("freeze_blast", p)
			for i in 26:
				var d := _spread((dir + Vector3.UP * 0.08).normalized(), 24.0)
				Game.vfx.smoke(p + Vector3.UP + d * 1.5, randf_range(0.8, 1.6), 0.5, Color(0.75, 0.87, 1.0), d * randf_range(12.0, 26.0))
			Game.vfx.light(p + dir * 4.0 + Vector3.UP * 2.0, Color(0.5, 0.8, 1.0), 6.0, 20.0, 0.5)
			if car.mine:
				for f in Game.horde.near(p + dir * s.aoe * 0.5, s.aoe * 0.62 * car.build.aoe):
					var to := f.centre() - p
					to.y = 0.0
					if to.normalized().dot(dir) > 0.55 or to.length() < 4.0:
						strike(car.slot, f, s.dmg, Foe.FREEZE | Foe.PIERCE_SHIELD | Element.hit(s.element), to.normalized(), 0.0)
		"special_coffin":
			Sfx.at("coffin_open", p)
			var from := p + Vector3.UP * 2.2
			var to := aim
			var reach := clampf(from.distance_to(to), 8.0, 60.0)
			to = from + (to - from).normalized() * reach
			to.y = maxf(to.y, Game.ground(to))
			var secs := clampf(reach / s.speed, 0.45, 1.6)
			Legends.coffin(self, from, to, secs, s)
		"special_subwoofer":
			Sfx.at("bass_drop", p)
			for k in 3:
				Game.vfx.shock(p + Vector3.UP * k * 0.4, s.aoe * (0.6 + 0.25 * k), Color(0.75, 0.3, 1.0), 0.3 + 0.13 * k)
			Game.vfx.light(p + Vector3.UP, Color(0.7, 0.3, 1.0), 7.0, 22.0, 0.4)
			Game.cam.shake(0.7, p)
			if car.mine:
				Game.shots.blast(p + Vector3.UP * 0.5, s.aoe * car.build.aoe, s.dmg, s.knock, car.slot, Foe.LIFT)
				if not car.grounded:
					car.shove(Vector3.UP * 9.0)
	if me:
		Inputs.rumble(0.6, 1.0, 0.3)
	vis.special_kick()


func _run_special(dt: float) -> void:
	if _volley > 0:
		_volley_t -= dt
		if _volley_t <= 0.0:
			_volley_t = 0.085
			var s := special()
			var i := s.count - _volley
			_volley -= 1
			var from := vis.special_tip()
			var dir := (car.global_basis * Vector3((i % 3 - 1) * 0.45, 0.9, -0.6)).normalized()
			Game.vfx.flash(from, dir, 0.8, Color(1.0, 0.6, 0.3))
			Sfx.at("shot_rocket", from)
			var tgt: Foe = null
			if car.mine:
				var near_aim := Game.horde.near(car.control.aim, 16.0)
				tgt = near_aim.pick_random() if not near_aim.is_empty() else Game.horde.target_for(car.global_position + Vector3.UP * 2.0, 80.0, (car.control.aim - car.global_position).normalized(), 0.1)
			Game.shots.launch("missile", from, dir * s.speed * 0.8 + car.linear_velocity * 0.5, car.slot, car.mine, s, 1, s.dmg,
				{"aoe": s.aoe * car.build.aoe, "homing": 6.5, "life": 3.5, "target": tgt})
	if _busy > 0.0:
		_busy -= dt
		_tick -= dt
		if _tick <= 0.0:
			_tick = 0.1
			var s := special()
			var p := car.global_position + Vector3.UP * 0.7
			if car.mine:
				for f in Game.horde.near(p, s.aoe * 0.75 * car.build.aoe):
					var d := (f.centre() - p).normalized()
					strike(car.slot, f, s.dmg * 0.34, Foe.BLEED | Foe.PIERCE_SHIELD, (d + Vector3.UP * 0.4).normalized(), s.knock)
			for k in 3:
				var a := _busy * 26.0 + k * TAU / 3.0
				var q := p + Vector3(cos(a), 0, sin(a)) * s.aoe * 0.7
				Game.vfx.beam(q, p + Vector3(cos(a - 1.1), 0, sin(a - 1.1)) * s.aoe * 0.7, 0.35, Color(0.85, 0.9, 1.0), 0.12)
			Game.vfx.dirt(car.global_position, Vector3.UP * 3.0, 2)
