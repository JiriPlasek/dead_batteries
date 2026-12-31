class_name PadScheme
extends Control
## A drawing of the controller with what every button does, the way it is bound right now. It is up while people put their
## cars on the table, for whoever holds one of these, and once more for whoever picks one up later. Nobody has to wait for it.

const BIG := Vector2(916, 400)
const STEP := 43.0
const LATE := 8.0                      ## Seconds, for those who change over in the middle of a run.

## Every control: its codes, where it is on the drawing, which side its words are on. Those of one side are listed from the top down.
const PARTS: Dictionary[String, Array] = {
	"LT": [["a4+"], Vector2(-128, -146), -1], "LB": [["b9"], Vector2(-128, -112), -1], "VIEW": [["b4"], Vector2(-34, -50), -1],
	"LS": [["a0-", "a0+", "a1-", "a1+", "b7"], Vector2(-118, -38), -1], "D-PAD UP": [["b11"], Vector2(-62, 6), -1],
	"D-PAD LEFT": [["b13"], Vector2(-84, 28), -1], "D-PAD RIGHT": [["b14"], Vector2(-40, 28), -1], "D-PAD DOWN": [["b12"], Vector2(-62, 50), -1],
	"RT": [["a5+"], Vector2(128, -146), 1], "RB": [["b10"], Vector2(128, -112), 1], "Y": [["b3"], Vector2(118, -66), 1],
	"B": [["b1"], Vector2(146, -38), 1], "A": [["b0"], Vector2(118, -10), 1], "X": [["b2"], Vector2(90, -38), 1],
	"RS": [["a2-", "a2+", "a3-", "a3+", "b8"], Vector2(62, 28), 1]}
const FACE: Dictionary[String, Color] = {"A": Color("6fae2e"), "B": Color("d8432f"), "X": Color("3d86d6"), "Y": Color("e6b02a")}
const WORDS: Dictionary[StringName, String] = {
	&"throttle": "Gas", &"brake": "Brake, reverse", &"steer_left": "Steer", &"steer_right": "Steer", &"pitch_down": "tip the nose in the air", &"pitch_up": "tip the nose in the air",
	&"jump": "Jump, in the air: flip", &"boost": "Nitro", &"slide": "Hold to drift", &"fire": "Gun", &"special": "Special", &"use": "In the air: slam down, once you can", &"ping": "Horn",
	&"look_left": "Aim", &"look_right": "Aim", &"look_up": "Aim", &"look_down": "Aim", &"look_back": "press: look back", &"rescue": "Hold: put me back", &"team": "Hold: who is the best", &"ready": "Ready"}

var _a := 0.0
var _late := 0.0
var _seen := false                     ## Has been up since the game was started.
var _rows: Array[Array] = []           ## [name, words]


func _init() -> void:
	name = "PadScheme"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	visible = false


func _ready() -> void:
	_read()
	Inputs.bindings_changed.connect(_read)
	Inputs.device_changed.connect(func(pad: bool) -> void:
		if pad and not _seen and Game.run and Game.run.fighting():
			_late = LATE)


## What the buttons do at present.
func _read() -> void:
	_rows.clear()
	for p: String in PARTS:
		var codes: Array = PARTS[p][0]
		var words: Array[String] = []
		for a: StringName in WORDS:
			if codes.has(Inputs.binds[a][1]) and not words.has(WORDS[a]):
				words.append(WORDS[a])
		if words.is_empty():
			continue
		_rows.append([p, words[0].substr(0, 1).to_upper() + ", ".join(words).substr(1)])
	queue_redraw()


func _process(dt: float) -> void:
	var run := Game.run
	_late = maxf(0.0, _late - dt)
	var on := run != null and Inputs.using_pad and Settings.on("game/hints") and not Game.main.menu.visible \
		and (run.phase in [Run.P.PLACE, Run.P.INTRO] or _late > 0.0)
	_a = move_toward(_a, 1.0 if on else 0.0, dt * (3.0 if on else 2.0))
	visible = _a > 0.0
	if visible:
		_seen = true
		queue_redraw()


func _draw() -> void:
	var s := Settings.pct("access/hud_scale") * size.y / 1080.0 * 0.88
	paint(self, Vector2(34.0 * s + BIG.x * 0.5 * s, size.y * 0.55), s, _a, _rows)


## The body, one half of it. The other is its mirror image.
static func _outline() -> PackedVector2Array:
	var half: Array[Vector2] = [Vector2(0, -88), Vector2(60, -90), Vector2(118, -100), Vector2(168, -88), Vector2(198, -40), Vector2(216, 30), Vector2(222, 92), Vector2(204, 128), Vector2(172, 122),
		Vector2(140, 82), Vector2(104, 62), Vector2(50, 60), Vector2(0, 60)]
	var all: Array[Vector2] = half.duplicate()
	for i in range(half.size() - 2, 0, -1):
		all.append(Vector2(-half[i].x, half[i].y))
	var out := PackedVector2Array()
	var n := all.size()
	for i in n:
		for k in 5:
			out.append(all[i].cubic_interpolate(all[(i + 1) % n], all[(i - 1 + n) % n], all[(i + 2) % n], k / 5.0))
	return out


static var _shape := PackedVector2Array()


static func paint(on: CanvasItem, at: Vector2, s: float, a: float, rows: Array[Array]) -> void:
	if _shape.is_empty():
		_shape = _outline()
	on.draw_set_transform(at, 0.0, Vector2.ONE * s)
	on.draw_rect(Rect2(-BIG * 0.5, BIG), Color(0.03, 0.026, 0.02, 0.66 * a))
	on.draw_set_transform(at + Vector2(0, 18.0) * s, 0.0, Vector2.ONE * s)
	var used: Dictionary[String, bool] = {}
	for r in rows:
		used[str(r[0])] = true
	var dark := Color(0.13, 0.12, 0.105, a)
	var edge := Color(Look.PAPER, 0.75 * a)
	var part := func(p: String) -> Color: return Color(0.30, 0.28, 0.245, a) if used.has(p) else Color(0.18, 0.17, 0.15, a)
	for side: float in [-1.0, 1.0]:
		on.draw_rect(Rect2(128.0 * side - 34.0, -162.0, 68.0, 30.0), part.call("LT" if side < 0.0 else "RT"))
		on.draw_rect(Rect2(128.0 * side - 34.0, -162.0, 68.0, 30.0), edge, false, 2.0)
		on.draw_rect(Rect2(128.0 * side - 50.0, -124.0, 100.0, 22.0), part.call("LB" if side < 0.0 else "RB"))
		on.draw_rect(Rect2(128.0 * side - 50.0, -124.0, 100.0, 22.0), edge, false, 2.0)
	on.draw_colored_polygon(_shape, dark)
	var line := _shape.duplicate()
	line.append(_shape[0])
	on.draw_polyline(line, edge, 2.5, true)
	for p: String in ["LS", "RS"]:
		var c: Vector2 = PARTS[p][1]
		on.draw_circle(c, 31.0, Color(0.07, 0.065, 0.055, a))
		on.draw_arc(c, 31.0, 0.0, TAU, 32, Color(Look.PAPER, 0.4 * a), 2.0, true)
		on.draw_circle(c, 22.0, part.call(p))
		on.draw_arc(c, 22.0, 0.0, TAU, 28, edge, 2.0, true)
	var d := Vector2(-62, 28)
	for x: Array in [["D-PAD UP", Rect2(-9, -34, 18, 26)], ["D-PAD DOWN", Rect2(-9, 8, 18, 26)], ["D-PAD LEFT", Rect2(-34, -9, 26, 18)], ["D-PAD RIGHT", Rect2(8, -9, 26, 18)]]:
		var r: Rect2 = x[1]
		r.position += d
		on.draw_rect(r, part.call(str(x[0])))
		on.draw_rect(r, edge, false, 1.6)
	for p: String in ["VIEW", "MENU"]:
		var c := Vector2(-34 if p == "VIEW" else 34, -50)
		on.draw_circle(c, 9.0, part.call(p))
		on.draw_arc(c, 9.0, 0.0, TAU, 20, edge, 1.6, true)
	for p: String in FACE:
		var c: Vector2 = PARTS[p][1]
		on.draw_circle(c, 15.0, Color(FACE[p], a))
		_middle(on, c, p, 20, Color(0.06, 0.05, 0.04, a))
	# What is what: a line from the button to the words. What has no job at present leaves no gap.
	var next: Dictionary[int, int] = {-1: 0, 1: 0}
	for r in rows:
		var p := str(r[0])
		var c: Vector2 = PARTS[p][1]
		var side: float = PARTS[p][2]
		var y := -152.0 + next[int(side)] * STEP
		next[int(side)] += 1
		var x := 232.0 * side
		var bend := Vector2(x - 14.0 * side, y)
		var col := Color(FACE[p], 0.85 * a) if FACE.has(p) else Color(Look.AMBER, 0.6 * a)
		var from := c + (bend - c).normalized() * (17.0 if FACE.has(p) else 12.0)
		on.draw_line(from, bend, col, 1.8, true)
		on.draw_line(bend, Vector2(x, y), col, 1.8, true)
		if not FACE.has(p):
			on.draw_circle(from, 3.5, Color(Look.AMBER, a))
		var words := str(r[1])
		var fs := 23
		while fs > 15 and Look.semi.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > 214.0:
			fs -= 1
		var w := Look.semi.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		on.draw_string(Look.semi, Vector2(x + 8.0 if side > 0.0 else x - 8.0 - w, y + 8.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(Look.PAPER, a))
	on.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func _middle(on: CanvasItem, c: Vector2, text: String, fs: int, col: Color) -> void:
	var w := Look.bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	on.draw_string(Look.bold, c + Vector2(-w * 0.5, fs * 0.36), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
