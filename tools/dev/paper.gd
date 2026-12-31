extends RefCounted
## Screens that are drawn by hand (_draw), without a graphics card: takes a copy of a script in which every draw_ call goes
## to this object instead, lets it draw, and writes down what it drew. paper.py paints it. Good enough to judge a layout by,
## headless, while somebody else needs the card.
##   var paper := (load(<this file>) as GDScript).new()
##   var copy := paper.copy("res://ui/board_ui.gd").new()
##   paper.begin(Vector2(1920, 1080)); copy._draw(); paper.save("<file>.json", "<backdrop>.jpg")

var ops: Array = []
var _xf := Transform2D.IDENTITY
var _size := Vector2.ZERO
var _made: Dictionary[String, GDScript] = {}
var alpha := 1.0                       ## As modulate.a of whatever draws now.


## The same script, but it draws on paper. What it uses of the other scripts in `with` draws there, too.
## `swap`: text to put in place of other text first.
func copy(path: String, with: Array[String] = [], swap: Dictionary[String, String] = {}) -> GDScript:
	Engine.set_meta(&"paper", self)
	for p in with:
		if not _made.has(p):
			copy(p)
	var src := FileAccess.get_file_as_string(path)
	for a in swap:
		src = src.replace(a, swap[a])
	var own := RegEx.create_from_string("(?m)^class_name (\\w+)\\s*$").search(src)
	var me := own.get_string(1) if own else ""
	src = src.replace("class_name %s\n" % me, "") if me != "" else src
	# draw_rect(...), on.draw_rect(...) and _page.draw_rect(...) all end up here.
	src = RegEx.create_from_string("(?<![\\w])(?:\\w+\\.)?draw_(rect|string|string_outline|multiline_string|texture_rect|texture_rect_region|colored_polygon|polyline|line|circle|arc|set_transform_matrix|set_transform)\\(").sub(src, "Engine.get_meta(&\"paper\").draw_$1(", true)
	for p in with:
		var c := RegEx.create_from_string("(?m)^class_name (\\w+)\\s*$").search(FileAccess.get_file_as_string(p))
		if c == null:
			continue
		var n := c.get_string(1)
		Engine.set_meta(StringName("paper_" + n), _made[p])
		# Only what draws: constants, colours and fonts are the same in both.
		for f in RegEx.create_from_string("(?m)^static func (\\w+)\\((?:on|c): CanvasItem").search_all(FileAccess.get_file_as_string(p)):
			src = src.replace("%s.%s(" % [n, f.get_string(1)], "Engine.get_meta(&\"paper_%s\").%s(" % [n, f.get_string(1)])
		src = src.replace("%s.sharp(" % n, "Engine.get_meta(&\"paper_%s\").sharp(" % n)
	# What comes back from a call like that has no type of its own.
	src = RegEx.create_from_string("var (\\w+) := (Engine\\.get_meta\\()").sub(src, "var $1: float = $2", true)
	var g := GDScript.new()
	g.source_code = src
	var err := g.reload()
	if err != OK:
		print("PAPER cannot copy %s: %s" % [path, error_string(err)])
	_made[path] = g
	return g


## Lets go of everything, before the game ends.
func done() -> void:
	for m in Engine.get_meta_list():
		if str(m).begins_with("paper"):
			Engine.remove_meta(m)
	_made.clear()


func begin(size: Vector2) -> void:
	ops.clear()
	_xf = Transform2D.IDENTITY
	_size = size
	alpha = 1.0


func save(file: String, back := "") -> void:
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string(JSON.stringify({"size": [_size.x, _size.y], "back": back, "ops": ops}))


func _add(kind: String, d: Dictionary) -> void:
	d["k"] = kind
	d["m"] = [_xf.x.x, _xf.x.y, _xf.y.x, _xf.y.y, _xf.origin.x, _xf.origin.y]
	ops.append(d)


func _col(c: Color) -> Array:
	return [c.r, c.g, c.b, c.a * alpha]


func _pts(p: PackedVector2Array) -> Array:
	var out := []
	for v in p:
		out.append([v.x, v.y])
	return out


func _box(r: Rect2) -> Array:
	return [r.position.x, r.position.y, r.size.x, r.size.y]


func draw_set_transform_matrix(m: Transform2D) -> void:
	_xf = m


func draw_set_transform(p: Vector2, r := 0.0, s := Vector2.ONE) -> void:
	_xf = Transform2D(r, s, 0.0, p)


func draw_rect(r: Rect2, c: Color, filled := true, width := -1.0, _aa := false) -> void:
	_add("rect", {"r": _box(r), "c": _col(c), "f": filled, "w": width})


func draw_line(a: Vector2, b: Vector2, c: Color, width := -1.0, _aa := false) -> void:
	_add("poly", {"p": [[a.x, a.y], [b.x, b.y]], "c": _col(c), "w": width})


func draw_polyline(p: PackedVector2Array, c: Color, width := -1.0, _aa := false) -> void:
	_add("poly", {"p": _pts(p), "c": _col(c), "w": width})


func draw_arc(mid: Vector2, r: float, a: float, b: float, n: int, c: Color, width := -1.0, _aa := false) -> void:
	var p := PackedVector2Array()
	for i in n:
		p.append(mid + Vector2.from_angle(lerpf(a, b, i / float(n - 1))) * r)
	_add("poly", {"p": _pts(p), "c": _col(c), "w": width})


func draw_circle(mid: Vector2, r: float, c: Color, _filled := true, _width := -1.0, _aa := false) -> void:
	var p := PackedVector2Array()
	for i in 48:
		p.append(mid + Vector2.from_angle(TAU * i / 48.0) * r)
	_add("fill", {"p": _pts(p), "c": _col(c)})


func draw_colored_polygon(p: PackedVector2Array, c: Color, _uv := PackedVector2Array(), _tex: Texture2D = null) -> void:
	_add("fill", {"p": _pts(p), "c": _col(c)})


func draw_texture_rect(t: Texture2D, r: Rect2, _tile: bool, c := Color.WHITE, _flip := false) -> void:
	if t and t.resource_path != "":
		_add("pic", {"t": ProjectSettings.globalize_path(t.resource_path), "r": _box(r), "s": [0, 0, t.get_width(), t.get_height()], "c": _col(c)})


func draw_texture_rect_region(t: Texture2D, r: Rect2, s: Rect2, c := Color.WHITE, _flip := false, _clip := true) -> void:
	if t:
		_add("pic", {"t": ProjectSettings.globalize_path(t.resource_path), "r": _box(r), "s": _box(s), "c": _col(c)})


func _text(f: Font, p: Vector2, words: String, align: int, width: float, fs: int, c: Color, rim: int) -> void:
	if align != HORIZONTAL_ALIGNMENT_LEFT and width > 0.0:
		var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		p.x += maxf(0.0, width - w) * (0.5 if align == HORIZONTAL_ALIGNMENT_CENTER else 1.0)
	_add("text", {"f": ProjectSettings.globalize_path(f.resource_path), "p": [p.x, p.y], "t": words, "s": fs, "c": _col(c), "o": rim, "l": width})


func draw_string(f: Font, p: Vector2, words: String, align := 0, width := -1.0, fs := 16, c := Color.WHITE, _j := 3, _d := 0, _o := 0, _over := 0.0) -> void:
	_text(f, p, words, align, width, fs, c, 0)


func draw_string_outline(f: Font, p: Vector2, words: String, align := 0, width := -1.0, fs := 16, rim := 1, c := Color.WHITE, _j := 3, _d := 0, _o := 0, _over := 0.0) -> void:
	_text(f, p, words, align, width, fs, c, rim)


func draw_multiline_string(f: Font, p: Vector2, words: String, align := 0, width := -1.0, fs := 16, most := -1, c := Color.WHITE, _b := 3, _j := 3, _d := 0, _o := 0, _over := 0.0) -> void:
	var line := ""
	var n := 0
	for w in words.split(" "):
		var more := (line + " " + w).strip_edges()
		if line != "" and f.get_string_size(more, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > width:
			_text(f, p + Vector2(0, n * f.get_height(fs)), line, align, width, fs, c, 0)
			n += 1
			line = w
			if most > 0 and n >= most:
				return
		else:
			line = more
	_text(f, p + Vector2(0, n * f.get_height(fs)), line, align, width, fs, c, 0)
