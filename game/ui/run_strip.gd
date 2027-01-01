class_name RunStrip
extends Control
## How far this evening has got, next to how far I had ever got before: five squares for every act, the big one is the boss.

const SIDE := 34.0
const BIG := 46.0
const GAP := 6.0
const ACT := 24.0                      ## Between two acts.

var _t := 0.0
var _acts := 2
var _k := 1.0


func _init() -> void:
	name = "RunStrip"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Whoever has gone round again gets the last two only.
	_acts = maxi(Content.ACTS_BUILT, Game.run.stage + 1)
	_k = minf(1.0, 560.0 / _wide())
	custom_minimum_size = Vector2(560, 132)


func _wide() -> float:
	return _acts * (4.0 * (SIDE + GAP) + BIG) + (_acts - 1) * ACT


func _process(dt: float) -> void:
	_t += dt
	if _t < 3.0:
		queue_redraw()


func _draw() -> void:
	var r := Game.run
	var col := LevelBox.COLOURS[Difficulty.now]
	var ended := r.reached                 # Here it ended, unless it did not.
	var x := 0.0
	var floor_ := 62.0
	for step in _acts * Career.STEPS:
		var boss := step % Career.STEPS == Career.STEPS - 1
		var w := (BIG if boss else SIDE) * _k
		var box := Rect2(x, floor_ - w, w, w)
		# One after the other, as it went.
		var on := clampf((_t - 0.5 - step * 0.07) * 6.0, 0.0, 1.0)
		var done := step < ended or r.won
		draw_rect(box, Color(0.03, 0.028, 0.025, 0.85))
		draw_rect(box.grow(-1.0), Color(1, 1, 1, 0.20), false, 2.0)
		if done and on > 0.0:
			draw_rect(box.grow(-4.0 * _k - (1.0 - on) * 8.0), col)
		elif step == ended and on > 0.0:
			draw_rect(box.grow(-4.0 * _k), Color(Look.RED, 0.28 * on))
			var c := box.get_center()
			var q := w * 0.27 * (1.6 - 0.6 * on)
			for d: Vector2 in [Vector2(1, 1), Vector2(1, -1)]:
				draw_line(c - d * q, c + d * q, Color(Look.RED, on), 5.0 * _k, true)
		if boss:
			_skull(box.get_center(), w * 0.56, Color(0.05, 0.04, 0.03, 0.9) if done and on > 0.0 else Color(1, 1, 1, 0.0 if step == ended else 0.35))
		if step == r.best_before and step > ended:
			# As far as I have ever got.
			var m := Vector2(box.get_center().x, box.position.y - 7.0)
			draw_colored_polygon(PackedVector2Array([m, m + Vector2(-8, -12), m + Vector2(8, -12)]), Look.PAPER)
		if step % Career.STEPS == 0:
			var a: Dictionary = Content.ACTS[step / Career.STEPS % Content.ACTS_BUILT]
			draw_string(Look.semi, Vector2(x, floor_ + 25.0), a["name"], HORIZONTAL_ALIGNMENT_LEFT, (4.0 * (SIDE + GAP) + BIG) * _k, 21, Look.DIM)
		x += w + (ACT if boss else GAP) * _k
	if _t < 0.5 + (ended + 1) * 0.07:
		return
	var words := _words()
	draw_string(Look.bold, Vector2(0, floor_ + 58.0), words[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 25, words[1])


## What to make of it.
func _words() -> Array:
	var r := Game.run
	if HouseRules.in_words() != "":
		return ["House rules. This one does not go into the book.", Look.DIM]
	var l := Difficulty.at()
	if r.won:
		if not l.counts:
			return ["That was %s. Now try it with the other batteries." % l.name, _colour()]
		return [Career.in_words(l), _colour()]
	if r.best_before < 0:
		return ["First try on %s. Nobody expected much." % l.name, Look.AMBER]
	if r.reached > r.best_before:
		return ["Further than ever before.", Look.GREEN]
	if r.reached == r.best_before:
		return ["As far as ever before, and not a step further.", Look.AMBER]
	return ["Furthest so far: %s." % Career.place(r.best_before), Look.PAPER]


func _colour() -> Color:
	return LevelBox.COLOURS[Difficulty.now]


func _skull(c: Vector2, size_: float, col: Color) -> void:
	if col.a <= 0.0:
		return
	var hole := Color(0, 0, 0, 0.75 * col.a) if col.r > 0.5 else Color(1, 1, 1, 0.75)
	draw_circle(c - Vector2(0, size_ * 0.10), size_ * 0.40, col, true, -1.0, true)
	draw_rect(Rect2(c + Vector2(-size_ * 0.20, size_ * 0.16), Vector2(size_ * 0.40, size_ * 0.28)), col)
	for d: float in [-1.0, 1.0]:
		draw_circle(c + Vector2(d * size_ * 0.16, -size_ * 0.07), size_ * 0.105, hole, true, -1.0, true)
