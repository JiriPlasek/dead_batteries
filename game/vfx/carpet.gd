class_name Carpet
extends MeshInstance3D
## A red carpet on the ground, along places that are still to come.

const SPOTS := 14                      ## As many as in the shader.
const SIDE := 132.0                    ## So much ground it can cover...
const CELLS := 66                      ## ...in so many squares either way.

static var _sheet: PlaneMesh
static var _stand: Dictionary[MapData, Texture2D] = {}
var mat := ShaderMaterial.new()


func _init(wide := 25.0, lanes := 5.0) -> void:
	if _sheet == null:
		_sheet = PlaneMesh.new()
		_sheet.size = Vector2(SIDE, SIDE)
		_sheet.subdivide_width = CELLS - 1
		_sheet.subdivide_depth = CELLS - 1
	mesh = _sheet
	mat.shader = preload("res://vfx/carpet.gdshader")
	mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	mat.set_shader_parameter("wide", wide)
	mat.set_shader_parameter("lanes", lanes)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	top_level = true
	visible = false


## The ground of this map, edge of the table and all.
static func ground(data: MapData) -> Texture2D:
	if not _stand.has(data):
		_stand.clear()
		_stand[data] = ImageTexture.create_from_image(Image.create_from_data(MapData.M, MapData.M, false, Image.FORMAT_RF, data.stand.to_byte_array()))
	return _stand[data]


## Along these places: the first where it is now, and so on in even steps.
func roll_out(spots: PackedVector2Array, k: float) -> void:
	visible = k > 0.01 and not spots.is_empty()
	if not visible:
		return
	var low := spots[0]
	var high := spots[0]
	for s in spots:
		low = low.min(s)
		high = high.max(s)
	while spots.size() < SPOTS:
		spots.append(spots[spots.size() - 1])
	var mid := ((low + high) * 0.5).round()
	mat.set_shader_parameter("stand", ground(Game.arena.map.data))
	mat.set_shader_parameter("spots", spots)
	mat.set_shader_parameter("mid", mid)
	mat.set_shader_parameter("fade", k)
	mat.set_shader_parameter("clock", fmod(Net.now(), 1000.0))
	custom_aabb = AABB(Vector3(mid.x - SIDE * 0.5, -60.0, mid.y - SIDE * 0.5), Vector3(SIDE, 130.0, SIDE))
