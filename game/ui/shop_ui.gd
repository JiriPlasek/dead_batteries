class_name ShopUi
extends Control
## Dale's counter between the waves. Your car on the bench, five things on cards, one crate, and a clock.

const BASE := Vector2(1920, 1080)
const QUOTES: Array[String] = ["Look with your eyes, not with your hands.", "Everything's second hand. Some of it's third.", "You break it, you've improved it.", "Cash. Not that cash. Fine, that cash.",
	"If it's ticking, that's normal.", "I know what I've got.", "Buy something or stop breathing on it.", "That's not dust, that's provenance."]

var shop: Shop
var _open := false
var _in := 0.0                          ## Sliding in.
var _back := ColorRect.new()
var _page := Control.new()
var _bench := Bench.new()
var _health := HealthBar.new()
var _cards: Array[ItemCard] = []
var _crate: ItemCard
var _mounts: Array[MountSlot] = []
var _info := InfoPanel.new()
var _head := Header.new()
var _owned := OwnedPanel.new()
var _tip := Tip.new()
var _reroll: Button
var _repair: Button
var _ready_b: Button
var _hint := Look.label("", 23, Look.DIM)
var _swap: Shop.Offer                  ## Bought, but something has to come off first.
var _swap_from := ""                   ## "card" or "crate"
var _choice := HBoxContainer.new()
var _picked := -1
var _show := CrateShow.new()
var _fly: Array[Flier] = []
var _seen := -1                         ## The visit I have already been to...
var _seen_at: Shop                      ## ...and whose counter that was: a new evening has a new one, and starts at nought again.


func _init() -> void:
	name = "ShopUi"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()
	visible = false
	_back.set_anchors_preset(Control.PRESET_FULL_RECT)
	var m := ShaderMaterial.new()
	m.shader = preload("res://vfx/shop_back.gdshader")
	_back.material = m
	add_child(_back)
	_page.custom_minimum_size = BASE
	_page.size = BASE
	_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_page)
	_put(_bench, Rect2(46, 118, 838, 506))
	_put(_health, Rect2(62, 566, 806, 44))
	_put(_head, Rect2(0, 0, 1920, 110))
	for i in 5:
		var c := ItemCard.new()
		_put(c, _card_rect(i))
		c.pressed.connect(_buy.bind(i))
		c.gui_input.connect(_card_input.bind(i))
		c.focus_entered.connect(_look_at.bind(i))
		_cards.append(c)
	_crate = ItemCard.new()
	_put(_crate, _card_rect(5))
	_crate.pressed.connect(_crate_pressed)
	_crate.focus_entered.connect(_look_at.bind(5))
	for i in 4:
		var s := MountSlot.new()
		s.index = i
		_put(s, Rect2(46 + i * 211, 636, 203, 104))
		s.pressed.connect(_mount_pressed.bind(i))
		var tell := func() -> void:
			var b := shop.build() if shop else null
			if b and i < b.guns.size():
				_tip.show_gun(b, i, Rect2(s.position, s.size))
		s.focus_entered.connect(tell)
		s.mouse_entered.connect(tell)
		s.focus_exited.connect(_tip.hide_it)
		s.mouse_exited.connect(_tip.hide_it)
		_mounts.append(s)
	_put(_owned, Rect2(46, 752, 838, 90))
	_owned.pointed.connect(func(what: String, r: Rect2) -> void:
		_tip.show_owned(_owned, what, Rect2(_owned.position + r.position, r.size)))
	_owned.left.connect(_tip.hide_it)
	_put(_info, Rect2(46, 850, 838, 184))
	_reroll = _button("", _do_reroll, Rect2(926, 936, 300, 62))
	_repair = _button("", _do_repair, Rect2(1240, 936, 300, 62))
	_ready_b = _button("", func() -> void: Game.run.say_ready(), Rect2(1554, 936, 320, 62))
	_put(_hint, Rect2(926, 1010, 948, 30))
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_choice.visible = false
	_page.add_child(_choice)
	_page.add_child(_tip)
	_show.ui = self
	add_child(_show)
	resized.connect(_fit)


func _put(c: Control, r: Rect2) -> void:
	_page.add_child(c)
	c.position = r.position
	c.size = r.size
	c.custom_minimum_size = r.size
	c.pivot_offset = r.size * 0.5


func _card_rect(i: int) -> Rect2:
	return Rect2(926 + (i % 3) * 318, 122 + (i / 3) * 405, 304, 395)


func _button(words: String, what: Callable, r: Rect2) -> Button:
	var b := Look.button(words, what, 28)
	b.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_put(b, r)
	return b


func _fit() -> void:
	# The page keeps its shape; the world behind it fills the rest.
	var k := minf(size.x / BASE.x, size.y / BASE.y)
	_page.scale = Vector2.ONE * k
	_page.position = (size - BASE * k) * 0.5


func _ready() -> void:
	_fit()
	Game.run.phase_changed.connect(func(p: int) -> void:
		if p != Run.P.SHOP:
			shut())
	Game.run.money_changed.connect(func(slot: int) -> void:
		if _open and (slot < 0 or slot == Net.my_slot):
			_refresh())
	_bench.bolted.connect(func() -> void: Sfx.ui("upgrade_bolt"))


# --- Opening and closing ------------------------------------------------------------------------------------------------

func is_open() -> bool:
	return _open


func open() -> void:
	shop = Game.run.shops.get(Net.my_slot)
	if shop == null or Game.cars.get_car(Net.my_slot) == null:
		return
	var first := _unseen()
	_seen = shop.visit
	_seen_at = shop
	_open = true
	visible = true
	_in = 0.0
	_swap = null
	_close_choice()
	_show.stop()
	Sfx.ui("ui_open")
	_head.quote = QUOTES[randi() % QUOTES.size()]
	_bench.take_crate_away()
	_bench.put_car(shop.build(), Game.cars.get_car(Net.my_slot).look)
	_fill(first)
	if first:
		Sfx.dale("shop_open", 1, 40.0)
	Game.main.menu_changed()
	_cards[0].grab_focus()


## Behind the loading screen: the bench with a car and a crate on it.
func rehearse(on_: bool) -> void:
	visible = on_
	if on_:
		_bench.put_car(Build.start("repo"), {})
		_bench.put_crate(true)
		_bench.turn.visible = true
		_bench.crate.position = Vector3(0, 1.0, 1.5)
		_bench.thump(0.5)
	else:
		_bench.take_crate_away()


func shut() -> void:
	if not _open:
		return
	# A crate that was being opened, or a gun without a place, is not lost.
	_show.finish_now()
	if _swap and _swap_from == "crate":
		Game.run.spend(shop.slot, -_swap.price)
	_swap = null
	_open = false
	visible = false
	_close_choice()
	_tip.hide_it()
	Sfx.ui("ui_close")
	Game.main.menu_changed()


func _unhandled_input(e: InputEvent) -> void:
	if Game.run.phase != Run.P.SHOP or Game.main.menu.visible:
		return
	if e.is_action_pressed(&"team"):
		get_viewport().set_input_as_handled()
		if _open:
			shut()
		elif Net.now() > Game.run.starts + 0.6:
			open()
		return
	if not _open:
		return
	if e.is_action_pressed(&"ui_cancel") or e.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		if _show.busy():
			_show.back()
		elif _swap or _choice.visible:
			_cancel_swap()
		else:
			shut()
	elif e is InputEventKey and e.is_action_pressed(&"ready") and not _show.busy():
		get_viewport().set_input_as_handled()
		Game.run.say_ready()
	elif e is InputEventJoypadButton and e.is_pressed() and not _show.busy():
		match (e as InputEventJoypadButton).button_index:
			JOY_BUTTON_Y:
				_do_reroll()
			JOY_BUTTON_X:
				for i in 5:
					if _cards[i].has_focus():
						_keep(i)


# --- Filling the page -----------------------------------------------------------------------------------------------------

func _fill(deal: bool) -> void:
	for i in 5:
		var c := _cards[i]
		if i >= shop.offers.size():
			c.visible = false
			continue
		var o := shop.offers[i]
		c.visible = true
		if not o.sold or c.id != o.id:
			c.show_thing(o.kind, o.id, shop.build())
		c.stamp = "sold" if o.sold else ""
		if o.sold:
			c._stamp_t = 9.0
		if deal and not o.kept:
			c.deal(0.06 + 0.07 * i)
	if deal:
		_crate.deal(0.42)
	_refresh()


## Prices, what can be afforded, and the numbers on the buttons.
func _refresh() -> void:
	if shop == null or shop.build() == null:
		return
	var cash := shop.money()
	for i in mini(5, shop.offers.size()):
		var o := shop.offers[i]
		var c := _cards[i]
		c.price = o.price
		c.broke = cash < o.price
		c.kept = o.kept
		c.disabled = false
	var n := int(Game.run.crates.get(shop.slot, 0))
	_crate.kind = "crate"
	_crate.id = "crate"
	_crate.title = "Somebody's crate" if n == 0 else ("Crate you found" if n == 1 else "Crates you found")
	_crate.line = shop.crate_words()
	_crate.does = "Nobody knows what is inside. " + shop.crate_words()
	_crate.more = "Every one you buy makes the next dearer, all evening. After this one: $%d." % shop.crate_price(1) if n == 0 else "Finding them does not make the ones you buy any dearer."
	_crate.joke = "Unclaimed since 1996. The owner is not coming. We checked."
	_crate.tag = "" if n == 0 else ("OPEN IT" if n == 1 else "OPEN ONE OF %d" % n)
	_crate.price = shop.crate_price() if n == 0 else 0
	_crate.broke = n == 0 and cash < shop.crate_price()
	var p := shop.reroll_price()
	_reroll.text = "OTHER THINGS   %s" % ("FREE" if p == 0 else "$%d" % p)
	_reroll.disabled = cash < p
	var r := shop.repair_price()
	var car := Game.cars.get_car(shop.slot)
	_repair.text = "NOTHING TO REPAIR" if r <= 0 or car == null else "REPAIR  +%d%s   $%d" % [ceili(car.full_hp() - car.hp), "" if car.dented() <= 0.0 else (", 1 DENT" if car.dents == 1 else ", %d DENTS" % car.dents), r]
	_repair.disabled = r <= 0 or cash < r or car == null
	for i in 4:
		_mounts[i].show_gun(shop.build(), i)
	if car:
		_health.hp = car.hp
		_health.most = car.max_hp()
		_health.full = car.full_hp()
		_health.dents = car.dents if car.dented() > 0.0 else 0
	_owned.build = shop.build()
	_owned.queue_redraw()
	_tip.hide_it()
	_head.cash_to = cash


func _look_at(i: int) -> void:
	if shop == null or _swap:
		return
	if i == 5:
		_info.show_words(_crate.title, _crate.does, _crate.joke, _crate.rarity, _crate.more)
	elif i < shop.offers.size():
		var c := _cards[i]
		_info.show_words(c.title, c.does if c.kind == "item" else c.line, c.joke, c.rarity, c.more, c.wasted)


# --- Buying ------------------------------------------------------------------------------------------------------------------

func _buy(i: int) -> void:
	if shop == null or i >= shop.offers.size() or _show.busy():
		return
	var o := shop.offers[i]
	var c := _cards[i]
	if o.sold:
		return
	if _swap:
		_cancel_swap()
		return
	if not shop.can_pay(o):
		c.refuse()
		Sfx.ui("cant_afford")
		Sfx.dale("shop_broke", 0, 25.0)
		_head.no()
		return
	if o.kind == "gun" and shop.place_for(o.id) < 0:
		_ask_swap(o, "card")
		return
	_pay(o, c, -1)


func _pay(o: Shop.Offer, c: ItemCard, at: int) -> void:
	var before := shop.build().guns.size()
	var to := shop.place_for(o.id) if o.kind == "gun" else -1
	if to < 0:
		to = at
	if not shop.buy(o, at):
		return
	Sfx.ui("buy")
	c.hit_stamp("sold")
	_landed(o.kind, o.id, to, c.get_global_rect().get_center())
	if o.rarity() >= Content.Rarity.LEGENDARY:
		Sfx.dale("buy_legendary", 1, 20.0)
	elif randf() < 0.35:
		Sfx.dale("buy_gun" if o.kind == "gun" else "buy_item", 0, 30.0)
	_fill(false)
	_owned.changed(shop.build())
	if before != shop.build().guns.size():
		Sfx.ui("lock", -6.0)


## Something new on the car: the gun drops onto its mount, everything else flies into it.
func _landed(kind: String, id: String, mount: int, from: Vector2) -> void:
	if kind == "gun":
		_bench.bolt_on(shop.build(), mount)
		if mount >= 0 and mount < shop.build().guns.size() and shop.build().guns[mount].mk > 1:
			Sfx.ui("level_up")
			_mounts[mount].bump = 1.0
	else:
		var f := Flier.new()
		f.pic = ItemCard.icon_for(id)
		f.from = from
		f.to = _bench.get_global_rect().get_center() + Vector2(0, 20)
		f.done = func() -> void:
			_bench.put_car(shop.build(), Game.cars.get_car(shop.slot).look)
			_bench.thump(0.6)
			Sfx.ui("upgrade_bolt", -2.0)
		add_child(f)


func _keep(i: int) -> void:
	if shop and i < shop.offers.size() and not shop.offers[i].sold:
		shop.offers[i].kept = not shop.offers[i].kept
		Sfx.ui("lock")
		_refresh()


func _card_input(e: InputEvent, i: int) -> void:
	if e is InputEventMouseButton and e.is_pressed() and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_RIGHT:
		_keep(i)


func _do_reroll() -> void:
	if shop == null or _show.busy() or _swap:
		return
	if shop.reroll():
		Sfx.ui("reroll")
		_fill(true)
		if shop.rerolls >= 3:
			Sfx.dale("reroll", 0, 45.0)
	else:
		Sfx.ui("cant_afford")
		_head.no()


func _do_repair() -> void:
	var car := Game.cars.get_car(shop.slot) if shop else null
	var beaten := car != null and car.dented() > 0.0
	if shop and shop.repair():
		Sfx.ui("dent_out" if beaten and Sfx.has("dent_out") else "jumpstart_done")
		_bench.thump(0.7)
		_refresh()


# --- Which gun comes off ----------------------------------------------------------------------------------------------------

func _ask_swap(o: Shop.Offer, from: String) -> void:
	_swap = o
	_swap_from = from
	_info.show_words("Which one comes off?", "Pick a gun below the bench to make room for the %s. Dale buys the old one." % Content.guns[o.id].name, "Four is the legal limit. It is not, but it sounds good.", o.rarity())
	for s in _mounts:
		s.wanted = true
	_mounts[mini(1, shop.build().guns.size() - 1)].grab_focus()
	Sfx.ui("ping", -8.0)


func _cancel_swap() -> void:
	if _swap and _swap_from == "crate":
		# No room was made: Dale takes it off your hands.
		Game.run.spend(shop.slot, -_swap.price)
		Sfx.ui("sell")
	_swap = null
	for s in _mounts:
		s.wanted = false
	_close_choice()
	_refresh()
	_cards[0].grab_focus()


func _mount_pressed(i: int) -> void:
	if shop == null or i >= shop.build().guns.size():
		return
	if _swap:
		var o := _swap
		var from := _swap_from
		_swap = null
		for s in _mounts:
			s.wanted = false
		if from == "card":
			_pay(o, _cards[shop.offers.find(o)], i)
		else:
			shop.give(o.kind, o.id, i)
			_landed(o.kind, o.id, i, _bench.get_global_rect().get_center())
			_fill(false)
		return
	_picked = i
	for c in _choice.get_children():
		_choice.remove_child(c)
		c.queue_free()
	if i > 0:
		_choice.add_child(Look.button("AIM THIS ONE", func() -> void:
			shop.promote(_picked)
			_close_choice()
			_bench.bolt_on(shop.build(), 0)
			Sfx.ui("servo_twitch")
			_refresh(), 22))
	if shop.build().guns.size() > 1:
		_choice.add_child(Look.button("SELL  $%d" % shop.build().sell_value(i), func() -> void:
			shop.sell(_picked)
			_close_choice()
			_bench.put_car(shop.build(), Game.cars.get_car(shop.slot).look)
			Sfx.ui("sell")
			_fill(false), 22))
	_choice.visible = _choice.get_child_count() > 0
	_choice.position = _mounts[i].position + Vector2(0, 108)
	if _choice.visible:
		(_choice.get_child(0) as Button).grab_focus()


func _close_choice() -> void:
	_choice.visible = false
	_picked = -1


# --- Crates ---------------------------------------------------------------------------------------------------------------------

func _crate_pressed() -> void:
	if shop == null or _show.busy() or _swap:
		return
	if int(Game.run.crates.get(shop.slot, 0)) <= 0:
		if not shop.buy_crate():
			_crate.refuse()
			Sfx.ui("cant_afford")
			_head.no()
			return
		Sfx.ui("buy")
	_show.start(shop.open_crate())
	_refresh()


## The crate's contents were accepted.
func took(o: Shop.Offer) -> void:
	_bench.take_crate_away()
	if o.kind == "gun" and shop.place_for(o.id) < 0:
		_ask_swap(o, "crate")
		return
	var to := shop.give(o.kind, o.id)
	_landed(o.kind, o.id, to, size * 0.5)
	_fill(false)
	_owned.changed(shop.build())
	_crate.grab_focus()


func scrapped(o: Shop.Offer) -> void:
	_bench.take_crate_away()
	Game.run.spend(shop.slot, -o.price)
	Sfx.ui("sell")
	_refresh()
	_crate.grab_focus()


# --- Every frame -----------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	var run := Game.run
	if run.phase == Run.P.SHOP and not _open and _unseen() and Net.now() > run.starts + Run.SHOP_OPENS and not Game.main.menu.visible:
		open()
	if not _open:
		return
	_in = minf(1.0, _in + dt * 3.4)
	var e := 1.0 - pow(1.0 - _in, 3.0)
	(_back.material as ShaderMaterial).set_shader_parameter("amount", e)
	_page.modulate.a = clampf(_in * 1.6, 0.0, 1.0)
	_page.position.y = (size.y - BASE.y * _page.scale.y) * 0.5 + (1.0 - e) * 160.0
	var said := run.ready_slots.has(Net.my_slot)
	var people := Net.humans()
	_ready_b.text = ("READY  %d / %d" % [run.ready_slots.size(), people] if said else "READY  [%s]" % Inputs.label(&"ready")) if people > 1 else "NEXT WAVE  [%s]" % Inputs.label(&"ready")
	if run.in_act() == Run.WAVES - 1 and people < 2:
		_ready_b.text = "WAKE HIM UP  [%s]" % Inputs.label(&"ready")
	_hint.text = ("A buy   X keep   Y other things   %s back to the car" if Inputs.using_pad else "Left click buys   Right click keeps it for next time   %s back to the car") % Inputs.label(&"team")
	if _swap == null and _info.words_t > 99.0 and _cards[0].has_focus():
		_look_at(0)


func _unseen() -> bool:
	var s: Shop = Game.run.shops.get(Net.my_slot)
	return s != null and (s != _seen_at or s.visit != _seen)


# --- Pieces ------------------------------------------------------------------------------------------------------------------------

## Something bought, on its way to the car.
class Flier extends Control:
	var pic: Texture2D
	var from := Vector2.ZERO
	var to := Vector2.ZERO
	var t := 0.0
	var done: Callable

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(dt: float) -> void:
		t += dt * 2.7
		if t >= 1.0:
			done.call()
			queue_free()
		queue_redraw()

	func _draw() -> void:
		if pic == null:
			return
		var k := t * t * (3.0 - 2.0 * t)
		var p := from.lerp(to, k) - Vector2(0, sin(k * PI) * 170.0) - global_position
		var side := lerpf(190.0, 84.0, k)
		draw_set_transform(p, t * 5.0, Vector2.ONE)
		draw_texture_rect(pic, Rect2(-Vector2(side, side) * 0.5, Vector2(side, side)), false)


class Header extends Control:
	var quote := ""
	var cash := 0.0
	var cash_to := 0
	var _no := 0.0
	var _bump := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func no() -> void:
		_no = 1.0

	func _process(dt: float) -> void:
		var was := roundi(cash)
		cash = lerpf(cash, cash_to, 1.0 - exp(-11.0 * dt))
		if absf(cash - cash_to) < 0.6:
			cash = cash_to
		if roundi(cash) != was:
			_bump = 1.0
		_bump = maxf(0.0, _bump - dt * 5.0)
		_no = maxf(0.0, _no - dt * 2.0)
		queue_redraw()

	func _draw() -> void:
		draw_string_outline(Look.big, Vector2(50, 86), "DALE'S HOBBY HOLE", HORIZONTAL_ALIGNMENT_LEFT, -1, 64, 10, Color(0, 0, 0, 0.6))
		draw_string(Look.big, Vector2(50, 86), "DALE'S HOBBY HOLE", HORIZONTAL_ALIGNMENT_LEFT, -1, 64, Look.PAPER)
		# His sign on the wall, until he opens his mouth.
		var words_ := Game.hud.words_now()
		if words_ == "":
			words_ = quote
		var qs := 25
		while qs > 15 and Look.hand.get_string_size(words_, HORIZONTAL_ALIGNMENT_LEFT, -1, qs).x > 840.0:
			qs -= 1
		var w := Look.hand.get_string_size(words_, HORIZONTAL_ALIGNMENT_LEFT, -1, qs).x + 46.0
		draw_set_transform(Vector2(552, 40), -0.012, Vector2.ONE)
		Look.draw_tape(self, Rect2(0, 0, w, 42))
		draw_string(Look.hand, Vector2(23, 30), words_, HORIZONTAL_ALIGNMENT_LEFT, -1, qs, Look.INK)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		Game.main.board_ui.shop_line(self, Vector2(556, 27), 900.0)
		var run := Game.run
		var left := run.left()
		var words := "$%d" % roundi(cash)
		var fs := roundi(66 * (1.0 + _bump * 0.08))
		var x := 1874.0 + sin(_no * 40.0) * 12.0 * _no
		var mw := Look.big.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		draw_string_outline(Look.big, Vector2(x - mw, 88), words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 10, Color(0, 0, 0, 0.6))
		draw_string(Look.big, Vector2(x - mw, 88), words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.RED if _no > 0.0 else Look.AMBER)
		if left < 1000.0:
			var secs := str(ceili(left))
			var tw := Look.big.get_string_size(secs, HORIZONTAL_ALIGNMENT_LEFT, -1, 66).x
			draw_string(Look.big, Vector2(1560 - tw, 88), secs, HORIZONTAL_ALIGNMENT_LEFT, -1, 66, Look.RED if left < 6.0 and fmod(left, 1.0) > 0.4 else Look.PAPER)


## How much of the car is left. Big, because it is what decides whether the money goes into a repair.
class HealthBar extends Control:
	var hp := 1.0
	var most := 1.0                    ## What it can have as it is now...
	var full := 1.0                    ## ...and without the dents.
	var dents := 0
	var _shown := 0.0
	var _ghost := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(dt: float) -> void:
		var want := clampf(hp / maxf(full, 1.0), 0.0, 1.0)
		_shown = lerpf(_shown, want, 1.0 - exp(-9.0 * dt))
		_ghost = want if want > _ghost else lerpf(_ghost, want, 1.0 - exp(-3.0 * dt))
		queue_redraw()

	func _draw() -> void:
		var col := Look.RED.lerp(Look.AMBER, clampf(_shown * 2.0 - 0.25, 0.0, 1.0)).lerp(Look.GREEN, clampf(_shown * 2.0 - 1.0, 0.0, 1.0))
		draw_rect(Rect2(Vector2.ZERO, size).grow(4.0), Color(0, 0, 0, 0.72))
		draw_rect(Rect2(Vector2.ZERO, size), Color(1, 1, 1, 0.09))
		if _shown < 0.35:
			draw_rect(Rect2(Vector2.ZERO, size), Color(Look.RED, 0.12 + 0.10 * sin(Time.get_ticks_msec() * 0.006)))
		draw_rect(Rect2(0, 0, size.x * _ghost, size.y), Color(1, 1, 1, 0.22))
		draw_rect(Rect2(0, 0, size.x * _shown, size.y), col.darkened(0.12))
		draw_rect(Rect2(0, 0, size.x * _shown, 5.0), col.lightened(0.3))
		if dents > 0:
			var good := size.x * most / maxf(full, 1.0)
			Look.hatch(self, 1.0, Rect2(good, 0, size.x - good, size.y), Color(Look.RED, 0.75))
		for i in range(1, 10):
			draw_rect(Rect2(size.x * i / 10.0 - 1.0, 0, 2.0, size.y), Color(0, 0, 0, 0.28))
		_say("HEALTH" if dents == 0 else ("HEALTH, 1 DENT" if dents == 1 else "HEALTH, %d DENTS" % dents), 16.0, 27, 0)
		_say("%d / %d" % [ceili(hp), roundi(most)], size.x - 16.0, 33, 2)

	func _say(words: String, x: float, fs: int, align: int) -> void:
		var f := Look.big
		if align == 2:
			x -= f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var p := Vector2(x, size.y * 0.5 + fs * 0.36)
		draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 9, Color(0, 0, 0, 0.8))
		draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.PAPER)


class MountSlot extends Button:
	const NAMES: Array[String] = ["ROOF, YOU AIM", "LEFT", "RIGHT", "BACK"]
	var index := 0
	var gun := ""
	var mk := 1
	var wanted := false
	var bump := 0.0
	var _t := 0.0

	func _init() -> void:
		flat = true
		for k: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
			add_theme_stylebox_override(k, StyleBoxEmpty.new())
		mouse_entered.connect(grab_focus)
		focus_entered.connect(func() -> void: Sfx.ui("ui_hover"))

	func show_gun(b: Build, i: int) -> void:
		gun = b.guns[i].id if i < b.guns.size() else ""
		mk = b.guns[i].mk if i < b.guns.size() else 1
		queue_redraw()

	func _process(dt: float) -> void:
		_t += dt
		bump = maxf(0.0, bump - dt * 2.0)
		if wanted or bump > 0.0 or has_focus():
			queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var on := has_focus()
		draw_rect(r, Color(0.07, 0.062, 0.052, 0.92))
		if gun == "":
			draw_rect(r.grow(-1.0), Color(1, 1, 1, 0.07), false, 2.0)
			draw_string(Look.bold, Vector2(12, 24), NAMES[index], HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Look.DIM)
			draw_string(Look.semi, Vector2(12, 62), "empty", HORIZONTAL_ALIGNMENT_LEFT, -1, 23, Color(1, 1, 1, 0.2))
			return
		var g := Content.guns[gun]
		var col: Color = Content.RARITY_COLOURS[g.rarity]
		draw_rect(Rect2(0, 0, 5, size.y), col)
		var pic := ItemCard.icon_for(gun)
		if pic:
			draw_texture_rect(pic, Rect2(size.x - 92, 12, 88, 88), false, Color(1, 1, 1, 0.95))
		draw_string(Look.bold, Vector2(14, 24), NAMES[index], HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Look.DIM)
		draw_multiline_string(Look.bold, Vector2(14, 48), g.name, HORIZONTAL_ALIGNMENT_LEFT, size.x - 98.0, 21, 2, Look.PAPER)
		for i in Build.MAX_MK:
			draw_rect(Rect2(14 + i * 18, size.y - 17, 14, 8), (Look.GREEN if i < mk else Color(1, 1, 1, 0.13)).lerp(Color.WHITE, bump if i == mk - 1 else 0.0))
		if on or wanted:
			var k := 1.0 if on else 0.35 + 0.3 * sin(_t * 7.0)
			draw_rect(r.grow(-1.5), Color(Look.RED if wanted else Look.AMBER, k), false, 3.0)
		if bump > 0.0:
			draw_rect(r, Color(1, 1, 1, bump * 0.5))


## What the finger is on: name, what it does, and what Dale has to say about it.
class InfoPanel extends Control:
	var head := ""
	var text := ""
	var joke := ""
	var more := ""                     ## What another one of these would do.
	var bad := false
	var rarity := 0
	var words_t := 100.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func show_words(a: String, b: String, c: String, r: int, another := "", useless := false) -> void:
		head = a
		text = b
		joke = c
		more = another
		bad = useless
		rarity = r
		words_t = 0.0
		queue_redraw()

	func _process(dt: float) -> void:
		words_t += dt

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.045, 0.038, 0.85))
		draw_rect(Rect2(0, 0, 5, size.y), Content.RARITY_COLOURS[rarity])
		draw_string(Look.big, Vector2(24, 42), head.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 31, Look.PAPER)
		var y := 72.0
		draw_multiline_string(Look.semi, Vector2(24, y), text, HORIZONTAL_ALIGNMENT_LEFT, size.x - 44.0, 23, 2, Color(0.86, 0.83, 0.75))
		if more != "":
			y += Look.semi.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, size.x - 44.0, 23, 2).y + 5.0
			draw_multiline_string(Look.bold, Vector2(24, y), more, HORIZONTAL_ALIGNMENT_LEFT, size.x - 44.0, 22, 2, Look.RED if bad else Look.GREEN)
		draw_string(Look.hand, Vector2(24, size.y - 11), joke, HORIZONTAL_ALIGNMENT_LEFT, size.x - 40.0, 19, Look.TAPE)


## What something you already have does. Floats above it for as long as the mouse, or the stick, is on it.
class Tip extends Control:
	const WIDE := 540.0
	const STATS: Dictionary[String, String] = {
		"HEALTH": "What you can take before the battery dies. It does not come back by itself: medkits, repairs and friends.",
		"DAMAGE": "Everything you shoot, blow up or set on fire. 100% is an ordinary car.",
		"FIRE RATE": "How fast all your guns shoot. 100% is an ordinary car.",
		"CRITS": "How often a hit counts double. Above 100%, it counts more than double.",
		"SPEED": "Top speed without nitro. 100% is an ordinary car.",
		"ARMOUR": "How much of every hit does not reach you. It stops at 65%.",
		"BATTERY": "How much nitro you can carry. Batteries on the ground and drifting fill it up.",
		"CASH": "What a coin is worth to you. 100% is an ordinary car.",
		"LUCK": "A little more of the rare stuff on the counter and in crates."}

	var _pic: Texture2D
	var _head := ""
	var _sub := ""
	var _col := Look.PAPER
	var _mark := -1                    ## Rarity, or -1 for things without one.
	var _made := Element.NONE
	var _lines: Array[Array] = []      ## [words, font, size, colour, height]
	var _over := Rect2()
	var _t := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		visible = false
		z_index = 5

	func hide_it() -> void:
		visible = false

	func show_owned(p: OwnedPanel, what: String, over: Rect2) -> void:
		_made = Element.NONE
		if STATS.has(what):
			_pic = null
			_head = what
			_sub = ""
			for n in p.numbers(p.build):
				if n[0] == what:
					_sub = str(n[1])
			_col = Look.PAPER
			_mark = -1
			_lines = [[STATS[what], Look.semi, 23, Look.PAPER]]
			_lay(over)
			return
		var it := Content.items[what]
		var n := p.build.count(what)
		_pic = ItemCard.icon_for(what)
		_head = it.name
		_mark = it.rarity
		_col = Content.RARITY_COLOURS[it.rarity]
		_sub = Content.RARITY_NAMES[it.rarity] + ("   you have %d" % n if n > 1 else "")
		_lines = [[Content.words(it.text), Look.semi, 24, Look.PAPER]]
		if n > 1:
			var sum := Build.together(what, n)
			if sum != "":
				_lines.append(["%s together: %s." % ["Both" if n == 2 else "All %d" % n, sum], Look.bold, 23, Look.GREEN])
		_lines.append([Build.again(what, n).replace("With this one:", "With another one:"), Look.semi, 20, Look.DIM if Build.wasted(what, n) else Look.AMBER])
		_lines.append([it.joke, Look.hand, 19, Look.TAPE])
		_lay(over)

	## What a car can do that no other can.
	func show_special(s: Content.Gun, over: Rect2) -> void:
		_pic = ItemCard.icon_for(s.id)
		_head = s.name
		_mark = -1
		_made = s.element
		_col = Look.AMBER
		_sub = "Special   %s" % Inputs.label(&"special")
		_lines = [[s.what, Look.semi, 24, Look.PAPER], [_sums(s), Look.bold, 23, Look.GREEN],
			["Ready again after %d seconds." % roundi(s.cooldown), Look.semi, 21, Look.AMBER], [s.blurb, Look.hand, 19, Look.TAPE]]
		_lay(over)

	## The same numbers Arsenal.do_special works with.
	static func _sums(s: Content.Gun) -> String:
		match s.id:
			"special_rockets":
				return "%d rockets, %d damage each, to everybody within %s of where one lands." % [s.count, s.dmg, Units.far(s.aoe)]
			"special_blades":
				return "About %d damage a second to everybody within %s." % [roundi(s.dmg * 3.4), Units.far(s.aoe * 0.75)]
			"special_stomper", "special_subwoofer":
				return "%d damage to everybody within %s." % [s.dmg, Units.far(s.aoe)]
			"special_freezer":
				return "%d damage, reaches %s, frozen for 3 seconds. Big ones thaw after 1.5." % [s.dmg, Units.far(s.aoe)]
			"special_coffin":
				return "%d damage. Pulls from %s around, flies up to %s." % [s.dmg, Units.far(s.aoe), Units.far(60.0)]
		return ""

	func show_gun(b: Build, i: int, over: Rect2) -> void:
		var m := b.guns[i]
		var g := m.def()
		_pic = ItemCard.icon_for(m.id)
		_head = g.name
		_mark = g.rarity
		_made = g.element
		_col = Content.RARITY_COLOURS[g.rarity]
		_sub = "%s   Mk %s" % [Content.RARITY_NAMES[g.rarity], ItemCard.ROMAN[m.mk]]
		_lines = [["%s %s" % [ItemCard.WHAT.get(g.kind, "Shoots things."), "You aim this one." if i == 0 else "It aims by itself: half the damage, half the fire rate."], Look.semi, 24, Look.PAPER]]
		if g.kind != "hole":
			_lines.append(["%d damage a second%s, reaches %s." % [b.per_second(i), ItemCard._each(g, m.mk), Units.far(g.range_m)], Look.bold, 23, Look.GREEN])
		_lines.append(["Mk III: " + g.mk3, Look.semi, 21, Look.PAPER if m.mk >= 3 else Look.DIM])
		_lines.append(["Mk V: " + g.mk5, Look.semi, 21, Look.PAPER if m.mk >= 5 else Look.DIM])
		if m.mk < Build.MAX_MK:
			_lines.append(["Buy another one to make it Mk %s%s." % [ItemCard.ROMAN[m.mk + 1], "" if g.kind == "hole" else ": %d damage a second" % b.worth(m.id, m.mk + 1, i == 0)], Look.semi, 20, Look.AMBER])
		_lines.append([g.blurb, Look.hand, 19, Look.TAPE])
		_lay(over)

	func _lay(over: Rect2) -> void:
		_over = over
		var h := 84.0 if _sub != "" else 56.0
		if _pic:
			h = maxf(h, 100.0)
		for l in _lines:
			var tall := (l[1] as Font).get_multiline_string_size(l[0], HORIZONTAL_ALIGNMENT_LEFT, WIDE - 40.0, l[2]).y
			l.append(tall)
			h += tall + 7.0
		size = Vector2(WIDE, h + 10.0)
		position.x = clampf(over.get_center().x - WIDE * 0.5, 20.0, BASE.x - WIDE - 20.0)
		position.y = over.position.y - size.y - 14.0
		if position.y < 8.0:
			position.y = over.end.y + 14.0
		_t = 0.0
		visible = true
		queue_redraw()

	func _process(dt: float) -> void:
		if visible and _t < 1.0:
			_t = minf(1.0, _t + dt * 9.0)
			modulate.a = _t

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(Rect2(r.position + Vector2(7, 9), r.size), Color(0, 0, 0, 0.45))
		draw_rect(r, Color(0.055, 0.05, 0.043, 0.985))
		draw_rect(r, Color(_col, 0.75), false, 2.0)
		draw_rect(Rect2(0, 0, 6, size.y), _col)
		# The finger that points at what it is about.
		var x := clampf(_over.get_center().x - position.x, 22.0, WIDE - 22.0)
		var below := position.y > _over.position.y
		var y := 0.0 if below else size.y
		var to := -12.0 if below else 12.0
		draw_colored_polygon(PackedVector2Array([Vector2(x - 11, y), Vector2(x + 11, y), Vector2(x, y + to)]), _col)
		var left := 24.0
		if _pic:
			draw_texture_rect(_pic, Rect2(16, 10, 84, 84), false)
			left = 112.0
		var fs := 30
		while fs > 18 and Look.big.get_string_size(_head.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > WIDE - left - 16.0:
			fs -= 1
		draw_string(Look.big, Vector2(left, 45), _head.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.PAPER)
		if _sub != "":
			var sx := left
			if _mark >= 0:
				Look.draw_mark(self, _mark, Vector2(left + 8, 68), 15.0, _col)
				sx += 24.0
			draw_string(Look.bold, Vector2(sx, 75), _sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, _col)
		if _made != Element.NONE:
			var says := Element.title(_made)
			var ex := WIDE - 20.0 - Look.bold.get_string_size(says, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
			draw_string(Look.bold, Vector2(ex, 75), says, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Look.PAPER)
			Look.draw_element(self, _made, Vector2(ex - 15.0, 67.5), 21.0, Element.colour(_made))
		var at := 100.0 if _pic else (84.0 if _sub != "" else 56.0)
		for l in _lines:
			var f: Font = l[1]
			draw_multiline_string(f, Vector2(24, at + f.get_ascent(l[2])), l[0], HORIZONTAL_ALIGNMENT_LEFT, WIDE - 40.0, l[2], -1, l[3])
			at += float(l[4]) + 7.0


## Everything else you own, and the numbers it adds up to. Point at any of it to read what it does.
class OwnedPanel extends Control:
	signal pointed(what: String, r: Rect2)
	signal left

	const STATS_N := 9

	var build: Build
	var _old: Dictionary[String, String] = {}
	var _new_t: Dictionary[String, float] = {}
	var _spots: Array[Array] = []          ## [rect, id or name of a number]
	var _at := -1

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		focus_mode = Control.FOCUS_ALL
		mouse_exited.connect(func() -> void: _point(-1))
		focus_entered.connect(func() -> void:
			if _at < 0:
				_point(mini(STATS_N, _spots.size() - 1)))
		focus_exited.connect(func() -> void: _point(-1))

	func _point(i: int) -> void:
		if i == _at:
			return
		_at = i
		queue_redraw()
		if i < 0 or i >= _spots.size():
			left.emit()
			return
		Sfx.ui("ui_hover")
		pointed.emit(_spots[i][1], _spots[i][0])

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseMotion:
			var hit := -1
			for i in _spots.size():
				# Later ones lie on top when there are so many that they overlap.
				if (_spots[i][0] as Rect2).has_point((e as InputEventMouseMotion).position):
					hit = i
			_point(hit)
		elif has_focus() and (e.is_action_pressed(&"ui_left", true) or e.is_action_pressed(&"ui_right", true)):
			var to := _at + (1 if e.is_action_pressed(&"ui_right", true) else -1)
			if to >= 0 and to < _spots.size():
				accept_event()
				_point(to)

	func numbers(b: Build) -> Array[Array]:
		return [["HEALTH", "%d" % roundi(b.max_hp)], ["DAMAGE", "%d%%" % roundi(b.dmg * 100.0)], ["FIRE RATE", "%d%%" % roundi(b.rate * 100.0)], ["CRITS", "%d%%" % roundi(b.crit * 100.0)],
			["SPEED", "%d%%" % roundi(b.speed * 100.0)], ["ARMOUR", "%d%%" % roundi(b.armour * 100.0)], ["BATTERY", "%d" % roundi(b.battery)], ["CASH", "%d%%" % roundi(b.cash * 100.0)], ["LUCK", "%d%%" % roundi(b.fx("luck") * 100.0)]]

	func changed(b: Build) -> void:
		for n in numbers(b):
			if _old.get(n[0], n[1]) != n[1]:
				_new_t[n[0]] = 2.5
			_old[n[0]] = n[1]
		queue_redraw()

	func _process(dt: float) -> void:
		for k: String in _new_t.keys():
			_new_t[k] -= dt
			if _new_t[k] <= 0.0:
				_new_t.erase(k)
			queue_redraw()

	func _draw() -> void:
		if build == null:
			return
		var list := numbers(build)
		var w := size.x / list.size()
		_spots.clear()
		for i in list.size():
			_spots.append([Rect2(i * w - 4, 0, w - 4, 46), str(list[i][0])])
			if i == _at:
				draw_rect(_spots[i][0], Color(1, 1, 1, 0.10))
			if not _old.has(list[i][0]):
				_old[list[i][0]] = list[i][1]
			var hot := clampf(_new_t.get(list[i][0], 0.0), 0.0, 1.0)
			var c := Look.PAPER.lerp(Look.GREEN, hot)
			draw_string(Look.semi, Vector2(i * w + 2, 17), list[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Look.DIM)
			draw_string(Look.bold, Vector2(i * w + 2, 42), list[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(26 + 4 * hot), c)
		var x := 0.0
		var ids := build.items.keys()
		ids.reverse()
		var step := minf(46.0, (size.x - 44.0) / maxf(ids.size() - 1, 1.0))
		for id: String in ids:
			var pic := ItemCard.icon_for(id)
			_spots.append([Rect2(x, 47, maxf(step, 42.0), 46), id])
			var on := _at == _spots.size() - 1
			if on:
				draw_rect(Rect2(x - 2, 47, 46, 46), Color(1, 1, 1, 0.14))
				draw_rect(Rect2(x - 2, 47, 46, 46), Content.RARITY_COLOURS[Content.items[id].rarity], false, 2.0)
			if pic:
				draw_texture_rect(pic, Rect2(x - 3, 46, 48, 48) if on else Rect2(x, 49, 42, 42), false)
			var n: int = build.items[id]
			if n > 1:
				draw_string_outline(Look.bold, Vector2(x + 24, 91), "x%d" % n, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 6, Color.BLACK)
				draw_string(Look.bold, Vector2(x + 24, 91), "x%d" % n, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Look.PAPER)
			x += step
		if ids.is_empty():
			draw_string(Look.semi, Vector2(2, 78), "No items yet.", HORIZONTAL_ALIGNMENT_LEFT, -1, 21, Color(1, 1, 1, 0.25))


## Opening a crate: it lands, it rattles, light climbs through the colours, and then you know.
class CrateShow extends Control:
	const DRUM := 2.2
	const LANDS := 0.40
	var ui: ShopUi
	var offer: Shop.Offer
	var t := -1.0
	var _step := 0
	var _open := false
	var _card := ItemCard.new()
	var _rays := ColorRect.new()
	var _keep: Button
	var _scrap: Button
	var _white := 0.0

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		visible = false
		var m := ShaderMaterial.new()
		m.shader = preload("res://vfx/rays.gdshader")
		_rays.material = m
		_rays.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_rays)
		_card.disabled = true
		_card.focus_mode = Control.FOCUS_NONE
		_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_card)
		_keep = Look.button("BOLT IT ON", func() -> void: _end(true), 34)
		_scrap = Look.button("", func() -> void: _end(false), 28)
		for b: Button in [_keep, _scrap]:
			b.alignment = HORIZONTAL_ALIGNMENT_CENTER
			add_child(b)

	func busy() -> bool:
		return t >= 0.0

	func start(o: Shop.Offer) -> void:
		if o == null:
			return
		offer = o
		t = 0.0
		_step = 0
		_open = false
		visible = true
		_card.visible = false
		_rays.visible = false
		_keep.visible = false
		_scrap.visible = false
		ui._bench.put_crate(o.rarity() >= Content.Rarity.LEGENDARY)

	func stop() -> void:
		t = -1.0
		offer = null
		visible = false

	## The clock ran out in the middle of it: you keep what was inside.
	func finish_now() -> void:
		if offer == null:
			return
		var o := offer
		stop()
		ui._bench.take_crate_away()
		if o.kind == "gun" and ui.shop.place_for(o.id) < 0:
			Game.run.spend(ui.shop.slot, -o.price)
		else:
			ui.shop.give(o.kind, o.id)

	func back() -> void:
		if _open:
			_end(true)
		else:
			t = maxf(t, LANDS + DRUM)

	func _end(take: bool) -> void:
		if offer == null or not _open:
			return
		var o := offer
		stop()
		if take:
			ui.took(o)
		else:
			ui.scrapped(o)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.is_pressed() and not _open and t > 0.6:
			back()

	func _process(dt: float) -> void:
		if t < 0.0 or offer == null:
			return
		var was := t
		t += dt
		_white = maxf(0.0, _white - dt * 2.6)
		var mid := size * 0.5
		if was < LANDS and t >= LANDS:
			Sfx.ui("crate_open_drum")
		var r := int(offer.rarity())
		if not _open and t > LANDS:
			# Every step up is one more reason to hope.
			var k := (t - LANDS) / DRUM
			var want := mini(int(k * (r + 1.0)), r)
			if want > _step:
				_step = want
				Sfx.ui("crate_tick", 0.0, 0.8 + 0.22 * _step)
			var c: Color = Content.RARITY_COLOURS[_step]
			ui._bench.crate_colour(c, (3.0 + 11.0 * k * k) * randf_range(0.7, 1.15))
			if k >= 1.0:
				_reveal(r)
		if _open:
			var s := t - LANDS - DRUM
			var grow := 1.0 - pow(1.0 - clampf(s * 3.2, 0.0, 1.0), 3.0)
			var big := 1.45 * ui._page.scale.x
			_card.size = Vector2(ItemCard.W, ItemCard.H) * big
			_card.pivot_offset = _card.size * 0.5
			_card.position = mid - _card.size * 0.5 + Vector2(0, (1.0 - grow) * 260.0 - 50.0 * ui._page.scale.x)
			_card.scale = Vector2.ONE * (0.15 + 0.85 * grow) * (1.0 + 0.10 * maxf(0.0, 1.0 - s * 3.0))
			var side := size.y * (1.15 + 0.12 * r)
			_rays.size = Vector2(side, side)
			_rays.position = mid - _rays.size * 0.5 - Vector2(0, 50)
			var m := _rays.material as ShaderMaterial
			m.set_shader_parameter("t", s)
			m.set_shader_parameter("power", (0.35 + 0.17 * r) * grow * (0.85 + 0.15 * sin(s * 5.0)))
			var y := mid.y + _card.size.y * 0.5 - 24.0 * ui._page.scale.x
			for b: Array in [[_keep, -330.0, 330.0], [_scrap, 20.0, 310.0]]:
				var bt: Button = b[0]
				bt.visible = s > 0.55
				bt.size = Vector2(float(b[2]), 66)
				bt.position = Vector2(mid.x + float(b[1]), y)
			if s > 0.55 and s - dt <= 0.55:
				_keep.grab_focus()
		queue_redraw()

	func _reveal(r: int) -> void:
		_open = true
		_white = 0.35 + 0.13 * r
		var c: Color = Content.RARITY_COLOURS[r]
		ui._bench.crate_burst(c, 0.4 + 0.25 * r)
		(_rays.material as ShaderMaterial).set_shader_parameter("col", c)
		_rays.visible = true
		_card.show_thing(offer.kind, offer.id, ui.shop.build())
		_card.stamp = ""
		_card.price = -1
		_card._deal = 1.0
		_card._flash = 1.0
		_card.visible = true
		_keep.text = "BOLT IT ON" if offer.kind == "gun" else "KEEP IT"
		_scrap.text = "SELL IT   $%d" % offer.price
		Sfx.ui(["reveal_common", "reveal_uncommon", "reveal_rare", "reveal_epic", "reveal_legendary", "reveal_legendary"][r])
		if r >= Content.Rarity.LEGENDARY:
			Sfx.dale("legendary_drop", 2, 10.0)
		Inputs.rumble(0.4, 0.5 + 0.1 * r, 0.25)

	func _draw() -> void:
		var k := clampf(t * 3.0, 0.0, 1.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.01, 0.008, 0.006, (0.72 if _open else 0.0) * k))
		if _white > 0.0 and Settings.on("access/flashes"):
			draw_rect(Rect2(Vector2.ZERO, size), Color(1.0, 0.95, 0.85, _white))
