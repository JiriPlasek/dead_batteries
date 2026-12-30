class_name SunSpot
extends Node3D
## The Magnifying Glass: somebody holds a lens over the table and the sun does the rest.
## Every shot says where the spot is; it fades by itself when nobody does.

const HIGH := 17.0
const LENS := 4.4

var _to := Vector3.ZERO
var _p := Vector3.ZERO
var _fed := 9.0
var _on := 0.0
var _focus := 0.0
var _radius := 3.0
var _glass := Node3D.new()
var _below := MeshInstance3D.new()
var _above := MeshInstance3D.new()
var _low := ShaderMaterial.new()
var _top := ShaderMaterial.new()
var _burn := Decal.new()
var _lamp := OmniLight3D.new()
var _spark := 0.0
var _trace := Vector3.INF
static var _strip: ArrayMesh
static var _parts: Array[Mesh] = []


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for pair: Array in [[_below, _low], [_above, _top]]:
		var m: MeshInstance3D = pair[0]
		var mat: ShaderMaterial = pair[1]
		mat.shader = preload("res://vfx/shaft.gdshader")
		mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
		m.mesh = _ribbon()
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.custom_aabb = AABB(Vector3(-40, -10, -40), Vector3(80, 90, 80))
		m.top_level = true
		add_child(m)
	_build_glass()
	add_child(_glass)
	_burn.texture_emission = preload("res://assets/fx/glow.png")
	_burn.texture_albedo = preload("res://assets/fx/glow.png")
	_burn.modulate = Color(1.0, 0.72, 0.34)
	_burn.albedo_mix = 0.0
	_burn.cull_mask = 1
	add_child(_burn)
	_lamp.light_color = Color(1.0, 0.86, 0.6)
	_lamp.omni_range = 15.0
	_lamp.shadow_enabled = false
	add_child(_lamp)
	visible = false


## Sixteen steps, because a tapered quad smears its picture.
static func _ribbon() -> ArrayMesh:
	if _strip:
		return _strip
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 16:
		var a := i / 16.0
		var b := (i + 1) / 16.0
		for q: Vector2 in [Vector2(0, a), Vector2(1, a), Vector2(1, b), Vector2(0, a), Vector2(1, b), Vector2(0, b)]:
			st.set_uv(q)
			st.add_vertex(Vector3(q.x - 0.5, q.y, 0.0))
	_strip = st.commit()
	return _strip


func _build_glass() -> void:
	if _parts.is_empty():
		var rim := TorusMesh.new()
		rim.inner_radius = LENS - 0.05
		rim.outer_radius = LENS + 0.62
		rim.rings = 56
		rim.ring_segments = 14
		rim.material = CarVisual.part_material("brass")
		var lens := SphereMesh.new()
		lens.radius = LENS
		lens.height = 1.1
		lens.radial_segments = 48
		lens.rings = 12
		var gm := ShaderMaterial.new()
		gm.shader = preload("res://vfx/lens.gdshader")
		lens.material = gm
		var neck := CylinderMesh.new()
		neck.top_radius = 0.34
		neck.bottom_radius = 0.5
		neck.height = 1.6
		neck.material = CarVisual.part_material("brass")
		var grip := CapsuleMesh.new()
		grip.radius = 0.72
		grip.height = 8.5
		var wood := StandardMaterial3D.new()
		wood.albedo_color = Color(0.11, 0.045, 0.02)
		wood.roughness = 0.35
		grip.material = wood
		_parts = [rim, lens, neck, grip]
	for i in _parts.size():
		var m := MeshInstance3D.new()
		m.mesh = _parts[i]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if i != 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if i >= 2:
			m.rotation.x = PI * 0.5
			m.position.z = LENS + (1.2 if i == 2 else 5.9)
		_glass.add_child(m)


func feed(p: Vector3, radius: float, focus: float) -> void:
	if _on <= 0.0:
		_p = p
		_trace = Vector3.INF
	_to = p
	_radius = radius
	_focus = focus
	_fed = 0.0


func _process(dt: float) -> void:
	_fed += dt
	_on = move_toward(_on, 1.0 if _fed < 0.16 else 0.0, dt * (7.0 if _fed < 0.16 else 4.0))
	visible = _on > 0.0
	_below.visible = visible
	_above.visible = visible
	if not visible:
		return
	_p = _p.lerp(_to, 1.0 - exp(-20.0 * dt))
	global_position = _p
	# From over the shoulder of the sun, but never flatter than this or hills get in the way.
	var sun := Game.arena.sky.to_sun()
	var up := (Vector3.UP + Vector3(sun.x, 0.0, sun.z).normalized() * 0.42).normalized()
	var wob := Vector3(sin(Net.now() * 2.1), sin(Net.now() * 3.3) * 0.4, cos(Net.now() * 1.7)) * 0.25
	var mid := _p + up * (HIGH + (1.0 - _on) * 14.0 + (1.0 - _focus) * 3.0) + wob
	_glass.global_transform = Transform3D(_facing(up), mid)
	var bright := _on * _on * (0.45 + 0.55 * _focus)
	_low.set_shader_parameter("a", _p - up * 0.3)
	_low.set_shader_parameter("b", mid)
	_low.set_shader_parameter("ra", maxf(_radius * 0.42, 0.7))
	_low.set_shader_parameter("rb", LENS)
	_low.set_shader_parameter("power", bright * 1.5)
	_top.set_shader_parameter("a", mid)
	_top.set_shader_parameter("b", mid + up * 46.0)
	_top.set_shader_parameter("ra", LENS)
	_top.set_shader_parameter("rb", LENS)
	_top.set_shader_parameter("power", _on * 0.42)
	_top.set_shader_parameter("vanish", 1.0)
	_below.global_position = _p
	_above.global_position = mid
	_burn.size = Vector3(_radius * 2.4, 6.0, _radius * 2.4)
	_burn.emission_energy = bright * 5.0
	_lamp.light_energy = bright * (5.0 + sin(Net.now() * 31.0) * 0.6) * (1.0 if Settings.on("access/flashes") else 0.5)
	_lamp.position = up * 1.6
	_spark -= dt
	if _spark <= 0.0 and _fed < 0.1:
		_spark = 0.028
		var a := randf() * TAU
		var q := _p + Vector3(cos(a), 0.0, sin(a)) * _radius * sqrt(randf()) * 0.7
		q.y = maxf(Game.ground(q), _p.y - 1.0) + 0.1
		Game.vfx.ember(q, Color(1.0, 0.75, 0.35), Vector3.UP * randf_range(2.0, 6.0))
		if randf() < 0.4:
			Game.vfx.smoke(q, 0.7, 0.28 * _focus, Color(0.22, 0.2, 0.18), Vector3.UP * 3.0)
	if _p.distance_squared_to(_trace) > 1.4 or _trace == Vector3.INF:
		_trace = _p
		if _focus > 0.4 and _p.y - Game.ground(_p) < 1.0:
			Game.arena.scorch(_p, _radius * 0.45)


static func _facing(up: Vector3) -> Basis:
	var x := up.cross(Vector3.BACK).normalized()
	return Basis(x, up, x.cross(up))
