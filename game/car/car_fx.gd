class_name CarFx
extends Node3D
## Dust, flames, skid marks and noise of one car.

var car: Car
var _k := CarModels.SIZE               ## From the model's own metres to the map's.
var vis: CarVisual
var motor: AudioStreamPlayer3D
var load_: AudioStreamPlayer3D
var gravel: AudioStreamPlayer3D
var skid: AudioStreamPlayer3D
var nitro: AudioStreamPlayer3D
var flames: Array[MeshInstance3D] = []
var glow := OmniLight3D.new()
var _dust := 0.0
var _track := 0.0
var _marks: Array[Vector3] = [Vector3.INF, Vector3.INF]
var _was_boost := false
var _throttle := 0.0
var _burn := 0.0
var _flame := 0.0
var _smoke := 0.0
var _was_slam := false


static func make(c: Car, v: CarVisual) -> CarFx:
	var f := CarFx.new()
	f.name = "Fx"
	f.car = c
	f.vis = v
	return f


func _ready() -> void:
	motor = Sfx.loop3d("motor_loop", self)
	load_ = Sfx.loop3d("motor_load_loop", self)
	gravel = Sfx.loop3d("tyre_gravel_loop", self)
	skid = Sfx.loop3d("tyre_skid_loop", self)
	nitro = Sfx.loop3d("nitro_loop", self)
	for k: String in ["exhaust_l", "exhaust_r"]:
		if not vis.mounts.has(k):
			continue
		var m := MeshInstance3D.new()
		m.mesh = _flame_mesh()
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://vfx/nitro.gdshader")
		mat.set_shader_parameter("noise", preload("res://assets/fx/noise.png"))
		mat.set_shader_parameter("seed", randf() * 10.0)
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.custom_aabb = AABB(Vector3(-2, -2, -1), Vector3(4, 4, 7))
		vis.mounts[k].add_child(m)
		flames.append(m)
	glow.light_color = Color(0.45, 0.65, 1.0)
	glow.omni_range = 7.0
	glow.light_energy = 0.0
	glow.visible = false
	add_child(glow)
	car.jumped.connect(_on_jump)
	car.landed.connect(_on_land)
	car.bumped.connect(_on_bump)


static var _string: ArrayMesh


## Fourteen little squares on a line; the shader blows them up into a flame.
static func _flame_mesh() -> ArrayMesh:
	if _string:
		return _string
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 14
	for i in n:
		var t := float(i) / (n - 1)
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_uv2(Vector2(t, 0))
			st.add_vertex(Vector3(c.x - 0.5, c.y - 0.5, t))
	_string = st.commit()
	return _string


func _on_jump(kind: String) -> void:
	var p := car.global_position
	match kind:
		"jump":
			Sfx.at("jump", p)
			for i in 6:
				var a := TAU * i / 6.0
				Game.vfx.dust(p + Vector3(cos(a), 0.1, sin(a)) * _k, Vector3(cos(a) * 2.6, 0.6, sin(a) * 2.6), 0.6, 0.45, 0.4)
		"double":
			Sfx.at("double_jump", p)
			Game.vfx.shock(p - car.global_basis.y * 0.25, 1.9, Color(0.6, 0.8, 1.0, 0.7), 0.25)
		"flip":
			Sfx.at("flip", p)
		"over":
			Sfx.at("roof_over", p)
		"slam":
			Sfx.at("slam_dive", p)


func _on_land(fall: float, drop: float) -> void:
	var p := car.global_position
	if fall > 5.0:
		Sfx.at("land_hard" if fall > 13.0 else "land_soft", p, clampf((fall - 10.0) * 0.4, -5.0, 3.0))
		var n := clampi(int(fall * 0.8), 4, 18)
		for i in n:
			var a := TAU * i / n
			Game.vfx.dust(p + Vector3(cos(a), 0.1, sin(a)) * 1.2 * _k, Vector3(cos(a), 0.15, sin(a)) * fall * 0.4 + car.linear_velocity * 0.25, 0.5 + fall * 0.035, 0.55, 0.5)
		if car.slot == Net.my_slot:
			Game.cam.shake(clampf(fall * 0.014, 0.0, 0.5))
			Game.cam.dip(clampf(fall * 0.012, 0.0, 0.3))
			Inputs.rumble(0.2, clampf(fall * 0.04, 0.0, 1.0), 0.12)


func _on_bump(strength: float, where: Vector3, normal: Vector3) -> void:
	if strength > 8.0:
		Sfx.at("crash_heavy" if strength > 20.0 else "crash_light", where, clampf(strength * 0.15 - 4.0, -4.0, 3.0))
		Game.vfx.sparks(where, normal, clampi(int(strength * 0.7), 4, 22))
		if car.slot == Net.my_slot:
			Game.cam.shake(clampf(strength * 0.014, 0.0, 0.5))
			Inputs.rumble(0.4, 0.8, 0.1)


func _process(dt: float) -> void:
	_k = CarModels.SIZE * car.big
	glow.position = Vector3(0, 0.6, 2.8) * _k
	var v := car.linear_velocity.length()
	var close := car.slot == Net.my_slot
	var sp := absf(car.speed)
	_throttle = lerpf(_throttle, absf(car.control.throttle) if car.mine else clampf(v / 25.0, 0.0, 1.0), 1.0 - exp(-9.0 * dt))
	var on := 1.0 if car.alive else 0.0
	var rev := clampf(sp / 36.0, 0.0, 1.5) + (0.35 if not car.grounded and _throttle > 0.3 else 0.0)
	var pitch := (0.45 + rev * 0.95 + (0.18 if car.boosting else 0.0)) * pow(car.big, -0.4)
	Sfx.level(motor, on * lerpf(0.22, 0.75, clampf(rev, 0.0, 1.0)) * (1.0 - _throttle * 0.6), pitch)
	Sfx.level(load_, on * (0.15 + 0.85 * clampf(rev, 0.0, 1.0)) * _throttle, pitch)
	Sfx.level(gravel, on * (clampf(v / 26.0, 0.0, 1.0) if car.grounded and not car.in_pipe else 0.0) * 0.8, 0.8 + v * 0.008)
	Sfx.level(skid, on * (clampf((absf(car.sideways) - 3.5) / 10.0, 0.0, 1.0) if car.grounded else 0.0), 0.9 + absf(car.sideways) * 0.012)

	# Nitro
	if car.boosting and not _was_boost:
		Sfx.at("nitro_start", global_position)
		if close:
			Game.cam.shake(0.12)
	elif _was_boost and not car.boosting:
		Sfx.at("nitro_end", global_position)
	_was_boost = car.boosting
	_burn = move_toward(_burn, 1.0 if car.boosting else 0.0, dt * (9.0 if car.boosting else 6.0))
	Sfx.level(nitro, _burn, 0.95 + v * 0.004)
	for f in flames:
		f.visible = _burn > 0.02
		if f.visible:
			var mat := f.material_override as ShaderMaterial
			mat.set_shader_parameter("burn", _burn)
			mat.set_shader_parameter("reach", 2.5 + v * 0.035)
	glow.visible = _burn > 0.05
	glow.light_energy = _burn * 2.6 * randf_range(0.85, 1.15)
	if car.boosting:
		_flame -= dt
		if _flame <= 0.0:
			_flame = 0.028
			var back := car.global_basis.z
			for f in flames:
				Game.vfx.ember(f.global_position + back * 0.4, Color(0.5, 0.7, 1.0) if randf() < 0.5 else Color(1.0, 0.6, 0.25), car.linear_velocity * 0.45 + back * 9.0)
			if not car.grounded:
				Game.vfx.smoke(car.global_position + back * 2.6 * _k + Vector3.UP * 0.35, 0.36, 0.16, Color(0.6, 0.6, 0.62), car.linear_velocity * 0.2)

	# Dust and marks
	if car.grounded and v > 5.0 and not car.in_pipe and car.ground_normal.y > 0.35:
		var rough := clampf(v / 34.0, 0.0, 1.4) * (1.9 if car.sliding else 1.0) * (1.5 if car.boosting else 1.0)
		_dust -= dt * (18.0 + 34.0 * rough)
		if _dust <= 0.0:
			_dust = 1.0
			var side := 1.0 if randf() < 0.5 else -1.0
			var at := car.global_transform * (Vector3(0.75 * side, 0.12, 1.35) * _k)
			var kick := car.global_basis.z * v * 0.16 + car.global_basis.x * -car.sideways * 0.2 + Vector3.UP * randf_range(0.8, 2.2) + car.linear_velocity * 0.18
			Game.vfx.dust(at, kick, 0.42 + rough * 0.5, clampf(0.16 + rough * 0.26, 0.0, 0.62), 0.45 + rough * 0.3)
			if car.sliding and randf() < 0.35:
				Game.vfx._emit(&"rock_0", at, kick * 1.6 + Vector3(randf_range(-1, 1), 3.0, randf_range(-1, 1)), Color.WHITE, randf_range(0.15, 0.45), 0.3, 12.0)
		_track -= dt
		if _track <= 0.0:
			_track = 0.05
			var hard := clampf((absf(car.sideways) - 2.5) / 9.0, 0.0, 1.0) * 0.4 + (0.10 if car.boosting else 0.0) + 0.045
			for i in 2:
				var w := car.global_transform * (Vector3(-0.8 if i == 0 else 0.8, 0.0, 1.2) * _k)
				if _marks[i] != Vector3.INF and _marks[i].distance_squared_to(w) < 40.0 and Game.arena.paint:
					Game.arena.paint.track(_marks[i], w, 0.34 * _k, hard)
				_marks[i] = w
	else:
		_marks = [Vector3.INF, Vector3.INF]
	if car.slamming:
		Game.vfx.beam(car.global_position + Vector3.UP * 5.0, car.global_position, 0.36, Color(1.0, 0.7, 0.35), 0.05)
	# Broken cars smoke; dead ones burn.
	_smoke -= dt
	var hurt := 1.0 - car.hp / maxf(car.max_hp(), 1.0)
	if hurt > 0.55 and _smoke <= 0.0:
		_smoke = 0.1 if not car.alive else lerpf(0.3, 0.09, (hurt - 0.55) / 0.45)
		var at := car.global_transform * (Vector3(randf_range(-0.4, 0.4), 1.1, -1.2) * _k)
		Game.vfx.smoke(at, 0.42 if car.alive else 0.75, 0.4, Color(0.1, 0.1, 0.1), Vector3.UP * 1.5 + car.linear_velocity * 0.3)
		if hurt > 0.8:
			Game.vfx.flame(at, 0.26, Vector3.UP + car.linear_velocity * 0.6)
		if randf() < 0.4:
			Game.vfx.sparks(at, Vector3.UP, 2, Color(0.6, 0.85, 1.0))
