class_name Menu
extends Control
## Title, lobby, joining, settings, pause and results. One screen at a time; Escape or B always goes one step back.

enum V { NONE, MAIN, JOIN, WAIT, LOBBY, SETTINGS, PAUSE, OVER, CREDITS, RULES }

var view := V.NONE
var _back := V.NONE
var _shade := ColorRect.new()
var _root := MarginContainer.new()
var _left := VBoxContainer.new()
var _right := VBoxContainer.new()
var _note := Label.new()
var _note_t := 0.0
var _seats: VBoxContainer
var _start: Button
var _code: Label
var _how: Label
var _code_t := 0.0
var _games: VBoxContainer
var _games_t := 0.0
var _car_box: VBoxContainer
var _tab := "video"
var _page: ScrollContainer                 ## The settings of that tab.
var _start_at := ""                        ## Name of the button that gets the focus next. Empty: the first one.
var _listening: StringName = &""
var _listening_pad := false
var _ready_on := false
var _askers: Dictionary[int, bool] = {}   ## Guests who would like to go back to the lobby.
var _asked: Label
var _rules_line: Label                 ## What the host has changed about health and damage. Everybody can read it.
var _level: LevelBox                   ## How hard, in the lobby.
var _tip := ShopUi.Tip.new()           ## What the special of a car does.
var _tip_t := 0.0                      ## Seconds until it goes away by itself.
var _ask: Button
var _behind: Control                       ## What a page has besides its buttons.


func _init() -> void:
	name = "Menu"
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.color = Color(0.02, 0.016, 0.012, 0.62)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shade)
	var g := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.colors = PackedColorArray([Color(0.02, 0.016, 0.012, 0.86), Color(0.02, 0.016, 0.012, 0.55), Color(0.02, 0.016, 0.012, 0.0)])
	gr.offsets = PackedFloat32Array([0.0, 0.32, 0.62])
	g.gradient = gr
	var side := TextureRect.new()
	side.texture = g
	side.name = "Side"
	side.set_anchors_preset(Control.PRESET_FULL_RECT)
	side.stretch_mode = TextureRect.STRETCH_SCALE
	side.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	side.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(side)
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for m: Array in [["margin_left", 110], ["margin_right", 90], ["margin_top", 70], ["margin_bottom", 60]]:
		_root.add_theme_constant_override(m[0], m[1])
	add_child(_root)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(row)
	_left.custom_minimum_size.x = 620
	_left.alignment = BoxContainer.ALIGNMENT_CENTER
	_left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(_left)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(gap)
	_right.custom_minimum_size.x = 520
	_right.alignment = BoxContainer.ALIGNMENT_END
	_right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(_right)
	_note.add_theme_font_override("font", Look.hand)
	_note.add_theme_font_size_override("font_size", 26)
	_note.add_theme_color_override("font_color", Look.AMBER)
	_note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_note.offset_left = 110
	_note.offset_right = 1290
	_note.offset_bottom = -28
	_note.offset_top = -28
	_note.grow_vertical = Control.GROW_DIRECTION_BEGIN
	add_child(_note)
	# People can only sit down together with the same version: it has to be somewhere they can read it out to each other.
	var ver := Look.label("version " + App.version, 20, Look.DIM)
	ver.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	ver.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ver.grow_vertical = Control.GROW_DIRECTION_BEGIN
	ver.offset_right = -90
	ver.offset_bottom = -22
	add_child(ver)
	add_child(_tip)
	visible = false


func _ready() -> void:
	Net.lobby_changed.connect(_on_lobby)
	Net.joined.connect(func() -> void:
		if view == V.WAIT:
			_ready_on = false
			open(V.LOBBY))
	Net.join_failed.connect(func(why: String) -> void:
		open(V.JOIN)
		say(why))
	Net.address_known.connect(func() -> void: _fill_code())
	Net.join_progress.connect(func(text: String) -> void:
		if view == V.WAIT and _how:
			_how.text = text)
	Net.player_joined.connect(func(slot: int) -> void:
		if view == V.LOBBY and Net.players.has(slot):
			Sfx.ui("vote_cast"))


## One line of handwriting at the bottom: what went wrong, what was copied.
func say(text: String) -> void:
	_note.text = text
	_note_t = maxf(7.0, text.length() * 0.11)


func _empty(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


func close() -> void:
	open(V.NONE)


func open(v: V) -> void:
	if v == V.SETTINGS or v == V.CREDITS:
		_back = view
	view = v
	_listening = &""
	_empty(_left)
	_empty(_right)
	_seats = null
	_start = null
	_code = null
	_how = null
	_games = null
	_car_box = null
	_asked = null
	_ask = null
	if _behind:
		_behind.queue_free()
		_behind = null
	_rules_line = null
	_tip.hide_it()
	if v == V.NONE or v == V.LOBBY or v == V.MAIN:
		_askers.clear()
	visible = v != V.NONE
	var in_game: bool = Game.run.phase != Run.P.IDLE
	_shade.visible = in_game and (v != V.OVER or not Game.main.finale.on)
	(get_node("Side") as CanvasItem).visible = not in_game or v == V.SETTINGS
	if v != V.JOIN:
		Net.stop_listening()
	match v:
		V.MAIN: _main()
		V.JOIN: _join()
		V.WAIT: _wait()
		V.LOBBY: _lobby()
		V.SETTINGS: _settings()
		V.PAUSE: _pause()
		V.OVER: _over()
		V.CREDITS: _credits()
		V.RULES: _rules()
	Game.main.menu_changed()
	Game.main.scenery()
	_focus_first.call_deferred()


func _focus_first() -> void:
	if not visible:
		return
	var at := _left.find_child(_start_at, true, false) as Button if _start_at != "" else null
	_start_at = ""
	if at:
		at.grab_focus()
		return
	for b in _left.find_children("*", "Button", true, false):
		var n := b as Button
		if n.is_visible_in_tree() and not n.disabled:
			n.grab_focus()
			return


func _process(dt: float) -> void:
	if _note_t > 0.0:
		_note_t -= dt
		_note.modulate.a = clampf(_note_t, 0.0, 1.0)
	if not visible:
		return
	if _tip_t > 0.0:
		_tip_t -= dt
		if _tip_t <= 0.0:
			_tip.hide_it()
	if view == V.JOIN and _games:
		_games_t -= dt
		if _games_t <= 0.0:
			_games_t = 0.6
			_fill_games()
	if view == V.LOBBY and _code:
		_code_t -= dt
		if _code_t <= 0.0:
			_code_t = 0.5
			_fill_code()


func _unhandled_input(e: InputEvent) -> void:
	if not visible or _listening != &"":
		return
	if e.is_action_pressed(&"ui_cancel") or e.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		back()
	elif view == V.SETTINGS and e is InputEventJoypadButton and e.is_pressed():
		var b := (e as InputEventJoypadButton).button_index
		var d := int(b == JOY_BUTTON_RIGHT_SHOULDER) - int(b == JOY_BUTTON_LEFT_SHOULDER)
		if d != 0:
			get_viewport().set_input_as_handled()
			var i := 0
			while str(TABS[i][0]) != _tab:
				i += 1
			_tab = TABS[posmod(i + d, TABS.size())][0]
			Sfx.ui("ui_click")
			_again("tab_" + _tab)


func back() -> void:
	Sfx.ui("ui_back")
	match view:
		V.JOIN:
			open(V.MAIN)
		V.WAIT:
			Net.leave()
			open(V.JOIN)
		V.LOBBY:
			Net.leave()
			open(V.MAIN)
		V.RULES:
			open(V.LOBBY)
		V.SETTINGS, V.CREDITS:
			Settings.save()
			open(_back)
		V.PAUSE:
			Game.main.resume()


# --- Pieces ------------------------------------------------------------------------------------------------------------------

func _heading(s: String, small := "", wide := 600.0) -> void:
	var l := Look.label(s, 74, Look.PAPER, Look.big)
	_left.add_child(l)
	if small != "":
		var t := Look.label(small, 27, Look.DIM)
		t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		t.custom_minimum_size.x = wide
		_left.add_child(t)
	_space(_left, 14)


func _space(to: Node, h: float) -> void:
	var c := Control.new()
	c.custom_minimum_size.y = h
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	to.add_child(c)


func _choice(s: String, action: Callable, hint := "", size_ := 34) -> Button:
	var b := Look.button(s, action, size_)
	b.custom_minimum_size = Vector2(470, 0)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.tooltip_text = hint
	_left.add_child(b)
	return b


# --- Title -------------------------------------------------------------------------------------------------------------------

func _main() -> void:
	_left.add_child(Logo.new())
	_left.add_child(Look.tape("not suitable for children, or for Keith", 27, -1.6))
	_space(_left, 22)
	_choice("PLAY ALONE", _solo)
	_choice("PLAY WITH BOTS", func() -> void:
		Net.host(false)
		for i in 3:
			Net.add_bot()
		open(V.LOBBY))
	_choice("HOST A TABLE", _host)
	_choice("JOIN A TABLE", func() -> void: open(V.JOIN))
	_space(_left, 10)
	_choice("SETTINGS", func() -> void: open(V.SETTINGS), "", 26)
	_choice("CREDITS", func() -> void: open(V.CREDITS), "", 26)
	_choice("QUIT", func() -> void: get_tree().quit(), "", 26)
	_car_panel(true)
	if Profile.recovered:
		say("Your save was damaged, so the copy from before was used.")


## A choice that cannot be taken back: the first press only asks whether that was meant.
func _choice_sure(s: String, words: String, action: Callable) -> void:
	var b := _choice(s, func() -> void: pass, "", 28)
	b.pressed.connect(func() -> void:
		if b.text == words:
			action.call()
			return
		b.text = words
		# The button's own clock: it stops when the button goes, and whoever is sure is gone before it rings.
		var t := b.create_tween()
		t.tween_interval(4.0)
		t.tween_property(b, "text", s, 0.0))


## The name, with what is left of the battery.
class Logo extends Control:
	var t := 0.0

	func _init() -> void:
		custom_minimum_size = Vector2(620, 296)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(dt: float) -> void:
		t += dt
		queue_redraw()

	func _draw() -> void:
		var f := Look.big
		for l: Array in [["DEAD", 128.0], ["BATTERIES", 282.0]]:
			draw_string(f, Vector2(6, float(l[1]) + 8), l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 158, Color(0, 0, 0, 0.55))
			draw_string(f, Vector2(0, l[1]), l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 158, Look.PAPER)
		var x := f.get_string_size("DEAD", HORIZONTAL_ALIGNMENT_LEFT, -1, 158).x + 34.0
		var end := f.get_string_size("BATTERIES", HORIZONTAL_ALIGNMENT_LEFT, -1, 158).x
		var r := Rect2(x, 24, end - x - 22.0, 104)
		draw_rect(Rect2(r.position + Vector2(6, 8), r.size), Color(0, 0, 0, 0.5), false, 12.0)
		draw_rect(r.grow(-6.0), Color(0.03, 0.026, 0.022, 0.85))
		draw_rect(r.grow(-6.0), Look.PAPER, false, 12.0)
		draw_rect(Rect2(r.end.x, r.position.y + 30.0, 20.0, r.size.y - 60.0), Look.PAPER)
		if fmod(t, 1.1) < 0.72:
			var w := (r.size.x - 50.0) / 5.0
			draw_rect(Rect2(r.position + Vector2(21, 21), Vector2(w, r.size.y - 42.0)), Look.RED)


func _solo() -> void:
	Net.host(false)
	Game.run.start(0)


func _host() -> void:
	var err := Net.host(true)
	if err != OK:
		err = Net.host(true, Net.SPARE_PORT)
	if err != OK:
		say("Could not open the table: %s." % error_string(err))
		return
	open(V.LOBBY)


# --- Which car ----------------------------------------------------------------------------------------------------------------

func _car_panel(with_name: bool) -> void:
	var p := PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_SHRINK_END
	p.custom_minimum_size.x = 520
	_right.add_child(p)
	_car_box = VBoxContainer.new()
	p.add_child(_car_box)
	if with_name:
		var row := HBoxContainer.new()
		row.add_child(Look.label("Called", 24, Look.DIM))
		var e := LineEdit.new()
		e.text = str(Profile.data["name"])
		e.max_length = 20
		e.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		e.add_theme_font_size_override("font_size", 26)
		e.text_changed.connect(func(s: String) -> void:
			Profile.data["name"] = s.strip_edges() if s.strip_edges() != "" else Profile.random_name()
			Profile.save())
		row.add_child(e)
		_car_box.add_child(row)
		_space(_car_box, 4)
	_picker("Who", _next_person)
	var about := Look.label("", 23, Look.TAPE, Look.hand)
	about.name = "About"
	about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	about.custom_minimum_size.x = 440
	about.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_car_box.add_child(about)
	_space(_car_box, 2)
	_picker("Pick", _next_car)
	for n: Array in [["Kind", 24, Look.AMBER, Look.bold], ["Blurb", 24, Look.TAPE, Look.hand]]:
		var l := Look.label("", n[1], n[2], n[3])
		l.name = n[0]
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = 440
		_car_box.add_child(l)
	var chips := HBoxContainer.new()
	chips.name = "Chips"
	chips.add_theme_constant_override("separation", 8)
	for n: String in ["Special", "Gun"]:
		var c := Chip.new()
		c.name = n
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.pointed.connect(_tell_about.bind(n, 0.0))
		c.left.connect(_tip.hide_it)
		chips.add_child(c)
	_car_box.add_child(chips)
	var always := Look.label("", 24, Look.PAPER, Look.semi)
	always.name = "Always"
	always.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	always.custom_minimum_size.x = 440
	_car_box.add_child(always)
	var stats := StatBars.new()
	stats.name = "Stats"
	_car_box.add_child(stats)
	_fill_car()
	_fill_person()


## A name between two arrows.
func _picker(id: String, step: Callable) -> void:
	var pick := HBoxContainer.new()
	pick.name = id
	var prev := Look.button("<", func() -> void: step.call(-1), 34)
	var next := Look.button(">", func() -> void: step.call(1), 34)
	prev.name = "Prev"
	next.name = "Next"
	var title := Look.label("", 44, Look.PAPER, Look.big)
	title.name = "Name"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pick.add_child(prev)
	pick.add_child(title)
	pick.add_child(next)
	_car_box.add_child(pick)


## Who I am at this table: the host has the last word when somebody else came first.
func _me() -> String:
	var p := Net.me()
	return p.human if p else str(Profile.data["human"])


func _next_person(d: int) -> void:
	var ids := Content.human_ids()
	var i := ids.find(_me())
	for k in ids.size():
		i = posmod(i + d, ids.size())
		if not _taken(ids[i]):
			break
	Profile.data["human"] = ids[i]
	Profile.save()
	Net.update_me(_ready_on)
	_fill_person()
	Sfx.ui("ui_click")
	Game.main.scenery()
	Game.main.look_at_me("person")


## Bots get up for whoever wants their place. People don't.
func _taken(id: String) -> bool:
	for p: Net.Player in Net.players.values():
		if p.slot != Net.my_slot and p.human == id and not p.bot:
			return true
	return false


func _fill_person() -> void:
	if _car_box == null:
		return
	var id := _me() if Net.players.size() > 1 else str(Profile.data["human"])
	(_car_box.get_node("Who/Name") as Label).text = Content.human_name(id).to_upper()
	(_car_box.get_node("About") as Label).text = str((Content.HUMANS.get(id, ["", ""]) as Array)[1])


class StatBars extends Control:
	var def: Content.CarDef

	func _init() -> void:
		custom_minimum_size = Vector2(440, 132)

	func _draw() -> void:
		if def == null:
			return
		var rows: Array[Array] = [["Health", (def.hp - 60.0) / 140.0], ["Speed", (def.speed - 0.85) / 0.3], ["Pull", (def.accel - 0.8) / 0.45],
			["Air", (def.air - 0.7) / 0.7], ["Battery", (def.battery - 70.0) / 70.0]]
		for i in rows.size():
			var y := i * 26.0
			draw_string(Look.semi, Vector2(0, y + 19), rows[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 21, Look.DIM)
			for k in 10:
				var on := float(rows[i][1]) * 10.0 > k or k == 0
				draw_rect(Rect2(96 + k * 34.0, y + 7, 30, 11), Look.GREEN if on else Color(1, 1, 1, 0.09))


## A thing the car comes with. Point at it and it says what it does.
class Chip extends Button:
	signal pointed
	signal left

	var what := ""                       ## Its picture has the same name.
	var kind := ""
	var title := ""

	func _init() -> void:
		custom_minimum_size = Vector2(0, 74)
		mouse_entered.connect(func() -> void: pointed.emit())
		focus_entered.connect(func() -> void: pointed.emit())
		pressed.connect(func() -> void: pointed.emit())
		mouse_exited.connect(func() -> void: left.emit())
		focus_exited.connect(func() -> void: left.emit())

	func show_what(id: String, kind_: String) -> void:
		what = id
		kind = kind_
		title = Content.guns[id].name if Content.guns.has(id) else id
		queue_redraw()

	func _draw() -> void:
		var hot := is_hovered() or has_focus()
		var pic := ItemCard.icon_for(what)
		var x := 14.0
		if pic:
			draw_texture_rect(pic, Rect2(6, 5, 64, 64), false)
			x = 78.0
		draw_string(Look.bold, Vector2(x, 27), kind, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Look.INK if hot else Look.AMBER)
		var fs := 27
		while fs > 17 and Look.big.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > size.x - x - 10.0:
			fs -= 1
		draw_string(Look.big, Vector2(x, 58), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.INK if hot else Look.PAPER)


## The same kind of note the shop has for everything you own, above the panel, where nothing else is.
func _tell_about(which: String, secs := 0.0) -> void:
	if _car_box == null:
		return
	var d := Content.cars[str(Profile.data["car"])]
	var chip := _car_box.get_node("Chips/" + which) as Chip
	var panel := (_car_box.get_parent() as Control).get_global_rect()
	var over := Rect2(chip.get_global_rect().position.x, panel.position.y, chip.size.x, panel.size.y)
	if which == "Special":
		_tip.show_special(Content.guns[d.special], over)
	else:
		_tip.show_gun(Build.start(d.id), 0, over)
	_tip_t = secs


func _next_car(d: int) -> void:
	var ids := Content.car_ids()
	var i := posmod(ids.find(str(Profile.data["car"])) + d, ids.size())
	Profile.data["car"] = ids[i]
	Profile.save()
	Net.update_me(_ready_on)
	_fill_car()
	Sfx.ui("car_place_on_table", -6.0)
	Game.main.scenery()
	Game.main.look_at_me("car")
	# The words on the panel may have changed how tall it is.
	await get_tree().process_frame
	_tell_about("Special", 9.0)


func _fill_car() -> void:
	if _car_box == null:
		return
	var d := Content.cars[str(Profile.data["car"])]
	(_car_box.get_node("Pick/Name") as Label).text = d.name.to_upper()
	(_car_box.get_node("Kind") as Label).text = d.kind.to_upper()
	(_car_box.get_node("Blurb") as Label).text = d.blurb
	(_car_box.get_node("Chips/Special") as Chip).show_what(d.special, "SPECIAL")
	(_car_box.get_node("Chips/Gun") as Chip).show_what(d.gun, "STARTS WITH")
	(_car_box.get_node("Always") as Label).text = "Always: " + Content.words(d.passive)
	var s := _car_box.get_node("Stats") as StatBars
	s.def = d
	s.queue_redraw()


# --- Lobby ----------------------------------------------------------------------------------------------------------------------

func _lobby() -> void:
	_ready_on = false
	var host := Net.is_host()
	var alone := not Net.online and Net.players.size() < 2
	_heading("THE TABLE" if Net.online else ("JUST YOU" if alone else "YOU AND THE BOTS"),
		"Send your friends the code. Bots can take empty chairs." if Net.online and host else
		("Pick your car on the right, then say when you are ready. The host starts." if Net.online else
		("Pick your car on the right. Bots are free, if you want company." if alone else "They are not very good, but they turn up. Pick your car on the right.")))
	if Net.online and host:
		var row := HBoxContainer.new()
		_code = Look.label("", 60, Look.GREEN, Look.big)
		row.add_child(_code)
		var copy := Look.button("COPY", _copy_code, 24)
		copy.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(copy)
		_left.add_child(row)
		_how = Look.label("", 23, Look.DIM)
		_how.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_how.custom_minimum_size = Vector2(600, 62)
		_left.add_child(_how)
		_fill_code()
	_seats = VBoxContainer.new()
	_seats.add_theme_constant_override("separation", 3)
	_seats.custom_minimum_size.x = 600
	_left.add_child(_seats)
	_add_rules_line()
	_space(_left, 2 if Net.online else 8)
	if host:
		_start = _choice("START", func() -> void: Game.run.start(0), "", 40)
		var bots := HBoxContainer.new()
		bots.add_child(Look.button("ADD A BOT", func() -> void:
			if Net.add_bot() < 0:
				say("No chairs left."), 26))
		bots.add_child(Look.button("LOSE A BOT", func() -> void:
			var s := Net.players.keys()
			s.sort()
			s.reverse()
			for k: int in s:
				if Net.players[k].bot:
					Net.remove_player(k)
					return, 26))
		var rules := Look.button("HOUSE RULES", func() -> void: open(V.RULES), 26)
		rules.name = "HouseRules"
		bots.add_child(rules)
		_left.add_child(bots)
	else:
		_start = _choice("READY", func() -> void:
			_ready_on = not _ready_on
			Net.update_me(_ready_on), "", 40)
	_choice("LEAVE", back, "", 26)
	_level = LevelBox.new(host)
	_right.add_child(_level)
	_space(_right, 10)
	_car_panel(false)
	_on_lobby()


## Somebody who has got all the way, and how.
class Medal extends Control:
	var which := 0

	func _init(w: int) -> void:
		which = w
		custom_minimum_size = Vector2(18, 32)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		Look.draw_medal(self, which, size * 0.5, 27.0)


## Nothing to read as long as everything is as it comes out of the box.
func _add_rules_line() -> void:
	_rules_line = Look.label("", 24, Look.AMBER, Look.bold)
	_rules_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_rules_line.custom_minimum_size.x = 600
	_left.add_child(_rules_line)
	_fill_rules()


func _fill_rules() -> void:
	if _rules_line:
		_rules_line.text = "House rules: %s." % HouseRules.in_words()
		_rules_line.visible = HouseRules.in_words() != ""


## Host: how much everybody can take and how hard everybody hits.
func _rules() -> void:
	_heading("HOUSE RULES", "For everybody at this table, until you change them back. Good for finding out how hard is hard enough.")
	var p := PanelContainer.new()
	p.custom_minimum_size.x = 640
	_left.add_child(p)
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 10)
	p.add_child(list)
	for k: String in HouseRules.WHAT:
		var row := _row(list, HouseRules.WHAT[k][0], HouseRules.WHAT[k][1])
		var l := Look.label("", 28, Look.PAPER, Look.bold)
		l.custom_minimum_size.x = 110
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var paint := func() -> void:
			l.text = "%d%%" % HouseRules.percent(k)
			l.add_theme_color_override("font_color", Look.PAPER if HouseRules.percent(k) == 100 else Look.AMBER)
		var step := func(d: int) -> void:
			HouseRules.turn(k, d)
			Net.tell_lobby()
			paint.call()
		var less := Look.button("<", step.bind(-1), 26)
		less.name = "Less_" + k
		var more := Look.button(">", step.bind(1), 26)
		more.name = "More_" + k
		row.add_child(less)
		row.add_child(l)
		row.add_child(more)
		paint.call()
	_space(_left, 8)
	_choice("DONE", back)
	_choice("ALL BACK TO 100%", func() -> void:
		HouseRules.reset()
		Net.tell_lobby()
		open(V.RULES), "", 26)
	_car_panel(false)


func _copy_code() -> void:
	var c := Net.code()
	if c == "":
		say("Not ready yet. Give it a moment.")
		return
	DisplayServer.clipboard_set(c)
	say("Copied. Now send it to somebody you trust with a vehicle.")


func _fill_code() -> void:
	if _code == null or _how == null:
		return
	var c := Net.code()
	_code.text = c if c != "" else "....."
	_code.add_theme_color_override("font_color", Look.GREEN if c != "" and Net.door_ready() else Look.DIM)
	var works := "Works from anywhere: they choose JOIN A TABLE and type this in, nothing else. On your own network they see your table in the list."
	match Net.door:
		"asking":
			_how.text = "Finding out how the rest of the world can reach you..."
		"open":
			_how.text = works
		"note", "hard":
			if not Net.door_ready():
				_how.text = "Nearly there. Putting up a sign so that your friends can find you..." if Net.door_secs < 12.0 else \
					"Nobody can see the sign that shows friends the way, so for now this only works if your router lets people in. Still trying. More in readme.txt."
			elif Net.door == "note":
				_how.text = works
			else:
				_how.text = "Works from most places, but your router is a difficult one. If a friend can't get in, let them host and join them instead."
		_:
			_how.text = "This computer does not seem to be on the internet. The code works on your own network."


func _on_lobby() -> void:
	if view != V.LOBBY or _seats == null:
		return
	Game.main.scenery()
	_fill_person()
	_fill_rules()
	if is_instance_valid(_level):
		_level.fill()
	_empty(_seats)
	var waiting := 0
	for i in Net.MAX_PLAYERS:
		var row := HBoxContainer.new()
		row.custom_minimum_size.y = 36
		var chip := ColorRect.new()
		chip.custom_minimum_size = Vector2(10, 32)
		var p: Net.Player = Net.players.get(i)
		chip.color = Net.colour(i) if p else Color(1, 1, 1, 0.07)
		row.add_child(chip)
		if p:
			var n := Look.label(p.name, 27, Look.PAPER if not p.bot else Look.DIM, Look.bold)
			n.custom_minimum_size.x = 230
			n.clip_text = true
			if p.medal > 0:
				n.custom_minimum_size.x = 204
				row.add_child(Medal.new(p.medal))
			row.add_child(n)
			var c := Look.label(Content.cars[p.car].name if Content.cars.has(p.car) else p.car, 24, Look.DIM)
			c.custom_minimum_size.x = 160
			row.add_child(c)
			var host_ := p.peer == 1 and not p.bot
			var st := "bot" if p.bot else ("host" if host_ else ("ready" if p.ready else "not ready"))
			row.add_child(Look.label(st, 24, Look.GREEN if p.ready or host_ else (Look.DIM if p.bot else Look.AMBER)))
			if not p.bot and not host_ and p.ping_ms > 0:
				row.add_child(Look.label("%d ms" % p.ping_ms, 20, Look.DIM))
			if not p.bot and not host_ and not p.ready:
				waiting += 1
			if Net.is_host() and i != Net.my_slot and not p.bot:
				row.add_child(Look.button("x", func() -> void: Net.remove_player(i), 18))
		else:
			row.add_child(Look.label("empty chair", 24, Color(1, 1, 1, 0.18)))
		_seats.add_child(row)
	if _start:
		if Net.is_host():
			_start.text = "START" if waiting == 0 else "START ANYWAY"
		else:
			_start.text = "NOT READY AFTER ALL" if _ready_on else "READY"


# --- Joining ----------------------------------------------------------------------------------------------------------------------

func _join() -> void:
	Net.leave()
	_heading("JOIN A TABLE", "Type or paste the code your friend sent you. That is all it takes. An address works too, if you like doing things the hard way.")
	var last := Net.last_table()
	if not last.is_empty():
		var again := func() -> void: _connect_to(str(last["ip"]), int(last["port"]), bool(last["code"]))
		_choice("BACK TO THE LAST TABLE", again, "If the same evening is still going, your car, your guns and your money wait for you.", 30)
		_space(_left, 6)
	var row := HBoxContainer.new()
	var e := LineEdit.new()
	e.placeholder_text = "ABCDE-FGHJK"
	e.custom_minimum_size.x = 380
	e.add_theme_font_size_override("font_size", 40)
	e.name = "Code"
	row.add_child(e)
	var go := func() -> void: _try_join(e.text)
	e.text_submitted.connect(func(_s: String) -> void: go.call())
	row.add_child(Look.button("JOIN", go, 34))
	row.add_child(Look.button("PASTE", func() -> void:
		e.text = DisplayServer.clipboard_get().strip_edges().left(40)
		_try_join(e.text), 24))
	_left.add_child(row)
	_space(_left, 18)
	_left.add_child(Look.label("ON YOUR NETWORK", 26, Look.AMBER, Look.bold))
	_games = VBoxContainer.new()
	_games.custom_minimum_size = Vector2(600, 220)
	_left.add_child(_games)
	_choice("BACK", back, "", 26)
	_car_panel(true)
	Net.start_listening()
	_games_t = 0.0
	if last.is_empty():
		e.grab_focus.call_deferred()


func _try_join(text: String) -> void:
	var a := Net.from_code(text)
	if a.is_empty():
		say("That is not a code. It has ten characters, like ABCDE-FGHJK.")
		return
	_connect_to(str(a["ip"]), int(a["port"]), not a.has("typed"))


func _connect_to(ip: String, port: int, by_code := false) -> void:
	open(V.WAIT)
	var err := Net.call_up(ip, port, by_code)
	if err != OK:
		open(V.JOIN)
		say("Could not try: %s." % error_string(err))


func _fill_games() -> void:
	var had := {}
	for b in _games.get_children():
		had[str(b.name)] = b
	var n := 0
	for k: String in Net.found_games:
		var g := Net.found_games[k]
		var id := "G" + k.validate_node_name().replace(".", "_")
		var same := str(g["v"]) == App.version
		var text := "%s's table   %d of %d%s" % [g["name"], int(g["n"]), Net.MAX_PLAYERS, "" if same else "   (version %s)" % g["v"]]
		if had.has(id):
			(had[id] as Button).text = text
			had.erase(id)
		else:
			var b := Look.button(text, func() -> void: _connect_to(str(g["ip"]), int(g["port"])), 28)
			b.name = id
			_games.add_child(b)
		n += 1
	for k: String in had:
		if k != "Nobody" or n > 0:
			(had[k] as Node).queue_free()
	if n == 0 and not _games.has_node("Nobody"):
		var l := Look.label("Nobody is hosting. Typical.", 24, Look.DIM)
		l.name = "Nobody"
		_games.add_child(l)


func _wait() -> void:
	_heading("KNOCKING", "")
	_how = Look.label("Asking for a chair...", 26, Look.PAPER)
	_how.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_how.custom_minimum_size = Vector2(600, 70)
	_left.add_child(_how)
	_choice("NEVER MIND", back, "", 28)


# --- Pause and results --------------------------------------------------------------------------------------------------------------

func _pause() -> void:
	_heading("PAUSED" if not Net.online else "MENU", "" if not Net.online else "The others are still driving. So is whatever is behind you.")
	_choice("CARRY ON", func() -> void: Game.main.resume())
	_choice("SETTINGS", func() -> void: open(V.SETTINGS))
	if Net.online and Net.is_host():
		_choice("COPY THE JOIN CODE", func() -> void:
			_copy_code()
			if Net.code() != "":
				say("Copied. People can sit down in the middle of a run."))
	if Net.is_host():
		var many := Net.humans() > 1
		_choice_sure("BACK TO THE LOBBY", "END THIS RUN FOR EVERYBODY?" if many else "END THIS RUN?", func() -> void: Game.run.to_lobby())
		_choice_sure("LEAVE THE TABLE", "SEND EVERYBODY HOME?" if many else "END THIS RUN?", func() -> void: Game.main.go_home(""))
	else:
		_choice("LEAVE THE TABLE", func() -> void: Game.main.go_home(""), "", 28)
	var l := Difficulty.at()
	_left.add_child(Look.label("%s.  %s" % [l.name, "1 spare left" if Game.run.spares == 1 else ("%d spares left" % Game.run.spares if Game.run.spares > 0 else "No spares")], 24, LevelBox.COLOURS[Difficulty.now], Look.bold))
	_add_rules_line()
	_right.add_child(Look.label("KEYS", 26, Look.AMBER, Look.bold))
	_right.add_child(Coach.List.new())
	var st := Sticky.notice()
	if st:
		_right.add_child(st)
	Sticky.look()


## 1 minute and 22 seconds.
static func _in_words(secs: int) -> String:
	var parts: Array[String] = []
	for p: Array in [[secs / 3600, "hour"], [secs / 60 % 60, "minute"], [secs % 60, "second"]]:
		if int(p[0]) > 0:
			parts.append("%d %s%s" % [p[0], p[1], "" if int(p[0]) == 1 else "s"])
	return "no time at all" if parts.is_empty() else (parts[0] if parts.size() == 1 else ", ".join(parts.slice(0, -1)) + " and " + parts[-1])


func _over() -> void:
	var r := Game.run
	var took := _in_words(int(r.lasted))
	var big := str(Content.ACTS[r.act]["boss_name"])
	if r.won:
		_heading(r.won_title()[0], "%s is face down in the car park. That took %s." % [big, took], 800.0)
	elif r.boss_left >= 0.0:
		_heading("DEAD BATTERIES", "%s had %d%% left. You lasted %s." % [big, ceili(r.boss_left * 100.0), took], 800.0)
	else:
		_heading("DEAD BATTERIES", "%s. You lasted %s." % [Career.place(r.reached), took], 800.0)
	_left.add_child(RunStrip.new())
	# Everybody's numbers lie on the right, the people stand in the middle, and the buttons are under them.
	_behind = OverPage.new()
	add_child(_behind)
	move_child(_behind, _root.get_index())
	_add_rules_line()
	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_left.add_child(gap)
	if WonBox.deserved():
		_left.add_child(WonBox.new())
		_space(_left, 4)
	elif not r.won and Autopsy.worth_it():
		_left.add_child(Autopsy.new())
		_space(_left, 4)
	if Net.is_host():
		if r.won:
			_choice("KEEP GOING", func() -> void: Game.run.go_on(), "", 40)
			_left.add_child(Look.label("Same table, same cars, worse company." if (r.stage + 1) % Content.ACTS_BUILT == 0 else "Next up: %s." % Content.ACTS[r.act + 1]["name"], 24, Look.DIM))
		_choice("AGAIN FROM THE START" if r.won else "AGAIN, SAME CARS", func() -> void: Game.run.start(0), "", 28 if r.won else 40)
		_choice("BACK TO THE LOBBY", func() -> void: Game.run.to_lobby(), "", 34)
		_asked = Look.label("", 24, Look.AMBER)
		_left.add_child(_asked)
		_fill_asked()
	else:
		var l := Look.label("The host decides: another round, or back to the lobby for other cars.", 26, Look.AMBER)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = 470
		l.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		_left.add_child(l)
		_ask = _choice("I WANT ANOTHER CAR", func() -> void:
			_ask.disabled = true
			_ask.text = "THE HOST KNOWS"
			Game.run.ask_for_lobby(), "", 34)
	_choice("LEAVE THE TABLE", func() -> void: Game.main.go_home(""), "", 28)


## Host: somebody would like another car.
func wants_lobby(slot: int) -> void:
	if not _askers.has(slot):
		_askers[slot] = true
		Sfx.ui("ping")
	_fill_asked()


func _fill_asked() -> void:
	if _asked == null:
		return
	var names: Array[String] = []
	for s: int in _askers:
		if Net.players.has(s):
			names.append(Net.players[s].name)
	_asked.visible = not names.is_empty()
	_asked.text = "%s would like another car." % " and ".join(names)


func _credits() -> void:
	_heading("CREDITS", "Everybody who did not run fast enough.")
	var s := ScrollContainer.new()
	s.custom_minimum_size = Vector2(900, 620)
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var l := Look.label(FileAccess.get_file_as_string("res://credits.txt"), 23, Look.PAPER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 860
	s.add_child(l)
	_left.add_child(s)
	_choice("BACK", back, "", 26)


# --- Settings -----------------------------------------------------------------------------------------------------------------------------

const TABS: Array[Array] = [["video", "PICTURE"], ["audio", "SOUND"], ["game", "DRIVING"], ["access", "COMFORT"], ["keys", "CONTROLS"]]


## The same page once more, with the focus and the list where they were.
func _again(start_at: String, down := 0) -> void:
	var keep := _back
	_start_at = start_at
	open(V.SETTINGS)
	_back = keep
	if down > 0:
		await get_tree().process_frame
		await get_tree().process_frame
		if is_instance_valid(_page):
			_page.scroll_vertical = down


func _settings() -> void:
	var tabs := HBoxContainer.new()
	for t in TABS:
		var b := Look.button(t[1], func() -> void:
			_tab = t[0]
			_again("tab_" + _tab), 28)
		b.name = "tab_" + str(t[0])
		b.toggle_mode = true
		b.button_pressed = _tab == str(t[0])
		tabs.add_child(b)
	if Inputs.using_pad:
		tabs.add_child(Look.label("   LB   RB", 22, Look.DIM))
	_left.add_child(tabs)
	if _start_at == "":
		_start_at = "tab_" + _tab
	_space(_left, 6)
	var p := PanelContainer.new()
	_left.add_child(p)
	var s := ScrollContainer.new()
	s.custom_minimum_size = Vector2(960, 700)
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.follow_focus = true
	_page = s
	p.add_child(s)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 4)
	s.add_child(list)
	if _tab == "keys":
		_keys(list)
	else:
		for k: String in Settings.SPEC:
			if k.begins_with(_tab + "/"):
				_setting(list, k)
	var foot := HBoxContainer.new()
	foot.add_child(Look.button("BACK", back, 28))
	foot.add_child(Look.button("PUT EVERYTHING HERE BACK", func() -> void:
		if _tab == "keys":
			Inputs.reset_bindings()
		else:
			Settings.reset(_tab)
		_again("tab_" + _tab), 24))
	_left.add_child(foot)


func _row(list: VBoxContainer, label: String, hint: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.custom_minimum_size.y = 50
	var names := VBoxContainer.new()
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.alignment = BoxContainer.ALIGNMENT_CENTER
	names.add_theme_constant_override("separation", -4)
	names.add_child(Look.label(label, 26))
	if hint != "":
		names.add_child(Look.label(hint, 19, Look.DIM))
	row.add_child(names)
	list.add_child(row)
	return row


func _setting(list: VBoxContainer, k: String) -> void:
	var sp: Array = Settings.SPEC[k]
	var row := _row(list, sp[1], sp[4])
	match str(sp[2]):
		"bool":
			var b := Look.button("", func() -> void: pass, 24)
			var paint := func() -> void:
				b.text = "ON" if Settings.on(k) else "OFF"
			b.custom_minimum_size.x = 260
			b.alignment = HORIZONTAL_ALIGNMENT_CENTER
			b.pressed.connect(func() -> void:
				Settings.put(k, not Settings.on(k))
				paint.call())
			paint.call()
			row.add_child(b)
		"choice":
			var opts: Array = sp[3]
			var l := Look.label("", 24, Look.PAPER, Look.bold)
			l.custom_minimum_size.x = 220
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			var paint := func() -> void: l.text = str(opts[Settings.num(k)])
			var step := func(d: int) -> void:
				Settings.put(k, posmod(Settings.num(k) + d, opts.size()))
				paint.call()
			row.add_child(Look.button("<", step.bind(-1), 24))
			row.add_child(l)
			row.add_child(Look.button(">", step.bind(1), 24))
			var on_change := func(ch: String) -> void:
				if ch == k:
					paint.call()
			Settings.changed.connect(on_change)
			# The page goes, the settings stay: without this every visit leaves somebody listening for a label that is gone.
			l.tree_exiting.connect(func() -> void: Settings.changed.disconnect(on_change))
			paint.call()
		"range":
			var r: Array = sp[3]
			var sl := HSlider.new()
			sl.min_value = r[0]
			sl.max_value = r[1]
			sl.step = r[2]
			sl.value = Settings.num(k)
			sl.custom_minimum_size.x = 260
			sl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			var l := Look.label("%d%s" % [Settings.num(k), r[3]], 24, Look.PAPER, Look.bold)
			l.custom_minimum_size.x = 80
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			sl.value_changed.connect(func(v: float) -> void:
				Settings.put(k, int(v))
				l.text = "%d%s" % [int(v), r[3]]
				Sfx.ui("ui_hover"))
			row.add_child(sl)
			row.add_child(l)


func _keys(list: VBoxContainer) -> void:
	list.add_child(Look.label("Pick one, then press what it should be. Escape leaves it alone.", 22, Look.DIM))
	var st := Sticky.notice()
	if st:
		list.add_child(st)
	Sticky.look()
	list.add_child(Look.label("DRIVING", 24, Look.AMBER, Look.bold))
	for a: StringName in Inputs.DEFS:
		if a in Inputs.HIDDEN:
			continue
		if a == Inputs.FISTS[0]:
			_space(list, 12)
			list.add_child(Look.label("FISTS", 24, Look.AMBER, Look.bold))
		var twice: Array[String] = []
		for pad: bool in [false, true]:
			var other := Inputs.clash(a, pad)
			if other != &"" and not twice.has(str(Inputs.DEFS[other][0])):
				twice.append(str(Inputs.DEFS[other][0]))
		var row := _row(list, Inputs.DEFS[a][0], "Same key as: " + ", ".join(twice) if not twice.is_empty() else "")
		for pad: bool in [false, true]:
			var b := Look.button("", func() -> void: pass, 24)
			b.name = "key_%s_%d" % [a, int(pad)]
			b.custom_minimum_size.x = 190
			b.alignment = HORIZONTAL_ALIGNMENT_CENTER
			b.text = _key_name(a, pad)
			b.pressed.connect(func() -> void:
				_listening = a
				_listening_pad = pad
				b.text = "...")
			row.add_child(b)


func _key_name(a: StringName, pad: bool) -> String:
	var was := Inputs.using_pad
	Inputs.using_pad = pad
	var s := Inputs.label(a)
	Inputs.using_pad = was
	return s if s != "" else "-"


func _input(e: InputEvent) -> void:
	if _listening == &"" or not visible:
		return
	if e is InputEventMouseMotion or (e is InputEventJoypadMotion and absf((e as InputEventJoypadMotion).axis_value) < 0.6):
		return
	if not e.is_pressed() and not e is InputEventJoypadMotion:
		return
	get_viewport().set_input_as_handled()
	var is_pad := e is InputEventJoypadButton or e is InputEventJoypadMotion
	var stop := e is InputEventKey and (e as InputEventKey).keycode == KEY_ESCAPE
	if not stop:
		if is_pad != _listening_pad:
			return
		Inputs.rebind(_listening, Inputs.encode(e), is_pad)
		Sfx.ui("lock")
	var at := "key_%s_%d" % [_listening, int(_listening_pad)]
	_listening = &""
	_again(at, _page.scroll_vertical)
