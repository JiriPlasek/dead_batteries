extends Node
## The table changes from one act into the next: pictures along the way, and how long the longest picture took in each part.
##   tools/dev/run.sh -t 200 tools/dev/change.gd --by-hand [--people=4] [--act=0] [--shots=1] [--every=0.7] [--wait=6]
##   --wait: seconds of the loot phase before it begins (that is when the next map is being built)
##   --frames=40: what pictures that took longer than so many milliseconds spent their time on
##   --full: with the real start before it, as in the game. Without it many things are fetched on the way.
const OUT := "C:/github/personal/dead_batteries/shots/dev/change_%s.jpg"
var _was := 0
var _worst := {}
var _slow := {}
var _n := {}
var _what := "loading"
var _in := {}


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	if _was > 0:
		var ms := (now - _was) / 1000.0
		_worst[_what] = maxf(float(_worst.get(_what, 0.0)), ms)
		_n[_what] = int(_n.get(_what, 0)) + 1
		if ms > 25.0:
			_slow[_what] = int(_slow.get(_what, 0)) + 1
			(_in.get_or_add(_what, []) as Array).append(roundi(ms))
	_was = now


var _last := 0
var _limit := 0
var _pipes: Array[int] = [0, 0, 0, 0, 0]


## Which part of a picture took so long.
func _mark(what: String) -> void:
	var now := Time.get_ticks_usec()
	var p: Array[int] = []
	for m: Performance.Monitor in [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE, Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]:
		p.append(int(Performance.get_monitor(m)))
	if now - _last > _limit * 1000:
		print("   %5.1f ms before %-22s %-28s pipelines %s -> %s" % [(now - _last) / 1000.0, what, _what, _pipes, p])
	_pipes = p
	_last = now


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	if App.has("frames"):
		_limit = int(App.opt("frames", "40"))
		get_tree().process_frame.connect(_mark.bind("process"))
		get_tree().physics_frame.connect(_mark.bind("physics"))
		RenderingServer.frame_pre_draw.connect(_mark.bind("drawing"))
		RenderingServer.frame_post_draw.connect(_mark.bind("the end of drawing"))
	if App.has("full"):
		while not Game.main.menu.visible:
			await get_tree().process_frame
		for i in int(App.opt("menu", "240")):
			await get_tree().process_frame
		Game.main.menu.close()
	Net.host(false)
	for i in int(App.opt("people", "4")) - 1:
		Net.add_bot()
	var act := int(App.opt("act", "0"))
	var run := Game.run
	run.start(act)
	run.stage = act
	while run.phase != Run.P.INTRO:
		if Game.placing.puts.has(0):
			Game.placing.puts[0].clicked = true
		await get_tree().process_frame
	var b: Build = Game.cars.builds[0]
	for id: String in ["minigun", "shotgun"]:
		if Content.guns.has(id):
			run.shops[0].squeeze_in("gun", id)
	run.shops[0].squeeze_in("item", Content.item_ids(Content.Rarity.RARE)[0])
	print("on the car before: ", b.pack())
	for i in 90:
		await get_tree().process_frame
	_what = "driving, before"
	for i in 120:
		await get_tree().process_frame
	run._go(Run.P.SPOILS, 3, Run.NO_CLOCK)
	_what = "loot, building the next map"
	var t0 := Time.get_ticks_msec()
	var wait := float(App.opt("wait", "6")) * 1000.0
	var ready_at := 0
	while Time.get_ticks_msec() - t0 < wait:
		if ready_at == 0 and Game.arena.prepared(run.next_act()):
			ready_at = Time.get_ticks_msec() - t0
			_what = "loot, next map ready"
		await get_tree().process_frame
	print("next map %s" % ("ready after %.1f s" % (ready_at / 1000.0) if ready_at > 0 else "not ready when it began"))
	run.spoils.state = Spoils.S.NONE
	run.act_done()
	t0 = Time.get_ticks_msec()
	var next := 0.0
	var k := 0
	while run.phase == Run.P.CHANGE:
		_what = "change: " + ("coming up" if Game.change.state == SceneChange.S.UP else ("closed" if Game.change._done.has("closed") else "going down"))
		var t := (Time.get_ticks_msec() - t0) / 1000.0
		if App.has("shots") and t >= next:
			next = t + float(App.opt("every", "0.7"))
			await App.shot(OUT % ("%02d" % k))
			print("   %02d at %.1f s, %s" % [k, t, _what])
			k += 1
		await get_tree().process_frame
	print("the change took %.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
	_what = "hands"
	t0 = Time.get_ticks_msec()
	next = 0.0
	while run.phase == Run.P.PLACE:
		var t := (Time.get_ticks_msec() - t0) / 1000.0
		if App.has("shots") and t >= next and t < 5.0:
			next = t + 0.5
			await App.shot(OUT % ("place_%02d" % roundi(t * 10.0)))
		if t > 3.0 and Game.placing.puts.has(0):
			Game.placing.puts[0].clicked = true
		await get_tree().process_frame
	_what = "act %d" % (run.act + 1)
	print("on the car after: ", Game.cars.builds[0].pack())
	for i in 5:
		for f in 60:
			await get_tree().process_frame
		if App.has("shots"):
			await App.shot(OUT % ("act_%d" % i))
	print("phase %d, act %d, wave %d, stage %d, %d cars, %d bots, %d foes, shop visits %d" % [run.phase, run.act, run.wave, run.stage, Game.cars.all.size(), run.bots.size(), Game.horde.count(), run.shops[0].visit])
	for w: String in _worst:
		print("%-30s %5d pictures, longest %6.1f ms, over 25 ms: %d  %s" % [w, _n[w], _worst[w], int(_slow.get(w, 0)), str(_in.get(w, [])).left(150)])
	print("video memory %d MB, memory %d MB, nodes %d" % [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, OS.get_static_memory_usage() / 1048576, Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	get_tree().quit()
