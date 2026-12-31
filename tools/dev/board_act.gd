extends Node
## Bots play an act, or two, and everybody at the table counts as a person. Prints who was how good after every wave and
## who got which title: are the points fair, and does everybody get something that fits?
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 1500 tools/dev/board_act.gd --people=4 [--bots=1] [--acts=1] [--seed=1] [--late=1] [--save=file.json]
## --late: the last one only sits down in the third wave. --save keeps the verdicts, for board_shots.gd.
## --from=4: begins with the last wave of the act, for a look at the boss and the verdict that does not take all evening;
## --rules=foe_hp:60,dmg:200 helps those who then stand there with nothing.

const NAMES: Array[String] = ["Divorced Brenda", "Off-brand Gary", "Part-time Maureen", "Uninsured Keith", "Nige", "Suspicious Clive", "Regional Sandra", "Banned Linda"]
var _verdicts: Array = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = true
	Profile.data["name"] = NAMES[0]
	var people := int(App.opt("people", "4"))
	var machines := int(App.opt("bots", "0"))
	Net.host(false)
	var late := App.has("late")
	for i in people + machines - 1 - int(late):
		Net.add_bot()
	var run := Game.run
	var b := run.board
	b.wave_over.connect(func(w: ScoreBoard.Best) -> void: print("   BEST OF WAVE %d: %s, %d points, %d kills, %d ahead of %s %s" % [w.wave + 1, w.name, w.points, w.kills, w.lead, w.second, "| BOT %s %d" % [w.bot, w.bot_points] if w.bot != "" else ""]))
	b.crowned.connect(func(now: int, before: int) -> void: print("   %.0f s: the cap goes from %s to %s" % [Net.now(), _name(before), _name(now)]))
	b.judged.connect(func(v: ScoreBoard.Verdict) -> void:
		_verdicts.append(v.pack())
		print("%s, wave %d. MVP %s, %d ahead of %s, %d%% of the boss. Better machine: %s" % ["EVENING" if v.evening else "ACT", v.wave + 1, _name(v.mvp), v.lead, v.second, v.share, v.bot])
		for m in v.list:
			print("   %-18s %6d  %-22s %s" % [m.name, m.points(), Titles.title(m.title), Titles.reason(m)]))
	run.start(0)
	while Game.my_car() == null:
		await get_tree().physics_frame
	# From here on they are people.
	for i in people - int(late):
		Net.players[i].bot = false
		Net.players[i].name = NAMES[i]
	if App.has("from"):
		while b.lines.size() < Net.players.size():
			await get_tree().physics_frame           # Or they would all have come late.
		run.wave = int(App.opt("from")) - 1
		for s: int in Net.players:
			run.earned[s] = 900
		run._dirty = true
	if App.has("from"):
		print("since when they are here: ", b.lines.values().map(func(l: ScoreBoard.Line) -> int: return l.since))
	_wheel()
	var was := -1
	var acts := int(App.opt("acts", "1"))
	var began := Net.now()
	while run.phase != Run.P.OVER and Net.now() - began < 1600.0 * acts:
		_wheel()
		if run.phase != was:
			was = run.phase
			if was == Run.P.WAVE and run.wave == 2 and late and Net.players.size() < people + machines:
				var s := Net.add_bot()
				Net.players[s].bot = false
				Net.players[s].name = NAMES[s]
			if was == Run.P.SHOP or was == Run.P.OVER:
				_board()
			if was == Run.P.SHOP:
				await get_tree().create_timer(4.0).timeout
				for s: int in run.shops:
					if Net.players.has(s) and not Net.players[s].bot:
						run.shops[s].shop_like_a_bot()
				await get_tree().create_timer(1.0).timeout
				run._hurry.rpc(Net.now() + 0.5)
		if run.phase == Run.P.SPOILS:
			await get_tree().create_timer(1.0).timeout
			_board()
			acts -= 1
			if acts <= 0:
				break
			run.act_done()
			was = -1
			await get_tree().physics_frame
			continue
		await get_tree().physics_frame
	if App.has("save"):
		var f := FileAccess.open(App.opt("save"), FileAccess.WRITE)
		f.store_string(var_to_str(_verdicts))
	print("done after %.0f s of game" % (Net.now() - began))
	get_tree().quit()


func _name(s: int) -> String:
	return Net.players[s].name if Net.players.has(s) else "nobody"


func _board() -> void:
	print("wave %d phase %d   points     dmg  kills    boss helps downs streak jumps | rams burnt blasts stolen lent big taken  km  parked roof lying edge coins riders" % [Game.run.wave + 1, Game.run.phase])
	for r in Game.run.board.rows:
		var l: ScoreBoard.Line = Game.run.board.lines.get(r.slot)
		if l == null:
			continue
		var e := l.act if Game.run.phase != Run.P.SPOILS else l.eve
		print("   %-18s %6d %7d %6d %7d %5d %5d %6d %5d | %4d %5d %6d %6d %4d %3d %5d %4.1f %5d %4d %5d %4d %5d %5d" % [r.name, r.v[0], r.v[1], r.v[2], r.v[3], r.v[4], r.v[5], r.v[6], r.v[9],
			e[ScoreBoard.N.RAMS], e[ScoreBoard.N.BURNT], e[ScoreBoard.N.BLASTS], e[ScoreBoard.N.STOLEN], e[ScoreBoard.N.LENT], e[ScoreBoard.N.BIG], e[ScoreBoard.N.TAKEN], e[ScoreBoard.N.DRIVEN] / 1000.0,
			e[ScoreBoard.N.PARKED], e[ScoreBoard.N.ROOF], e[ScoreBoard.N.LYING], e[ScoreBoard.N.EDGE], e[ScoreBoard.N.COINS], e[ScoreBoard.N.RIDERS]])


func _wheel() -> void:
	for s: int in Game.cars.all:
		var c := Game.cars.all[s]
		if Net.players.has(s) and not Net.players[s].bot and c.mine and not c.has_meta(&"botched"):
			c.set_meta(&"botched", true)
			var has := false
			for x in c.get_children():
				has = has or x is BotDriver
			if not has:
				var b := BotDriver.new()
				b.car = c
				c.add_child(b)
	Game.driver.car = null
