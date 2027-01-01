class_name BotDriver
extends Node
## Drives a car nobody is holding. Uses the same controls as a person, with a person's reaction time.

var car: Car
var goal := Vector3.ZERO
var mood := 0.0                       ## Seconds until it thinks again.
var foe: Foe
var _aim := Vector3.ZERO
var _stuck := 0.0
var _back := 0.0
var _side := 1.0
var _jump_t := 0.0
var _hold := 0.0
var _seed := randf() * 100.0
var _awake := true                    ## Is it paying attention at the moment? Nobody always is.
var _way := PackedVector2Array()      ## Round whatever is between here and there.
var _way_to := Vector3.INF
var _way_t := 0.0
var _tries := 0
var _mark := Vector3.INF
var _out := 0.0                       ## Which way it gets out of a corner, and for how long it keeps going that way.
var _out_t := 0.0
var _itch := 0.0                      ## For how long somebody has been hanging on to the car.
var _off_t := 0.0                     ## It has had enough of this place and is on its way somewhere quieter...
var _climbs := false                  ## ...which means out of a hole.
var _hides := false                   ## It is on its way behind a wall, and stays there.

const LOW := -6.5                     ## Deeper than this one is in a hole, and gets cornered.


func _init() -> void:
	process_physics_priority = -40


func _physics_process(dt: float) -> void:
	if car == null or not car.mine or Game.horde.data == null or (Engine.get_physics_frames() + car.slot) % 4 != 0:
		return
	dt *= 4.0
	var c := car.control
	if not car.alive or Game.run.phase == Run.P.OVER:
		c.clear()
		return
	mood -= dt
	_off_t -= dt
	if mood <= 0.0:
		mood = randf_range(0.25, 0.5)
		_awake = randf() < 0.85
		_think()
	_shoot(dt)
	_drive(dt)


func _think() -> void:
	var p := car.global_position
	_hides = false
	if Game.boss and Game.boss.awake and not Game.boss.dead:
		# Somebody is looking for it, and here is a wall.
		var wall := Game.boss.shelter(car)
		if wall != Vector3.INF:
			_hides = true
			_hold = 0.0
			goal = wall
			return
	# Friends first, however far away: people put their cars down all over the table.
	for o: Car in Game.cars.all.values():
		if not o.alive and o.down_t > 0.5 and _my_turn(o):
			goal = o.global_position
			_hold = 4.0
			foe = Game.horde.nearest(p, 60.0)
			return
	_hold = 0.0
	foe = Game.horde.nearest(p, 90.0)
	if foe == null or foe.show.distance_to(p) > 11.0:
		var big := _big_one(p)
		if big:
			foe = big
	# The battery only keeps going as long as somebody gets hurt. Before it stops, nothing else matters.
	if Game.run.nerve.left(car.slot) < 4.5:
		if foe == null:
			foe = Game.horde.nearest(p, 600.0)
		if foe:
			var at := foe.show - p
			at.y = 0.0
			goal = foe.show + at.normalized() * (14.0 if foe.def.mass < 1.0 else -6.0)
			_off_t = 0.0
			return
	# What it is short of, the further away the worse it needs it.
	var hurt := 1.0 - car.hp / car.max_hp()
	var flat := 1.0 - car.battery / car.build.battery
	var best := 0.0
	for d: Loot.Drop in Game.loot.drops.values():
		# Not up on a roof, and not down the drain either, unless it happens to be there.
		var up := d.pos.y - Game.ground(d.pos)
		if d.claimed > 0.0 or up > 3.5 or up < -3.0 and not car.in_pipe:
			continue
		var reach := 0.0
		match d.kind:
			Loot.Kind.HEAL:
				reach = 110.0 * smoothstep(0.2, 0.7, hurt)
			Loot.Kind.AA, Loot.Kind.D:
				reach = 70.0 * smoothstep(0.55, 0.9, flat)
			Loot.Kind.CRATE:
				reach = 60.0
		var v := 1.0 - d.pos.distance_to(p) / maxf(reach, 0.01)
		if v > best:
			best = v
			goal = d.pos
	if best > 0.0:
		return
	if Game.boss and Game.boss.awake and not Game.boss.dead and (foe == null or foe.boss or foe.show.distance_to(p) > 9.0 or randf() < 0.6):
		_circle(Game.boss)
		return
	# Nobody with any sense stays at the bottom of a hole, or in the thick of it when the car is falling apart.
	var low := _low(p) and not car.in_pipe
	if _off_t > 0.0 and goal.distance_to(p) > 12.0 and (low or not _climbs):
		return
	_off_t = 0.0
	if low or hurt > 0.6 and Game.horde.near(p, 22.0).size() > 1:
		var q := _quiet_spot(p)
		if q != Vector3.INF:
			# Out of a hole there is only one good way, so it had better stick to it.
			goal = q
			_climbs = low
			_off_t = 14.0 if low else 3.5
			return
	# It shoots at the nearest, but does not go down into a hole after it.
	var after := foe
	if foe and _low(foe.show):
		after = null
		for f in Game.horde.near(p, 70.0):
			if not _low(f.show) and (after == null or f.show.distance_squared_to(p) < after.show.distance_squared_to(p)):
				after = f
	if after:
		var to := after.show - p
		to.y = 0.0
		var d := to.length()
		if after.def.mass < 0.5 and car.hp > car.max_hp() * 0.45 and after.def.brain != "boom":
			# Straight through, then out the other side.
			goal = after.show + to.normalized() * 22.0
		else:
			var side := to.normalized().cross(Vector3.UP) * _side
			goal = after.show + side * 22.0 - to.normalized() * (12.0 if d < 25.0 else 0.0)
		if _low(goal):
			_side = -_side
			goal = p - to.normalized() * 24.0
		goal.y = Game.ground(goal)
		if randf() < 0.08:
			_side = -_side
		return
	if goal.distance_to(p) < 14.0 or goal == Vector3.ZERO:
		var me := Game.cars.nearest_alive(p)
		var around := me.global_position if me else Vector3.ZERO
		var q := Game.horde.spot_near(around, 25.0, 60.0)
		if q != Vector3.INF:
			goal = q


## One of the big ones within reach. Whoever keeps them for last is alone with them, and the clock has run out.
func _big_one(p: Vector3) -> Foe:
	var reach := car.build.guns[0].def().range_m * 0.85
	var best: Foe = null
	for f in Game.horde.list:
		if f.elite and f.alive and not f.under and f.state != Foe.S.RISE and f.show.distance_to(p) < reach:
			reach = f.show.distance_to(p)
			best = f
	return best


func _low(p: Vector3) -> bool:
	return Game.horde.data.height(p.x, p.z) < LOW


## Somewhere not too far off with as few of them about as possible.
func _quiet_spot(p: Vector3) -> Vector3:
	var best := Vector3.INF
	var least := 1e9
	for i in 7:
		var q := Game.horde.spot_near(p, 34.0, 85.0)
		if q == Vector3.INF or _low(q):
			continue
		var v := Game.horde.near(q, 26.0).size() + q.distance_to(p) * 0.03
		if v < least:
			least = v
			best = q
	return best


## Two go and fetch a dead friend, the others keep the crowd busy.
func _my_turn(o: Car) -> bool:
	var mine := car.global_position.distance_squared_to(o.global_position)
	var nearer := 0
	for x: Car in Game.cars.all.values():
		if x != car and x.alive and x.global_position.distance_squared_to(o.global_position) < mine:
			nearer += 1
	return nearer < 2


## Round and round the big one, shooting at whatever has come open.
func _circle(boss: Boss) -> void:
	var p := car.global_position
	var best := 0.0
	for q in boss.parts:
		if not q.foe.alive or q.foe.broad:
			continue
		var v := (2.4 if q.broken else (1.0 if q.plate else 0.4)) / (1.0 + q.foe.show.distance_to(p) / 40.0) * (1.5 if q.foe == foe else 1.0)
		if q.id.begins_with("shin"):
			v *= 1.4
		if v > best:
			best = v
			foe = q.foe
	var out := p - boss.pos
	out.y = 0.0
	if randf() < 0.05:
		_side = -_side
	var far := maxf(clampf(car.build.guns[0].def().range_m * 0.55, 13.0, 27.0), boss.berth())
	var at := boss.pos + out.normalized().rotated(Vector3.UP, 0.75 * _side) * far
	goal = Vector3(at.x, Game.ground(at), at.z)


func _shoot(dt: float) -> void:
	var c := car.control
	if foe and foe.alive and foe.doomed <= 0.0:
		var from := car.global_position + Vector3.UP * 1.7
		var wobble := Vector3(sin(Net.now() * 1.7 + _seed), sin(Net.now() * 2.3 + _seed * 2.0) * 0.5, cos(Net.now() * 1.3 + _seed)) * 0.9
		_aim = _aim.lerp(foe.centre() + wobble, 1.0 - exp(-6.0 * dt)) if _aim != Vector3.ZERO else foe.centre()
		c.aim = _aim
		var reach := car.build.guns[0].def().range_m
		c.fire = from.distance_to(foe.show) < reach * 0.85 and Game.horde.clear_line(from, foe.centre())
		if car.arsenal.special_stock > 0 and randf() < dt * 0.6 and (foe.boss and c.fire or Game.horde.near(car.global_position, 16.0).size() >= 4):
			c.special_pressed = true
	else:
		c.fire = false
		c.aim = car.global_position - car.global_basis.z * 40.0


func _drive(dt: float) -> void:
	var c := car.control
	var p := car.global_position
	var to := Vector2(goal.x - p.x, goal.z - p.z)
	if _hides:
		var wall := Game.boss.shelter(car) if Game.boss else Vector3.INF
		if wall != Vector3.INF:
			goal = wall
			to = Vector2(goal.x - p.x, goal.z - p.z)
	var d := to.length()
	c.jump = false
	c.boost = false
	c.slide = false
	c.pitch = 0.0
	c.yaw = 0.0
	c.roll = 0.0
	if car.light_at != Vector3.INF:
		# Up in somebody's light. After a moment of panic it remembers the nitro.
		c.throttle = 1.0
		c.steer = 0.0
		c.boost = car.air_time > 0.9 + fmod(_seed, 1.6)
		return
	# Somebody is hanging on to it. After a moment it remembers how one gets rid of that.
	_itch = _itch + dt if not car.riders.is_empty() else 0.0
	if _itch > 0.7 + fmod(_seed, 1.1):
		c.throttle = 1.0
		c.steer = 0.0
		if car.grounded:
			c.jump = true
			c.jump_pressed = true
		elif car.air_time > 0.12:
			c.jump_pressed = true
			c.pitch = -1.0
			_itch = 0.3
		return
	var dir := to / maxf(d, 0.1)
	if _hides and d < 2.5:
		var rolls := car.linear_velocity.dot(-car.global_basis.z)
		c.steer = 0.0
		c.throttle = -signf(rolls) if absf(rolls) > 1.5 else 0.0
		_stuck = 0.0
		return
	if _hold > 0.0 and d < Cars.REVIVE_REACH * 0.9 and absf(goal.y - p.y) < 5.0:
		# Small circles around the friend: close enough for the cables, and nobody gets a good swing.
		var round_it := (dir.orthogonal() * _side + dir * clampf((d - 5.0) * 0.5, -1.0, 1.5)).normalized()
		var nose := -car.global_basis.z
		c.steer = clampf(-angle_difference(atan2(-nose.x, -nose.z), atan2(-round_it.x, -round_it.y)) * 2.0, -1.0, 1.0)
		c.throttle = 0.7 if car.speed < 7.0 else (-1.0 if car.speed > 10.0 else 0.0)
		_stuck = 0.0
		return
	var data := Game.horde.data
	var flees := false                     # Something is coming that is as wide as a house.
	var duck := Vector2.ZERO               # Away from something that is about to hurt, whatever else it had in mind.
	if _awake:
		# Red rings are for everybody, and so are rays.
		var away := Game.vfx.danger(p, car.linear_velocity)
		if away == Vector2.ZERO:
			away = _off_the_ray(p)
		if away == Vector2.ZERO and car.speed < 12.0:
			away = _out_of_the_mess(p)
		duck = away
		if away == Vector2.ZERO and Game.boss and Game.boss.awake and not _hides:
			away = Game.boss.keep_off(car)
			flees = away != Vector2.ZERO and Game.boss.berth() > 0.0
		if away != Vector2.ZERO:
			dir = away
			d = 30.0
		if Game.boss and car.grounded and Game.boss.should_jump(car):
			c.jump = true
			c.jump_pressed = true
	# Down the drain there are only two ways. Anywhere else: the long way round when the direct one is a cliff or a wall.
	_way_t -= dt
	var under := data.tunnel_at(p + Vector3.UP)
	var deep := data.tunnel_at(goal + Vector3.UP) if goal.y < data.height(goal.x, goal.z) - 2.0 else -1.0
	if under >= 0.0 and data.height(p.x, p.z) > p.y + 2.0:
		dir = _through(data, under, p)
		d = 30.0
	elif deep >= 0.0:
		dir = _into(data, deep, p)
		d = 30.0
	elif d > 7.0 and not _clear(data, p, dir, minf(d, 46.0)):
		dir = _round(p, dir)
	var fwd := -car.global_basis.z
	var yaw := atan2(-fwd.x, -fwd.z)
	var want := atan2(-dir.x, -dir.y)
	# Feelers
	var speed := maxf(car.speed, 6.0)
	for s: float in [-0.45, 0.45, 0.0]:
		var a := yaw + s
		var q := p + Vector3(-sin(a), 0, -cos(a)) * clampf(speed * 0.55, 5.0, 16.0)
		if data.is_blocked(q.x, q.z) or not data.inside(q.x, q.z, 16.0):
			want += (0.9 if s <= 0.0 else -0.9) * (1.0 if s != 0.0 else _side)
	# Nobody who is being shot at drives in a straight line.
	if foe and foe.def.reach > 20.0 and _hold <= 0.0 and foe.show.distance_to(p) < foe.def.reach + 10.0:
		want += sin(Net.now() * 2.4 + _seed) * 0.42
	var err := angle_difference(yaw, want)
	c.steer = clampf(-err * 2.0, -1.0, 1.0)
	c.throttle = 1.0 if absf(err) < 1.9 else 0.55
	c.slide = absf(err) > 1.0 and car.speed > 13.0
	c.boost = absf(err) < 0.22 and d > (70.0 if _hold > 0.0 else 28.0) and car.battery > 45.0 and car.grounded
	if _hides and duck == Vector2.ZERO:
		# In a hurry, but it has to get round the corner and to stop behind it.
		c.boost = absf(err) < 0.25 and d > 20.0 and car.battery > 6.0
		var most := sqrt(70.0 * maxf(d - 1.5, 0.3)) if absf(err) < 0.6 else 13.0
		if car.speed > most:
			c.throttle = -1.0
			c.boost = false
	if flees:
		c.boost = absf(err) < 0.6 and car.battery > 4.0 and car.grounded
		c.slide = absf(err) > 0.8 and car.speed > 12.0
	elif duck != Vector2.ZERO:
		var on := duck.dot(Vector2(fwd.x, fwd.z).normalized())
		if on < -0.4 and car.speed > 6.0:
			c.throttle = -1.0                  # It comes down in front of it.
			c.boost = false
		elif on > 0.4:
			c.boost = car.battery > 6.0        # Or behind it, with a bit of help.
	# Three seconds with the cables on are three seconds. Whoever arrives at full speed is gone again before that.
	if _hold > 0.0 and d < 60.0 and car.speed > 7.0 + sqrt(28.0 * maxf(d - 6.0, 0.0)):
		c.throttle = -1.0
	if _back > 0.0:
		# Backing up turns the nose the way it wants to go next, like anybody getting out of a parking space.
		_back -= dt
		c.throttle = -1.0
		c.steer = clampf(angle_difference(yaw, _out if _out_t > 0.0 else want) * 2.0, -1.0, 1.0)
		if absf(c.steer) < 0.2:
			c.steer = _side
		return
	if _out_t > 0.0:
		_out_t -= dt
		err = angle_difference(yaw, _out)
		c.steer = clampf(-err * 2.0, -1.0, 1.0)
		c.throttle = 1.0
		c.slide = false
		c.boost = absf(err) < 0.35 and car.battery > 8.0
	# Has it got anywhere lately? Rolling to and fro in a corner does not count, and with company it is in more of a hurry.
	if p.distance_to(_mark) > 5.0:
		_mark = p
		_stuck = 0.0
		_tries = 0
	else:
		_stuck += dt * (1.9 if car.speed_total() < 5.0 and Game.horde.near(p, 9.0).size() > 0 else 1.0)
		if _stuck > 1.1 and _out_t <= 0.0:
			_stuck = 0.0
			_tries += 1
			_side = -_side
			_way_t = 0.0
			match _tries:
				1:
					_back = 0.8
				2:
					c.jump = true
					c.jump_pressed = true
					_out = _open_side(p)
					_out_t = 1.6
				_:
					_tries = 0
					Game.cars.put_back(car)
	# Now and then it shows off.
	_jump_t -= dt
	if _jump_t <= 0.0 and foe and car.grounded and car.speed > 16.0 and foe.show.distance_to(p) < 11.0 and foe.def.height > 1.0:
		_jump_t = randf_range(3.0, 9.0)
		c.jump = true
		c.jump_pressed = true
	elif not car.grounded and car.air_time > 0.12 and car.air_time < 0.2 and foe and foe.show.distance_to(p) < 9.0:
		c.jump_pressed = true
		c.pitch = -1.0


## It stands in something that eats the car.
func _out_of_the_mess(p: Vector3) -> Vector2:
	for z in Game.shots.zones:
		if z.slot < 0 and absf(z.pos.y - p.y) < 3.0:
			var out := Vector2(p.x - z.pos.x, p.z - z.pos.z)
			if out.length() < z.radius + 1.2:
				return out.normalized() if out.length() > 0.5 else Vector2(-car.global_basis.z.x, -car.global_basis.z.z).normalized()
	return Vector2.ZERO


## Somebody's heat ray is after it. That is slower than a car, as long as the car is driving away from it.
func _off_the_ray(p: Vector3) -> Vector2:
	var now := Net.now()
	for f in Game.horde.list:
		if f.ray_slot == car.slot and now > f.ray_t0 - f.def.windup + 0.45:
			var out := Vector2(p.x - f.ray_at.x, p.z - f.ray_at.z)
			if out.length() < 24.0:
				return out.normalized() if out.length() > 0.5 else Vector2(-car.global_basis.z.x, -car.global_basis.z.z).normalized()
	return Vector2.ZERO


## The way out of a corner: wherever there is most room.
func _open_side(p: Vector3) -> float:
	var space := car.get_world_3d().direct_space_state
	var from := p + Vector3.UP * 0.9
	var best := -1.0
	var out := 0.0
	var turn := randf() * TAU
	for i in 12:
		var a := turn + TAU * i / 12.0
		var q := PhysicsRayQueryParameters3D.create(from, from + Vector3(-sin(a), 0.12, -cos(a)) * 16.0, 1)
		var hit := space.intersect_ray(q)
		var far := from.distance_to(hit["position"]) if hit else 16.0
		far *= randf_range(0.8, 1.0)
		if far > best:
			best = far
			out = a
	return out


## Could one simply drive there? No walls, no cliffs, no holes, and not over the edge of the table.
func _clear(data: MapData, p: Vector3, dir: Vector2, far: float) -> bool:
	var last := data.height(p.x, p.z)
	for k in range(1, int(far / 4.0) + 1):
		var x := p.x + dir.x * k * 4.0
		var z := p.z + dir.y * k * 4.0
		if not data.inside(x, z, 18.0) or data.is_blocked(x, z) or data.is_hole(x, z):
			return false
		var h := data.height(x, z)
		if h - last > 2.6 or h - last < -4.5:
			return false
		last = h
	return true


func _round(p: Vector3, straight: Vector2) -> Vector2:
	if _way_t <= 0.0 or _way_to.distance_squared_to(goal) > 150.0:
		_way_t = randf_range(1.0, 1.6)
		_way_to = goal
		_way = Game.horde.flow.way(p, goal)
	var here := Vector2(p.x, p.z)
	while _way.size() > 1 and here.distance_to(_way[0]) < 7.5:
		_way.remove_at(0)
	if _way.is_empty():
		return straight
	var to := _way[0] - here
	return to.normalized() if to.length() > 0.5 else straight


## What it wants lies in the storm drain: round to the mouth that is nearer, and in from the front.
func _into(data: MapData, deep: float, p: Vector3) -> Vector2:
	var here := Vector2(p.x, p.z)
	var n := data.tunnel_s[data.tunnel_s.size() - 1]
	var first := data.tunnel[0]
	var last := data.tunnel[data.tunnel.size() - 1]
	var low := here.distance_to(first) + deep < here.distance_to(last) + n - deep
	var mouth := first if low else last
	var q := data.tunnel_pos(3.0 if low else n - 3.0)
	var out := (mouth - Vector2(q.x, q.z)).normalized()
	var front := mouth + out * 13.0
	var ahead := (here - mouth).dot(out)
	if ahead > 0.0 and absf((here - mouth).cross(out)) < 3.0 + ahead * 0.25 and ahead < 24.0:
		return (Vector2(q.x, q.z) - here).normalized()
	var was := goal
	goal = Vector3(front.x, data.height(front.x, front.y), front.y)
	var to := (front - here).normalized()
	var dir := to if _clear(data, p, to, minf(here.distance_to(front), 46.0)) else _round(p, to)
	goal = was
	return dir


func _through(data: MapData, at: float, p: Vector3) -> Vector2:
	var n := data.tunnel_s[data.tunnel_s.size() - 1]
	var there := Vector2(goal.x, goal.z)
	var on := n - at + there.distance_to(data.tunnel[data.tunnel.size() - 1])
	var back := at + there.distance_to(data.tunnel[0])
	var inside := data.tunnel_at(goal + Vector3.UP)
	var up := inside > at if inside >= 0.0 else on < back
	var q := data.tunnel_pos(clampf(at + (9.0 if up else -9.0), 0.0, n))
	return Vector2(q.x - p.x, q.z - p.z).normalized()
