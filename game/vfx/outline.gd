class_name Outline
extends RefCounted
## The thin line around enemies and around things to pick up, so that nothing worth shooting or grabbing melts into the sand.

const WIDE: Array[float] = [0.0, 1.45, 2.8]
const FOES: Array[Color] = [Color(1.6, 0.05, 0.02, 0.92), Color(1.5, 1.4, 1.2, 0.85), Color(1.6, 1.1, 0.1, 0.9), Color(0.12, 0.8, 1.9, 0.95)]

static var _foe: ShaderMaterial


static func on() -> bool:
	return Settings.num("access/outline") > 0


static func apply() -> void:
	RenderingServer.global_shader_parameter_set("line_px", WIDE[Settings.num("access/outline")])
	RenderingServer.global_shader_parameter_set("line_foe", FOES[Settings.num("access/outline_colour")])
	CrowdModel.show_lines(on())


## One for all enemies that are machines.
static func foe() -> ShaderMaterial:
	if _foe == null:
		_foe = thing(Color.WHITE)
		_foe.set_shader_parameter("foe", 1.0)
		_foe.set_shader_parameter("back", 0.5)          # Machines have a lot of parts. Only the whole of it gets a line.
	return _foe


static func thing(tint: Color, wide := 1.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://vfx/line.gdshader")
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("wide", wide)
	return m


## Puts it on everything that has a surface below n.
static func around(n: Node, m: ShaderMaterial) -> void:
	for c in n.find_children("*", "MeshInstance3D", true, false):
		(c as MeshInstance3D).material_overlay = m
