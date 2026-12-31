class_name XRay
extends Node3D
## For a second or so one can see what is going on under the skin. One real skeleton that is lent to whoever has just broken
## something; it bends the way they bend, because it hangs on the same bones.

const FILE := "res://assets/characters/humans/xray_skeleton"

var _info: Dictionary = {}
var _bones: Dictionary[String, MeshInstance3D] = {}
var _home: Node3D
var _on: Fighter
var _mesh := ""                            ## The one that breaks.
var _until := 0.0
var _from := 0.0
var _skin: ShaderMaterial
var _bone: ShaderMaterial
var _hot: ShaderMaterial


func _init() -> void:
	name = "XRay"


func _ready() -> void:
	if not ResourceLoader.exists(FILE + ".glb"):
		return
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE + ".json"))
	_info = (v as Dictionary).get("meshes", {}) if v is Dictionary else {}
	_home = (load(FILE + ".glb") as PackedScene).instantiate() as Node3D
	add_child(_home)
	_home.visible = false
	_bone = ShaderMaterial.new()
	_bone.shader = preload("res://vfx/xray_bone.gdshader")
	for k: Array in [["t_diff", "_bone_diff.jpg"], ["t_nor", "_bone_nor.png"], ["t_arm", "_bone_arm.jpg"]]:
		if ResourceLoader.exists(FILE + str(k[1])):
			_bone.set_shader_parameter(k[0], load(FILE + str(k[1])))
	_hot = _bone.duplicate() as ShaderMaterial
	_hot.set_shader_parameter("hot", 1.0)
	_skin = ShaderMaterial.new()
	_skin.shader = preload("res://vfx/xray_skin.gdshader")
	for n in _home.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		_bones[str(mi.name)] = mi
		mi.material_override = _hot if str(mi.name).ends_with("_broken") else _bone
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.layers = 1 | Room.LAYER | Room.LOOSE
		mi.visible = false
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


static func mesh_of(part: String) -> String:
	return {"nose": "skull", "skull": "skull", "jaw": "jaw", "ribs": "ribcage", "arm_l": "forearm_l", "arm_r": "forearm_r", "leg_l": "shin_l", "leg_r": "shin_r"}.get(part, "")


func show_break(f: Fighter, part: String, until: float) -> void:
	stop()
	_mesh = mesh_of(part)
	if _home == null or not _bones.has(_mesh + "_broken") or not is_instance_valid(f.person):
		_mesh = ""
		return
	_on = f
	_until = until
	_from = Net.now()
	var skel := f.person.skel
	for n: String in _bones:
		var mi := _bones[n]
		if mi.get_parent() != skel:
			mi.get_parent().remove_child(mi)
			skel.add_child(mi)
			mi.transform = Transform3D.IDENTITY
		mi.skeleton = NodePath("..")
		var fit := mi.find_blend_shape_by_name("fit_" + f.who)
		for i in mi.get_blend_shape_count():
			mi.set_blend_shape_value(i, 1.0 if i == fit else 0.0)
		var broken := n.ends_with("_broken")
		var whole := n.trim_suffix("_broken")
		# What was broken before is still broken.
		var gone := whole == _mesh or f.broken.keys().any(func(p: String) -> bool: return mesh_of(p) == whole and p != "nose")
		mi.visible = broken == gone or (not broken and not _bones.has(n + "_broken"))
		if broken and whole == _mesh:
			_closed(mi, 1.0)
	for m: MeshInstance3D in f.person.body.meshes.values():
		m.material_override = _skin
	Game.fight.lights(0.30)


func _closed(mi: MeshInstance3D, v: float) -> void:
	var i := mi.find_blend_shape_by_name("closed")
	if i >= 0:
		mi.set_blend_shape_value(i, v)


func busy() -> bool:
	return _on != null


func on(slot: int) -> bool:
	return _on != null and _on.slot == slot


func stop() -> void:
	if _on == null:
		return
	if is_instance_valid(_on.person):
		for m: MeshInstance3D in _on.person.body.meshes.values():
			m.material_override = null
	for mi: MeshInstance3D in _bones.values():
		mi.visible = false
		if mi.get_parent() != _home and mi.get_parent():
			mi.get_parent().remove_child(mi)
			_home.add_child(mi)
			mi.skeleton = NodePath("")
	_on = null
	_mesh = ""
	Game.fight.lights(1.0)


## Before the person who has lent the bones goes away.
func _exit_tree() -> void:
	stop()


func _process(_dt: float) -> void:
	if _on == null:
		return
	if Net.now() >= _until or not is_instance_valid(_on.person):
		stop()
		return
	var t := Net.now() - _from
	# Cracks, holds for a blink, and flies apart.
	var mi := _bones[_mesh + "_broken"]
	_closed(mi, 1.0 - smoothstep(0.06, 0.55, t) * 0.95)
	var heat := exp(-t * 1.6)
	_hot.set_shader_parameter("hot", 0.35 + heat)
	_skin.set_shader_parameter("flash", exp(-t * 9.0))


func _facts() -> Dictionary:
	var d: Dictionary = _info.get(_mesh + "_broken", {})
	return d


## Where it broke, in the world.
func break_at() -> Vector3:
	var d := _facts()
	if d.is_empty() or _on == null or not is_instance_valid(_on.person):
		return Vector3.INF
	var per: Dictionary = d.get("break_point_of", {})
	var a: Array = per.get(_on.who, d["break_point"])
	var b := _on.person.body.at(_on.person.body.bone(str(d["bone"])))
	return b.origin + b.basis.orthonormalized() * Vector3(float(a[0]), float(a[1]), float(a[2]))


## From which side it is worth looking at.
func look_from() -> Vector3:
	var d := _facts()
	if d.is_empty() or _on == null or not d.has("look_from"):
		return Vector3(0.5, 0.2, 0.8)
	var a: Array = d["look_from"]
	var b := _on.person.body.at(_on.person.body.bone(str(d["bone"])))
	return (b.basis.orthonormalized() * Vector3(float(a[0]), float(a[1]), float(a[2]))).normalized()
