class_name Shade
extends MeshInstance3D
## Where on the ground somebody is out of sight of an eye. Asked of the same walls, and at the height of the middle of a car, that
## decide whether it gets them: so what glows here is safe, and every other bit of dark is only dark.

const N := 72                          ## Places either way...
const CELL := 0.75                     ## ...and so far apart.
const ASKS := 320                      ## In one picture.
const ROUND := 25.0                    ## Nobody has to know about places further away than this.
const COLD := Color(0.14, 1.0, 0.50)

static var _sheet: PlaneMesh
var mat := ShaderMaterial.new()
var _dark := PackedByteArray()
var _next := 0
var _img: Image
var _tex: ImageTexture
var _ask := PhysicsRayQueryParameters3D.new()


func _init() -> void:
	if _sheet == null:
		_sheet = PlaneMesh.new()
		_sheet.size = Vector2.ONE * N * CELL
		_sheet.subdivide_width = 53
		_sheet.subdivide_depth = 53
	mesh = _sheet
	_dark.resize(N * N)
	_img = Image.create_from_data(N, N, false, Image.FORMAT_R8, _dark)
	_tex = ImageTexture.create_from_image(_img)
	mat.shader = preload("res://vfx/shade.gdshader")
	mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	mat.set_shader_parameter("dark", _tex)
	mat.set_shader_parameter("size", N * CELL)
	mat.set_shader_parameter("cold", COLD)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true
	visible = false
	layers = 2
	_ask.collision_mask = Inspection.SOLID


func forget() -> void:
	visible = false
	_dark.fill(0)
	_next = 0


## Round somebody, from an eye up there. `tall`: what of them has to be out of sight is so far over the ground. `k`: how bright,
## `soon`: 0 to 1, how little time is left.
func look(eye: Vector3, about: Vector3, tall: float, k: float, soon: float) -> void:
	visible = k > 0.01
	if not visible:
		return
	var data := Game.arena.map.data
	var space := get_world_3d().direct_space_state
	# A place keeps its place in the picture, however far whoever is in the middle goes: only what is new has to be asked.
	var mx := about.x / CELL
	var mz := about.z / CELL
	_ask.from = eye
	for n in ASKS:
		_next = (_next + 1) % (N * N)
		var ix := _next % N
		var iz := _next / N
		var x := (ix + roundf((mx - ix) / N) * N) * CELL
		var z := (iz + roundf((mz - iz) / N) * N) * CELL
		if Vector2(x - about.x, z - about.z).length_squared() > (ROUND + 1.5) * (ROUND + 1.5):
			_dark[_next] = 0
			continue
		_ask.to = Vector3(x, data.height(x, z) + tall, z)
		_dark[_next] = 0 if space.intersect_ray(_ask).is_empty() else 255
	_img.set_data(N, N, false, Image.FORMAT_R8, _dark)
	_tex.update(_img)
	var mid := Vector2(about.x, about.z).round()
	mat.set_shader_parameter("stand", Carpet.ground(data))
	mat.set_shader_parameter("mid", mid)
	mat.set_shader_parameter("about", Vector2(about.x, about.z))
	mat.set_shader_parameter("fade", k)
	mat.set_shader_parameter("soon", soon)
	mat.set_shader_parameter("clock", fmod(Net.now(), 1000.0))
	custom_aabb = AABB(Vector3(mid.x - N * CELL * 0.5, -60.0, mid.y - N * CELL * 0.5), Vector3(N * CELL, 130.0, N * CELL))
