class_name ItemCard
extends Button
## A thing on a blister card: what it is, what it does, what it costs. Used by the shop, crates and boss loot.

const W := 300.0
const H := 390.0

static var _cards: Array[Texture2D] = []
static var _icons: Dictionary[String, Texture2D] = {}
static var _blister: Texture2D = preload("res://assets/ui/blister.png")
static var _star: Texture2D = preload("res://assets/ui/price.png")
static var _stamps: Dictionary[String, Texture2D] = {"sold": preload("res://assets/ui/stamp_sold.png"), "mine": preload("res://assets/ui/stamp_mine.png"), "gone": preload("res://assets/ui/stamp_gone.png")}

var kind := "item"
var id := ""
var price := -1
var broke := false                     ## Cannot afford it.
var kept := false
var stamp := ""
var tag := ""                          ## Green strip over the picture: "MK II > MK III", "FITS ON THE LEFT".
var note := ""                         ## Replaces the description.
var does := ""                         ## What it does, whether you have one or not.
var more := ""                         ## What happens with the next one after this.
var wasted := false                    ## Another one would do nothing.
var rarity := Content.Rarity.COMMON
var title := ""
var line := ""
var joke := ""
var delay := 0.0                       ## Before it is dealt.
var faded := false

var _lift := 0.0
var _deal := 0.0
var _stamp_t := 0.0
var _shake := 0.0
var _flash := 0.0
var _tilt := 0.0


func _init() -> void:
	custom_minimum_size = Vector2(W, H)
	focus_mode = Control.FOCUS_ALL
	flat = true
	for k: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		add_theme_stylebox_override(k, StyleBoxEmpty.new())
	mouse_entered.connect(func() -> void:
		if not disabled:
			grab_focus())
	focus_entered.connect(func() -> void: Sfx.ui("ui_hover"))
	_tilt = randf_range(-1.0, 1.0)


## Every picture a card can need.
static func files() -> Array[String]:
	var out: Array[String] = []
	for f in ResourceLoader.list_directory("res://assets/icons"):
		out.append("res://assets/icons/" + f)
	for i in 6:
		out.append("res://assets/ui/card_%d.png" % i)
	return out


static func icon_for(what: String) -> Texture2D:
	if not _icons.has(what):
		var p := "res://assets/icons/%s.png" % what
		_icons[what] = load(p) if ResourceLoader.exists(p) else null
	return _icons[what]


static func card_back(r: int) -> Texture2D:
	if _cards.is_empty():
		for i in 6:
			_cards.append(load("res://assets/ui/card_%d.png" % i))
	return _cards[clampi(r, 0, 5)]


## `b`: the car it would go on. With one of these already on it, the card says what changes, not what everybody knows.
func show_thing(kind_: String, id_: String, b: Build = null) -> void:
	kind = kind_
	id = id_
	tag = ""
	wasted = false
	if kind == "gun":
		var g := Content.guns[id]
		title = g.name
		rarity = g.rarity
		joke = g.blurb
		does = WHAT.get(g.kind, "Shoots things.")
		line = describe_gun(g, b)
		more = ""
		var at := b.upgrade_at(id) if b else -1
		if at >= 0:
			var mk := b.guns[at].mk
			tag = "MK %s  >  MK %s" % [ROMAN[mk], ROMAN[mk + 1]]
			more = "" if mk + 1 >= Build.MAX_MK else "Buy it again for Mk %s." % ROMAN[mk + 2]
		elif b and b.has_gun(id):
			tag = "A SECOND ONE"
			more = "Yours is as good as it gets. This one goes on a mount of its own."
		else:
			more = "Buy it again to make it Mk II, up to Mk V: more damage every time, and tricks at III and V."
	else:
		var it := Content.items[id]
		var have := b.count(id) if b else 0
		title = it.name
		rarity = it.rarity
		joke = it.joke
		does = Content.words(it.text)
		line = Content.words(it.text)
		more = Build.again(id, have)
		if have > 0:
			tag = "YOU HAVE ONE" if have == 1 else "YOU HAVE %d" % have
			wasted = Build.wasted(id, have)
			line = more
			var now := "Now: %s." % Build.together(id, have)
			if not wasted and id != "receipt":
				if line.length() + now.length() < 92:
					line += " " + now
				if have > 1:
					more = now + " " + more
	queue_redraw()


const ROMAN: Array[String] = ["", "I", "II", "III", "IV", "V"]


## What buying it does to this car: numbers for the mount it ends up on, or for both kinds of mount when it is new.
static func describe_gun(g: Content.Gun, b: Build = null) -> String:
	if b == null:
		b = Build.start("repo")
	var at := b.upgrade_at(g.id)
	if at >= 0:
		var mk := b.guns[at].mk + 1
		var gain := "" if g.kind == "hole" else "Damage a second: %d > %d%s. " % [b.worth(g.id, mk - 1, at == 0), b.worth(g.id, mk, at == 0), _each(g, mk)]
		match mk:
			2:
				return gain + "Next, Mk III: " + g.mk3
			3:
				return gain + "New: " + g.mk3
			4:
				return gain + "Next, Mk V: " + g.mk5
		return gain + "New: " + g.mk5
	if g.kind == "hole":
		return WHAT["hole"]
	return "%s %d damage a second%s if you aim it, %d on the side." % [WHAT.get(g.kind, "Shoots things."), b.worth(g.id, 1, true), _each(g, 1), b.worth(g.id, 1, false)]


## A chain does its damage to several people, to each of them once.
static func _each(g: Content.Gun, mk: int) -> String:
	return " to each of %d" % g.links(mk) if g.kind == "chain" else ""


const WHAT: Dictionary[String, String] = {
	"bullet": "Fast and straight.", "pellets": "Huge up close.", "rocket": "Explodes.", "flame": "Short flame, sets things alight.", "glob": "Sticky puddles that slow, and hurt whoever stays in them.",
	"saw": "Goes through people and bounces.", "beam": "Does twice as much once it has been on somebody for a second.", "chain": "Jumps from one to the next. One hit in eight stuns.", "rail": "Charges, then goes through everything.",
	"mortar": "Lobs a shell with a very large bang.", "finger": "Squashes what you point at.", "lens": "Burns a spot you steer.", "papers": "Homing, and they explode.",
	"hole": "Opens a drain in the ground. Whoever stands near it does not stand there for long.", "wasps": "Find somebody by themselves, and sting more than once.",
}


func deal(after: float) -> void:
	delay = after
	_deal = 0.0
	_lift = 0.0


func hit_stamp(which: String) -> void:
	stamp = which
	_stamp_t = 0.0
	_flash = 1.0


func refuse() -> void:
	_shake = 1.0


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	if delay > 0.0:
		delay -= dt
		if delay <= 0.0:
			Sfx.ui("crate_tick", -10.0, 1.3)
	else:
		_deal = minf(1.0, _deal + dt * 4.2)
	var up := has_focus() and not disabled
	_lift = lerpf(_lift, 1.0 if up else 0.0, 1.0 - exp(-16.0 * dt))
	_stamp_t += dt
	_shake = maxf(0.0, _shake - dt * 2.6)
	_flash = maxf(0.0, _flash - dt * 3.0)
	queue_redraw()


func _draw() -> void:
	if id == "" and note == "":
		return
	var k := size.x / W
	var d := 1.0 - pow(1.0 - _deal, 3.0)
	if d <= 0.0:
		return
	var mid := size * 0.5
	var press := 0.96 if button_pressed or is_pressed() else 1.0
	var zoom := k * (1.0 + 0.045 * _lift) * press * (0.8 + 0.2 * d)
	var a := deg_to_rad(_tilt * (1.0 - _lift) + (1.0 - d) * 14.0) + sin(_shake * 34.0) * 0.03 * _shake
	var off := Vector2(sin(_shake * 40.0) * 9.0 * _shake, -7.0 * _lift + (1.0 - d) * 120.0)
	var xf := Transform2D(a, Vector2.ONE * zoom, 0.0, mid + off)
	draw_set_transform_matrix(xf)
	var o := -Vector2(W, H) * 0.5
	var col: Color = Content.RARITY_COLOURS[rarity]
	var dim := 0.42 if faded or (stamp != "" and stamp != "mine" and _stamp_t > 0.25) else 1.0
	var ink := Color(Look.INK, 1.0)
	# Shadow, and a glow in its colour when it is under the finger.
	draw_rect(Rect2(o + Vector2(7, 11) * (1.0 + _lift), Vector2(W, H)), Color(0, 0, 0, 0.42 * d))
	if _lift > 0.02:
		for i in 4:
			draw_rect(Rect2(o, Vector2(W, H)).grow(3.0 + i * 3.5), Color(col, 0.20 * _lift * (1.0 - i * 0.2)))
	draw_texture_rect(card_back(rarity), Rect2(o, Vector2(W, H)), false, Color(dim, dim, dim, d))
	if kind == "crate":
		_words(Look.bold, o + Vector2(15, 57), "COULD BE ANYTHING", 21, ink)
	else:
		Look.draw_mark(self, rarity, o + Vector2(24, 50), 17.0, ink)
		_words(Look.bold, o + Vector2(41, 57), Content.RARITY_NAMES[rarity].to_upper(), 21, ink)
	_words(Look.bold, o + Vector2(W - 14, 57), "GUN" if kind == "gun" else ("CRATE" if kind == "crate" else ""), 21, Color(ink, 0.7), 2)
	# The goods
	var pic := icon_for(id)
	var well := Rect2(o + Vector2(20, 73), Vector2(260, 158))
	draw_rect(well.grow(-3.0), Color(0.10, 0.085, 0.07, 0.10))
	draw_rect(Rect2(well.position + Vector2(3, 3), Vector2(well.size.x - 6, well.size.y - 6)), Color(col, 0.10 + 0.10 * _lift))
	if pic:
		var side := 168.0 + 12.0 * _lift
		var r := Rect2(well.get_center() - Vector2(side, side) * 0.5 + Vector2(0, 2), Vector2(side, side))
		draw_texture_rect(pic, Rect2(r.position + Vector2(5, 7), r.size), false, Color(0, 0, 0, 0.28))
		draw_texture_rect(pic, r, false, Color(dim, dim, dim, 1.0))
	draw_texture_rect(_blister, well, false)
	var made: int = Content.guns[id].element if kind == "gun" and Content.guns.has(id) else Element.NONE
	if made != Element.NONE:
		# Its own dark label: the colours of the paper mean how rare something is.
		var says := Element.title(made).to_upper()
		var wide := Look.bold.get_string_size(says, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x + 42.0
		draw_rect(Rect2(o + Vector2(22, 76), Vector2(wide, 27)), Color(0.07, 0.062, 0.054, 0.92))
		Look.draw_element(self, made, o + Vector2(38, 89.5), 19.0, Element.colour(made))
		_words(Look.bold, o + Vector2(53, 96), says, 19, Look.PAPER)
	if tag != "":
		var tw := Look.bold.get_string_size(tag, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x + 22.0
		draw_rect(Rect2(o + Vector2(22, 202), Vector2(tw, 27)), Color("7d1408") if wasted else Color("1d5f13"))
		_words(Look.bold, o + Vector2(33, 222), tag, 19, Color("ffd9cf") if wasted else Color("dcffc4"))
	# The words
	var name_ := title.to_upper()
	var fs := 30
	while fs > 18 and Look.big.get_string_size(name_, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > W - 34.0:
		fs -= 1
	_words(Look.big, o + Vector2(17, 268), name_, fs, Color(ink, dim + 0.2))
	draw_multiline_string(Look.semi, o + Vector2(17, 292), note if note != "" else line, HORIZONTAL_ALIGNMENT_LEFT, W - 32.0, 20, 4, Color(0.16, 0.14, 0.12, dim))
	if price >= 0 and stamp == "":
		var c := o + Vector2(W - 45, 193)
		draw_set_transform_matrix(xf * Transform2D(-0.16 + 0.10 * _lift, c))
		draw_texture_rect(_star, Rect2(Vector2(-53, -50), Vector2(106, 106)), false, Color(0, 0, 0, 0.35))
		draw_texture_rect(_star, Rect2(Vector2(-53, -53), Vector2(106, 106)), false, Color(0.62, 0.58, 0.52) if broke else Color.WHITE)
		var words := "$%d" % price if price > 0 else "FREE"
		_words(Look.big, Vector2(0, 12), words, 31 if words.length() < 5 else 27, Color("7d1408") if broke else ink, 1)
		draw_set_transform_matrix(xf)
	if kept:
		draw_set_transform_matrix(xf * Transform2D(-0.42, o + Vector2(-6, 118)))
		Look.draw_tape(self, Rect2(0, 0, 112, 32))
		_words(Look.hand, Vector2(56, 24), "KEEP", 23, Look.INK, 1)
		draw_set_transform_matrix(xf)
	if stamp != "":
		var t := clampf(_stamp_t * 7.0, 0.0, 1.0)
		var big := lerpf(2.4, 1.0, t * t)
		draw_set_transform_matrix(xf * Transform2D(-0.24, Vector2.ONE * big, 0.0, o + Vector2(W * 0.5, 170)))
		draw_texture_rect(_stamps[stamp], Rect2(Vector2(-118, -51), Vector2(236, 102)), false, Color(1, 1, 1, t))
		draw_set_transform_matrix(xf)
	if _flash > 0.0:
		draw_rect(Rect2(o, Vector2(W, H)), Color(1, 1, 1, _flash * 0.5))


func _words(f: Font, p: Vector2, words: String, fs: int, col: Color, align := 0) -> void:
	if align > 0:
		var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		p.x -= w * (0.5 if align == 1 else 1.0)
	draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
