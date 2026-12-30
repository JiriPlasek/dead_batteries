extends Node
## Start-up options, version, and the developer entry points used by automated tests.
## Everything after "--" on the command line is ours: --test, --dev-script=<file.gd>, --bot, --host, --join=<address> ...

var args: Dictionary[String, String] = {}
var version: String = str(ProjectSettings.get_setting("application/config/version"))


func _init() -> void:
	for a in OS.get_cmdline_user_args():
		var s := a.trim_prefix("--")
		var eq := s.find("=")
		if eq < 0:
			args[s] = "1"
		else:
			args[s.substr(0, eq)] = s.substr(eq + 1)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if args.has("dev-script") and OS.is_debug_build():
		_run_dev_script.call_deferred(args["dev-script"])


## Test runs never touch the player's own save, settings or window.
func is_test_run() -> bool:
	return args.has("test") or args.has("dev-script") or args.has("bot")


func has(a: String) -> bool:
	return args.has(a)


func opt(a: String, fallback := "") -> String:
	return args.get(a, fallback)


func _run_dev_script(path: String) -> void:
	var s := GDScript.new()
	s.source_code = FileAccess.get_file_as_string(path)
	if s.source_code == "":
		push_error("dev script not found: " + path)
		get_tree().quit(2)
		return
	if s.reload() != OK:
		get_tree().quit(3)
		return
	var n: Node = s.new()
	n.name = "DevScript"
	get_tree().root.add_child(n)


## Saves what is on screen. Used by test scripts and the photo key.
func shot(path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	if path.ends_with(".jpg"):
		img.save_jpg(path, 0.9)
	else:
		img.save_png(path)
	print("SHOT ", path)
