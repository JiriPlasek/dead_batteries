extends Node
## The end of an evening as it really looks: close to the cup, then everybody, with the paper beside them.
##   tools/dev/run.sh -t 170 -r 1920x1080 tools/dev/finale.gd [--people=1,2,4,8] [--sizes=1280x720,1920x1080,2560x1080] [--lost] [--bots=1] [--late] [--gone] [--act=1] [--at=0.8,4.2] [--mvp=3] [--level=easy|norm|worse]
const OUT := "../shots/dev/finale_%s_%s_%s%s.jpg"
var _who: RefCounted


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(7)
	_who = (load(App.opt("dev-script").get_base_dir().path_join("board_people.gd")) as GDScript).new()
	var out := ProjectSettings.globalize_path("res://").path_join(OUT).simplify_path()
	Net.host(false)
	for i in 7:
		Net.add_bot()
	var run := Game.run
	var main := Game.main
	run.start(int(App.opt("act", "0")))
	while Game.my_car() == null:
		await get_tree().physics_frame
	await get_tree().create_timer(1.0).timeout
	run.board.set_physics_process(false)
	run.set_physics_process(false)
	run.set_process(false)
	Game.horde.calm = true
	Game.crew.open_shop()
	for z in App.opt("sizes", "1920x1080").split(","):
		get_window().size = Vector2i(z.get_slice("x", 0).to_int(), z.get_slice("x", 1).to_int())
		for i in 6:
			await get_tree().process_frame
		for n: String in App.opt("people", "1,2,4,8").split(","):
			_who.company(int(n))
			run.won = not App.has("lost")
			run.lasted = 1931.0
			if run.won:
				# As if this had been the first time, or the time --wins says.
				Career.of(Difficulty.at().id).clear()
				for w in int(App.opt("wins", "1")):
					Career.begun(Difficulty.at().id)
					Career.beaten(Difficulty.at().id, run.lasted, run.build_of(Net.my_slot).car, Net.humans())
				Game.room.trophies.refresh()
			run.wave = 11 if run.won else 6
			if int(n) == 1:
				run.board._was = {"points": 7200, "dmg": 80000, "kills": 390, "boss": 21000, "streak": 61, "wave": 7}
			run.cause = App.opt("by", "sheriff")
			run.pain = {"gunhand": 212.0, run.cause: 130.0, "wall": 61.0, "coyote": 48.0, "dynamite_dan": 33.0, "sprinter": 20.0}
			run.reached = 10 if run.won else 6
			run.best_before = 4
			run.phase = Run.P.OVER
			run.board._send()
			run.board._judge(true)
			if App.has("mvp") and int(n) > 1:
				run.board.verdict.mvp = int(App.opt("mvp")) % int(n)
			Game.crew.from_players(true)
			main.cut(func() -> void:
				Game.room.enter()
				main.finale.begin())
			main.menu.open(Menu.V.OVER)
			Sfx.said.emit("Nineteen ninety-four, that was. There were three of us. One had a flat.", 60.0, "")
			var t := 0.0
			for at in App.opt("at", "0.8,4.4").split(","):
				await get_tree().create_timer(maxf(0.01, float(at) - t)).timeout
				t = float(at)
				await App.shot(out % [n, z, at.replace(".", "_"), App.opt("tag")])
			print("%s people, %s: camera %.1f m away, %d draws, %.1f ms on the card" % [n, z, main.finale._far, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
				RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
			main.finale.end()
			main.menu.close()
			run.phase = Run.P.WAVE
			await get_tree().process_frame
	get_tree().quit()
