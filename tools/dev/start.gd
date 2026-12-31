extends Node
## How long does it take from the double click to the menu? The loading screen itself prints what each step took.
##   tools/dev/run.sh -t 120 -r 1920x1080 tools/dev/start.gd --full [--frames] [--list]
##   --frames: what the first slow frames spend their time on    --list: which files had to be fetched
var _t := 0
var _slow: Array[String] = []


func _mark(what: String) -> void:
	var now := Time.get_ticks_msec()
	if now - _t > 60:
		var p: Array[int] = []
		for m: Performance.Monitor in [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE, Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]:
			p.append(int(Performance.get_monitor(m)))
		_slow.append("   %5d ms before %s, at %d, pipelines so far: %s" % [now - _t, what, now, p])
	_t = now


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	print("%6d ms  engine and first scene are there" % Time.get_ticks_msec())
	_t = Time.get_ticks_msec()
	if App.has("frames"):
		get_tree().process_frame.connect(_mark.bind("process"))
		get_tree().physics_frame.connect(_mark.bind("physics"))
		RenderingServer.frame_pre_draw.connect(_mark.bind("drawing"))
		RenderingServer.frame_post_draw.connect(_mark.bind("the end of drawing"))
	while not Game.main.menu.visible:
		await get_tree().process_frame
	var t := Time.get_ticks_msec()
	for i in 30:
		await get_tree().process_frame
	print("\n".join(_slow))
	print("%6d ms  the menu is there; video memory %d MB (textures %d MB), memory %d MB" % [t, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576, OS.get_static_memory_usage() / 1048576])
	if App.has("list"):
		var all: Array[String] = []
		_walk("res://assets/", all)
		var out: Array[String] = []
		for p in all:
			if ResourceLoader.has_cached(p):
				out.append(p)
		print("%d of %d files are in use" % [out.size(), all.size()])
		var f := FileAccess.open("C:/github/personal/dead_batteries/.cache/first_load.txt", FileAccess.WRITE)
		f.store_string("\n".join(out) + "\n")
	get_tree().quit()


func _walk(dir: String, out: Array[String]) -> void:
	for f in ResourceLoader.list_directory(dir):
		if f.ends_with("/"):
			_walk(dir + f, out)
		else:
			out.append(dir + f)
