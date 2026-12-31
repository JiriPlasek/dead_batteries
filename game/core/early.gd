extends Node
## The first thing that runs. Has the other processor cores fetch what the start is going to need, while the first core is
## still busy reading scripts. Once the menu is up it fetches the small things that turn up sooner or later, and later on
## what the next act needs while this one is being played. The lists are written by tools/dev/first_load.sh; a file that is
## not in them, or one that no longer exists, costs time and nothing else.

const LIST := "res://core/first_load.json"
const ACT_LIST := "res://core/load_%s.json"
const WIDE := 3                            ## So many files at a time while somebody is playing.
const GLOBALS: Dictionary[String, RenderingServer.GlobalShaderParameterType] = {
	"bool": RenderingServer.GLOBAL_VAR_TYPE_BOOL, "int": RenderingServer.GLOBAL_VAR_TYPE_INT, "float": RenderingServer.GLOBAL_VAR_TYPE_FLOAT,
	"vec2": RenderingServer.GLOBAL_VAR_TYPE_VEC2, "vec3": RenderingServer.GLOBAL_VAR_TYPE_VEC3, "vec4": RenderingServer.GLOBAL_VAR_TYPE_VEC4,
	"color": RenderingServer.GLOBAL_VAR_TYPE_COLOR}
const UPDATE := "DeadBatteries.%s-update.pck"      ## Next to the game. %s: the big download it belongs on top of.

var first_ever := false                    ## This graphics card has never drawn any of this and has to learn it all.
var _asked: Array[String] = []
var _act := ""
var _next: Array[String] = []
var _coming: Array[String] = []
var _held: Array[Resource] = []
var _soon: Array[String] = []
var _way: Array[String] = []
var _small: Array[Resource] = []
var _calls: Dictionary[String, Array] = {}


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_update()
	first_ever = not DirAccess.dir_exists_absolute("user://vulkan") or DirAccess.get_files_at("user://vulkan").is_empty()
	var a := OS.get_cmdline_user_args()
	if DisplayServer.get_name() == "headless" or a.has("--one-by-one") or (" ".join(a).contains("--dev-script") and not a.has("--full")):
		return
	for path in _list(LIST):
		if ResourceLoader.load_threaded_request(path) == OK:
			_asked.append(path)


## Not everything has to be downloaded again for every version: a small file next to the game replaces what has changed
## since the big one. It has to be in place before any other script is read, so this is the first thing that ever happens.
## One that belongs to another big download has another name and is left alone. Made by tools/release/update.sh.
func _update() -> void:
	if OS.has_feature("editor"):
		return
	var file := OS.get_executable_path().get_base_dir().path_join(UPDATE % str(ProjectSettings.get_setting("application/config/version")))
	if not FileAccess.file_exists(file):
		return
	if not ProjectSettings.load_resource_pack(file):
		push_error("the update cannot be read: " + file)
		return
	# The engine has read the project's settings long ago. What is new in there is told to it now.
	var f := FileAccess.open("res://project.binary", FileAccess.READ)
	if f == null or f.get_buffer(4).get_string_from_ascii() != "ECFG":
		push_error("the update brings no settings: " + file)
		return
	for i in f.get_32():
		var key := f.get_buffer(f.get_32()).get_string_from_utf8()
		var v: Variant = bytes_to_var_with_objects(f.get_buffer(f.get_32()))
		if key == "" or key.begins_with("autoload/"):
			continue
		# Colours and numbers all shaders share have to be announced one by one.
		if key.begins_with("shader_globals/") and not ProjectSettings.has_setting(key):
			var d: Dictionary = v
			if GLOBALS.has(d["type"]):
				RenderingServer.global_shader_parameter_add(StringName(key.get_slice("/", 1)), GLOBALS[d["type"]], d["value"])
			else:
				push_error("no way yet to announce %s, a %s" % [key, d["type"]])
		ProjectSettings.set_setting(key, v)
	InputMap.load_from_project_settings()
	print("update: ", file.get_file(), ", now ", ProjectSettings.get_setting("application/config/version"))


static func _list(file: String) -> Array[String]:
	var out: Array[String] = []
	var list: Variant = JSON.parse_string(FileAccess.get_file_as_string(file)) if FileAccess.file_exists(file) else null
	if list is Array:
		for p: Variant in list as Array:
			if ResourceLoader.exists(str(p)):
				out.append(str(p))
	return out


## Everything is in its place by now. Until then all of it is held on to, so that nothing is fetched twice.
func let_go() -> void:
	for p in _asked:
		ResourceLoader.load_threaded_get(p)
	_asked.clear()


# --- By the way ---------------------------------------------------------------------------------------------------------------

## Small things that turn up sooner or later: sounds, pictures. They come one after the other and stay for good, so that the
## first of its kind does not have to be read from the disk in the middle of everything.
func soon(files: Array[String]) -> void:
	if DisplayServer.get_name() != "headless":
		_soon.append_array(files)


## Has a file read by another core and calls `then` with it once it is there.
func fetch(path: String, then: Callable) -> void:
	if ResourceLoader.has_cached(path) or (not _calls.has(path) and ResourceLoader.load_threaded_request(path) != OK):
		then.call(load(path))
	else:
		(_calls.get_or_add(path, []) as Array).append(then)


func _process(_dt: float) -> void:
	for p: String in _calls.keys():
		if ResourceLoader.load_threaded_get_status(p) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			var r := ResourceLoader.load_threaded_get(p)
			var all := _calls[p]
			_calls.erase(p)
			for c: Callable in all:
				if c.is_valid():
					c.call(r)
	for i in range(_way.size() - 1, -1, -1):
		if ResourceLoader.load_threaded_get_status(_way[i]) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_small.append(ResourceLoader.load_threaded_get(_way[i]))
			_way.remove_at(i)
	while _way.size() < WIDE and not _soon.is_empty():
		var p: String = _soon.pop_back()
		if ResourceLoader.exists(p) and ResourceLoader.load_threaded_request(p) == OK:
			_way.append(p)


# --- The next act -------------------------------------------------------------------------------------------------------------

## Starts fetching what an act needs, a few files at a time.
func ask(act: String) -> void:
	forget()
	_act = act
	if not OS.get_cmdline_user_args().has("--one-by-one"):
		_next = _list(ACT_LIST % act)


## Looks after it. True once all of it has come. To be asked again and again.
func there() -> bool:
	for i in range(_coming.size() - 1, -1, -1):
		var p := _coming[i]
		if ResourceLoader.load_threaded_get_status(p) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_held.append(ResourceLoader.load_threaded_get(p))
			_coming.remove_at(i)
	while _coming.size() < WIDE and not _next.is_empty():
		var p: String = _next.pop_front()
		if ResourceLoader.load_threaded_request(p) == OK:
			_coming.append(p)
	return _coming.is_empty() and _next.is_empty()


## That act is standing, or nobody wants it any more.
func forget() -> void:
	for p in _coming:
		ResourceLoader.load_threaded_get(p)
	_coming.clear()
	_next.clear()
	_held.clear()
	_act = ""
