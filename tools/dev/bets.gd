extends Node
## Does putting money on somebody work? One person looks on, the machines fight. Real key presses, real purses.
##   tools/dev/run.sh -t 120 tools/dev/bets.gd [--people=3] [--pad=1] [--act=0]
const OUT := "C:/github/personal/dead_batteries/shots/dev/bets_%02d.jpg"
var _k := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "3")))
	Net.host(false)
	for i in int(App.opt("people", "3")) - 1:
		Net.add_bot()
	var run := Game.run
	run.start(0)
	run.stage = 0
	await _secs(1.5)
	run._go(Run.P.RISE, Run.WAVES - 1, 0.05)
	while run.phase != Run.P.BOSS:
		await get_tree().process_frame
	await _secs(0.5)
	run.boss_died()
	while run.phase != Run.P.SPOILS or run.spoils.state != Spoils.S.VOTE:
		await get_tree().process_frame
	for s: int in Net.players:
		run.tip(s, int(App.opt("money", "300")))
	print("money before: ", _purses())
	run.spoils._bots.clear()
	var mine := App.has("mine")            # I am in it myself.
	for s: int in Net.players:
		run.spoils._vote(s, run.spoils.dale if Net.players.size() == 1 else (1 if s == Net.my_slot and not mine else 0), true)
	var f := Game.fight
	while f.phase != Fight.F.COUNT:
		await get_tree().process_frame
	print("fighting %s, looking on %s, my purse %d, betting %s, listening %s" % [f.all.keys(), f.lookers.keys(), run.money_of(Net.my_slot), f.betting(), f.listening()])
	await _secs(1.2)
	await _shot()
	if mine:
		await _tap(KEY_Q)
		await _secs(0.3)
		f.me().bot = FightBot.new(f.me(), 0.9, 0.9)
	else:
		_press(true)
	await _secs(0.4)
	await _shot()
	print("bets after the first key: ", f.bets)
	while f.phase == Fight.F.COUNT:
		await get_tree().process_frame
	await _secs(2.0)
	if not mine:
		_press(false)
	await _secs(0.4)
	print("bets after the other key: ", f.bets)
	await _shot()
	await _secs(7.0)
	print("closed: betting %s, bets %s" % [f.betting(), f.bets])
	await _shot()
	while f.phase == Fight.F.GO:
		await get_tree().process_frame
	await _secs(1.0)
	await _shot()
	print("money after: ", _purses())
	get_tree().quit()


func _tap(key: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = key
		e.keycode = key
		e.pressed = down
		Input.parse_input_event(e)
		await _secs(0.12)


func _press(left: bool) -> void:
	if App.has("pad"):
		var m := InputEventJoypadMotion.new()
		m.axis = JOY_AXIS_LEFT_X
		m.axis_value = -1.0 if left else 1.0
		Input.parse_input_event(m)
		await _secs(0.15)
		m = m.duplicate()
		m.axis_value = 0.0
		Input.parse_input_event(m)
		return
	_tap(KEY_A if left else KEY_D)


func _purses() -> String:
	var out := ""
	for s: int in Net.players:
		out += "%s $%d  " % [Net.players[s].name, Game.run.money_of(s)]
	return out


func _shot() -> void:
	await App.shot(OUT % _k)
	_k += 1


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
