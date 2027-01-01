extends Node
## Loads every script, shader and scene in the project and reports what does not compile.
## godot --headless --path game -- --dev-script=<abs path to this file>

func _ready() -> void:
	var bad := 0
	var n := 0
	for f in _files("res://"):
		if f.ends_with(".gd"):
			n += 1
			var s: GDScript = load(f)
			if s == null or (not s.can_instantiate() and not s.is_abstract()):
				print("BAD ", f)
				bad += 1
		elif f.ends_with(".gdshader") or f.ends_with(".tscn"):
			n += 1
			if load(f) == null:
				print("BAD ", f)
				bad += 1
	# The tests themselves. They are not in the project, so nobody else notices when one no longer fits the game.
	var tests := App.opt("tests", "")
	if tests:
		for f in DirAccess.get_files_at(tests):
			if f.ends_with(".gd") and f != "check.gd":
				n += 1
				var s: GDScript = load(tests.path_join(f))
				if s == null or not s.can_instantiate():
					print("BAD ", tests.get_file().path_join(f))
					bad += 1
	print("CHECK %d files, %d bad" % [n, bad])
	get_tree().quit(1 if bad > 0 else 0)


func _files(dir: String) -> Array[String]:
	var out: Array[String] = []
	for d in DirAccess.get_directories_at(dir):
		if not d.begins_with(".") and not (dir == "res://" and d == "assets"):
			out.append_array(_files(dir.path_join(d)))
	for f in DirAccess.get_files_at(dir):
		out.append(dir.path_join(f))
	return out
