class_name Room
extends Node3D
## The back room of the shop at human size, with the table in the middle and the regulars around it. It shares the world
## with the arena; only one of the two can be seen at a time. The map on the table is the real one, 64 times smaller.

const SCALE := 1.0 / 64.0
const TABLE_Y := 0.57                      ## The desert floor. The rim ends at RIM_Y.
const RIM_Y := 0.92
const EDGE := 3.664
const DIR := "res://assets/room/"
## What stands in the room is on this render layer too, so that a lamp can throw the shadows of the room alone and leave out
## the thousands of small things on the table.
const LAYER := 1 << 5
## Whatever can move is on this one as well: the light of some lamps is painted on the walls and must not be added twice.
const LOOSE := 1 << 6

## How bright the lamp over the table is for what stands on it, and in which colour. Dale has a blue foil for the night.
const TABLE_LAMP: Dictionary[String, Array] = {"desert": [1.0, Color.WHITE], "area": [0.34, Color(0.60, 0.78, 1.0)], "floor": [0.8, Color(1.0, 0.9, 0.78)]}

var cam := RoomCam.new()
var noises := RoomNoises.new()
var change := SceneChange.new()
var trophies := Trophies.new()
var lamp_level := 1.0
var lamp_tone := Color.WHITE
var env := Environment.new()
var info: Dictionary = {}
var minis: Dictionary[int, CarVisual] = {}   ## The cars that drive on the table right now, as small as they are.
var _mini_of: Dictionary[int, String] = {}
var lamp := Node3D.new()
var lamps: Dictionary[String, Light3D] = {}
var levels: Dictionary[int, float] = {}
var loose: Dictionary[String, Node3D] = {}  ## Stools, a chair, the door: what can be moved or broken.
var shown := false
var _key := SpotLight3D.new()
var _key_level := 0.0
var _built := false
var _swing := 0.0
var _t := 0.0
var _tube: ShaderMaterial                  ## The glass of the strip light that is dying.


func _init() -> void:
	name = "Room"
	Game.room = self
	visible = false
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(cam)
	add_child(change)
	cam.environment = env
	_air()


func _ready() -> void:
	Settings.changed.connect(func(k: String) -> void:
		if k.begins_with("video/"):
			_quality())


# --- The place ----------------------------------------------------------------------------------------------------------------

func build() -> void:
	if _built:
		return
	_built = true
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "room.json")) if FileAccess.file_exists(DIR + "room.json") else null
	info = v if v is Dictionary else {}
	if ResourceLoader.exists(DIR + "room.glb"):
		var shell := (load(DIR + "room.glb") as PackedScene).instantiate() as Node3D
		_dress(shell)
		add_child(shell)
	_lights()
	_quality()
	add_child(noises)
	add_child(trophies)


func _air() -> void:
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.004, 0.005)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.52, 0.44)
	env.ambient_light_energy = 0.035
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	env.tonemap_white = 6.0
	env.tonemap_agx_contrast = 1.25
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 1.06
	env.glow_enabled = true
	env.glow_normalized = false
	env.glow_intensity = 0.55
	env.glow_hdr_threshold = 1.2
	env.glow_hdr_scale = 1.6
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.ssao_radius = 0.35
	env.ssao_intensity = 2.0
	env.ssao_power = 1.5
	env.ssil_radius = 1.2
	env.ssil_intensity = 0.8
	env.volumetric_fog_density = 0.016
	env.volumetric_fog_albedo = Color(0.86, 0.80, 0.72)
	env.volumetric_fog_anisotropy = 0.35
	env.volumetric_fog_length = 14.0
	env.volumetric_fog_detail_spread = 1.5
	env.volumetric_fog_ambient_inject = 0.0
	env.volumetric_fog_sky_affect = 0.0


func _quality() -> void:
	Settings.apply_environment(env)
	env.adjustment_brightness = Settings.pct("video/brightness")


## All lamps as the room's own list has them. Three groups: 1 the big one over the table, 2 the strips over the open floor,
## 3 everything small. Each group can be dimmed (`dim`), and what it throws back from the walls goes with it.
func _lights() -> void:
	var nodes: Dictionary = info.get("nodes", {})
	lamp.name = "Lamp"
	lamp.position = _v((nodes.get("lamp", {}) as Dictionary).get("at", [0.0, 3.66, 0.0]))
	add_child(lamp)
	for id: String in nodes:
		var d: Dictionary = nodes[id]
		var file := DIR + str(d["file"])
		if not ResourceLoader.exists(file):
			continue
		var n := (load(file) as PackedScene).instantiate() as Node3D
		_dress(n)
		if id == "lamp":
			lamp.add_child(n)
		else:
			add_child(n)
			n.position = _v(d["at"])
			n.rotation.y = deg_to_rad(float(d.get("yaw", 0.0)))
			loose[id] = n
		for q in n.find_children("*", "VisualInstance3D", true, false):
			(q as VisualInstance3D).layers |= LOOSE
	for d: Dictionary in info.get("lamps", []):
		var at := _v(d["at"])
		var l: Light3D
		if str(d["kind"]) == "omni":
			var o := OmniLight3D.new()
			o.omni_range = float(d["range"])
			o.omni_attenuation = 2.0
			l = o
		else:
			var s := SpotLight3D.new()
			s.spot_range = float(d["range"])
			s.spot_attenuation = 2.0
			s.spot_angle = minf(float(d["cone"]), 84.0)
			s.spot_angle_attenuation = 0.6
			l = s
		l.light_color = _colour(d["colour"], int(d["group"]))
		l.light_energy = float(d["energy"]) * float({"table_spill": 2.6, "table": 1.2}.get(str(d["id"]), 1.0))
		l.light_size = float(d.get("size", 0.05)) * 0.5
		# Chrome would throw every bulb straight back into the lens.
		l.light_specular = 0.35
		l.shadow_enabled = bool(d.get("shadow", false))
		l.shadow_bias = 0.02
		l.shadow_normal_bias = 0.6
		# The dust in the air shows the cone of the big lamp. Round a small bulb it would only be a white ball.
		l.light_volumetric_fog_energy = [1.0, 0.35, 0.03][clampi(int(d["group"]) - 1, 0, 2)]
		if int(d["group"]) != 1:
			l.shadow_caster_mask = LAYER
		if bool(d.get("static", false)) and not (info.get("bake", {}) as Dictionary).is_empty():
			l.light_cull_mask = LOOSE
		l.set_meta("energy", l.light_energy)
		l.set_meta("group", int(d["group"]))
		l.set_meta("colour", l.light_color)
		if str(d.get("node", "")) == "lamp":
			lamp.add_child(l)
			at -= lamp.position
		else:
			add_child(l)
		var dir := _v(d.get("dir", [0, -1, 0])).normalized()
		l.transform = Transform3D(Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.FORWARD), at)
		lamps[str(d["id"])] = l
	# What the lit table throws back into the faces around it.
	var up := OmniLight3D.new()
	up.position = Vector3(0, 1.0, 0)
	up.light_color = Color(1.0, 0.82, 0.66)
	up.omni_range = 7.0
	up.omni_attenuation = 1.4
	up.light_specular = 0.2
	up.light_volumetric_fog_energy = 0.0
	up.light_cull_mask = LAYER | LOOSE        # What the table throws back does not fall on the table.
	up.set_meta("energy", 6.5)
	up.set_meta("group", 1)
	up.set_meta("colour", up.light_color)
	add_child(up)
	lamps["bounce"] = up
	# Somebody holds a lamp for close-ups. Comes and goes with them.
	_key.light_color = Color(1.0, 0.93, 0.84)
	_key.spot_angle = 24.0
	_key.spot_angle_attenuation = 0.7
	_key.light_specular = 0.4
	_key.light_volumetric_fog_energy = 0.0
	_key.light_energy = 0.0
	_key.visible = false
	add_child(_key)
	for g in 3:
		dim(g + 1, 1.0)


## The big lamp is an old bulb, but not as old as all that: too much orange and every face looks boiled.
static func _colour(c: Array, group: int) -> Color:
	var q := Color(float(c[0]), float(c[1]), float(c[2]))
	return q.lerp(Color.WHITE, 0.45 if group == 1 else 0.15)


static func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


static func lamp_for(map: String) -> Array:
	return TABLE_LAMP.get(map, TABLE_LAMP["desert"])


## The lamp over the table: how bright, and what colour of foil is in front of it.
func table_lamp(level: float, tone: Color) -> void:
	lamp_level = level
	lamp_tone = tone
	if _built:
		dim(1, float(levels.get(1, 1.0)))


## How bright a group of lamps is, 1 being normal.
func dim(group: int, level: float) -> void:
	levels[group] = level
	if group == 1:
		level *= lamp_level
	for l: Light3D in lamps.values():
		if int(l.get_meta("group")) == group:
			l.light_energy = float(l.get_meta("energy")) * level
			l.visible = level > 0.003
			if group == 1:
				l.light_color = (l.get_meta("colour") as Color) * lamp_tone
	var bake: Dictionary = info.get("bake", {})
	if group == 3 and bake.has("glow"):
		RenderingServer.global_shader_parameter_set("room_light_3", Vector4.ONE * float((bake["glow"] as Dictionary)["max"]) * level)
		return
	_painted(group, level)


## What a group throws back from the walls, which is painted on them.
func _painted(group: int, level: float) -> void:
	var g: Dictionary = ((info.get("bake", {}) as Dictionary).get("groups", {}) as Dictionary).get(str(group), {})
	if not g.is_empty():
		var c := _colour(g["colour"], group) * (lamp_tone if group == 1 else Color.WHITE)
		var m := float(g["max"]) * level
		RenderingServer.global_shader_parameter_set("room_light_%d" % group, Vector4(c.r * m, c.g * m, c.b * m, 1.0))


## One of the three strip lights goes out and comes back.
func flicker(k: float) -> void:
	var l: Light3D = lamps.get("strip_3")
	if l == null:
		return
	l.light_energy = float(l.get_meta("energy")) * float(levels.get(2, 1.0)) * k
	_painted(2, float(levels.get(2, 1.0)) * (2.0 + k) / 3.0)
	if _tube:
		_tube.set_shader_parameter("glow", float(_tube.get_meta("glow")) * maxf(k, 0.04))


## Game materials for something that came with the room. What is baked says so in its name.
func _dress(root: Node) -> void:
	var files: Dictionary = (info.get("bake", {}) as Dictionary).get("atlases", {})
	var glows: Dictionary = (info.get("bake", {}) as Dictionary).get("glow", {})
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var which := str(mi.name).get_slice("_", 0)
		var atlas: Texture2D = null
		var glow: Texture2D = null
		if files.has(which) and ResourceLoader.exists(DIR + str(files[which])):
			atlas = load(DIR + str(files[which]))
			if glows.has(which) and ResourceLoader.exists(DIR + str(glows[which])):
				glow = load(DIR + str(glows[which]))
		else:
			which = ""
		mi.layers |= LAYER
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			var m := Surfaces.room(src.resource_name if src else "", atlas, glow, which)
			mi.set_surface_override_material(i, m)
			if src and src.resource_name == "room_tube_dying":
				_tube = m as ShaderMaterial
				_tube.set_meta("glow", _tube.get_shader_parameter("glow"))


# --- In and out -----------------------------------------------------------------------------------------------------------------

## The room comes on and the arena goes off, with its map on the table.
func enter() -> void:
	build()
	if shown:
		return
	shown = true
	var foil := lamp_for(Game.arena.map.id if Game.arena.map else "")
	table_lamp(foil[0], foil[1])
	Game.arena.show_as_table(true)
	Game.crew.giants(false)
	visible = true
	cam.current = true
	noises.on(true)
	RenderingServer.global_shader_parameter_set("lamp_power", 0.22)


func leave() -> void:
	if not shown:
		return
	shown = false
	visible = false
	noises.on(false)
	for k: int in minis.keys():
		_drop_mini(k)
	Game.arena.show_as_table(false)
	Game.crew.giants(true)
	Game.arena.cam.current = true
	RenderingServer.global_shader_parameter_set("lamp_power", float(Game.arena.sky.look.get("lamps", 1.0)))


## From the map's own metres to a place in the room, and back.
static func on_table(p: Vector3) -> Vector3:
	return p * SCALE + Vector3(0, TABLE_Y, 0)


static func off_table(p: Vector3) -> Vector3:
	return (p - Vector3(0, TABLE_Y, 0)) / SCALE


func _process(dt: float) -> void:
	if not visible:
		return
	_t += dt
	_small_cars()
	_swing = lerpf(_swing, 0.0, 1.0 - exp(-dt * 0.25))
	_key.light_energy = lerpf(_key.light_energy, _key_level, 1.0 - exp(-dt * 3.0))
	_key.visible = _key.light_energy > 0.0005
	lamp.rotation.z = sin(_t * 1.55) * (0.012 + _swing)
	lamp.rotation.x = cos(_t * 1.27) * (0.008 + _swing * 0.4)


## A soft light on somebody or something: from where, on what, how bright it gets there. Zero turns it off slowly.
## `gloss`: how much of it polished things throw back. On a car door that is a patch of fog.
func spotlight(from: Vector3, at: Vector3, level: float, gloss := 0.4) -> void:
	_key_level = level * from.distance_squared_to(at)
	if level <= 0.0:
		return
	_key.light_specular = gloss
	_key.look_at_from_position(from, at)
	_key.spot_range = from.distance_to(at) * 2.5
	_key.light_size = from.distance_to(at) * 0.06
	_key.spot_attenuation = 2.0


## Somebody ran into something.
func bump(v: float) -> void:
	_swing = minf(_swing + v, 0.16)
	noises.creak(v)


# --- What drives on the table ----------------------------------------------------------------------------------------------------

func _small_cars() -> void:
	var cars := Game.cars
	for s: int in minis.keys():
		if not cars.all.has(s) or _mini_of[s] != _what(s):
			_drop_mini(s)
	for s: int in cars.all:
		if not minis.has(s):
			var c := cars.all[s]
			var v := CarVisual.make(c.build.car, c.look)
			v.shrink_lights(SCALE)
			v.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			v.bolt(c.build)
			add_child(v)
			minis[s] = v
			_mini_of[s] = _what(s)
		var big := cars.visuals[s]
		var xf := cars.all[s].get_global_transform_interpolated() * big.transform
		minis[s].global_transform = Transform3D(xf.basis.scaled(Vector3.ONE * SCALE), on_table(xf.origin))
		for i in mini(minis[s].wheel_nodes.size(), big.wheel_nodes.size()):
			minis[s].wheel_nodes[i].transform = big.wheel_nodes[i].transform


func _what(s: int) -> String:
	var b := Game.cars.all[s].build
	var g := b.car
	for m in b.guns:
		g += m.id + str(m.mk)
	return g


func _drop_mini(s: int) -> void:
	minis[s].queue_free()
	minis.erase(s)
	_mini_of.erase(s)


## A view the room's own list knows by name.
func view(id: String, focus := 0.0) -> RoomCam.View:
	for c: Dictionary in info.get("cameras", []):
		if str(c["id"]) == id:
			return trophies.into_view(id, RoomCam.View.of(_v(c["at"]), _v(c["look"]), float(c["fov"]), focus))
	return RoomCam.View.of(Vector3(3.4, 1.95, 6.4), Vector3(-0.6, 0.6, -0.6), 50.0, focus)
