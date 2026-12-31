class_name ReviveRing
extends Node3D
## The circle around a dead car: stay inside it and the driver comes back. What is drawn is what counts, on any ground.

const PARTS := 72
const BAND := 0.9                      ## How far the painted edge reaches inwards.
const COL := Color(0.36, 0.95, 0.10)

var car: Car
var _wall := MeshInstance3D.new()
var _mesh := ArrayMesh.new()
var _look := ShaderMaterial.new()
var _fill := Decal.new()
var _rim := Decal.new()
var _hum: AudioStreamPlayer3D
var _laid := Vector3.INF
var _wait := 0.0
var _seen := 0.0
var _busy := 0.0


static func make(c: Car) -> ReviveRing:
	var r := ReviveRing.new()
	r.car = c
	return r


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_look.shader = preload("res://vfx/revive_ring.gdshader")
	_look.set_shader_parameter("col", COL)
	_wall.mesh = _mesh
	_wall.material_override = _look
	_wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_wall.top_level = true
	add_child(_wall)
	for d: Decal in [_rim, _fill]:
		var pics := Vfx._warn_pictures(d == _rim)
		d.texture_albedo = pics[0]
		d.texture_emission = pics[1]
		d.modulate = COL
		d.cull_mask = 1
		d.normal_fade = 0.35
		d.upper_fade = 0.05
		d.lower_fade = 0.05
		d.visible = false
		d.top_level = true
		add_child(d)
	_hum = Sfx.loop3d("jumpstart_loop", self)
	Sfx.level(_hum, 0.0)


func _physics_process(dt: float) -> void:
	_wait -= dt
	if _wait <= 0.0 and car.global_position.distance_squared_to(_laid) > 0.36:
		_wait = 0.2
		_lay()


## Follows the ground, a roof or the bottom of the drain, whatever the car came to rest on.
func _lay() -> void:
	_laid = car.global_position
	var space := get_world_3d().direct_space_state
	var data := Game.arena.map.data
	var ray := PhysicsRayQueryParameters3D.new()
	ray.collision_mask = 1
	var low := data.tunnel_at(_laid) >= 0.0
	var at := func(a: float, r: float) -> Vector3:
		var p := Vector3(_laid.x + sin(a) * r, _laid.y, _laid.z + cos(a) * r)
		var g := data.height(p.x, p.z)
		if not low and g > _laid.y + 3.4:
			return Vector3(p.x, g, p.z)
		ray.from = p + Vector3.UP * 3.5
		ray.to = p - Vector3.UP * 9.0
		var hit := space.intersect_ray(ray)
		return hit["position"] if not hit.is_empty() else Vector3(p.x, maxf(g, _laid.y - 9.0) if not low else _laid.y, p.z)
	var pts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	var good: Array[bool] = []
	for i in PARTS + 1:
		var a := TAU * i / PARTS
		var inner: Vector3 = at.call(a, Cars.REVIVE_REACH - BAND)
		var foot: Vector3 = at.call(a, Cars.REVIVE_REACH)
		pts.append(inner + Vector3.UP * 0.09)
		pts.append(foot + Vector3.UP * 0.07)
		pts.append(foot + Vector3.UP * 1.7)
		for v: float in [0.0, 0.5, 1.0]:
			uvs.append(Vector2(float(i) / PARTS, v))
		# Up a cliff or down a hole it does not reach, so it is not drawn there either.
		good.append(absf(foot.y - _laid.y) < 5.8)
		if i > 0 and good[i] and good[i - 1]:
			var k := i * 3 - 3
			for q in 2:
				idx.append_array(PackedInt32Array([k + q, k + q + 3, k + q + 1, k + q + 1, k + q + 3, k + q + 4]))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pts
	arr[Mesh.ARRAY_TEX_UV] = uvs
	arr[Mesh.ARRAY_INDEX] = idx
	_mesh.clear_surfaces()
	if not idx.is_empty():
		_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var wide := Cars.REVIVE_REACH * 2.0 / 0.97
	_rim.global_position = _laid
	_rim.size = Vector3(wide, 11.6, wide)
	_fill.global_position = _laid


## Quiet while nobody is there, or it would paint half the map green. It wakes up when somebody drives in.
func _process(dt: float) -> void:
	if _laid == Vector3.INF:
		return
	var some := false
	for c: Car in Game.cars.all.values():
		some = some or c.alive
	_seen = move_toward(_seen, 1.0 if some and not car.alive else 0.0, dt * 3.0)
	_busy = lerpf(_busy, 1.0 if car.helped > 0 else 0.0, 1.0 - exp(-9.0 * dt))
	var beat := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.0042)
	_look.set_shader_parameter("power", _seen * lerpf(0.55 + 0.15 * beat, 0.85, _busy))
	_look.set_shader_parameter("done", car.revive)
	_rim.visible = _seen > 0.01
	_rim.albedo_mix = 0.55 * _seen
	_rim.emission_energy = _seen * lerpf(0.10 + 0.08 * beat, 0.30, _busy)
	# It fills from the car outwards. When it reaches the edge, that was it.
	var wide := Cars.REVIVE_REACH * 2.0 * sqrt(clampf(car.revive, 0.0, 1.0))
	_fill.visible = _seen > 0.01 and car.revive > 0.01
	_fill.size = Vector3(maxf(wide, 0.1), 11.6, maxf(wide, 0.1))
	_fill.albedo_mix = 0.30 * _seen
	_fill.emission_energy = _seen * (0.05 + 0.07 * _busy)
	global_position = _laid
	Sfx.level(_hum, _busy * _seen, 0.85 + 0.5 * car.revive)
