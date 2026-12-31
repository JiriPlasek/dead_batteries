class_name SpoilsUi
extends Control
## What the boss had on him, laid out for everybody. One finger each. When two fingers point at the same thing there will
## be words. Whoever wins a gun and has no mount left for it says here which one comes off.

const BASE := Vector2(1920, 1080)

var _open := false
var _in := 0.0
var _back := ColorRect.new()
var _page := Control.new()
var _cards: Array[ItemCard] = []
var _mine := -1
var _state := Spoils.S.NONE
var _state_t := 0.0
var _shown: Dictionary[int, bool] = {}
var _sorry: ItemCard
var _new: ItemCard                         ## The gun I have won, while I think about where it goes...
var _mine_now: Array[ItemCard] = []        ## ...and the ones I have.
var _leave: Button
var _least := 0                            ## The one that goes when the clock runs out.
var _gone := UNDECIDED                     ## Which one went. -1: none, Dale has bought the new one.

const UNDECIDED := -2
const CARDS_Y := 338.0


func _init() -> void:
	name = "SpoilsUi"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()
	visible = false
	_back.set_anchors_preset(Control.PRESET_FULL_RECT)
	var m := ShaderMaterial.new()
	m.shader = preload("res://vfx/shop_back.gdshader")
	_back.material = m
	add_child(_back)
	_page.size = BASE
	_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_page.draw.connect(_draw_page)
	add_child(_page)
	resized.connect(_fit)


func _ready() -> void:
	Game.run.spoils.changed.connect(_on_changed)
	Game.run.phase_changed.connect(func(p: int) -> void:
		if p != Run.P.SPOILS:
			shut())


func _fit() -> void:
	var k := minf(size.x / BASE.x, size.y / BASE.y)
	_page.scale = Vector2.ONE * k
	_page.position = (size - BASE * k) * 0.5


func is_open() -> bool:
	return _open


func _on_changed() -> void:
	var sp := Game.run.spoils
	if sp.state != _state:
		_state = sp.state
		_state_t = 0.0
		match _state:
			Spoils.S.VOTE:
				_lay_out()
				_show()
				Sfx.ui("reveal_legendary")
				Sfx.dale("loot_vote", 2, 5.0)
				if not _cards.is_empty():
					_cards[0].grab_focus()
			Spoils.S.FIGHT:
				_lock()
				Sfx.ui("vote_clash", 3.0)
			Spoils.S.SETTLE:
				if _cards.is_empty():
					_lay_out()
				_lock()
				if not _open:
					_show()
	_page.queue_redraw()


func _show() -> void:
	_open = true
	visible = true
	_in = 0.0
	_fit()
	Game.main.menu_changed()


func _lock() -> void:
	for c in _cards:
		c.disabled = true
		c.release_focus()


func _lay_out() -> void:
	for c in _cards:
		c.queue_free()
	_cards.clear()
	_put_away()
	if _sorry:
		_sorry.queue_free()
		_sorry = null
	_shown.clear()
	_mine = -1
	var sp := Game.run.spoils
	var n := sp.prizes.size()
	var w := minf(318.0, 1840.0 / n)
	var k := minf(1.0, w / 318.0)
	for i in n:
		var c := ItemCard.new()
		_page.add_child(c)
		c.custom_minimum_size = Vector2.ZERO
		c.size = Vector2(ItemCard.W, ItemCard.H) * k
		c.position = Vector2(960.0 - n * w * 0.5 + i * w + (w - c.size.x) * 0.5, 300.0)
		c.pivot_offset = c.size * 0.5
		c.show_thing(sp.prizes[i].kind, sp.prizes[i].id, Game.cars.builds.get(Net.my_slot))
		c.deal(0.35 + 0.22 * i)
		c.pressed.connect(_point.bind(i))
		_cards.append(c)


func shut() -> void:
	if not _open:
		return
	_open = false
	visible = false
	_put_away()
	Game.main.menu_changed()


# --- Which one comes off -------------------------------------------------------------------------------------------------

func _put_away() -> void:
	for c in _mine_now:
		c.queue_free()
	_mine_now.clear()
	if _new:
		_new.queue_free()
		_leave.queue_free()
	_new = null
	_leave = null
	_gone = UNDECIDED


## The new one on the left, everything that is on the car to the right of it.
func _ask() -> void:
	var sp := Game.run.spoils
	var shop: Shop = Game.run.shops[Net.my_slot]
	var b := shop.build()
	for c in _cards:
		c.visible = false
	_least = maxi(shop.least(), 0)
	var n := b.guns.size()
	var x := 960.0 - (n + 1) * 159.0 - 25.0
	_new = _swap_card(x, sp.swap)
	_new.disabled = true
	_new.focus_mode = Control.FOCUS_NONE
	_new.tag = "YOU HAVE WON THIS"
	for i in n:
		var m := b.guns[i]
		var c := _swap_card(x + 368.0 + 318.0 * i, m.id)
		c.tag = "MK %s" % ItemCard.ROMAN[m.mk]
		c.note = "Does %d damage a second." % b.per_second(i) if m.def().kind != "hole" else "Opens drains."
		if Content.guns[sp.swap].kind != "hole":
			c.note += " The new one would do %d here." % b.worth(sp.swap, 1, i == 0)
		c.pressed.connect(_choose.bind(i))
		_mine_now.append(c)
	var o := Shop.Offer.new()
	o.kind = "gun"
	o.id = sp.swap
	_leave = Look.button("LEAVE THEM ALL. DALE PAYS $%d FOR THE NEW ONE." % Shop.scrap_value(o), _choose.bind(-1), 28)
	_leave.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_page.add_child(_leave)
	_leave.size = Vector2(760, 64)
	_leave.position = Vector2(960.0 - 380.0, 880.0)
	_mine_now[_least].grab_focus()
	Sfx.ui("ping", -8.0)


func _swap_card(x: float, id: String) -> ItemCard:
	var c := ItemCard.new()
	_page.add_child(c)
	c.size = Vector2(ItemCard.W, ItemCard.H)
	c.position = Vector2(x, CARDS_Y)
	c.pivot_offset = c.size * 0.5
	c.show_thing("gun", id, Game.cars.builds.get(Net.my_slot))
	c.deal(0.05 + (x - 100.0) * 0.0002)
	return c


func _choose(at: int) -> void:
	if _new == null or _gone != UNDECIDED:
		return
	Game.run.spoils.choose(at)
	_went(at)


## Said and done, by me or by the clock.
func _went(at: int) -> void:
	_gone = at
	for c in _mine_now:
		c.disabled = true
		c.release_focus()
	_leave.visible = false
	if at >= 0:
		_mine_now[at].hit_stamp("sold")
		_new.hit_stamp("mine")
		Sfx.ui("upgrade_bolt")
		Inputs.rumble(0.4, 0.6, 0.2)
	else:
		_new.hit_stamp("sold")
		Sfx.ui("sell")


func _point(i: int) -> void:
	var sp := Game.run.spoils
	if sp.state != Spoils.S.VOTE:
		return
	sp.point_at(Net.my_slot, i, _mine == i)
	_mine = i


func _process(dt: float) -> void:
	if not _open:
		return
	_in = minf(1.0, _in + dt * 3.0)
	_state_t += dt
	(_back.material as ShaderMaterial).set_shader_parameter("amount", 1.0 - pow(1.0 - _in, 3.0))
	_page.modulate.a = clampf(_in * 1.6, 0.0, 1.0)
	var sp := Game.run.spoils
	if _state == Spoils.S.FIGHT:
		# Somebody is pulling at both ends of it.
		for i in mini(_cards.size(), sp.prizes.size()):
			var many := sp.wanting(i).size() > 1
			_cards[i].rotation = sin(_state_t * 47.0 + i) * 0.022 if many else 0.0
			_cards[i].modulate.a = 1.0 if many else 0.35
	elif _state == Spoils.S.SETTLE:
		if _new == null:
			if sp.swap != "" and _state_t > _when(_my_prize()) + 1.4:
				_ask()
		elif _gone == UNDECIDED and sp.swap == "":
			_went(_least)
		for c in _cards:
			c.rotation = 0.0
			if _sorry == null:
				c.modulate.a = 1.0
		# One after the other, so that everybody can enjoy everybody else's luck.
		for i in mini(_cards.size(), sp.prizes.size()):
			var p := sp.prizes[i]
			if _shown.has(i) or _state_t < _when(i):
				continue
			_shown[i] = true
			if p.winner == Net.my_slot:
				_cards[i].hit_stamp("mine")
				Sfx.ui("victory_sting")
				Inputs.rumble(0.5, 0.8, 0.3)
			elif p.winner >= 0:
				_cards[i].hit_stamp("gone")
				Sfx.ui("sell")
			else:
				_cards[i].faded = true
		var mine: Array = sp.got.get(Net.my_slot, [])
		if _sorry == null and mine.size() > 2 and bool(mine[2]) and _state_t > _when(_cards.size()) + 0.3:
			_sorry = ItemCard.new()
			_page.add_child(_sorry)
			_sorry.disabled = true
			_sorry.focus_mode = Control.FOCUS_NONE
			_sorry.position = Vector2(960.0 - ItemCard.W * 0.5, 400.0)
			_sorry.size = Vector2(ItemCard.W, ItemCard.H)
			_sorry.pivot_offset = _sorry.size * 0.5
			_sorry.show_thing("item", str(mine[1]))
			_sorry.deal(0.05)
			_sorry.tag = "FROM DALE'S VAN"
			for c in _cards:
				c.modulate.a = 0.25
			Sfx.ui("reveal_rare")
	_page.queue_redraw()


func _my_prize() -> int:
	var sp := Game.run.spoils
	for i in sp.prizes.size():
		if sp.prizes[i].winner == Net.my_slot:
			return i
	return 0


## When prize `i` is decided, in seconds after the vote closed. Contested ones take longer.
func _when(i: int) -> float:
	var sp := Game.run.spoils
	var t := 0.4
	for k in mini(i + 1, sp.prizes.size()):
		var many := sp.prizes[k].rivals.size() > 1 and not sp.fought
		if k == i:
			return t + (2.4 if many else 0.0)
		t += 2.8 if many else 0.3
	return t


func _words(f: Font, p: Vector2, words: String, fs: int, col: Color, align := 1) -> void:
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	p.x -= w * (0.5 if align == 1 else (1.0 if align == 2 else 0.0))
	_page.draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 9, Color(0, 0, 0, 0.6))
	_page.draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


func _draw_page() -> void:
	var sp := Game.run.spoils
	if not _open or sp.prizes.is_empty():
		return
	var boss := str(Content.ACTS[Game.run.act]["boss_name"])
	var asking := _new != null and _gone == UNDECIDED
	var title := "WHAT %s HAD ON HIM" % boss.to_upper() if Content.BOSSES_FIGHT else "WHAT THEY LEFT BEHIND"
	if _new:
		title = "WHICH ONE COMES OFF?" if asking else ("BOLTED ON" if _gone >= 0 else "SOLD")
	_words(Look.big, Vector2(960, 128), title, 82, Look.PAPER)
	var many := Net.players.size() > 1
	var sub := "Take one."
	if many:
		sub = "One finger each. Two fingers on the same thing means trouble."
	elif sp.dale >= 0:
		sub = "Take one. Dale has his eye on something, too."
	if _state == Spoils.S.FIGHT:
		sub = "That means trouble."
	elif _state == Spoils.S.SETTLE:
		sub = "That's that, then."
		if asking:
			sub = "All your mounts are taken. The new gun goes where the old one was, and Dale buys the old one."
		elif sp.left() <= 0.0 and not sp.thinking.is_empty():
			sub = "Waiting for %s to make room for a gun." % " and ".join(sp.thinking.map(func(s: int) -> String: return Game.fight.title_of(s)))
	var said := Game.hud.words_now() if not asking else ""
	if said != "":
		var fs := 28
		while fs > 16 and Look.hand.get_string_size(said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > 1500.0:
			fs -= 1
		var w := Look.hand.get_string_size(said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 60.0
		Look.draw_tape(_page, Rect2(960.0 - w * 0.5, 158, w, 48))
		_page.draw_string(Look.hand, Vector2(990.0 - w * 0.5, 192), said, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.INK)
	else:
		_words(Look.semi, Vector2(960, 190), sub, 32, Look.AMBER)
	if sp.state == Spoils.S.VOTE and sp.left() < 1000.0:
		_words(Look.big, Vector2(960, 268), str(ceili(sp.left())), 60, Look.RED if sp.left() < 5.0 else Look.PAPER)
	if _new:
		_draw_swap(asking)
		return
	for i in _cards.size():
		var c := _cards[i]
		var x := c.position.x + c.size.x * 0.5
		var y := c.position.y + c.size.y + 46.0
		var who := sp.wanting(i)
		var fight := who.size() > 1
		if fight and not _shown.has(i):
			var k := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.012)
			_page.draw_rect(Rect2(c.position, c.size).grow(6.0 + 4.0 * k), Color(Look.RED, 0.5 + 0.4 * k), false, 5.0)
		for s in who:
			var won: bool = _shown.has(i) and sp.prizes[i].winner == s
			var lost: bool = _shown.has(i) and not won
			var spin := fight and _state == Spoils.S.SETTLE and not sp.fought and not _shown.has(i)
			var lit := not spin or int(Time.get_ticks_msec() / 110) % who.size() == who.find(s)
			var name_ := Game.fight.title_of(s) + ("  (you)" if s == Net.my_slot and many else "")
			if s == Fight.DALE and not fight:
				name_ = "Dale wants this one"
			var tw := Look.bold.get_string_size(name_, HORIZONTAL_ALIGNMENT_LEFT, -1, 27).x + 34.0
			var r := Rect2(x - tw * 0.5, y - 27.0, tw, 38.0)
			var col := Fight.tint(s)
			_page.draw_rect(r, Color(col, 0.95 if lit and not lost else 0.22))
			_page.draw_string(Look.bold, Vector2(r.position.x + 17.0, y + 1.0), name_, HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Look.INK if lit and not lost else Look.DIM)
			if sp.sure.has(s) and not _shown.has(i):
				_page.draw_rect(Rect2(r.position.x, r.end.y + 2.0, r.size.x, 4.0), Look.GREEN)
			y += 48.0
		if fight and not _shown.has(i):
			_words(Look.big, Vector2(x, y + 14.0), "MINE. NO, MINE.", 28, Look.RED)
			if _state == Spoils.S.VOTE and who.has(Net.my_slot):
				_words(Look.semi, Vector2(x, y + 44.0), "Fists." if Spoils.fists() or not Net.is_host() else "Dale tosses a coin.", 26, Look.PAPER)
	if _state == Spoils.S.VOTE:
		var hint := "Press again if you mean it" if _mine >= 0 and not sp.sure.has(Net.my_slot) else ("Waiting for the others" if sp.sure.has(Net.my_slot) and many else "")
		_words(Look.bold, Vector2(960, 1030), hint, 34, Look.GREEN)
	elif _sorry:
		_words(Look.big, Vector2(960, 850), "NOTHING FOR YOU?", 48, Look.PAPER)
		_words(Look.semi, Vector2(960, 890), "Dale found this behind the seat.", 30, Look.AMBER)


func _draw_swap(asking: bool) -> void:
	var sp := Game.run.spoils
	var b: Build = Game.cars.builds.get(Net.my_slot)
	var clock := sp.swap_until - Net.now()
	if asking and clock < 1000.0:
		_words(Look.big, Vector2(960, 268), str(maxi(0, ceili(clock))), 60, Look.RED if clock < 5.0 else Look.PAPER)
	var top := CARDS_Y - 26.0
	_words(Look.bold, Vector2(_new.position.x + 150.0, top), "THE NEW ONE", 28, Look.GREEN)
	_page.draw_rect(Rect2(_new.position.x + 333.0, CARDS_Y, 2.0, ItemCard.H), Color(Look.PAPER, 0.25))
	for i in _mine_now.size():
		var x := _mine_now[i].position.x + 150.0
		_words(Look.bold, Vector2(x, top), ShopUi.MountSlot.NAMES[i], 28, Look.AMBER if i == 0 else Look.PAPER)
		if asking and b and i < b.guns.size():
			_words(Look.semi, Vector2(x, CARDS_Y + ItemCard.H + 40.0), "Dale pays $%d for it." % b.sell_value(i), 26, Look.PAPER)
			if i == _least and clock < 1000.0:
				_words(Look.bold, Vector2(x, CARDS_Y + ItemCard.H + 72.0), "Goes when the clock runs out.", 24, Look.RED)
