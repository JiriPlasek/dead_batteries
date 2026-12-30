extends Node
## Finds places where a car can get underneath the map: fills the air with probes, starting from the open sky, and reports
## where they end up below the ground without being in a pipe.  --act=0 --probe=0.55 [--box=x,z,half] [--deep=1.2]
const STEP := 0.5


func _ready() -> void:
	Game.arena.open(int(App.opt("act", "0")))
	var d := Game.arena.map.data
	for i in 3:
		await get_tree().physics_frame
	var boxes: Array[Vector3] = []
	if App.has("box"):
		var b := App.opt("box").split(",")
		boxes.append(Vector3(float(b[0]), float(b[2]), float(b[1])))
	else:
		for m: Dictionary in d.layout.get("mouths", []):
			boxes.append(Vector3(m["x"], 24.0, m["z"]))
		if d.layout.has("tunnel"):
			var w: Array = d.layout["tunnel"]["window"]
			boxes.append(Vector3(w[0], 12.0, w[1]))
		for c: Dictionary in d.layout.get("collars", []):
			boxes.append(Vector3(c["x"], 14.0, c["z"]))
	var total := 0
	for b in boxes:
		total += _fill(d, b)
	print("LEAKS %d in %d places searched" % [total, boxes.size()])
	get_tree().quit()


func _axis(d: MapData, p: Vector3) -> float:
	var best := 1e9
	if not d.layout.has("tunnel"):
		return best
	var r := float(d.layout["tunnel"]["radius"])
	var len_ := d.tunnel_s[d.tunnel_s.size() - 1]
	var s := 0.0
	while s <= len_:
		best = minf(best, (d.tunnel_pos(s) + Vector3.UP * r).distance_to(p))
		s += 1.0
	return best


func _fill(d: MapData, box: Vector3) -> int:
	var half := box.y
	var space := Game.arena.get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var sp := SphereShape3D.new()
	sp.radius = float(App.opt("probe", "0.55"))
	q.shape = sp
	q.collision_mask = 1
	var lo := Vector3(box.x - half, -26.0, box.z - half)
	var n := Vector3i(int(half * 2.0 / STEP), int(44.0 / STEP), int(half * 2.0 / STEP))
	var seen := PackedByteArray()
	seen.resize(n.x * n.y * n.z)
	var parent := PackedInt32Array()
	parent.resize(n.x * n.y * n.z)
	var todo := PackedInt32Array()
	var add := func(x: int, y: int, z: int, from: int) -> void:
		var i := (y * n.z + z) * n.x + x
		if seen[i] != 0:
			return
		q.transform.origin = lo + Vector3(x, y, z) * STEP
		seen[i] = 1 if space.intersect_shape(q, 1).is_empty() else 2
		if seen[i] == 1:
			parent[i] = from
			todo.append(i)
	for x in n.x:
		for z in n.z:
			add.call(x, n.y - 1, z, -1)
	var at := 0
	var bad: Dictionary[int, int] = {}
	while at < todo.size():
		var i := todo[at]
		at += 1
		var x := i % n.x
		var z := (i / n.x) % n.z
		var y := i / (n.x * n.z)
		var p := lo + Vector3(x, y, z) * STEP
		if _under(d, p):
			# Walk back to where it slipped under.
			var k := i
			while parent[k] >= 0:
				var o := parent[k]
				var pp := lo + Vector3(o % n.x, o / (n.x * n.z), (o / n.x) % n.z) * STEP
				if not _under(d, pp):
					break
				k = o
			bad[k] = int(bad.get(k, 0)) + 1
			continue
		for o: Vector3i in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]:
			var c := Vector3i(x, y, z) + o
			if c.x >= 0 and c.y >= 0 and c.z >= 0 and c.x < n.x and c.y < n.y and c.z < n.z:
				add.call(c.x, c.y, c.z, i)
	print("around (%.0f, %.0f): %d cells of air, %d leaks" % [box.x, box.z, todo.size(), bad.size()])
	var shown := 0
	for k in bad:
		var p := lo + Vector3(k % n.x, k / (n.x * n.z), (k / n.x) % n.z) * STEP
		if shown < 14:
			print("   at (%.1f, %.1f, %.1f), ground there %.1f, from the pipe's axis %.1f" % [p.x, p.y, p.z, d.height(p.x, p.z), _axis(d, p)])
		shown += 1
	return bad.size()


func _under(d: MapData, p: Vector3) -> bool:
	if p.y > d.height(p.x, p.z) - float(App.opt("deep", "2.6")) or _in_mouth(d, p):
		return false
	if d.layout.has("tunnel"):
		var w: Array = d.layout["tunnel"]["window"]
		if Vector2(p.x - w[0], p.z - w[1]).length() < 4.9:
			return false
	return _axis(d, p) > 6.0


## The flared entrances lie outside the pipe's radius and are allowed to.
func _in_mouth(d: MapData, p: Vector3) -> bool:
	for m: Dictionary in d.layout.get("mouths", []):
		if Vector2(p.x - m["x"], p.z - m["z"]).length() < 9.0 and p.y > float(m["y"]) - 0.5:
			return true
	return false
