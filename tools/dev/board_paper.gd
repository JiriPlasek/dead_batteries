extends Node
## Every screen of the scoreboard with 2, 4 and 8 people in three window sizes, without a graphics card: writes down what
## is drawn, and paper.py paints it over old screenshots. For layouts. The real pictures come from board_shots.gd.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh tools/dev/board_paper.gd [--only=tab,corner] [--people=2,4,8] [--sizes=1920x1080] [--late] [--gone] [--bots=1]
##   .cache/venv/Scripts/python.exe tools/dev/paper.py shots/dev .cache/paper/*.json

var _paper: RefCounted
var _out := ""
var _back := ""
var _who: RefCounted


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(7)
	_paper = (load(App.opt("dev-script").get_base_dir().path_join("paper.gd")) as GDScript).new()
	_who = (load(App.opt("dev-script").get_base_dir().path_join("board_people.gd")) as GDScript).new()
	_out = ProjectSettings.globalize_path("res://").path_join("../.cache/paper/").simplify_path() + "/"
	_back = ProjectSettings.globalize_path("res://").path_join("../../../../shots/dev/").simplify_path() + "/"
	DirAccess.make_dir_recursive_absolute(_out)
	var look: Array[String] = ["res://ui/look.gd"]
	var both: Array[String] = ["res://ui/look.gd", "res://ui/score_sheet.gd"]
	_paper.copy("res://ui/score_sheet.gd", look)
	var ui: Control = _paper.copy("res://ui/board_ui.gd", both).new()
	Engine.set_meta(&"paper_board", ui)
	var hud: Control = _paper.copy("res://ui/hud.gd", look, {"	Game.hud = self\n": "", "Game.main.board_ui": "Engine.get_meta(&\"paper_board\")", "main.board_ui": "Engine.get_meta(&\"paper_board\")"} as Dictionary[String, String]).new()
	var head: Control = _paper.copy("res://ui/shop_ui.gd", look, {"	_show.ui = self\n": "", "Game.main.board_ui": "Engine.get_meta(&\"paper_board\")"} as Dictionary[String, String]).Header.new()
	Net.host(false)
	for i in 7:
		Net.add_bot()
	Game.run.start(0)
	while Game.my_car() == null:
		await get_tree().physics_frame
	for i in 30:
		await get_tree().physics_frame
	var only := App.opt("only").split(",", false)
	for n: String in App.opt("people", "2,4,8").split(","):
		_who.company(int(n))
		for z: String in App.opt("sizes", "1920x1080").split(","):
			var size := Vector2(z.get_slice("x", 0).to_float(), z.get_slice("x", 1).to_float())
			for what: String in _who.ALL:
				if (not only.is_empty() and not what in only) or (what == "alone" and n != "2"):
					continue
				_paper.begin(size)
				ui.size = size
				hud.size = size
				var back: String = await _who.scene(what, ui, hud, func() -> void:
					if what == "shop":
						head.quote = "If it's ticking, that's normal."
						head.cash = 1240.0
						head.size = Vector2(1920, 110)
						head._draw()
						return
					if not what in ["minutes", "alone"]:
						ui._list_on = -9
						hud._draw()
						if ui._list_on >= 0:
							ui._draw_list()
					if what != "corner":
						ui._draw())
				_paper.save("%sboard_%s_%s_%s.json" % [_out, what, n, z], _back + back)
	for c: Node in [ui._list, ui, hud, head]:
		c.free()
	_paper.done()
	get_tree().quit()
