class_name BoardUi
extends Control
## Who is how good, on the glass: the list in the corner, who took the cap off whom, the whole sheet behind Tab, the best
## of a wave, and after a boss the card and the titles. It shows what ScoreBoard has and makes nothing up.

const C := ScoreBoard.C
const CARD: Texture2D = preload("res://assets/ui/board/card_mvp.png")
const NOTE: Texture2D = preload("res://assets/ui/board/sheet_note.png")
const BLISTER: Texture2D = preload("res://assets/ui/blister.png")
const STAR: Texture2D = preload("res://assets/ui/price.png")
const ROW := 50.0                      ## Height of a line in the corner.
const WIDE := 340.0
const CARD_SIZE := Vector2(400, 590)
const NOTE_BODY := 620.0
const NOTE_FOOT := 70.0
const STRIP_STAYS := 6.0

static var _faces: Dictionary[String, Texture2D] = {}

## A line in the corner, on its way to where it belongs.
class Slip:
	var at := 0
	var y := 0.0
	var up := 0.0                          ## Seconds left of having passed somebody...
	var down := 0.0                        ## ...or of having been passed.
	var quiet := 0.0
	var paid: Array[Array] = []            ## [words, colour, seconds].

var _slips: Dictionary[int, Slip] = {}
var _list := Control.new()             ## The list in the corner. It lies on the Hud, and is only drawn again when it has changed.
var _list_m := 46.0                    ## Where the Hud wants it, and how large.
var _list_s := 1.0
var _list_on := -9                     ## The last picture in which the Hud wanted it at all.
var _list_was := 0
var _list_wait := 0.0
var _tale := ""                        ## Who took the cap off whom.
var _tale_t := 99.0
var _best: ScoreBoard.Best
var _best_t := 99.0
var _card: ScoreBoard.Verdict
var _card_t := 0.0
var _dealt := 0
var _minutes := 0.0                    ## How far the titles are in the picture, while the table changes.
var _held := 0.0                       ## How far the sheet has been pulled into the picture.
var _other := false                    ## The other page: who carries what.
var _time := 0.0


func _init() -> void:
	name = "BoardUi"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	var b := Game.run.board
	_list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_list.draw.connect(_draw_list)
	Game.main.hud.add_child(_list)
	b.counted.connect(_on_counted)
	b.crowned.connect(_on_crowned)
	b.paid.connect(_on_paid)
	b.wave_over.connect(func(w: ScoreBoard.Best) -> void:
		_best = w
		_best_t = 0.0
		Sfx.ui("board_strip"))
	b.judged.connect(func(v: ScoreBoard.Verdict) -> void:
		_card = v
		_card_t = 0.0
		_dealt = 0
		if v.evening or v.mvp < 0:
			return
		Sfx.ui("board_mvp")
		var m := v.of(v.mvp)
		if m:
			Sfx.dale("board_bot_better" if v.bot != "" else "board_mvp_" + m.human, 2, 20.0))
	Game.run.phase_changed.connect(func(p: int) -> void:
		if p in [Run.P.IDLE, Run.P.PLACE]:
			_best = null
			_tale_t = 99.0
			_slips.clear()
			if p == Run.P.IDLE:
				_card = null)


## Every picture that is only fetched when somebody is on it.
static func files() -> Array[String]:
	var out: Array[String] = []
	for id in Content.human_ids():
		out.append("res://assets/ui/board/face_%s.png" % id)
	return out


static func face(human: String) -> Texture2D:
	if not _faces.has(human):
		var p := "res://assets/ui/board/face_%s.png" % human
		_faces[human] = load(p) if ResourceLoader.exists(p) else null
	return _faces[human]


# --- What happens -----------------------------------------------------------------------------------------------------------------------

func _on_counted() -> void:
	var b := Game.run.board
	var here: Array[int] = []
	for r in b.rows:
		if not r.gone and Net.players.has(r.slot):
			here.append(r.slot)
	var same := here.size() == _slips.size()
	for s: int in _slips.keys():
		if not here.has(s):
			_slips.erase(s)
			same = false
	for i in here.size():
		var q: Slip = _slips.get(here[i])
		if q == null:
			q = Slip.new()
			q.at = i
			q.y = i
			_slips[here[i]] = q
			continue
		if q.at == i:
			continue
		# Two who are equally good do not have to be announced four times a second.
		if same and b.contest() and q.quiet <= 0.0:
			q.quiet = 2.5
			if i < q.at:
				q.up = 1.1
			else:
				q.down = 1.1
			if here[i] == Net.my_slot and Game.run.fighting():
				Sfx.ui("board_up" if i < q.at else "board_down", -4.0)
		q.at = i


func _on_paid(slot: int, what: int, points: int) -> void:
	var q: Slip = _slips.get(slot)
	if q:
		q.paid.append(["%s%d  %s" % ["+" if points > 0 else "", points, ["pick-up", "fist fight", "new jump", "down"][what]], Look.GREEN if points > 0 else Look.RED, 0.0])
		if q.paid.size() > 2:
			q.paid.pop_front()


func _on_crowned(now: int, before: int) -> void:
	if now < 0 or Game.run.phase == Run.P.OVER:
		return
	var a := name_of(now)
	var b := name_of(before)
	var left_ := before >= 0 and not Net.players.has(before)
	if now == Net.my_slot:
		_tale = "The cap is yours. Everybody can see it." if before < 0 else ("%s has gone home. The cap is yours." % b if left_ else "You took the cap off %s." % b)
	elif before < 0:
		_tale = "%s has the cap. For now." % a
	elif left_:
		_tale = "%s has gone home. %s has the cap." % [b, a]
	elif before == Net.my_slot:
		_tale = "%s has taken the cap off you." % a
	else:
		_tale = "%s takes the cap off %s." % [a, b]
	_tale_t = 0.0
	Sfx.ui("board_cap")
	if before >= 0 and not left_:
		Sfx.dale("board_cap_taken", 1, 50.0)


## Whoever sits there, or sat there last.
static func name_of(slot: int) -> String:
	if Net.players.has(slot):
		return Net.players[slot].name
	for r in Game.run.board.rows:
		if r.slot == slot:
			return r.name
	return "Somebody"


# --- What can be seen -------------------------------------------------------------------------------------------------------------------

## Somebody is holding up the paper: with the key for it, or in the shop with the one for looking back, because the first
## one goes back to the car there.
func _wanted() -> bool:
	var run := Game.run
	var main := Game.main
	if run.phase in [Run.P.IDLE, Run.P.RISE, Run.P.OVER] or main.menu.visible or main.chat.typing() or main.spoils.is_open():
		return false
	if main.shop.is_open():
		return Input.is_action_pressed(&"look_back")
	if run.phase == Run.P.SHOP or Game.placing.mine() or Game.fight.me() != null:
		return false
	return Input.is_action_pressed(&"team")


## The page with what everybody carries, which the Hud draws.
func other_page() -> bool:
	return _held > 0.0 and _other and Game.driver.active


func _process(dt: float) -> void:
	_time += dt
	_tale_t += dt
	_best_t += dt
	_card_t += dt
	var want := _wanted()
	if want and _held <= 0.0:
		_other = false
		Sfx.ui("board_sheet")
	if want and not Game.main.shop.is_open() and Input.is_action_just_pressed(&"ready"):
		_other = not _other
		Sfx.ui("board_sheet")
	_held = move_toward(_held, 1.0 if want else 0.0, dt * 7.0)
	var run := Game.run
	# Not when the whole evening has just been read out.
	_minutes = move_toward(_minutes, 1.0 if run.phase == Run.P.CHANGE and Net.now() > run.starts + 0.8 and _card and not _card.evening else 0.0, dt * 2.0)
	var moving := false
	for s: int in _slips:
		var q := _slips[s]
		q.y = lerpf(q.y, q.at, 1.0 - exp(-9.0 * dt)) if absf(q.y - q.at) > 0.004 else float(q.at)
		moving = moving or q.y != q.at or q.up > 0.0 or q.down > 0.0 or not q.paid.is_empty()
		q.up = maxf(0.0, q.up - dt)
		q.down = maxf(0.0, q.down - dt)
		q.quiet = maxf(0.0, q.quiet - dt)
		for i in range(q.paid.size() - 1, -1, -1):
			q.paid[i][2] = float(q.paid[i][2]) + dt
			if float(q.paid[i][2]) > 2.4:
				q.paid.remove_at(i)
	_list.visible = Engine.get_process_frames() - _list_on <= 1
	_list_wait -= dt
	if _list.visible and (_list_wait <= 0.0 or moving):
		# Twenty times a second is enough for eight bars. Whoever is on the way to another place needs every picture.
		var now := _list_now()
		if now != _list_was:
			_list_was = now
			_list_wait = 0.05
			_list.queue_redraw()
	queue_redraw()


func _draw() -> void:
	var run := Game.run
	var main := Game.main
	if run == null or run.phase == Run.P.IDLE or main.menu.visible:
		return
	# As large as the rest of the interface, but never larger than the window.
	var s := Settings.pct("access/hud_scale") * size.y / 1080.0
	if main.shop.is_open() or main.spoils.is_open():
		pass
	elif run.phase == Run.P.SHOP:
		_draw_best(s)
	elif has_card():
		_draw_card(s)
	elif _minutes > 0.0 and _card and _card.list.size() > 1:
		_draw_minutes(s)
	elif run.fighting() or run.phase == Run.P.INTRO:
		_draw_tale(s)
	if _held > 0.0 and not other_page():
		_draw_sheet()
	draw_set_transform_matrix(Transform2D.IDENTITY)


# --- In the corner ---------------------------------------------------------------------------------------------------------------------

## The Hud wants the list in its corner, in this picture.
func corner(m: float, s: float) -> void:
	_list_on = Engine.get_process_frames()
	_list_m = m
	_list_s = s


## Everything the list shows, as one number.
func _list_now() -> int:
	var b := Game.run.board
	var a: Array = [b.seq, b.crown, _list_m, _list_s, _held > 0.4 and not other_page(), Settings.on("access/hud_contrast")]
	for s: int in _slips:
		var c: Car = Game.cars.all.get(s)
		var q := _slips[s]
		a.append_array([s, q.y, q.up, q.down])
		a.append_array([c.alive, int(c.hp / maxf(c.max_hp(), 1.0) * 75.0), int(c.revive * 75.0)] if c else [-1])
		for p in q.paid:
			a.append(p[2])
	return a.hash()


## Who is where, how they are doing, and how far it is to the next one.
func _draw_list() -> void:
	if _held > 0.4 and not other_page():
		return                                   # The whole sheet is there, and lies on top of this.
	var b := Game.run.board
	var list: Array[ScoreBoard.Row] = []
	for r in b.rows:
		if _slips.has(r.slot) and not r.gone and Net.players.has(r.slot):
			list.append(r)
	# Whoever is passing somebody lies on top.
	list.sort_custom(func(x: ScoreBoard.Row, y: ScoreBoard.Row) -> bool: return _slips[x.slot].up < _slips[y.slot].up)
	for r in list:
		_line(_list, r, b, _list_m, _list_s)


## Arrows on the rim of the picture go round the list instead of over it.
func beside(at: Vector2, rim: Rect2, s: float) -> Vector2:
	if not Game.run.board.contest():
		return at
	var end := Vector2(46.0 + WIDE + 60.0, 46.0 + _slips.size() * ROW + 66.0) * s
	if at.x >= end.x or at.y >= end.y:
		return at
	return Vector2(at.x, end.y) if at.x <= rim.position.x + 1.0 else Vector2(end.x, at.y)


func _line(on: CanvasItem, r: ScoreBoard.Row, b: ScoreBoard, m: float, s: float) -> void:
	var q := _slips[r.slot]
	var c: Car = Game.cars.all.get(r.slot)       # Nobody loses their place because their car is not on the table just now.
	var down := c != null and not c.alive
	var y := m + (q.y * ROW + 1.0) * s
	var me := r.slot == Net.my_slot
	var plain := Settings.on("access/hud_contrast")
	var taped := me and not plain
	if taped:
		Look.draw_tape(on, Rect2(m - 10.0 * s, y - 3.0 * s, WIDE * s, 46.0 * s), Color(Look.TAPE, 0.94))
	# Passing somebody it covers them, and the light goes out slowly.
	if q.up > 0.0:
		Look.draw_tape(on, Rect2(m - 10.0 * s, y - 3.0 * s, WIDE * s, 46.0 * s), Color(Color("a8730f") if not taped else Look.AMBER, 0.94 * minf(1.0, q.up * 1.6)))
	elif q.down > 0.0:
		on.draw_rect(Rect2(m - 10.0 * s, y - 3.0 * s, WIDE * s, 46.0 * s), Color(Look.RED, 0.34 * minf(1.0, q.down)))
	var col := Look.INK if taped else (Look.RED if down else Look.PAPER)
	var low := Color(Look.INK, 0.72) if taped else Look.DIM
	# The place. Machines have none.
	if r.bot:
		_put(on, s, Look.bold, Vector2(m + 13.0 * s, y + 26.0 * s), "BOT", 15, low, 1, taped)
	else:
		var pop := 1.0 + 0.5 * maxf(0.0, q.up - 0.75) / 0.35
		_put(on, s, Look.big, Vector2(m + 13.0 * s, y + 32.0 * s), str(r.place), roundi(30.0 * pop), col, 1, taped)
	on.draw_rect(Rect2(m + 31.0 * s, y + 1.0 * s, 6.0 * s, 38.0 * s), Net.colour(r.slot))
	# The points stand still while the names take what is left.
	var words := Titles.thousands(r.points())
	var ps := 26
	var pw := Look.big.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(ps * s)).x
	var right := m + (WIDE - 22.0) * s
	_put(on, s, Look.big, Vector2(right, y + 30.0 * s), words, ps, Look.PAPER if down and not taped else col, 2, taped)
	var room := right - pw - 14.0 * s - (m + 46.0 * s)
	var cap := r.slot == b.crown
	var wide := room - (34.0 * s if cap else 0.0)
	var fs := roundi(ScoreSheet.fit(Look.bold, r.name, roundi(23 * s), wide, 0.8) / s)
	var name_ := ScoreSheet.cut(Look.bold, r.name, roundi(fs * s), wide)
	_put(on, s, Look.bold, Vector2(m + 46.0 * s, y + 18.0 * s), name_, fs, Look.RED.darkened(0.25) if taped and down else col, 0, taped)
	if cap:
		var x := m + 50.0 * s + Look.bold.get_string_size(name_, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(fs * s)).x
		var w := 31.0 * s
		var h := w * ScoreSheet.CAP.get_height() / ScoreSheet.CAP.get_width()
		on.draw_texture_rect(ScoreSheet.CAP, Rect2(x, y + 10.0 * s - h * 0.5, w, h), false)
	# Under it how they are. My own battery and health are large at the bottom; here it says what it takes.
	if c == null:
		var put: Placing.Put = Game.placing.puts.get(r.slot)
		_put(on, s, Look.semi, Vector2(m + 46.0 * s, y + 36.0 * s), "off the table" if put and put.fell else "sitting down", 17, low if taped else Look.PAPER, 0, taped)
	elif down:
		Look.bar(on, s, Rect2(m + 48.0 * s, y + 30.0 * s, 150.0 * s, 6.0 * s), c.revive, Look.GREEN)
	elif me:
		var gap := _gap(r, b, true)
		var gs := ScoreSheet.fit(Look.semi, gap, roundi(17 * s), room, 0.88)
		if Look.semi.get_string_size(gap, HORIZONTAL_ALIGNMENT_LEFT, -1, gs).x > room:
			gap = _gap(r, b, false)              # A long name. It stands in the next line anyway.
			gs = roundi(17 * s)
		_put(on, s, Look.semi, Vector2(m + 46.0 * s, y + 36.0 * s), gap, roundi(gs / s), low if taped else Look.PAPER, 0, taped)
	else:
		Look.bar(on, s, Rect2(m + 48.0 * s, y + 30.0 * s, 150.0 * s, 6.0 * s), c.hp / maxf(c.max_hp(), 1.0), Look.RED if c.hp < c.max_hp() * 0.35 else Look.PAPER)
	# What they have just been paid for, or what it cost them.
	var px := m + (WIDE + 2.0) * s
	for i in q.paid.size():
		var t := float(q.paid[i][2])
		var a := smoothstep(0.0, 0.12, t) * (1.0 - smoothstep(1.9, 2.4, t))
		Look.write(on, s, Look.bold, Vector2(px + (1.0 - smoothstep(0.0, 0.2, t)) * -24.0 * s, y + (28.0 - 24.0 * (q.paid.size() - 1 - i)) * s), str(q.paid[i][0]), 23, Color(q.paid[i][1] as Color, a))


func _put(on: CanvasItem, s: float, f: Font, p: Vector2, words: String, fs: int, col: Color, align: int, flat: bool) -> void:
	if not flat:
		Look.write(on, s, f, p, words, fs, col, align)
		return
	fs = maxi(6, roundi(fs * s))
	p.x -= f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x * (0.5 if align == 1 else (1.0 if align == 2 else 0.0))
	on.draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


## How far it is to the one in front, or how far behind the next one is.
static func _gap(me: ScoreBoard.Row, b: ScoreBoard, named: bool) -> String:
	for r in b.rows:
		if r.bot or r.gone or r.slot == me.slot:
			continue
		if r.place == me.place - 1:
			return Titles.thousands(r.points() - me.points()) + (" behind " + r.name if named else " behind")
		if me.place == 1 and r.place == 2:
			return Titles.thousands(me.points() - r.points()) + (" ahead of " + r.name if named else " ahead")
	return ""


# --- The cap changes hands ------------------------------------------------------------------------------------------------------------

func _draw_tale(s: float) -> void:
	const STAYS := 3.6
	# The name of the wave stands there first.
	if Game.hud.title_shown():
		_tale_t = minf(_tale_t, 0.0) if _tale_t < 1.0 else _tale_t
	if _tale == "" or _tale_t >= STAYS or _tale_t <= 0.0:
		return
	var k := 1.0 - pow(1.0 - smoothstep(0.0, 0.28, _tale_t), 2.0)
	var out := smoothstep(STAYS - 0.3, STAYS, _tale_t)
	var fs := roundi(29 * s)
	var w := Look.hand.get_string_size(_tale, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 100.0 * s
	var mid := Vector2(size.x * 0.5, 176.0 * s - 40.0 * s * (1.0 - k))
	var a := k * (1.0 - out)
	draw_set_transform_matrix(Transform2D(-0.012, mid))
	Look.draw_tape(self, Rect2(-w * 0.5, -25.0 * s, w, 50.0 * s), Color(Look.TAPE, 0.95 * a))
	draw_string(Look.hand, Vector2(-w * 0.5 + 72.0 * s, 10.0 * s), _tale, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(Look.INK, a))
	# It lands on the end of the tape a moment later.
	var hop := clampf((_tale_t - 0.18) / 0.32, 0.0, 1.0)
	var cw := 62.0 * s * (1.0 + 0.9 * (1.0 - hop))
	var ch := cw * ScoreSheet.CAP.get_height() / ScoreSheet.CAP.get_width()
	draw_set_transform_matrix(Transform2D(-0.30 - (1.0 - hop) * 2.4, mid + Vector2(-w * 0.5 + 36.0 * s, -9.0 * s - sin(hop * PI) * 46.0 * s)))
	draw_texture_rect(ScoreSheet.CAP, Rect2(-cw * 0.5, -ch * 0.5, cw, ch), false, Color(1, 1, 1, a * smoothstep(0.0, 0.3, hop)))
	draw_set_transform_matrix(Transform2D.IDENTITY)


# --- After a wave ----------------------------------------------------------------------------------------------------------------------

## The best of it, for as long as it takes Dale to unlock the shop.
func _draw_best(s: float) -> void:
	if _best == null or _best_t > STRIP_STAYS or _best_t < 0.25:
		return
	var t := _best_t - 0.25
	var k := 1.0 - pow(1.0 - clampf(t / 0.35, 0.0, 1.0), 3.0)
	var a := k * (1.0 - smoothstep(STRIP_STAYS - 0.65, STRIP_STAYS - 0.25, _best_t))
	var w := 660.0
	var h := 104.0
	var mid := Vector2(size.x * 0.5 - (1.0 - k) * 260.0 * s, 352.0 * s)
	var xf := Transform2D(-0.014, Vector2.ONE * s, 0.0, mid) * Transform2D(0.0, Vector2(-w, -h) * 0.5)
	ScoreSheet.sharp(s)
	draw_set_transform_matrix(xf)
	draw_rect(Rect2(5, 8, w, h), Color(0, 0, 0, 0.35 * a))
	Look.draw_tape(self, Rect2(0, 0, w, h), Color(Color("ddd2b4"), a))
	var human := _human_of(_best.slot, _best.name)
	_photo(xf * Transform2D(0.05, Vector2(64, 50)), human, 96.0, a)
	draw_set_transform_matrix(xf)
	var ink := Color(Look.INK, a)
	ScoreSheet.say(self, Look.bold, Vector2(132, 27), "BEST OF WAVE %d" % (_best.wave + 1), 20, Color(ScoreSheet.RUST, a))
	var ps := ScoreSheet.say(self, Look.big, Vector2(w - 26, 66), Titles.thousands(_best.points), 48, ink, 2)
	var fs := ScoreSheet.fit(Look.big, _best.name.to_upper(), 42, w - 170.0 - ps - 24.0)
	ScoreSheet.say(self, Look.big, Vector2(131, 69), _best.name.to_upper(), fs, ink)
	ScoreSheet.say(self, Look.semi, Vector2(132, 93), "%s ahead of %s" % [Titles.thousands(_best.lead), _best.second], 20, Color(ink, 0.75 * a))
	ScoreSheet.say(self, Look.semi, Vector2(w - 26, 93), "%s kills" % Titles.thousands(_best.kills), 20, Color(ink, 0.75 * a), 2)
	if _best.bot != "" and t > 0.55:
		_machine(xf * Transform2D(0.03, Vector2(w * 0.60, h + 20.0)), _best.bot, 560.0, a * clampf((t - 0.55) * 5.0, 0.0, 1.0))
	draw_set_transform_matrix(Transform2D.IDENTITY)


## The same in one line at the head of the shop, for as long as the shop is open. In the units of its page.
func shop_line(on: CanvasItem, at: Vector2, width: float) -> void:
	var b := Game.run.board
	var key := Inputs.label(&"look_back")
	var hint := "hold %s   %s" % [key, "who carried whom" if b.contest() else "your numbers"]
	var x := at.x
	var end := at.x + width
	end -= Look.semi.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
	on.draw_string(Look.semi, Vector2(end, at.y), hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Look.AMBER)
	if _best == null or not b.contest():
		return
	for p: Array in [["BEST OF WAVE %d" % (_best.wave + 1), Look.bold, Look.DIM], [_best.name, Look.bold, Look.PAPER], ["%s points, %s ahead of %s" % [Titles.thousands(_best.points), Titles.thousands(_best.lead), _best.second], Look.semi, Look.DIM]]:
		var f: Font = p[1]
		var words := ScoreSheet.cut(f, str(p[0]), 22, end - 30.0 - x)
		on.draw_string(f, Vector2(x, at.y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, p[2])
		x += f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x + 14.0
		if x > end - 60.0:
			return


# --- After a boss ------------------------------------------------------------------------------------------------------------------------

## The card and the titles are there, or will be in a moment. What Dale says goes under them.
func has_card() -> bool:
	return Game.run.phase == Run.P.SPOILS and Game.run.spoils.state == Spoils.S.PARTY and _card != null and not _card.evening


## The card and the titles, side by side at the right, while everybody is still picking up money.
func _draw_card(s: float) -> void:
	var t := _card_t - 0.7
	if t <= 0.0:
		return
	var many := _card.list.size()
	var nh := _note_high(many)
	var note_w := float(NOTE.get_width())
	# Small windows and long lists: it all gets smaller, so that it fits between the headline and what Dale says.
	var k := minf(s, minf((size.x * 0.5 - 20.0 * s) / (note_w + (CARD_SIZE.x + 14.0 if _card.mvp >= 0 else 0.0)), size.y * 0.54 / maxf(nh, CARD_SIZE.y)))
	var right := size.x - 40.0 * s
	var mid := size.y * 0.536
	ScoreSheet.sharp(k)
	if _card.mvp >= 0:
		_mvp(Transform2D(0.0, Vector2.ONE * k, 0.0, Vector2(right - (note_w + 14.0 + CARD_SIZE.x * 0.5) * k, mid)), t)
	_note(Transform2D(0.012, Vector2.ONE * k, 0.0, Vector2(right - note_w * 0.5 * k, mid)), t - 0.45, 0.16)


## The titles once more, while the table changes and nobody has anything to do.
func _draw_minutes(s: float) -> void:
	var nh := _note_high(_card.list.size())
	var k := minf(s, size.y * 0.72 / nh)
	var e := 1.0 - pow(1.0 - _minutes, 3.0)
	ScoreSheet.sharp(k)
	_note(Transform2D(-0.014, Vector2.ONE * k, 0.0, Vector2((46.0 * s + NOTE.get_width() * 0.5 * k) * e - 600.0 * k * (1.0 - e), size.y * 0.45)), 99.0, 0.0)


## One person, under plastic. `xf`: its middle.
func _mvp(xf: Transform2D, t: float) -> void:
	var m := _card.of(_card.mvp)
	if m == null:
		return
	var k := 1.0 - pow(1.0 - clampf(t / 0.30, 0.0, 1.0), 3.0)
	xf = xf * Transform2D(-0.030 - (1.0 - k) * 0.5, Vector2.ONE * (1.0 + 0.5 * (1.0 - k)), 0.0, Vector2(0, -300.0 * (1.0 - k)))
	var o := -CARD_SIZE * 0.5
	var box := xf * Transform2D(0.0, o)
	draw_set_transform_matrix(box)
	for i in 4:
		draw_rect(Rect2(6.0 + i * 3.0, 9.0 + i * 4.0, CARD_SIZE.x - 6.0, CARD_SIZE.y - 6.0), Color(0, 0, 0, 0.13 * k))
	draw_texture_rect(CARD, Rect2(Vector2.ZERO, CARD_SIZE), false, Color(1, 1, 1, k))
	_photo(box * Transform2D(-0.025, Vector2(196, 267)), m.human, 196.0, k)
	draw_set_transform_matrix(box)
	draw_texture_rect(BLISTER, Rect2(74, 156, 246, 222), false, Color(1, 1, 1, k))
	# What it costs to be this good.
	var pop := clampf((t - 0.35) / 0.18, 0.0, 1.0)
	if pop > 0.0:
		draw_set_transform_matrix(box * Transform2D(-0.16, Vector2.ONE * (2.0 - pop), 0.0, Vector2(328, 342)))
		draw_texture_rect(STAR, Rect2(-62, -58, 124, 124), false, Color(0, 0, 0, 0.35 * pop))
		draw_texture_rect(STAR, Rect2(-62, -62, 124, 124), false, Color(1, 1, 1, pop))
		var words := Titles.thousands(m.points())
		ScoreSheet.say(self, Look.big, Vector2(0, 11), words, ScoreSheet.fit(Look.big, words, 33, 92.0), Color(Look.INK, pop), 1)
		ScoreSheet.say(self, Look.bold, Vector2(0, 30), "POINTS", 15, Color(Look.INK, 0.8 * pop), 1)
		draw_set_transform_matrix(box)
	var ink := Color(Look.INK, k)
	var name_ := m.name.to_upper()
	ScoreSheet.say(self, Look.big, Vector2(26, 446), name_, ScoreSheet.fit(Look.big, name_, 46, 348.0), ink)
	var y := 476.0
	for l in _deeds(m):
		ScoreSheet.say(self, Look.semi, Vector2(27, y), ScoreSheet.cut(Look.semi, l, 21, 350.0), 21, Color(ink, 0.82 * k))
		y += 25.0
	ScoreSheet.say(self, Look.semi, Vector2(200, 575), "ACT %d. ONE ONLY. SHOP-SOILED. DO NOT ENCOURAGE." % (_card.act + 1), 13, Color(ink, 0.6 * k), 1)
	if _card.bot != "" and t > 0.9:
		_machine(box * Transform2D(-0.04, Vector2(202, 570)), _card.bot, 420.0, clampf((t - 0.9) * 5.0, 0.0, 1.0))
	draw_set_transform_matrix(Transform2D.IDENTITY)


## What the best one did, in a few lines.
func _deeds(m: ScoreBoard.Merit) -> Array[String]:
	var out: Array[String] = []
	if _card.second != "":
		out.append("%s ahead of %s." % [Titles.thousands(_card.lead), _card.second])
	if _card.share > 0:
		out.append("%d%% of %s, %s kills." % [_card.share, Content.ACTS[_card.act]["boss_name"], Titles.thousands(m.v[C.KILLS])])
	else:
		out.append("%s kills." % Titles.thousands(m.v[C.KILLS]))
	var more: Array[String] = []
	for w: Array in [[C.HELPS, "1 pick-up", "%d pick-ups"], [C.FIGHTS, "1 fist fight", "%d fist fights"], [C.STREAK, "", "%d in a row"], [C.JUMPS, "1 new jump", "%d new jumps"], [C.DOWNS, "down once", "%d times down"]]:
		var v := m.v[int(w[0])]
		if more.size() < 3 and (v > 1 or v == 1 and str(w[1]) != ""):
			more.append(str(w[1]) if v == 1 else str(w[2]) % v)
	if not more.is_empty():
		var l := ", ".join(more) + "."
		out.append(l.left(1).to_upper() + l.substr(1))
	return out


static func _note_high(n: int) -> float:
	return 60.0 + n * 60.0 + 18.0


## Everybody's title on a sheet of paper, dealt one after the other. `xf`: its middle.
func _note(xf: Transform2D, t: float, each: float) -> void:
	if t <= 0.0:
		return
	var n := _card.list.size()
	var w := float(NOTE.get_width())
	var h := _note_high(n)
	var k := 1.0 - pow(1.0 - clampf(t / 0.3, 0.0, 1.0), 3.0)
	xf = xf * Transform2D((1.0 - k) * 0.12, Vector2((1.0 - k) * 380.0, 0)) * Transform2D(0.0, Vector2(-w, -h) * 0.5)
	draw_set_transform_matrix(xf)
	ScoreSheet.sheet(self, NOTE, w, h, NOTE_BODY, NOTE_FOOT, Color(1, 1, 1, k))
	ScoreSheet.say(self, Look.big, Vector2(24, 45), "EVERYBODY GETS ONE" if _card.mvp >= 0 else "FOR THE RECORD", 31, Color(Look.INK, 0.9 * k))
	ScoreSheet.say(self, Look.hand, Vector2(w - 26, 43), "no swapping", 21, Color(ScoreSheet.BIRO, k), 2)
	draw_line(Vector2(20, 57), Vector2(w - 20, 57), Color(Look.INK, 0.35 * k), 2.0)
	var y := 60.0
	for i in n:
		var a := clampf((t - 0.25 - each * i) * 6.0, 0.0, 1.0)
		if a <= 0.0:
			break
		if i >= _dealt:
			_dealt = i + 1
			Sfx.ui("board_title", -6.0)
		_merit(xf, _card.list[i], Rect2(18, y, w - 36.0, 60.0), a)
		y += 60.0
	draw_set_transform_matrix(Transform2D.IDENTITY)


func _merit(xf: Transform2D, m: ScoreBoard.Merit, box: Rect2, a: float) -> void:
	draw_set_transform_matrix(xf)
	var mid := box.get_center().y
	var me := m.slot == Net.my_slot and not m.gone
	if me:
		ScoreSheet._highlight(self, Rect2(box.position.x + 2.0, box.position.y + 5.0, box.size.x - 4.0, box.size.y - 8.0), m.slot)
	draw_line(Vector2(box.position.x, box.end.y), Vector2(box.end.x, box.end.y), Color(Look.INK, 0.18 * a), 1.3)
	if m.bot:
		draw_set_transform_matrix(xf * Transform2D(-0.14, Vector2(box.position.x + 28.0, mid)))
		draw_texture_rect(ScoreSheet.BOT, Rect2(-27, -13.5, 54, 27), false, Color(1, 1, 1, a))
	else:
		_photo(xf * Transform2D(0.05 * sin(m.slot * 2.1 + 0.6), Vector2(box.position.x + 28.0, mid)), m.human, 50.0, a)
	draw_set_transform_matrix(xf)
	var x := box.position.x + 62.0
	var words := Titles.title(m.title)
	# The title is stamped on: it comes from above.
	var tw := Look.big.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x
	draw_set_transform_matrix(xf * Transform2D(0.0, Vector2.ONE * (1.0 + 0.7 * (1.0 - a)), 0.0, Vector2(box.end.x - 8.0 - tw * 0.5, mid - 8.0)))
	ScoreSheet.say(self, Look.big, Vector2(0, 9), words, 24, Color(ScoreSheet.RUST, a * (0.65 if m.bot else 1.0)), 1)
	draw_set_transform_matrix(xf)
	var fs := ScoreSheet.fit(Look.hand, m.name, 22, box.end.x - tw - 26.0 - x)
	ScoreSheet.say(self, Look.hand, Vector2(x, mid + 1.0), m.name, fs, Color(Look.INK, a * (0.65 if m.bot else 1.0)))
	ScoreSheet.say(self, Look.semi, Vector2(x + 1.0, mid + 21.0), ScoreSheet.cut(Look.semi, Titles.reason(m), 18, box.end.x - x - 8.0), 18, Color(Look.INK, 0.74 * a))


## A print from an instant camera: white rim, wider at the bottom, and a bit of shadow.
func _photo(xf: Transform2D, human: String, side: float, a: float) -> void:
	var tex := face(human)
	draw_set_transform_matrix(xf)
	var rim := side * 0.055
	var r := Rect2(-side * 0.5, -side * 0.5, side, side)
	draw_rect(Rect2(r.position + Vector2(rim, rim * 1.4), r.size + Vector2(0, rim * 1.6)), Color(0, 0, 0, 0.35 * a))
	draw_rect(Rect2(r.position, r.size + Vector2(0, rim * 1.6)), Color(0.93, 0.90, 0.82, a))
	if tex:
		draw_texture_rect(tex, r.grow(-rim), false, Color(1, 1, 1, a))


## Nobody likes to hear this.
func _machine(xf: Transform2D, who: String, width: float, a: float) -> void:
	var words := "%s did better. That's a bot." % who
	var fs := ScoreSheet.fit(Look.hand, words, 22, width - 40.0)
	var w := Look.hand.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 40.0
	draw_set_transform_matrix(xf * Transform2D(0.0, Vector2.ONE * (1.0 + 0.4 * (1.0 - a)), 0.0, Vector2.ZERO))
	Look.draw_tape(self, Rect2(-w * 0.5, -19, w, 38), Color(Look.TAPE, 0.97 * a))
	ScoreSheet.say(self, Look.hand, Vector2(0, 8), words, fs, Color(Look.INK, a), 1)


static func _human_of(slot: int, who: String) -> String:
	for r in Game.run.board.rows:
		if r.slot == slot and r.name == who:
			return r.human
	return Net.players[slot].human if Net.players.has(slot) else ""


# --- Tab ----------------------------------------------------------------------------------------------------------------------------------

func _draw_sheet() -> void:
	var h := ScoreSheet.height(false, ScoreSheet.lines_of())
	var w := float(ScoreSheet.WIDE.get_width())
	var s := Settings.pct("access/hud_scale") * size.y / 1080.0
	var k := minf(s, minf(size.x * 0.965 / w, (size.y - 96.0 * s) / h))
	var e := 1.0 - pow(1.0 - _held, 3.0)
	var mid := Vector2(size.x * 0.5, size.y * 0.5 + (1.0 - e) * 420.0 * k)
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.016, 0.012, 0.42 * e))
	ScoreSheet.paint(self, Transform2D(-0.008 + (1.0 - e) * 0.05, Vector2.ONE * k, 0.0, mid), false, Game.run.board.verdict, k)
	if Game.driver.active:
		# On the paper, at the top between the heading and the address: under it the game may have something to say.
		draw_set_transform_matrix(Transform2D(-0.008 + (1.0 - e) * 0.05, Vector2.ONE * k, 0.0, mid) * Transform2D(0.0, Vector2(-w, -h) * 0.5))
		var key := Inputs.label(&"ready")
		var kw := Look.bold.get_string_size(key, HORIZONTAL_ALIGNMENT_LEFT, -1, 21).x + 18.0
		var tw := Look.semi.get_string_size("who carries what", HORIZONTAL_ALIGNMENT_LEFT, -1, 21).x
		var x := 812.0 - (kw + 9.0 + tw) * 0.5
		draw_rect(Rect2(x, 47, kw, 29), Color(Look.INK, 0.86))
		ScoreSheet.say(self, Look.bold, Vector2(x + kw * 0.5, 69), key, 21, Look.PAPER, 1)
		ScoreSheet.say(self, Look.semi, Vector2(x + kw + 9.0, 69), "who carries what", 21, Color(Look.INK, 0.75))
		draw_set_transform_matrix(Transform2D.IDENTITY)
