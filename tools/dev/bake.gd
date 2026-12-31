extends Node
## Bakes crowd characters and joins cars, guns and machines, if they are new or newer than what was baked.
## --force=1 bakes all, --only=a,b picks.

const MODELS: Array[String] = ["res://assets/vehicles/", "res://assets/guns/", "res://assets/characters/machines/", "res://assets/pickups/transmitter.glb"]
const APART: Array[String] = ["projectiles", "giant_hands", "landlord_col", "landlord_ramps", "eviction_notice", "bait", "bait_mound", "bait_hole", "bait_cut", "bait_piece"]          ## These are taken to pieces by whoever uses them.


func _models() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PartPack.READY.get_base_dir()))
	for m in MODELS:
		var files: Array[String] = []
		if m.ends_with(".glb"):
			files.append(m)
		else:
			for f in DirAccess.get_files_at(m):
				if f.ends_with(".glb"):
					files.append(m + f)
		for f in files:
			var id := f.get_file().get_basename()
			var out := PartPack.READY % id
			if id in APART or App.has("only") and not App.opt("only").split(",").has(id) or not ResourceLoader.exists(f):
				continue
			if FileAccess.file_exists(out) and not App.has("force") and not App.has("only") and FileAccess.get_modified_time(out) >= FileAccess.get_modified_time(f):
				continue
			var t := Time.get_ticks_msec()
			var err := ResourceSaver.save(PartPack.join(f), out, ResourceSaver.FLAG_COMPRESS)
			print("joined %s: %.1f MB, %d ms%s" % [id, FileAccess.get_file_as_bytes(out).size() / 1e6, Time.get_ticks_msec() - t, "" if err == OK else ", ERROR %d" % err])


func _ready() -> void:
	_models()
	var dir := "res://assets/characters/crowd/"
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".glb"):
			continue
		var id := f.get_basename()
		if App.has("only") and not App.opt("only").split(",").has(id):
			continue
		var out := CrowdBaker.OUT + id + ".json"
		if FileAccess.file_exists(out) and not App.has("force") and not App.has("only") \
				and FileAccess.get_modified_time(out) > FileAccess.get_modified_time(dir + f):
			continue
		if not ResourceLoader.exists(dir + f):
			print("%s is not imported yet: tools/dev/import.sh first" % id)
			continue
		var t := Time.get_ticks_msec()
		var i := CrowdBaker.bake(id, dir + f)
		print("baked %s: %d tris, %d bones, %d frames, %s, %d ms" % [id, i["tris"], i["bones"], i["rows"], (i["anims"] as Dictionary).keys(), Time.get_ticks_msec() - t])
	get_tree().quit()
