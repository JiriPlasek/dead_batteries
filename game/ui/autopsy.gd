class_name Autopsy
extends Control
## What took my car apart, what one can do about it, and where the health of the whole evening went. Whoever loses has to know
## why, and go back in with a better idea.

const WIDE := 560.0
const PAD := 18.0
const ROW := 27.0
const ROWS := 4                        ## The worst three, and the rest.
const NAME := 226.0                    ## So wide are the names next to the bars.
const LATER := 1.3                     ## Seconds: first comes how far it went, then why it was no further.

var _t := 0.0
var _lesson := ""
var _tall := 0.0                       ## Of the lesson, which may need two lines.
var _rows: Array[Array] = []           ## [what, share]


## Is there anything to say?
static func worth_it() -> bool:
	return Game.run.cause != "" or not Game.run.pain.is_empty()


func _init() -> void:
	name = "Autopsy"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_lesson = Content.lesson(Game.run.cause)
	if _lesson != "":
		_tall = Look.hand.get_multiline_string_size(_lesson, HORIZONTAL_ALIGNMENT_LEFT, WIDE, 23).y + 10.0
	_rows = shares(Game.run.pain, ROWS)
	custom_minimum_size = Vector2(WIDE, PAD * 2.0 + (74.0 + _tall if Game.run.cause != "" else 0.0) + (34.0 + _rows.size() * ROW if not _rows.is_empty() else 0.0))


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
	draw_rect(Rect2(-PAD, 0, WIDE + PAD * 2.0, size.y), Color(0.03, 0.028, 0.025, 0.72 * on))
	draw_rect(Rect2(-PAD, 0, 4.0, size.y), Color(Look.RED, on))
	var y := PAD
	if Game.run.cause != "":
		Look.write(self, 1.0, Look.semi, Vector2(0, y + 16.0), "CAUSE OF DEATH", 21, Color(Look.DIM, on), 0, 0.0)
		Look.write(self, 1.0, Look.big, Vector2(0, y + 60.0), Content.culprit(Game.run.cause).to_upper(), 38, Color(Look.RED, on), 0, 0.0)
		if _lesson != "":
			draw_multiline_string(Look.hand, Vector2(0, y + 94.0), _lesson, HORIZONTAL_ALIGNMENT_LEFT, WIDE, 23, -1, Color(Look.PAPER, on))
		y += 74.0 + _tall
	if _rows.is_empty():
		return
	Look.write(self, 1.0, Look.semi, Vector2(0, y + 22.0), "WHERE YOUR HEALTH WENT", 21, Color(Look.DIM, on), 0, 0.0)
	y += 34.0
	var most := 0.01
	for r: Array in _rows:
		most = maxf(most, r[1])
	for i in _rows.size():
		var grown := clampf((_t - LATER - 0.3 - i * 0.12) * 4.0, 0.0, 1.0)
		var col := Look.RED if i == 0 else (Look.DIM if _rows[i][0] == "The rest" else Look.TAPE)
		var long := maxf(3.0, (WIDE - NAME - 56.0) * float(_rows[i][1]) / most * ease(grown, 0.3))
		Look.write(self, 1.0, Look.semi, Vector2(0, y + 19.0), str(_rows[i][0]), _fit(str(_rows[i][0]), 22), Color(Look.PAPER, on), 0, 0.0)
		draw_rect(Rect2(NAME, y + 5.0, long, 14.0), Color(col, on))
		Look.write(self, 1.0, Look.bold, Vector2(NAME + long + 9.0, y + 20.0), "%d%%" % roundi(float(_rows[i][1]) * 100.0), 22, Color(Look.PAPER, on * grown), 0, 0.0)
		y += ROW


## Some of them have long names.
static func _fit(words: String, size_: int) -> int:
	while size_ > 15 and Look.semi.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x > NAME - 12.0:
		size_ -= 1
	return size_
