@tool
extends EditorPlugin

var _p := preload("export.gd").new()


func _enter_tree() -> void:
	add_export_plugin(_p)


func _exit_tree() -> void:
	remove_export_plugin(_p)
