class_name Burrow
extends Node
## The one that lives under the ground. It comes as a ridge in the sand, breaks through where a car is about to be, stands
## there for a while and snaps at whoever is near it, and is gone again. While it is down there nobody can do anything to it.
## The host decides where and when. What that does to a car is judged on the machine that drives it.

enum W { BURST, BITE, DIVE }

const WIDE := 3.7                      ## Whoever is this close to where it comes through, flies.
const DASH := 15.0                     ## So far away from there it may still be when it makes up its mind.
const BITE := 2.0                      ## Reach of its mouth round the point it bites at.
const HOLD := 10.0                     ## How far it gets, standing in its hole.
const S := Foe.S

var horde: Horde
var bursts := 0                        ## For tests: how often it came through, how often that got somebody, and the same for bites.
var caught := 0
var bites := 0
var bitten := 0
var _due: Array[Array] = []            ## [when, what, foe id, where]


func _init() -> void:
	name = "Burrow"


func clear() -> void:
	_due.clear()


# --- On the host ------------------------------------------------------------------------------------------------------------------

func think(f: Foe, dt: float, now: float) -> void:
	f.pull = Vector3.ZERO
	match f.state:
		S.MOVE:
			_travel(f, dt, now)
		S.WINDUP:
			# The rest of the way to where it comes up.
			var to := f.goal - f.pos
			to.y = 0.0
			var left := maxf(f.ready_at - 0.3 - now, dt)
			f.vel = to / left if to.length() > 0.1 else Vector3.ZERO
			f.vel = f.vel.limit_length(30.0)
			f.pos += (f.vel * dt).limit_length(to.length())
			f.pos.y = horde.data.height(f.pos.x, f.pos.z)
			if now >= f.ready_at:
				f.pos = f.goal
				f.vel = Vector3.ZERO
				f.burn = 0.0
				horde._go(f, S.STRIKE)
				f.lunge_end = now + randf_range(6.5, 9.5)
				f.ready_at = now + 1.3
				f.blink_at = now
		S.STRIKE:
			_stand(f, dt, now)
		S.DOWN:
			f.vel = Vector3.ZERO
			if f.t > BaitModel.IN_SECS:
				horde._go(f, S.MOVE)
				f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.4)
		_:
			horde._go(f, S.MOVE)


func _travel(f: Foe, dt: float, now: float) -> void:
	var c := horde._target(f, now)
	var data := horde.data
	var want := Vector3.ZERO
	if c == null or horde.calm:
		f.wander += randf_range(-1.0, 1.0) * dt
		want = Vector3(cos(f.wander), 0.0, sin(f.wander)) * f.def.speed * 0.4
	else:
		var v := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
		var to := c.global_position - f.pos
		to.y = 0.0
		var d := to.length()
		# Down there nothing is in its way. It goes for where the car will be, and it is in a hurry while it is far behind.
		to += v * clampf(d / 26.0, 0.3, 1.6)
		want = to.limit_length(1.0) * f.def.speed * horde.pace * (1.0 + 0.95 * smoothstep(30.0, 75.0, d))
		if d < 9.0 and now < f.ready_at:
			want = Vector3(-to.z, 0.0, to.x).normalized() * f.side * f.def.speed * 0.7      # Round and round, until it feels like it.
		if now >= f.ready_at and c.safe <= 0.0:
			var at := c.global_position + v * f.def.windup * randf_range(0.75, 0.95)
			if Vector2(at.x - f.pos.x, at.z - f.pos.z).length() < DASH:
				at = _soft(at)
				if at != Vector3.INF:
					f.goal = at
					f.vel = Vector3.ZERO
					f.ready_at = now + f.def.windup
					horde._go(f, S.WINDUP)
					bursts += 1
					horde.tell_worm(f, W.BURST, f.ready_at, at)
					return
				f.ready_at = now + 0.4
	f.vel = f.vel.lerp(want, 1.0 - exp(-2.8 * dt))
	f.pos += f.vel * dt
	f.pos.x = clampf(f.pos.x, -200.0, 200.0)
	f.pos.z = clampf(f.pos.z, -200.0, 200.0)
	f.pos.y = data.height(f.pos.x, f.pos.z)
	if f.vel.length() > 1.0:
		f.yaw = rotate_toward(f.yaw, atan2(-f.vel.x, -f.vel.z), 5.0 * dt)


## Ground it can get through, here or close by: no concrete, no wall, no bridge above, not too steep.
func _soft(p: Vector3) -> Vector3:
	for i in 13:
		var q := p
		if i > 0:
			q += Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 6.0 + (0.5 if i > 6 else 0.0)) * (3.0 if i <= 6 else 6.0)
		if _takes(q):
			return horde.data.on_ground(q.x, q.z)
	return Vector3.INF


func _takes(p: Vector3) -> bool:
	var data := horde.data
	if absf(p.x) > 198.0 or absf(p.z) > 198.0 or data.normal(p.x, p.z).y < 0.86:
		return false
	for i in 7:
		var q := p + (Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 6.0) * 2.4 if i < 6 else Vector3.ZERO)
		if data.is_blocked(q.x, q.z) or data.is_hole(q.x, q.z):
			return false
	var g := data.on_ground(p.x, p.z)
	return horde.clear_line(g + Vector3.UP * 0.7, g + Vector3.UP * 9.5)


func _stand(f: Foe, dt: float, now: float) -> void:
	f.vel = Vector3.ZERO
	var c := horde._target(f, now)
	var m := f.node as BaitModel
	var busy := m != null and now < m.bite_at + BaitModel.STAY + BaitModel.BACK * 0.6
	if f.stun > 0.0 or f.frost > 0.0:
		f.ready_at = maxf(f.ready_at, now + 0.5)
		return
	var flat := Vector2(999.0, 0.0)
	if c:
		flat = Vector2(c.global_position.x - f.pos.x, c.global_position.z - f.pos.z)
		if not busy:
			f.yaw = rotate_toward(f.yaw, atan2(-flat.x, -flat.y), 3.2 * dt)
		if flat.length() < 24.0:
			f.blink_at = now
	if busy:
		return
	# It has had enough, or there is nobody left to look at.
	if now > f.lunge_end or now > f.blink_at + 2.2 or horde.calm and f.t > 1.0:
		horde.tell_worm(f, W.DIVE, now, f.pos)
		f.burn = 0.0
		horde._go(f, S.DOWN)
		return
	if c == null or now < f.ready_at or horde.calm:
		return
	var at := c.global_position + Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * BaitModel.REAR * randf_range(0.7, 0.95)
	var to := at - f.pos
	var far := Vector2(to.x, to.z).length()
	if flat.length() > HOLD + 3.0 or far > HOLD + 1.0 or to.y > 7.0:
		return
	var k := clampf(far, BaitModel.NEAREST * f.size, HOLD) / maxf(far, 0.1)
	at = Vector3(f.pos.x + to.x * k, at.y, f.pos.z + to.z * k)
	at.y = maxf(at.y, horde.data.height(at.x, at.z))
	bites += 1
	f.yaw = atan2(-to.x, -to.z)
	f.ready_at = now + BaitModel.REAR + BaitModel.STAY + BaitModel.BACK + randf_range(0.2, 0.9) * f.def.cooldown * 0.5
	horde.tell_worm(f, W.BITE, now + BaitModel.REAR, at)


# --- Everywhere -------------------------------------------------------------------------------------------------------------------

func told(f: Foe, what: int, at: float, p: Vector3) -> void:
	var m := f.node as BaitModel
	if m == null:
		return
	match what:
		W.BURST:
			m.mark(p, at)
			if Game.my_car() and Game.hud and Game.my_car().alive and Game.my_car().global_position.distance_to(p) < 14.0:
				Game.hud.word(p + Vector3.UP * 1.5, "MOVE!", Color(1.0, 0.3, 0.15))
			_due.append([at, what, f.id, p])
		W.BITE:
			m.bite(p, at)
			_due.append([at, what, f.id, p])
		W.DIVE:
			m.dive(at)


func _physics_process(_dt: float) -> void:
	if horde.data == null or Engine.get_physics_frames() % 2 != 0:
		return
	var now := Net.now()
	for f in horde.worms:
		if f.kind:
			continue                         # The rat sees to that itself.
		var m := f.node as BaitModel
		f.under = m == null or m.grown(now) < 0.12
		if m:
			f.spine = m.spine
	for i in range(_due.size() - 1, -1, -1):
		var d := _due[i]
		if now < float(d[0]):
			continue
		_due.remove_at(i)
		var f: Foe = horde.foes.get(d[2])
		if f and f.alive and f.doomed <= 0.0:
			if int(d[1]) == W.BURST:
				_burst(f, d[3])
			elif f.stun <= 0.0 and f.frost <= 0.0:
				_bite(f, d[3])


func _burst(f: Foe, p: Vector3) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var off := c.global_position - p
		var high := off.y
		off.y = 0.0
		var d := off.length()
		if d > WIDE or high < -2.5 or high > (7.0 if d < 1.8 else 2.5):
			continue
		var k := 1.0 - 0.45 * d / WIDE
		caught += 1
		Game.cars.hurt(c.slot, f.def.dmg * horde.dmg_scale * k, p, f.def.id, (off.normalized() * 6.0 + Vector3.UP * (9.0 + 6.0 * k)) * sqrt(c.def.mass))
		c.shove(Vector3.ZERO, c.global_basis.x * randf_range(-3.0, 3.0) + c.global_basis.z * randf_range(-3.5, 3.5))
		if c.slot == Net.my_slot:
			Inputs.rumble(1.0, 1.0, 0.5)
	if multiplayer.is_server():
		for o in horde.near(p, WIDE):
			if o != f and not o.boss and o.def.mass < 1.0 and o.rides < 0:
				var out := o.pos - p
				out.y = 0.0
				horde.throw(o, out.normalized() * randf_range(3.0, 8.0) + Vector3.UP * randf_range(9.0, 14.0))
				horde._take(o, 25.0 * horde.hp_scale, Foe.RAM, Vector3.UP, 6.0, -1)


func _bite(f: Foe, p: Vector3) -> void:
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or Horde.car_gap(c, p + Vector3.UP * 0.5) > BITE or c.global_position.y > p.y + 3.0:
			continue
		bitten += 1
		var off := c.global_position - f.show
		off.y = 0.0
		Sfx.at("worm_bite", c.global_position, 4.0)
		Game.vfx.sparks(c.middle(), Vector3.UP, 16)
		Game.cars.hurt(c.slot, f.def.dmg * 0.8 * horde.dmg_scale, f.show, f.def.id, (off.normalized().rotated(Vector3.UP, randf_range(-0.8, 0.8)) * 7.0 + Vector3.UP * 7.0) * sqrt(c.def.mass))
		c.shove(Vector3.ZERO, Vector3.UP * randf_range(-4.0, 4.0))
		if c.slot == Net.my_slot:
			Inputs.rumble(0.9, 1.0, 0.35)
