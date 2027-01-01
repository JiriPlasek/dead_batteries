class_name LevelBox
extends PanelContainer
## How hard the evening is going to be. Whoever hosts turns it, the others read it, and everybody sees under it what they have
## made of it so far.

const COLOURS: Array[Color] = [Look.GREEN, Look.AMBER, Look.RED]

var _name := Look.label("", 40, Look.AMBER, Look.big)
var _word := Look.label("", 25, Look.PAPER, Look.bold)
var _says := Look.label("", 23, Look.DIM)
var _mine := Look.label("", 22, Look.TAPE)
var _less: Button
var _more: Button


func _init(host: bool) -> void:
	name = "Level"
	size_flags_horizontal = Control.SIZE_SHRINK_END
	custom_minimum_size.x = 520
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	add_child(box)
	box.add_child(Look.label("HOW HARD" if host else "HOW HARD   (the host decides)", 23, Look.DIM, Look.bold))
	var row := HBoxContainer.new()
	box.add_child(row)
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER if host else HORIZONTAL_ALIGNMENT_LEFT
	if host:
		_less = Look.button("<", _turn.bind(-1), 30)
		_less.name = "Less"
		_more = Look.button(">", _turn.bind(1), 30)
		_more.name = "More"
		row.add_child(_less)
	row.add_child(_name)
	if host:
		row.add_child(_more)
	for l: Label in [_word, _says, _mine]:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = 440
		box.add_child(l)
	fill()


func _turn(d: int) -> void:
	Difficulty.turn(d)
	Net.tell_lobby()
	fill()
	Sfx.ui("level_turn")
	Sfx.hush()
	Sfx.dale("level_" + Difficulty.at().id, 2, 3.0)
	# An arrow that leads nowhere any more would take the focus with it.
	var other := _more if _less.disabled else (_less if _more.disabled else null)
	if other and not get_viewport().gui_get_focus_owner():
		other.grab_focus()


func fill() -> void:
	var l := Difficulty.at()
	_name.text = l.name
	_name.add_theme_color_override("font_color", COLOURS[Difficulty.now])
	_word.text = l.word
	_says.text = l.says
	_mine.text = Career.in_words(l)
	if _less:
		_less.disabled = Difficulty.now == 0
		_more.disabled = Difficulty.now == Difficulty.all.size() - 1
