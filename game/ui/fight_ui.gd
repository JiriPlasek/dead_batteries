class_name FightUi
extends Control
## What a brawl needs on the glass: how much is left of me, how much is left of them, which bone is next, and a few words
## when one of them goes.

class Word:
	var text := ""
	var sub := ""
	var col := Look.PAPER
	var size := 96
	var y := 0.27                          ## Part of the height.
	var t := 0.0
	var life := 1.3

## What hands can do, in the order somebody new should try it.
const KEYS: Array[Array] = [[&"punch", "Punch. Keep tapping"], [&"power", "Hold: the big one"], [&"kick", "Shin"], [&"headbutt", "Headbutt, goes through arms"], [&"block", "Arms up"], [&"dodge", "Dodge"]]

var s := 1.0
var _words: Array[Word] = []
var _life: Dictionary[int, Vector2] = {}   ## What the bars show: now, and the ghost behind it.
var _flash: Dictionary[String, float] = {} ## Bones that have just taken something.
var _worn: Dictionary[String, float] = {}
var _keys := 0.0                           ## How much of the row of keys is still there.
var _hint := ""
var _hint_a := 0.0
var _red := 0.0
var _t := 0.0
var _beat := 99
var _heart: AudioStreamPlayer


func _init() -> void:
	name = "FightUi"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	visible = false


func _ready() -> void:
	Game.fight.changed.connect(_on_changed)
	Game.fight.told.connect(_on_told)


func _on_changed() -> void:
	var f := Game.fight
	visible = f.on()
	match f.phase:
		Fight.F.CALL:
			_words.clear()
			_life.clear()
			_worn.clear()
			_flash.clear()
			_red = 0.0
			_beat = 99
			_keys = 1.0
		Fight.F.GO:
			if clock_just_started():
				_say("GO ON, THEN", "", Look.GREEN, 0.9, 0.36, 130)


func clock_just_started() -> bool:
	return Game.fight.clock() < 0.5


func _say(text: String, sub := "", col := Look.PAPER, life := 1.3, y := 0.27, size_ := 96) -> void:
	# One thing at a time in one place.
	for i in range(_words.size() - 1, -1, -1):
		if absf(_words[i].y - y) < 0.08:
			_words.remove_at(i)
	var w := Word.new()
	w.text = text
	w.sub = sub
	w.col = col
	w.life = life
	w.y = y
	w.size = size_
	_words.append(w)


func _whose(slot: int) -> String:
	return "Your" if slot == Net.my_slot else Game.fight.title_of(slot) + "'s"


func _on_told(what: String, slot: int, by: int) -> void:
	var f := Game.fight
	var me := Net.my_slot
	var mine := slot == me
	var by_me := by == me
	if what.begins_with("bet:"):
		var much := int(what.trim_prefix("bet:"))
		var on_me := f.all.has(me)
		if much > 0:
			_say("+$%d" % much, (["Never in doubt", "You backed the right idiot", "Confidence. It worked once"] if on_me else ["You always believed in them", "Dale pays out in small coins", "Friendship is one thing"]).pick_random(), Look.GREEN, 4.0, 0.80, 72)
			Sfx.ui("cash_big")
		else:
			_say("-$%d" % -much, (["You backed the wrong person. It was you", "Pride: not refundable", "Dale says thanks"] if on_me else ["They looked bigger on the way in", "That was the petrol money", "It is only money. It was yours"]).pick_random(), Look.RED, 4.0, 0.80, 72)
			Sfx.ui("bet_lost")
		return
	if what.begins_with("snap:"):
		var part: String = Moves.NAMES.get(what.trim_prefix("snap:"), "SOMETHING")
		if mine or by_me or f.eye.looks_on(f, f.all[slot].group):
			_words.clear()
			_say(["CRACK", "SNAP", "CRUNCH"].pick_random(), "%s %s" % [_whose(slot), part.to_lower()], Look.RED if mine else Look.GREEN, Moves.BREAK_SECS + 0.5, 0.80, 118)
		return
	match what:
		"hit":
			if mine:
				_red = minf(1.0, _red + 0.4)
		"parried":
			if mine:
				_say("PARRIED", "Now hit them", Look.GREEN, 0.9)
			elif by_me:
				_say("PARRIED", "They saw that coming", Look.RED, 0.9)
		"counter":
			if by_me:
				_say("COUNTER", "Wide open. Everything you have", Look.GREEN, 0.9)
			elif mine:
				_say("COUNTER", "That swing went nowhere", Look.RED, 0.9)
		"opened":
			if by_me:
				_say("ARMS DOWN", "The big one, now", Look.GREEN, 0.9)
			elif mine:
				_say("ARMS DOWN", "Too much for them", Look.RED, 0.9)
		"down":
			if by_me and not mine:
				_say("DOWN", "Not out, though", Look.AMBER, 1.0)
		"out":
			if mine:
				_say("LIGHTS OUT", "%s sends their regards" % f.title_of(by) if by >= 0 else "By a bottle. Tell people it was a bus", Look.RED, 2.6)
			elif f.all.has(me) and f.all[me].alive() and f.all[me].group == f.all[slot].group or f.eye.looks_on(f, f.all[slot].group):
				_say("OUT COLD", f.title_of(slot), Look.GREEN if by_me else Look.PAPER, 1.8)
		"won":
			var q := f.quarrel_of(slot)
			var prize := _prize_name(q)
			if mine:
				_say("YOURS", prize, Look.GREEN, 4.0, 0.68, 150)
			elif q and q.slots.has(me) or not f.all.has(me):
				_say("%s TAKES IT" % f.title_of(slot).to_upper(), prize, Look.AMBER, 4.0, 0.64, 110)


func _prize_name(q: Fight.Quarrel) -> String:
	var p := _prize(q)
	if p == null:
		return ""
	return Content.guns[p.id].name if p.kind == "gun" else Content.items[p.id].name


func _prize(q: Fight.Quarrel) -> Spoils.Prize:
	var list := Game.run.spoils.prizes
	return list[q.prize] if q and q.prize >= 0 and q.prize < list.size() else null


# --- Time ------------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if not visible:
		return
	var f := Game.fight
	_t += dt
	_red = maxf(0.0, _red - dt * 1.8)
	for i in range(_words.size() - 1, -1, -1):
		_words[i].t += dt
		if _words[i].t > _words[i].life:
			_words.remove_at(i)
	for k: String in _flash.keys():
		_flash[k] -= dt * 3.0
		if _flash[k] <= 0.0:
			_flash.erase(k)
	for x: Fighter in f.all.values():
		var v: Vector2 = _life.get(x.slot, Vector2(x.hp, x.hp))
		v.x = lerpf(v.x, x.hp, 1.0 - exp(-dt * 20.0))
		v.y = maxf(v.x, v.y - dt * (12.0 if x.state == Fighter.S.HURT else 40.0))
		_life[x.slot] = v
		for b: String in x.wear:
			var key := "%d%s" % [x.slot, b]
			if _worn.has(key) and x.wear[b] < _worn[key] - 0.01:
				_flash[key] = 1.0
			_worn[key] = x.wear[b]
	if f.phase == Fight.F.COUNT:
		var n := ceili(-f.clock())
		if n != _beat and n in [1, 2, 3]:
			_beat = n
			Sfx.ui("countdown_tick")
	if f.phase == Fight.F.GO and f.clock() > (7.0 if int((Profile.data["stats"] as Dictionary).get("fights", 0)) < 4 else 2.5):
		_keys = maxf(0.0, _keys - dt * 1.5)
	_hints(dt)
	var me := f.me()
	var low := me.hp / 100.0 if me and me.alive() and f.phase == Fight.F.GO else 1.0
	if low < 0.35:
		if _heart == null:
			_heart = Sfx.loop2d("heartbeat_loop", self)
		if _heart:
			Sfx.level(_heart, 1.0 - low / 0.35 * 0.6)
	elif _heart:
		_heart.queue_free()
		_heart = null
	queue_redraw()


## One line, only while it is true: what would be a good idea right now.
func _hints(dt: float) -> void:
	var f := Game.fight
	var me := f.me()
	var want := ""
	if me and me.alive() and f.phase == Fight.F.GO and _keys < 0.05 and Settings.on("game/hints") and not me.crawling():
		var foe := me.target
		if me.breath < 14.0:
			want = "Out of breath. Step back"
		elif foe and foe.state == Fighter.S.HURT and foe.hurt_clip == "stagger" and foe.secs - foe.t > 0.35:
			want = "%s   hold it: the big one, now" % Inputs.label(&"power")
		elif foe and foe.open() and me.state in [Fighter.S.READY, Fighter.S.BLOCK]:
			want = "%s   now, they are open" % Inputs.label(&"punch")
		elif foe and foe.state == Fighter.S.BLOCK and foe.t > 0.35:
			want = "%s   goes through arms" % Inputs.label(&"headbutt")
	if want != "":
		_hint = want
	_hint_a = move_toward(_hint_a, 1.0 if want != "" else 0.0, dt * 7.0)


# --- Drawing ----------------------------------------------------------------------------------------------------------------------------

func _str(f: Font, p: Vector2, words: String, size_: int, col: Color, align := 0, shadow := 0.7) -> void:
	Look.write(self, s, f, p, words, size_, col, align, shadow)


func _draw() -> void:
	var f := Game.fight
	if f == null or not f.on() or Game.main.menu.visible:
		return
	s = Settings.pct("access/hud_scale") * size.y / 1080.0
	var W := size.x
	var H := size.y
	if f.phase == Fight.F.CALL:
		_draw_call(W, H)
		return
	var me := null if f.eye.watching(f) else f.me()
	var rival := me.target if me else null
	if me:
		var low := 1.0 - clampf(me.hp / 35.0, 0.0, 1.0) if me.alive() else 0.0
		var v := maxf(_red * 0.8, low * (0.30 + 0.16 * absf(sin(_t * 3.74))))
		if v > 0.01:
			draw_texture_rect(Look.vignette(), Rect2(-W * 0.02, -H * 0.02, W * 1.04, H * 1.04), false, Color(0.50, 0.01, 0.0, v))
		_draw_side(me, false, W)
		if rival == null:
			for o: Fighter in f.all.values():
				if o != me and o.group == me.group:
					rival = o
		if rival:
			_draw_side(rival, true, W)
	else:
		# Looking on: the two one is looking at.
		var two := f.pair()
		for i in two.size():
			_draw_side(two[i], i == 1, W)
	_draw_heads(me, rival)
	_draw_middle(W, me)
	if not f.eye.inside():
		_draw_bottom(W, H, me)
	for w in _words:
		var a := smoothstep(0.0, 0.08, w.t) * (1.0 - smoothstep(w.life - 0.3, w.life, w.t))
		var grow := 1.0 + 0.55 * pow(maxf(0.0, 1.0 - w.t * 7.0), 2.0)
		_str(Look.big, Vector2(W * 0.5, H * w.y), w.text, roundi(w.size * grow), Color(w.col, a), 1, 0.85)
		if w.sub != "":
			_str(Look.hand, Vector2(W * 0.5, H * w.y + 50.0 * s), w.sub, 34, Color(Look.PAPER, a * smoothstep(0.05, 0.25, w.t)), 1, 0.85)
	if f.phase == Fight.F.COUNT:
		var left := -f.clock()
		var n := ceili(left)
		if n in [1, 2, 3]:
			var k := left - floorf(left)
			_str(Look.big, Vector2(W * 0.5, H * 0.42), str(n), roundi(190.0 * (0.85 + 0.5 * pow(k, 3.0))), Color(Look.PAPER, smoothstep(0.0, 0.25, k)), 1, 0.85)


## Two close-ups on the way to the floor, and what those two have to say.
func _draw_call(W: float, H: float) -> void:
	var said := Game.fight.saying()
	if said.is_empty():
		return
	var bar := H * 0.10
	draw_rect(Rect2(0, 0, W, bar), Color.BLACK)
	draw_rect(Rect2(0, H - bar, W, bar), Color.BLACK)
	_str(Look.big, Vector2(W * 0.5, H * 0.745), str(said[0]), 150, Look.PAPER, 1, 0.9)
	_str(Look.bold, Vector2(W * 0.5, H * 0.745 + 44.0 * s), str(said[1]), 32, Fight.tint(int(said[2])), 1, 0.9)


func _draw_side(x: Fighter, right: bool, W: float) -> void:
	var w := 540.0 * s
	var y := 62.0 * s
	var x0 := W * 0.5 + 104.0 * s if right else W * 0.5 - 104.0 * s - w
	var out := x0 + w if right else x0
	var col := Fight.tint(x.slot)
	_str(Look.big, Vector2(out, y - 12.0 * s), x.title.to_upper(), 36, col, 2 if right else 0)
	var v: Vector2 = _life.get(x.slot, Vector2(100, 100))
	var low := v.x < 30.0
	_drain(Rect2(x0, y, w, 26.0 * s), v.x / 100.0, Look.RED if low else Look.PAPER, v.y / 100.0, right)
	_drain(Rect2(x0 + (0.0 if right else w * 0.35), y + 36.0 * s, w * 0.65, 9.0 * s), x.breath / 100.0, Look.AMBER if x.breath > 14.0 or fmod(_t, 0.3) < 0.15 else Look.RED, 0.0, right)
	if not right and x.slot == Net.my_slot:
		# How far along the ring of four the taps are.
		for i in Moves.RING.size():
			var on := x.step >= i and x.step_t < 0.55
			draw_circle(Vector2(x0 + w * 0.35 - (18.0 + (3 - i) * 20.0) * s, y + 41.0 * s), 6.5 * s, Color(0.03, 0.028, 0.025, 0.8))
			draw_circle(Vector2(x0 + w * 0.35 - (18.0 + (3 - i) * 20.0) * s, y + 41.0 * s), 4.5 * s, (Look.GREEN if i < 3 else Look.AMBER) if on else Color(1, 1, 1, 0.16))
	_draw_bones(x, Vector2(out + (14.0 * s if right else -110.0 * s), y - 38.0 * s), right)
	_draw_bets(x, right, x0 + w * 0.5, y + 84.0 * s)


## Whose money is on this one, and the key to put mine there.
func _draw_bets(x: Fighter, right: bool, mid: float, y: float) -> void:
	var f := Game.fight
	var names: Array[String] = []
	var mine := false
	for b: int in f.bets:
		if int(f.bets[b][0]) == x.slot:
			if b == Net.my_slot:
				mine = true
			else:
				names.append(f.title_of(b))
	if mine:
		var label := "YOUR $%d" % int(f.bets[Net.my_slot][2])
		var tw := Look.big.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(28 * s)).x
		draw_set_transform(Vector2(mid, y - 8.0 * s), -0.03 if right else 0.03)
		draw_rect(Rect2(-tw * 0.5 - 12.0 * s, -20.0 * s, tw + 24.0 * s, 40.0 * s), Look.AMBER)
		draw_string(Look.big, Vector2(-tw * 0.5, 11.0 * s), label, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(28 * s), Color(0.10, 0.09, 0.08))
		draw_set_transform(Vector2.ZERO)
		y += 40.0 * s
	elif f.betting() and (x.slot == Net.my_slot or f.lookers.has(Net.my_slot)):
		var own := x.slot == Net.my_slot
		var caps: Array[String] = [Inputs.label(&"ping" if own else (&"steer_right" if right else &"steer_left"))]
		var big := s * (1.45 + 0.05 * sin(_t * 7.0))
		var pays := f.stake(Net.my_slot) * (f.quarrels[x.group].slots.size() - 1)
		Coach.draw_line_of(self, Vector2(mid, y + 14.0 * s), caps, "$%d ON %s" % [f.stake(Net.my_slot), "YOURSELF" if own else x.title.to_upper()], big, 1.0, false, true)
		_str(Look.semi, Vector2(mid, y + 62.0 * s), "Win and get $%d on top" % pays, 24, Look.AMBER, 1)
		y += 98.0 * s
	if x.slot in f.bets and x.slot != Net.my_slot:
		_str(Look.bold, Vector2(mid, y + 4.0 * s), "$%d ON THEMSELVES" % int(f.bets[x.slot][2]), 28, Look.AMBER, 1)
		names.erase(f.title_of(x.slot))
		y += 36.0 * s
	if not names.is_empty():
		_str(Look.semi, Vector2(mid, y), "Money on %s: %s" % ["you" if x.slot == Net.my_slot else "them", ", ".join(names)], 24, Color(Look.AMBER, 0.9), 1)


## Runs out towards the middle of the screen.
func _drain(r: Rect2, k: float, col: Color, ghost: float, right: bool) -> void:
	draw_rect(r.grow(3.0 * s), Color(0.03, 0.028, 0.025, 0.82))
	var part := func(q: float) -> Rect2:
		var w := r.size.x * clampf(q, 0.0, 1.0)
		return Rect2(r.position + Vector2(0.0 if right else r.size.x - w, 0), Vector2(w, r.size.y))
	if ghost > k:
		draw_rect(part.call(ghost), Color(1.0, 0.9, 0.75, 0.55))
	var full: Rect2 = part.call(k)
	draw_rect(full, col)
	draw_rect(Rect2(full.position, Vector2(full.size.x, full.size.y * 0.3)), Color(1, 1, 1, 0.16))


## A small skeleton: what is about to give is red, what has given is in two pieces.
func _draw_bones(x: Fighter, at: Vector2, facing: bool) -> void:
	var k := 0.93 * s
	# Mine is seen from behind, theirs from the front, so that left is where it is on the person.
	var p := func(px: float, py: float) -> Vector2: return at + Vector2(100.0 - px if facing else px, py) * k
	var dim := Color(Look.PAPER, 0.42)
	var line := func(a: Vector2, b: Vector2, col: Color, w: float) -> void:
		draw_line(a, b, Color(0.03, 0.026, 0.02, 0.75), (w + 4.0) * k)
		draw_line(a, b, col, w * k)
	for q: Array in [[50, 46, 50, 104], [31, 52, 69, 52], [30, 54, 23, 82], [70, 54, 77, 82], [39, 107, 61, 107], [42, 112, 38, 145], [58, 112, 62, 145]]:
		line.call(p.call(q[0], q[1]), p.call(q[2], q[3]), dim, 5.0)
	# Ribs
	var c := _bone_colour(x, "ribs")
	for i in 4:
		var y := 59.0 + i * 9.5
		var w := 19.0 - i * 1.6
		var gone := x.broken.has("ribs") and i in [1, 2]
		for side: float in [-1.0, 1.0]:
			var a: Vector2 = p.call(50.0 + side * 3.0, y)
			var b: Vector2 = p.call(50.0 + side * w, y + 1.5)
			var d: Vector2 = p.call(50.0 + side * (w + 2.0), y + 8.0)
			if gone and side < 0.0:
				line.call(a, a.lerp(b, 0.45), c, 3.6)
				line.call(a.lerp(b, 0.7) + Vector2(0, 5.0 * k), d + Vector2(0, 5.0 * k), c, 3.6)
			else:
				line.call(a, b, c, 3.6)
				line.call(b, d, c, 3.6)
	# Limbs in two pieces when they are.
	for q: Array in [["arm_l", 22, 87, 17, 114], ["arm_r", 78, 87, 83, 114], ["leg_l", 38, 150, 36, 180], ["leg_r", 62, 150, 64, 180]]:
		var a: Vector2 = p.call(q[1], q[2])
		var b: Vector2 = p.call(q[3], q[4])
		c = _bone_colour(x, str(q[0]))
		if x.broken.has(str(q[0])):
			var off: Vector2 = (b - a).orthogonal().normalized() * 8.0 * k
			line.call(a, a.lerp(b, 0.44) + off * 0.5, c, 5.0)
			line.call(a.lerp(b, 0.56) - off, b - off * 0.2, c, 5.0)
		else:
			line.call(a, b, c, 5.0)
	# Head
	c = _bone_colour(x, "jaw")
	var slip := 7.0 if x.broken.has("jaw") else 0.0
	var jaw := PackedVector2Array([p.call(39.5 + slip, 34 + slip * 0.4), p.call(60.5 + slip, 34), p.call(56.5 + slip, 45), p.call(43.5 + slip, 45 + slip * 0.4)])
	draw_colored_polygon(jaw, c)
	draw_circle(p.call(50, 21), 17.0 * k, Color(0.03, 0.026, 0.02, 0.75))
	draw_circle(p.call(50, 21), 15.0 * k, _bone_colour(x, "skull").lerp(Color(0.6, 0.57, 0.5), 0.15) if x.state != Fighter.S.OUT else Look.RED)
	for ex: float in [44.0, 56.0]:
		draw_circle(p.call(ex, 19), 3.8 * k, Color(0.05, 0.045, 0.04))
	c = _bone_colour(x, "nose")
	var bent := 4.0 if x.broken.has("nose") else 0.0
	draw_colored_polygon(PackedVector2Array([p.call(50.0, 20.0), p.call(54.0 + bent, 29.5), p.call(46.5 + bent, 28.5)]), Color(0.05, 0.045, 0.04) if c.is_equal_approx(Look.PAPER) else c)


func _bone_colour(x: Fighter, part: String) -> Color:
	var c := Look.PAPER
	if x.broken.has(part):
		c = Look.RED
	elif Moves.BONES.has(part):
		var k := clampf(float(x.wear.get(part, 0.0)) / Moves.BONES[part], 0.0, 1.0)
		c = Look.PAPER.lerp(Look.AMBER, smoothstep(0.95, 0.5, k)).lerp(Look.RED, smoothstep(0.5, 0.05, k))
	return c.lerp(Color.WHITE, clampf(_flash.get("%d%s" % [x.slot, part], 0.0), 0.0, 1.0))


## Names over heads, when there are more heads than two.
func _draw_heads(me: Fighter, rival: Fighter) -> void:
	var f := Game.fight
	var cam := Game.room.cam
	var many := me == null or f.all.size() > 2
	if not many or f.eye.inside():
		return
	for x: Fighter in f.all.values():
		if x == me or not x.alive():
			continue
		var top := x.person.spot("Head") + Vector3.UP * 0.30 * x.size
		if cam.is_position_behind(top):
			continue
		var q := cam.unproject_position(top)
		if q.y < 190.0 * s:
			continue                               # Under the bars.
		var far := clampf(3.2 / maxf(cam.global_position.distance_to(top), 0.5), 0.6, 1.15)
		var w := 104.0 * s * far
		var ours := me == null or x.group == me.group
		var a := 1.0 if ours else 0.45
		_str(Look.bold, q - Vector2(0, 8.0 * s), x.title, roundi(22 * far), Color(Fight.tint(x.slot), a), 1)
		Look.bar(self, s, Rect2(q.x - w * 0.5, q.y, w, 7.0 * s), x.hp / 100.0, Color(Look.RED if x.hp < 30.0 else Look.PAPER, a))
		if x == rival and me:
			var t := q - Vector2(0, (42.0 + 4.0 * sin(_t * 6.0)) * s)
			draw_colored_polygon(PackedVector2Array([t + Vector2(-11, -12) * s, t + Vector2(11, -12) * s, t + Vector2(0, 4) * s]), Look.RED)


## What it is all about, and how long there is.
func _draw_middle(W: float, me: Fighter) -> void:
	var f := Game.fight
	var q := f.quarrel_of(me.slot) if me else (f.quarrels[0] if not f.quarrels.is_empty() else null)
	var p := _prize(q)
	var o := Vector2(W * 0.5, 74.0 * s)
	if p:
		var rarity: int = Content.guns[p.id].rarity if p.kind == "gun" else Content.items[p.id].rarity
		var col: Color = Content.RARITY_COLOURS[rarity]
		draw_rect(Rect2(o - Vector2.ONE * 46.0 * s, Vector2.ONE * 92.0 * s), Color(0.03, 0.028, 0.025, 0.85))
		draw_rect(Rect2(o - Vector2.ONE * 46.0 * s, Vector2.ONE * 92.0 * s), col, false, 3.0 * s)
		var icon := ItemCard.icon_for(p.id)
		if icon:
			draw_texture_rect(icon, Rect2(o - Vector2.ONE * 40.0 * s, Vector2.ONE * 80.0 * s), false)
	var close := f.bets_close()
	if close > 0.0 and not f.bets.has(Net.my_slot):
		var broke := Game.run.money_of(Net.my_slot) <= 0
		var y := (302.0 if f.phase == Fight.F.GO else 196.0) * s
		_str(Look.big, Vector2(W * 0.5, y), "NO MONEY, NO BET" if broke else "PLACE YOUR BETS", 46, Look.DIM if broke else Look.AMBER, 1)
		if not broke:
			_str(Look.bold, Vector2(W * 0.5, y + 34.0 * s), "Closed in %d" % ceili(close), 26, Look.PAPER if close > 3.0 else Look.RED, 1)
	if f.phase != Fight.F.GO:
		return
	if f.overtime():
		_str(Look.big, Vector2(W * 0.5, 166.0 * s), "%d" % maxi(0, ceili(Fight.LAST - f.clock())), 44, Look.RED, 1)
		_str(Look.bold, Vector2(W * 0.5, 196.0 * s), "EVERYTHING HURTS TWICE", 24, Look.RED if fmod(_t, 0.6) < 0.4 else Look.PAPER, 1)
	else:
		var left := Fight.LONG - f.clock()
		_str(Look.big, Vector2(W * 0.5, 166.0 * s), "%d" % ceili(left), 44, Look.PAPER if left > 10.0 else Look.AMBER, 1)


func _draw_bottom(W: float, H: float, me: Fighter) -> void:
	var f := Game.fight
	if me == null:
		if f.lookers.has(Net.my_slot) and f.phase == Fight.F.GO:
			var wait := f.lookers[Net.my_slot].next - Net.now()
			var caps: Array[String] = [Inputs.label(&"punch")]
			var more := f.open_quarrels() > 1
			Coach.draw_line_of(self, Vector2(W * (0.41 if more else 0.5), H - 44.0 * s), caps, "Throw a bottle" if wait <= 0.0 else "Looking for another bottle", s, 1.0 if wait <= 0.0 else 0.45, false, true)
			if more:
				var other: Array[String] = [Inputs.label(&"power")]
				Coach.draw_line_of(self, Vector2(W * 0.59, H - 44.0 * s), other, "Look at the other fight", s, 1.0, false, true)
		return
	if _keys > 0.01 and me.alive():
		_draw_keys(W, H, _keys)
	elif _hint_a > 0.01:
		_str(Look.bold, Vector2(W * 0.5, H - 46.0 * s), _hint, 30, Color(Look.AMBER, _hint_a), 1, 0.85)


## Everything there is to know, in one row, and gone once it is known.
func _draw_keys(W: float, H: float, a: float) -> void:
	var fk := roundi(24 * s)
	var ft := roundi(26 * s)
	var gap := 30.0 * s
	var ws: Array[float] = []
	var all := -gap
	for k in KEYS:
		var kw := maxf(Look.bold.get_string_size(Inputs.label(k[0]), HORIZONTAL_ALIGNMENT_LEFT, -1, fk).x + 22.0 * s, 40.0 * s)
		var w := kw + 16.0 * s + Look.semi.get_string_size(str(k[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, ft).x
		ws.append(w)
		all += w + gap
	var fit := minf(1.0, (W - 60.0 * s) / all)
	draw_rect(Rect2(0, H - 78.0 * s, W, 78.0 * s), Color(0.03, 0.026, 0.02, 0.62 * a))
	var x := W * 0.5 - all * fit * 0.5
	for i in KEYS.size():
		var caps: Array[String] = [Inputs.label(KEYS[i][0])]
		Coach.draw_line_of(self, Vector2(x, H - 30.0 * s), caps, str(KEYS[i][1]), s * fit, a)
		x += (ws[i] + gap) * fit
