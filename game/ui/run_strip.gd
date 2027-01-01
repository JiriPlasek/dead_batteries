class_name RunStrip
extends Control
## How far this evening has got, next to how far I had ever got before: five squares for every act, the big one is the boss. One
## row with what to make of it behind it, because under it stand the people.

const SIDE := 27.0
const BIG := 36.0
const GAP := 5.0
const ACT := 18.0                      ## Between two acts.
const HIGH := 48.0                     ## The row, with room for the mark over a square.
const SIZE := 26                       ## Of the words...
const SMALL := 20                      ## ...and when there is not much room. If that is too large as well they go under the row.

var _t := 0.0
var _acts := 2
var _says: Array = []                  ## [words, colour]
var _size := SIZE
var _under := false


## So wide is what belongs to me: from the edge of the column to the paper with everybody's numbers.
static func room() -> float:
	var full := Game.main.menu.size
	if full.y <= 0.0:
		full = Vector2(1920, 1080)
	return clampf(OverPage.sheet_at(full).position.x - 110.0 - 34.0, 420.0, 840.0)


func _init() -> void:
	name = "RunStrip"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Whoever has gone round again sees all of it.
	_acts = maxi(Content.ACTS_BUILT, Game.run.stage + 1)
	_says = _words()
	var left := room() - _wide() - 22.0
	while _size > SMALL and _long() > left:
		_size -= 1
	if _long() > left:
		_under = true
		_size = 24
		while _size > 16 and _long() > room():
			_size -= 1
	custom_minimum_size = Vector2(room(), HIGH + (34.0 if _under else 0.0))


func _wide() -> float:
	return _acts * (4.0 * (SIDE + GAP) + BIG) + (_acts - 1) * ACT


func _long() -> float:
	return Look.bold.get_string_size(str(_says[0]), HORIZONTAL_ALIGNMENT_LEFT, -1, _size).x


func _process(dt: float) -> void:
	_t += dt
	if _t < 3.0:
		queue_redraw()


func _draw() -> void:
	var r := Game.run
	var col := LevelBox.COLOURS[Difficulty.now]
	var ended := r.reached                 # Here it ended, unless it did not.
	var k := minf(1.0, size.x / _wide())
	var x := 0.0
	for step in _acts * Career.STEPS:
		var boss := step % Career.STEPS == Career.STEPS - 1
		var w := (BIG if boss else SIDE) * k
		var box := Rect2(x, HIGH - w, w, w)
		# One after the other, as it went.
		var on := clampf((_t - 0.5 - step * 0.07) * 6.0, 0.0, 1.0)
		var done := step < ended or r.won
		draw_rect(box, Color(0.03, 0.028, 0.025, 0.85))
		draw_rect(box.grow(-1.0), Color(1, 1, 1, 0.20), false, 2.0)
		if done and on > 0.0:
			draw_rect(box.grow(-3.5 * k - (1.0 - on) * 7.0), col)
		elif step == ended and on > 0.0:
			draw_rect(box.grow(-3.5 * k), Color(Look.RED, 0.28 * on))
			var c := box.get_center()
			var q := w * 0.27 * (1.6 - 0.6 * on)
			for d: Vector2 in [Vector2(1, 1), Vector2(1, -1)]:
				draw_line(c - d * q, c + d * q, Color(Look.RED, on), 4.5 * k, true)
		if boss:
			_skull(box.get_center(), w * 0.56, Color(0.05, 0.04, 0.03, 0.9) if done and on > 0.0 else Color(1, 1, 1, 0.0 if step == ended else 0.35))
		if step == r.best_before and step > ended:
			# As far as I have ever got.
			var m := Vector2(box.get_center().x, box.position.y - 4.0)
			draw_colored_polygon(PackedVector2Array([m, m + Vector2(-7, -10), m + Vector2(7, -10)]), Look.PAPER)
		x += w + (ACT if boss else GAP) * k
	if _t < 0.5 + (ended + 1) * 0.07:
		return
	Look.write(self, 1.0, Look.bold, Vector2(0.0, HIGH + 27.0) if _under else Vector2(x - ACT * k + 22.0, HIGH - 6.0), str(_says[0]), _size, _says[1])


## What to make of it.
func _words() -> Array:
	var r := Game.run
	if HouseRules.in_words() != "":
		return ["House rules. This one does not go into the book.", Look.PAPER]
	var l := Difficulty.at()
	if r.won:
		if not l.counts:
			return ["That was %s. Now try it with the other batteries." % l.name, _colour()]
		if not r.counts():
			return ["You came in halfway. This one belongs to the others.", Look.PAPER]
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
