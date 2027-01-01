class_name WonBox
extends Control
## For whoever has got all the way on a setting that counts: the trophy that stands on Dale's table from then on, with their
## name on it. It lands on the page with a thump, where the cause of death would be after any other evening. The thing itself is in
## somebody's hand right over it (Finale).

const PICTURE := "res://assets/ui/trophy_%s.png"         ## 640 by 800.
const TALL := 108.0
const PAD := 16.0
const LATER := 1.3                     ## Seconds: the same as for the other box.
const LANDS := 0.22                    ## ...and so long it takes to come down.
const HAND := 23

var _t := 0.0
var _id := ""
var _picture: Texture2D
var _small := ""
var _says := ""


## Only for those who have been there from the beginning. It is their name.
static func deserved() -> bool:
	return Game.run.won and Game.run.counts() and Difficulty.at().counts


func _init() -> void:
	name = "WonBox"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_id = Difficulty.at().id
	custom_minimum_size = Vector2(RunStrip.room(), TALL + PAD * 2.0)
	var path := PICTURE % _id
	if ResourceLoader.exists(path):
		_picture = load(path)
	var n := Career.wins(_id)
	if n <= 1:
		_says = "It stands on the edge of the table from now on. Your name is on it, so nobody can say it was Keith."
		_small = "Yours from now on"
	else:
		_says = "The plate keeps the first time: Dale only engraves once."
		_small = "Number %d" % n


func _process(dt: float) -> void:
	var before := _t
	_t += dt
	if before < LATER + LANDS and _t >= LATER + LANDS:
		Sfx.ui("trophy_down")
	if _t < LATER + 2.5:
		queue_redraw()


func _draw() -> void:
	var on := smoothstep(0.0, 0.2, _t - LATER)
	if on <= 0.0:
		return
	var col := LevelBox.COLOURS[Difficulty.now]
	draw_rect(Rect2(-PAD, 0, custom_minimum_size.x + PAD, size.y), Color(0.03, 0.028, 0.025, 0.82 * on))
	draw_rect(Rect2(-PAD, 0, 4.0, size.y), Color(col, on))
	# It falls the last bit, and the page feels it.
	var k := clampf((_t - LATER) / LANDS, 0.0, 1.0)
	var since := _t - LATER - LANDS
	var shake := 4.0 * exp(-since * 9.0) * sin(since * 70.0) if since > 0.0 else 0.0
	var box := Rect2(0.0, PAD - 120.0 * (1.0 - k * k) + shake, TALL * 0.8, TALL)
	if _picture:
		draw_texture_rect(_picture, box, false, Color(1, 1, 1, on))
	var later := smoothstep(0.0, 0.3, since - 0.15)
	var x := TALL * 0.8 + 14.0
	var title := "ONE IN TWENTY" if Difficulty.now == Difficulty.NORM else "NO REFUNDS"
	var size_ := Autopsy._fit(Look.big, title, 44, (custom_minimum_size.x - x) * 0.5)
	Look.write(self, 1.0, Look.semi, Vector2(x, PAD + 24.0), _small, 24, Color(Look.PAPER, later), 0, 0.0)
	Look.write(self, 1.0, Look.big, Vector2(x, PAD + 76.0), title, size_, Color(col, later), 0, 0.0)
	var x2 := x + Look.big.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x + 28.0
	var wide := custom_minimum_size.x - x2 - PAD
	var tall := Look.hand.get_multiline_string_size(_says, HORIZONTAL_ALIGNMENT_LEFT, wide, HAND).y
	draw_multiline_string(Look.hand, Vector2(x2, size.y * 0.5 - tall * 0.5 + 22.0), _says, HORIZONTAL_ALIGNMENT_LEFT, wide, HAND, -1, Color(Look.PAPER, later))
