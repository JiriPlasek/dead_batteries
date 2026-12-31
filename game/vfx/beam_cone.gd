class_name BeamCone
extends Node3D
## A cone of light straight down from where it hangs. Saucers lift cars with it, the silo has one for a lift.

const SIDES := 40
const STEPS := 10

static var _mesh: ArrayMesh

var power := 0.0
var lamp := SpotLight3D.new()
var _mat := ShaderMaterial.new()
var _node := MeshInstance3D.new()
var _bright := 6.0


## `top` and `low`: how wide it is at either end. `bright`: how strongly it lights what is below, 0 for not at all.
static func make(col: Color, top: float, low: float, bright: float) -> BeamCone:
	var b := BeamCone.new()
	b._bright = bright
	b._mat.shader = preload("res://vfx/beam_cone.gdshader")
	b._mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	b._mat.set_shader_parameter("col", col)
	b._mat.set_shader_parameter("top_r", top)
	b._mat.set_shader_parameter("low_r", low)
	b._node.mesh = _shape()
	b._node.material_override = b._mat
	b._node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	b.add_child(b._node)
	b.lamp.light_color = col
	b.lamp.rotation.x = -PI * 0.5
	b.lamp.spot_attenuation = 1.0
	b.lamp.spot_angle_attenuation = 0.7
	b.lamp.light_volumetric_fog_energy = 0.4
	b.lamp.shadow_enabled = false
	b.lamp.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	b.lamp.visible = false
	b.add_child(b.lamp)
	b.visible = false
	b.reach(8.0, 0.0)
	b.set_meta("low", low)
	return b


## So long and so bright from now on.
func reach(tall: float, how: float) -> void:
	power = how
	visible = how > 0.01
	if not visible:
		return
	_mat.set_shader_parameter("tall", tall)
	_mat.set_shader_parameter("power", how)
	var low := float(get_meta("low", 3.0))
	_node.custom_aabb = AABB(Vector3(-low, -tall, -low), Vector3(low * 2.0, tall, low * 2.0))
	lamp.visible = _bright > 0.0
	lamp.light_energy = _bright * how
	lamp.spot_range = tall * 1.35
	lamp.spot_angle = rad_to_deg(atan(low * 1.15 / tall))


static func _shape() -> ArrayMesh:
	if _mesh:
		return _mesh
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in SIDES:
		for j in STEPS:
			for q: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				st.set_uv(Vector2(float(i + q.x) / SIDES, float(j + q.y) / STEPS))
				st.set_normal(Vector3.UP)
				st.add_vertex(Vector3(cos(TAU * (i + q.x) / SIDES), -float(j + q.y) / STEPS, sin(TAU * (i + q.x) / SIDES)))
	_mesh = st.commit()
	return _mesh
