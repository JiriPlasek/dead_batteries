class_name Autopsy
extends Control
## What took my car apart, what one can do about it, and where the health of the whole evening went. Whoever loses has to know
## why, and go back in with a better idea. A flat band over the buttons: behind it are the legs of those who stand there, not
## their faces.

const PAD := 16.0
const ROW := 26.0
const ROWS := 4                        ## The worst three, and the rest.
const LATER := 1.3                     ## Seconds: first comes how far it went, then why it was no further.
const HAND := 23

var _t := 0.0
var _lesson := ""
var _tall := 0.0                       ## Of the lesson, which may need more than one line.
var _rows: Array[Array] = []           ## [what, share]
var _half := 0.0                       ## The width of each of the two columns.


## Is there anything to say?
static func worth_it() -> bool:
	return Game.run.cause != "" or not Game.run.pain.is_empty()


func _init() -> void:
	name = "Autopsy"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rows = shares(Game.run.pain, ROWS)
	var wide := RunStrip.room()
	_half = (wide - PAD * 2.0) * 0.5 if not _rows.is_empty() else wide
	_lesson = Content.lesson(Game.run.cause)
	if _lesson != "":
		_tall = Look.hand.get_multiline_string_size(_lesson, HORIZONTAL_ALIGNMENT_LEFT, _half, HAND).y + 8.0
	custom_minimum_size = Vector2(wide, PAD * 2.0 + maxf(68.0 + _tall if Game.run.cause != "" else 0.0, 32.0 + _rows.size() * ROW))


## The worst first, as shares of all of it: [what, share]. More than `most` of them, and the last one is all the others.
static func shares(pain: Dictionary[String, float], most: int) -> Array[Array]:
	var all := 0.0
	var by: Dictionary[String, float] = {}
	for cause: String in pain:
		var who := Content.culprit(cause)
		who = who[0].to_upper() + who.substr(1)
		by[who] = by.get(who, 0.0) + pain[cause]
		all += pain[cause]
	var out: Array[Array] = []
	if all < 1.0:
		return out
	for who: String in by:
		out.append([who, by[who] / all])
	out.sort_custom(func(a: Array, b: Array) -> bool: return a[1] > b[1])
	if out.size() > most:
		var rest := 0.0
		for o: Array in out.slice(most - 1):
			rest += float(o[1])
		out.resize(most - 1)
		out.append(["The rest", rest])
	return out


func _process(dt: float) -> void:
	_t += dt
	if _t < LATER + 1.5:
		queue_redraw()


func _draw() -> void:
	var on := smoothstep(0.0, 0.25, _t - LATER)
	if on <= 0.0:
		return
	draw_rect(Rect2(-PAD, 0, custom_minimum_size.x + PAD, size.y), Color(0.03, 0.028, 0.025, 0.82 * on))
	draw_rect(Rect2(-PAD, 0, 4.0, size.y), Color(Look.RED, on))
	var x := 0.0
	if Game.run.cause != "":
		var who := Content.culprit(Game.run.cause).to_upper()
		Look.write(self, 1.0, Look.semi, Vector2(0, PAD + 14.0), "CAUSE OF DEATH", 21, Color(Look.DIM, on), 0, 0.0)
		Look.write(self, 1.0, Look.big, Vector2(0, PAD + 58.0), who, _fit(Look.big, who, 38, _half), Color(Look.RED, on), 0, 0.0)
		if _lesson != "":
			draw_multiline_string(Look.hand, Vector2(0, PAD + 90.0), _lesson, HORIZONTAL_ALIGNMENT_LEFT, _half, HAND, -1, Color(Look.PAPER, on))
		x = _half + PAD
	if _rows.is_empty():
		return
	Look.write(self, 1.0, Look.semi, Vector2(x, PAD + 14.0), "WHERE YOUR HEALTH WENT", 21, Color(Look.DIM, on), 0, 0.0)
	var names := minf(170.0, _half * 0.42)
	var most := 0.01
	for r: Array in _rows:
		most = maxf(most, r[1])
	var y := PAD + 28.0
	for i in _rows.size():
		var grown := clampf((_t - LATER - 0.3 - i * 0.12) * 4.0, 0.0, 1.0)
		var col := Look.RED if i == 0 else (Look.DIM if _rows[i][0] == "The rest" else Look.TAPE)
		var long := maxf(3.0, (_half - names - 58.0) * float(_rows[i][1]) / most * ease(grown, 0.3))
		Look.write(self, 1.0, Look.semi, Vector2(x, y + 18.0), str(_rows[i][0]), _fit(Look.semi, str(_rows[i][0]), 22, names - 10.0), Color(Look.PAPER, on), 0, 0.0)
		draw_rect(Rect2(x + names, y + 4.0, long, 14.0), Color(col, on))
		Look.write(self, 1.0, Look.bold, Vector2(x + names + long + 9.0, y + 19.0), "%d%%" % roundi(float(_rows[i][1]) * 100.0), 22, Color(Look.PAPER, on * grown), 0, 0.0)
		y += ROW


## Some of them have long names.
static func _fit(f: Font, words: String, size_: int, wide: float) -> int:
	while size_ > 14 and f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x > wide:
		size_ -= 1
	return size_
