class_name WorldSky
extends Node3D
## Sun, sky, haze and colour for each act.

const LOOKS: Dictionary[String, Dictionary] = {
	"desert": {
		"sky": "res://assets/skies/kloppenheim_06_puresky.hdr", "sky_yaw": 22.0, "sky_energy": 0.95, "ambient": 0.85,
		"sun": Color(1.0, 0.80, 0.58), "sun_energy": 3.3, "sun_size": 0.7,
		"fog": Color(0.78, 0.63, 0.49), "fog_density": 0.0016, "fog_sun": 0.32, "fog_sky": 0.32, "aerial": 0.42, "fog_height": 6.0, "fog_height_density": 0.012,
		"vol_density": 0.0022, "vol_albedo": Color(0.95, 0.80, 0.63), "exposure": 1.02, "white": 6.0, "contrast": 1.16, "saturation": 1.10,
		"dust": Color(0.56, 0.41, 0.27), "dust_amount": 0.75, "lamps": 0.7},
	"area": {
		"sky": "res://assets/skies/area_night.hdr", "sky_yaw": 0.0, "sky_energy": 0.32, "ambient": 1.7, "night": true,
		"sun": Color(0.66, 0.79, 1.0), "sun_energy": 1.9, "sun_size": 0.6, "sun_haze": 0.14,
		"fog": Color(0.045, 0.062, 0.080), "fog_density": 0.0011, "fog_sun": 0.10, "fog_sky": 0.15, "aerial": 0.15, "fog_height": 2.0, "fog_height_density": 0.012,
		"vol_density": 0.0045, "vol_albedo": Color(0.72, 0.82, 0.88), "exposure": 1.25, "white": 5.0, "contrast": 1.10, "saturation": 1.1,
		"dust": Color(0.30, 0.29, 0.27), "dust_amount": 0.5, "lamps": 1.6},
	"floor": {
		"sky": "", "sky_yaw": 0.0, "sky_energy": 1.0, "ambient": 1.0,
		"sun": Color(1.0, 0.78, 0.5), "sun_energy": 1.6, "sun_size": 2.5,
		"fog": Color(0.16, 0.10, 0.07), "fog_density": 0.0016, "fog_sun": 0.1, "fog_sky": 1.0, "aerial": 0.0, "fog_height": -20.0, "fog_height_density": 0.0,
		"vol_density": 0.004, "vol_albedo": Color(0.9, 0.7, 0.5), "exposure": 1.1, "white": 6.0, "contrast": 1.08, "saturation": 1.05,
		"dust": Color(0.36, 0.32, 0.28), "dust_amount": 0.5, "lamps": 1.2},
}

const MOON := 104.0                        ## Metres across, seen from 1200 away: ten times as big as the real one.

var env := Environment.new()
var world := WorldEnvironment.new()
var sun := DirectionalLight3D.new()
var look: Dictionary = {}
var night := false                         ## Headlights on.
var _moon: MeshInstance3D
var _flash := 0.0


func _init() -> void:
	name = "Sky"
	world.environment = env
	add_child(world)
	add_child(sun)


func _ready() -> void:
	Settings.changed.connect(func(k: String) -> void:
		if k.begins_with("video/"):
			_quality())


func apply(act: String, to_sun: Vector3) -> void:
	look = LOOKS[act]
	var L := look
	night = L.has("night")
	_hang_moon(to_sun)
	env.background_mode = Environment.BG_SKY if L["sky"] != "" else Environment.BG_COLOR
	env.background_color = Color(0.045, 0.030, 0.022)
	if L["sky"] != "":
		var sky := Sky.new()
		var pm := PanoramaSkyMaterial.new()
		pm.panorama = load(L["sky"])
		pm.energy_multiplier = L["sky_energy"]
		sky.sky_material = pm
		sky.radiance_size = Sky.RADIANCE_SIZE_256
		env.sky = sky
		env.sky_rotation = Vector3(0, deg_to_rad(L["sky_yaw"]), 0)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	else:
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.75, 0.52, 0.36)
	env.ambient_light_energy = L["ambient"]
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = L["exposure"]
	env.tonemap_white = L["white"]
	env.tonemap_agx_contrast = L.get("punch", 1.25)
	env.adjustment_enabled = true
	env.adjustment_contrast = L["contrast"]
	env.adjustment_saturation = L["saturation"]
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = L["fog"]
	env.fog_light_energy = 1.0
	env.fog_density = L["fog_density"]
	env.fog_sun_scatter = L["fog_sun"]
	env.fog_sky_affect = L["fog_sky"]
	env.fog_aerial_perspective = L["aerial"]
	env.fog_height = L["fog_height"]
	env.fog_height_density = L["fog_height_density"]
	env.volumetric_fog_density = L["vol_density"]
	env.volumetric_fog_albedo = L["vol_albedo"]
	env.volumetric_fog_anisotropy = 0.55
	env.volumetric_fog_length = 150.0
	env.volumetric_fog_detail_spread = 1.6
	env.volumetric_fog_ambient_inject = 0.12
	env.volumetric_fog_sky_affect = 0.0
	env.glow_enabled = true
	env.glow_normalized = false
	env.glow_intensity = 0.5
	env.glow_strength = 1.0
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.4
	env.glow_hdr_scale = 1.6
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.ssao_radius = 1.6
	env.ssao_intensity = 2.2
	env.ssao_power = 1.6
	env.ssao_detail = 0.6
	env.ssil_radius = 5.0
	env.ssil_intensity = 0.9
	sun.light_color = L["sun"]
	sun.light_energy = L["sun_energy"]
	sun.light_angular_distance = L["sun_size"]
	sun.light_volumetric_fog_energy = L.get("sun_haze", 1.0)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_blend_splits = true
	sun.shadow_normal_bias = 1.6
	sun.shadow_bias = 0.06
	sun.shadow_opacity = 0.97
	if to_sun.length() > 0.1:
		sun.look_at_from_position(to_sun.normalized() * 10.0, Vector3.ZERO)
	RenderingServer.global_shader_parameter_set("dust_colour", L["dust"])
	RenderingServer.global_shader_parameter_set("dust_amount", L["dust_amount"])
	RenderingServer.global_shader_parameter_set("lamp_power", L["lamps"])
	var to := to_sun.normalized() if to_sun.length() > 0.1 else Vector3.UP
	var sc: Color = L["sun"]
	var fc: Color = L["fog"]
	RenderingServer.global_shader_parameter_set("fx_sun", Vector4(to.x, to.y, to.z, 1.0))
	RenderingServer.global_shader_parameter_set("fx_sun_colour", Vector4(sc.r, sc.g, sc.b, 1.0) * float(L["sun_energy"]) * 0.42)
	RenderingServer.global_shader_parameter_set("fx_sky_colour", Vector4(fc.r, fc.g, fc.b, 1.0) * float(L["ambient"]) * 0.85)
	RenderingServer.global_shader_parameter_set("fx_flashes", 1.0 if Settings.on("access/flashes") else 0.0)
	_quality()


## The moon over the base is Dale's own work. One can see what it hangs on.
func _hang_moon(to: Vector3) -> void:
	if _moon:
		_moon.queue_free()
		_moon = null
	if not night:
		return
	_moon = MeshInstance3D.new()
	_moon.name = "Moon"
	var q := QuadMesh.new()
	q.size = Vector2(MOON, MOON * 4.0)
	q.center_offset = Vector3(0, MOON * 1.5, 0)
	_moon.mesh = q
	var m := ShaderMaterial.new()
	m.shader = preload("res://arena/moon.gdshader")
	m.set_shader_parameter("moon", preload("res://assets/skies/moon.png"))
	_moon.material_override = m
	_moon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_moon.extra_cull_margin = 4000.0
	_moon.set_meta("to", to.normalized())
	add_child(_moon)


## Where the light comes from.
func to_sun() -> Vector3:
	return sun.global_basis.z


func _quality() -> void:
	Settings.apply_environment(env)
	env.adjustment_brightness = Settings.pct("video/brightness")
	var q := Settings.num("video/shadows")
	sun.directional_shadow_max_distance = [110.0, 150.0, 190.0, 240.0][q]
	sun.directional_shadow_split_1 = 0.055
	sun.directional_shadow_split_2 = 0.16
	sun.directional_shadow_split_3 = 0.42


## Lightning, explosions in the sky, power cuts: a short push on the sunlight.
func flash(amount: float) -> void:
	_flash = maxf(_flash, amount if Settings.on("access/flashes") else amount * 0.25)


var _inside := 0.0
var _hush := 0.0


## 1 when one light has the stage: moon, sky and haze step back behind it. 0 as always.
func hush(k: float) -> void:
	if absf(k - _hush) < 0.001 or look.is_empty():
		return
	_hush = k
	sun.light_energy = float(look.get("sun_energy", 1.0)) * lerpf(1.0, 0.42, k)
	env.background_energy_multiplier = lerpf(1.0, 0.50, k)
	env.ambient_light_energy = _ambient()


func _ambient() -> float:
	return lerpf(look["ambient"], 0.10, smoothstep(0.0, 1.0, _inside)) * lerpf(1.0, 0.50, _hush)


## 1 in a storm drain, 0 under the sky. Eyes adjust in about half a second.
func set_inside(want: float, dt: float) -> void:
	if absf(want - _inside) < 0.001 or look.is_empty():
		return
	_inside = move_toward(_inside, want, dt * 2.4)
	var k := smoothstep(0.0, 1.0, _inside)
	env.ambient_light_energy = _ambient()
	env.fog_density = lerpf(look["fog_density"], 0.0004, k)
	env.fog_height_density = lerpf(look["fog_height_density"], 0.0, k)
	env.volumetric_fog_density = lerpf(look["vol_density"], 0.0025, k)
	env.volumetric_fog_ambient_inject = lerpf(0.12, 0.0, k)
	env.tonemap_exposure = lerpf(look["exposure"], float(look["exposure"]) * 1.5, k)
	env.ssil_intensity = lerpf(0.9, 0.0, k)
	env.ssao_intensity = lerpf(2.2, 0.0, k)         # In a pipe it takes everything outside the picture for a wall and blackens the edges.


func _process(dt: float) -> void:
	if _moon:
		# It is always as far away as before.
		var cam := get_viewport().get_camera_3d()
		if cam:
			var to: Vector3 = _moon.get_meta("to")
			_moon.look_at_from_position(cam.global_position + to * 1200.0, cam.global_position, Vector3.UP, true)
	if _flash > 0.0:
		_flash = maxf(0.0, _flash - dt * (2.0 + _flash * 4.0))
		sun.light_energy = float(look.get("sun_energy", 1.0)) * (lerpf(1.0, 0.42, _hush) + _flash * 2.5)
