extends Node
## Are the clips of the crowd what their makers sent? Compares what Godot imported with the file itself, joint by joint, and
## measures how fast the feet go backwards while they stand on the ground: that is the speed at which nobody slides.
##   GODOT_ARGS="--headless" tools/dev/run.sh -t 300 tools/dev/clips.gd [--ids=roach,spider]
const DIR := "res://assets/characters/crowd/"
const FEET: Array[String] = ["foot", "toe", "hand", "tip"]


func _ready() -> void:
	var ids: Array[String] = []
	for f in DirAccess.get_files_at(DIR):
		if f.ends_with(".glb") and (not App.has("ids") or App.opt("ids").split(",").has(f.get_basename())):
			ids.append(f.get_basename())
	for id in ids:
		_look(id)
	get_tree().quit()


func _look(id: String) -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + id + ".json"))
	var here := (load(DIR + id + ".glb") as PackedScene).instantiate() as Node3D
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(DIR + id + ".glb"), st) != OK:
		print("%s: the file cannot be read" % id)
		return
	var there := doc.generate_scene(st, 30.0) as Node3D
	add_child(here)
	add_child(there)
	var a := _parts(here)
	var b := _parts(there)
	var line: Array[String] = []
	for n in (a[1] as AnimationPlayer).get_animation_list():
		if n == "RESET":
			continue
		var x := _record(a, n)
		var y := _record(b, n)
		var worst := 0.0
		var who := ""
		var at := 0
		for f in mini(x.size(), y.size()):
			for k: String in y[f]:
				if x[f].has(k):
					var d := (x[f][k] as Vector3).distance_to(y[f][k])
					if d > worst:
						worst = d
						who = k
						at = f
		line.append("%s %.1f cm%s" % [n, worst * 100.0, " (%s, frame %d)" % [who, at] if worst > 0.02 else ""])
	print("%-24s off by at most: %s" % [id, ", ".join(line)])
	for n: String in ["walk", "run"]:
		var clips: Dictionary = info.get("clips", {})
		if clips.has(n):
			print("%-24s %s says %.2f m/s, its feet %s" % ["", n, float((clips[n] as Dictionary).get("speed_mps", 0.0)), _pace(_record(b, n), float((clips[n] as Dictionary)["length_s"]))])
	here.free()
	there.free()


func _parts(n: Node) -> Array:
	return [n.find_children("*", "Skeleton3D", true, false)[0], n.find_children("*", "AnimationPlayer", true, false)[0]]


## Where every joint is, frame by frame.
func _record(p: Array, clip: String) -> Array[Dictionary]:
	var sk: Skeleton3D = p[0]
	var ap: AnimationPlayer = p[1]
	var out: Array[Dictionary] = []
	var secs := ap.get_animation(clip).length
	var frames := maxi(2, roundi(secs * 30.0) + 1)
	sk.reset_bone_poses()
	ap.play(clip)
	for f in frames:
		ap.seek(secs * f / (frames - 1), true)
		sk.force_update_all_bone_transforms()
		var row := {}
		for i in sk.get_bone_count():
			row[sk.get_bone_name(i)] = sk.get_bone_global_pose(i).origin
		out.append(row)
	return out


## While a foot is down it goes back as fast as the body goes on.
func _pace(rows: Array[Dictionary], secs: float) -> String:
	var dt := secs / (rows.size() - 1)
	var all: Array[float] = []
	for k: String in rows[0]:
		var low := k.to_lower()
		if not FEET.any(func(w: String) -> bool: return low.contains(w)):
			continue
		var floor_ := INF
		for r in rows:
			floor_ = minf(floor_, (r[k] as Vector3).y)
		if floor_ > 0.35:
			continue                       # A hand that never gets there.
		for f in rows.size() - 1:
			var u: Vector3 = rows[f][k]
			var v: Vector3 = rows[f + 1][k]
			if u.y < floor_ + 0.03 and v.y < floor_ + 0.03:
				all.append((v.z - u.z) / dt)
	if all.is_empty():
		return "never touch the ground"
	all.sort()
	return "%.2f (middle of %d samples, half of them between %.2f and %.2f)" % [all[all.size() / 2], all.size(), all[all.size() / 4], all[all.size() * 3 / 4]]
