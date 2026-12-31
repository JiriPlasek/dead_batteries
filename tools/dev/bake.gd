extends Node
## Bakes crowd characters that are new or newer than their baked files.  --force=1 bakes all, --only=a,b picks.

func _ready() -> void:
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
