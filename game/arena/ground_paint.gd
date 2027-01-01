class_name GroundPaint
extends SubViewport
## A picture of the whole map that things are drawn onto and never wiped off: blood, burns and tyre marks.
## Red is blood, green is burnt, blue is rubber. The ground reads it (terrain.gdshader).

const LAYERS: Dictionary[String, Color] = {"flesh": Color(1, 0, 0), "burn": Color(0, 1, 0), "rubber": Color(0, 0, 1), "slime": Color(0.35, 0, 0), "bug": Color(0, 0, 0.75)}

class Brush extends Node2D:
	var stamps: Array[Array] = []
	var lines: Array[Array] = []

	func _draw() -> void:
		for s in stamps:
			draw_set_transform(s[0], s[1], s[2])
			var src: Rect2 = s[4]
			if src.size.x > 0.0:
				draw_texture_rect_region(s[3], Rect2(-0.5, -0.5, 1, 1), src, s[5])
			else:
				draw_texture_rect(s[3], Rect2(-0.5, -0.5, 1, 1), false, s[5])
		draw_set_transform(Vector2.ZERO)
		for l in lines:
			draw_line(l[0], l[1], l[3], l[2])
		stamps.clear()
		lines.clear()

# One for every picture there will ever be. Each table gets a new one, and with the last material of its kind goes what the
# graphics card has learnt to draw with it: the first tyre mark of every run stood the game still again.
static var _adds: CanvasItemMaterial

var brush := Brush.new()
var k := 1.0
var _blood: Texture2D
var _burn: Texture2D
var _dirty := false
var _wipe := 2


func _init() -> void:
	name = "GroundPaint"
	var n := 4096 if Settings.num("video/quality") >= 2 else 2048
	size = Vector2i(n, n)
	k = n / 449.0
	disable_3d = true
	transparent_bg = false
	render_target_update_mode = SubViewport.UPDATE_ONCE
	render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR
	if _adds == null:
		_adds = CanvasItemMaterial.new()
		_adds.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	brush.material = _adds
	add_child(brush)
	_blood = _tex("blood_decals")
	_burn = _tex("scorch")


static func _tex(id: String) -> Texture2D:
	var p := "res://assets/fx/%s.png" % id
	if ResourceLoader.exists(p):
		return load(p)
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	var gr := Gradient.new()
	gr.colors = PackedColorArray([Color(1, 1, 1, 0.9), Color(1, 1, 1, 0.5), Color(1, 1, 1, 0)])
	gr.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	g.gradient = gr
	return g


func at(p: Vector3) -> Vector2:
	return Vector2(p.x + 224.5, p.z + 224.5) * k


func stamp(p: Vector3, radius: float, dir: Vector3, layer: String, strength := 1.0) -> void:
	if brush.stamps.size() > 160:
		return
	var burn := layer == "burn"
	var tex := _burn if burn else _blood
	var src := Rect2()
	if tex is not GradientTexture2D:
		var cell := tex.get_size() / (Vector2(2, 2) if burn else Vector2(4, 2))
		var i := randi() % 4 if burn else randi() % 8
		if not burn and dir.length_squared() > 1.0:
			i = 1
		src = Rect2(Vector2(i % (2 if burn else 4), i / (2 if burn else 4)) * cell, cell)
	var turn := atan2(dir.z, dir.x) if dir.length_squared() > 1.0 else randf() * TAU
	var c: Color = LAYERS.get(layer, LAYERS["flesh"])
	brush.stamps.append([at(p), turn, Vector2.ONE * radius * 2.0 * k, tex, src, Color(c, strength)])
	_dirty = true


func track(a: Vector3, b: Vector3, width: float, strength: float) -> void:
	if brush.lines.size() < 256:
		brush.lines.append([at(a), at(b), width * k, Color(0, 0, 1, strength)])
		_dirty = true


func _process(_dt: float) -> void:
	if _wipe > 0:
		_wipe -= 1
		if _wipe == 0:
			render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		return
	if _dirty:
		_dirty = false
		brush.queue_redraw()
		render_target_update_mode = SubViewport.UPDATE_ONCE
