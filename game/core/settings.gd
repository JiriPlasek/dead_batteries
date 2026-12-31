extends Node
## Player settings: defaults, saving, and applying them to the engine.
## SPEC drives the settings screen too, so a new option only has to be added here and read where it matters.

signal changed(key: String)

const PATH := "user://settings.cfg"

## key: [default, label, kind, options/range, hint]
const SPEC: Dictionary[String, Array] = {
	"video/mode": [1, "Display", "choice", ["Windowed", "Borderless", "Exclusive fullscreen"], ""],
	"video/quality": [2, "Quality preset", "choice", ["Low", "Medium", "High", "Ultra", "Custom"], "Sets everything below in one go."],
	"video/scale": [100, "Render scale", "range", [50, 100, 5, "%"], "Lower is faster. Below 100% the picture is upscaled with FSR."],
	"video/aa": [3, "Anti-aliasing", "choice", ["Off", "FXAA", "SMAA", "MSAA 2x + FXAA", "MSAA 4x + FXAA"], ""],
	"video/shadows": [2, "Shadows", "choice", ["Low", "Medium", "High", "Ultra"], ""],
	"video/ssao": [true, "Contact shading", "bool", [], "Darkens corners and creases."],
	"video/ssil": [true, "Bounce light", "bool", [], ""],
	"video/ssr": [false, "Screen reflections", "bool", [], ""],
	"video/fog": [true, "Volumetric haze", "bool", [], ""],
	"video/density": [100, "Scenery density", "range", [25, 100, 25, "%"], "Bushes and small stones."],
	"video/dof": [true, "Depth of field", "bool", [], "Only used in the room and in cinematic shots."],
	"video/fov": [72, "Field of view", "range", [58, 95, 1, "°"], "Measured from top to bottom. 72 is about 104 across a wide screen."],
	"video/brightness": [100, "Brightness", "range", [70, 140, 5, "%"], ""],
	"video/vsync": [true, "V-sync", "bool", [], ""],
	"video/fps_cap": [0, "Frame rate cap", "choice", ["Off", "60", "90", "120", "144", "165", "240"], ""],
	"audio/master": [80, "Master", "range", [0, 100, 5, "%"], ""],
	"audio/music": [70, "Music", "range", [0, 100, 5, "%"], ""],
	"audio/sfx": [90, "Effects", "range", [0, 100, 5, "%"], ""],
	"audio/engine": [70, "Motors", "range", [0, 100, 5, "%"], ""],
	"audio/voice": [100, "Dale", "range", [0, 100, 5, "%"], "He will be told, but he will not be happy."],
	"audio/background": [false, "Play in background", "bool", [], ""],
	"game/mouse_sens": [100, "Mouse sensitivity", "range", [10, 300, 5, "%"], ""],
	"game/pad_sens": [100, "Stick sensitivity", "range", [20, 250, 5, "%"], ""],
	"game/invert_y": [false, "Invert look", "bool", [], ""],
	"game/aim_assist": [1, "Aim assist", "choice", ["Off", "Gamepad only", "Always"], ""],
	"game/air_assist": [true, "Landing assist", "bool", [], "Gently rights the car in the air when you are not steering it."],
	"game/cam_follow": [1, "Camera follows the car", "choice", ["Never", "Gamepad only", "Always"], ""],
	"game/drift_key": [0, "Drift key", "choice", ["Hold", "Press on / off"], "Hold: you drift for as long as the key is down."],
	"game/units": [0, "Units", "choice", ["Metric", "Imperial"], "Kilometres an hour and metres, or miles an hour and feet."],
	"game/numbers": [true, "Damage numbers", "bool", [], ""],
	"game/hints": [true, "Key reminders", "bool", [], "One short line about a key you have not used yet."],
	"game/loot_rows": [0, "Two people want the same loot", "choice", ["Fists", "A coin"], "How it is settled at your table. The host decides."],
	"access/outline": [1, "Outlines", "choice", ["Off", "Subtle", "Strong"], "A thin line around enemies and things to pick up."],
	"access/outline_colour": [0, "Enemy outline", "choice", ["Red", "White", "Yellow", "Blue"], "Take whatever stands out best for you."],
	"access/shake": [100, "Camera shake", "range", [0, 100, 10, "%"], ""],
	"access/flashes": [true, "Flashes", "bool", [], "Turn off to soften muzzle, lightning and explosion flashes."],
	"access/gore": [2, "Gore", "choice", ["None", "Reduced", "Full"], ""],
	"access/xray": [true, "Bone breaks in close-up", "bool", [], "The x-ray shots in fist fights."],
	"access/subtitles": [true, "Subtitles for Dale", "bool", [], ""],
	"access/hud_scale": [100, "Interface size", "range", [75, 140, 5, "%"], ""],
	"access/hud_contrast": [false, "High contrast interface", "bool", [], ""],
}

const PRESETS: Array[Dictionary] = [
	{"video/scale": 75, "video/aa": 1, "video/shadows": 0, "video/ssao": false, "video/ssil": false, "video/ssr": false, "video/fog": false, "video/density": 50},
	{"video/scale": 100, "video/aa": 2, "video/shadows": 1, "video/ssao": true, "video/ssil": false, "video/ssr": false, "video/fog": false, "video/density": 75},
	{"video/scale": 100, "video/aa": 3, "video/shadows": 2, "video/ssao": true, "video/ssil": true, "video/ssr": false, "video/fog": true, "video/density": 100},
	{"video/scale": 100, "video/aa": 4, "video/shadows": 3, "video/ssao": true, "video/ssil": true, "video/ssr": true, "video/fog": true, "video/density": 100},
]

var _v: Dictionary[String, Variant] = {}
var _save_queued := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for k: String in SPEC:
		_v[k] = SPEC[k][0]
	var f := ConfigFile.new()
	if f.load(PATH) == OK:
		for k: String in SPEC:
			var p := k.split("/")
			var got: Variant = f.get_value(p[0], p[1], SPEC[k][0])
			if typeof(got) == typeof(SPEC[k][0]):
				_v[k] = _clean(k, got)
	_make_buses()
	apply_all()


func _clean(k: String, v: Variant) -> Variant:
	var s: Array = SPEC[k]
	match str(s[2]):
		"choice":
			return clampi(int(v), 0, (s[3] as Array).size() - 1)
		"range":
			return clampi(int(v), int(s[3][0]), int(s[3][1]))
	return v


func num(k: String) -> int:
	return int(_v[k])


func on(k: String) -> bool:
	return bool(_v[k])


## Percent settings as 0..1 (or above).
func pct(k: String) -> float:
	return float(_v[k]) / 100.0


func put(k: String, v: Variant) -> void:
	v = _clean(k, v)
	if _v[k] == v:
		return
	_v[k] = v
	if k == "video/quality" and int(v) < PRESETS.size():
		for p: String in PRESETS[int(v)]:
			_v[p] = PRESETS[int(v)][p]
			changed.emit(p)
	elif PRESETS[0].has(k):
		_v["video/quality"] = _matching_preset()
		changed.emit("video/quality")
	apply_all()
	changed.emit(k)
	_queue_save()


func _matching_preset() -> int:
	for i in PRESETS.size():
		var same := true
		for p: String in PRESETS[i]:
			same = same and _v[p] == PRESETS[i][p]
		if same:
			return i
	return PRESETS.size()


func reset(section: String) -> void:
	for k: String in SPEC:
		if k.begins_with(section + "/"):
			_v[k] = SPEC[k][0]
			changed.emit(k)
	apply_all()
	_queue_save()


func _queue_save() -> void:
	if _save_queued:
		return
	_save_queued = true
	await get_tree().create_timer(0.4, true, false, true).timeout
	_save_queued = false
	save()


func save() -> void:
	var f := ConfigFile.new()
	for k: String in _v:
		var p := k.split("/")
		f.set_value(p[0], p[1], _v[k])
	Inputs.write_bindings(f)
	var tmp := PATH + ".tmp"
	if f.save(tmp) == OK:
		DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(PATH))


func _make_buses() -> void:
	for b: String in ["Music", "Sfx", "Engine", "Voice", "Ui", "Room"]:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Sfx" if b == "Room" else "Master")
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -0.8
	AudioServer.add_bus_effect(0, lim)
	# Music steps back whenever Dale talks or something big goes off.
	var duck := AudioEffectCompressor.new()
	duck.sidechain = "Voice"
	duck.threshold = -34.0
	duck.ratio = 3.5
	duck.attack_us = 6000.0
	duck.release_ms = 420.0
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), duck)
	Sfx.step_back = AudioEffectAmplify.new()
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), Sfx.step_back)
	var rev := AudioEffectReverb.new()
	rev.room_size = 0.42
	rev.damping = 0.6
	rev.wet = 0.16
	rev.dry = 1.0
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Room"), rev)


func _bus(bus: String, v: float) -> void:
	var i := AudioServer.get_bus_index(bus)
	AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, 0.00001)))
	AudioServer.set_bus_mute(i, v <= 0.0)


func apply_all() -> void:
	_bus("Master", pct("audio/master"))
	_bus("Music", pct("audio/music"))
	_bus("Sfx", pct("audio/sfx"))
	_bus("Ui", pct("audio/sfx"))
	_bus("Engine", pct("audio/engine"))
	_bus("Voice", pct("audio/voice"))
	Outline.apply()
	if DisplayServer.get_name() == "headless":
		return
	_apply_window()
	_apply_viewport(get_viewport())


func _apply_window() -> void:
	if App.is_test_run():
		return
	var want: DisplayServer.WindowMode = [DisplayServer.WINDOW_MODE_WINDOWED, DisplayServer.WINDOW_MODE_FULLSCREEN,
		DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN][num("video/mode")]
	var now := DisplayServer.window_get_mode()
	if now != want and not (want == DisplayServer.WINDOW_MODE_WINDOWED and now == DisplayServer.WINDOW_MODE_MAXIMIZED):
		DisplayServer.window_set_mode(want)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if on("video/vsync") else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = [0, 60, 90, 120, 144, 165, 240][num("video/fps_cap")]


func _apply_viewport(vp: Viewport) -> void:
	var s := pct("video/scale")
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if s < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = s
	var aa := num("video/aa")
	vp.msaa_3d = Viewport.MSAA_4X if aa == 4 else (Viewport.MSAA_2X if aa == 3 else Viewport.MSAA_DISABLED)
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA if aa == 2 else (Viewport.SCREEN_SPACE_AA_FXAA if aa != 0 else Viewport.SCREEN_SPACE_AA_DISABLED)
	var q := num("video/shadows")
	RenderingServer.directional_shadow_atlas_set_size([2048, 3072, 4096, 6144][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][q])
	RenderingServer.positional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][q])
	vp.positional_shadow_atlas_size = [1024, 2048, 4096, 4096][q]


## Environment switches shared by every world in the game.
func apply_environment(env: Environment, cinematic := false) -> void:
	env.ssao_enabled = on("video/ssao")
	env.ssil_enabled = on("video/ssil")
	env.ssr_enabled = on("video/ssr")
	env.volumetric_fog_enabled = on("video/fog")
	env.adjustment_enabled = true
	env.adjustment_brightness = pct("video/brightness")


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not on("audio/background"):
		AudioServer.set_bus_mute(0, true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		AudioServer.set_bus_mute(0, num("audio/master") <= 0)
