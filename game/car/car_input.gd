class_name CarInput
## One car's controls for one tick, whoever or whatever is holding the transmitter.

var throttle := 0.0
var steer := 0.0
var pitch := 0.0
var yaw := 0.0
var roll := 0.0
var jump := false
var boost := false
var slide := false
var fire := false
var special := false
var use := false
## Set for exactly one tick.
var jump_pressed := false
var use_pressed := false
var special_pressed := false
## Where the main gun should point.
var aim := Vector3.ZERO


func clear() -> void:
	throttle = 0.0
	steer = 0.0
	pitch = 0.0
	yaw = 0.0
	roll = 0.0
	jump = false
	boost = false
	slide = false
	fire = false
	special = false
	use = false
	jump_pressed = false
	use_pressed = false
	special_pressed = false
