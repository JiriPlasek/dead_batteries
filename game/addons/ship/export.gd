@tool
extends EditorExportPlugin
## The engine keeps every shader it has compiled in user://shader_cache, and looks into res://.godot/shader_cache for the
## ones it does not have there. tools/release/warm.sh plays the game once and leaves the first of these for us.


func _get_name() -> String:
	return "Ship"


func _export_begin(_features: PackedStringArray, _is_debug: bool, _path: String, _flags: int) -> void:
	var from := ProjectSettings.globalize_path("res://").path_join("../.cache/warm/Dead Batteries/shader_cache").simplify_path()
	var n := _add(from, "res://.godot/shader_cache")
	print("shaders shipped: %d" % n)


func _add(from: String, to: String) -> int:
	var n := 0
	for f in DirAccess.get_files_at(from):
		add_file(to.path_join(f), FileAccess.get_file_as_bytes(from.path_join(f)), false)
		n += 1
	for d in DirAccess.get_directories_at(from):
		n += _add(from.path_join(d), to.path_join(d))
	return n
