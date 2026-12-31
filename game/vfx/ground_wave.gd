class_name GroundWave
extends MeshInstance3D
## The picture of a boss's ground wave. What it does to cars is in enemies/boss.gd.

const SEGMENTS := 128
const ROWS: Array[float] = [0.0, 0.3, 0.5, 0.65, 0.76, 0.84, 0.9, 0.95, 1.0]

static var _ring: ArrayMesh
var _at := Vector3.ZERO
var _t0 := 0.0
var _speed := 24.0
var _reach := 40.0
var _mat := ShaderMaterial.new()
var _puff := 0.0


func setup(at: Vector3, t0: float, speed: float, reach: float) -> void:
	_at = at
	_t0 = t0
	_speed = speed
	_reach = reach
	if _ring == null:
		_ring = _make()
	mesh = _ring
	_mat.shader = preload("res://vfx/ground_wave.gdshader")
	_mat.set_shader_parameter("heights", Game.vfx.heights)
	_mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
	_mat.set_shader_parameter("at", at)
	_mat.set_shader_parameter("dust", Game.vfx.dust_colour().darkened(0.12))
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	custom_aabb = AABB(at - Vector3(reach + 6.0, 60.0, reach + 6.0), Vector3(reach * 2.0 + 12.0, 120.0, reach * 2.0 + 12.0))


static func _make() -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var n := ROWS.size()
	for i in SEGMENTS + 1:
		for k in ROWS:
			v.append(Vector3.ZERO)
			uv.append(Vector2(float(i) / SEGMENTS, k))
	for i in SEGMENTS:
		for k in n - 1:
			var a := i * n + k
			idx.append_array([a, a + 1, a + n, a + 1, a + n + 1, a + n])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = idx
	var normals := PackedVector3Array()
	normals.resize(v.size())
	normals.fill(Vector3.UP)
	arr[Mesh.ARRAY_NORMAL] = normals
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _process(dt: float) -> void:
	var r := maxf((Net.now() - _t0) * _speed, 0.0)
	if r > _reach + 2.0:
		queue_free()
		return
	_mat.set_shader_parameter("radius", r)
	_mat.set_shader_parameter("fade", 1.0 - smoothstep(_reach * 0.72, _reach, r))
	# Loose stuff thrown up along the front, only where somebody is looking.
	_puff += dt * minf(r * 16.0, 330.0)
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye := cam.global_position
	while _puff > 1.0:
		_puff -= 1.0
		var a := randf() * TAU
		var d := Vector3(cos(a), 0.0, sin(a))
		var p := _at + d * (r + randf_range(-1.2, 0.2))
		if p.distance_squared_to(eye) > 3600.0:
			continue
		p.y = Game.ground(p) + randf_range(0.1, 0.8)
		Game.vfx.dust(p, d * _speed * randf_range(0.55, 0.85) + Vector3.UP * randf_range(1.0, 3.5), randf_range(0.7, 1.7), 0.75, 0.42)
		if randf() < 0.16:
			Game.vfx.chunks("rock", p, d * _speed * 0.5 + Vector3.UP * randf_range(3.0, 7.0), 1)
