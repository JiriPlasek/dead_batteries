class_name GunModel
extends Node3D
## A gun on a mount: base stays, barrel turns and kicks, muzzle is where things come out.

const PATH := "res://assets/guns/%s.glb"

var id := ""
var barrel: Node3D
var muzzle: Node3D
var meshes: Array[MeshInstance3D] = []
var heat := 0.0
var _kick := 0.0
var _rest := Vector3.ZERO
var _aim := Vector3.FORWARD


static func exists(gun: String) -> bool:
	return ResourceLoader.exists(PATH % gun)


static func make(gun: String, mk := 1, main := false) -> GunModel:
	var g := GunModel.new()
	g.id = gun
	g._build(mk, main)
	return g


func _build(mk: int, _main: bool) -> void:
	if ResourceLoader.exists(PATH % id):
		var root := (load(PATH % id) as PackedScene).instantiate()
		add_child(root)
		barrel = root.find_child("barrel", true, false) as Node3D
		muzzle = root.find_child("muzzle", true, false) as Node3D
	else:
		barrel = MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(0.16, 0.16, 1.1)
		(barrel as MeshInstance3D).mesh = b
		barrel.position = Vector3(0, 0.25, 0)
		add_child(barrel)
	if barrel == null:
		barrel = self
	if muzzle == null:
		muzzle = Node3D.new()
		muzzle.position = Vector3(0, 0, -0.7)
		barrel.add_child(muzzle)
	_rest = barrel.position
	for n in find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		meshes.append(mi)
		if mi.mesh is ArrayMesh:
			PartPack.dress(mi)
		for i in mi.mesh.get_surface_count():
			var k := PartPack.stuff(mi.mesh, i)
			mi.set_surface_override_material(i, PartPack.material() if k == "parts" else CarVisual.part_material(k))
	# Better marks are painted with rings, so an upgrade can be seen on somebody else's car.
	for k in mk - 1:
		var ring := MeshInstance3D.new()
		var t := TorusMesh.new()
		t.inner_radius = 0.085
		t.outer_radius = 0.125
		t.rings = 16
		t.ring_segments = 8
		ring.mesh = t
		ring.rotation.x = PI * 0.5
		ring.position = Vector3(0, muzzle.position.y, muzzle.position.z * (0.35 + 0.13 * k))
		ring.material_override = CarVisual.part_material("brass" if mk < 5 else "glow")
		barrel.add_child(ring)


func shade(k: StringName, v: float) -> void:
	for m in meshes:
		m.set_instance_shader_parameter(k, v)


## Points the barrel at a place in the world.
func aim_at(p: Vector3, dt: float, quick := 26.0) -> void:
	var local := to_local(p) - _rest
	if local.length_squared() < 0.04:
		return
	_aim = _aim.slerp(local.normalized(), 1.0 - exp(-quick * dt)).normalized() if _aim.dot(local.normalized()) > -0.98 else local.normalized()
	if barrel == self:
		return
	var flat := Vector2(_aim.x, _aim.z).length()
	barrel.rotation = Vector3(atan2(_aim.y, flat), atan2(-_aim.x, -_aim.z), 0.0)
	_kick = lerpf(_kick, 0.0, 1.0 - exp(-14.0 * dt))
	barrel.position = _rest + barrel.basis.z * _kick
	heat = maxf(0.0, heat - dt * 0.5)
	if not meshes.is_empty():
		shade(&"heat", clampf(heat - 0.25, 0.0, 1.0))


func kick(amount: float) -> void:
	_kick = minf(_kick + amount, 0.3)
	heat = minf(1.2, heat + amount * 0.16)


func tip() -> Vector3:
	return muzzle.global_position if muzzle.is_inside_tree() else global_position
