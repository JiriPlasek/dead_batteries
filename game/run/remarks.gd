class_name Remarks
extends Node
## Dale watches your car. This is what he has to say about where it has got to; each of these about once in an evening.

const EVERY := 0.1

var _t := 0.0
var _was := 0.0                        ## How fast it was a moment ago.


func _init() -> void:
	name = "Remarks"


func _physics_process(dt: float) -> void:
	_t += dt
	if _t < EVERY:
		return
	_t = 0.0
	var c := Game.my_car()
	if c == null or not c.alive or Game.run == null or not Game.run.fighting() or Game.arena.map == null:
		_was = 0.0
		return
	var p := c.global_position
	var v := c.speed_total()
	if c.hauler:
		Sfx.dale("lifted", 2, 120.0)
	var b := Game.arena.map.data.beam_at(p)
	if not b.is_empty() and p.y > (float(b["y0"]) + float(b["y1"])) * 0.5:
		Sfx.dale("lift_ride", 1, 900.0)
	if _was > 19.0 and v < 9.0 and Game.arena.map.painted_road(p):
		Sfx.dale("paint_tunnel", 2, 400.0)
	_was = v
