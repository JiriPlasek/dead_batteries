extends Node
## Lays a cloth over every car, tight from high place to high place, and writes down where it lies: that is the shape of a
## spider's web on it (game/enemies/web.gd). Has to be run again when the bodywork of a car changes or a new car comes.
##   GODOT_ARGS="--headless --fixed-fps 120" bash tools/dev/run.sh -t 300 tools/dev/drape.gd [--only=repo]
const FILE := "res://assets/vehicles/silk.json"
const ALONG := 24                      ## Slices from nose to tail, without what hangs down at either end.
const SKIRT := 3
const LOW := 0.22                      ## It ends this far up the bodywork.
const GRAIN := 0.05                    ## So close together are the places on every triangle that are looked at.
const BRIDGE := 0.45                   ## So high at most does it hang over what is under it.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var cars := {}
	var only := App.opt("only", "")
	for id: String in Content.cars:
		if only != "" and not id in only.split(","):
			continue
		var t := Time.get_ticks_msec()
		var v := CarVisual.make(id)
		add_child(v)
		var p := _drape(v)
		v.queue_free()
		cars[id] = p
		print("DRAPE %s: %d places, %d ms" % [id, p.size() / 3, Time.get_ticks_msec() - t])
	if only != "":
		get_tree().quit()
		return
	var f := FileAccess.open(ProjectSettings.globalize_path(FILE), FileAccess.WRITE)
	f.store_string(JSON.stringify({
		"about": "How a spider's web lies on each car, in the space of its model. Rows from nose to tail, in every row the places from left to right. Made by tools/dev/drape.gd.",
		"across": Web.ACROSS, "cars": cars}))
	f.close()
	get_tree().quit()


func _drape(v: CarVisual) -> Array[float]:
	var back := v.body.global_transform.affine_inverse()
	var tris := PackedVector3Array()
	for mi in v.meshes:
		if is_instance_valid(mi) and v.body.is_ancestor_of(mi) and mi.mesh:
			tris.append_array((back * mi.global_transform) * mi.mesh.get_faces())
	var lo := tris[0]
	var hi := tris[0]
	for p in tris:
		lo = lo.min(p)
		hi = hi.max(p)
	var bins: Array[PackedVector2Array] = []
	for i in ALONG:
		bins.append(PackedVector2Array())
	var per := ALONG / (hi.z - lo.z)
	for i in range(0, tris.size(), 3):
		var a := tris[i]
		var ab := tris[i + 1] - a
		var ac := tris[i + 2] - a
		var n := clampi(ceili(maxf(ab.length(), maxf(ac.length(), (ac - ab).length())) / GRAIN), 1, 90)
		for j in n + 1:
			for k in n + 1 - j:
				var p := a + ab * (float(j) / n) + ac * (float(k) / n)
				bins[clampi(int((p.z - lo.z) * per), 0, ALONG - 1)].append(Vector2(p.x, p.y))
	var low := lerpf(lo.y, hi.y, LOW)
	var rows: Array[PackedVector3Array] = []
	for i in ALONG:
		var z := lo.z + (i + 0.5) / per
		if i == 0:
			z = lo.z
		elif i == ALONG - 1:
			z = hi.z
		var over := _over(Geometry2D.convex_hull(bins[i]), low)
		var row := PackedVector3Array()
		for q in _even(over, Web.ACROSS):
			row.append(Vector3(q.x, q.y, z))
		rows.append(row)
	# From slice to slice: what lies lower than its neighbours is bridged, and hangs through a little.
	var first: Array[PackedVector3Array] = []
	for r in rows:
		first.append(r.duplicate())
	for step in 120:
		for i in range(1, ALONG - 1):
			var row := rows[i]
			for j in Web.ACROSS:
				var out := _out(row, j)
				var mid := (rows[i - 1][j] + rows[i + 1][j]) * 0.5
				var d := (mid - row[j]).dot(out) - 0.004
				if d > 0.0 and (row[j] - first[i][j]).dot(out) < BRIDGE:
					row[j] += out * d
			rows[i] = row
	# And it hangs down at the front and at the back.
	for end: int in [0, ALONG - 1]:
		var edge := rows[0 if end == 0 else rows.size() - 1].duplicate()
		for k in range(1, SKIRT + 1):
			var row := PackedVector3Array()
			for j in Web.ACROSS:
				var p := edge[j]
				row.append(Vector3(p.x, lerpf(p.y, minf(p.y, low), float(k) / SKIRT), p.z + (-0.02 if end == 0 else 0.02) * k))
			if end == 0:
				rows.push_front(row)
			else:
				rows.push_back(row)
	var out_: Array[float] = []
	for r in rows:
		for p in r:
			for x: float in [p.x, p.y, p.z]:
				out_.append(snappedf(x, 0.001))
	return out_


## Which way is outside at one place of a slice.
func _out(row: PackedVector3Array, j: int) -> Vector3:
	var d := row[mini(j + 1, row.size() - 1)] - row[maxi(j - 1, 0)]
	return Vector3(-d.y, d.x, 0.0).normalized()


## The upper side of a hull, left to right, down to `low` at either end.
func _over(p: PackedVector2Array, low: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	p.sort()
	for q in p:
		while out.size() > 1 and (out[out.size() - 1] - out[out.size() - 2]).cross(q - out[out.size() - 1]) >= 0.0:
			out.remove_at(out.size() - 1)
		out.append(q)
	if out[0].y > low:
		out.insert(0, Vector2(out[0].x, low))
	if out[out.size() - 1].y > low:
		out.append(Vector2(out[out.size() - 1].x, low))
	return out


## `n` places along a line, equally far apart.
func _even(line: PackedVector2Array, n: int) -> PackedVector2Array:
	var long := 0.0
	for i in line.size() - 1:
		long += line[i].distance_to(line[i + 1])
	var out := PackedVector2Array()
	var i := 0
	var done := 0.0
	for k in n:
		var want := long * k / (n - 1)
		while i < line.size() - 2 and done + line[i].distance_to(line[i + 1]) < want:
			done += line[i].distance_to(line[i + 1])
			i += 1
		out.append(line[i].move_toward(line[i + 1], want - done))
	return out
