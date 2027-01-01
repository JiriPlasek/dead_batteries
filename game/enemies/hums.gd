class_name Hums
extends RefCounted
## A few loops for many of a kind: whoever is nearest to the ear gets one, and keeps it as long as he is among the nearest.

var id := ""
var _loops: Array[AudioStreamPlayer3D] = []
var _whose := PackedInt32Array()


func _init(id_: String, n: int) -> void:
	id = id_
	_loops.resize(n)
	_whose.resize(n)
	_whose.fill(-1)


## Once a picture. how: is asked about each of them how loud he is and how high, as x and y.
func share(parent: Node, them: Array[Foe], reach: float, how: Callable) -> void:
	if not Sfx.has(id) or not parent.is_inside_tree():
		return
	if Game.room and Game.room.shown:
		quiet()                              # The map lies on the table, and nobody on it can be heard.
		return
	var cam := parent.get_viewport().get_camera_3d()
	var ear := cam.global_position if cam else Vector3.ZERO
	var near: Array[Foe] = []
	var far: Array[float] = []
	for f in them:
		var d := f.show.distance_squared_to(ear)
		if d > reach * reach or not f.alive or f.doomed > 0.0:
			continue
		var i := far.size()
		while i > 0 and far[i - 1] > d:
			i -= 1
		if i < _loops.size():
			far.insert(i, d)
			near.insert(i, f)
			if near.size() > _loops.size():
				far.pop_back()
				near.pop_back()
	var free: Array[int] = []
	for i in _loops.size():
		var keeps: Foe = null
		for f in near:
			if f.id == _whose[i]:
				keeps = f
		if keeps:
			near.erase(keeps)
			_play(parent, i, keeps, how)
		else:
			free.append(i)
	for i in free:
		if near.is_empty():
			_whose[i] = -1
			Sfx.level(_loops[i], 0.0)
		else:
			_play(parent, i, near.pop_front() as Foe, how)


func _play(parent: Node, i: int, f: Foe, how: Callable) -> void:
	if _loops[i] == null:
		_loops[i] = Sfx.loop3d(id, parent)
	_whose[i] = f.id
	_loops[i].global_position = f.centre()
	var v: Vector2 = how.call(f)
	Sfx.level(_loops[i], v.x, v.y)


func quiet() -> void:
	_whose.fill(-1)
	for p in _loops:
		Sfx.level(p, 0.0)
