extends Node
## What the scoreboard costs with a full table: every part of it called once more and timed, and the picture with and
## without it, taking turns every second.
##   tools/dev/run.sh -t 100 -r 2560x1440 tools/dev/board_cost.gd
var _pen := Control.new()
var _us: Dictionary[String, PackedInt32Array] = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(3)
	Net.host(false)
	for i in 7:
		Net.add_bot()
	var run := Game.run
	run.start(0)
	while Game.my_car() == null:
		await get_tree().physics_frame
	for s: int in Net.players:
		Net.players[s].bot = false
	run._go(Run.P.WAVE, 2, 120.0)
	for c: Car in Game.cars.all.values():
		c.safe = 1e9
	await get_tree().create_timer(12.0).timeout
	var b := run.board
	var ui := Game.main.board_ui
	Game.main.ui.add_child(_pen)
	_pen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pen.modulate.a = 0.004
	_pen.draw.connect(func() -> void:
		_time("the sheet behind Tab", func() -> void: ScoreSheet.paint(_pen, Transform2D(0.0, Vector2(960, 540)), false, b.verdict, 1.0)))
	var drawn := [0]
	ui._list.draw.connect(func() -> void: drawn[0] += 1)
	for i in 240:
		_time("has the list changed?", ui._list_now)
		await get_tree().process_frame
	print("in 240 pictures the list was drawn %d times" % drawn[0])
	ui._list.draw.connect(func() -> void: _time("the list in the corner", ui._draw_list))
	for i in 240:
		_pen.queue_redraw()
		ui._list.queue_redraw()
		_time("looking at the cars", func() -> void: b._watch(0.05))
		_time("adding up, sending and reading", b._send)
		await get_tree().process_frame
	_pen.queue_free()
	for k: String in _us:
		var a := _us[k].duplicate()
		a.sort()
		print("%-32s %5.3f ms, at most %5.3f" % [k, a[a.size() / 2] * 0.001, a[a.size() - 3] * 0.001])
	# The whole picture, taking turns.
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var sum: Array[Array] = [[], []]
	for turn in 24:
		var on := turn % 2 == 0
		ui.visible = on
		ui.set_process(on)
		Game.vfx.get_tree().call_group(&"bottle_cap", &"set_visible", on)
		if not on:
			ui._slips.clear()
		else:
			ui._on_counted()
		for i in 8:
			await get_tree().process_frame
		var t := Time.get_ticks_usec()
		var n := 0
		var gpu := 0.0
		while Time.get_ticks_usec() - t < 700000:
			await get_tree().process_frame
			if not on:
				ui._slips.clear()
			n += 1
			gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
		sum[int(on)].append([(Time.get_ticks_usec() - t) * 0.001 / n, gpu / n])
	for on in 2:
		var a := 0.0
		var g := 0.0
		for x: Array in sum[on]:
			a += float(x[0]) / sum[on].size()
			g += float(x[1]) / sum[on].size()
		print("%s the board: %.2f ms a picture, %.2f ms of it on the card, %d enemies" % ["with   " if on else "without", a, g, Game.horde.count()])
	get_tree().quit()


func _time(what: String, f: Callable) -> void:
	var t := Time.get_ticks_usec()
	f.call()
	t = Time.get_ticks_usec() - t
	if not _us.has(what):
		_us[what] = PackedInt32Array()
	_us[what].append(t)
