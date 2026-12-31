class_name RoomCam
extends Camera3D
## The camera among the people. Goes from view to view, breathes a little, and can hand over to a fight or to a hand.

class View:
	var at := Vector3.ZERO
	var to := Vector3.ZERO
	var fov := 50.0
	var focus := 0.0                       ## Metres to what has to be sharp. 0: everything is.

	static func of(at_: Vector3, to_: Vector3, fov_ := 50.0, focus_ := 0.0) -> View:
		var v := View.new()
		v.at = at_
		v.to = to_
		v.fov = fov_
		v.focus = focus_
		return v

var free := false                          ## Somebody else moves it.
var sway := 1.0
var _from: View
var _view: View
var _t := 1.0
var _secs := 1.0
var _time := 0.0
var _arc := 0.0
var _shake := 0.0
var _lens := CameraAttributesPractical.new()


func _init() -> void:
	name = "RoomCam"
	near = 0.006
	far = 60.0
	keep_aspect = Camera3D.KEEP_HEIGHT
	attributes = _lens
	_view = View.of(Vector3(3.4, 1.95, 6.4), Vector3(-0.6, 0.6, -0.6), 50.0)
	_from = _view


## Moves to a view. `arc` lifts the way there by so many metres.
func go(v: View, secs := 1.2, arc := 0.0) -> void:
	free = false
	_from = here()
	_view = v
	_secs = maxf(secs, 0.001)
	_t = 0.0 if secs > 0.0 else 1.0
	_arc = arc
	if secs <= 0.0:
		_apply(0.0)
		reset_physics_interpolation()


func here() -> View:
	return View.of(global_position, global_position - global_basis.z * maxf(_view.at.distance_to(_view.to), 0.2), fov, _view.focus)


func there() -> bool:
	return _t >= 1.0


func shake(v: float) -> void:
	_shake = maxf(_shake, v * Settings.pct("access/shake"))


func _process(dt: float) -> void:
	_time += dt
	_shake = maxf(0.0, _shake - dt * (1.5 + _shake * 4.0))
	if not free:
		_t = minf(1.0, _t + dt / _secs)
		_apply(dt)


func _apply(_dt: float) -> void:
	var k := _t * _t * _t * (_t * (_t * 6.0 - 15.0) + 10.0)
	var at := _from.at.lerp(_view.at, k) + Vector3.UP * _arc * sin(PI * k)
	var to := _from.to.lerp(_view.to, k)
	var d := at.distance_to(to)
	at += Vector3(sin(_time * 0.31), sin(_time * 0.43 + 1.0) * 0.6, cos(_time * 0.27)) * 0.006 * d * sway
	aim(at, to, lerpf(_from.fov, _view.fov, k), lerpf(_from.focus if _from.focus > 0.0 else d, _view.focus if _view.focus > 0.0 else d, k), _view.focus > 0.0)


## Puts it somewhere at once: where from, where to, how wide, how far away the sharp things are.
func aim(at: Vector3, to: Vector3, fov_: float, focus := 0.0, soft := false) -> void:
	var up := Vector3.UP if absf((to - at).normalized().y) < 0.995 else Vector3.FORWARD
	look_at_from_position(at, to, up)
	if _shake > 0.001:
		rotate_object_local(Vector3.RIGHT, sin(_time * 61.0) * _shake * 0.02)
		rotate_object_local(Vector3.FORWARD, sin(_time * 47.0 + 2.0) * _shake * 0.025)
	fov = fov_
	blur(focus if soft else 0.0)


## What is much nearer or further than this gets soft. The table looks like a table because of it.
func blur(focus: float, amount := 0.09) -> void:
	var on := focus > 0.0 and Settings.on("video/dof")
	_lens.dof_blur_far_enabled = on
	_lens.dof_blur_near_enabled = on
	if on:
		_lens.dof_blur_amount = amount
		_lens.dof_blur_far_distance = focus * 1.25
		_lens.dof_blur_far_transition = focus * 1.4
		_lens.dof_blur_near_distance = focus * 0.72
		_lens.dof_blur_near_transition = focus * 0.45
