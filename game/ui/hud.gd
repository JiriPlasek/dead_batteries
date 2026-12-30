class_name Hud
extends Control
## Everything on the glass while driving. Drawn by hand in one go: no nodes to lay out, nothing to update.

class Pop:
	var at := Vector3.ZERO
	var text := ""
	var col := Color.WHITE
	var size := 26
	var t := 0.0
	var life := 0.75
	var drift := Vector2.ZERO
	var value := 0.0
	var foe := -1

class Hurt:
	var from := Vector3.ZERO
	var t := 0.0
	var amount := 0.0

class Card:
	var kind := ""
	var id := ""
	var t := 0.0

var pops: Array[Pop] = []
var hurts: Array[Hurt] = []
var cards: Array[Card] = []
var _mark := 0.0
var _mark_kind := 0
var _spread := 0.0
var _title := ""
var _sub := ""
var _title_t := 99.0
var _title_col := Look.PAPER
var _said := ""
var _said_t := 0.0
var _money := 0.0
var _money_bump := 0.0
var _hp := 100.0
var _hp_ghost := 100.0
var _streak := 0
var _streak_t := 0.0
var _streak_word := ""
var _red := 0.0
var _tips := 0.0
var _last_tick := 99
var _ring := 0.0
var _vig: Texture2D
var _plain := false                 ## High contrast: solid black behind every word.
var s := 1.0


func _init() -> void:
	name = "Hud"
	Game.hud = self
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.08, 0.5)
	var gr := Gradient.new()
	gr.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0), Color(1, 1, 1, 1)])
	gr.offsets = PackedFloat32Array([0.0, 0.62, 1.0])
	g.gradient = gr
	g.width = 256
	g.height = 256
	_vig = g


func _ready() -> void:
	Game.horde.struck.connect(_on_struck)
	Game.cars.hurt_by.connect(_on_hurt)
	Game.run.phase_changed.connect(_on_phase)
	Game.loot.collected.connect(func(kind: int, slot: int, value: int) -> void:
		if kind == Loot.Kind.COIN:
			_money_bump = 1.0)
	Sfx.said.connect(func(words: String, secs: float) -> void:
		_said = words
		_said_t = secs + 0.6)


# --- What happened ----------------------------------------------------------------------------------------------------------

func _on_struck(f: Foe, d: float, flags: int, slot: int) -> void:
	if slot != Net.my_slot or d <= 0.0:
		return
	var crit := flags & Foe.CRIT != 0
	if flags & Foe.DOT == 0:
		_mark = 1.0
		_mark_kind = 1 if crit else 0
	if not Settings.on("game/numbers"):
		return
	# Fast guns add up on one number instead of raining digits.
	for p in pops:
		if p.foe == f.id and p.t < 0.28 and not crit:
			p.value += d
			p.text = str(roundi(p.value))
			p.t = minf(p.t, 0.1)
			p.at = f.centre() + Vector3.UP * f.top() * 0.45
			return
	var p := Pop.new()
	p.foe = f.id if not crit else -1
	p.value = d
	p.at = f.centre() + Vector3.UP * f.top() * 0.45
	p.text = str(maxi(1, roundi(d)))
	p.col = Look.AMBER if crit else (Color(1.0, 0.55, 0.2) if flags & Foe.DOT else Color(0.96, 0.94, 0.88))
	p.size = clampi(roundi((22.0 + sqrt(d) * 1.5) * (1.25 if crit else 1.0)), 20, 58)
	p.drift = Vector2(randf_range(-26, 26), randf_range(-70, -46))
	pops.append(p)
	if pops.size() > 70:
		pops.pop_front()


func killed(f: Foe, flags: int, streak: int) -> void:
	_mark = 1.0
	_mark_kind = 2
	_streak = streak
	_streak_t = 2.2
	if flags & Foe.RAM:
		_streak_word = "ROADKILL"
	elif flags & Foe.BLAST:
		_streak_word = "IN PIECES"
	elif flags & Foe.DOT:
		_streak_word = "MEDIUM RARE"
	else:
		_streak_word = "DOWN"


func word(at: Vector3, text: String, col: Color) -> void:
	var p := Pop.new()
	p.at = at
	p.text = text
	p.col = col
	p.size = 40
	p.life = 1.1
	p.drift = Vector2(0, -60)
	pops.append(p)


func _on_hurt(slot: int, amount: float, from: Vector3) -> void:
	if slot != Net.my_slot:
		return
	var h := Hurt.new()
	h.from = from
	h.amount = amount
	hurts.append(h)
	_red = minf(1.0, _red + 0.18 + amount * 0.02)
	Game.cam.shake(clampf(amount * 0.014, 0.05, 0.45))


func title(big_: String, small := "", col := Look.PAPER) -> void:
	_title = big_
	_sub = small
	_title_col = col
	_title_t = 0.0


func gift(slot: int, kind: String, id: String) -> void:
	if slot != Net.my_slot:
		return
	var c := Card.new()
	c.kind = kind
	c.id = id
	cards.append(c)
	var r: int = Content.guns[id].rarity if kind == "gun" else Content.items[id].rarity
	Sfx.ui(["reveal_common", "reveal_uncommon", "reveal_rare", "reveal_epic", "reveal_legendary", "reveal_legendary"][r])
	Sfx.ui("upgrade_bolt")


func _on_phase(p: int) -> void:
	var r := Game.run
	match p:
		Run.P.INTRO:
			var a: Dictionary = Content.ACTS[r.act]
			title(str(a["name"]).to_upper(), str(a["sub"]), Look.PAPER)
			_tips = 16.0
			_money = 0.0
		Run.P.WAVE:
			title("WAVE %d" % (r.wave + 1), ["They used to be scenery.", "They brought friends.", "Somebody told their friends.", "This is the big one."][r.wave] if r.wave < 4 else "Overtime. Nobody is paying you for this.", Look.AMBER)
		Run.P.BREAK:
			title("THEY'RE DEAD", "Dale is throwing something onto the table for you.", Look.GREEN)
		Run.P.OVER:
			title("DEAD BATTERIES", "All of them.", Look.RED)


# --- Drawing -----------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if not visible:
		return
	_mark = maxf(0.0, _mark - dt * 5.0)
	_title_t += dt
	_said_t = maxf(0.0, _said_t - dt)
	_streak_t = maxf(0.0, _streak_t - dt)
	_red = maxf(0.0, _red - dt * 1.6)
	_tips = maxf(0.0, _tips - dt)
	_money_bump = maxf(0.0, _money_bump - dt * 5.0)
	_ring += dt
	for i in range(pops.size() - 1, -1, -1):
		pops[i].t += dt
		if pops[i].t > pops[i].life:
			pops.remove_at(i)
	for i in range(hurts.size() - 1, -1, -1):
		hurts[i].t += dt
		if hurts[i].t > 0.9:
			hurts.remove_at(i)
	if not cards.is_empty():
		cards[0].t += dt
		if cards[0].t > 6.5:
			cards.pop_front()
	var c := Game.my_car()
	if c:
		_hp = lerpf(_hp, c.hp, 1.0 - exp(-18.0 * dt))
		_hp_ghost = maxf(_hp, _hp_ghost - dt * 40.0) if c.alive else _hp
		_spread = lerpf(_spread, 1.0 if c.control.fire else 0.0, 1.0 - exp(-14.0 * dt))
	_money = lerpf(_money, float(Game.run.money_of(Net.my_slot)), 1.0 - exp(-9.0 * dt))
	var left := ceili(Game.run.left())
	if Game.run.phase in [Run.P.INTRO, Run.P.BREAK] and left != _last_tick and left <= 3:
		Sfx.ui("countdown_tick" if left > 0 else "countdown_go")
	_last_tick = left
	queue_redraw()


func _str(f: Font, p: Vector2, words: String, size_: int, col: Color, align := 0, shadow := 0.7) -> void:
	size_ = maxi(6, roundi(size_ * s))
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x
	p.x -= w * 0.5 if align == 1 else (w if align == 2 else 0.0)
	if _plain:
		draw_rect(Rect2(p.x - 6.0 * s, p.y - size_ * 0.92, w + 12.0 * s, size_ * 1.16), Color(0, 0, 0, 0.8 * col.a))
	elif shadow > 0.0:
		draw_string(f, p + Vector2(1.5, 3.0) * s, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, Color(0, 0, 0, shadow * 0.6 * col.a))
		draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, maxi(3, roundi(size_ * 0.14)), Color(0.03, 0.026, 0.02, shadow * col.a))
	draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, col)


func _bar(r: Rect2, k: float, col: Color, ghost := 0.0, cuts := 0) -> void:
	draw_rect(r.grow(3.0 * s), Color(0.03, 0.028, 0.025, 0.82))
	if ghost > k:
		draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(ghost, 0, 1), r.size.y)), Color(1, 1, 1, 0.55))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(k, 0, 1), r.size.y)), col)
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(k, 0, 1), r.size.y * 0.3)), Color(1, 1, 1, 0.16))
	for i in range(1, cuts):
		draw_rect(Rect2(r.position + Vector2(r.size.x * i / cuts - 1.0 * s, 0), Vector2(2.0 * s, r.size.y)), Color(0.03, 0.028, 0.025, 0.7))


func _on_screen(p: Vector3) -> Vector2:
	return Game.cam.unproject_position(p)


func _draw() -> void:
	var run := Game.run
	if run == null or run.phase == Run.P.IDLE:
		return
	s = Settings.pct("access/hud_scale") * size.y / 1080.0
	_plain = Settings.on("access/hud_contrast")
	var W := size.x
	var H := size.y
	var c := Game.my_car()
	var m := 46.0 * s
	if c:
		var low := 1.0 - clampf(c.hp / maxf(c.max_hp() * 0.35, 1.0), 0.0, 1.0)
		var v := maxf(_red * 0.75, low * (0.32 + 0.12 * sin(_ring * 6.0)) if c.alive else 0.5)
		if v > 0.01:
			draw_texture_rect(_vig, Rect2(-W * 0.02, -H * 0.02, W * 1.04, H * 1.04), false, Color(0.55, 0.02, 0.0, v))
		_draw_world(c)
		if run.phase != Run.P.OVER:
			_draw_reticle(c, W, H)
			_draw_car(c, m, W, H)
			_draw_guns(c, m, W, H)
	_draw_team(m)
	_draw_wave(run, W)
	# Money
	var bump := 1.0 + _money_bump * 0.10
	_str(Look.big, Vector2(W - m, m + 48.0 * s), "$%d" % roundi(_money), roundi(58 * bump), Look.AMBER, 2)
	var busy := Game.main.menu.visible
	if not busy and (c == null or c.alive or run.phase == Run.P.OVER):
		_draw_title(W, H)
	if not busy:
		_draw_cards(m, W, H)
	if _said_t > 0.0 and Settings.on("access/subtitles"):
		var fs := roundi(30 * s)
		var w := Look.hand.get_string_size(_said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 60.0 * s
		w = minf(w, W * 0.72)
		var r := Rect2(W * 0.5 - w * 0.5, H - 262.0 * s, w, 52.0 * s)
		Look.draw_tape(self, r, Color(Look.TAPE, 0.94))
		draw_string(Look.hand, r.position + Vector2(30.0 * s, 36.0 * s), _said, HORIZONTAL_ALIGNMENT_CENTER, w - 60.0 * s, fs, Look.INK)
	if _tips > 0.0 and c and not busy and not Input.is_action_pressed(&"team"):
		_draw_tips(m, H)
	if Input.is_action_pressed(&"team") and Game.driver.active:
		_draw_builds(W, H)


func _draw_world(me: Car) -> void:
	var cam := Game.cam
	var eye := cam.global_position
	for p in pops:
		if cam.is_position_behind(p.at):
			continue
		var k := p.t / p.life
		var q := _on_screen(p.at) + p.drift * s * (1.0 - pow(1.0 - k, 2.0))
		var grow := 1.0 + 0.5 * maxf(0.0, 1.0 - p.t * 9.0)
		var far := clampf(1.25 - eye.distance_to(p.at) / 130.0, 0.55, 1.0)
		_str(Look.big, q, p.text, roundi(p.size * grow * far), Color(p.col, 1.0 - smoothstep(0.55, 1.0, k)), 1, 0.85)
	for f in Game.horde.list:
		if f.elite and not cam.is_position_behind(f.show):
			var top := f.show + Vector3.UP * (f.top() + 0.7)
			var d := eye.distance_to(top)
			if d < 120.0:
				var q := _on_screen(top)
				var w := clampf(1700.0 / d, 46.0, 130.0) * s
				_bar(Rect2(q.x - w * 0.5, q.y, w, 7.0 * s), f.hp / maxf(f.max_hp, 1.0), Look.RED)
				if f.def.elite:
					_str(Look.bold, Vector2(q.x, q.y - 9.0 * s), f.def.name.to_upper(), 20, Look.PAPER, 1)
	for slot: int in Game.cars.all:
		var o := Game.cars.all[slot]
		if o == me:
			continue
		var at := o.get_global_transform_interpolated().origin + Vector3.UP * 2.7
		var pl: Net.Player = Net.players.get(slot)
		if pl == null:
			continue
		var col := Net.colour(slot)
		var q := _on_screen(at)
		var behind := cam.is_position_behind(at)
		var edge := Rect2(Vector2(70, 110) * s, size - Vector2(140, 330) * s)
		if behind or not edge.has_point(q):
			var dir := (q - size * 0.5) * (-1.0 if behind else 1.0)
			if dir.length() < 1.0:
				dir = Vector2.DOWN
			var k := minf(edge.size.x * 0.5 / maxf(absf(dir.x), 0.01), edge.size.y * 0.5 / maxf(absf(dir.y), 0.01))
			q = edge.get_center() + dir * k
			var n := dir.normalized()
			var t := n.orthogonal()
			var big_ := (17.0 if o.alive else 26.0) * s
			draw_colored_polygon(PackedVector2Array([q + n * big_, q - n * big_ * 0.6 + t * big_ * 0.7, q - n * big_ * 0.6 - t * big_ * 0.7]), col if o.alive else (Look.RED if fmod(_ring, 0.5) < 0.3 else Look.PAPER))
			_str(Look.bold, q - n * 34.0 * s + Vector2(0, 7.0 * s), "%dm" % roundi(o.global_position.distance_to(me.global_position)), 18, Look.PAPER, 1)
			continue
		_str(Look.bold, q, pl.name, 21, col, 1)
		if not o.alive:
			_str(Look.big, q - Vector2(0, 26.0 * s), "DEAD BATTERY", 26, Look.RED if fmod(_ring, 0.6) < 0.4 else Look.PAPER, 1)
			draw_arc(q + Vector2(0, 36.0 * s), 20.0 * s, 0, TAU, 32, Color(0, 0, 0, 0.6), 9.0 * s)
			draw_arc(q + Vector2(0, 36.0 * s), 20.0 * s, -PI * 0.5, -PI * 0.5 + TAU * o.revive, 32, Look.GREEN, 6.0 * s)


	for slot: int in Game.cars.pings:
		var pg := Game.cars.pings[slot]
		var left := float(pg[1]) - Net.now()
		if left <= 0.0 or cam.is_position_behind(pg[0]):
			continue
		var q := _on_screen((pg[0] as Vector3) + Vector3.UP * 1.5)
		var r := (15.0 + 5.0 * sin(_ring * 8.0)) * s
		var col := Color(Net.colour(slot), minf(1.0, left))
		draw_polyline(PackedVector2Array([q + Vector2(0, -r), q + Vector2(r, 0), q + Vector2(0, r), q + Vector2(-r, 0), q + Vector2(0, -r)]), Color(0, 0, 0, col.a * 0.7), 9.0 * s)
		draw_polyline(PackedVector2Array([q + Vector2(0, -r), q + Vector2(r, 0), q + Vector2(0, r), q + Vector2(-r, 0), q + Vector2(0, -r)]), col, 4.5 * s)
		_str(Look.bold, q + Vector2(0, 44.0 * s), "%dm" % roundi((pg[0] as Vector3).distance_to(me.global_position)), 20, col, 1)


func _draw_reticle(c: Car, W: float, H: float) -> void:
	var o := Vector2(W, H) * 0.5
	for h in hurts:
		var to := h.from - Game.cam.global_position
		var b := Game.cam.global_basis
		var a := atan2(to.dot(b.x), to.dot(-b.z))
		var k := 1.0 - h.t / 0.9
		draw_arc(o, 150.0 * s, a - PI * 0.5 - 0.24, a - PI * 0.5 + 0.24, 14, Color(0.95, 0.12, 0.05, k * 0.9), (8.0 + minf(h.amount * 0.4, 10.0)) * s)
	if not c.alive:
		_str(Look.big, o + Vector2(0, -90.0 * s), "DEAD BATTERY", 84, Look.RED, 1)
		var solo := Game.cars.all.size() == 1
		if solo:
			_str(Look.semi, o + Vector2(0, -46.0 * s), "Fitting the spare. There is only one." if Game.run.spares > 0 else "That was the spare.", 30, Look.PAPER, 1)
		else:
			_str(Look.semi, o + Vector2(0, -46.0 * s), "Somebody has to park next to you for three seconds.", 30, Look.PAPER, 1)
			draw_arc(o, 34.0 * s, -PI * 0.5, -PI * 0.5 + TAU * c.revive, 40, Look.GREEN, 9.0 * s)
		return
	var on := Game.cam.aim_foe != null
	var col := Color(1.0, 0.35, 0.22) if on else Color(1, 1, 1, 0.92)
	var gap := (7.0 + 7.0 * _spread) * s
	for d: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		draw_line(o + d * gap, o + d * (gap + 9.0 * s), Color(0, 0, 0, 0.5), 5.0 * s)
		draw_line(o + d * gap, o + d * (gap + 9.0 * s), col, 2.5 * s)
	draw_circle(o, 2.2 * s, col)
	if _mark > 0.0:
		var mc: Color = [Color.WHITE, Look.AMBER, Look.RED][_mark_kind]
		var r := (13.0 + 9.0 * (1.0 - _mark) + (5.0 if _mark_kind == 2 else 0.0)) * s
		for d: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			draw_line(o + d * r, o + d * (r + 9.0 * s), Color(mc, _mark), 3.5 * s)
	if _streak_t > 0.0 and _streak >= 3:
		var k := minf(1.0, _streak_t)
		var pop := 1.0 + 0.35 * maxf(0.0, _streak_t - 2.05) / 0.15
		_str(Look.big, o + Vector2(92, -30) * s, "x%d" % _streak, roundi(minf(46.0 + _streak, 84.0) * pop), Color(Look.AMBER, k))
		_str(Look.bold, o + Vector2(94, 0) * s, _streak_word, 26, Color(Look.PAPER, k))


func _draw_car(c: Car, m: float, W: float, H: float) -> void:
	# Health
	var x := m
	var y := H - m
	var w := 360.0 * s
	var hp := _hp / maxf(c.max_hp(), 1.0)
	var hc := Look.RED if hp < 0.35 else Look.PAPER
	_bar(Rect2(x, y - 84.0 * s, w, 24.0 * s), hp, hc, _hp_ghost / maxf(c.max_hp(), 1.0), int(c.max_hp() / 25.0))
	_str(Look.big, Vector2(x, y - 96.0 * s), str(ceili(maxf(_hp, 0.0))), 52, hc)
	_str(Look.semi, Vector2(x + Look.big.get_string_size(str(ceili(_hp)), 0, -1, roundi(52 * s)).x + 10.0 * s, y - 98.0 * s), "/ %d" % roundi(c.max_hp()), 26, Look.DIM)
	# The battery is a battery.
	var r := Rect2(x, y - 44.0 * s, w - 14.0 * s, 36.0 * s)
	draw_rect(r.grow(4.0 * s), Color(0.03, 0.028, 0.025, 0.85))
	draw_rect(Rect2(r.end.x + 4.0 * s, r.position.y + 9.0 * s, 10.0 * s, 18.0 * s), Color(0.5, 0.48, 0.44))
	var k := c.battery / maxf(c.build.battery, 1.0)
	var bc := Look.GREEN
	if c.battery_free > 0.0:
		bc = Color(0.6, 0.9, 1.0)
	elif k < 0.2:
		bc = Look.RED if fmod(_ring, 0.4) < 0.25 else Color(0.5, 0.12, 0.05)
	var n := 12
	for i in n:
		var a := clampf(k * n - i, 0.0, 1.0)
		var seg := Rect2(r.position.x + r.size.x * i / n + 1.5 * s, r.position.y, r.size.x / n - 3.0 * s, r.size.y)
		draw_rect(seg, Color(1, 1, 1, 0.06))
		if a > 0.0:
			draw_rect(Rect2(seg.position, Vector2(seg.size.x * a, seg.size.y)), Color(bc, 0.95 if not c.boosting else randf_range(0.7, 1.0)))
	if c.sliding and absf(c.sideways) > 5.0:
		_str(Look.bold, Vector2(r.end.x + 24.0 * s, r.position.y + 28.0 * s), "CHARGING", 22, Look.GREEN)


func _draw_guns(c: Car, m: float, W: float, H: float) -> void:
	var x := W - m
	var y := H - m
	_str(Look.big, Vector2(x, y), str(roundi(c.speed_total() * 2.237 * 1.0)), 76, Look.PAPER, 2)
	_str(Look.semi, Vector2(x, y - 78.0 * s), "SCALE MPH", 20, Look.DIM, 2)
	# Special
	var o := Vector2(x - 232.0 * s, y - 42.0 * s)
	var sp := c.arsenal.special()
	if sp:
		var ready := c.arsenal.special_stock > 0
		draw_circle(o, 43.0 * s, Color(0.03, 0.028, 0.025, 0.85))
		var part := 1.0 if ready else 1.0 - clampf(c.arsenal.special_cool / c.arsenal.special_wait(), 0.0, 1.0)
		draw_arc(o, 36.0 * s, -PI * 0.5, -PI * 0.5 + TAU * part, 48, Look.AMBER if ready else Look.DIM, 8.0 * s)
		_str(Look.big, o + Vector2(0, 12.0 * s), Inputs.label(&"special") if ready else str(ceili(c.arsenal.special_cool)), 30, Look.PAPER if ready else Look.DIM, 1)
		_str(Look.bold, o + Vector2(-56.0 * s, -4.0 * s), sp.name.to_upper(), 24, Look.AMBER if ready else Look.DIM, 2)
		if c.arsenal.special_max() > 1:
			_str(Look.semi, o + Vector2(-56.0 * s, 22.0 * s), "x%d" % c.arsenal.special_stock, 22, Look.PAPER, 2)
	y -= 122.0 * s
	for i in c.build.guns.size():
		var g := c.build.guns[i]
		var col: Color = Content.RARITY_COLOURS[g.def().rarity]
		var name_ := g.def().name.to_upper()
		var mk: String = ["", "", " II", " III", " IV", " V"][g.mk]
		if i == 0:
			_str(Look.big, Vector2(x, y), name_ + mk, 34, col, 2)
			y -= 40.0 * s
		else:
			_str(Look.bold, Vector2(x, y), name_ + mk, 23, Color(col, 0.9), 2)
			y -= 27.0 * s


func _draw_team(m: float) -> void:
	if Game.cars.all.size() < 2:
		return
	var y := m + 6.0 * s
	for slot: int in Game.cars.all:
		var c := Game.cars.all[slot]
		var pl: Net.Player = Net.players.get(slot)
		if pl == null:
			continue
		draw_rect(Rect2(m, y, 7.0 * s, 41.0 * s), Net.colour(slot))
		_str(Look.bold, Vector2(m + 18.0 * s, y + 18.0 * s), pl.name + ("  (you)" if slot == Net.my_slot else ""), 23, Look.PAPER if c.alive else Look.RED)
		if c.alive:
			_bar(Rect2(m + 20.0 * s, y + 31.0 * s, 170.0 * s, 8.0 * s), c.hp / maxf(c.max_hp(), 1.0), Look.RED if c.hp < c.max_hp() * 0.35 else Look.PAPER)
		else:
			_bar(Rect2(m + 20.0 * s, y + 31.0 * s, 170.0 * s, 8.0 * s), c.revive, Look.GREEN)
		y += 57.0 * s


func _draw_wave(run: Run, W: float) -> void:
	var x := W * 0.5
	var left := run.left()
	match run.phase:
		Run.P.WAVE:
			_str(Look.bold, Vector2(x, 52.0 * s), "WAVE %d" % (run.wave + 1), 28, Look.PAPER, 1)
			_str(Look.big, Vector2(x, 104.0 * s), "%d:%02d" % [int(left) / 60, int(left) % 60], 50, Look.RED if left < 10.0 else Look.PAPER, 1)
			var k := 1.0 - left / maxf(run.ends - run.starts, 1.0)
			_bar(Rect2(x - 150.0 * s, 118.0 * s, 300.0 * s, 6.0 * s), k, Look.AMBER)
		Run.P.BREAK:
			_str(Look.bold, Vector2(x, 52.0 * s), "BREAK", 28, Look.GREEN, 1)
			_str(Look.big, Vector2(x, 104.0 * s), "%d" % ceili(left), 50, Look.GREEN, 1)
			var said := run.ready_slots.has(Net.my_slot)
			_str(Look.semi, Vector2(x, 136.0 * s), "Ready %d of %d" % [run.ready_slots.size(), Net.humans()] if said else "%s   get on with it" % Inputs.label(&"ready"), 24, Look.PAPER, 1)


## Tab: who carries what.
func _draw_builds(W: float, H: float) -> void:
	var n := Game.cars.all.size()
	var cols := mini(n, 4)
	var w := 430.0 * s
	var h := (780.0 if n <= 4 else 390.0) * s
	var x0 := W * 0.5 - cols * w * 0.5
	var y0 := H * 0.5 - h * 0.5 * ceilf(n / 4.0)
	var i := 0
	for slot: int in Game.cars.all:
		var c := Game.cars.all[slot]
		var pl: Net.Player = Net.players.get(slot)
		if pl == null:
			continue
		var p := Vector2(x0 + (i % 4) * w, y0 + (i / 4) * h)
		i += 1
		draw_rect(Rect2(p + Vector2(5, 5) * s, Vector2(w - 10.0 * s, h - 10.0 * s)), Look.PANEL)
		draw_rect(Rect2(p + Vector2(5, 5) * s, Vector2(w - 10.0 * s, 6.0 * s)), Net.colour(slot))
		p += Vector2(24, 48) * s
		_str(Look.big, p, pl.name.to_upper(), 30, Look.PAPER)
		_str(Look.semi, p + Vector2(0, 28) * s, "%s   $%d   %d kills" % [c.def.name, Game.run.money_of(slot), Game.run.score(slot).kills], 22, Look.DIM)
		p.y += 62.0 * s
		for g in c.build.guns:
			_str(Look.bold, p, "%s  %s%s" % [Content.RARITY_MARKS[g.def().rarity], g.def().name, ["", "", " II", " III", " IV", " V"][g.mk]], 23, Content.RARITY_COLOURS[g.def().rarity])
			p.y += 27.0 * s
		p.y += 8.0 * s
		var left := int((h - (p.y - y0 - ((i - 1) / 4) * h)) / (24.0 * s)) - 1
		for id: String in c.build.items:
			if left <= 0:
				_str(Look.semi, p, "...", 21, Look.DIM)
				break
			left -= 1
			var it := Content.items[id]
			var count: int = c.build.items[id]
			_str(Look.semi, p, "%s  %s%s" % [Content.RARITY_MARKS[it.rarity], it.name, "  x%d" % count if count > 1 else ""], 21, Content.RARITY_COLOURS[it.rarity])
			p.y += 24.0 * s


func _draw_title(W: float, H: float) -> void:
	if _title_t > 3.4 and Game.run.phase != Run.P.OVER:
		return
	var k := smoothstep(0.0, 0.18, _title_t) * (1.0 - smoothstep(2.8, 3.4, _title_t) if Game.run.phase != Run.P.OVER else 1.0)
	var size_ := roundi(128.0 * (1.0 + 0.5 * maxf(0.0, 1.0 - _title_t * 6.0)))
	_str(Look.big, Vector2(W * 0.5, H * 0.30), _title, size_, Color(_title_col, k), 1, 0.8)
	_str(Look.semi, Vector2(W * 0.5, H * 0.30 + 50.0 * s), _sub, 34, Color(Look.PAPER, k), 1, 0.8)


func _draw_cards(m: float, W: float, H: float) -> void:
	if cards.is_empty():
		return
	var c := cards[0]
	var name_ := ""
	var line := ""
	var joke := ""
	var r := 0
	var mk := 0
	if c.kind == "gun":
		var g := Content.guns[c.id]
		name_ = g.name
		r = g.rarity
		joke = g.blurb
		var me := Game.my_car()
		if me:
			for i in me.build.guns.size():
				if me.build.guns[i].id == c.id:
					mk = me.build.guns[i].mk
					line = ["", "New gun. ", "Mark II: more damage.", "Mark III: " + g.mk3, "Mark IV: more damage.", "Mark V: " + g.mk5][mk]
					if mk == 1:
						line += "On the roof, you aim it." if i == 0 else "It aims by itself."
	else:
		var it := Content.items[c.id]
		name_ = it.name
		r = it.rarity
		line = it.text
		joke = it.joke
	var slide := smoothstep(0.0, 0.25, c.t) * (1.0 - smoothstep(6.1, 6.5, c.t))
	var w := 470.0 * s
	var h := 190.0 * s
	var p := Vector2(W - (w + m) * slide, H * 0.36)
	var col: Color = Content.RARITY_COLOURS[r]
	draw_rect(Rect2(p - Vector2(5, 5) * s, Vector2(w, h) + Vector2(10, 10) * s), Color(0, 0, 0, 0.45))
	draw_rect(Rect2(p, Vector2(w, h)), Look.PAPER)
	draw_rect(Rect2(p, Vector2(w, 42.0 * s)), col.darkened(0.12))
	draw_string(Look.bold, p + Vector2(18, 30) * s, "%s  %s" % [Content.RARITY_MARKS[r], Content.RARITY_NAMES[r].to_upper()], HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(25 * s), Look.INK)
	draw_string(Look.big, p + Vector2(18, 86) * s, name_.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, w - 36.0 * s, roundi(38 * s), Look.INK)
	draw_multiline_string(Look.semi, p + Vector2(18, 114) * s, line, HORIZONTAL_ALIGNMENT_LEFT, w - 36.0 * s, roundi(23 * s), 2, Color(0.12, 0.11, 0.1))
	draw_string(Look.hand, p + Vector2(18, 176) * s, joke, HORIZONTAL_ALIGNMENT_LEFT, w - 36.0 * s, roundi(18 * s), Color(0.42, 0.12, 0.06))


func _draw_tips(m: float, H: float) -> void:
	var a := minf(1.0, _tips)
	var rows: Array[Array] = [
		[Inputs.label(&"jump"), "Jump. Again in the air. With a direction it is a flip, and flips hurt."],
		[Inputs.label(&"boost"), "Nitro. Also works in the air."],
		[Inputs.label(&"slide"), "Powerslide. Charges the battery. Rolls you in the air."],
		[Inputs.label(&"use"), "In the air: slam down."],
		[Inputs.label(&"fire") + " / " + Inputs.label(&"special"), "Gun / special"],
	]
	var y := H * 0.40
	draw_rect(Rect2(0, y - 46.0 * s, 900.0 * s, (rows.size() * 38.0 + 34.0) * s), Color(0.03, 0.026, 0.02, 0.62 * a))
	draw_rect(Rect2(0, y - 46.0 * s, 8.0 * s, (rows.size() * 38.0 + 34.0) * s), Color(Look.AMBER, a))
	for r in rows:
		_str(Look.big, Vector2(m, y), str(r[0]).to_upper(), 27, Color(Look.AMBER, a))
		_str(Look.semi, Vector2(m + 150.0 * s, y), r[1], 25, Color(Look.PAPER, a))
		y += 38.0 * s
