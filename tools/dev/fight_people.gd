extends FightBot
## Real people, as far as a brawl is concerned, for tools/dev/fight.gd (--left=spam --right=person).
##   spam      walks up to the other one and taps the left button six or seven times a second, whatever happens
##   hold      the same with the finger simply left on the button
##   person    sees things 0.25 to 0.30 s after they could be seen and no sooner, answers sensibly but not perfectly
##   beginner  the same, but half of what happens goes past them, the rest takes longer, and mostly they tap
##   turtle    a person who waits behind raised arms and only hits back after a blow has gone into them
## The test script calls `see` on every step and `heard` for everything the fight tells the screen: a person's eyes do not
## stand still while a blow does.

const TAP := Vector2(0.143, 0.167)

class Glance:
	var at := 0.0
	var state := Fighter.S.READY
	var clip := ""
	var left := 0.0
	var held := 0.0                        ## In this state for so long.
	var open := false

var kind := "person"
var awake := 0.86                          ## How much of what happens is noticed in time.
var late := Vector2(0.25, 0.30)
var _delay := 0.27
var _past: Array[Glance] = []
var _news: Array = []                      ## [when, what, whose, by whom]: what the fight has told, not taken in yet.
var _plan := ""
var _until := 0.0
var _n := 0
var _next := 0.0                           ## The next press.
var _idle := 0.0                           ## Until the next idea of one's own.
var _side := 1.0
var _block_seen := false                   ## Has thought about these raised arms already.
var _charge_seen := false
var _open_seen := false
var _swing_seen := false


func _init(f: Fighter, kind_ := "person") -> void:
	super(f)
	kind = kind_
	if kind == "beginner":
		awake = 0.5
		late = Vector2(0.28, 0.42)
	_delay = randf_range(late.x, late.y)
	_side = [-1.0, 1.0].pick_random()


# --- Eyes ----------------------------------------------------------------------------------------------------------------------

func see(f: Fight) -> void:
	var foe := me.target
	if foe == null:
		foe = f.nearest_rival(me)
	if foe == null:
		return
	var g := Glance.new()
	g.at = Net.now()
	g.state = foe.state
	g.clip = foe.hurt_clip if foe.state == Fighter.S.HURT else (foe.move.id if foe.move else "")
	g.left = foe.secs - foe.t
	g.held = foe.t
	g.open = foe.has_method(&"open") and bool(foe.call(&"open"))
	_past.append(g)
	while _past.size() > 2 and _past[1].at < g.at - 0.6:
		_past.pop_front()


func heard(what: String, slot: int, by: int) -> void:
	_news.append([Net.now(), what, slot, by])


## The other one as they were when what is being taken in just now happened.
func _then() -> Glance:
	var t := Net.now() - _delay
	var best: Glance = null
	for g in _past:
		if g.at > t:
			break
		best = g
	return best


# --- Hands ----------------------------------------------------------------------------------------------------------------------

func _decide_on(what: String, secs: float, n := 0) -> void:
	_plan = what
	_until = Net.now() + (maxf(secs, n * 0.2 + 0.3) if what == "taps" else secs)
	_n = n
	_next = 0.0


func think(_dt: float, f: Fight) -> void:
	var w := me.wish
	w.rest()
	w.move = Vector2.ZERO
	w.block = false
	w.power = false
	w.punch_held = false
	var now := Net.now()
	var foe := f.nearest_rival(me)
	me.target = foe
	if foe == null:
		return
	var d := foe.pos - me.pos
	var gap := Vector2(d.x, d.z).length()
	if kind in ["spam", "hold"]:
		w.move = Vector2(0, 1)
		w.punch_held = kind == "hold"
		if now >= _next:
			_next = now + randf_range(TAP.x, TAP.y)
			w.punch = kind == "spam"
		return
	if not me.alive():
		return
	_take_in(foe, gap)
	if not me.standing():
		# On the floor. Arms up the moment one is back on one's feet, when somebody is standing over it.
		if gap < 1.6 and _plan == "" and randf() < 0.01 * awake:
			_decide_on("block", 1.6)
		if _plan == "block" and now < _until:
			w.block = true
		return
	if _plan != "" and now > _until:
		_plan = ""
	_hands(f, foe, gap, now)


## Carries out what has been decided. Presses again when a press did not get through, as people do.
func _hands(f: Fight, foe: Fighter, gap: float, now: float) -> void:
	var w := me.wish
	var close := 1.12 * (me.size + foe.size) * 0.5
	match _plan:
		"block":
			w.block = true
		"dodge":
			if me.state == Fighter.S.DODGE:
				_plan = ""
			elif now >= _next:
				_next = now + 0.12
				w.dodge = true
				w.move = Vector2(_side, -0.4)
		"kick", "head":
			if me.state == Fighter.S.HIT and me.move and me.move.id == _plan:
				_plan = ""
			elif now >= _next:
				_next = now + 0.12
				if _plan == "kick":
					w.kick = true
				else:
					w.head = true
			w.move = Vector2(0, 0.6)
		"taps":
			w.move = Vector2(0, 0.6)
			if _n <= 0 or now > _until:
				_plan = ""
			elif now >= _next:
				_next = now + randf_range(TAP.x, TAP.y + 0.03)
				w.punch = true
				if me.state != Fighter.S.HURT:
					_n -= 1
		"power":
			w.power = true
			w.move = Vector2(0, 0.5)
		"back":
			w.move = Vector2(_side * 0.4, -1.0)
		_:
			if not foe.standing():
				w.move = Vector2(_side * 0.4, -0.7 if gap < 1.6 else 0.0)
				return
			if gap > close + 0.25:
				w.move = Vector2(_side * 0.2, 1.0)
			elif gap < close - 0.35:
				w.move = Vector2(_side * 0.4, -0.6)
			else:
				w.move = Vector2(_side * 0.5, 0.0)
			_idea(foe, gap, close, now)


## Nothing to answer: something of one's own.
func _idea(foe: Fighter, gap: float, close: float, now: float) -> void:
	if me.breath < 20.0:
		_decide_on("back", randf_range(0.4, 0.8))
		return
	if kind == "turtle":
		if gap < close + 0.6:
			_decide_on("block", 0.5)
			me.wish.block = true
		return
	if now < _idle or gap > close + 0.7:
		return
	_idle = now + randf_range(0.25, 0.8)
	if randf() < 0.25:
		_side = -_side
	var r := randf()
	var tapper := kind == "beginner"
	if r < (0.62 if tapper else 0.45):
		_decide_on("taps", 1.0, 1 + randi() % 4)
	elif r < (0.72 if tapper else 0.58):
		_decide_on("kick", 0.4)
	elif r < (0.76 if tapper else 0.66) and gap < close + 0.1:
		_decide_on("head", 0.4)
	elif r < (0.84 if tapper else 0.73):
		_decide_on("power", randf_range(0.35, 0.95))
	elif r < (0.90 if tapper else 0.86):
		_decide_on("block", randf_range(0.4, 0.8))
	elif r < 0.94:
		_decide_on("back", randf_range(0.3, 0.6))


# --- What it means ----------------------------------------------------------------------------------------------------------------

func _take_in(foe: Fighter, gap: float) -> void:
	var now := Net.now()
	while not _news.is_empty() and now - float(_news[0][0]) >= _delay:
		var n: Array = _news.pop_front()
		_delay = randf_range(late.x, late.y)
		if randf() < awake:
			_answer(str(n[1]), int(n[2]), int(n[3]), gap)
	var g := _then()
	if g == null:
		return
	# Drawing back for the big one is there to be seen for a long time.
	if g.state == Fighter.S.CHARGE:
		if not _charge_seen and gap < 1.8:
			_charge_seen = true
			if randf() < awake:
				var r := randf()
				if r < 0.35:
					_decide_on("dodge", 0.5)
				elif r < 0.70:
					_decide_on("taps", 0.6, 2)
				elif r < 0.90:
					_decide_on("block", 0.8)
	else:
		_charge_seen = false
	# Fists coming closer.
	if g.state == Fighter.S.HIT and gap < 1.9 and _plan == "":
		if not _swing_seen:
			_swing_seen = true
			if randf() < awake * 0.3:
				_decide_on("block", 0.55)
	else:
		_swing_seen = false
	if g.state == Fighter.S.BLOCK and g.held > 0.15:
		if not _block_seen and _plan in ["", "taps"] and gap < 1.6:
			_block_seen = true
			if randf() < awake:
				var r := randf()
				if r < 0.42:
					_decide_on("head", 0.5)
				elif r < 0.78:
					_decide_on("kick", 0.5)
	else:
		_block_seen = false
	if (g.open or g.state == Fighter.S.HURT and g.clip == "stagger" and g.left > 0.3) and _plan in ["", "block"] and gap < 1.8:
		if not _open_seen:
			_open_seen = true
			if randf() < awake:
				_decide_on("taps" if randf() < 0.75 else "power", 0.6, 4)
	else:
		_open_seen = false


func _answer(what: String, slot: int, by: int, gap: float) -> void:
	var mine := slot == me.slot
	var by_me := by == me.slot
	var r := randf()
	match what:
		"hit":
			if mine:
				if r < 0.55:
					_decide_on("block", randf_range(0.45, 0.85))
				elif r < 0.73:
					_decide_on("dodge", 0.45)
				elif r < 0.90:
					_decide_on("taps", 0.6, 2)
			elif by_me and _plan == "":
				# That went in. Some go on, some get their arms up before the answer comes.
				if r < 0.3:
					_decide_on("taps", 0.6, 2)
				elif r < 0.6:
					_decide_on("block", 0.5)
		"blocked":
			if mine:
				if r < 0.60:
					_decide_on("taps", 0.8, 2 + randi() % 2)
				elif r < 0.72:
					_decide_on("kick" if r < 0.66 else "head", 0.4)
				else:
					_decide_on("block", 0.35)
			elif by_me and r < 0.5:
				_decide_on("head" if r < 0.27 else "kick", 0.4)
		"parried":
			if mine:
				if r < 0.7:
					_decide_on("taps", 1.0, 4)
				elif r < 0.92:
					_decide_on("power", 0.65)
			elif by_me:
				_decide_on("block", 1.0)
		"dodged":
			if mine and r < 0.7:
				_decide_on("taps", 0.7, 3)
		"opened":
			if by_me:
				_decide_on("power" if r < 0.45 else "taps", 0.65, 4)
			elif mine:
				_decide_on("block", 1.2)
		"down":
			if by_me and _plan == "taps":
				_plan = ""
