class_name Loader
extends Control
## What you look at while the table is being set. boot.png is a picture of this with nothing done yet, for the seconds in
## which the engine itself is still starting: take a new one if this changes.

const JOKES: Array[String] = [
	"Batteries not included. They never are.",
	"Do not place the table near children, or children near the table.",
	"If the car speaks to you, turn it off.",
	"Dale would like you to know that the table is antique.",
	"Side effects may include shouting.",
	"Any likeness to a real desert is lucky.",
	"Please do not lick the terminals.",
	"The zombies were half price.",
]

var _what := ""
var _k := 0.0
var _joke := ""
var _t := Time.get_ticks_msec()


func _init() -> void:
	name = "Loader"
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	z_index = 100
	_joke = JOKES.pick_random()


## Says what is happening and gives the screen a chance to show it.
func step(what: String, k: float) -> void:
	if App.is_test_run():
		print("loading %5d ms  %s %.2f" % [Time.get_ticks_msec() - _t, _what, _k])
		_t = Time.get_ticks_msec()
	_what = what
	_k = k
	queue_redraw()
	await get_tree().process_frame
	await get_tree().process_frame


func done() -> void:
	var t := create_tween()
	t.tween_property(self, "modulate:a", 0.0, 0.35)
	t.tween_callback(queue_free)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("14110d"))
	var c := size * 0.5
	var f := Look.big
	var w := f.get_string_size("DEAD BATTERIES", HORIZONTAL_ALIGNMENT_LEFT, -1, 130).x
	draw_string(f, Vector2(c.x - w * 0.5, c.y - 40), "DEAD BATTERIES", HORIZONTAL_ALIGNMENT_LEFT, -1, 130, Look.PAPER)
	# The bar is a battery and, for once, it fills up.
	var r := Rect2(c.x - 300, c.y + 10, 580, 58)
	draw_rect(r, Look.PAPER, false, 6.0)
	draw_rect(Rect2(r.end.x + 3, r.position.y + 16, 14, 26), Look.PAPER)
	var n := 12
	for i in n:
		if _k * n > i:
			var a := clampf(_k * n - i, 0.0, 1.0)
			draw_rect(Rect2(r.position.x + 10 + i * 47.0, r.position.y + 10, 42.0 * a, r.size.y - 20), Look.GREEN)
	draw_string(Look.bold, Vector2(r.position.x, r.end.y + 40), _what.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Look.AMBER)
	if Early.first_ever:
		draw_string(Look.bold, Vector2(0, r.end.y + 100), "The first start takes a minute, because your graphics card has to learn all this. After that it takes seconds.", HORIZONTAL_ALIGNMENT_CENTER, size.x, 24, Look.PAPER)
	draw_string(Look.hand, Vector2(0, size.y - 90), _joke, HORIZONTAL_ALIGNMENT_CENTER, size.x, 32, Look.TAPE)
