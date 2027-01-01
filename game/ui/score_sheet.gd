class_name ScoreSheet
extends Control
## The paper with everybody's numbers on it: one of Dale's delivery notes. He has thousands of them and nothing to deliver.
## Held up with Tab, and at the end of the evening it lies there by itself. As a node it is the one for the end.

const C := ScoreBoard.C
const WIDE: Texture2D = preload("res://assets/ui/board/sheet_wide.png")
const SLIM: Texture2D = preload("res://assets/ui/board/sheet_slim.png")
const CAP: Texture2D = preload("res://assets/ui/board/cap.png")
const BOT: Texture2D = preload("res://assets/ui/board/stamp_bot.png")
const BODY := 860.0                    ## So much of these pictures is paper...
const FOOT := 96.0                     ## ...and the rest is the lower edge, which goes wherever the paper ends.
const MOST := 12                       ## People on one sheet. Eight at the table, and who has gone home as far as there is room.
const BIRO := Color(0.10, 0.17, 0.42)
const RUST := Color(0.56, 0.11, 0.04)
const PEN := Color(0.80, 0.13, 0.06, 0.88)

## What stands over a column, which number is in it, and how much room it needs.
const COLUMNS: Array[Array] = [["DAMAGE", C.DMG, 1.16], ["KILLS", C.KILLS, 0.96], ["BOSSES", C.BOSS, 1.12], ["PICK-UPS", C.HELPS, 1.0], ["TIMES\nDOWN", C.DOWNS, 0.88],
	["IN A ROW", C.STREAK, 1.0], ["FIGHTS\nWON", C.FIGHTS, 0.92], ["BETS\nWON", C.BETS, 0.86], ["NEW\nJUMPS", C.JUMPS, 0.9]]

## Dale, in biro. While somebody holds the paper up in the middle of a fight...
const ASIDES: Array[String] = ["If you can read this, nobody is driving your car.", "Same as last Thursday, then.", "I only count. You did this.", "No, you can't have it framed.", "Arguing with the numbers costs extra.",
	"Handwriting's mine. The rest is your fault.", "I've seen worse. Not on paper."]
## ...and when it is over.
const LAST_WORDS: Array[String] = ["Somebody keep this. I'm not.", "Read it and drive home slowly.", "I'll be putting this up in the toilet.", "Numbers don't lie. I've tried."]
const ALONE: Array[String] = ["Nobody to blame. Look around. Nobody.", "First and last. Congratulations.", "You against you. Tense."]
const NOT_IN_THE_BOOK := "House rules. This one stays out of the book."

var verdict: ScoreBoard.Verdict        ## For the titles.
var wait := 0.0                       ## Seconds until it is put down.
var _t := 0.0
static var _px := 1.0                  ## Pixels to one unit of the paper, so that the letters are as sharp as the screen.


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	Game.run.board.counted.connect(queue_redraw)


func _process(dt: float) -> void:
	if wait > 0.0:
		wait -= dt
		return
	if _t < 1.0:
		if _t == 0.0:
			Sfx.ui("board_sheet")
		_t = minf(1.0, _t + dt * 2.2)
		queue_redraw()


## Where the paper is once it lies there, in the space of whoever has put this here.
func paper() -> Rect2:
	var h := height(true, lines_of(true, verdict))
	var k := minf(size.x / SLIM.get_width(), size.y / h)
	return Rect2(position + Vector2(size.x - SLIM.get_width() * k, (size.y - h * k) * 0.5), Vector2(SLIM.get_width(), h) * k)


func _draw() -> void:
	if _t <= 0.0:
		return
	var h := height(true, lines_of(true, verdict))
	var k := minf(size.x / SLIM.get_width(), size.y / h)
	var e := 1.0 - pow(1.0 - _t, 3.0)
	# Against the right edge, and in the middle between top and bottom.
	var at := Vector2(size.x - SLIM.get_width() * k * 0.5 + (1.0 - e) * 1150.0 * k, size.y * 0.5)
	paint(self, Transform2D(0.011 + (1.0 - e) * 0.10, Vector2.ONE * k, 0.0, at), true, verdict, k)


# --- The paper --------------------------------------------------------------------------------------------------------------------------

## Who is on it. On the slim one, once the evening is over, everybody as they were judged.
static func rows_of(slim := false, v: ScoreBoard.Verdict = null) -> Array[ScoreBoard.Row]:
	return v.rows() if slim and v and v.evening else Game.run.board.rows


static func alone_on(slim := false, v: ScoreBoard.Verdict = null) -> bool:
	return v.people() < 2 if slim and v and v.evening else not Game.run.board.contest()


## How many lines there are. Alone there is one more, for what is in the book.
static func lines_of(slim := false, v: ScoreBoard.Verdict = null) -> int:
	return mini(rows_of(slim, v).size(), MOST) + int(alone_on(slim, v))


static func row_high(slim: bool, n: int) -> float:
	return clampf(600.0 / maxi(n, 1), 46.0, 72.0 if slim else 66.0)


static func height(slim: bool, n: int) -> float:
	return (112.0 if slim else 122.0) + (34.0 if slim else 42.0) + row_high(slim, n) * n + (74.0 if slim else 84.0)


## Paints it with its middle where `xf` is. `v`: where the titles come from, if there have been any. `px`: see _px.
static func paint(on: CanvasItem, xf: Transform2D, slim: bool, v: ScoreBoard.Verdict, px := 1.0) -> void:
	var rows := rows_of(slim, v)
	var alone := alone_on(slim, v)
	var n := lines_of(slim, v)
	var paper := SLIM if slim else WIDE
	var w := float(paper.get_width())
	var h := height(slim, n)
	var high := row_high(slim, n)
	_px = px
	xf = xf * Transform2D(0.0, Vector2(-w, -h) * 0.5)
	on.draw_set_transform_matrix(xf)
	sheet(on, paper, w, h, BODY, FOOT)
	var pad := 30.0 if slim else 46.0
	var y := _head(on, xf, slim, w, pad, alone)
	# The columns share what the names and the points leave over.
	var name_w := 252.0 if slim else 372.0
	var points_x := pad + 56.0 + name_w + (88.0 if slim else 118.0)
	var sum := 0.0
	for c: Array in COLUMNS:
		sum += float(c[2])
	var one := (w - pad * 0.7 - points_x - (10.0 if slim else 18.0)) / sum
	var mids := PackedFloat32Array()
	var x := points_x + (10.0 if slim else 18.0)
	for c: Array in COLUMNS:
		mids.append(x + one * float(c[2]) * 0.5)
		x += one * float(c[2])
	var band := 34.0 if slim else 42.0
	on.draw_rect(Rect2(pad * 0.55, y, w - pad * 1.1, band), Color(Look.INK, 0.10))
	var hs := 13 if slim else 16
	_over(on, "POINTS", points_x - (34.0 if slim else 44.0), y, band, hs + 1)
	for i in COLUMNS.size():
		_over(on, str(COLUMNS[i][0]), mids[i], y, band, hs)
	y += band
	var marks := _marks(alone, rows)
	for i in mini(rows.size(), MOST):
		_row(on, xf, rows[i], v, slim, Rect2(pad, y, w - pad * 2.0, high), name_w, points_x, mids, marks, alone)
		y += high
	if alone:
		_book(on, slim, Rect2(pad, y, w - pad * 2.0, high), name_w, points_x, mids)
		y += high
	_foot(on, xf, slim, w, h, y, pad, alone)
	on.draw_set_transform_matrix(Transform2D.IDENTITY)


## Paper of any length: as much of the picture as is needed, and the lower edge over the end of it.
static func sheet(on: CanvasItem, tex: Texture2D, w: float, h: float, body: float, foot: float, tint := Color.WHITE) -> void:
	for i in 4:
		on.draw_rect(Rect2(6.0 + i * 3.0, 10.0 + i * 4.0, w - 4.0 - i * 2.0, h - 6.0 - i * 2.0), Color(0, 0, 0, 0.11 * tint.a))
	var up := h - foot + 34.0            # It fades in over so many.
	on.draw_texture_rect_region(tex, Rect2(0, 0, w, up), Rect2(0, 0, w, minf(up, body)), tint)
	on.draw_texture_rect_region(tex, Rect2(0, h - foot, w, foot), Rect2(0, body, w, foot), tint)


static func _head(on: CanvasItem, xf: Transform2D, slim: bool, w: float, pad: float, alone: bool) -> float:
	var run := Game.run
	var ink := Color(Look.INK, 0.82)
	var fs := 21 if slim else 24
	var x := pad
	x += say(on, Look.big, Vector2(x, 42), "DALE'S HOBBY HOLE", fs, ink) + 14.0
	var from := x
	x += say(on, Look.big, Vector2(x, 42), "DELIVERY NOTE", fs, Color(Look.INK, 0.42))
	on.draw_line(Vector2(from - 5, 37), Vector2(x + 7, 31), PEN, 3.4, true)
	on.draw_line(Vector2(from - 2, 31), Vector2(x + 4, 38), PEN, 2.4, true)
	var words := "WHO CARRIED WHOM"
	if alone:
		words = "JUST YOU, THEN" if Net.players.size() < 2 else "YOU AND THE MACHINES"
	on.draw_set_transform_matrix(xf * Transform2D(-0.012, Vector2(pad - 2.0, 92 if slim else 100)))
	say(on, Look.hand, Vector2.ZERO, words, 41 if slim else 52, Look.INK)
	on.draw_set_transform_matrix(xf)
	# Boxes to fill in.
	var r := Rect2(w - pad - (330.0 if slim else 430.0), 24, 330.0 if slim else 430.0, 62.0 if slim else 70.0)
	var cut_ := r.position.x + r.size.x * 0.72
	on.draw_rect(r, Color(Look.INK, 0.5), false, 1.6)
	on.draw_line(Vector2(cut_, r.position.y), Vector2(cut_, r.end.y), Color(Look.INK, 0.5), 1.6)
	var ls := 13 if slim else 14
	say(on, Look.bold, r.position + Vector2(9, 17), "DELIVERED TO", ls, Color(Look.INK, 0.6))
	say(on, Look.bold, Vector2(cut_ + 9, r.position.y + 17), "WAVE", ls, Color(Look.INK, 0.6))
	var place := str(Content.ACTS[run.act]["name"])
	var ps := fit(Look.hand, place, 25 if slim else 29, cut_ - r.position.x - 20.0)
	say(on, Look.hand, Vector2(r.position.x + 10, r.end.y - 13), place, ps, BIRO)
	say(on, Look.hand, Vector2((cut_ + r.end.x) * 0.5, r.end.y - 12), str(run.wave + 1), 30 if slim else 35, BIRO, 1)
	return 112.0 if slim else 122.0


static func _over(on: CanvasItem, words: String, x: float, y: float, band: float, fs: int) -> void:
	var parts := words.split("\n")
	var step := fs * 0.98
	var at := y + band * 0.5 + fs * 0.36 - step * 0.5 * (parts.size() - 1)
	for p in parts:
		say(on, Look.bold, Vector2(x, at), p, fs, Color(Look.INK, 0.78), 1)
		at += step


static func _row(on: CanvasItem, xf: Transform2D, r: ScoreBoard.Row, v: ScoreBoard.Verdict, slim: bool, box: Rect2, name_w: float, points_x: float, mids: PackedFloat32Array, marks: Dictionary[int, int], alone: bool) -> void:
	var me := r.slot == Net.my_slot and not r.gone and not r.left
	var mid := box.get_center().y
	var tight := box.size.y < (58.0 if slim else 50.0)
	var small := box.size.y / 66.0 if tight else 1.0
	if me and not alone:
		_highlight(on, Rect2(box.position.x - 8.0, box.position.y + 4.0, box.size.x + 14.0, box.size.y - 8.0), r.slot)
	on.draw_line(Vector2(box.position.x - 8.0, box.end.y), Vector2(box.end.x + 8.0, box.end.y), Color(Look.INK, 0.20), 1.4)
	# At the end there is a second line under the numbers, for the title and what it was for.
	var m := r.merit
	if m == null and v and not r.gone:
		m = v.of(r.slot)
		if m and m.name != r.name:
			m = null                                 # Somebody else sat there.
	var up := mid - (13.0 * small if slim and not tight else 0.0)
	var dim := 0.42 if r.gone else (0.62 if r.bot else 1.0)
	var ink := Color(Look.INK, dim)
	# A sticker in the colour of the car, with the place on it.
	var dot := Vector2(box.position.x + 22.0, up)
	var big_ := (19.0 if slim else 22.0) * minf(small, 1.0)
	if r.bot:
		on.draw_set_transform_matrix(xf * Transform2D(-0.16, dot))
		var bw := 50.0 if slim else 60.0
		on.draw_texture_rect(BOT, Rect2(-bw * 0.5, -bw * 0.25, bw, bw * 0.5), false)
		on.draw_set_transform_matrix(xf)
	elif not r.gone:
		on.draw_circle(dot + Vector2(1.5, 2.5), big_, Color(0, 0, 0, 0.22), true, -1.0, true)
		on.draw_circle(dot, big_, Net.colour(r.slot).lerp(Color(0.9, 0.86, 0.76), 0.12), true, -1.0, true)
		if not alone:
			say(on, Look.big, dot + Vector2(0, big_ * 0.52), str(r.place), roundi(big_ * 1.38), Look.INK, 1)
		if (r.merit.slot == v.mvp) if r.merit else (r.slot == Game.run.board.crown):
			on.draw_set_transform_matrix(xf * Transform2D(-0.24, dot + Vector2(-big_ * 0.30, -big_ * 0.98)))
			var cw := big_ * 1.95
			var ch := cw * CAP.get_height() / CAP.get_width()
			on.draw_texture_rect(CAP, Rect2(-cw * 0.5, -ch * 0.62, cw, ch), false)
			on.draw_set_transform_matrix(xf)
	# The name, and under it what there is to say about them.
	var nx := box.position.x + (50.0 if slim else 58.0)
	var medal: int = (Net.players[r.slot] as Net.Player).medal if not r.gone and Net.players.has(r.slot) else 0
	var fs := fit(Look.hand, r.name, roundi((26.0 if slim else 30.0) * minf(1.0, small + 0.12)), name_w - (20.0 if medal > 0 else 0.0))
	var under := ""
	if r.gone:
		under = "went home"
	elif not slim and m:
		under = Titles.title(m.title)
	if r.since > 0 and not r.gone:
		under += (", " if under != "" else "") + "here " + ScoreBoard.since_words(r.since)
	if slim and m:
		under = ""
	var two := under != "" and not tight
	var base := up + fs * 0.34 - (10.0 if two else 0.0)
	var nw := say(on, Look.hand, Vector2(nx, base), r.name, fs, ink)
	Look.draw_medal(on, medal, Vector2(nx + nw + 15.0, base - fs * 0.33), fs * 0.95)
	if r.gone or r.left:
		on.draw_line(Vector2(nx - 4, base - fs * 0.30), Vector2(nx + nw + 5, base - fs * 0.40), Color(Look.INK, 0.5), 2.2, true)
	if two:
		var us := 16 if slim else 18
		say(on, Look.bold, Vector2(nx + 1, up + (20.0 if slim else 22.0)), cut(Look.bold, under, us, name_w), us, Color(RUST, 0.9) if m and not r.gone else Color(Look.INK, 0.55))
	# The numbers.
	var ps := roundi((29.0 if slim else 35.0) * small)
	var line := up + ps * 0.36
	var pw := say(on, Look.big, Vector2(points_x, line), Titles.thousands(r.points()), ps, ink, 2)
	if marks.get(C.POINTS, -1) == r.slot and not r.gone:
		_ring(on, Vector2(points_x - pw * 0.5, up), Vector2(pw * 0.5 + (15.0 if slim else 19.0), ps * 0.66), r.slot)
		if alone:
			_new(on, xf, Vector2(points_x + 12.0, up - ps * 0.62))
	var ns := roundi((22.0 if slim else 27.0) * small)
	line = up + ns * 0.35
	for i in COLUMNS.size():
		var c := int(COLUMNS[i][1])
		var words := short(r.v[c])
		var none: bool = r.v[c] == 0 and (r.gone or marks.get(c, -1) != r.slot)
		var cw := say(on, Look.semi, Vector2(mids[i], line), "-" if none else words, ns, Color(Look.INK, 0.25) if none else ink, 1)
		if marks.get(c, -1) == r.slot and not r.gone:
			_ring(on, Vector2(mids[i], up), Vector2(cw * 0.5 + (12.0 if slim else 15.0), ns * 0.70), r.slot * 7 + c)
			if alone:
				_new(on, xf, Vector2(mids[i] + cw * 0.5 + 8.0, up - ns * 0.72))
	if slim and m and not tight:
		var ty := up + 32.0
		var tx := nx + say(on, Look.bold, Vector2(nx, ty), Titles.title(m.title), 18, Color(RUST, maxf(dim, 0.6))) + 10.0
		var why := Titles.reason(m)
		if r.since > 0 and not why.contains("since"):
			why += " Here %s." % ScoreBoard.since_words(r.since)
		say(on, Look.semi, Vector2(tx, ty), cut(Look.semi, why, 18, box.end.x - tx), 18, Color(Look.INK, 0.72 * maxf(dim, 0.75)))


## Who is the best in which column. People only, and only if it means something. Going down least counts as well.
static func _marks(alone: bool, rows: Array[ScoreBoard.Row]) -> Dictionary[int, int]:
	var out: Dictionary[int, int] = {}
	var b := Game.run.board
	if alone:
		var me := b.row(Net.my_slot) if b.for_the_book() else null
		for c: int in [C.POINTS, C.DMG, C.KILLS, C.BOSS, C.STREAK]:
			if me and me.v[c] > b.record_before(c) and b.record_before(c) > 0:
				out[c] = me.slot
		return out
	for c in C.COUNT:
		var first := -1
		var most := 0
		var least := 1 << 30
		var many := 0
		var top := 0
		for r in rows:
			if r.bot or r.gone:
				continue
			var x := r.v[c] if c != C.DOWNS else -r.v[c]
			top = maxi(top, r.v[c])
			least = mini(least, x)
			if first < 0 or x > most:
				first = r.slot
				most = x
				many = 1
			elif x == most:
				many += 1
		if first >= 0 and many == 1 and most > least and top > 0:
			out[c] = first
	return out


## Alone: what there is to beat.
static func _book(on: CanvasItem, slim: bool, box: Rect2, name_w: float, points_x: float, mids: PackedFloat32Array) -> void:
	var b := Game.run.board
	var mid := box.get_center().y
	var nx := box.position.x + (50.0 if slim else 58.0)
	on.draw_rect(Rect2(box.position.x - 8.0, box.position.y, box.size.x + 16.0, box.size.y), Color(BIRO, 0.06))
	var wave := b.record_before(-1)
	say(on, Look.hand, Vector2(nx, mid - 1.0), "Best so far", 25 if slim else 29, BIRO)
	var us := 16 if slim else 18
	say(on, Look.bold, Vector2(nx + 1, mid + 21.0), cut(Look.bold, "got to wave %d" % wave if wave > 0 else "nothing in the book yet", us, name_w), us, Color(Look.INK, 0.55))
	var ps := 27 if slim else 32
	say(on, Look.big, Vector2(points_x, mid + ps * 0.36), Titles.thousands(b.record_before(C.POINTS)) if b.record_before(C.POINTS) > 0 else "-", ps, Color(BIRO, 0.9), 2)
	var ns := 21 if slim else 26
	for i in COLUMNS.size():
		var c := int(COLUMNS[i][1])
		var v := b.record_before(c)
		say(on, Look.semi, Vector2(mids[i], mid + ns * 0.35), short(v) if v > 0 else "", ns, Color(BIRO, 0.85), 1)


## Never been better.
static func _new(on: CanvasItem, xf: Transform2D, at: Vector2) -> void:
	on.draw_set_transform_matrix(xf * Transform2D(-0.22, at))
	say(on, Look.hand, Vector2.ZERO, "new!", 17, PEN, 1)
	on.draw_set_transform_matrix(xf)


static func _foot(on: CanvasItem, xf: Transform2D, slim: bool, w: float, h: float, y: float, pad: float, alone: bool) -> void:
	# What makes points is no secret.
	var fs := 14 if slim else 16
	var ink := Color(Look.INK, 0.62)
	var at := Vector2(pad, y + (h - y) * 0.5 - (6.0 if slim else 8.0))
	say(on, Look.semi, at, "%d damage is a point, if it was needed. Kills count by size. Picking somebody up %d," % [roundi(1.0 / ScoreBoard.PER_DAMAGE), ScoreBoard.HELP], fs, ink)
	say(on, Look.semi, at + Vector2(0, fs * 1.18), "winning a fist fight %d, a jump nobody has done in this wave %d a skull. Going down costs %d." % [ScoreBoard.FIST, ScoreBoard.SKULL, ScoreBoard.DOWN], fs, ink)
	var run := Game.run
	var pool := LAST_WORDS if run.phase == Run.P.OVER else (ALONE if alone else ASIDES)
	var words := pool[(run.wave + run.act) % pool.size()] if not alone or HouseRules.in_words() == "" else NOT_IN_THE_BOOK
	var room := w - pad * 2.4 - at.x - Look.semi.get_string_size("10 damage is a point, if it was needed. Kills count by size. Picking somebody up 400,", HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x - (30.0 if slim else 60.0)
	var ds := fit(Look.hand, words, 20 if slim else 25, room, 0.5)
	on.draw_set_transform_matrix(xf * Transform2D(-0.022, Vector2(w - pad - 34.0, y + (h - y) * 0.5 + 8.0)))
	say(on, Look.hand, Vector2.ZERO, words, ds, BIRO, 2)
	on.draw_set_transform_matrix(xf)


# --- Pens -------------------------------------------------------------------------------------------------------------------------------

static func say(on: CanvasItem, f: Font, p: Vector2, words: String, fs: int, col: Color, align := 0) -> float:
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	p.x -= w * (0.5 if align == 1 else (1.0 if align == 2 else 0.0))
	on.draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col, TextServer.JUSTIFICATION_NONE, TextServer.DIRECTION_AUTO, TextServer.ORIENTATION_HORIZONTAL, _px)
	return w


## Sets the sharpness for `say`, for whoever uses it outside of the paper.
static func sharp(px: float) -> void:
	_px = px


## The size at which something fits, not smaller than `least` of what was asked for.
static func fit(f: Font, words: String, fs: int, width: float, least := 0.6) -> int:
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	return fs if w <= width else maxi(roundi(fs * least), floori(fs * width / w))


static func cut(f: Font, words: String, fs: int, width: float) -> String:
	if f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x <= width:
		return words
	while words.length() > 1 and f.get_string_size(words + "...", HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > width:
		words = words.left(-1)
	return words.strip_edges() + "..."


static func short(v: int) -> String:
	return Titles.thousands(v) if v < 100000 else "%dk" % (v / 1000)


## Once round and a bit more, with a felt pen, in a hurry.
static func _ring(on: CanvasItem, mid: Vector2, half: Vector2, seed_: int, col := PEN) -> void:
	var p := PackedVector2Array()
	var a0 := -2.4 + 0.6 * sin(seed_ * 2.3)
	for i in 45:
		var t := i / 44.0
		var a := a0 + t * TAU * 1.10
		var r := 1.0 + 0.045 * sin(a * 2.0 + seed_) + 0.10 * (t - 0.4)
		p.append(mid + Vector2(cos(a) * half.x, sin(a) * half.y) * r)
	on.draw_polyline(p, col, 3.0, true)


static func _highlight(on: CanvasItem, r: Rect2, seed_: int) -> void:
	var j := func(i: int) -> float: return 3.0 * sin(seed_ * 1.7 + i * 2.1)
	var p := PackedVector2Array([Vector2(r.position.x + j.call(0), r.position.y + 3.0), Vector2(r.get_center().x, r.position.y + j.call(1) * 0.6), Vector2(r.end.x, r.position.y + 2.0 + j.call(2) * 0.5),
		Vector2(r.end.x + 4.0 + j.call(3), r.end.y - 5.0), Vector2(r.get_center().x + 90.0, r.end.y + j.call(4) * 0.6), Vector2(r.position.x - 4.0 + j.call(5), r.end.y - 1.0)])
	on.draw_colored_polygon(p, Color(1.0, 0.83, 0.12, 0.40))
