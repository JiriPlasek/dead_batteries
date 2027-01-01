extends Node
## Input actions, their default keys, rebinding, and which device the player is using right now.

signal device_changed(pad: bool)
signal bindings_changed

## action: [label, default key/mouse, default pad]. Keys are physical, so AZERTY and Dvorak work.
## Mouse buttons are "m1".."m5"; pad buttons "b<n>"; pad axes "a<n>+" or "a<n>-".
const DEFS: Dictionary[StringName, Array] = {
	&"throttle": ["Throttle", "W", "a5+"],
	&"brake": ["Brake and reverse", "S", "a4+"],
	&"steer_left": ["Steer left", "A", "a0-"],
	&"steer_right": ["Steer right", "D", "a0+"],
	&"pitch_down": ["Air: nose down", "W", "a1-"],
	&"pitch_up": ["Air: nose up", "S", "a1+"],
	&"jump": ["Jump and flip", "Space", "b0"],
	&"boost": ["Nitro", "Shift", "b1"],
	&"slide": ["Powerslide, roll in the air and off the roof", "Ctrl", "b2"],
	&"fire": ["Main gun", "m1", "b10"],
	&"special": ["Special", "m2", "b9"],
	&"use": ["Slam down (needs a Manhole Cover)", "E", "b3"],
	&"ping": ["Horn and ping", "Q", "b11"],
	&"look_back": ["Look back", "C", "b8"],
	&"rescue": ["Stuck: put me back (hold)", "T", "b12"],
	&"team": ["Scores and builds (hold)", "Tab", "b4"],
	&"ready": ["Ready, skip", "R", "b14"],
	&"look_left": ["Look left", "", "a2-"],
	&"look_right": ["Look right", "", "a2+"],
	&"look_up": ["Look up", "", "a3-"],
	&"look_down": ["Look down", "", "a3+"],
	&"pause": ["Menu", "Escape", "b6"],
	&"chat": ["Chat", "Enter", ""],
	# Fist fight. Same fingers, different job.
	&"punch": ["Punch", "m1", "b2"],
	&"power": ["Power punch (hold)", "m2", "b3"],
	&"kick": ["Kick", "F", "b1"],
	&"headbutt": ["Headbutt", "E", "b10"],
	&"block": ["Block", "Shift", "b9"],
	&"dodge": ["Dodge", "Space", "b0"],
}
const HIDDEN: Array[StringName] = [&"look_left", &"look_right", &"look_up", &"look_down", &"pause"]
const FISTS: Array[StringName] = [&"punch", &"power", &"kick", &"headbutt", &"block", &"dodge"]
const TWINS: Array[Array] = [[&"throttle", &"pitch_down"], [&"brake", &"pitch_up"]]      ## On the ground and in the air.
const PAD_NAMES: Dictionary[String, String] = {
	"b0": "A", "b1": "B", "b2": "X", "b3": "Y", "b4": "View", "b6": "Menu", "b7": "L3", "b8": "R3", "b9": "LB", "b10": "RB",
	"b11": "D-pad up", "b12": "D-pad down", "b13": "D-pad left", "b14": "D-pad right",
	"a0-": "LS left", "a0+": "LS right", "a1-": "LS up", "a1+": "LS down", "a2-": "RS left", "a2+": "RS right", "a3-": "RS up",
	"a3+": "RS down", "a4+": "LT", "a5+": "RT",
}

var using_pad := false
var binds: Dictionary[StringName, Array] = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a: StringName in DEFS:
		binds[a] = [str(DEFS[a][1]), str(DEFS[a][2])]
	var f := ConfigFile.new()
	if f.load(Settings.PATH) == OK and f.has_section("binds"):
		for a in f.get_section_keys("binds"):
			var v: Variant = f.get_value("binds", a)
			if binds.has(StringName(a)) and v is Array and (v as Array).size() == 2:
				binds[StringName(a)] = [str(v[0]), str(v[1])]
	_apply()


func _apply() -> void:
	for a: StringName in binds:
		if not InputMap.has_action(a):
			InputMap.add_action(a, 0.18)
		InputMap.action_erase_events(a)
		for code: String in binds[a]:
			var e := decode(code)
			if e:
				InputMap.action_add_event(a, e)


func write_bindings(f: ConfigFile) -> void:
	for a: StringName in binds:
		f.set_value("binds", str(a), binds[a])


func rebind(action: StringName, code: String, pad: bool) -> void:
	binds[action][1 if pad else 0] = code
	_apply()
	bindings_changed.emit()
	Settings.save()


## Another job the same key has at the same time, or nothing.
func clash(action: StringName, pad: bool) -> StringName:
	var i := 1 if pad else 0
	var code: String = binds[action][i]
	if code == "":
		return &""
	for a: StringName in binds:
		if a != action and binds[a][i] == code and FISTS.has(a) == FISTS.has(action) and not TWINS.has([action, a]) and not TWINS.has([a, action]):
			return a
	return &""


func reset_bindings() -> void:
	for a: StringName in DEFS:
		binds[a] = [str(DEFS[a][1]), str(DEFS[a][2])]
	_apply()
	bindings_changed.emit()
	Settings.save()


static func decode(code: String) -> InputEvent:
	if code == "":
		return null
	if code.length() == 2 and code[0] == "m" and code[1].is_valid_int():
		var m := InputEventMouseButton.new()
		m.button_index = int(code.substr(1)) as MouseButton
		return m
	if code[0] == "b" and code.substr(1).is_valid_int():
		var b := InputEventJoypadButton.new()
		b.button_index = int(code.substr(1)) as JoyButton
		b.device = -1
		return b
	if code[0] == "a" and code.length() >= 3 and code.substr(1, code.length() - 2).is_valid_int():
		var x := InputEventJoypadMotion.new()
		x.axis = int(code.substr(1, code.length() - 2)) as JoyAxis
		x.axis_value = 1.0 if code.ends_with("+") else -1.0
		x.device = -1
		return x
	var k := InputEventKey.new()
	k.physical_keycode = OS.find_keycode_from_string(code)
	return k if k.physical_keycode != KEY_NONE else null


static func encode(e: InputEvent) -> String:
	if e is InputEventKey:
		var k := e as InputEventKey
		return OS.get_keycode_string(k.physical_keycode if k.physical_keycode != KEY_NONE else k.keycode)
	if e is InputEventMouseButton:
		return "m%d" % (e as InputEventMouseButton).button_index
	if e is InputEventJoypadButton:
		return "b%d" % (e as InputEventJoypadButton).button_index
	if e is InputEventJoypadMotion:
		var m := e as InputEventJoypadMotion
		return "a%d%s" % [m.axis, "+" if m.axis_value > 0.0 else "-"]
	return ""


## What to print on a prompt for this action, for the device in use.
func label(action: StringName) -> String:
	var code: String = binds[action][1 if using_pad else 0]
	if using_pad:
		return PAD_NAMES.get(code, code.to_upper())
	match code:
		"m1": return "LMB"
		"m2": return "RMB"
		"m3": return "MMB"
		"": return "-"
	var k := OS.find_keycode_from_string(code)
	var local := DisplayServer.keyboard_get_label_from_physical(k) if DisplayServer.get_name() != "headless" else k
	return OS.get_keycode_string(local if local != KEY_NONE else k)


func _input(e: InputEvent) -> void:
	var pad := using_pad
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf((e as InputEventJoypadMotion).axis_value) > 0.4):
		pad = true
	elif e is InputEventKey or e is InputEventMouseButton or (e is InputEventMouseMotion and (e as InputEventMouseMotion).relative.length() > 6.0):
		pad = false
	if pad != using_pad:
		using_pad = pad
		device_changed.emit(pad)


func rumble(weak: float, strong: float, secs: float) -> void:
	if using_pad:
		Input.start_joy_vibration(0, clampf(weak, 0.0, 1.0), clampf(strong, 0.0, 1.0), secs)
