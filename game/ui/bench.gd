class_name Bench
extends SubViewportContainer
## Dale's workbench: your car under the lamp, things being bolted onto it, crates being opened. A small world of its own.

signal bolted

var vp := SubViewport.new()
var cam := Camera3D.new()
var turn := Node3D.new()               ## The car stands on this.
var vis: CarVisual
var _key := ""
var _angle := 0.7
var _spin := 0.22
var _drag := false
var _lamp := SpotLight3D.new()
var _glow := OmniLight3D.new()
var _shake := 0.0
var _flicker := 0.0
var _sparks: GPUParticles3D
var _dust: GPUParticles3D
var _falling: Node3D                   ## The gun on its way down.
var _fall_t := 1.0
var _fall_to := Vector3.ZERO
var _big := 1.0                        ## How big the car is meant to be...
var _shown := 1.0                      ## ...and is right now: it swells and shrinks in front of your eyes.
var _swell := 0.0
var _heavy := false

# The crate
var crate: Node3D
var lid: Node3D
var _crate_t := -1.0
var _crate_col := Color.WHITE
var _open_t := 0.0
var _shut := true


func _init() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_PASS
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	vp.audio_listener_enable_3d = false
	add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.010, 0.008)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.36, 0.42, 0.55)
	env.ambient_light_energy = 0.16
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.1
	env.ssao_enabled = true
	env.ssao_intensity = 2.5
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_bloom = 0.06
	env.fog_enabled = true
	env.fog_light_color = Color(0.02, 0.017, 0.013)
	env.fog_density = 0.028
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	_furnish()
	vp.add_child(turn)
	cam.fov = 30.0
	vp.add_child(cam)
	_lamp.position = Vector3(1.2, 9.5, 1.5)
	_lamp.rotation_degrees = Vector3(-90, 0, 0)
	_lamp.light_color = Color(1.0, 0.80, 0.55)
	_lamp.light_energy = 26.0
	_lamp.spot_range = 22.0
	_lamp.spot_angle = 38.0
	_lamp.spot_angle_attenuation = 0.7
	_lamp.shadow_enabled = true
	_lamp.shadow_blur = 1.6
	_lamp.light_size = 0.4
	vp.add_child(_lamp)
	var rim := SpotLight3D.new()
	rim.position = Vector3(-7.0, 5.0, -8.0)
	rim.light_color = Color(0.35, 0.6, 1.0)
	rim.light_energy = 14.0
	rim.spot_range = 24.0
	rim.spot_angle = 34.0
	vp.add_child(rim)
	rim.look_at_from_position(rim.position, Vector3(0, 1.0, 0))
	var fill := OmniLight3D.new()
	fill.position = Vector3(6.0, 3.0, 8.0)
	fill.light_color = Color(1.0, 0.62, 0.4)
	fill.light_energy = 1.1
	fill.omni_range = 16.0
	vp.add_child(fill)
	_glow.light_energy = 0.0
	_glow.omni_range = 11.0
	_glow.position = Vector3(0, 1.0, 0)
	vp.add_child(_glow)
	_sparks = _burst(90, 0.75, Color(1.0, 0.66, 0.25), 9.0)
	_dust = _burst(26, 1.4, Color(0.55, 0.48, 0.38, 0.35), 2.2)


func _mat(tex: String, scale_: float, tint := Color.WHITE, rough := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var p := "res://assets/textures/%s/%s_%s.jpg"
	m.albedo_texture = load(p % [tex, tex, "diff"])
	m.normal_enabled = true
	m.normal_texture = load(p % [tex, tex, "nor"])
	m.roughness_texture = load(p % [tex, tex, "arm"])
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.roughness = rough
	m.uv1_triplanar = true
	m.uv1_scale = Vector3.ONE * scale_
	m.albedo_color = tint
	return m


func _slab(size_: Vector3, at: Vector3, m: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size_
	b.material = m
	var mi := MeshInstance3D.new()
	mi.mesh = b
	mi.position = at
	vp.add_child(mi)
	return mi


func _furnish() -> void:
	var top := _mat("plywood", 0.12, Color(0.55, 0.45, 0.36))
	_slab(Vector3(34, 1.0, 17), Vector3(0, -0.5, -1.0), top)
	_slab(Vector3(34, 1.8, 0.8), Vector3(0, -0.6, 7.8), _mat("weathered_planks", 0.2, Color(0.5, 0.42, 0.34)))
	_slab(Vector3(40, 24, 0.6), Vector3(0, 9.0, -10.5), _mat("painted_worn_brick", 0.10, Color(0.42, 0.40, 0.36)))
	# The sign in the window, as seen from the wrong side of the counter.
	_neon("OPEN", Vector3(-4.7, 3.5, -10.1), 130, Color(1.0, 0.10, 0.05))
	_neon("unfortunately", Vector3(-4.5, 2.55, -10.1), 52, Color(0.10, 0.45, 1.0))
	# A cutting mat and what fell out of the last car.
	_slab(Vector3(8.6, 0.06, 6.4), Vector3(0, 0.03, 0), _mat("metal_plate_02", 0.35, Color(0.16, 0.24, 0.17)))
	for k: Array in [["battery_aa", Vector3(5.6, 0.27, -2.6), Vector3(0, 0.5, PI * 0.5)], ["battery_aa", Vector3(6.4, 0.27, -1.2), Vector3(0, 1.9, PI * 0.5)], ["battery_d", Vector3(-5.8, 0.6, -3.4), Vector3.ZERO]]:
		var p := "res://assets/pickups/%s.glb" % k[0]
		if ResourceLoader.exists(p):
			var n := (load(p) as PackedScene).instantiate() as Node3D
			n.position = k[1]
			n.rotation = k[2]
			vp.add_child(n)


func _neon(words: String, at: Vector3, fs: int, col: Color) -> void:
	for k in 2:
		var l := Label3D.new()
		l.text = words
		l.font = Look.hand if fs < 100 else Look.big
		l.font_size = fs
		l.pixel_size = 0.0105
		l.outline_size = 0 if k == 0 else 10
		l.modulate = Color(col.r * 1.7 + 0.12, col.g * 1.7 + 0.12, col.b * 1.7 + 0.12) if k == 0 else Color(col, 0.0)
		l.outline_modulate = Color(col.r * 1.2, col.g * 1.2, col.b * 1.2, 0.55)
		l.position = at - Vector3(0, 0, 0.05 * k)
		l.rotation.z = 0.03
		l.render_priority = -k
		l.outline_render_priority = -k - 1
		vp.add_child(l)
	var o := OmniLight3D.new()
	o.light_color = col
	o.light_energy = 2.2
	o.omni_range = 6.5
	o.position = at + Vector3(0, 0, 1.3)
	vp.add_child(o)


func _burst(n: int, life: float, col: Color, power: float) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = n
	g.lifetime = life
	g.one_shot = true
	g.emitting = false
	g.explosiveness = 0.95
	g.fixed_fps = 60
	var m := ParticleProcessMaterial.new()
	m.direction = Vector3.UP
	m.spread = 78.0
	m.initial_velocity_min = power * 0.35
	m.initial_velocity_max = power
	m.gravity = Vector3(0, -16.0 if power > 4.0 else -0.6, 0)
	m.damping_min = 1.0
	m.damping_max = 3.0
	m.scale_min = 0.5
	m.scale_max = 1.3
	m.color = col
	var fade := Curve.new()
	fade.add_point(Vector2(0, 1))
	fade.add_point(Vector2(1, 0))
	var ft := CurveTexture.new()
	ft.curve = fade
	m.scale_curve = ft
	g.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2.ONE * (0.075 if power > 4.0 else 0.9)
	var dm := StandardMaterial3D.new()
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	dm.vertex_color_use_as_albedo = true
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.albedo_texture = preload("res://assets/fx/glow.png")
	if power > 4.0:
		dm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		dm.emission_enabled = true
		dm.emission = Color(1.0, 0.6, 0.25)
		dm.emission_energy_multiplier = 3.0
	q.material = dm
	g.draw_pass_1 = q
	vp.add_child(g)
	return g


# --- The car ------------------------------------------------------------------------------------------------------------

func put_car(b: Build, worn: Dictionary) -> void:
	var key := b.car + JSON.stringify(worn)
	if vis == null or key != _key:
		_key = key
		if vis:
			vis.queue_free()
		vis = CarVisual.make(b.car, worn)
		vis.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		turn.add_child(vis)
		vis.position.y = 0.06
		vis.scale = Vector3.ONE * b.size
		_shown = b.size
		_swell = 0.0
		_heavy = b.car in ["fat_tony", "mr_drippy"]
	_big = b.size
	vis.bolt(b)


## Shows the car as it is now, dropping the gun at `mount` onto it.
func bolt_on(b: Build, mount: int) -> void:
	_big = b.size
	vis.bolt(b)
	if mount >= 0 and mount < vis.guns.size():
		_falling = vis.guns[mount]
		_fall_to = _falling.position
		_fall_t = 0.0
		_falling.position = _fall_to + Vector3.UP * 2.6
		# Turn that side towards the light.
		_angle = [0.7, 2.0, 0.6, 2.9][mini(mount, 3)]
	else:
		thump(0.5)


func thump(power: float, at := Vector3(0, 1.2, 0)) -> void:
	_shake = maxf(_shake, power)
	_sparks.position = at
	_sparks.restart()
	_dust.position = Vector3(at.x, 0.2, at.z)
	_dust.restart()
	_flicker = 0.35


# --- Crates ----------------------------------------------------------------------------------------------------------------

func put_crate(fancy := false) -> void:
	take_crate_away()
	turn.visible = false
	crate = _make_crate(fancy)
	vp.add_child(crate)
	crate.position = Vector3(0, 6.0, 0)
	_crate_t = 0.0
	_shut = true
	_crate_col = Content.RARITY_COLOURS[0]


func take_crate_away() -> void:
	if crate:
		crate.queue_free()
	crate = null
	lid = null
	turn.visible = true
	_glow.light_energy = 0.0
	_crate_t = -1.0


func _make_crate(fancy: bool) -> Node3D:
	for id: String in (["crate_legendary", "crate"] if fancy else ["crate"]):
		var p := "res://assets/pickups/%s.glb" % id
		if ResourceLoader.exists(p):
			var n := (load(p) as PackedScene).instantiate() as Node3D
			lid = n.find_child("lid", true, false) as Node3D
			_dress(n)
			n.scale = Vector3.ONE * 2.3
			return n
	return Node3D.new()


## Our own models carry material names; the game brings the materials.
static func _dress(n: Node) -> void:
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			if src and CarVisual.PARTS.has(src.resource_name.get_slice(".", 0).to_lower()):
				mi.set_surface_override_material(i, CarVisual.part_material(src.resource_name))


## Light leaks out of the gaps in the colour of what might be inside.
func crate_colour(c: Color, power: float) -> void:
	_crate_col = c
	_glow.light_color = c
	_glow.light_energy = power
	_shake = maxf(_shake, 0.12 + power * 0.015)


func crate_burst(c: Color, power: float) -> void:
	_shut = false
	_open_t = 0.0
	_glow.light_color = c
	_glow.light_energy = 30.0 + 20.0 * power
	thump(1.0 + power, Vector3(0, 2.0, 0))


# --- Every frame --------------------------------------------------------------------------------------------------------------

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and (e as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_drag = e.is_pressed()
	elif e is InputEventMouseMotion and _drag:
		_angle += (e as InputEventMouseMotion).relative.x * 0.011
		_spin = 0.0


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	dt = minf(dt, 0.05)
	var stick := Input.get_joy_axis(0, JOY_AXIS_RIGHT_X)
	if absf(stick) > 0.2:
		_angle += stick * dt * 3.0
	elif not _drag:
		_angle += _spin * dt
		_spin = lerpf(_spin, 0.22, 1.0 - exp(-0.6 * dt))
	turn.rotation.y = lerp_angle(turn.rotation.y, _angle, 1.0 - exp(-7.0 * dt))
	if vis and (absf(_big - _shown) > 0.001 or absf(_swell) > 0.001):
		_swell += ((_big - _shown) * 150.0 - _swell * 9.0) * dt
		_shown += _swell * dt
		vis.scale = Vector3.ONE * _shown
	if _fall_t < 1.0 and is_instance_valid(_falling):
		_fall_t = minf(1.0, _fall_t + dt * 5.2)
		_falling.position = _fall_to + Vector3.UP * 2.6 * (1.0 - _fall_t * _fall_t)
		if _fall_t >= 1.0:
			thump(1.0, _falling.global_position)
			bolted.emit()
	_shake = maxf(0.0, _shake - dt * 2.4)
	_flicker = maxf(0.0, _flicker - dt)
	_lamp.light_energy = 26.0 * (1.0 if _flicker <= 0.0 or randf() > 0.3 else randf_range(0.3, 0.9)) * (0.35 if _crate_t >= 0.0 else 1.0)
	if _crate_t >= 0.0 and crate:
		_crate_t += dt
		var y := maxf(0.06, 6.0 - 38.0 * _crate_t * _crate_t)
		if crate.position.y > 0.07 and y <= 0.07:
			thump(0.8, Vector3.ZERO)
			Sfx.ui("crate_land")
		crate.position.y = y
		if _shut:
			crate.rotation = Vector3(randf_range(-1, 1), 0.0, randf_range(-1, 1)) * 0.05 * clampf(_shake, 0.0, 1.2) + Vector3(0, PI + 0.35, 0)
			if lid:
				lid.rotation.x = absf(sin(_crate_t * 31.0)) * 0.05 * clampf(_shake, 0.0, 1.2)
		elif lid and is_instance_valid(lid):
			# Thrown open against its hinges, and it swings there for a moment.
			_open_t += dt
			lid.rotation.x = 1.95 - 1.95 * exp(-16.0 * _open_t) + 0.35 * exp(-4.0 * _open_t) * sin(_open_t * 21.0)
			crate.rotation = Vector3(-0.10 * exp(-6.0 * _open_t) * cos(_open_t * 17.0), PI + 0.35, 0)
			_glow.light_energy = lerpf(_glow.light_energy, 6.0, 1.0 - exp(-2.5 * dt))
	var far := (11.2 if _heavy or _crate_t >= 0.0 else 9.6) * (1.0 + 0.7 * maxf(0.0, _shown - 1.0))
	var eye := Vector3(0.0, 3.1, far)
	var look := Vector3(0, 1.18, 0)
	eye += Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * 0.10 * _shake * Settings.pct("access/shake")
	cam.look_at_from_position(eye, look)
