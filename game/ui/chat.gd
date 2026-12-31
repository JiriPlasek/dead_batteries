class_name Chat
extends Control
## A line to type on and the last few things people said.

var lines: Array[Dictionary] = []
var box := LineEdit.new()
var _quiet := ""                       ## Who has not been heard for a while.

const QUIET := 4.0


func _init() -> void:
	name = "Chat"
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = Look.theme()
	box.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	box.offset_left = 46
	box.offset_top = -330
	box.offset_right = 646
	box.offset_bottom = -284
	box.max_length = 140
	box.placeholder_text = "Say something you will regret"
	box.add_theme_font_size_override("font_size", 26)
	box.visible = false
	box.text_submitted.connect(func(s: String) -> void:
		Net.say(s)
		_shut())
	add_child(box)


func _ready() -> void:
	Net.chat_line.connect(func(slot: int, text: String) -> void:
		_add(Net.players[slot].name if Net.players.has(slot) else "?", Net.colour(slot), text)
		Sfx.ui("ping", -8.0))
	Net.player_joined.connect(func(slot: int) -> void:
		if Net.players.has(slot) and not Net.players[slot].bot:
			_add("", Look.AMBER, "%s sat down." % Net.players[slot].name))
	Net.player_left.connect(func(_slot: int, who: String) -> void: _add("", Look.AMBER, "%s left the table." % who))


func _add(who: String, col: Color, text: String) -> void:
	lines.append({"who": who, "col": col, "text": text, "t": 9.0})
	while lines.size() > 7:
		lines.pop_front()


func typing() -> bool:
	return box.visible


func _shut() -> void:
	box.visible = false
	box.release_focus()
	Game.main.menu_changed()


func _input(e: InputEvent) -> void:
	if box.visible:
		if e is InputEventKey and e.is_pressed() and (e as InputEventKey).keycode == KEY_ESCAPE:
			get_viewport().set_input_as_handled()
			_shut()
		return
	if e.is_action_pressed(&"chat") and Net.online and Net.active and (Game.run.phase != Run.P.IDLE or Game.main.menu.view == Menu.V.LOBBY):
		# In the lobby Enter also presses buttons.
		if Game.main.menu.visible and get_viewport().gui_get_focus_owner() is Button:
			return
		get_viewport().set_input_as_handled()
		box.text = ""
		box.visible = true
		box.grab_focus()
		Game.main.menu_changed()


func _process(dt: float) -> void:
	var quiet := ", ".join(Net.silent(QUIET))
	if quiet != _quiet:
		_quiet = quiet
		queue_redraw()
	if lines.is_empty():
		return
	for i in range(lines.size() - 1, -1, -1):
		lines[i]["t"] = float(lines[i]["t"]) - dt
		if float(lines[i]["t"]) <= 0.0:
			lines.remove_at(i)
	queue_redraw()


func _draw() -> void:
	if _quiet != "":
		var words := "Nothing heard from %s. Waiting..." % _quiet
		var w := Look.semi.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x
		var at := Vector2((size.x - w) * 0.5, 210.0)
		draw_rect(Rect2(at + Vector2(-20, -32), Vector2(w + 40, 46)), Color(0, 0, 0, 0.7))
		draw_string(Look.semi, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Look.AMBER)
	var y := size.y - 350.0
	for i in range(lines.size() - 1, -1, -1):
		var l := lines[i]
		var a := clampf(float(l["t"]), 0.0, 1.0)
		var x := 46.0
		var who := str(l["who"])
		if who != "":
			draw_string_outline(Look.bold, Vector2(x, y), who, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, 7, Color(0, 0, 0, 0.75 * a))
			draw_string(Look.bold, Vector2(x, y), who, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(l["col"] as Color, a))
			x += Look.bold.get_string_size(who, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x + 12.0
		draw_string_outline(Look.semi, Vector2(x, y), l["text"], HORIZONTAL_ALIGNMENT_LEFT, 700, 24, 7, Color(0, 0, 0, 0.75 * a))
		draw_string(Look.semi, Vector2(x, y), l["text"], HORIZONTAL_ALIGNMENT_LEFT, 700, 24, Color(Look.PAPER, a) if who != "" else Color(Look.AMBER, a))
		y -= 30.0
