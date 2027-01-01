class_name Look
## Fonts, colours and ready-made pieces, so that every screen looks like it came out of the same shop.

const GREEN := Color("b8f12b")
const AMBER := Color("f2b632")
const RED := Color("e2401b")
const PAPER := Color("e8dfc8")
const INK := Color("1b1a18")
const TAPE := Color("d9c98f")
const DIM := Color("8d8574")
const PANEL := Color(0.075, 0.068, 0.06, 0.93)

static var big: FontFile = preload("res://assets/fonts/Anton-Regular.ttf")
static var bold: FontFile = preload("res://assets/fonts/BarlowCondensed-Bold.ttf")
static var semi: FontFile = preload("res://assets/fonts/BarlowCondensed-SemiBold.ttf")
static var text: FontFile = preload("res://assets/fonts/BarlowCondensed-Medium.ttf")
static var hand: FontFile = preload("res://assets/fonts/PermanentMarker-Regular.ttf")
static var _theme: Theme
static var _vig: Texture2D


static func box(bg: Color, border := Color.TRANSPARENT, width := 0, pad := 14.0, round_ := 2) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(width)
	s.set_corner_radius_all(round_)
	s.set_content_margin_all(pad)
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = semi
	t.default_font_size = 26
	t.set_color("font_color", "Label", PAPER)
	for c: String in ["Button", "OptionButton", "MenuButton"]:
		t.set_font("font", c, bold)
		t.set_font_size("font_size", c, 28)
		t.set_color("font_color", c, PAPER)
		t.set_color("font_hover_color", c, INK)
		t.set_color("font_focus_color", c, INK)
		t.set_color("font_pressed_color", c, INK)
		t.set_color("font_hover_pressed_color", c, INK)
		t.set_color("font_disabled_color", c, Color(DIM, 0.55))
		t.set_stylebox("normal", c, box(Color(0.13, 0.12, 0.105, 0.94), Color(1, 1, 1, 0.07), 1))
		t.set_stylebox("hover", c, box(AMBER))
		t.set_stylebox("focus", c, box(AMBER))
		t.set_stylebox("pressed", c, box(GREEN))
		t.set_stylebox("hover_pressed", c, box(GREEN))
		t.set_stylebox("disabled", c, box(Color(0.1, 0.095, 0.085, 0.75)))
	t.set_stylebox("panel", "PanelContainer", box(PANEL, Color(1, 1, 1, 0.06), 1, 28.0, 3))
	t.set_stylebox("panel", "PopupMenu", box(Color(0.1, 0.09, 0.08, 0.98), AMBER, 1, 8.0))
	t.set_font_size("font_size", "PopupMenu", 26)
	t.set_color("font_hover_color", "PopupMenu", INK)
	t.set_stylebox("hover", "PopupMenu", box(AMBER, Color.TRANSPARENT, 0, 4.0))
	t.set_stylebox("normal", "LineEdit", box(Color(0.03, 0.03, 0.028, 0.95), Color(1, 1, 1, 0.14), 1))
	t.set_stylebox("focus", "LineEdit", box(Color(0.03, 0.03, 0.028, 0.95), AMBER, 2))
	t.set_font("font", "LineEdit", bold)
	t.set_font_size("font_size", "LineEdit", 32)
	t.set_color("font_color", "LineEdit", GREEN)
	t.set_color("caret_color", "LineEdit", AMBER)
	var groove := box(Color(1, 1, 1, 0.12), Color.TRANSPARENT, 0, 0.0)
	groove.content_margin_top = 4
	groove.content_margin_bottom = 4
	var fill := box(AMBER, Color.TRANSPARENT, 0, 0.0)
	fill.content_margin_top = 4
	fill.content_margin_bottom = 4
	t.set_stylebox("slider", "HSlider", groove)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	var knob := _knob(PAPER)
	t.set_icon("grabber", "HSlider", knob)
	t.set_icon("grabber_highlight", "HSlider", _knob(GREEN))
	t.set_icon("grabber_disabled", "HSlider", knob)
	t.set_stylebox("scroll", "VScrollBar", box(Color(1, 1, 1, 0.05), Color.TRANSPARENT, 0, 3.0))
	t.set_stylebox("grabber", "VScrollBar", box(Color(1, 1, 1, 0.25), Color.TRANSPARENT, 0, 3.0))
	t.set_stylebox("grabber_highlight", "VScrollBar", box(AMBER, Color.TRANSPARENT, 0, 3.0))
	t.set_stylebox("grabber_pressed", "VScrollBar", box(AMBER, Color.TRANSPARENT, 0, 3.0))
	t.set_constant("separation", "VBoxContainer", 10)
	t.set_constant("separation", "HBoxContainer", 12)
	_theme = t
	return t


static func _knob(c: Color) -> ImageTexture:
	var img := Image.create(16, 30, false, Image.FORMAT_RGBA8)
	img.fill(c)
	return ImageTexture.create_from_image(img)


static func label(s: String, size := 26, col := PAPER, font: Font = null) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	if font:
		l.add_theme_font_override("font", font)
	return l


static func button(s: String, action: Callable, size := 28) -> Button:
	var b := Button.new()
	b.text = s
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", size)
	b.pressed.connect(func() -> void:
		Sfx.ui("ui_click")
		action.call())
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			b.grab_focus())
	b.focus_entered.connect(func() -> void: Sfx.ui("ui_hover"))
	return b


## Rarity as a shape as well as a colour, so it never depends on colour vision: dot, diamond, triangle, star, sun, crown.
static func draw_mark(c: CanvasItem, r: int, at: Vector2, size: float, col: Color) -> void:
	var p := PackedVector2Array()
	match r:
		0:
			c.draw_circle(at, size * 0.36, col, true, -1.0, true)
			return
		1:
			p = PackedVector2Array([Vector2(0, -0.5), Vector2(0.42, 0), Vector2(0, 0.5), Vector2(-0.42, 0)])
		2:
			p = PackedVector2Array([Vector2(0, -0.46), Vector2(0.5, 0.42), Vector2(-0.5, 0.42)])
		3, 4:
			var n := 5 if r == 3 else 9
			for i in n * 2:
				p.append(Vector2.from_angle(-PI * 0.5 + PI * i / n) * (0.54 if i % 2 == 0 else (0.22 if r == 3 else 0.33)))
		_:
			p = PackedVector2Array([Vector2(-0.5, 0.42), Vector2(-0.56, -0.34), Vector2(-0.25, 0.02), Vector2(0, -0.5), Vector2(0.25, 0.02), Vector2(0.56, -0.34), Vector2(0.5, 0.42)])
	for i in p.size():
		p[i] = at + p[i] * size
	c.draw_colored_polygon(p, col)


## The four kinds of damage that have a name, each a shape of its own: a flame, a snowflake, a drop with two bubbles, a bolt.
static func draw_element(c: CanvasItem, e: int, at: Vector2, size: float, col: Color) -> void:
	if size < 2.0:
		return                              # Smaller than that a shape is no shape, and cannot be cut into triangles.
	match e:
		Element.FIRE:
			c.draw_colored_polygon(_shape(FLAME, at, size), col)
			c.draw_colored_polygon(_shape(FLAME_IN, at, size), Color(col.darkened(0.62), col.a))
		Element.FROST:
			for i in 6:
				var d := Vector2.from_angle(PI * i / 3.0 - PI * 0.5)
				var n := d.orthogonal()
				var w := maxf(size * 0.115, 1.2)
				c.draw_line(at, at + d * size * 0.54, col, w, true)
				c.draw_line(at + d * size * 0.27, at + (d * 0.43 + n * 0.17) * size, col, w * 0.85, true)
				c.draw_line(at + d * size * 0.27, at + (d * 0.43 - n * 0.17) * size, col, w * 0.85, true)
		Element.ACID:
			c.draw_colored_polygon(_shape(DROP, at, size), col)
			c.draw_circle(at + Vector2(0.36, -0.30) * size, size * 0.12, col, true, -1.0, true)
			c.draw_circle(at + Vector2(0.44, 0.02) * size, size * 0.075, col, true, -1.0, true)
		Element.ELECTRIC:
			c.draw_colored_polygon(_shape(BOLT, at, size), col)


## The same inside a shield: somebody takes less of that.
static func draw_resist(c: CanvasItem, e: int, at: Vector2, size: float, alpha := 1.0, hit := 0.0) -> void:
	if size < 2.0:
		return
	c.draw_colored_polygon(_shape(SHIELD, at, size * 1.24), Color(0.02, 0.018, 0.015, 0.9 * alpha))
	c.draw_colored_polygon(_shape(SHIELD, at, size * 1.10), Color(Element.colour(e).lerp(PAPER, 0.35).lerp(Color.WHITE, hit), alpha))
	c.draw_colored_polygon(_shape(SHIELD, at, size * 0.90), Color(Color(0.10, 0.09, 0.08).lerp(Element.colour(e), 0.55 * hit), alpha))
	draw_element(c, e, at + Vector2(0, -0.02) * size, size * 0.56, Color(Element.colour(e).lerp(Color.WHITE, 0.15 + 0.6 * hit), alpha))


const FLAME: PackedVector2Array = [Vector2(0.04, -0.58), Vector2(0.10, -0.36), Vector2(0.27, -0.16), Vector2(0.37, 0.08), Vector2(0.33, 0.31), Vector2(0.18, 0.48), Vector2(0.0, 0.53),
	Vector2(-0.18, 0.48), Vector2(-0.33, 0.31), Vector2(-0.37, 0.10), Vector2(-0.31, -0.10), Vector2(-0.21, -0.24), Vector2(-0.15, -0.06), Vector2(-0.05, -0.20), Vector2(-0.03, -0.42)]
const FLAME_IN: PackedVector2Array = [Vector2(0.03, 0.02), Vector2(0.15, 0.20), Vector2(0.13, 0.36), Vector2(0.0, 0.44), Vector2(-0.13, 0.36), Vector2(-0.14, 0.22), Vector2(-0.05, 0.14)]
const DROP: PackedVector2Array = [Vector2(-0.08, -0.55), Vector2(0.04, -0.28), Vector2(0.19, -0.04), Vector2(0.25, 0.16), Vector2(0.21, 0.34), Vector2(0.09, 0.47), Vector2(-0.08, 0.52),
	Vector2(-0.25, 0.47), Vector2(-0.37, 0.34), Vector2(-0.41, 0.16), Vector2(-0.35, -0.04), Vector2(-0.20, -0.28)]
const BOLT: PackedVector2Array = [Vector2(0.10, -0.58), Vector2(-0.31, 0.09), Vector2(-0.04, 0.09), Vector2(-0.16, 0.58), Vector2(0.32, -0.13), Vector2(0.04, -0.13), Vector2(0.26, -0.58)]
const SHIELD: PackedVector2Array = [Vector2(-0.48, -0.44), Vector2(-0.22, -0.46), Vector2(0.0, -0.58), Vector2(0.22, -0.46), Vector2(0.48, -0.44), Vector2(0.47, 0.06), Vector2(0.30, 0.38), Vector2(0.0, 0.62), Vector2(-0.30, 0.38), Vector2(-0.47, 0.06)]


static func _shape(p: PackedVector2Array, at: Vector2, size: float) -> PackedVector2Array:
	return Transform2D(0.0, Vector2.ONE * size, 0.0, at) * p


## Words with an edge around them, readable on anything. `s` is the scale of the whole interface.
static func write(on: CanvasItem, s: float, f: Font, p: Vector2, words: String, size_: int, col: Color, align := 0, shadow := 0.7) -> void:
	size_ = maxi(6, roundi(size_ * s))
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x
	p.x -= w * 0.5 if align == 1 else (w if align == 2 else 0.0)
	if Settings.on("access/hud_contrast"):
		on.draw_rect(Rect2(p.x - 6.0 * s, p.y - size_ * 0.92, w + 12.0 * s, size_ * 1.16), Color(0, 0, 0, 0.8 * col.a))
	elif shadow > 0.0:
		on.draw_string(f, p + Vector2(1.5, 3.0) * s, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, Color(0, 0, 0, shadow * 0.6 * col.a))
		on.draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, maxi(3, roundi(size_ * 0.14)), Color(0.03, 0.026, 0.02, shadow * col.a))
	on.draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, col)


static func bar(on: CanvasItem, s: float, r: Rect2, k: float, col: Color, ghost := 0.0, cuts := 0) -> void:
	on.draw_rect(r.grow(3.0 * s), Color(0.03, 0.028, 0.025, 0.82 * col.a))
	if ghost > k:
		on.draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(ghost, 0, 1), r.size.y)), Color(1, 1, 1, 0.55))
	on.draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(k, 0, 1), r.size.y)), col)
	on.draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(k, 0, 1), r.size.y * 0.3)), Color(1, 1, 1, 0.16 * col.a))
	for i in range(1, cuts):
		on.draw_rect(Rect2(r.position + Vector2(r.size.x * i / cuts - 1.0 * s, 0), Vector2(2.0 * s, r.size.y)), Color(0.03, 0.028, 0.025, 0.7))


## What somebody wears next to their name who has got all the way: a battery, in gold for the normal setting, in black and red for
## the one after it. `p` is its middle, `h` how tall it is.
static func draw_medal(on: CanvasItem, which: int, p: Vector2, h: float, a := 1.0) -> void:
	if which <= 0:
		return
	var worse := which >= Difficulty.WORSE
	var w := h * 0.54
	var body := Rect2(p.x - w * 0.5, p.y - h * 0.38, w, h * 0.88)
	var nub := Rect2(p.x - w * 0.22, p.y - h * 0.5, w * 0.44, h * 0.14)
	var dark := Color(0.05, 0.035, 0.02, a)
	var gold := Color("f0b838") if not worse else Color("26221f")
	on.draw_rect(nub.grow(h * 0.06), dark)
	on.draw_rect(body.grow(h * 0.06), dark)
	on.draw_rect(nub, Color(gold.lightened(0.15), a))
	on.draw_rect(body, Color(gold, a))
	on.draw_rect(Rect2(body.position + Vector2(w * 0.14, 0), Vector2(w * 0.20, body.size.y)), Color(1, 1, 1, (0.55 if not worse else 0.22) * a))
	on.draw_rect(Rect2(body.position + Vector2(0, body.size.y * 0.34), Vector2(w, body.size.y * 0.32)), Color(Color("8a4a10") if not worse else Look.RED, a))


## Stripes across a piece of a bar: this much of it is not to be had.
static func hatch(on: CanvasItem, s: float, r: Rect2, col: Color) -> void:
	on.draw_rect(r, Color(0.10, 0.035, 0.02, 0.94 * col.a))
	var x := r.position.x - r.size.y
	while x < r.end.x:
		# From the bottom left to the top right, as much of each as lies inside.
		var a := maxf(r.position.x - x, 0.0)
		var b := minf(r.end.x - x, r.size.y)
		if b > a:
			on.draw_line(Vector2(x + a, r.end.y - a), Vector2(x + b, r.end.y - b), col, 2.5 * s)
		x += 9.0 * s


## Dark all round, for when it hurts.
static func vignette() -> Texture2D:
	if _vig == null:
		var g := GradientTexture2D.new()
		g.fill = GradientTexture2D.FILL_RADIAL
		g.fill_from = Vector2(0.5, 0.5)
		g.fill_to = Vector2(1.08, 0.5)
		var gr := Gradient.new()
		gr.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0), Color(1, 1, 1, 1)])
		gr.offsets = PackedFloat32Array([0.0, 0.62, 1.0])
		g.gradient = gr
		g.width = 256
		g.height = 256
		_vig = g
	return _vig


## A strip of masking tape with something written on it.
static func tape(s: String, size := 30, tilt := -1.5, col := TAPE) -> Control:
	var t := Tape.new()
	t.words = s
	t.size_ = size
	t.col = col
	t.rotation_degrees = tilt
	return t


class Tape extends Control:
	var words := ""
	var size_ := 30
	var col := TAPE

	func _get_minimum_size() -> Vector2:
		return Look.hand.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_) + Vector2(44, 14)

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, get_combined_minimum_size())
		Look.draw_tape(self, r, col)
		draw_string(Look.hand, Vector2(22, r.size.y * 0.5 + size_ * 0.34), words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, INK)


static func draw_tape(c: CanvasItem, r: Rect2, col := TAPE) -> void:
	# Torn at both ends.
	var p := PackedVector2Array()
	var n := maxi(5, int(r.size.y / 6.0))
	for i in n + 1:
		p.append(r.position + Vector2(3.0 if i % 2 == 0 else -2.0, r.size.y * i / n))
	for i in range(n, -1, -1):
		p.append(r.position + Vector2(r.size.x + (-3.0 if i % 2 == 0 else 3.0), r.size.y * i / n))
	c.draw_colored_polygon(p, col)
	c.draw_rect(Rect2(r.position + Vector2(4, r.size.y * 0.12), Vector2(r.size.x - 8, r.size.y * 0.1)), Color(1, 1, 1, 0.16))
	c.draw_rect(Rect2(r.position + Vector2(4, r.size.y * 0.86), Vector2(r.size.x - 8, r.size.y * 0.08)), Color(0, 0, 0, 0.10))
