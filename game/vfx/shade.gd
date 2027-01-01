class_name Shade
extends MeshInstance3D
## Where on the ground somebody is out of sight of an eye. Asked of the same walls, and at the height of the middle of a car, that
## decide whether it gets them: so what glows here is safe, and every other bit of dark is only dark.

const N := 54                          ## Places either way...
const CELL := 1.0                      ## ...and so far apart.
const ASKS := 5000.0                   ## In a second: all of it two and a half times...
const MOST := 120                      ## ...and no more than that in one picture.
const ROUND := 25.0                    ## Nobody has to know about places further away than this.
const COLD := Color(0.14, 1.0, 0.50)

static var _sheet: PlaneMesh
static var _posts: MultiMesh
var mat := ShaderMaterial.new()
var rim := ShaderMaterial.new()
var _stands := MultiMeshInstance3D.new()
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
	rim.shader = preload("res://vfx/shade_rim.gdshader")
	_both("dark", _tex)
	_both("size", N * CELL)
	_both("cold", COLD)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true
	visible = false
	layers = 2
	_ask.collision_mask = Inspection.SOLID
	if _posts == null:
		_posts = MultiMesh.new()
		_posts.transform_format = MultiMesh.TRANSFORM_3D
		_posts.mesh = QuadMesh.new()
		_posts.instance_count = N * N
		for i in N * N:
			_posts.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3((i % N - N * 0.5) * CELL, 0.0, (i / N - N * 0.5) * CELL)))
	_stands.multimesh = _posts
	_stands.material_override = rim
	_stands.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_stands.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_stands.layers = 2
	add_child(_stands)


func _both(what: StringName, v: Variant) -> void:
	mat.set_shader_parameter(what, v)
	rim.set_shader_parameter(what, v)


func forget() -> void:
	visible = false
	_dark.fill(0)
	_next = 0


## Round somebody, from an eye up there. `tall`: what of them has to be out of sight is so far over the ground. `k`: how bright,
## `soon`: 0 to 1, how little time is left, `lit`: how much of his light is on. Not bright at all: it only asks, and is ready when it shows.
func look(eye: Vector3, about: Vector3, tall: float, k: float, soon: float, lit: float, dt: float) -> void:
	visible = k > 0.01
	var data := Game.arena.map.data
	var space := get_world_3d().direct_space_state
	# A place keeps its place in the picture, however far whoever is in the middle goes: only what is new has to be asked.
	var mx := about.x / CELL
	var mz := about.z / CELL
	_ask.from = eye
	var left := mini(ceili(ASKS * dt), MOST)
	for n in N * N:
		if left <= 0:
			break
		_next = (_next + 1) % (N * N)
		var ix := _next % N
		var iz := _next / N
		var x := (ix + roundf((mx - ix) / N) * N) * CELL
		var z := (iz + roundf((mz - iz) / N) * N) * CELL
		if Vector2(x - about.x, z - about.z).length_squared() > (ROUND + 1.5) * (ROUND + 1.5):
			_dark[_next] = 0
			continue
		left -= 1
		_ask.to = Vector3(x, data.height(x, z) + tall, z)
		_dark[_next] = 0 if space.intersect_ray(_ask).is_empty() else 255
	if not visible:
		return
	_img.set_data(N, N, false, Image.FORMAT_R8, _dark)
	_tex.update(_img)
	var mid := Vector2(about.x, about.z).round()
	_both("stand", Carpet.ground(data))
	_both("mid", mid)
	_both("about", Vector2(about.x, about.z))
	_both("fade", k)
	_both("soon", soon)
	mat.set_shader_parameter("lit", lit)
	_both("clock", fmod(Net.now(), 1000.0))
	custom_aabb = AABB(Vector3(mid.x - N * CELL * 0.5, -60.0, mid.y - N * CELL * 0.5), Vector3(N * CELL, 130.0, N * CELL))
	_stands.custom_aabb = custom_aabb
