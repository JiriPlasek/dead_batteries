class_name Glass
extends Node3D
## Windows that cars fly through. The pane breaks, the pieces go along with the car, and after the wave somebody has put in a
## new one. Only for the eyes: what stops a car is the frame. Every machine does this for itself.

const NEAR := 16.0                     ## Panes further from the middle of their building than this do not exist.
const GRAVITY := 22.0
const LIES := 5.0                      ## Seconds a piece lies about.

class Pane:
	var node: Node3D
	var at := Transform3D.IDENTITY       ## Its middle; z goes through it.
	var half := Vector2.ONE

class Shard:
	var node: MeshInstance3D
	var vel := Vector3.ZERO
	var axis := Vector3.UP
	var spin := 0.0
	var left := LIES
	var lies := false

var _panes: Dictionary[Vector3, Array] = {}             ## Middle of the building -> its panes.
var _shards: Array[Shard] = []
var _kinds: Array[MeshInstance3D] = []


func _init() -> void:
	name = "Glass"


## Takes note of every "..._glass_<n>" of a building.
func take(model: Node3D) -> void:
	var list: Array[Pane] = []
	var mid := Vector3.ZERO
	for n in model.find_children("*_glass_*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var p := Pane.new()
		p.node = mi
		p.at = model.transform * mi.transform
		var box := mi.get_aabb()
		p.half = Vector2(box.size.x, box.size.y) * 0.5
		list.append(p)
		mid += p.at.origin
	if list.is_empty():
		return
	_panes[mid / list.size()] = list
	if _kinds.is_empty():
		var bits: Node3D = (load("res://assets/structures/tower_shards.glb") as PackedScene).instantiate()
		Surfaces.dress(bits)
		for n in bits.find_children("shard_*", "MeshInstance3D", true, false):
			_kinds.append(n)
			n.get_parent().remove_child(n)
			n.owner = null
		bits.free()


func _exit_tree() -> void:
	for k in _kinds:
		k.free()
	_kinds.clear()


## New windows everywhere.
func tidy() -> void:
	for m in _panes:
		for p: Pane in _panes[m]:
			p.node.visible = true
	for s in _shards:
		s.node.queue_free()
	_shards.clear()


func _physics_process(dt: float) -> void:
	for m in _panes:
		for c: Car in Game.cars.all.values() if Game.cars else []:
			if c.global_position.distance_squared_to(m) > NEAR * NEAR:
				continue
			for p: Pane in _panes[m]:
				if p.node.visible and _touches(c, p):
					_break(p, c)
	for i in range(_shards.size() - 1, -1, -1):
		if not _fly(_shards[i], dt):
			_shards[i].node.queue_free()
			_shards.remove_at(i)


func _touches(c: Car, p: Pane) -> bool:
	var l := (c.middle() - p.at.origin) * p.at.basis
	if absf(l.z) > 2.0:
		return false
	return Horde.car_gap(c, p.at * Vector3(clampf(l.x, -p.half.x, p.half.x), clampf(l.y, -p.half.y, p.half.y), 0.0)) < 0.08


func _break(p: Pane, c: Car) -> void:
	p.node.visible = false
	var v := c.linear_velocity
	var at := c.middle()
	Sfx.at("window_break", p.at.origin, 4.0)
	Game.vfx.ice(p.at.origin, 9)
	for k in _kinds:
		var s := Shard.new()
		s.node = k.duplicate() as MeshInstance3D
		s.node.transform = p.at * k.transform
		s.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		s.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
		add_child(s.node)
		s.node.reset_physics_interpolation()
		# What was hit goes with the car, the corners only fall out.
		var away := s.node.position - at
		var close := clampf(1.0 - away.length() / 3.2, 0.0, 1.0)
		s.vel = v * randf_range(0.45, 0.95) * close + away.normalized() * randf_range(1.0, 4.0) + Vector3(randf_range(-1, 1), randf_range(-0.5, 2.5), randf_range(-1, 1))
		s.axis = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
		s.spin = randf_range(3.0, 14.0)
		s.left = LIES * randf_range(0.7, 1.0)
		_shards.append(s)
	if c.slot == Net.my_slot:
		Sfx.dale("tower_glass", 1, 900.0)


func _fly(s: Shard, dt: float) -> bool:
	s.left -= dt
	if s.lies:
		return s.left > 0.0
	s.vel.y -= GRAVITY * dt
	var next := s.node.position + s.vel * dt
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(s.node.position, next + s.vel.normalized() * 0.1, 1))
	if hit:
		var n: Vector3 = hit["normal"]
		next = (hit["position"] as Vector3) + n * 0.05
		if n.y > 0.6:
			# Flat on the ground, whichever side is up.
			s.lies = true
			s.node.position = next
			s.node.basis = Basis(Quaternion(Vector3.BACK, n)) * Basis(Vector3.BACK, randf() * TAU)
			return true
		s.vel = s.vel.bounce(n) * 0.3
	s.node.position = next
	s.node.basis = Basis(s.axis, s.spin * dt) * s.node.basis
	return s.left > 0.0
