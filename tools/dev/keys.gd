extends Node
## The key settings, with simulated presses: does a new key stick, does the list stay where it was, are double keys pointed out?
##   GODOT_ARGS=--headless tools/dev/run.sh tools/dev/keys.gd --by-hand
## GUARDS core/inputs.gd core/settings.gd ui/menu.gd :: -t 180 --by-hand

var _bad := 0


func _ready() -> void:
	await get_tree().create_timer(1.0).timeout
	var m := Game.main.menu
	Inputs.reset_bindings()
	m._tab = "keys"
	m.open(Menu.V.SETTINGS)
	await _wait(0.4)
	_say("focus starts on the tab", _focus() == "tab_keys", _focus())
	m._page.scroll_vertical = 5000
	await _wait(0.1)
	var down := m._page.scroll_vertical
	_say("the fist keys need scrolling", down > 100, str(down))
	await _pick(m, "key_headbutt_0")
	await _key(KEY_G)
	_say("G is the headbutt now", str(Inputs.binds[&"headbutt"][0]) == "G", str(Inputs.binds[&"headbutt"]))
	_say("the list stayed where it was", absi(m._page.scroll_vertical - down) < 4, "%d, was %d" % [m._page.scroll_vertical, down])
	_say("the focus too", _focus() == "key_headbutt_0", _focus())
	await _pick(m, "key_kick_0")
	await _key(KEY_G)
	_say("two fist keys on G are pointed out", _texts(m).has("Same key as: Kick") and _texts(m).has("Same key as: Headbutt"), "")
	await _pick(m, "key_kick_0")
	await _key(KEY_ESCAPE)
	_say("Escape leaves it alone", str(Inputs.binds[&"kick"][0]) == "G" and m.view == Menu.V.SETTINGS, str(Inputs.binds[&"kick"]))
	await _pad(JOY_BUTTON_RIGHT_SHOULDER)
	_say("RB turns the page", m._tab == "video" and _focus() == "tab_video", m._tab + " " + _focus())
	await _pad(JOY_BUTTON_LEFT_SHOULDER)
	_say("LB turns it back", m._tab == "keys" and _focus() == "tab_keys", m._tab + " " + _focus())
	await _pick(m, "key_kick_1")
	await _pad(JOY_BUTTON_Y)
	_say("Y kicks on the gamepad", str(Inputs.binds[&"kick"][1]) == "b3", str(Inputs.binds[&"kick"]))
	Inputs.reset_bindings()
	var twins := 0
	for a: StringName in Inputs.DEFS:
		if a not in Inputs.HIDDEN and (Inputs.clash(a, false) != &"" or Inputs.clash(a, true) != &""):
			twins += 1
			print("   double by default: %s with %s / %s" % [a, Inputs.clash(a, false), Inputs.clash(a, true)])
	_say("nothing is double from the start", twins == 0, str(twins))
	print("ALL GOOD" if _bad == 0 else "%d BAD" % _bad)
	get_tree().quit(1 if _bad else 0)


func _say(what: String, good: bool, more: String) -> void:
	print("%s %s  %s" % ["ok  " if good else "BAD ", what, more])
	_bad += 0 if good else 1


func _wait(secs: float) -> void:
	await get_tree().create_timer(secs).timeout


func _focus() -> String:
	var f := get_viewport().gui_get_focus_owner()
	return str(f.name) if f else ""


func _pick(m: Menu, which: String) -> void:
	var b := m.find_child(which, true, false) as Button
	b.pressed.emit()
	await _wait(0.1)


func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = down
		Input.parse_input_event(e)
		await _wait(0.1)
	await _wait(0.2)


func _pad(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		Input.parse_input_event(e)
		await _wait(0.1)
	await _wait(0.2)


func _texts(m: Menu) -> Array[String]:
	var out: Array[String] = []
	for l: Label in m.find_children("*", "Label", true, false):
		out.append(l.text)
	return out
