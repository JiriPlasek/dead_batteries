class_name FightBot
extends RefCounted
## Fights for somebody who is not there. Sees no more than a person would, and takes a moment to see it.

var me: Fighter
var nerve := 0.55                          ## How keen on hitting.
var wit := 0.45                            ## How good at not being hit.
var _t := 0.4                              ## Until the next idea.
var _taps := 0                             ## So many blows still to come out of this burst.
var _tap_t := 0.0
var _step := -1
var _hold := 0.0                           ## Arms up for this long.
var _wind := 0.0                           ## Drawing back for this long.
var _circle := 1.0
var _seen: Moves.Move                      ## The blow that has been thought about already.
var _back := 0.0


func _init(f: Fighter, nerve_ := 0.55, wit_ := 0.45) -> void:
	me = f
	nerve = nerve_
	wit = wit_


func think(dt: float, f: Fight) -> void:
	var w := me.wish
	w.rest()
	w.move = Vector2.ZERO
	w.block = _hold > 0.0
	w.power = _wind > 0.0
	w.punch_held = false
	_hold -= dt
	_wind -= dt
	_back -= dt
	_t -= dt
	var foe := f.nearest_rival(me)
	me.target = foe
	if foe == null or not me.standing():
		return
	var d := foe.pos - me.pos
	var gap := Vector2(d.x, d.z).length()
	var close := 1.12 * (me.size + foe.size) * 0.5
	_react(foe, gap)
	if not foe.standing():
		# Let them get up. This is a respectable establishment.
		w.move = Vector2(_circle * 0.4, -0.6 if gap < 1.6 else 0.0)
		return
	if _back > 0.0 or me.breath < 18.0:
		w.move = Vector2(_circle * 0.5, -1.0)
		if me.breath < 18.0 and gap < 1.5:
			w.block = true
		return
	if _taps > 0:
		if me.state == Fighter.S.HURT:
			_taps = 0
			return
		# Keeps tapping like a person, until as many blows have really gone out.
		if me.state == Fighter.S.HIT and me.step != _step:
			_step = me.step
			_taps -= 1
		elif me.state != Fighter.S.HIT:
			_step = -1
		_tap_t -= dt
		w.move = Vector2(0, 0.6)
		if _taps > 0 and _tap_t <= 0.0:
			_tap_t = 0.17
			w.punch = true
		return
	if gap > close + 0.28:
		w.move = Vector2(_circle * 0.22, 1.0)
	elif gap < close - 0.35:
		w.move = Vector2(_circle * 0.4, -0.7)
	else:
		w.move = Vector2(_circle * 0.55, 0.0)
	if _t > 0.0 or gap > close + 0.75:
		return
	_t = randf_range(0.22, 0.85) * lerpf(1.35, 0.7, nerve)
	if randf() < 0.25:
		_circle = -_circle
	var r := randf()
	if foe.state == Fighter.S.HURT and foe.hurt_clip == "stagger" and foe.secs - foe.t > 0.75 and me.breath > 30.0:
		_wind = randf_range(0.5, 0.8)
	elif foe.state == Fighter.S.BLOCK and r < 0.45:
		if gap < close + 0.2 and me.breath > 30.0:
			w.head = true
		else:
			w.kick = true
	elif r < 0.52 * nerve + 0.22:
		_taps = 1 + int(randf() * randf() * 4.99)
		_tap_t = 0.0
	elif r < 0.66:
		w.kick = true
	elif r < 0.73:
		_wind = randf_range(0.35, 0.95)
	elif r < 0.79 and gap < close + 0.1:
		w.head = true
	elif r < 0.88:
		_hold = randf_range(0.4, 0.9)
	elif r < 0.94:
		_back = randf_range(0.3, 0.7)


## Somebody's arm is on its way.
func _react(foe: Fighter, gap: float) -> void:
	var w := me.wish
	if foe.state != Fighter.S.HIT or foe.move == null or foe.landed:
		_seen = null
		return
	if _seen == foe.move or foe.target != me or gap > 2.2 or foe.t < 0.05:
		return
	_seen = foe.move
	# Quicker than a person can be, so it must not happen often: between two blows of a ring there is a moment now, and
	# whoever used every one of them could not be beaten.
	var r := randf()
	if r < wit * 0.36:
		_hold = randf_range(0.25, 0.6)
		_taps = 0
		w.block = true
	elif r < wit * 0.52 and me.breath > 25.0:
		w.dodge = true
		w.move = Vector2([-1.0, 0.0, 1.0].pick_random(), -0.6)
		_taps = 0
