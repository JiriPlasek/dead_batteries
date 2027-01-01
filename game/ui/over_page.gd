class_name OverPage
extends Control
## Behind the menu when an evening is over: the paper with everybody's numbers, which Dale puts down on the right, the
## name of the best one stuck to the top of it, and a bit of dark under the words on the left. What is in between belongs
## to the people in the room (Finale).

const WIDTH := 940.0                   ## Of the paper, in a window 1080 high.
const DARK := Color(0.02, 0.016, 0.012)
const STRIP := Color("dcae3a")

var sheet := ScoreSheet.new()
var _top := Control.new()              ## The tape lies on the paper.
var _t := 0.0
var _at := 0.0                         ## When it is stuck on.
var _who := ""
var _more := ""
var _said := ""                        ## By Dale. The Hud, which would write it down, is not here any more.


func _init() -> void:
	name = "OverPage"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(sheet)
	_top.set_anchors_preset(Control.PRESET_FULL_RECT)
	_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_top.draw.connect(_draw_strip)
	add_child(_top)
	resized.connect(_fit)


func _ready() -> void:
	_judged(Game.run.board.verdict)
	Game.run.board.judged.connect(_judged)
	Game.run.board.counted.connect(func() -> void:
		# On a slow line the page is there before anybody has said who was the best.
		if sheet.verdict != Game.run.board.verdict:
			_judged(Game.run.board.verdict)
		_top.queue_redraw())
	sheet.wait = maxf(0.2, Game.main.finale.still_close())
	_at = sheet.wait + 0.75
	_fit()


func _judged(v: ScoreBoard.Verdict) -> void:
	sheet.verdict = v
	sheet.queue_redraw()
	_who = ""
	_more = ""
	var m := v.of(v.mvp) if v and v.mvp >= 0 else null
	if m:
		_who = "MVP: " + m.name
		var ahead := "%s ahead of %s" % [Titles.thousands(v.lead), v.second]
		if v.bot != "":
			_more = "Best of the people. %s was better." % v.bot
		elif v.lead <= 0:
			_more = "Level with %s. Arm wrestle." % v.second
		elif v.lead < m.points() * 0.03:
			_more = "By %s. %s wants a recount." % [Titles.thousands(v.lead), v.second]
		elif v.lead > m.points() * 0.5:
			_more = ahead + ". It wasn't close."
		else:
			_more = ahead + "."
	elif v and v.people() > 1:
		_who = "MVP: nobody"
		_more = "Not a single point. Dale keeps his cup."
	elif Game.main.finale.prize != "":
		_who = "Nobody left to beat"
		_more = "Dale keeps the cup. You keep the battery."
	else:
		_who = "Nobody to beat"
		_more = "So Dale keeps his cup."


## Where the paper lies in a window of that size.
static func sheet_at(full: Vector2) -> Rect2:
	var s := full.y / 1080.0
	var w := minf(WIDTH * s, full.x * 0.5)
	return Rect2(full.x - w - 34.0 * s, 46.0 * s, w, full.y - 92.0 * s)


func _fit() -> void:
	var r := sheet_at(size)
	sheet.position = r.position
	sheet.size = r.size
	queue_redraw()
	_top.queue_redraw()


func _process(dt: float) -> void:
	var before := _t
	_t += dt
	if before < _at and _t >= _at and _who != "":
		Sfx.ui("board_mvp")
	if _t >= _at and before < _at + 1.0:
		_top.queue_redraw()
	if Game.hud.words_now() != _said:
		_said = Game.hud.words_now()
		_top.queue_redraw()


func _draw() -> void:
	var a := Color(DARK, 0.80)
	var b := Color(DARK, 0.0)
	var h := size.y * 0.34
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(size.x, 0), Vector2(size.x, h), Vector2(0, h)]), PackedColorArray([a, a, b, b]))
	h = size.y * 0.60
	a.a = 0.66
	draw_polygon(PackedVector2Array([Vector2(0, h), Vector2(size.x, h), size, Vector2(0, size.y)]), PackedColorArray([b, b, a, a]))


## Who it is about, in the tape that Dale mends hoses with. And what he has to say about it.
func _draw_strip() -> void:
	var s := size.y / 1080.0
	ScoreSheet.sharp(1.0)
	if _said != "":
		var left := 610.0 * s                   # Of the buttons.
		var wide := size.x - 34.0 * s - left
		var ss := ScoreSheet.fit(Look.hand, _said, roundi(30 * s), wide - 60.0 * s)
		var w0 := Look.hand.get_string_size(_said, HORIZONTAL_ALIGNMENT_LEFT, -1, ss).x + 60.0 * s
		Look.draw_tape(_top, Rect2(left + (wide - w0) * 0.5, size.y - 104.0 * s, w0, 52.0 * s), Color(Look.TAPE, 0.94))
		ScoreSheet.say(_top, Look.hand, Vector2(left + wide * 0.5, size.y - 68.0 * s), _said, ss, Look.INK, 1)
	if _t < _at or _who == "":
		return
	var r := sheet.paper()
	var fs := ScoreSheet.fit(Look.hand, _who, roundi(48 * s), r.size.x * 0.60)
	var w := Look.hand.get_string_size(_who, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 56.0 * s
	_piece(r.position + Vector2(26.0 * s + w * 0.5, -25.0 * s), Vector2(w, 66.0 * s), -0.018, _who, fs, STRIP, _t - _at)
	fs = roundi(24 * s)
	var w2 := Look.hand.get_string_size(_more, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 34.0 * s
	# Next to it, or above it when both names are long.
	var up := 17.0 if w + w2 + 70.0 * s < r.size.x else 76.0
	_piece(Vector2(r.end.x - 22.0 * s - w2 * 0.5, r.position.y - up * s), Vector2(w2, 40.0 * s), 0.012, _more, fs, Look.TAPE, _t - _at - 0.35)


func _piece(mid: Vector2, box: Vector2, tilt: float, words: String, fs: int, col: Color, t: float) -> void:
	if t <= 0.0:
		return
	var k := 1.0 - pow(1.0 - clampf(t / 0.16, 0.0, 1.0), 2.0)
	_top.draw_set_transform_matrix(Transform2D(tilt - (1.0 - k) * 0.08, Vector2.ONE * (1.35 - 0.35 * k), 0.0, mid))
	_top.draw_rect(Rect2(-box * 0.5 + Vector2(4, 7), box), Color(0, 0, 0, 0.30 * k))
	Look.draw_tape(_top, Rect2(-box * 0.5, box), Color(col, k))
	ScoreSheet.say(_top, Look.hand, Vector2(0, fs * 0.35), words, fs, Color(Look.INK, k), 1)
	_top.draw_set_transform_matrix(Transform2D.IDENTITY)
