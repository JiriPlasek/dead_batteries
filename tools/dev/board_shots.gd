extends Node
## Every screen of the scoreboard as it really looks, in the middle of a wave, with 2, 4 and 8 people in three window
## sizes. Then the shop, which has to be open for it.
##   tools/dev/run.sh -t 170 tools/dev/board_shots.gd [--only=tab,corner] [--people=2,4,8] [--sizes=1280x720,1920x1080,2560x1080] [--act=1] [--late] [--gone] [--bots=1]
const OUT := "../shots/dev/board_%s_%s_%s.jpg"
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
	run.start(int(App.opt("act", "0")))
	while Game.my_car() == null:
		await get_tree().physics_frame
	# Long enough for something to go on around them. Nobody may die of standing about before the picture has been taken.
	var until := Net.now() + float(App.opt("wait", "14"))
	while Net.now() < until:
		for s: int in Game.cars.all:
			var c := Game.cars.all[s]
			c.hp = maxf(c.hp, c.max_hp() * 0.3)
		await get_tree().create_timer(0.05, false).timeout
	var only := App.opt("only").split(",", false)
	var ui := Game.main.board_ui
	var hud := Game.hud
	var sizes := App.opt("sizes", "1280x720,1920x1080,2560x1080").split(",")
	get_tree().paused = true
	run.wave = 2
	ui.set_process(false)                        # The interface goes on in a pause, and would put everything away again.
	hud.set_process(false)
	for z in sizes:
		await _window(z)
		for n: String in App.opt("people", "2,4,8").split(","):
			_who.company(int(n))
			for what: String in _who.ALL:
				if what == "shop" or (not only.is_empty() and not what in only) or (what == "alone" and n != "2"):
					continue
				await _who.scene(what, ui, hud, func() -> void:
					for i in 3:
						ui.queue_redraw()
						hud.queue_redraw()
						ui._list.visible = what != "minutes"         # As the Hud does it.
						ui._list.queue_redraw()
						await get_tree().process_frame
					await App.shot(out % [what, n, z]))
	get_tree().paused = false
	ui.set_process(true)
	hud.set_process(true)
	if only.is_empty() or "shop" in only:
		_who.company(8)
		run._go(Run.P.SHOP, 2, Run.NO_CLOCK)
		while not Game.main.shop.is_open():
			await get_tree().process_frame
		await get_tree().create_timer(0.8).timeout
		for z in sizes:
			await _window(z)
			await App.shot(out % ["shop", "8", z])
			Input.action_press(&"look_back")
			await get_tree().create_timer(0.5).timeout
			await App.shot(out % ["shop_held", "8", z])
			Input.action_release(&"look_back")
			await get_tree().create_timer(0.3).timeout
	get_tree().quit()


func _window(z: String) -> void:
	get_window().size = Vector2i(z.get_slice("x", 0).to_int(), z.get_slice("x", 1).to_int())
	for i in 6:
		await get_tree().process_frame
	print("%s: window %s, canvas %s" % [z, get_window().size, Game.main.board_ui.size])
