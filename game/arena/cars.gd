class_name Cars
extends Node3D
## All cars on the map: who simulates which, sending my own, showing the others.

const SEND_EVERY := 4                ## Physics ticks between states: 30 a second.
const RECORD := 42                   ## Bytes in one car's state.

const REVIVE_REACH := 10.0           ## How wide the circle around a dead car is.
const REVIVE_SLACK := 1.2            ## A car counts as soon as its nose is in it.
const UP_PUSH := 11.0                 ## How far a car that comes back throws whatever stands round it.
const FALL_OFF := 2.4                ## Seconds after which a dead car leaves a place nobody can drive to.
const FALL_COST := 0.12               ## Part of its health a car leaves on the floor of the pub.

signal spawned(slot: int)
signal gone(slot: int)
signal hurt_by(slot: int, amount: float, from: Vector3)
signal healed(slot: int, gain: float)                            ## Where the car lives. What it really got.
signal went_down(slot: int, cause: String)
signal came_back(slot: int)

var why := ""                          ## What the last hurt_by was about...
var made := Element.NONE               ## ...and what it was made of.
var who := ""                          ## Whose doing the next one is, when that is not clear from what it is.

var all: Dictionary[int, Car] = {}
var visuals: Dictionary[int, CarVisual] = {}
var builds: Dictionary[int, Build] = {}
var _rings: Dictionary[int, ReviveRing] = {}
var _tick := 0


func get_car(slot: int) -> Car:
	return all.get(slot)


func alive_cars() -> Array[Car]:
	var out: Array[Car] = []
	for c: Car in all.values():
		if c.alive:
			out.append(c)
	return out


func nearest_alive(p: Vector3, reach := 1e9) -> Car:
	var best: Car = null
	var bd := reach * reach
	for c: Car in all.values():
		if c.alive:
			var d := c.global_position.distance_squared_to(p)
			if d < bd:
				bd = d
				best = c
	return best


## Puts a car on the map on this machine. Every machine does this for every player.
func spawn(slot: int, build: Build, at: Transform3D) -> Car:
	remove(slot)
	var c := Car.new()
	add_child(c)
	builds[slot] = build
	c.setup(slot, build, Net.owns_slot(slot))
	c.place(at)
	c.global_transform = at
	var p: Net.Player = Net.players.get(slot)
	c.look = p.worn if p else {}
	var v := CarVisual.make(build.car, c.look)
	v.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	v.scale = Vector3.ONE * CarModels.SIZE * c.big
	v.add_headlights()
	v.bolt(build)
	c.add_child(v)
	all[slot] = c
	visuals[slot] = v
	c.arsenal = Arsenal.make(c, v)
	c.add_child(c.arsenal)
	c.gadgets = Gadgets.make(c, v)
	c.add_child(c.gadgets)
	c.add_child(CarFx.make(c, v))
	if build.car == "mr_drippy":
		c.add_child(HealLight.make(c))
	c.landed.connect(func(_fall: float, drop: float) -> void:
		if c.mine:
			Perks.landed(c, drop))
	c.slammed.connect(func(power: float) -> void: _slam(c, power))
	c.crashed.connect(func(speed: float, lost: float, where: Vector3) -> void: _crash(c, speed, lost, where))
	c.safe = 2.5
	c.reset_physics_interpolation()
	spawned.emit(slot)
	return c


func remove(slot: int) -> void:
	_drop_ring(slot)
	if all.has(slot):
		all[slot].queue_free()
		all.erase(slot)
		visuals.erase(slot)
		builds.erase(slot)
		gone.emit(slot)


func clear() -> void:
	for s: int in all.keys():
		remove(s)


func _process(dt: float) -> void:
	for s: int in all:
		visuals[s].animate(all[s], dt)


# --- Getting hurt -------------------------------------------------------------------------------------------------------

## Something reached a car. Only counts on the machine that owns it, which then tells the rest.
func hurt(slot: int, dmg: float, from: Vector3, cause: String, push := Vector3.ZERO, element := Element.NONE) -> void:
	var c := get_car(slot)
	var by := who if who != "" else cause
	who = ""
	if c == null or not c.mine or not c.alive:
		return
	if push != Vector3.ZERO:
		c.shove(push)
	if c.safe > 0.0:
		return
	dmg = Perks.soften(c, dmg, element)
	dmg = minf(dmg, c.full_hp() * (CarTuning.ONE_BLOW if cause != "inspection" else 1.0))
	if dmg <= 0.0:
		return
	if c.shield > 0.0:
		var eat := minf(c.shield, dmg)
		c.shield -= eat
		dmg -= eat
	c.hp -= dmg
	c.last_hurt = Net.now()
	visuals[slot].hurt_flash(clampf(dmg / 12.0, 0.1, 1.0))
	why = by
	made = element
	hurt_by.emit(slot, dmg, from)
	Perks.was_hit(c, dmg)
	if c.hp <= 0.0:
		if c.build.fx("airbag") > c.airbags:
			c.airbags += 1
			c.hp = c.max_hp() * 0.35
			c.safe = 1.5
			tell_boom(c.global_position + Vector3.UP, 12.0, slot)
			Game.shots.blast(c.global_position, 14.0, 40.0, 26.0, slot, Foe.LIFT)
			return
		c.hp = 0.0
		if int(c.build.fx("lives")) > c.lives_used:
			# The payphone rings. It is for you.
			c.lives_used += 1
			revive(slot, 0.5)
			if slot == Net.my_slot and Game.hud:
				Game.hud.word(c.global_position + Vector3.UP * 2.4, "CHARGES REVERSED", Color(0.7, 1.0, 0.3))
			return
		_down.rpc(slot, by)


## `steady`: a little all the time. That is not news every time.
func heal(slot: int, amount: float, steady := false) -> void:
	var c := get_car(slot)
	if c == null or not c.mine or not c.alive:
		return
	var had := c.hp
	c.hp = clampf(c.hp + amount, c.hp, maxf(c.hp, c.max_hp()))
	if c.hp > had and not steady:
		healed.emit(slot, c.hp - had)


@rpc("any_peer", "call_local", "reliable", 4)
func _down(slot: int, cause: String) -> void:
	var c := get_car(slot)
	if c == null or not _from_owner(slot) or not c.alive and c.down_t > 0.0:
		return
	c.alive = false
	c.hp = 0.0
	c.dents += 1
	c.down_t = 0.001
	c.revive = 0.0
	Game.vfx.explosion(c.global_position + Vector3.UP * 0.6, 3.4, true)
	Game.vfx.chunks("metal", c.global_position + Vector3.UP, Vector3.UP * 7.0, 12)
	Sfx.at("car_death", c.global_position)
	if c.mine:
		c.shove(Vector3.UP * 6.0, Vector3(randf_range(-3, 3), randf_range(-3, 3), randf_range(-3, 3)))
	went_down.emit(slot, cause.left(20))


## Back on its wheels with part of its health.
func revive(slot: int, share: float) -> void:
	_up.rpc(slot, share)


@rpc("any_peer", "call_local", "reliable", 4)
func _up(slot: int, share: float) -> void:
	var c := get_car(slot)
	if c == null or (not _from_owner(slot) and multiplayer.get_remote_sender_id() not in [0, 1]):
		return
	c.alive = true
	c.down_t = 0.0
	c.revive = 0.0
	c.helped = 0
	_drop_ring(slot)
	c.hp = c.max_hp() * clampf(share, 0.05, 1.0)
	c.battery = maxf(c.battery, c.build.battery * 0.5)
	c.safe = 2.5
	c.stunned = 0.0
	Game.vfx.sparks(c.global_position + Vector3.UP, Vector3.UP, 24, Color(0.7, 1.0, 0.3))
	Sfx.at("jumpstart_done", c.global_position)
	if slot == Net.my_slot and c.dented() > 0.0:
		Sfx.ui("dent")
		Sfx.dale("dented", 1, 150.0)
		if Game.hud:
			Game.hud.note("Dented. %d health less until the shop repairs it" % roundi(c.full_hp() - c.max_hp()), Look.RED)
	make_room(c)
	came_back.emit(slot)


## Whatever stands round a car that comes back into the fight goes flying, or it would be down before it has turned a wheel.
func make_room(c: Car) -> void:
	Game.vfx.shock(c.global_position, UP_PUSH, Color(0.7, 1.0, 0.2), 0.5)
	if c.mine:
		Game.shots.blast(c.global_position, UP_PUSH, 20.0, 22.0, c.slot, Foe.LIFT)


func _from_owner(slot: int) -> bool:
	var from := multiplayer.get_remote_sender_id()
	return Net.players.has(slot) and (from == 0 or from == Net.players[slot].peer)


## Is this car inside the circle of that dead one? As wide as it is drawn, and as high as a good jump.
static func in_circle(o: Car, dead: Car) -> bool:
	var d := o.global_position - dead.global_position
	return absf(d.y) < 6.0 and Vector2(d.x, d.z).length() < REVIVE_REACH + REVIVE_SLACK


func _drop_ring(slot: int) -> void:
	if _rings.has(slot):
		_rings[slot].queue_free()
		_rings.erase(slot)


## Dead batteries: somebody has to stay inside the circle around them. Every machine can see who is where, so all show the
## same progress; the owner of the dead car has the last word.
func _watch_downed(dt: float) -> void:
	for c: Car in all.values():
		c.safe = maxf(0.0, c.safe - dt)
		if c.alive or c.down_t <= 0.0:
			continue
		c.down_t += dt
		if c.mine and c.down_t >= FALL_OFF and c.down_t - dt < FALL_OFF:
			_fall_off(c)
		# Alone at the table there is nobody to come.
		if Net.players.size() > 1 and not _rings.has(c.slot):
			_rings[c.slot] = ReviveRing.make(c)
			add_child(_rings[c.slot])
		var help := 0
		for o: Car in all.values():
			if o != c and o.alive and in_circle(o, c):
				help += 1
				if randf() < dt * 14.0:
					Game.vfx.beam(o.global_position + Vector3.UP, c.global_position + Vector3.UP, 0.12, Color(0.6, 0.9, 1.0), 0.1, 0.6)
		c.helped = help
		if help > 0:
			c.revive = minf(1.0, c.revive + dt / c.jump_secs() * (1.0 + 0.35 * (help - 1)))
			if c.revive >= 1.0 and c.mine:
				revive(c.slot, Difficulty.at().revive_hp)
		else:
			c.revive = maxf(0.0, c.revive - dt * 0.4)


## A dead battery on top of a rock, a roof or a motorway would be out of everybody's reach. Gravity helps.
func _fall_off(c: Car) -> void:
	var d := Game.arena.map.data
	var p := c.global_position
	if d.tunnel_at(p) >= 0.0 or (p.y - d.height(p.x, p.z) < 2.6 and Game.horde.flow.on_land(p.x, p.z)):
		return
	var q := Game.horde.flow.nearest_land(p.x, p.z)
	if q == Vector2.INF:
		return
	Game.vfx.smoke(p + Vector3.UP * 0.5, 2.4, 0.6)
	c.place(Transform3D(Basis(Vector3.UP, c.global_basis.get_euler().y), Vector3(q.x, maxf(d.height(q.x, q.y) + 1.6, minf(p.y, d.height(q.x, q.y) + 7.0)), q.y)))


func _slam(c: Car, power: float) -> void:
	var r := (5.5 + power * 4.0) * (c.build.aoe if c.build else 1.0)
	if c.mine:
		Game.shots.blast(c.global_position, r, (38.0 + power * 46.0) * c.build.slam, 9.0 + power * 6.0, c.slot, Foe.LIFT)
		tell_shock(c.slot, r)


## Into a wall with a hundred on the clock. It hurts a little, and it is never what finishes a car off.
func _crash(c: Car, speed: float, lost: float, where: Vector3) -> void:
	if Net.now() < c.crash_at or c.safe > 0.0 or not c.alive:
		return
	c.crash_at = Net.now() + CarTuning.CRASH_REST
	var k := clampf(inverse_lerp(CarTuning.CRASH_SPEED, CarTuning.BOOST_SPEED, speed), 0.0, 1.0)
	var dmg := c.max_hp() * lerpf(CarTuning.CRASH_HURT.x, CarTuning.CRASH_HURT.y, k) * clampf(lost / speed, 0.4, 1.0) * HouseRules.of("wall")
	hurt(c.slot, minf(dmg, c.hp - 1.0), where, "wall")


## For whoever is wedged somewhere: back to where it last drove freely. The hand that does this has done it before.
func put_back(c: Car) -> void:
	if not c.mine or not c.alive or Game.arena.map == null:
		return
	var d := Game.arena.map.data
	var from := c.global_position
	var to := c.free_spot()
	if not to.is_finite() or to.distance_to(from) < 5.0:
		var q := Game.horde.flow.nearest_land(from.x + randf_range(-14, 14), from.z + randf_range(-14, 14))
		if q == Vector2.INF:
			return
		to = Vector3(q.x, d.height(q.x, q.y), q.y)
	Game.vfx.smoke(from + Vector3.UP * 0.5, 2.4, 0.6)
	var way := to - from
	c.place(Transform3D(Basis(Vector3.UP, atan2(-way.x, -way.z)), to + Vector3.UP * 1.4))
	c.safe = maxf(c.safe, 0.8)
	c.stunned = 0.0
	Game.vfx.smoke(to + Vector3.UP * 0.5, 2.4, 0.6)
	Sfx.at("car_place_on_table", to)


# --- Off the edge ---------------------------------------------------------------------------------------------------------

var _under_t: Dictionary[int, int] = {}


## The table ends somewhere. Whoever finds out has their car in their hand again and puts it down where they like. When
## nobody can do that just now, it goes back to where the ground last held it.
func _fetch_fallen() -> void:
	var d := Game.arena.map.data if Game.arena.map else null
	if d == null:
		return
	for s: int in all:
		var c := all[s]
		if not c.mine:
			continue
		var p := c.global_position
		var lost := p.y < -40.0 or (absf(p.x) > MapData.HALF + 14.0 or absf(p.z) > MapData.HALF + 14.0) and p.y < 2.0
		if not lost and p.is_finite():
			_under_t[s] = int(_under_t.get(s, 0)) + 1 if d.buried(p + c.global_basis.y * 0.5) else 0
			if _under_t[s] >= 3:
				# Not the driver's fault: straight back up, no charge.
				_under_t[s] = 0
				push_warning("car %d was under the ground at %s" % [s, p])
				c.place(Transform3D(Basis(Vector3.UP, c.global_basis.get_euler().y), Vector3(p.x, d.height(p.x, p.z) + 1.6, p.z)))
			continue
		if s == Net.my_slot and Game.run.can_pick_up(c):
			Game.run.pick_up(c)
			return                                  # It is not one of `all` any more.
		var back := c.safe_spot()
		if not back.is_finite() or not d.inside(back.x, back.z, 20.0):
			back = Vector3(clampf(p.x, -180.0, 180.0), 0.0, clampf(p.z, -180.0, 180.0)) if p.is_finite() else Vector3.ZERO
			back.y = d.height(back.x, back.z)
		# Facing the middle, so nobody drives straight off again.
		var yaw := atan2(back.x, back.z)
		c.place(Transform3D(Basis(Vector3.UP, yaw), back + Vector3.UP * 1.6))
		c.stunned = 0.0
		if c.alive:
			c.hp = maxf(1.0, c.hp - c.max_hp() * FALL_COST)
			c.safe = 1.5
			why = "edge"
			made = Element.NONE
			hurt_by.emit(s, 10.0, back)
		if s == Net.my_slot:
			Sfx.dale("left_table", 2, 12.0)


# --- Horn and ping -----------------------------------------------------------------------------------------------------------

var pings: Dictionary[int, Array] = {}


func tell_ping(slot: int, p: Vector3) -> void:
	_ping_at.rpc(slot, p)


@rpc("any_peer", "call_local", "reliable", 4)
func _ping_at(slot: int, p: Vector3) -> void:
	var c := get_car(slot)
	if c == null or not _from_owner(slot) or not p.is_finite():
		return
	pings[slot] = [p, Net.now() + 5.0]
	Sfx.at(str(c.look.get("horn", "horn_a")), c.global_position, 2.0)
	Sfx.ui("ping", -6.0)


# --- Small messages every machine shows ------------------------------------------------------------------------------------

func tell_special(slot: int, aim: Vector3) -> void:
	_special.rpc(slot, aim)


@rpc("any_peer", "call_local", "reliable", 4)
func _special(slot: int, aim: Vector3) -> void:
	var c := get_car(slot)
	if c and _from_owner(slot) and aim.is_finite():
		c.arsenal.do_special(aim)


func tell_boom(p: Vector3, r: float, slot: int) -> void:
	_boom.rpc(p, r, slot)


@rpc("any_peer", "call_local", "unreliable", 4)
func _boom(p: Vector3, r: float, _slot: int) -> void:
	if p.is_finite() and Game.arena.map:
		Game.vfx.explosion(p, clampf(r, 0.5, 16.0) * 0.8)


func tell_shock(slot: int, r: float) -> void:
	_shock.rpc(slot, r)


@rpc("any_peer", "call_local", "unreliable", 4)
func _shock(slot: int, r: float) -> void:
	var c := get_car(slot)
	if c == null:
		return
	r = clampf(r, 1.0, 40.0)
	Game.vfx.explosion(c.global_position, r * 0.42, false, true)
	Game.vfx.shock(c.global_position, r, Color(1.0, 0.8, 0.55), 0.45)
	Sfx.at("slam_impact", c.global_position)


## Mall Katana: every flip lets go of a blade.
func tell_blade(slot: int, from: Vector3, dir: Vector3) -> void:
	_blade.rpc(slot, from, dir)


@rpc("any_peer", "call_local", "unreliable", 4)
func _blade(slot: int, from: Vector3, dir: Vector3) -> void:
	var c := get_car(slot)
	if c == null or not _from_owner(slot) or not from.is_finite() or not dir.is_finite() or dir.length() < 0.1:
		return
	Game.shots.launch("blade", from, dir.normalized() * 62.0, slot, c.mine, null, 1, 75.0 * maxf(c.build.fx("blade_flip"), 1.0),
		{"pierce": 99, "size": 1.7, "life": 0.8, "knock": 7.0, "flags": Foe.BLEED | Foe.PIERCE_SHIELD})
	Sfx.at("shot_saw", from, -3.0, 1.4)


## Drags enemies towards a place for a while. The host does the dragging.
func tell_pull(p: Vector3, r: float, secs: float) -> void:
	_pull.rpc_id(1, p, r, secs)


var _pulls: Array[Array] = []


@rpc("any_peer", "call_local", "reliable", 4)
func _pull(p: Vector3, r: float, secs: float) -> void:
	if multiplayer.is_server() and p.is_finite():
		_pulls.append([p, clampf(r, 1.0, 40.0), Net.now() + clampf(secs, 0.1, 6.0)])


func _run_pulls(dt: float) -> void:
	for i in range(_pulls.size() - 1, -1, -1):
		var q := _pulls[i]
		if Net.now() > float(q[2]):
			_pulls.remove_at(i)
			continue
		var p: Vector3 = q[0]
		for f in Game.horde.near(p, q[1]):
			if f.def.mass > 1.2:
				continue
			var to := p - f.pos
			to.y = 0.0
			f.vel = f.vel.lerp(to.normalized() * minf(to.length() * 4.0, 24.0), 1.0 - exp(-9.0 * dt))


## Tractor Beam: whoever is behind a car on nitro comes along. On the host.
func _run_tractors(dt: float) -> void:
	for c: Car in all.values():
		if not c.alive or not c.boosting or c.build.fx("drag") <= 0.0:
			continue
		var back := c.global_position + c.global_basis.z * 8.0
		for f in Game.horde.near(back, Build.tow_reach(c.build.fx("drag"))):
			if f.def.mass > 1.2 or f.boss:
				continue
			var to := c.global_position + c.global_basis.z * 3.5 - f.pos
			to.y = 0.0
			f.vel = f.vel.lerp(c.linear_velocity * 0.9 + to.normalized() * minf(to.length() * 3.0, 16.0), 1.0 - exp(-7.0 * dt))
			if f.hit_by < 0:
				f.hit_by = c.slot


## The build changed (shop, crate, gift): tell everybody, so that they see it bolted on.
func tell_build(slot: int) -> void:
	_build.rpc(slot, builds[slot].pack())


@rpc("any_peer", "call_local", "reliable", 4)
func _build(slot: int, d: Dictionary) -> void:
	if not (_from_owner(slot) or multiplayer.get_remote_sender_id() in [0, 1]):
		return
	var c := get_car(slot)
	if c == null:
		Game.run.keep_build(slot, d)
		return
	var b := Build.unpack(d)
	b.car = c.build.car
	c.build = b
	builds[slot] = b
	var was := c.big
	c.refresh()
	c.arsenal.rebuild()
	visuals[slot].bolt(b)
	if c.big != was:
		_resize(c, was)
	c.gadgets.refit()


## It has just become bigger or smaller. A bigger one needs a bit of air under it, or it would be stuck in the ground.
func _resize(c: Car, was: float) -> void:
	var v := visuals[c.slot]
	v.create_tween().tween_property(v, "scale", Vector3.ONE * CarModels.SIZE * c.big, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if c.mine and c.big > was:
		c.place(Transform3D(c.global_basis.orthonormalized(), c.global_position + Vector3.UP * (0.25 + (c.big - was) * 0.6)), c.linear_velocity)


func _physics_process(dt: float) -> void:
	_tick += 1
	_watch_downed(dt)
	if _tick % 12 == 0:
		_fetch_fallen()
	if not _pulls.is_empty():
		_run_pulls(dt)
	if multiplayer.is_server():
		_run_tractors(dt)
	if not Net.online or _tick % SEND_EVERY != 0:
		return
	var out := StreamPeerBuffer.new()
	var n := 0
	for s: int in all:
		if all[s].mine:
			_write(out, s, all[s])
			n += 1
	if n > 0:
		_states.rpc(out.data_array)


static func _write(o: StreamPeerBuffer, slot: int, c: Car) -> void:
	o.put_u8(slot)
	o.put_float(Net.now())
	var p := c.global_position
	o.put_float(p.x)
	o.put_float(p.y)
	o.put_float(p.z)
	var q := c.global_basis.get_rotation_quaternion()
	for v: float in [q.x, q.y, q.z, q.w]:
		o.put_16(roundi(clampf(v, -1.0, 1.0) * 32767.0))
	for v: float in [c.linear_velocity.x, c.linear_velocity.y, c.linear_velocity.z]:
		o.put_half(v)
	o.put_u8(c.flags())
	o.put_8(roundi(clampf(c.steer_now, -1.0, 1.0) * 100.0))
	o.put_half(c.hp)
	o.put_u8(mini(c.dents, 255))
	o.put_u8(roundi(clampf(c.battery, 0.0, 255.0)))
	# Where the main gun points and whether it is firing: the others work the rest out themselves.
	var a := (c.control.aim - p)
	o.put_half(atan2(-a.x, -a.z))
	o.put_half(atan2(a.y, Vector2(a.x, a.z).length()))
	o.put_u8((1 if c.control.fire and c.alive else 0))


static func _read(i: StreamPeerBuffer) -> Dictionary:
	var d := {}
	d["slot"] = i.get_u8()
	d["t"] = i.get_float()
	d["p"] = Vector3(i.get_float(), i.get_float(), i.get_float())
	d["q"] = Quaternion(i.get_16() / 32767.0, i.get_16() / 32767.0, i.get_16() / 32767.0, i.get_16() / 32767.0).normalized()
	d["v"] = Vector3(i.get_half(), i.get_half(), i.get_half())
	d["f"] = i.get_u8()
	d["s"] = i.get_8() / 100.0
	d["hp"] = i.get_half()
	d["d"] = i.get_u8()
	d["b"] = i.get_u8()
	d["yaw"] = i.get_half()
	d["pitch"] = i.get_half()
	d["fire"] = i.get_u8()
	return d


@rpc("any_peer", "call_remote", "unreliable_ordered", 1)
func _states(data: PackedByteArray) -> void:
	var from := multiplayer.get_remote_sender_id()
	var i := StreamPeerBuffer.new()
	i.data_array = data
	while i.get_available_bytes() >= RECORD:
		var d := _read(i)
		var slot := int(d["slot"])
		var c := get_car(slot)
		# Only the owner may move a car.
		if c == null or c.mine or not Net.players.has(slot) or Net.players[slot].peer != from:
			continue
		c.push_state(d)
		c.control.fire = int(d["fire"]) & 1 != 0
		var dir := Basis.from_euler(Vector3(float(d["pitch"]), float(d["yaw"]), 0.0)) * Vector3.FORWARD
		c.control.aim = (d["p"] as Vector3) + dir * 60.0
