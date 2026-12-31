extends Node
## The first thing that runs. Has the other processor cores fetch what the start is going to need, while the first core is
## still busy reading scripts. `first_load.json` is written by tools/dev/first_load.sh; a file that is not in it, or one that
## no longer exists, costs time and nothing else.

const LIST := "res://core/first_load.json"

var first_ever := false                    ## This graphics card has never drawn any of this and has to learn it all.
var _asked: Array[String] = []


func _init() -> void:
	first_ever = DirAccess.get_files_at("user://vulkan").is_empty()
	var a := OS.get_cmdline_user_args()
	if DisplayServer.get_name() == "headless" or a.has("--one-by-one") or (" ".join(a).contains("--dev-script") and not a.has("--full")):
		return
	var list: Variant = JSON.parse_string(FileAccess.get_file_as_string(LIST))
	if not list is Array:
		return
	for p: Variant in list as Array:
		var path := str(p)
		if ResourceLoader.exists(path) and ResourceLoader.load_threaded_request(path) == OK:
			_asked.append(path)


## Everything is in its place by now. Until then all of it is held on to, so that nothing is fetched twice.
func let_go() -> void:
	for p in _asked:
		ResourceLoader.load_threaded_get(p)
	_asked.clear()
