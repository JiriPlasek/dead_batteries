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
	var made := Element.NONE
	var less := false                  ## Part of it was shrugged off.

class Hurt:
	var from := Vector3.ZERO
	var t := 0.0
	var amount := 0.0

class Note:
	var text := ""
	var col := Color.WHITE
	var t := 0.0

const LAST_ONES := 12                  ## So few are pointed out one by one.

var pops: Array[Pop] = []
var hurts: Array[Hurt] = []
var notes: Array[Note] = []
var _mark := 0.0
var _mark_kind := 0
var _spread := 0.0
var _title := ""
var _sub := ""
var _title_t := 99.0
var _title_col := Look.PAPER
var _killer := ""
var _lesson := ""                      ## What to do about that one.
var _said := ""
var _said_t := 0.0
var _said_by := ""
var _money := 0.0
var _money_bump := 0.0
var _hp := 100.0
var _hp_ghost := 100.0
var _gained := 0.0                     ## Health that came back just now, added up for as long as it goes on.
var _gained_t := 0.0
var _streak := 0
var _streak_t := 0.0
var _streak_word := ""
var _red := 0.0
var _last_tick := 99
var _ring := 0.0
var _boss := 1.0
var _boss_ghost := 1.0
var _boss_hit := 0.0
var _held_t := 9.0                     ## Seconds since somebody got hold of my car.
var _shaken := 0                       ## How many I have thrown off by now.
var _fear := 0.0
var _left_n := 0                       ## How many were left of this wave when I last looked...
var _left_pop := 0.0                   ## ...and that there is one less.
var _flat_told := 0                    ## Times it has been explained what goes flat and why.
var _was_flat := false
var _heart: AudioStreamPlayer
var _warned := false
var s := 1.0


func _init() -> void:
	name = "Hud"
	Game.hud = self
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	add_child(Coach.new())
	add_child(PadScheme.new())
	Game.horde.struck.connect(_on_struck)
	Game.cars.hurt_by.connect(_on_hurt)
	Game.cars.healed.connect(func(slot: int, gain: float) -> void:
		if slot == Net.my_slot:
			_gained = (_gained if _gained_t > 0.0 else 0.0) + gain
			_gained_t = 1.5)
	Game.cars.went_down.connect(func(slot: int, cause: String) -> void:
		if slot == Net.my_slot:
			_killer = Content.culprit(cause)
			_lesson = Content.lesson(cause)
			# "Killed by acid · Acid" helps nobody.
			var what := Element.title(Game.cars.made)
			if what != "" and not _killer.to_lower().contains(what.to_lower()):
				_killer += " · " + what)
	Game.run.phase_changed.connect(_on_phase)
	Game.loot.collected.connect(func(kind: int, slot: int, value: int) -> void:
		if kind == Loot.Kind.COIN:
			_money_bump = 1.0)
	Sfx.said.connect(func(words: String, secs: float, who: String) -> void:
		_said = words
		_said_by = who
		_said_t = secs + 0.6)


# --- What happened ----------------------------------------------------------------------------------------------------------

func _on_struck(f: Foe, d: float, flags: int, slot: int) -> void:
	if slot != Net.my_slot or d <= 0.0:
		return
	var crit := flags & Foe.CRIT != 0
	var less := f.lets_in(flags) < 1.0
	if less:
		f.shrugged = Net.now()
		if f.boss:
			f.boss.shrugged = f.shrugged
	if flags & Foe.DOT == 0:
		_mark = 1.0
		_mark_kind = 1 if crit else 0
	if not Settings.on("game/numbers"):
		return
	# Fast guns add up on one number instead of raining digits. What is made of something else counts by itself.
	var made := Element.of(flags)
	for p in pops:
		if p.foe == f.id and p.made == made and p.t < 0.28 and not crit:
			p.value += d
			p.text = str(roundi(p.value))
			p.t = minf(p.t, 0.1)
			p.at = f.centre() + Vector3.UP * f.top() * 0.45
			return
	var p := Pop.new()
	p.foe = f.id if not crit else -1
	p.made = made
	p.less = less
	p.value = d
	p.at = f.centre() + Vector3.UP * f.top() * 0.45
	p.text = str(maxi(1, roundi(d)))
	p.col = Look.AMBER if crit else (Color(0.96, 0.94, 0.88) if made == Element.NONE else Element.colour(made).lerp(Color.WHITE, 0.25))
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
	elif flags & Foe.DOT and flags & Foe.IGNITE:
		_streak_word = "MEDIUM RARE"
	elif flags & Foe.DOT and flags & Foe.BLEED:
		_streak_word = "BLED DRY"
	else:
		_streak_word = "DOWN"


func word(at: Vector3, text: String, col: Color, size_ := 40) -> void:
	var p := Pop.new()
	p.at = at
	p.text = text
	p.col = col
	p.size = size_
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
	_red = minf(1.0, _red + clampf(amount * 0.045, 0.02, 0.2) + amount * 0.02)
	Game.cam.shake(clampf(amount * 0.014, 0.05, 0.45))


## Somebody has got hold of my car.
func held_on() -> void:
	_held_t = 0.0


## ...and is off it again.
func shook_off(n: int) -> void:
	_shaken += n
	_streak_word = "SHAKEN OFF"
	if Game.my_car():
		word(Game.my_car().global_position + Vector3.UP * 2.0, ["AND STAY OFF", "NO LIFTS", "OUT", "MIND THE GAP"].pick_random(), Look.AMBER)


## One line under the money: interest, crates, that kind of thing.
func note(text: String, col := Look.GREEN) -> void:
	var n := Note.new()
	n.text = text
	n.col = col
	notes.append(n)
	if notes.size() > 5:
		notes.pop_front()


func title(big_: String, small := "", col := Look.PAPER) -> void:
	_title = big_
	_sub = small
	_title_col = col
	_title_t = 0.0


## The name of the wave is still standing there.
func title_shown() -> bool:
	return _title_t < 2.4


func _on_phase(p: int) -> void:
	var r := Game.run
	match p:
		Run.P.INTRO:
			var a: Dictionary = Content.ACTS[r.act]
			title(str(a["name"]).to_upper(), str(a["sub"]), Look.PAPER)
			_money = 0.0
		Run.P.WAVE:
			title("WAVE %d" % (r.wave + 1), ["They used to be scenery.", "They brought friends.", "Somebody told their friends.", "After this one, somebody bigger." if Content.BOSSES_FIGHT else "This is all of them. Honest."][r.in_act()] if r.stage < Content.ACTS_BUILT else "Overtime. Nobody is paying you for this.", Look.AMBER)
		Run.P.SHOP:
			title("THEY'RE DEAD", "The shop is opening. Wipe your wheels.", Look.GREEN)
		Run.P.RISE:
			_title_t = 99.0
			_boss = 1.0
			_boss_ghost = 1.0
		Run.P.BOSS:
			if Game.boss:
				title(Game.boss.brief[0], Game.boss.brief[1], Look.RED)
		Run.P.SPOILS:
			title("%s IS DOWN" % str(Content.ACTS[r.act]["boss_name"]).to_upper() if Content.BOSSES_FIGHT else "THAT WAS ALL OF THEM", "Somebody should go through the pockets.", Look.GREEN)
		Run.P.OVER:
			if r.won:
				title(r.won_title()[0], r.won_title()[1], LevelBox.COLOURS[Difficulty.now] if Difficulty.at().counts else Look.GREEN)
			else:
				title("DEAD BATTERIES", "All of them.", Look.RED)


# --- Drawing -----------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if not visible:
		return
	_mark = maxf(0.0, _mark - dt * 5.0)
	_title_t += dt
	_said_t = maxf(0.0, _said_t - dt)
	_streak_t = maxf(0.0, _streak_t - dt)
	_gained_t = maxf(0.0, _gained_t - dt)
	_red = maxf(0.0, _red - dt * 1.6)
	_money_bump = maxf(0.0, _money_bump - dt * 5.0)
	_ring += dt
	_held_t += dt
	_left_pop = maxf(0.0, _left_pop - dt * 5.0)
	if Game.horde.count() < _left_n:
		_left_pop = 1.0
	_left_n = Game.horde.count()
	_beat(dt)
	for i in range(pops.size() - 1, -1, -1):
		pops[i].t += dt
		if pops[i].t > pops[i].life:
			pops.remove_at(i)
	for i in range(hurts.size() - 1, -1, -1):
		hurts[i].t += dt
		if hurts[i].t > 0.9:
			hurts.remove_at(i)
	for i in range(notes.size() - 1, -1, -1):
		notes[i].t += dt
		if notes[i].t > 4.5:
			notes.remove_at(i)
	if Game.boss:
		var b := Game.boss.share()
		if b < _boss - 0.0005:
			_boss_hit = 1.0
		_boss = b
		_boss_ghost = maxf(b, _boss_ghost - dt * (0.10 if _boss_hit <= 0.0 else 0.03))
		_boss_hit = maxf(0.0, _boss_hit - dt * 4.0)
	var c := Game.my_car()
	if c:
		_hp = lerpf(_hp, c.hp, 1.0 - exp(-18.0 * dt))
		_hp_ghost = maxf(_hp, _hp_ghost - dt * 40.0) if c.alive else _hp
		_spread = lerpf(_spread, 1.0 if c.control.fire else 0.0, 1.0 - exp(-14.0 * dt))
		if _was_flat and not c.going_flat:
			_flat_told += 1
		_was_flat = c.going_flat
	var purse := float(Game.run.money_of(Net.my_slot))
	_money = lerpf(_money, purse, 1.0 - exp(-9.0 * dt)) if absf(_money - purse) > 0.6 else purse
	var left := ceili(Game.run.left())
	if Game.run.phase in [Run.P.INTRO, Run.P.SHOP] and left != _last_tick and left <= 3:
		Sfx.ui("countdown_tick" if left > 0 else "countdown_go")
	_last_tick = left
	queue_redraw()


## Not much left: one hears one's own heart, and everything else a little less.
func _beat(dt: float) -> void:
	var c := Game.my_car()
	var bad := 0.0
	if c and c.alive and Game.run.fighting():
		bad = 1.0 - smoothstep(0.12, 0.34, c.hp / maxf(c.max_hp(), 1.0))
	_fear = move_toward(_fear, bad, dt * 1.5)
	if _fear > 0.0 and _heart == null:
		_heart = Sfx.loop2d("heart_car_loop" if Sfx.has("heart_car_loop") else "heartbeat_loop", self)
	if _heart:
		Sfx.level(_heart, _fear, 0.9 + 0.35 * _fear)
		if _fear <= 0.0:
			_heart.queue_free()
			_heart = null
	if bad > 0.6 and not _warned:
		_warned = true
		Sfx.dale("low_health", 1, 50.0)
	elif bad <= 0.0:
		_warned = false


func _str(f: Font, p: Vector2, words: String, size_: int, col: Color, align := 0, shadow := 0.7) -> void:
	Look.write(self, s, f, p, words, size_, col, align, shadow)


func _bar(r: Rect2, k: float, col: Color, ghost := 0.0, cuts := 0) -> void:
	Look.bar(self, s, r, k, col, ghost, cuts)


func _on_screen(p: Vector3) -> Vector2:
	var cam := Game.cam
	if absf((p - cam.global_position).dot(cam.global_basis.z)) < 0.01:
		p -= cam.global_basis.z * 0.02
	return cam.unproject_position(p)


func _draw() -> void:
	var run := Game.run
	if run == null or run.phase == Run.P.IDLE:
		return
	s = Settings.pct("access/hud_scale") * size.y / 1080.0
	modulate.a = 0.16 if Game.main.menu.visible and run.phase != Run.P.OVER else 1.0
	var W := size.x
	var H := size.y
	var c := Game.my_car()
	var m := 46.0 * s
	var main := Game.main
	if run.phase == Run.P.RISE:
		_draw_rise(W, H)
		_draw_said(W, H, 150.0)
		return
	# The shop and the prizes cover all of this, and show for themselves what Dale says.
	if main.shop.is_open() or main.spoils.is_open():
		return
	# Among the people there is nothing to say about cars, except when one has to be put down.
	if Game.room.shown:
		if Game.placing.mine():
			_draw_placing(W, H)
		elif run.phase == Run.P.OVER and not main.menu.visible:
			_draw_title(W, H)
		_draw_said(W, H, 148.0 if Game.fight.on() else 104.0)
		return
	# On the way up to them the cars are left behind.
	if run.phase == Run.P.CHANGE:
		_draw_said(W, H, 148.0)
		return
	if c:
		var low := 1.0 - clampf(c.hp / maxf(c.max_hp() * 0.35, 1.0), 0.0, 1.0)
		var v := maxf(_red * 0.75, low * (0.32 + 0.12 * sin(_ring * 6.0)) if c.alive else 0.5)
		if v > 0.01:
			draw_texture_rect(Look.vignette(), Rect2(-W * 0.02, -H * 0.02, W * 1.04, H * 1.04), false, Color(0.55, 0.02, 0.0, v))
		_draw_world(c)
		if run.phase != Run.P.OVER:
			_draw_reticle(c, W, H)
			if c.alive:
				_draw_flat(c, W)
			_draw_car(c, m, W, H)
			_draw_guns(c, m, W, H)
	_draw_team(m)
	_draw_wave(run, W)
	if c and c.alive and not c.riders.is_empty() and run.phase != Run.P.OVER:
		_draw_riders(c, W, H)
	# Money
	var bump := 1.0 + _money_bump * 0.10
	_str(Look.big, Vector2(W - m, m + 48.0 * s), "$%d" % roundi(_money), roundi(58 * bump), Look.AMBER, 2)
	var y := m + 88.0 * s
	var boxes := int(run.crates.get(Net.my_slot, 0))
	if boxes > 0:
		_str(Look.bold, Vector2(W - m, y), "%d %s to open in the shop" % [boxes, "crate" if boxes == 1 else "crates"], 24, Look.PAPER, 2)
		y += 32.0 * s
	for n in notes:
		var a := minf(1.0, (4.5 - n.t) * 2.0) * smoothstep(0.0, 0.15, n.t)
		_str(Look.bold, Vector2(W - m + (1.0 - smoothstep(0.0, 0.2, n.t)) * 60.0 * s, y), n.text, 26, Color(n.col, a), 2)
		y += 32.0 * s
	var busy := main.menu.visible
	if not busy and (c == null or c.alive or run.phase == Run.P.OVER):
		_draw_title(W, H)
	_draw_said(W, H, 172.0 if main.board_ui.has_card() else 262.0)
	if main.board_ui.other_page():
		_draw_builds(W, H)


## Somebody is hanging on to it, and what helps against that. Whoever has done it a few times only gets the warning.
func _draw_riders(c: Car, W: float, H: float) -> void:
	var n := c.riders.size()
	var beat := 1.0 + 0.07 * maxf(0.0, sin(_ring * 11.0)) + 0.5 * maxf(0.0, 1.0 - _held_t * 6.0)
	var y := H - 128.0 * s
	_str(Look.big, Vector2(W * 0.5, y), "GET THEM OFF" if n > 1 else "GET IT OFF", roundi(54.0 * beat), Look.RED if fmod(_ring, 0.36) < 0.24 else Look.PAPER, 1, 0.9)
	if _shaken < 6:
		var j := Inputs.label(&"jump")
		Coach.draw_line_of(self, Vector2(W * 0.5, y + 50.0 * s), [j, j, "+", "LS" if Inputs.using_pad else Inputs.label(&"throttle")] as Array[String], "Flip. Spinning helps too" + (". So does slamming down" if c.build.slams() else ""), s, 1.0, false, true)


## Where they all come from, for as long as it matters.
func _draw_rush() -> void:
	var r := Game.run.rush
	var t := Net.now() - r.since
	if not r.on() or t > Rush.WARN + 6.0:
		return
	var a := smoothstep(0.0, 0.2, t) * (1.0 - smoothstep(Rush.WARN + 4.5, Rush.WARN + 6.0, t))
	var at := r.at + Vector3.UP * 7.0
	var q := _on_screen(at)
	var n := _to_edge(at, q)
	if n != Vector2.ZERO:
		q = _edge_at
	else:
		n = Vector2.DOWN
	var side := n.orthogonal()
	# Three arrows, one behind the other, running towards it.
	for i in 3:
		var k := fmod(_ring * 2.2 + i / 3.0, 1.0)
		var p := q - n * (62.0 - 62.0 * k) * s
		var col := Color(Look.RED, a * sin(k * PI))
		draw_polyline(PackedVector2Array([p - n * 20.0 * s + side * 30.0 * s, p, p - n * 20.0 * s - side * 30.0 * s]), Color(0, 0, 0, col.a * 0.6), 16.0 * s)
		draw_polyline(PackedVector2Array([p - n * 20.0 * s + side * 30.0 * s, p, p - n * 20.0 * s - side * 30.0 * s]), col, 9.0 * s)


## I have my car in my hand.
func _draw_placing(W: float, _H: float) -> void:
	var p: Placing.Put = Game.placing.puts.get(Net.my_slot)
	if p == null or p.state != Placing.H.HOLD:
		return
	var left := p.until - Net.now()
	if p.fell and Game.run.phase == Run.P.WAVE:
		var clock := int(Game.run.left())
		_str(Look.bold, Vector2(W * 0.5, 54.0 * s), "WAVE %d   %s" % [Game.run.wave + 1, "%d LEFT" % Game.horde.count() if Game.run.after_the_bell() else "%d:%02d" % [clock / 60, clock % 60]], 26, Look.PAPER, 1)
	_str(Look.big, Vector2(W * 0.5, 122.0 * s), "PUT IT BACK" if p.fell else "PUT YOUR CAR DOWN", 64, Look.PAPER, 1, 0.8)
	_str(Look.semi, Vector2(W * 0.5, 164.0 * s), "%s   let go" % Inputs.label(&"fire"), 28, Look.AMBER, 1)
	if left < 6.0:
		_str(Look.big, Vector2(W * 0.5, 232.0 * s), "%d" % maxi(0, ceili(left)), 54, Look.RED, 1)


## What Dale is saying right now, for screens that cover this one.
func words_now() -> String:
	return _said if _said_t > 0.0 and Settings.on("access/subtitles") else ""


## Dale, on a strip of tape.
func _draw_said(W: float, H: float, up: float) -> void:
	if _said_t <= 0.0 or not Settings.on("access/subtitles"):
		return
	if _said_by == "landlord":
		_draw_notice(W, H - up * s)
		return
	var fs := roundi(30 * s)
	var w := Look.hand.get_string_size(_said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 60.0 * s
	w = minf(w, W * 0.72)
	var r := Rect2(W * 0.5 - w * 0.5, H - up * s, w, 52.0 * s)
	Look.draw_tape(self, r, Color(Look.TAPE, 0.94))
	draw_string(Look.hand, r.position + Vector2(30.0 * s, 36.0 * s), _said, HORIZONTAL_ALIGNMENT_CENTER, w - 60.0 * s, fs, Look.INK)


## The Landlord does not talk to people. He gives notice.
func _draw_notice(W: float, y: float) -> void:
	var fs := roundi(31 * s)
	var head := "THE LANDLORD"
	var hs := roundi(23 * s)
	var hw := Look.big.get_string_size(head, HORIZONTAL_ALIGNMENT_LEFT, -1, hs).x + 26.0 * s
	var w := Look.semi.get_string_size(_said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 44.0 * s + hw
	w = minf(w, W * 0.8)
	var r := Rect2(W * 0.5 - w * 0.5, y, w, 52.0 * s)
	draw_rect(r, Color(0.93, 0.93, 0.90, 0.95))
	draw_rect(Rect2(r.position, Vector2(hw, r.size.y)), Color(0.62, 0.06, 0.03, 0.97))
	draw_rect(r.grow(-3.0 * s), Color(Look.INK, 0.55), false, maxf(1.0, 1.5 * s))
	draw_string(Look.big, r.position + Vector2(13.0 * s, 35.0 * s), head, HORIZONTAL_ALIGNMENT_LEFT, -1, hs, Color(0.96, 0.95, 0.9))
	draw_string(Look.semi, r.position + Vector2(hw + 20.0 * s, 37.0 * s), _said, HORIZONTAL_ALIGNMENT_LEFT, w - hw - 30.0 * s, fs, Look.INK)


## Somebody large gets up: black bars, a name, and a way out for people who have seen it.
func _draw_rise(W: float, H: float) -> void:
	var run := Game.run
	var t := Net.now() - run.starts
	var bar := H * 0.115 * smoothstep(0.0, 0.5, t) * (1.0 - smoothstep(0.0, 0.4, 0.4 - run.left()))
	draw_rect(Rect2(0, 0, W, bar), Color.BLACK)
	draw_rect(Rect2(0, H - bar, W, bar), Color.BLACK)
	var a: Dictionary = Content.ACTS[run.act]
	var at := Game.boss.name_at() if Game.boss else 0.0
	if t > at:
		var k := t - at
		var slam := 1.0 + 1.6 * pow(maxf(0.0, 1.0 - k * 6.0), 2.0)
		var out := smoothstep(0.0, 0.5, run.left())
		_str(Look.big, Vector2(W * 0.5, H * 0.74), str(a["boss_name"]).to_upper(), roundi(190.0 * slam), Color(Look.PAPER, minf(1.0, k * 8.0) * out), 1, 0.9)
		_str(Look.hand, Vector2(W * 0.5, H * 0.74 + 58.0 * s), str(a["boss_sub"]), 36, Color(Look.AMBER, smoothstep(0.5, 0.9, k) * out), 1, 0.9)
	var said := run.ready_slots.has(Net.my_slot)
	var words := "Waiting for the others  %d / %d" % [run.ready_slots.size(), Net.humans()] if said else "%s   skip" % Inputs.label(&"ready")
	_str(Look.semi, Vector2(W - 46.0 * s, H - 34.0 * s), words, 24, Look.DIM, 2, 0.0)


func _draw_boss(W: float) -> void:
	var b := Game.boss
	if b == null or not b.awake:
		return
	var w := 820.0 * s
	var x := W * 0.5 - w * 0.5 + sin(_boss_hit * 30.0) * 3.0 * _boss_hit * s
	var y := 74.0 * s
	_str(Look.big, Vector2(x, y - 14.0 * s), b.title.to_upper(), 36, Look.PAPER if b.too_long() <= 0.0 else Look.PAPER.lerp(Look.RED, 0.65 + 0.35 * sin(Net.now() * 7.0)))
	if b.resists != Element.NONE:
		var at := x + Look.big.get_string_size(b.title.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(36 * s)).x + 30.0 * s
		var since := Net.now() - b.shrugged
		Look.draw_resist(self, b.resists, Vector2(at, y - 28.0 * s), 30.0 * s, 1.0, clampf(1.0 - since * 3.0, 0.0, 1.0))
		_str(Look.bold, Vector2(at + 24.0 * s, y - 18.0 * s), "%s -%d%%" % [Element.title(b.resists), roundi(Element.LESS * 100.0)], 22, Look.PAPER)
	_str(Look.big, Vector2(x + w, y - 14.0 * s), "%d%%" % ceili(_boss * 100.0), 30, Look.PAPER, 2)
	_bar(Rect2(x, y, w, 24.0 * s), _boss, Look.RED.lerp(Color.WHITE, _boss_hit * 0.35), _boss_ghost, 3)
	# One tile per plate: what is still in the way.
	var plates := b.plates()
	if plates.is_empty():
		return
	var n := plates.size()
	var step := w / n
	for i in n:
		var k := plates[i]
		var r := Rect2(x + i * step + 2.0 * s, y + 32.0 * s, step - 4.0 * s, 7.0 * s)
		draw_rect(r.grow(1.5 * s), Color(0.03, 0.028, 0.025, 0.8))
		if k > 0.0:
			draw_rect(Rect2(r.position, Vector2(r.size.x * k, r.size.y)), Color("8f9a55"))


func _draw_world(me: Car) -> void:
	var cam := Game.cam
	var eye := cam.global_position
	# Who stands right beside the camera is a kilometre away on the screen, and out there no shape can be cut into triangles.
	var near := Rect2(Vector2.ZERO, size).grow(200.0 * s)
	for p in pops:
		if cam.is_position_behind(p.at):
			continue
		var k := p.t / p.life
		var q := _on_screen(p.at) + p.drift * s * (1.0 - pow(1.0 - k, 2.0))
		if not near.has_point(q):
			continue
		var grow := 1.0 + 0.5 * maxf(0.0, 1.0 - p.t * 9.0)
		var far := clampf(1.25 - eye.distance_to(p.at) / 130.0, 0.55, 1.0)
		var fade := 1.0 - smoothstep(0.55, 1.0, k)
		_str(Look.big, q, p.text, roundi(p.size * grow * far), Color(p.col.darkened(0.25) if p.less else p.col, fade), 1, 0.85)
		if p.less:
			Look.draw_resist(self, p.made, q - Vector2(Look.big.get_string_size(p.text, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(p.size * grow * far * s)).x * 0.5 + 13.0 * s, p.size * 0.36 * far * s), 17.0 * far * s, fade)
	var badges := 0
	for f in Game.horde.list:
		if f.under or not f.elite and f.def.resists == Element.NONE or cam.is_position_behind(f.show):
			continue
		var since := Net.now() - f.shrugged
		# Elites wear theirs for as long as one sees their health. On the others it shows when it matters: while one aims at them, and when
		# they have just shrugged something off.
		var badge := f.def.resists != Element.NONE and (f.elite or badges < 3 and (f == cam.aim_foe or since < 1.1))
		if not f.elite and not badge:
			continue
		var top := f.show + Vector3.UP * (f.top() + 0.7)
		var d := eye.distance_to(top)
		if d > 120.0:
			continue
		var q := _on_screen(top)
		# The clock is up there, and the tall ones are taller than that.
		if q.y < 170.0 * s and absf(q.x - size.x * 0.5) < 330.0 * s and f.show.distance_to(eye) < 60.0:
			q.y = 170.0 * s
		if not near.has_point(q):
			continue
		var at := q
		if f.elite:
			var w := clampf(1700.0 / d, 46.0, 130.0) * s
			_bar(Rect2(q.x - w * 0.5, q.y, w, 7.0 * s), f.hp / maxf(f.max_hp, 1.0), Look.RED)
			if f.def.elite:
				_str(Look.bold, Vector2(q.x, q.y - 9.0 * s), f.def.name.to_upper(), 20, Look.PAPER, 1)
			at += Vector2(w * 0.5 + 16.0 * s, 3.0 * s)
		if badge:
			badges += 1
			_draw_shrug(f, at, 24.0 if f.elite else 27.0, clampf(1.0 - since * 3.0, 0.0, 1.0))
	if me and me.alive and me.hp < me.max_hp() * 0.6:
		_draw_medkits(me)
	_draw_rush()
	if me:
		_draw_last_ones(me)
	for slot: int in Game.cars.all:
		var o := Game.cars.all[slot]
		if o == me:
			continue
		var at := o.get_global_transform_interpolated().origin + Vector3.UP * 2.0
		var pl: Net.Player = Net.players.get(slot)
		if pl == null:
			continue
		var col := Net.colour(slot)
		var q := _on_screen(at)
		var n := _to_edge(at, q)
		if n != Vector2.ZERO:
			q = _edge_at
			var t := n.orthogonal()
			var big_ := (17.0 if o.alive else 26.0) * s
			draw_colored_polygon(PackedVector2Array([q + n * big_, q - n * big_ * 0.6 + t * big_ * 0.7, q - n * big_ * 0.6 - t * big_ * 0.7]), col if o.alive else (Look.RED if fmod(_ring, 0.5) < 0.3 else Look.PAPER))
			_str(Look.bold, q - n * 34.0 * s + Vector2(0, 7.0 * s), Units.far(o.global_position.distance_to(me.global_position)), 18, Look.PAPER, 1)
			continue
		_str(Look.bold, q, pl.name, 21, col, 1)
		Look.draw_medal(self, pl.medal, q - Vector2(Look.bold.get_string_size(pl.name, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(21 * s)).x * 0.5 + 12.0 * s, 7.0 * s), 21.0 * s)
		if not o.alive:
			_str(Look.big, q - Vector2(0, 26.0 * s), "DEAD BATTERY", 26, Look.RED if fmod(_ring, 0.6) < 0.4 else Look.PAPER, 1)
			if me.alive and not Cars.in_circle(me, o):
				_str(Look.bold, q + Vector2(0, 82.0 * s), "%s   drive into the circle" % Units.far(maxf(o.global_position.distance_to(me.global_position) - Cars.REVIVE_REACH, 1.0)), 22, Look.PAPER, 1)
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
		_str(Look.bold, q + Vector2(0, 44.0 * s), Units.far((pg[0] as Vector3).distance_to(me.global_position)), 20, col, 1)


## What it takes less of. The first few times it says so in words as well.
func _draw_shrug(f: Foe, at: Vector2, size_: float, hit: float) -> void:
	var e := f.def.resists
	Look.draw_resist(self, e, at, size_ * (1.0 + 0.18 * hit) * s, 1.0, hit)
	if f == Game.cam.aim_foe or hit > 0.0:
		var told: float = _told.get(e, 0.0)
		if told < 6.0:
			_told[e] = told + get_process_delta_time()
			_str(Look.bold, at + Vector2(size_ * 0.9, size_ * 0.32) * s, "%d%% LESS FROM %s" % [roundi(Element.LESS * 100.0), Element.title(e).to_upper()], 19, Color(Look.PAPER, clampf((6.0 - told) * 2.0, 0.0, 1.0)))


var _told: Dictionary[int, float] = {} ## Seconds that each of the four has been explained for.
var _edge_at := Vector2.ZERO


## Something off the screen: which way it is, and in _edge_at where on the rim to say so. Zero when it can be seen.
func _to_edge(at: Vector3, q: Vector2) -> Vector2:
	var behind := Game.cam.is_position_behind(at)
	var edge := Rect2(Vector2(70, 110) * s, size - Vector2(140, 330) * s)
	if not behind and edge.has_point(q):
		return Vector2.ZERO
	var dir := (q - size * 0.5) * (-1.0 if behind else 1.0)
	if dir.length() < 1.0:
		dir = Vector2.DOWN
	_edge_at = edge.get_center() + dir * minf(edge.size.x * 0.5 / maxf(absf(dir.x), 0.01), edge.size.y * 0.5 / maxf(absf(dir.y), 0.01))
	_edge_at = Game.main.board_ui.beside(_edge_at, edge, s)
	return dir.normalized()


## The two nearest medkits, for somebody who needs one: a small white tile with a cross, and how far.
func _draw_medkits(me: Car) -> void:
	var best: Array[Loot.Drop] = [null, null]
	var bd := PackedFloat32Array([170.0, 170.0])
	for d: Loot.Drop in Game.loot.drops.values():
		if d.kind != Loot.Kind.HEAL or d.claimed > 0.0:
			continue
		var far := d.pos.distance_to(me.global_position)
		if far < bd[0]:
			best[1] = best[0]
			bd[1] = bd[0]
			best[0] = d
			bd[0] = far
		elif far < bd[1]:
			best[1] = d
			bd[1] = far
	var need := 1.0 - smoothstep(0.35, 0.6, me.hp / maxf(me.max_hp(), 1.0))
	for i in 2:
		if best[i] == null or bd[i] < 9.0:
			continue
		var at := best[i].pos + Vector3.UP * 2.2
		var q := _on_screen(at)
		var n := _to_edge(at, q)
		if n != Vector2.ZERO:
			q = _edge_at
		var a := lerpf(0.55, 1.0, need) * (1.0 if i == 0 else 0.6)
		var r := (15.0 if i == 0 else 12.0) * s * (1.0 + 0.10 * need * sin(_ring * 7.0))
		if n != Vector2.ZERO:
			var t := n.orthogonal()
			draw_colored_polygon(PackedVector2Array([q + n * r * 2.0, q + n * r * 1.15 + t * r * 0.8, q + n * r * 1.15 - t * r * 0.8]), Color(1, 1, 1, a))
		draw_rect(Rect2(q - Vector2.ONE * (r + 3.0 * s), Vector2.ONE * (r + 3.0 * s) * 2.0), Color(0.03, 0.028, 0.025, 0.75 * a))
		draw_rect(Rect2(q - Vector2.ONE * r, Vector2.ONE * r * 2.0), Color(0.96, 0.94, 0.9, a))
		draw_rect(Rect2(q - Vector2(r * 0.72, r * 0.24), Vector2(r * 1.44, r * 0.48)), Color(0.82, 0.08, 0.05, a))
		draw_rect(Rect2(q - Vector2(r * 0.24, r * 0.72), Vector2(r * 0.48, r * 1.44)), Color(0.82, 0.08, 0.05, a))
		_str(Look.bold, q + Vector2(0, r + 23.0 * s), Units.far(bd[i]), 19, Color(Look.PAPER, a), 1)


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
		if _killer != "":
			_str(Look.bold, o + Vector2(0, (-172.0 if _lesson == "" else -214.0) * s), "Killed by %s" % _killer, 30, Look.AMBER, 1)
			_str(Look.bold, o + Vector2(0, -181.0 * s), _lesson, 28, Look.PAPER, 1)
		if Net.players.size() == 1:
			_str(Look.semi, o + Vector2(0, -46.0 * s), ["That was the spare." if Difficulty.spares() > 0 else "There are no spares.", "Fitting the last spare.", "Fitting a spare. There is one more."][clampi(Game.run.spares, 0, 2)], 30, Look.PAPER, 1)
		elif Game.cars.alive_cars().is_empty():
			_str(Look.semi, o + Vector2(0, -46.0 * s), "Nobody is left. Dale is looking for the spares." if Game.run.spares > 0 else "Nobody is left.", 30, Look.PAPER, 1)
		else:
			_str(Look.semi, o + Vector2(0, -46.0 * s), "Help is here. They have to stay inside your circle." if c.helped > 0 else "Somebody has to drive into your circle and stay there for %d seconds.%s" % [roundi(c.jump_secs()), " Every dent makes it longer." if c.dents > 1 and Difficulty.at().tired > 0.0 else ""], 30, Look.GREEN if c.helped > 0 else Look.PAPER, 1)
			draw_arc(o, 34.0 * s, -PI * 0.5, -PI * 0.5 + TAU * c.revive, 40, Look.GREEN, 9.0 * s)
		return
	# Bringing somebody back: how far it is, where the driver is looking anyway.
	for slot: int in Game.cars.all:
		var f := Game.cars.all[slot]
		if f == c or f.alive or f.down_t <= 0.0 or not Cars.in_circle(c, f) or not Net.players.has(slot):
			continue
		_str(Look.big, o + Vector2(0, -176.0 * s), "JUMP-STARTING %s" % Net.players[slot].name.to_upper(), 36, Look.GREEN, 1)
		_bar(Rect2(o.x - 170.0 * s, o.y - 160.0 * s, 340.0 * s, 14.0 * s), f.revive, Look.GREEN)
		_str(Look.semi, o + Vector2(0, -118.0 * s), "stay inside the circle", 23, Look.PAPER, 1)
		break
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
	var full := maxf(c.full_hp(), 1.0)
	var hc := Look.RED if _hp < c.max_hp() * 0.35 else Look.PAPER
	var bar := Rect2(x, y - 84.0 * s, w, 24.0 * s)
	_bar(bar, _hp / full, hc, _hp_ghost / full, int(full / 25.0))
	var left := str(ceili(maxf(_hp, 0.0))) if c.alive else "0"
	_str(Look.big, Vector2(x, y - 96.0 * s), left, 52, hc)
	var of := "/ %d" % roundi(c.max_hp())
	var after := x + Look.big.get_string_size(left, 0, -1, roundi(52 * s)).x + 10.0 * s
	_str(Look.semi, Vector2(after, y - 98.0 * s), of, 26, Look.DIM)
	after += Look.semi.get_string_size(of, 0, -1, roundi(26 * s)).x + 12.0 * s
	var steady := Habits.rate(c) if _hp < c.max_hp() - 0.01 else 0.0
	if _gained_t > 0.0 and roundi(_gained) > 0:
		_str(Look.bold, Vector2(after, y - 98.0 * s), "+%d" % roundi(_gained), 28, Color(Habits.COL, minf(1.0, _gained_t * 2.0)))
	elif steady > 0.0:
		_str(Look.bold, Vector2(after, y - 98.0 * s), "+%.1f/s" % steady, 24, Color(Habits.COL, 0.85))
	if c.dented() > 0.0:
		var good := w * c.max_hp() / full
		Look.hatch(self, s, Rect2(bar.position + Vector2(good, 0), Vector2(w - good, bar.size.y)), Color(Look.RED, 0.8))
		_str(Look.bold, Vector2(x + w, y - 98.0 * s), "%d %s" % [c.dents, "DENT" if c.dents == 1 else "DENTS"], 22, Look.RED, 2)
	# The battery is a battery.
	var r := Rect2(x, y - 44.0 * s, w - 14.0 * s, 36.0 * s)
	draw_rect(r.grow(4.0 * s), Color(0.03, 0.028, 0.025, 0.85))
	draw_rect(Rect2(r.end.x + 4.0 * s, r.position.y + 9.0 * s, 10.0 * s, 18.0 * s), Color(0.5, 0.48, 0.44))
	var k := c.battery / maxf(c.build.battery, 1.0)
	var bc := Look.GREEN
	if c.battery_free > 0.0:
		bc = Color(0.6, 0.9, 1.0)
	elif k < 0.2 or c.going_flat:
		bc = Look.RED if fmod(_ring, 0.4) < 0.25 else Color(0.5, 0.12, 0.05)
	var n := 12
	for i in n:
		var a := clampf(k * n - i, 0.0, 1.0)
		var seg := Rect2(r.position.x + r.size.x * i / n + 1.5 * s, r.position.y, r.size.x / n - 3.0 * s, r.size.y)
		draw_rect(seg, Color(1, 1, 1, 0.06))
		if a > 0.0:
			draw_rect(Rect2(seg.position, Vector2(seg.size.x * a, seg.size.y)), Color(bc, 0.95 if not c.boosting else randf_range(0.7, 1.0)))
	if c.sliding and absf(c.sideways) > 5.0 and not c.going_flat:
		_str(Look.bold, Vector2(r.end.x + 24.0 * s, r.position.y + 28.0 * s), "CHARGING", 22, Look.GREEN)
	# What there is for when it goes wrong.
	var n_ := Game.run.spares
	_str(Look.bold, Vector2(x + w + 20.0 * s, y - 64.0 * s), "NO SPARES" if n_ <= 0 else ("1 SPARE" if n_ == 1 else "%d SPARES" % n_), 22, Look.PAPER if n_ > 0 else Look.RED, 0, 0.9)


func _draw_guns(c: Car, m: float, W: float, H: float) -> void:
	var x := W - m
	var y := H - m
	_str(Look.big, Vector2(x, y), str(Units.pace(c.speed_total())), 76, Look.PAPER, 2)
	_str(Look.semi, Vector2(x, y - 78.0 * s), "SCALE " + Units.pace_name(), 20, Look.DIM, 2)
	# Special
	var o := Vector2(x - 232.0 * s, y - 42.0 * s)
	var sp := c.arsenal.special()
	if sp:
		var ready := c.arsenal.can_special()
		draw_circle(o, 43.0 * s, Color(0.03, 0.028, 0.025, 0.85))
		var part := 1.0 if ready else 1.0 - clampf(c.arsenal.special_cool / c.arsenal.special_wait(), 0.0, 1.0)
		draw_arc(o, 36.0 * s, -PI * 0.5, -PI * 0.5 + TAU * part, 48, Look.AMBER if ready else Look.DIM, 8.0 * s)
		_str(Look.big, o + Vector2(0, 12.0 * s), Inputs.label(&"special") if ready else str(ceili(c.arsenal.special_cool)), 30, Look.PAPER if ready else Look.DIM, 1)
		_str(Look.bold, o + Vector2(-56.0 * s, -4.0 * s), sp.name.to_upper(), 24, Look.AMBER if ready else Look.DIM, 2)
		var also: Array[String] = []
		if c.arsenal.special_max() > 1:
			also.append("x%d" % c.arsenal.special_stock)
		if c.build.car == "last_ride":
			also.append("FREE" if c.arsenal.gift else "FREE IN %d" % (Habits.TOLL - c.arsenal.toll))
		if not also.is_empty():
			_str(Look.semi, o + Vector2(-56.0 * s, 22.0 * s), "   ".join(also), 22, Look.AMBER if c.arsenal.gift else Look.PAPER, 2)
	y -= 122.0 * s
	for i in c.build.guns.size():
		var g := c.build.guns[i]
		var col: Color = Content.RARITY_COLOURS[g.def().rarity]
		var name_ := g.def().name.to_upper()
		var mk: String = ["", "", " II", " III", " IV", " V"][g.mk]
		var e := g.def().element
		if e != Element.NONE:
			var wide := (Look.big if i == 0 else Look.bold).get_string_size(name_ + mk, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi((34 if i == 0 else 23) * s)).x
			Look.draw_element(self, e, Vector2(x - wide - (17.0 if i == 0 else 13.0) * s, y - (13.0 if i == 0 else 8.0) * s), (25.0 if i == 0 else 18.0) * s, Element.colour(e))
		if i == 0:
			_str(Look.big, Vector2(x, y), name_ + mk, 34, col, 2)
			y -= 40.0 * s
		else:
			_str(Look.bold, Vector2(x, y), name_ + mk, 23, Color(col, 0.9), 2)
			y -= 27.0 * s


func _draw_team(m: float) -> void:
	if Net.players.size() < 2:
		return
	if Game.run.board.contest():
		Game.main.board_ui.corner(m, s)
		return
	var y := m + 6.0 * s
	for slot: int in Net.players:
		var c := Game.cars.get_car(slot)
		var pl := Net.players[slot]
		if c == null:
			if Game.placing.holding(slot):
				draw_rect(Rect2(m, y, 7.0 * s, 41.0 * s), Net.colour(slot))
				_str(Look.bold, Vector2(m + 18.0 * s, y + 18.0 * s), pl.name, 23, Look.DIM)
				_str(Look.semi, Vector2(m + 20.0 * s, y + 38.0 * s), "off the table" if Game.placing.puts[slot].fell else "sitting down", 18, Look.DIM)
				y += 57.0 * s
			continue
		draw_rect(Rect2(m, y, 7.0 * s, 41.0 * s), Net.colour(slot))
		_str(Look.bold, Vector2(m + 18.0 * s, y + 18.0 * s), pl.name + ("  (you)" if slot == Net.my_slot else ""), 23, Look.PAPER if c.alive else Look.RED)
		if c.alive:
			_bar(Rect2(m + 20.0 * s, y + 31.0 * s, 170.0 * s, 8.0 * s), c.hp / maxf(c.full_hp(), 1.0), Look.RED if c.hp < c.max_hp() * 0.35 else Look.PAPER)
		else:
			_bar(Rect2(m + 20.0 * s, y + 31.0 * s, 170.0 * s, 8.0 * s), c.revive, Look.GREEN)
		y += 57.0 * s


func _draw_wave(run: Run, W: float) -> void:
	var x := W * 0.5
	var left := run.left()
	match run.phase:
		Run.P.PLACE:
			var n := Game.placing.waiting()
			if n > 0:
				_str(Look.bold, Vector2(x, 52.0 * s), "%d more to come" % n, 28, Look.PAPER, 1)
				_str(Look.big, Vector2(x, 104.0 * s), "%d" % ceili(left), 50, Look.PAPER, 1)
		Run.P.WAVE:
			_str(Look.bold, Vector2(x, 52.0 * s), "WAVE %d" % (run.wave + 1), 28, Look.PAPER, 1)
			if run.after_the_bell():
				_draw_left(run, x)
				return
			_str(Look.big, Vector2(x, 104.0 * s), "%d:%02d" % [int(left) / 60, int(left) % 60], 50, Look.RED if left < 10.0 else Look.PAPER, 1)
			var k := 1.0 - left / maxf(run.ends - run.starts, 1.0)
			_bar(Rect2(x - 150.0 * s, 118.0 * s, 300.0 * s, 6.0 * s), k, Look.AMBER)
		Run.P.SHOP:
			var clock := left < 1000.0
			_str(Look.bold, Vector2(x, 52.0 * s), "SHOP", 28, Look.GREEN, 1)
			if clock:
				_str(Look.big, Vector2(x, 104.0 * s), "%d" % ceili(left), 50, Look.RED if left < 6.0 else Look.GREEN, 1)
			var y := (136.0 if clock else 88.0) * s
			var said := run.ready_slots.has(Net.my_slot)
			if Net.now() > run.starts + Run.SHOP_OPENS:
				_str(Look.semi, Vector2(x, y), "%s   back to the counter" % Inputs.label(&"team"), 26, Look.AMBER, 1)
				y += 32.0 * s
				_str(Look.semi, Vector2(x, y), "Ready %d of %d" % [run.ready_slots.size(), Net.humans()] if said else "%s   get on with it" % Inputs.label(&"ready"), 24, Look.PAPER, 1)
		Run.P.BOSS:
			_draw_boss(W)


## The time is up, and so many of them are still standing. The longer that takes, the worse they get.
func _draw_left(run: Run, x: float) -> void:
	_str(Look.big, Vector2(x, 104.0 * s), "%d LEFT" % Game.horde.count(), roundi(50.0 * (1.0 + 0.22 * _left_pop)), Look.RED.lerp(Look.PAPER, _left_pop), 1)
	var worse := Director.rage(run.over_by()) - 1.0
	if worse > 0.04:
		_str(Look.bold, Vector2(x, 138.0 * s), "They hit %d%% harder. Get it over with." % roundi(worse * 100.0), 23, Look.PAPER, 1)


## ...and when it is only a few, where they are. Nobody has to go looking.
func _draw_last_ones(me: Car) -> void:
	if not Game.run.after_the_bell() or Game.horde.count() > LAST_ONES:
		return
	for f in Game.horde.list:
		if not f.alive:
			continue
		var at := f.show + Vector3.UP * (f.top() + 0.9)
		var q := _on_screen(at)
		var n := _to_edge(at, q)
		var b := 15.0 * s
		if n == Vector2.ZERO:
			n = Vector2.DOWN
			b = 10.0 * s
		else:
			q = _edge_at
			_str(Look.bold, q - n * 32.0 * s + Vector2(0, 7.0 * s), Units.far(f.show.distance_to(me.global_position)), 18, Look.PAPER, 1)
		var t := n.orthogonal()
		draw_colored_polygon(PackedVector2Array([q + n * (b + 4.0 * s), q - n * b * 0.7 + t * (b + 2.0 * s), q - n * b * 0.7 - t * (b + 2.0 * s)]), Color(0, 0, 0, 0.6))
		draw_colored_polygon(PackedVector2Array([q + n * b, q - n * b * 0.55 + t * b * 0.8, q - n * b * 0.55 - t * b * 0.8]), Look.RED)


## Nobody has been hurt by this car for a while. What that costs, a moment before it begins to.
func _draw_flat(c: Car, W: float) -> void:
	var left := Game.run.nerve.left(c.slot)
	if left > Nerve.WARN:
		return
	var p := Vector2(W * 0.5, 326.0 * s)               # Under the titles and over everything one has to look at.
	if left > 0.0:
		_str(Look.big, p, "GOING FLAT IN %d" % ceili(left), 40, Look.AMBER, 1, 0.9)
	else:
		_str(Look.big, p, "GOING FLAT", 56, Look.RED if fmod(_ring, 0.36) < 0.24 else Look.PAPER, 1, 0.9)
	var what := "Hurt somebody. Nothing else keeps the battery going." if _flat_told < 3 else "Hurt somebody."
	_str(Look.semi, p + Vector2(0, 36.0 * s), "No signal down here. Get out." if Game.run.nerve.no_signal(c.slot) else what, 25, Look.PAPER, 1, 0.9)


## Tab, and then the key for ready: who carries what.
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
			Look.draw_mark(self, g.def().rarity, p + Vector2(8, -8) * s, 15.0 * s, Content.RARITY_COLOURS[g.def().rarity])
			var words := "%s%s" % [g.def().name, ["", "", " II", " III", " IV", " V"][g.mk]]
			_str(Look.bold, p + Vector2(24, 0) * s, words, 23, Content.RARITY_COLOURS[g.def().rarity])
			if g.def().element != Element.NONE:
				var wide := Look.bold.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(23 * s)).x
				Look.draw_element(self, g.def().element, p + Vector2(38.0 * s + wide, -8.0 * s), 18.0 * s, Element.colour(g.def().element))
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
			Look.draw_mark(self, it.rarity, p + Vector2(8, -7) * s, 13.0 * s, Content.RARITY_COLOURS[it.rarity])
			_str(Look.semi, p + Vector2(24, 0) * s, "%s%s" % [it.name, "  x%d" % count if count > 1 else ""], 21, Content.RARITY_COLOURS[it.rarity])
			p.y += 24.0 * s


func _draw_title(W: float, H: float) -> void:
	# While there is driving to do it is up out of the way and soon gone. At the end it may take its time.
	var over := Game.run.phase == Run.P.OVER
	if _title_t > 2.4 and not over:
		return
	var k := smoothstep(0.0, 0.14, _title_t) * (1.0 if over else 1.0 - smoothstep(1.9, 2.4, _title_t))
	var y := H * (0.30 if over else 0.215)
	var size_ := roundi((128.0 if over else 84.0) * (1.0 + 0.5 * maxf(0.0, 1.0 - _title_t * 6.0)))
	_str(Look.big, Vector2(W * 0.5, y), _title, size_, Color(_title_col, k), 1, 0.8)
	if _sub != "" and not over:
		# It is the sentence that helps, and behind it may be anything.
		var wide := Look.semi.get_string_size(_sub, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(27.0 * s)).x + 28.0 * s
		draw_rect(Rect2(W * 0.5 - wide * 0.5, y + 11.0 * s, wide, 37.0 * s), Color(0.03, 0.028, 0.025, 0.72 * k))
	_str(Look.semi, Vector2(W * 0.5, y + (50.0 if over else 38.0) * s), _sub, 34 if over else 27, Color(Look.PAPER, k), 1, 0.8)
