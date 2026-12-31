class_name PlayerDriver
extends Node
## Turns keys, mouse and pad into car controls for the local player.

var car: Car
var cam: ChaseCam
## Menus, the shop with focus and chat switch driving off.
var active := true
var _slide_on := false
var _w_held := false
var _s_held := false
var _ping_rest := 0.0
var _help_t := 0.0
var _wedged := 0.0
var _light := 0                        ## How often somebody has tried to slam with a car that cannot.


func _init() -> void:
	process_physics_priority = -50


func _physics_process(dt: float) -> void:
	if car == null:
		return
	var c := car.control
	if not active:
		c.clear()
		c.aim = cam.aim_point if cam else car.global_position - car.global_basis.z * 50.0
		return
	c.throttle = Input.get_action_strength(&"throttle") - Input.get_action_strength(&"brake")
	c.steer = Input.get_axis(&"steer_left", &"steer_right")
	c.jump = Input.is_action_pressed(&"jump")
	c.boost = Input.is_action_pressed(&"boost")
	if Settings.num("game/drift_key") == 1:
		if Input.is_action_just_pressed(&"slide"):
			_slide_on = not _slide_on
		c.slide = _slide_on
	else:
		_slide_on = false
		c.slide = Input.is_action_pressed(&"slide")
	c.fire = Input.is_action_pressed(&"fire")
	c.special = Input.is_action_pressed(&"special")
	c.use = Input.is_action_pressed(&"use")
	if Input.is_action_just_pressed(&"jump"):
		c.jump_pressed = true
	c.use_pressed = Input.is_action_just_pressed(&"use")
	if c.use_pressed and _light < 3 and car.alive and not car.build.slams() and car.air_time > 0.12 and Game.hud:
		_light += 1
		Game.hud.note("TOO LIGHT TO SLAM DOWN.  THE SHOP HAS MANHOLE COVERS", Look.PAPER)
	if Input.is_action_just_pressed(&"special"):
		c.special_pressed = true               # Stays until the arsenal has seen it.

	# On a keyboard the throttle key also tips the nose. It only counts once it is pressed again in the air, so holding
	# W off a ramp flies level instead of diving into the ground.
	if Inputs.using_pad:
		c.pitch = 0.0 if car.fresh else Input.get_axis(&"pitch_down", &"pitch_up")
	else:
		if car.grounded or car.fresh:
			_w_held = Input.is_action_pressed(&"pitch_down")
			_s_held = Input.is_action_pressed(&"pitch_up")
		if _w_held and not Input.is_action_pressed(&"pitch_down"):
			_w_held = false
		if _s_held and not Input.is_action_pressed(&"pitch_up"):
			_s_held = false
		c.pitch = 0.0
		if Input.is_action_pressed(&"pitch_down") and (not _w_held or c.jump_pressed):
			c.pitch -= 1.0
		if Input.is_action_pressed(&"pitch_up") and (not _s_held or c.jump_pressed):
			c.pitch += 1.0
	c.yaw = 0.0 if c.slide else c.steer
	c.roll = c.steer if c.slide else 0.0
	if Input.is_action_just_pressed(&"ping") and cam and _ping_rest <= 0.0:
		_ping_rest = 0.6
		Game.cars.tell_ping(car.slot, cam.aim_foe.pos if cam.aim_foe else cam.aim_point)
	_ping_rest -= dt
	if Input.is_action_just_pressed(&"ready"):
		Game.run.say_ready()
	_unstick(dt)
	if cam:
		c.aim = cam.aim_point
		cam.look_back = Input.is_action_pressed(&"look_back")


## Nobody should have to end an evening between a pipe and a rock.
func _unstick(dt: float) -> void:
	var slow := car.alive and car.speed_total() < 5.0
	if _help_t < 0.0:
		_help_t = minf(0.0, _help_t + dt)
	elif slow and Input.is_action_pressed(&"rescue"):
		_help_t += dt
		if _help_t > 0.7:
			_help_t = -3.0
			_wedged = 0.0
			Game.cars.put_back(car)
	else:
		_help_t = 0.0
	if slow and car.speed_total() < 1.2 and (absf(car.control.throttle) > 0.5 or car.control.boost) and car.stunned <= 0.0:
		_wedged += dt
		if _wedged > 2.2 and Game.hud:
			_wedged = -8.0
			Game.hud.note("STUCK?  HOLD  %s" % Inputs.label(&"rescue"), Look.PAPER)
	elif _wedged > 0.0:
		_wedged = 0.0
	elif _wedged < 0.0:
		_wedged = minf(0.0, _wedged + dt)
