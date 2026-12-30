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
	if mood <= 0.0:
		mood = randf_range(0.25, 0.5)
		_think()
	_shoot(dt)
	_drive(dt)


func _think() -> void:
	var p := car.global_position
	# Friends first
	for o: Car in Game.cars.all.values():
		if not o.alive and o.down_t > 0.5 and o.global_position.distance_to(p) < 160.0:
			goal = o.global_position
			_hold = 4.0
			return
	_hold = 0.0
	foe = Game.horde.nearest(p, 90.0)
	if car.battery < 25.0 or car.hp < car.max_hp() * 0.4:
		var best := 60.0
		for d: Loot.Drop in Game.loot.drops.values():
			if d.kind != Loot.Kind.COIN and d.claimed <= 0.0 and d.pos.y - Game.ground(d.pos) < 3.5:
				var q := d.pos.distance_to(p)
				if q < best:
					best = q
					goal = d.pos
		if best < 60.0:
			return
	if foe:
		var to := foe.show - p
		to.y = 0.0
		var d := to.length()
		if foe.def.mass < 0.5 and car.hp > car.max_hp() * 0.45 and foe.def.brain != "boom":
			# Straight through, then out the other side.
			goal = foe.show + to.normalized() * 22.0
		else:
			var side := to.normalized().cross(Vector3.UP) * _side
			goal = foe.show + side * 22.0 - to.normalized() * (12.0 if d < 25.0 else 0.0)
		if randf() < 0.08:
			_side = -_side
		return
	if goal.distance_to(p) < 14.0 or goal == Vector3.ZERO:
		var me := Game.cars.nearest_alive(p)
		var around := me.global_position if me else Vector3.ZERO
		var q := Game.horde.spot_near(around, 25.0, 60.0)
		if q != Vector3.INF:
			goal = q


func _shoot(dt: float) -> void:
	var c := car.control
	if foe and foe.alive and foe.doomed <= 0.0:
		var from := car.global_position + Vector3.UP * 1.7
		var wobble := Vector3(sin(Net.now() * 1.7 + _seed), sin(Net.now() * 2.3 + _seed * 2.0) * 0.5, cos(Net.now() * 1.3 + _seed)) * 0.9
		_aim = _aim.lerp(foe.centre() + wobble, 1.0 - exp(-6.0 * dt)) if _aim != Vector3.ZERO else foe.centre()
		c.aim = _aim
		var reach := car.build.guns[0].def().range_m
		c.fire = from.distance_to(foe.show) < reach * 0.85 and Game.horde.clear_line(from, foe.centre())
		if car.arsenal.special_stock > 0 and randf() < dt * 0.6 and Game.horde.near(car.global_position, 16.0).size() >= 4:
			c.special_pressed = true
	else:
		c.fire = false
		c.aim = car.global_position - car.global_basis.z * 40.0


func _drive(dt: float) -> void:
	var c := car.control
	var p := car.global_position
	var to := Vector2(goal.x - p.x, goal.z - p.z)
	var d := to.length()
	c.jump = false
	c.boost = false
	c.slide = false
	c.pitch = 0.0
	c.yaw = 0.0
	c.roll = 0.0
	if _hold > 0.0 and d < 4.5:
		c.throttle = clampf(-car.speed * 0.4, -1.0, 1.0)
		c.steer = 0.0
		return
	var dir := to / maxf(d, 0.1)
	var data := Game.horde.data
	# Long way round when the direct line is a cliff or a wall.
	if d > 26.0 and data.tunnel_at(p + Vector3.UP) < 0.0:
		for k in 4:
			var q := p + Vector3(dir.x, 0, dir.y) * (6.0 + k * 6.0)
			if not data.inside(q.x, q.z, 20.0) or data.is_blocked(q.x, q.z) or absf(data.height(q.x, q.z) - data.height(p.x, p.z)) > 3.0 + k * 3.0:
				var f := Game.horde.flow.dir(p.x, p.z)
				if f != Vector2.ZERO:
					dir = f
				break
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
	var err := angle_difference(yaw, want)
	c.steer = clampf(-err * 2.0, -1.0, 1.0)
	c.throttle = 1.0 if absf(err) < 1.9 else 0.55
	c.slide = absf(err) > 1.0 and car.speed > 13.0
	c.boost = absf(err) < 0.22 and d > 28.0 and car.battery > 45.0 and car.grounded
	if _back > 0.0:
		_back -= dt
		c.throttle = -1.0
		c.steer = _side
		return
	if car.grounded and car.speed_total() < 2.0:
		_stuck += dt
		if _stuck > 1.0:
			_stuck = 0.0
			_back = 0.8
			_side = -_side
			if randf() < 0.4:
				c.jump = true
				c.jump_pressed = true
	else:
		_stuck = maxf(0.0, _stuck - dt)
	# Now and then it shows off.
	_jump_t -= dt
	if _jump_t <= 0.0 and foe and car.grounded and car.speed > 16.0 and foe.show.distance_to(p) < 11.0 and foe.def.height > 1.0:
		_jump_t = randf_range(3.0, 9.0)
		c.jump = true
		c.jump_pressed = true
	elif not car.grounded and car.air_time > 0.12 and car.air_time < 0.2 and foe and foe.show.distance_to(p) < 9.0:
		c.jump_pressed = true
		c.pitch = -1.0
