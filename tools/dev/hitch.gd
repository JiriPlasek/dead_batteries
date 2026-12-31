extends Node
## Where does the picture stand still for a moment? Lets bots play an act the way a player sees it, from a cold start, and
## writes down every frame that took much longer than those around it: what the graphics card had to learn in it, how much
## was fetched, and who or what was there for the first time.
##   DEV_DATA=$PWD/.cache/cold tools/dev/run.sh -t 1500 -r 1920x1080 tools/dev/hitch.gd --full --people=4 --seed=1 [--act=0] [--acts=1] [--over=26]
## Start it with an empty DEV_DATA for what a new player gets, and a second time for what everybody gets from then on.

const WHAT: Array[String] = ["canvas", "mesh", "surface", "draw", "special"]
const MON: Array[int] = [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE,
	Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]

var _t := 0
var _was: Array[int] = [0, 0, 0, 0, 0]
var _res := 0
var _tex := 0
var _mid := 12.0
var _over := 26.0
var _seen: Dictionary[String, bool] = {}
var _new: Array[String] = []
var _all: Array[float] = []
var _bad := 0
var _lost := 0.0
var _on := false
var _cpu := 0
var _marks: Array[String] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -1000
	_over = float(App.opt("over", "26"))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 90
	while not Game.main.menu.visible:
		await get_tree().process_frame
	print("menu after %d ms, pipelines %s" % [Time.get_ticks_msec(), _count()])
	Game.main.menu.visible = false
	Net.by_steps = false
	var s := GDScript.new()
	s.source_code = FileAccess.get_file_as_string(App.opt("dev-script").get_base_dir() + "/act.gd")
	s.reload()
	var a: Node = s.new()
	add_child(a)
	_on = true
	_t = Time.get_ticks_usec()
	RenderingServer.frame_pre_draw.connect(func() -> void: _cpu = Time.get_ticks_usec())
	while Game.my_car() == null:
		await get_tree().process_frame
	Game.arena.cam.follow(Game.my_car())


func _count() -> Array[int]:
	var out: Array[int] = []
	for m in MON:
		out.append(int(Performance.get_monitor(m as Performance.Monitor)))
	return out


func _first(what: String) -> void:
	if not _seen.has(what):
		_seen[what] = true
		_new.append(what)


func _process(_dt: float) -> void:
	if not _on:
		return
	var now := Time.get_ticks_usec()
	var ms := (now - _t) / 1000.0
	var cpu := (_cpu - _t) / 1000.0
	_t = now
	var c := _count()
	var learnt: Array[String] = []
	for i in 5:
		if c[i] != _was[i]:
			learnt.append("%s %d" % [WHAT[i], c[i] - _was[i]])
	var blocks := c[0] - _was[0] + c[3] - _was[3]
	_was = c
	var res := int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT))
	var tex := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576
	_all.append(ms)
	if ms > maxf(_over, _mid * 2.2) or blocks > 0:
		if ms > maxf(_over, _mid * 2.2):
			_bad += 1
			_lost += ms - _mid
		print("%6.1f s  %-6s %5.1f ms (usually %4.1f; before drawing %5.1f)  %s  resources %+d  textures %+d MB  %s" % [Net.now() - Game.run.began, Run.P.find_key(Game.run.phase), ms, _mid, cpu,
			", ".join(learnt) if not learnt.is_empty() else "-", res - _res, tex - _tex, ("new: " + ", ".join(_new)) if not _new.is_empty() else ""])
	_mid = lerpf(_mid, minf(ms, 60.0), 0.03)
	_res = res
	_tex = tex
	_new.clear()
	_first("phase " + str(Run.P.find_key(Game.run.phase)) + str(Game.run.wave))
	for f in Game.horde.list:
		_first(f.def.id)
		if f.state == Foe.S.WINDUP or f.state == Foe.S.LUNGE or f.state == Foe.S.HELD:
			_first(f.def.id + " " + str(Foe.S.find_key(f.state)))
	for s: int in Game.cars.builds:
		for g in Game.cars.builds[s].guns:
			_first("gun " + g.id)
		for it: String in Game.cars.builds[s].items:
			_first("item " + it)
	for w in Game.horde.view.wrecks:
		_first("wreck " + w.node.id)
	if Game.horde.view.bits.size() > 0:
		_first("bits")
	for s: int in Game.cars.all:
		if not Game.cars.all[s].alive:
			_first("a car down")
	if Game.boss and Game.boss.awake:
		_first("boss " + Game.boss.move.kind)
	if Game.run.rush.on():
		_first("rush")


func _exit_tree() -> void:
	_all.sort()
	var n := _all.size()
	if n == 0:
		return
	print("HITCH %d frames, middle %.1f ms, 99 %% under %.1f, 99.9 %% under %.1f, worst %.0f; %d stood still, %.1f s lost altogether; pipelines %s" % [n, _all[n / 2], _all[int(n * 0.99)],
		_all[int(n * 0.999)], _all[n - 1], _bad, _lost / 1000.0, _count()])
