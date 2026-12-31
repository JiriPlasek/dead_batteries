class_name SpoilsUi
extends Control
## What the boss had on him, laid out for everybody. One finger each. When two fingers point at the same thing there will
## be words.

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
		c.show_thing(sp.prizes[i].kind, sp.prizes[i].id, _mark(sp.prizes[i].kind, sp.prizes[i].id))
		c.deal(0.35 + 0.22 * i)
		c.pressed.connect(_point.bind(i))
		_cards.append(c)


func _mark(kind: String, id: String) -> int:
	if kind != "gun":
		return 0
	var shop: Shop = Game.run.shops.get(Net.my_slot)
	var at := shop.owned(id) if shop and shop.build() else -1
	return shop.build().guns[at].mk + 1 if at >= 0 else 1


func shut() -> void:
	if not _open:
		return
	_open = false
	visible = false
	Game.main.menu_changed()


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
	_words(Look.big, Vector2(960, 128), "WHAT %s HAD ON HIM" % boss.to_upper() if Content.BOSSES_FIGHT else "WHAT THEY LEFT BEHIND", 82, Look.PAPER)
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
	var said := Game.hud.words_now()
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
