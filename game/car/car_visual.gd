class_name CarVisual
extends Node3D
## What a car looks like: body, wheels, paint and everything bolted on. Used on the map, on the bench in the shop and
## in the hand that puts it on the table.

const PARTS: Dictionary[String, Array] = {
	# tint, metal, rough, glow
	"trim": ["1a1a1b", 0.1, 0.5, 0.0], "glass": ["07090a", 0.6, 0.06, 0.0], "chrome": ["d6d6d8", 1.0, 0.08, 0.0], "rubber": ["131312", 0.0, 0.88, 0.0],
	"rim": ["9a9a9a", 0.9, 0.35, 0.0], "light_front": ["fff0cf", 0.0, 0.2, 2.2], "light_rear": ["c40b06", 0.0, 0.25, 0.7], "plastic": ["202022", 0.0, 0.55, 0.0],
	"metal": ["6e6b66", 0.95, 0.42, 0.0], "accent": ["c9a24b", 0.5, 0.4, 0.0], "wood": ["6b4a2c", 0.0, 0.7, 0.0], "fabric": ["4d4436", 0.0, 0.95, 0.0],
	"glow": ["7dff3a", 0.0, 0.4, 5.0], "paper": ["ddd3b8", 0.0, 0.9, 0.0], "red": ["a8150e", 0.1, 0.35, 0.0], "yellow": ["d79a12", 0.1, 0.4, 0.0],
	"rust": ["5a2c17", 0.15, 0.88, 0.0], "flesh": ["8f2f2b", 0.0, 0.22, 0.0], "plastic_green": ["39461f", 0.0, 0.5, 0.0],
	"copper": ["b5653a", 1.0, 0.3, 0.0], "brass": ["b98e3a", 1.0, 0.28, 0.0], "white": ["cfcabc", 0.0, 0.5, 0.0], "bone": ["cbbf9f", 0.0, 0.7, 0.0], "ink_wet": ["9c0f0a", 0.0, 0.07, 0.0],
}
const CLAMP := "res://assets/characters/machines/wheel_clamp.glb"
## Factory paint, before anybody buys anything.
const FACTORY: Dictionary[String, Dictionary] = {
	"repo": {"a": "6d1010", "b": "1a0504", "metal": 0.55, "rough": 0.24, "accent": "d9d2c0"},
	"widowmaker": {"a": "b4531a", "b": "2b1a10", "metal": 0.1, "rough": 0.55, "accent": "1c1c1c"},
	"fat_tony": {"a": "1d3a24", "b": "0b120c", "metal": 0.35, "rough": 0.35, "accent": "c9a24b"},
	"mr_drippy": {"a": "d8cfb8", "b": "d98fa0", "metal": 0.0, "rough": 0.42, "accent": "cf5f7a"},
	"last_ride": {"a": "0b0b0d", "b": "2a2a30", "metal": 0.4, "rough": 0.16, "accent": "b9a878"},
	"low_life": {"a": "3d1259", "b": "120418", "metal": 0.8, "rough": 0.18, "flake": 0.8, "accent": "e0b040"},
	"rustler": {"a": "5a4a36", "b": "6b2f16", "mode": 5, "metal": 0.2, "rough": 0.8, "accent": "7a1c10"},
	"wreck": {"a": "4d4a44", "b": "5e3018", "mode": 5, "metal": 0.1, "rough": 0.9, "accent": "3a3a38"},
}

static var _shared: Dictionary[String, ShaderMaterial] = {}
static var _noise: Texture2D = preload("res://assets/fx/noise.png")

var car_id := ""
var body := Node3D.new()
var wheel_nodes: Array[Node3D] = []
var _clamp: Node3D
var meshes: Array[MeshInstance3D] = []
var paint: ShaderMaterial
var rim_mat: ShaderMaterial
var rear_mat: ShaderMaterial
var mounts: Dictionary[String, Node3D] = {}
var guns: Array[GunModel] = []
var special_gun: GunModel
var underglow: OmniLight3D
var _lights := 1.0
var topper: Node3D
var headlights: Array[SpotLight3D] = []

var dirt := 0.25
var blood := 0.0
var damage := 0.0
var _hurt := 0.0
var _spin := 0.0
var _lean := Vector3.ZERO
var _lean_v := Vector3.ZERO
var _last_v := Vector3.ZERO
var _glow_cycle := false
var _shown: Dictionary[StringName, float] = {}


static func part_material(name: String) -> ShaderMaterial:
	name = name.get_slice(".", 0).to_lower()
	if _shared.has(name):
		return _shared[name]
	var p: Array = PARTS.get(name, PARTS["plastic"])
	var m := ShaderMaterial.new()
	m.shader = preload("res://vfx/car_part.gdshader")
	m.set_shader_parameter("tint", Color(str(p[0])))
	m.set_shader_parameter("metal", p[1])
	m.set_shader_parameter("rough", p[2])
	m.set_shader_parameter("glow", p[3])
	m.set_shader_parameter("noise", _noise)
	_shared[name] = m
	return m


static func make(car: String, worn := {}) -> CarVisual:
	var v := CarVisual.new()
	v._build(car, worn)
	return v


func _build(car: String, worn: Dictionary) -> void:
	car_id = car
	add_child(body)
	paint = ShaderMaterial.new()
	paint.shader = preload("res://vfx/car_paint.gdshader")
	paint.set_shader_parameter("noise", _noise)
	rim_mat = part_material("rim").duplicate()
	rear_mat = part_material("light_rear").duplicate()
	var info := CarModels.raw(car)
	var sz: Vector3 = info["size"]
	paint.set_shader_parameter("half_size", Vector3(sz.x * 0.5, sz.y, sz.z * 0.5))
	if CarModels.has_model(car):
		var root := PartPack.open(CarModels.PATH % [car, "glb"])
		for n in root.find_children("*", "", true, false):
			var k := str(n.name)
			if k.begins_with("wheel_") and n is Node3D:
				var hub := Node3D.new()
				hub.position = info["wheels"].get(k, (n as Node3D).position)
				add_child(hub)
				n.owner = null
				n.get_parent().remove_child(n)
				(n as Node3D).position = Vector3.ZERO
				hub.add_child(n)
				hub.name = k
				wheel_nodes.append(hub)
		wheel_nodes.sort_custom(func(p: Node3D, q: Node3D) -> bool: return str(p.name) < str(q.name))
		for c in root.get_children():
			c.owner = null
			root.remove_child(c)
			body.add_child(c)
		root.free()
	else:
		_stand_in(sz, info)
	for k: String in info["mounts"]:
		var m := body.find_child(k, true, false) as Node3D
		if m == null:
			m = Node3D.new()
			m.name = k
			m.position = info["mounts"][k]
			body.add_child(m)
		mounts[k] = m
	for mi in PartPack.pieces(self):
		meshes.append(mi)
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			mi.set_surface_override_material(i, _mat(src.resource_name if src else "paint"))
	wear(worn)


## Every car has trim in a colour of its own, which does not change with the paint.
static func own_tints(car: String) -> Dictionary[String, Color]:
	var out: Dictionary[String, Color] = {}
	if FACTORY.has(car):
		out["accent"] = Color(str(FACTORY[car]["accent"]))
	return out


func _mat(n: String) -> Material:
	n = n.get_slice(".", 0).to_lower()
	match n:
		"paint":
			return paint
		"rim":
			return rim_mat
		"light_rear":
			return rear_mat
		"parts":
			return PartPack.material()
	return part_material(n)


## Only seen while a model has not been delivered yet. A release refuses to build with one missing (tests/assets).
func _stand_in(sz: Vector3, info: Dictionary) -> void:
	var b := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(sz.x, sz.y * 0.5, sz.z)
	b.mesh = bm
	b.position.y = sz.y * 0.5
	b.name = "body"
	body.add_child(b)
	for k: String in info["wheels"]:
		var hub := Node3D.new()
		hub.position = info["wheels"][k]
		hub.name = k
		var w := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = info["radius"]
		cm.bottom_radius = info["radius"]
		cm.height = 0.3
		w.mesh = cm
		w.rotation.z = PI * 0.5
		hub.add_child(w)
		add_child(hub)
		wheel_nodes.append(hub)


# --- Looks ------------------------------------------------------------------------------------------------------------

func wear(worn: Dictionary) -> void:
	var f: Dictionary = FACTORY.get(car_id, FACTORY["repo"])
	var look: Dictionary = f
	var ps: Content.Cosmetic = Content.skins.get(str(worn.get("paint", "")))
	if ps and not ps.look.is_empty():
		look = ps.look
	paint.set_shader_parameter("mode", int(look.get("mode", 0)))
	paint.set_shader_parameter("a", Color(str(look.get("a", "666666"))))
	paint.set_shader_parameter("b", Color(str(look.get("b", "222222"))))
	for k: String in ["metal", "rough", "flake", "shift", "glow"]:
		paint.set_shader_parameter(k, float(look.get(k, {"rough": 0.35, "metal": 0.2}.get(k, 0.0))))
	var ws: Content.Cosmetic = Content.skins.get(str(worn.get("wheel", "")))
	if ws and not ws.look.is_empty():
		rim_mat.set_shader_parameter("tint", Color(str(ws.look["rim"])))
		rim_mat.set_shader_parameter("rough", float(ws.look.get("rough", 0.3)))
		rim_mat.set_shader_parameter("metal", float(ws.look.get("metal", 1.0)))
		rim_mat.set_shader_parameter("glow", float(ws.look.get("glow", 0.0)))
	var gs: Content.Cosmetic = Content.skins.get(str(worn.get("glow", "")))
	if underglow:
		underglow.queue_free()
		underglow = null
	if gs and gs.look.has("a"):
		underglow = OmniLight3D.new()
		underglow.light_color = Color(str(gs.look["a"]))
		underglow.position.y = 0.28
		shrink_lights(_lights)
		underglow.light_specular = 0.2
		underglow.distance_fade_enabled = true
		underglow.distance_fade_begin = 60.0
		add_child(underglow)
		_glow_cycle = gs.look.has("cycle")
	if topper:
		topper.queue_free()
		topper = null
	var ts: Content.Cosmetic = Content.skins.get(str(worn.get("topper", "")))
	topper = Toppers.make(str(ts.look.get("model", "")) if ts else "")
	if topper and mounts.has("antenna"):
		mounts["antenna"].add_child(topper)


## Lamps do not get smaller with the car they hang on. A car that is a toy has to say so.
func shrink_lights(k: float) -> void:
	_lights = k
	if underglow:
		underglow.omni_range = 3.6 * k
		underglow.light_energy = 2.4 * pow(k, underglow.omni_attenuation)
		underglow.distance_fade_enabled = k >= 1.0


func add_headlights(range_m := 38.0) -> void:
	for k: String in ["headlight_l", "headlight_r"]:
		if not mounts.has(k):
			continue
		var l := SpotLight3D.new()
		l.light_color = Color(1.0, 0.88, 0.68)
		l.light_energy = 0.0
		l.spot_range = range_m
		l.spot_angle = 30.0
		l.spot_angle_attenuation = 0.9
		l.rotation.x = -0.06
		l.shadow_enabled = false
		l.distance_fade_enabled = true
		l.distance_fade_begin = 90.0
		mounts[k].add_child(l)
		headlights.append(l)


func set_headlights(energy: float) -> void:
	for l in headlights:
		l.light_energy = energy
		l.visible = energy > 0.01


## Bolts on what the build owns: aimed gun on the roof, helpers at the sides and the back.
func bolt(build: Build) -> void:
	for g in guns:
		g.queue_free()
	guns.clear()
	if special_gun:
		special_gun.queue_free()
		special_gun = null
	# Every car has its own party piece bolted to the back. A fourth gun goes on top of that.
	var on_top := 0.0
	if build.special != "" and GunModel.exists(build.special):
		special_gun = GunModel.make(build.special)
		mounts["mount_rear"].add_child(special_gun)
		special_gun.scale = Vector3.ONE * 0.85
		for m in special_gun.meshes:
			on_top = maxf(on_top, (m.get_aabb().end.y + (m.position.y if m.get_parent() == special_gun.barrel else 0.0)) * 0.85)
	var spots: Array[String] = ["mount_roof", "mount_left", "mount_right", "mount_rear"]
	for i in mini(build.guns.size(), spots.size()):
		var g := GunModel.make(build.guns[i].id, build.guns[i].mk, i == 0)
		mounts[spots[i]].add_child(g)
		if i == 1 or i == 2:
			g.scale = Vector3.ONE * 0.62
			g.position.x = -0.12 if i == 1 else 0.12
		elif i == 3:
			g.scale = Vector3.ONE * 0.7
			g.position.y = on_top * 0.9
		guns.append(g)
	Vfx.keep_marks_off(self)


func special_tip() -> Vector3:
	if special_gun:
		return special_gun.tip()
	return mounts["mount_rear"].global_position + Vector3.UP * 0.6 if mounts.has("mount_rear") else global_position + Vector3.UP * 1.5


func special_kick() -> void:
	if special_gun:
		special_gun.kick(0.3)


# --- Every frame ------------------------------------------------------------------------------------------------------

func _shade(k: StringName, v: float) -> void:
	if absf(_shown.get(k, -1.0) - v) < 0.004:
		return
	_shown[k] = v
	for m in meshes:
		m.set_instance_shader_parameter(k, v)
	for g in guns:
		g.shade(k, v)
	if special_gun:
		special_gun.shade(k, v)


func hurt_flash(amount := 1.0) -> void:
	_hurt = maxf(_hurt, amount)


func splash(amount: float) -> void:
	blood = minf(1.0, blood + amount)


## The Landlord's clamp, on the front wheel on the right. It turns with the steering, not with the wheel.
func _clamp_wheel(car: Car, yes: bool) -> void:
	if _clamp == null:
		if not yes or not PartPack.exists(CLAMP) or wheel_nodes.size() < 2:
			return
		_clamp = PartPack.open(CLAMP)
		for mi in PartPack.pieces(_clamp):
			for i in mi.mesh.get_surface_count():
				mi.set_surface_override_material(i, _mat(PartPack.stuff(mi.mesh, i)))
		_clamp.scale = Vector3.ONE * (car.wheels[1].radius / (CarModels.SIZE * car.big))
		wheel_nodes[1].add_child(_clamp)
	_clamp.visible = yes


func animate(car: Car, dt: float) -> void:
	if (car.clamped > 0.0) != (_clamp != null and _clamp.visible):
		_clamp_wheel(car, car.clamped > 0.0)
	_spin += car.speed / maxf(car.wheels[0].radius, 0.12) * dt
	var wild := 30.0 * dt if car.boosting and car.grounded and car.speed < 20.0 else 0.0
	_spin += wild
	for i in mini(wheel_nodes.size(), car.wheels.size()):
		var w := car.wheels[i]
		var n := wheel_nodes[i]
		var y := clampf(w.squash / car.big - Car.T.SAG, -Car.T.DROOP, 0.16 * CarModels.SIZE)
		var at := (w.at / car.big + Vector3(0.0, y, 0.0)) / CarModels.SIZE
		n.position = Vector3(at.x, lerpf(n.position.y, at.y, 1.0 - exp(-28.0 * dt)), at.z)
		n.rotation = Vector3(0.0, -car.steer_now * (0.5 if w.front else 0.0), 0.0)
		if i != 1 or car.clamped <= 0.0:    # The one with the clamp on it scrapes along.
			n.get_child(0).rotation.x = -_spin
	# The body leans on its springs: into the brakes, out of the corners.
	var acc := (car.linear_velocity - _last_v) / maxf(dt, 0.001)
	_last_v = car.linear_velocity
	var local := car.global_basis.inverse() * acc
	var target := Vector3.ZERO
	if car.grounded:
		target = Vector3(clampf(local.z * 0.0016, -0.07, 0.07), 0.0, clampf(local.x * -0.0017, -0.1, 0.1))
	_lean_v += ((target - _lean) * 190.0 - _lean_v * 15.0) * dt
	_lean += _lean_v * dt
	_lean = _lean.clamp(Vector3(-0.12, 0, -0.16), Vector3(0.12, 0, 0.16))
	body.rotation = _lean
	dirt = clampf(dirt + (0.006 if car.grounded else -0.001) * absf(car.speed) * 0.05 * dt, 0.15, 0.8)
	blood = maxf(0.0, blood - 0.010 * dt)
	damage = lerpf(damage, clampf(1.15 - 1.3 * car.hp / maxf(car.max_hp(), 1.0), 0.0, 1.0) if car.alive else 1.0, 1.0 - exp(-4.0 * dt))
	_hurt = maxf(0.0, _hurt - dt * 5.0)
	_shade(&"dirt", dirt)
	_shade(&"blood", blood)
	_shade(&"damage", damage)
	_shade(&"hurt", _hurt)
	rear_mat.set_shader_parameter("glow", 6.0 if car.control.throttle < -0.1 and car.speed > 1.0 else (0.8 if car.alive else 0.0))
	if underglow and _glow_cycle:
		underglow.light_color = Color.from_hsv(fposmod(Time.get_ticks_msec() * 0.00025, 1.0), 0.85, 1.0)
