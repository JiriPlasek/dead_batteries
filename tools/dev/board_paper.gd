extends Node
## Every screen of the scoreboard with 2, 4 and 8 people in three window sizes, without a graphics card: writes down what
## is drawn, and paper.py paints it over old screenshots. For layouts. The real pictures come from board_shots.gd.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh tools/dev/board_paper.gd [--only=tab,corner] [--people=2,4,8] [--sizes=1920x1080] [--late] [--gone] [--bots=1]
##   .cache/venv/Scripts/python.exe tools/dev/paper.py shots/dev .cache/paper/*.json

const NAMES: Array[String] = ["Uninsured Keith", "The Right Honourable", "Nige", "Part-time Maureen", "xX_Destroyer1994_Xx", "Bo", "Suspicious Clive", "Wing Commander Wendy"]
var _paper: RefCounted
var _out := ""
var _back := ""
var _all: Dictionary[int, Net.Player] = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(7)
	_paper = (load(App.opt("dev-script").get_base_dir().path_join("paper.gd")) as GDScript).new()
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
		_company(int(n))
		for z: String in App.opt("sizes", "1920x1080").split(","):
			var size := Vector2(z.get_slice("x", 0).to_float(), z.get_slice("x", 1).to_float())
			for what: String in ["corner", "tale", "wave", "shop", "card", "minutes", "tab", "alone"]:
				if (not only.is_empty() and not what in only) or (what == "alone" and n != "2"):
					continue
				_paper.begin(size)
				ui.size = size
				hud.size = size
				var back := _scene(what, ui, hud, head, size)
				_paper.save("%sboard_%s_%s_%s.json" % [_out, what, n, z], _back + back)
	for c: Node in [ui, hud, head]:
		c.free()
	_paper.done()
	get_tree().quit()


## So many people with numbers as after an act, counted by the real thing.
func _company(n: int) -> void:
	var b := Game.run.board
	var bots := int(App.opt("bots", "0"))
	if _all.is_empty():
		_all = Net.players.duplicate()
	Net.players.clear()
	for i in n:
		Net.players[i] = _all[i]
	b.away.clear()
	for i in n:
		var p := Net.players[i]
		p.bot = i >= n - bots
		p.name = "Off-brand Gary" if p.bot else NAMES[i]
		p.human = Content.human_ids()[i % 8]
		if not b.lines.has(i):
			b._sit(i)
		b.lines[i].bot = p.bot
		b.lines[i].name = p.name
		b.lines[i].human = p.human
		b.lines[i].since = 3 if App.has("late") and i == n - 1 else 0
	for s: int in b.lines.keys():
		if s >= n:
			b.lines.erase(s)
	seed(n)
	var N := ScoreBoard.N
	for i in n:
		var l := b.lines[i]
		var k := lerpf(1.0, 0.42, i / maxf(n - 1, 1)) if not l.bot else 1.1
		var all := {N.DMG: 61000 * k * randf_range(0.8, 1.2), N.KILLS: 460 * k * randf_range(0.8, 1.2), N.SIZES: 700 * k, N.BOSS: 24000 * k * randf_range(0.4, 1.4), N.HELPS: randi() % 5, N.DOWNS: randi() % 4, N.STREAK: 30 + randi() % 60,
			N.FIGHTS: int(i == 1), N.BETS: int(i == 2) * 2, N.WON: 340 * int(i == 2), N.LOST: 0, N.JUMPS: randi() % 3, N.SKULLS: randi() % 4, N.COST: 300, N.RAMS: randi() % 80, N.BURNT: randi() % 40, N.BLASTS: randi() % 90, N.STOLEN: randi() % 50,
			N.LENT: randi() % 50, N.BIG: randi() % 3, N.TAKEN: 200 + randi() % 700, N.DRIVEN: 8000 + randi() % 4000, N.PARKED: randi() % 30, N.ROOF: randi() % 9, N.LYING: randi() % 40, N.EDGE: randi() % 3, N.COINS: 500 + randi() % 400, N.RIDERS: randi() % 20}
		for c in N.COUNT:
			for a: PackedFloat64Array in [l.eve, l.act, l.wave]:
				a[c] = all.get(c, 0.0)
	if App.has("gone") and n > 2:
		var l := ScoreBoard.Line.new()
		l.name = "Regional Sandra"
		l.human = "svetlana"
		l.eve[N.DMG] = 9000
		l.eve[N.KILLS] = 71
		l.eve[N.DOWNS] = 3
		b.away.append(l)
	b._cap_t = -99.0
	b.crown = -1
	b._send()
	b._judge(false)
	Game.run.phase = Run.P.SHOP
	b._best_of_wave()


func _scene(what: String, ui: Control, hud: Control, head: Control, size: Vector2) -> String:
	var run := Game.run
	var b := run.board
	ui.visible = true
	ui._slips.clear()
	ui._on_counted()
	ui._tale_t = 99.0
	ui._card_t = 9.0
	ui._best_t = 9.0
	ui._card = b.verdict
	ui._best = b.best
	ui._held = 0.0
	ui._minutes = 0.0
	hud._title_t = 99.0
	run.wave = 2
	run.starts = Net.now() - 40.0
	run.ends = Net.now() + 35.0
	run.phase = Run.P.WAVE
	match what:
		"corner":
			ui._slips[1].up = 0.9
			ui._slips[1].y = 0.6
			ui._slips[0].down = 0.8
			ui._slips[0].y = 0.4
			ui._on_paid(1, ScoreBoard.Why.HELP, 400)
			ui._slips[1].paid[0][2] = 0.6
			var last := Net.players.size() - 1
			Game.cars.all[last].alive = false
			hud._draw()
			Game.cars.all[last].alive = true
			return "drive_town_2.jpg"
		"tale":
			ui._on_crowned(1, 0)
			ui._tale_t = 1.6
			hud._draw()
			ui._draw()
			return "map_area_huts.jpg"
		"wave":
			run.phase = Run.P.SHOP
			run.starts = Net.now() - 1.4
			hud._title = "THEY'RE DEAD"
			hud._sub = "The shop is opening. Wipe your wheels."
			hud._title_col = Look.GREEN
			hud._title_t = 1.2
			ui._best_t = 1.6
			hud._draw()
			ui._draw()
			return "drive_quarry_2.jpg"
		"shop":
			run.phase = Run.P.SHOP
			head.quote = "If it's ticking, that's normal."
			head.cash = 1240.0
			head.size = Vector2(1920, 110)
			head._draw()
			return ""
		"card":
			run.phase = Run.P.SPOILS
			run.spoils.state = Spoils.S.PARTY
			ui._card_t = 4.5
			ui._dealt = 99
			hud._draw()
			ui._draw()
			return "change_00.jpg"
		"minutes":
			run.phase = Run.P.CHANGE
			ui._minutes = 1.0
			ui._dealt = 99
			ui._draw()
			return "change_12.jpg"
		"tab":
			ui._held = 1.0
			hud._draw()
			ui._draw()
			return "drive_canyon_5.jpg"
		"alone":
			var keep := Net.players.duplicate()
			for s: int in Net.players.keys():
				if s != 0:
					Net.players.erase(s)
			var gone := b.lines[1]
			b.lines.erase(1)
			b._was = {"points": 7200, "dmg": 80000, "kills": 390, "boss": 21000, "streak": 61, "wave": 7}
			b._send()
			ui._held = 1.0
			ui._draw()
			Net.players.assign(keep)
			b.lines[1] = gone
			b._send()
			return "drive_canyon_5.jpg"
	return ""
