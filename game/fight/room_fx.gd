class_name RoomFx
extends Node3D
## What flies about when people hit each other, at the size of people: drops that leave a mark where they land, spit, teeth,
## glass, dust. Few enough of everything to be moved one by one.

const DROPS := 260
const MARKS := 260
const BITS := 90
const G := 9.8

class Drop:
	var p := Vector3.ZERO
	var v := Vector3.ZERO
	var size := 0.006
	var t := 0.0
	var red := true

class Bit:
	var p := Vector3.ZERO
	var v := Vector3.ZERO
	var spin := Vector3.ZERO
	var turn := Basis.IDENTITY
	var size := 0.01
	var kind := 0                          ## 0 tooth, 1 glass.
	var t := 0.0

var _drops: Array[Drop] = []
var _bits: Array[Bit] = []
var _drop_mm := MultiMesh.new()
var _mark_mm := MultiMesh.new()
var _tooth_mm := MultiMesh.new()
var _glass_mm := MultiMesh.new()
var _marks := 0
var _next := 0
var _puffs: GPUParticles3D
var _stains: Array = []                    ## Bones with a decal on them. They go when their person goes.
var _pools: Array[Array] = []              ## Growing: index of the mark, size it ends up at, age.
var _rng := RandomNumberGenerator.new()

static var _bottle: PackedScene
static var _cuts: Array[ImageTexture] = []


func _init() -> void:
	name = "Fx"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var ball := SphereMesh.new()
	ball.radius = 0.5
	ball.height = 1.0
	ball.radial_segments = 8
	ball.rings = 4
	var wet := StandardMaterial3D.new()
	wet.vertex_color_use_as_albedo = true
	wet.roughness = 0.12
	wet.metallic_specular = 0.7
	_field(_drop_mm, ball, wet, DROPS, true)
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE
	var stain := ShaderMaterial.new()
	stain.shader = preload("res://vfx/floor_blood.gdshader")
	stain.set_shader_parameter("book", preload("res://assets/fx/blood_decals.png"))
	_field(_mark_mm, flat, stain, MARKS, false)
	var tooth := CapsuleMesh.new()
	tooth.radius = 0.34
	tooth.height = 1.3
	tooth.radial_segments = 7
	tooth.rings = 2
	var ivory := StandardMaterial3D.new()
	ivory.albedo_color = Color(0.86, 0.80, 0.66)
	ivory.roughness = 0.3
	_field(_tooth_mm, tooth, ivory, BITS, false)
	var shard := PrismMesh.new()
	shard.size = Vector3(1.0, 1.4, 0.12)
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.16, 0.22, 0.08)
	glass.roughness = 0.05
	glass.metallic_specular = 0.9
	_field(_glass_mm, shard, glass, BITS, false)


func _field(mm: MultiMesh, mesh: Mesh, mat: Material, n: int, col: bool) -> void:
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = col
	mm.use_custom_data = mm == _mark_mm
	mm.mesh = mesh
	mm.instance_count = n
	mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-7, -0.5, -7), Vector3(14, 5, 18))
	mi.layers = 1 | Room.LAYER | Room.LOOSE
	add_child(mi)


static func gore() -> int:
	return int(Settings.num("access/gore"))


## Nothing flies any more. What lies there stays there.
func settle() -> void:
	_drops.clear()
	_drop_mm.visible_instance_count = 0
	for q in _pools:
		q[2] = maxf(float(q[2]), 6.0)
	for b in _bits:
		b.t = 3.0
		b.p.y = b.size * 0.5


func clear() -> void:
	_drops.clear()
	_bits.clear()
	_pools.clear()
	_marks = 0
	_next = 0
	for mm: MultiMesh in [_drop_mm, _mark_mm, _tooth_mm, _glass_mm]:
		mm.visible_instance_count = 0
	for x: Variant in _stains:
		if is_instance_valid(x):
			(x as Node).queue_free()
	_stains.clear()


# --- Making a mess --------------------------------------------------------------------------------------------------------------

func _spray(at: Vector3, v: Vector3, n: int, red: bool, size_: float, wide: float) -> void:
	for i in n:
		if _drops.size() >= DROPS:
			_drops.pop_front()
		var d := Drop.new()
		d.p = at + _any() * 0.02
		d.v = v * _rng.randf_range(0.45, 1.25) + _any() * wide
		d.size = size_ * _rng.randf_range(0.5, 1.5)
		d.red = red
		_drops.append(d)


func _any() -> Vector3:
	return Vector3(_rng.randfn(), _rng.randfn(), _rng.randfn()) * 0.5


func blood(at: Vector3, v: Vector3, n: int) -> void:
	if gore() == 0:
		spit(at, v, n / 2)
		return
	_spray(at, v, n if gore() > 1 else n / 2, true, 0.0085, 0.9)


func spit(at: Vector3, v: Vector3, n: int) -> void:
	_spray(at, v, n, false, 0.0045, 0.8)


func teeth(at: Vector3, v: Vector3, n: int) -> void:
	for i in n:
		_throw_bit(at, v * _rng.randf_range(0.7, 1.3) + _any() * 0.6, 0.0085, 0)


func glass(at: Vector3, v: Vector3) -> void:
	for i in 14:
		_throw_bit(at, v + _any() * 2.2 + Vector3.UP * 0.8, _rng.randf_range(0.010, 0.032), 1)
	spit(at, v, 10)


func _throw_bit(at: Vector3, v: Vector3, size_: float, kind: int) -> void:
	if _bits.size() >= BITS:
		_bits.pop_front()
	var b := Bit.new()
	b.p = at
	b.v = v
	b.kind = kind
	b.size = size_
	b.turn = Basis.from_euler(Vector3(_rng.randf(), _rng.randf(), _rng.randf()) * TAU)
	b.spin = _any() * 22.0
	_bits.append(b)


func dust(at: Vector3) -> void:
	if _puffs == null:
		_puffs = GPUParticles3D.new()
		_puffs.amount = 24
		_puffs.lifetime = 0.9
		_puffs.one_shot = true
		_puffs.explosiveness = 1.0
		_puffs.emitting = false
		_puffs.fixed_fps = 60
		var m := ParticleProcessMaterial.new()
		m.direction = Vector3.UP
		m.spread = 88.0
		m.initial_velocity_min = 0.5
		m.initial_velocity_max = 1.5
		m.damping_min = 1.8
		m.damping_max = 2.6
		m.gravity = Vector3(0, 0.1, 0)
		m.scale_min = 0.5
		m.scale_max = 1.2
		var c := CurveTexture.new()
		var cv := Curve.new()
		cv.add_point(Vector2(0, 0.35))
		cv.add_point(Vector2(1, 1.0))
		c.curve = cv
		m.scale_curve = c
		var g := GradientTexture1D.new()
		var gr := Gradient.new()
		gr.colors = PackedColorArray([Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.16), Color(1, 1, 1, 0.0)])
		gr.offsets = PackedFloat32Array([0.0, 0.12, 1.0])
		g.gradient = gr
		m.color_ramp = g
		_puffs.process_material = m
		var q := QuadMesh.new()
		q.size = Vector2(0.42, 0.42)
		var pm := StandardMaterial3D.new()
		pm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		pm.vertex_color_use_as_albedo = true
		pm.albedo_color = Color(0.62, 0.56, 0.47)
		pm.albedo_texture = preload("res://assets/fx/glow.png")
		pm.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
		pm.proximity_fade_enabled = true
		pm.proximity_fade_distance = 0.15
		q.material = pm
		_puffs.draw_pass_1 = q
		_puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_puffs)
	_puffs.position = Vector3(at.x, 0.05, at.z)
	_puffs.restart()


## A mark on the floor. `cell` is one of the eight pictures.
func mark(at: Vector3, size_: float, cell: int, turn: float, dark := 0.0) -> int:
	if gore() == 0:
		return -1
	var i := _next
	_next = (_next + 1) % MARKS
	_marks = maxi(_marks, _next if _next > 0 else MARKS)
	_mark_mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, turn).scaled(Vector3(size_, 1.0, size_)), Vector3(at.x, 0.0015 + 0.00001 * i, at.z)))
	_mark_mm.set_instance_custom_data(i, Color(cell, dark, 0, 0))
	_mark_mm.visible_instance_count = _marks
	return i


## What runs out of somebody who is lying there.
func pool(at: Vector3) -> void:
	if gore() < 1:
		return
	var i := mark(Vector3(at.x, 0, at.z), 0.05, 4, _rng.randf() * TAU, 0.2)
	if i >= 0:
		_pools.append([i, _rng.randf_range(0.42, 0.62), 0.0, Vector3(at.x, 0, at.z), _rng.randf() * TAU])


## Blood that stays on somebody.
func stain(p: Person, bone: String, at: Vector3, size_: float) -> void:
	if gore() == 0:
		return
	if _cuts.is_empty():
		_cut_out()
	if _stains.size() > 80:
		var old: Variant = _stains.pop_front()
		if is_instance_valid(old):
			(old as Node).queue_free()
	var b := p.body.bone(bone)
	var ba := BoneAttachment3D.new()
	p.skel.add_child(ba)
	ba.bone_name = bone
	var d := Decal.new()
	d.texture_albedo = _cuts[_rng.randi() % _cuts.size()]
	d.modulate = Color(0.46, 0.014, 0.010)
	d.size = Vector3(size_, 0.16, size_) * p.size
	d.cull_mask = Room.LOOSE
	d.upper_fade = 0.02
	d.lower_fade = 0.02
	d.normal_fade = 0.15
	d.distance_fade_enabled = false
	ba.add_child(d)
	# Looks at the body from the front, a little from above.
	var fwd := -p.global_basis.z.normalized()
	var up := (fwd + Vector3.UP * 0.15).normalized()
	var x := up.cross(Vector3.UP).normalized()
	var here := Transform3D(Basis(x, up, x.cross(up)).rotated(up, _rng.randf() * TAU), at + fwd * 0.03)
	d.transform = p.body.at(b).affine_inverse() * here
	_stains.append(ba)


## The floor's marks, one by one, for projecting onto people.
static func _cut_out() -> void:
	var img := (preload("res://assets/fx/blood_decals.png") as Texture2D).get_image()
	if img.is_compressed():
		img.decompress()
	var w := img.get_width() / 4
	for c: Vector2i in [Vector2i(0, 0), Vector2i(2, 0), Vector2i(1, 1), Vector2i(2, 1), Vector2i(3, 1)]:
		var part := img.get_region(Rect2i(c.x * w, c.y * w, w, w))
		part.resize(128, 128, Image.INTERPOLATE_LANCZOS)
		part.convert(Image.FORMAT_RGBA8)
		for y in 128:
			for x in 128:
				var q := part.get_pixel(x, y)
				var k := 1.25 - 0.55 * q.r
				part.set_pixel(x, y, Color(k * 0.8, k * 0.8, k * 0.8, q.a))
		part.generate_mipmaps()
		_cuts.append(ImageTexture.create_from_image(part))


static func bottle() -> Node3D:
	if _bottle == null and ResourceLoader.exists("res://assets/room/props/beer_bottle.glb"):
		_bottle = load("res://assets/room/props/beer_bottle.glb")
	if _bottle:
		var n := _bottle.instantiate() as Node3D
		Surfaces.dress(n)
		for m in n.find_children("*", "MeshInstance3D", true, false):
			(m as MeshInstance3D).layers |= Room.LAYER | Room.LOOSE
		return n
	var mi := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.bottom_radius = 0.032
	c.top_radius = 0.016
	c.height = 0.22
	c.radial_segments = 10
	mi.mesh = c
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.20, 0.11, 0.03)
	m.roughness = 0.08
	mi.material_override = m
	mi.layers = 1 | Room.LAYER | Room.LOOSE
	return mi


# --- Moving it ---------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	var i := 0
	while i < _drops.size():
		var d := _drops[i]
		d.t += dt
		d.v.y -= G * dt
		d.v *= 1.0 - dt * 0.6
		d.p += d.v * dt
		if d.p.y <= 0.004 or d.t > 2.0:
			if d.p.y <= 0.02 and d.red and _rng.randf() < 0.55:
				var fast := Vector2(d.v.x, d.v.z).length()
				var size_ := d.size * _rng.randf_range(5.0, 11.0)
				if fast > 1.2:
					mark(d.p, size_ * 1.5, 1, atan2(-d.v.z, d.v.x))
				else:
					mark(d.p, size_ * (2.0 if _rng.randf() < 0.12 else 1.0), [0, 5, 6, 2][_rng.randi() % 4], _rng.randf() * TAU)
			_drops.remove_at(i)
			continue
		var sp := d.v.length()
		var along := d.v / maxf(sp, 0.001)
		var side := along.cross(Vector3.RIGHT if absf(along.x) < 0.9 else Vector3.UP).normalized()
		var b := Basis(side, along, side.cross(along)).scaled_local(Vector3(d.size, d.size * (1.0 + sp * 0.55), d.size))
		_drop_mm.set_instance_transform(i, Transform3D(b, d.p))
		_drop_mm.set_instance_color(i, Color(0.26, 0.006, 0.004) if d.red else Color(0.75, 0.78, 0.76))
		i += 1
	_drop_mm.visible_instance_count = _drops.size()
	var nt := 0
	var ng := 0
	for b in _bits:
		if b.t < 3.0:
			b.t += dt
			b.v.y -= G * dt
			b.p += b.v * dt
			b.turn = Basis.from_euler(b.spin * dt) * b.turn
			if b.p.y < b.size * 0.5:
				b.p.y = b.size * 0.5
				if b.v.y < -0.4:
					Sfx.at("tooth_tick" if b.kind == 0 else "glass_tinkle", b.p, -5.0 if b.kind == 0 else -10.0)
				b.v = Vector3(b.v.x * 0.55, -b.v.y * 0.35, b.v.z * 0.55)
				b.spin *= 0.5
				if b.v.length() < 0.25:
					b.t = 3.0
		var mm := _tooth_mm if b.kind == 0 else _glass_mm
		var k := nt if b.kind == 0 else ng
		mm.set_instance_transform(k, Transform3D(b.turn.scaled_local(Vector3.ONE * b.size), b.p))
		if b.kind == 0:
			nt += 1
		else:
			ng += 1
	_tooth_mm.visible_instance_count = nt
	_glass_mm.visible_instance_count = ng
	for q in _pools:
		q[2] = float(q[2]) + dt
		var s := float(q[1]) * (1.0 - exp(-float(q[2]) * 0.55))
		var at: Vector3 = q[3]
		_mark_mm.set_instance_transform(int(q[0]), Transform3D(Basis(Vector3.UP, float(q[4])).scaled(Vector3(s, 1.0, s)), Vector3(at.x, 0.0014, at.z)))
