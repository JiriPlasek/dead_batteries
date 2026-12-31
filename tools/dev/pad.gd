extends Node
## What somebody with a controller sees at the start of a run: the drawing of it with every button's job.
##   tools/dev/run.sh -t 90 tools/dev/pad.gd --by-hand
const OUT := "C:/github/personal/dead_batteries/shots/dev/pad_%s.jpg"
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Net.host(false)
	Game.run.start(int(App.opt("act", "0")))
	var see: PadScheme = Game.hud.find_child("PadScheme", true, false)
	await _secs(1.2)
	_ok(not see.visible, "with a mouse there is no drawing")
	_button(JOY_BUTTON_DPAD_LEFT, true)
	_button(JOY_BUTTON_DPAD_LEFT, false)
	await _secs(1.2)
	_ok(Inputs.using_pad and see.visible, "a button on the controller brings it up")
	await _secs(2.5)
	await App.shot(OUT % "place")
	for r in see._rows:
		print("   %-12s %s" % r)
	Inputs.binds[&"boost"][1] = "b2"
	Inputs.binds[&"slide"][1] = "b1"
	Inputs.bindings_changed.emit()
	await _secs(0.1)
	_ok(see._rows.any(func(r: Array) -> bool: return r[0] == "X" and str(r[1]) == "Nitro"), "it says what is bound now, not what came with the game")
	_button(JOY_BUTTON_A, true)
	await _secs(0.1)
	_button(JOY_BUTTON_A, false)
	var t := 0.0
	while Game.run.phase != Run.P.WAVE and t < 25.0:
		await _secs(0.5)
		t += 0.5
		if Game.run.phase == Run.P.INTRO and bad >= 0 and t > 1.0 and not FileAccess.file_exists(OUT % "intro"):
			await App.shot(OUT % "intro")
	await _secs(1.2)
	_ok(not see.visible, "it is gone when the wave starts")
	await App.shot(OUT % "wave")
	print("PAD %d bad" % bad)
	get_tree().quit()


func _ok(yes: bool, what: String) -> void:
	print("%s  %s" % ["ok " if yes else "BAD", what])
	bad += 0 if yes else 1


func _button(b: JoyButton, down: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = b
	e.pressed = down
	Input.parse_input_event(e)


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout
