class_name Coach
extends Control
## Reminds people of a key they have not used yet: one short line, low on the screen, at a moment when it would help.
## It goes the moment they do it and never comes back. Nobody has to read anything before they can play; the whole
## list is in the pause menu for those who want it.

const STAY := 5.0
const GAP := 4.0                       ## Quiet time between two of them.
const TRIES := 3                       ## After that we take the hint ourselves.

## Most urgent first.
const LESSONS: Array[StringName] = [&"drive", &"fire", &"jump", &"boost", &"special", &"flip", &"slam", &"drift", &"ping"]

var _now: StringName = &""
var _t := 0.0
var _done := -1.0                      ## Seconds since they did it, or below zero.
var _rest := 1.5
var _think := 0.0
var _shown: Dictionary[StringName, int] = {}
var _held: Dictionary[StringName, float] = {}
var _car: Car
var _slams := false                    ## Whether that car could slam a moment ago.


func _init() -> void:
	name = "Coach"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	# Switching them off and on again means: from the beginning, please.
	Settings.changed.connect(func(k: String) -> void:
		if k == "game/hints" and Settings.on(k):
			(Profile.data["seen_tips"] as Array).clear()
			_shown.clear()
			Profile.save())


func knows(id: StringName) -> bool:
	return (Profile.data["seen_tips"] as Array).has(str(id))


func _learnt(id: StringName) -> void:
	if knows(id):
		return
	(Profile.data["seen_tips"] as Array).append(str(id))
	Profile.save()
	if id == _now and _done < 0.0:
		_done = 0.0
		Sfx.ui("lock")


func _meet(c: Car) -> void:
	_car = c
	_held.clear()
	if c == null:
		return
	c.jumped.connect(func(kind: String) -> void:
		if kind != "over":                 # Hopping off its roof is no jump anybody has learnt.
			_learnt(StringName(kind) if kind != "double" else &"jump"))
	_slams = c.build.slams()


## How long something has been going on, in seconds.
func _for(id: StringName, on: bool, dt: float) -> float:
	_held[id] = _held.get(id, 0.0) + dt if on else 0.0
	return _held[id]


func _process(dt: float) -> void:
	var c := Game.my_car()
	if c != _car:
		_meet(c)
	var run := Game.run
	var quiet := c == null or not c.alive or run == null or not (run.phase in [Run.P.INTRO, Run.P.WAVE, Run.P.BOSS]) or Game.main.menu.visible \
		or not Settings.on("game/hints") or not Game.driver.active or Game.driver.car != c or not c.riders.is_empty()
	visible = not quiet and _now != &""
	if quiet:
		return
	_think -= dt
	if _think <= 0.0:
		_think = 0.1
		_watch(c, 0.1)
	if _now != &"":
		_t += dt
		if _done >= 0.0:
			_done += dt
		if _done > 0.55 or _t > STAY:
			if _done < 0.0 and _shown[_now] >= TRIES:
				_learnt(_now)
			_now = &""
			_rest = GAP
		queue_redraw()
	else:
		_rest -= dt


## What have they done, and what could they use right now?
func _watch(c: Car, dt: float) -> void:
	var sp := absf(c.speed)
	var foes := Game.horde.near(c.global_position, 45.0).size()
	var pick: StringName = &""
	if c.build.slams() != _slams:
		# Bought a moment ago. Once more from the beginning: last time may have been a whole run ago.
		_slams = c.build.slams()
		if _slams:
			(Profile.data["seen_tips"] as Array).erase("slam")
			_shown.erase(&"slam")
	for id in LESSONS:
		if knows(id):
			continue
		var fits := false
		match id:
			&"drive":
				if _for(&"moved", sp > 7.0, dt) > 0.4:
					_learnt(id)
				fits = _for(id, sp < 1.0, dt) > 1.2
			&"fire":
				if c.control.fire and foes > 0:
					_learnt(id)
				fits = _for(id, foes > 0 and not c.control.fire, dt) > 1.0
			&"jump":
				fits = _for(id, c.grounded and sp > 10.0, dt) > 2.5
			&"boost":
				if _for(&"burning", c.boosting, dt) > 0.25:
					_learnt(id)
				fits = _for(id, c.grounded and sp > 20.0 and c.battery > 50.0, dt) > 1.0
			&"special":
				if c.arsenal and c.arsenal.special() and c.arsenal.special_stock < c.arsenal.special_max():
					_learnt(id)
				fits = foes >= 5 and c.arsenal != null and c.arsenal.can_special()
			&"flip":
				fits = knows(&"jump") and not c.grounded and c.air_time > 0.25 and c.flipping <= 0.0
			&"slam":
				fits = _slams and not c.grounded and c.air_time > 0.4 and c.battery > 20.0
			&"drift":
				if _for(&"sideways", c.sliding and absf(c.sideways) > 4.0, dt) > 0.35:
					_learnt(id)
				fits = _for(id, c.grounded and sp > 17.0 and absf(c.control.steer) > 0.6, dt) > 0.35
			&"ping":
				if Input.is_action_pressed(&"ping"):
					_learnt(id)
				fits = Net.humans() > 1 and Game.run.wave > 0 and foes > 0
		if fits and pick == &"" and _shown.get(id, 0) < TRIES:
			pick = id
	if pick != &"" and _now == &"" and _rest <= 0.0:
		_now = pick
		_t = 0.0
		_done = -1.0
		_shown[pick] = _shown.get(pick, 0) + 1


static func keys(id: StringName) -> Array[String]:
	match id:
		&"drive":
			if Inputs.using_pad:
				return [Inputs.label(&"throttle"), "LS"]
			return [Inputs.label(&"throttle"), Inputs.label(&"steer_left"), Inputs.label(&"brake"), Inputs.label(&"steer_right")]
		&"drift":
			return [Inputs.label(&"slide")]
		&"flip":
			return [Inputs.label(&"jump")]
		&"slam":
			return [Inputs.label(&"use")]
	return [Inputs.label(id)]


static func words(id: StringName, c: Car) -> String:
	match id:
		&"drive":
			return "Drive"
		&"fire":
			return "Shoot. Your mouse aims, the car goes where it likes" if not Inputs.using_pad else "Shoot"
		&"jump":
			return "Jump. Again in the air to go higher"
		&"boost":
			return "Nitro. Works in the air too"
		&"special":
			return "%s. It comes back" % (c.arsenal.special().name if c and c.arsenal and c.arsenal.special() else "Special")
		&"flip":
			return "Again with a direction: a flip. Flips hurt people"
		&"slam":
			return "Slam down on whoever is below"
		&"drift":
			return "Hold to drift. It charges the battery"
		&"ping":
			return "Horn. Also shows your friends where to look"
	return ""


func _draw() -> void:
	if _now == &"":
		return
	var s := Settings.pct("access/hud_scale") * size.y / 1080.0
	var a := smoothstep(0.0, 0.16, _t) * (1.0 - smoothstep(STAY - 0.4, STAY, _t))
	if _done >= 0.0:
		a *= 1.0 - smoothstep(0.3, 0.55, _done)
	draw_line_of(self, Vector2(size.x * 0.5, size.y - (150.0 - 14.0 * (1.0 - smoothstep(0.0, 0.2, _t))) * s), keys(_now), words(_now, _car if is_instance_valid(_car) else null), s, a, _done >= 0.0, true)


## The whole list, for the pause menu.
class List extends Control:
	const STEP := 45.0
	var rows: Array[Array] = []

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var k := func(a: Array[StringName]) -> Array[String]:
			var out: Array[String] = []
			for x in a:
				out.append(Inputs.label(x))
			return out
		var pad := Inputs.using_pad
		rows = [
			[Coach.keys(&"drive"), "Drive, brake, steer"],
			[["RS"] if pad else ["Mouse"], "Look and aim"],
			[k.call([&"fire", &"special"] as Array[StringName]), "Gun, special"],
			[k.call([&"jump"] as Array[StringName]), "Jump, and again in the air"],
			[k.call([&"jump"] as Array[StringName]), "In the air with a direction: flip"],
			[k.call([&"boost"] as Array[StringName]), "Nitro, on the ground and in the air"],
			[k.call([&"slide"] as Array[StringName]), "Hold: drift. In the air or on the roof: roll"],
			[["LS"] if pad else k.call([&"pitch_down", &"pitch_up"] as Array[StringName]), "In the air: tip the nose"],
			[k.call([&"use"] as Array[StringName]), "In the air: slam down, with a Manhole Cover from the shop"],
			[k.call([&"ping", &"look_back"] as Array[StringName]), "Horn and ping, look back"],
			[k.call([&"team", &"ready"] as Array[StringName]), "Who is the best, ready"],
		]
		custom_minimum_size = Vector2(640, rows.size() * STEP + 16.0)

	func _draw() -> void:
		for i in rows.size():
			var caps: Array[String] = []
			caps.assign(rows[i][0])
			Coach.draw_line_of(self, Vector2(0, 40.0 + i * STEP), caps, str(rows[i][1]), 0.94)


## Key caps and what they do. Also used for the list in the pause menu.
static func draw_line_of(on: CanvasItem, at: Vector2, caps: Array[String], text: String, s: float, a := 1.0, ok := false, centred := false) -> void:
	var fk := roundi(24 * s)
	var ft := roundi(26 * s)
	var w := 0.0
	var ws: Array[float] = []
	for k in caps:
		var kw := maxf(Look.bold.get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, fk).x + 22.0 * s, 40.0 * s)
		ws.append(kw)
		w += kw + 6.0 * s
	var tw := Look.semi.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, ft).x
	var x := at.x - (w + 10.0 * s + tw) * 0.5 if centred else at.x
	if centred:
		on.draw_rect(Rect2(x - 16.0 * s, at.y - 32.0 * s, w + tw + 42.0 * s, 46.0 * s), Color(0.03, 0.026, 0.02, 0.55 * a))
	for i in caps.size():
		var r := Rect2(x, at.y - 26.0 * s, ws[i], 34.0 * s)
		on.draw_rect(Rect2(r.position + Vector2(0, 3.0 * s), r.size), Color(0, 0, 0, 0.6 * a))
		on.draw_rect(r, Color(Look.GREEN if ok else Look.PAPER, a))
		var kw := Look.bold.get_string_size(caps[i], HORIZONTAL_ALIGNMENT_LEFT, -1, fk).x
		on.draw_string(Look.bold, Vector2(r.position.x + (r.size.x - kw) * 0.5, at.y), caps[i], HORIZONTAL_ALIGNMENT_LEFT, -1, fk, Color(0.07, 0.06, 0.05, a))
		x += ws[i] + 6.0 * s
	x += 10.0 * s
	on.draw_string_outline(Look.semi, Vector2(x, at.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, ft, maxi(3, roundi(4 * s)), Color(0.03, 0.026, 0.02, 0.8 * a))
	on.draw_string(Look.semi, Vector2(x, at.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, ft, Color(Look.PAPER, a))
