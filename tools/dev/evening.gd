extends Node
## The end of an evening the way it really comes, and every way out of it: afterwards the lamps, the people, the cup and
## the names have to be as they were. And who comes and goes while somebody holds the cup up.
##   tools/dev/run.sh -t 420 -r 1280x720 tools/dev/evening.gd --full [--only=again,lobby,on,solo,leave,alone,people,quick,slow]
##   --stalls   no pictures, but a word about every one that took too long
## GUARDS room/ run/board.gd ui/board_ui.gd ui/menu.gd ui/over_page.gd main.gd :: -t 420 window --full
var run: Run
var main: Main
var bad := 0
var _shots := 0
var _levels: Dictionary = {}
var _doing := "loading"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(11)
	run = Game.run
	main = Game.main
	if App.has("stalls"):
		var st := (load(App.opt("dev-script").get_base_dir().path_join("stalls.gd")) as GDScript).new() as Node
		st.set(&"over", 60.0)
		st.set(&"note", func() -> String: return _doing)
		add_child(st)
	await _until(func() -> bool: return main.menu.view == Menu.V.MAIN, 120.0, "the title appears")
	await _secs(1.0)
	_levels = Game.room.levels.duplicate()
	print("   lamps: ", _levels)
	var all := App.opt("only", "again,lobby,on,solo,quick,slow,people,leave,alone").split(",")
	if all.has("alone"):
		Net.host(false)
		main.menu.open(Menu.V.LOBBY)
		await _secs(0.5)
		await _beaten("alone", 1)
		_is("Dale has his cup", main.finale._dale_has, true)
		_is("nobody has a name over the head", main.finale._tags.size(), 0)
		await _press("LEAVE THE TABLE")
		await _normal("alone_left", "the menu")
	if all.has("solo"):
		Net.host(false)
		main.menu.open(Menu.V.LOBBY)
		await _secs(0.5)
		await _won("solo", 1)
		_is("the trophy of this setting", main.finale.prize, Difficulty.at().id)
		_is("Dale does not have it", main.finale._dale_has, false)
		_is("I have it", main.finale._holder == Game.crew.person(0), true)
		_is("Dale's cup is not in the picture", (main.finale.cup.get_child(0) as Node3D).visible, false)
		await _press("LEAVE THE TABLE")
		await _normal("solo_left", "the menu")
	_table()
	await _secs(2.5)
	await _look("lobby_0")
	if all.has("again"):
		await _beaten("again", 4)
		await _press("AGAIN, SAME CARS")
		_is("phase", run.phase, Run.P.PLACE)
		await _normal("again_placing", "placing", false)
		await _until(func() -> bool: return Game.my_car() != null and not Game.room.shown, 30.0, "down on the table again")
		await _secs(1.0)
		await _look("again_table")
		_is("the room is gone", Game.room.shown, false)
	if all.has("lobby"):
		await _beaten("lobby", 4)
		await _press("BACK TO THE LOBBY")
		_is("phase", run.phase, Run.P.IDLE)
		await _normal("lobby", "the lobby")
	if all.has("on"):
		await _won("on", 4)
		_is("the trophy of this setting", main.finale.prize, Difficulty.at().id)
		_is("whoever was the best has it", main.finale._holder == Game.crew.person(run.board.verdict.mvp) and not main.finale._dale_has, true)
		await _press("KEEP GOING")
		_is("phase", run.phase, Run.P.CHANGE)
		await _normal("on_change", "the table changes", false)
		await _until(func() -> bool: return run.phase in [Run.P.INTRO, Run.P.WAVE] and Game.my_car() != null, 90.0, "and on we go")
		await _secs(1.0)
		await _look("on_table")
	if all.has("quick"):
		await _beaten("quick", 4)
		_is("whoever was the best has the cup", main.finale._holder == Game.crew.person(run.board.verdict.mvp) and not main.finale._dale_has, true)
		_is("everybody is in the picture, and Dale", main.finale._poses.size(), Net.players.size() + 1)
		await _press("BACK TO THE LOBBY")
	if all.has("slow"):
		await _beaten("slow", 4)
		_is("whoever was the best has the cup", main.finale._holder == Game.crew.person(run.board.verdict.mvp) and not main.finale._dale_has, true)
		_is("and it says so", (main.menu._behind as OverPage)._who, "MVP: " + run.board.verdict.of(run.board.verdict.mvp).name)
		await _press("BACK TO THE LOBBY")
	if all.has("people"):
		await _beaten("people", 4)
		await _people()
	if all.has("leave"):
		if run.phase != Run.P.OVER:
			await _beaten("leave", 4)
		await _press("LEAVE THE TABLE")
		_is("phase", run.phase, Run.P.IDLE)
		await _normal("left", "the menu")
	print("EVENING %d bad" % bad)
	get_tree().quit()


## Me and three more.
func _table() -> void:
	Net.host(false)
	for i in 3:
		Net.add_bot()
	main.menu.open(Menu.V.LOBBY)


## Those who are not at this computer become people: only people can win anything.
func _real(n: int) -> void:
	for s: int in Net.players:
		Net.players[s].bot = s >= n
		if run.board.lines.has(s):
			run.board.lines[s].bot = s >= n


func _to_the_table() -> void:
	if run.phase not in [Run.P.INTRO, Run.P.WAVE]:
		for s: int in Net.players:
			Net.players[s].bot = s != 0
		run.start(0)
		await _until(func() -> bool: return Game.my_car() != null and run.phase in [Run.P.INTRO, Run.P.WAVE], 60.0, "on the table")
	await _until(func() -> bool: return run.phase == Run.P.WAVE, 60.0, "the first wave")
	await _secs(1.5)


func _points(n: int) -> void:
	_real(n)
	for s: int in run.board.lines:
		run.board.lines[s].eve[ScoreBoard.N.DMG] += 9000.0 + 4000.0 * ((s + 2) % 4)
		run.board.lines[s].eve[ScoreBoard.N.KILLS] += 60.0 + 9.0 * s


func _beaten(what: String, n: int) -> void:
	print("-- %s: a wave, and then everybody is dead" % what)
	await _to_the_table()
	_points(n)
	for t in 600:
		run.spares = 0
		for s: int in Game.cars.all:
			var c: Car = Game.cars.all[s]
			if c.alive:
				c.safe = 0.0
				Game.cars.hurt(s, 99999.0, c.global_position + Vector3.UP, "test")
		if run.phase == Run.P.OVER:
			break
		await _secs(0.1)
	if what == "quick":
		await _out_and_back()
	elif what == "slow":
		await _slow_line()
	await _over(what, n)


## Who was the best only gets here when the picture has been taken already.
func _slow_line() -> void:
	print("-- the line is so slow that nobody here knows yet who was the best")
	var v := run.board.verdict
	run.board.verdict = null
	await _until(func() -> bool: return main.menu.view == Menu.V.OVER, 20.0, "the picture and the paper")
	_is("Dale has his cup for now", main.finale._dale_has, true)
	await _secs(1.0)
	run.board.verdict = v
	await _secs(1.5)


## The best one is cut off just when everything is lost, and is back before the picture is taken. Seen from a computer that
## has only come in between: it has never had them in the room.
func _out_and_back() -> void:
	var best := run.board.verdict.mvp
	print("-- the line of the best one, %d, is cut, and they are back at once" % best)
	var p := Net.players[best]
	Net.remove_player(best)
	Game.crew.send_home(best)
	await _secs(1.0)
	Net.players[best] = p
	_is("the picture has not been taken yet", main.finale.on, false)


func _won(what: String, n: int) -> void:
	print("-- %s: the last boss is dead" % what)
	await _to_the_table()
	run.stage = 1
	run.act = 0
	run._go(Run.P.RISE, run.stage * Run.WAVES + 3, 0.05)
	await _until(func() -> bool: return run.phase == Run.P.BOSS, 20.0, "somebody large gets up")
	await _secs(1.0)
	for s: int in Game.cars.all:
		Game.cars.all[s].safe = 1e9
	run.act = Content.ACTS_BUILT - 1
	_points(n)
	Game.boss.hp = 0.0
	Game.boss._check()
	await _until(func() -> bool: return run.phase in [Run.P.SPOILS, Run.P.OVER], 60.0, "what he had on him")
	if run.phase == Run.P.SPOILS:
		for t in 4:
			await _secs(1.1)
			await _look(what + "_card_%d" % t)
		await _until(func() -> bool: return run.spoils.state == Spoils.S.VOTE, 60.0, "the vote")
		await _secs(0.6)
		await _look(what + "_vote")
		for k: int in Net.players:
			run.spoils._vote(k, 0, true)
		run.spoils._bots.clear()
		if n > 1:
			await _until(func() -> bool: return Game.fight.phase == Fight.F.GO, 60.0, "fists")
			await _secs(2.0)
			await _look(what + "_fight")
		await _until(func() -> bool:
			if run.spoils.state == Spoils.S.FIGHT:
				for x: Fighter in Game.fight.all.values():
					if x.bot == null:
						x.bot = FightBot.new(x, 0.6, 0.5)
			return run.phase != Run.P.SPOILS, 240.0, "a fight over it")
	await _over(what, n)


## From the moment it is over until everything stands there.
func _over(what: String, n: int) -> void:
	var t := Time.get_ticks_msec()
	await _until(func() -> bool: return run.phase == Run.P.OVER, 30.0, "it is over")
	_doing = "it is over"
	await _until(func() -> bool: return main.finale.on, 20.0, "the cup")
	print("       the cup is there after %.1f s" % ((Time.get_ticks_msec() - t) * 0.001))
	await _until(func() -> bool: return main.menu.view == Menu.V.OVER, 5.0, "the buttons")
	print("       the buttons are there after %.1f s" % ((Time.get_ticks_msec() - t) * 0.001))
	await _secs(0.8)
	await _look(what + "_1cup")
	await _secs(3.6)
	await _look(what + "_2all")
	var v := run.board.verdict
	_is("there is a verdict", v != null, true)
	if v:
		print("       MVP %d, %d in the list, holder %s, Dale has it: %s" % [v.mvp, v.list.size(), main.finale._holder.id if main.finale._holder else "?", main.finale._dale_has])
		_is("best", v.mvp >= 0, n > 1)
	_is("the cup is in somebody's hand", main.finale._holder != null and main.finale.cup.global_position.distance_to(main.finale._holder.spot("RightHand")) < 0.2, true)
	_is("something is chosen already", get_viewport().gui_get_focus_owner() is Button, true)


## Nobody has to stay for the end.
func _people() -> void:
	var f := main.finale
	var best := run.board.verdict.mvp
	print("-- somebody leaves (not the best one, who is %d)" % best)
	var other := -1
	for s: int in Net.players:
		if s != best and s != 0:
			other = s
	Net.remove_player(other)
	await _secs(1.2)
	await _look("people_1gone")
	_is("still up", f.on and f._holder == Game.crew.person(best), true)
	_is("one less", f._poses.size(), Net.players.size() + 1)
	print("-- somebody comes")
	var s_ := Net.add_bot()
	Net.players[s_].bot = false
	await _secs(1.2)
	await _look("people_2came")
	_is("one more", f._poses.size(), Net.players.size() + 1)
	_is("still the same", f._holder == Game.crew.person(best), true)
	if best != 0:
		print("-- the best one leaves")
		var p := Net.players[best]
		Net.remove_player(best)
		await _secs(1.2)
		await _look("people_3best_gone")
		_is("Dale has his cup back", f._dale_has and f._holder == Game.crew.dale, true)
		print("-- and comes back")
		Net.players[best] = p
		Net.player_joined.emit(best)
		await _secs(1.2)
		await _look("people_4best_back")
		_is("has the cup again", not f._dale_has and f._holder == Game.crew.person(best), true)
		_is("Dale does not", Game.crew.dale.after.is_valid() or Game.crew.dale.fingers != "", false)
	await _secs(3.0)
	await _look("people_5")


## Everything as before.
func _normal(what: String, where: String, still := true) -> void:
	await get_tree().process_frame
	await _look(what + "_0")
	await _secs(0.5)
	await _look(what + "_1")
	await _secs(2.0)
	await _look(what + "_2")
	print("   afterwards: %s" % where)
	var crew := Game.crew
	_is("the cup is gone", main.finale.on or main.finale.visible, false)
	_is("no names are left", main.finale._tags.size(), 0)
	_is("the paper is gone", main.menu._behind == null, true)
	_is("the people are their own", crew.lent, false)
	_is("lamps", Game.room.levels, _levels)
	if still:
		_is("the lamp on the winner is off", Game.room._key_level, 0.0)
	for s: int in crew.seats:
		var q := crew.seats[s]
		var p := q.person
		var faces := 0.0
		for k: String in p._want:
			if k != "blink":
				faces += p._want[k]
		if still:
			_is("%d stands at the table" % s, p.position.distance_to(Crew.way(q.s).origin) < 0.6 and p.fingers == "", true)
		_is("%d has put the bottle away" % s, p.held.has("bottle"), false)
		_is("%d can reach over the table" % s, p.after.is_valid() and p.visible, true)
		if faces > 0.01:
			print("       %d still makes a face: %s" % [s, p._want])
	if crew.dale and Game.room.shown:
		_is("Dale is behind his counter", crew.dale.position.distance_to(Crew.DALE_AT) < 0.01 and crew.dale.fingers == "" and not crew.dale.after.is_valid(), true)


## Like a person: the button with these words.
func _press(words: String) -> void:
	for b in main.menu.find_children("*", "Button", true, false):
		if (b as Button).is_visible_in_tree() and (b as Button).text == words:
			print("-- ", words)
			(b as Button).pressed.emit()
			return
	bad += 1
	print("   BAD there is no button %s" % words)


func _look(what: String) -> void:
	_doing = what
	_shots += 1
	if App.has("stalls"):
		return
	await App.shot(ProjectSettings.globalize_path("res://").path_join("../shots/dev/evening_%02d_%s.jpg" % [_shots, what]).simplify_path())


func _is(what: String, got: Variant, want: Variant) -> void:
	var ok := str(got) == str(want)
	if not ok:
		bad += 1
	print("   %s %s: %s%s" % ["ok " if ok else "BAD", what, got, "" if ok else ", should be %s" % want])


func _until(there: Callable, secs: float, what: String) -> void:
	var t := Time.get_ticks_msec()
	while not there.call():
		if run.phase == Run.P.PLACE:
			for s: int in Game.placing.puts:
				Game.placing.puts[s].clicked = true
		if Time.get_ticks_msec() - t > secs * 1000.0:
			bad += 1
			print("   BAD %s: not after %.0f s, phase %d" % [what, secs, run.phase])
			return
		await get_tree().process_frame
	print("   %s after %.1f s" % [what, (Time.get_ticks_msec() - t) * 0.001])


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
