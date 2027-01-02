extends Node
## One of several copies that play an evening together, to see whether the board says the same on all of them. See net_board.sh.
##   --role=host|client --port=.. --humans=3 --bots=1 --name=A
##   --flag=file          the host writes into it what is going on
##   --late=word          sits down when that word turns up
##   --cut=word,word      the line goes dead then, and is back after ten seconds
##   --goes=word          has had enough then
##   --carry=name         the host makes sure that this one is the best in the end
##   --short              the first wave is the last one
##   --shots=name         pictures of the end, needs a window: shots/dev/net_<name>_<n>.jpg
## Words: wave1 wave2 wave3 boss fight wave4 over, and left: somebody has left after it was over.

var role := ""
var who := ""
var done := false
var away := false
var cut: Array[String] = []
var ends := ""
var sums := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	who = App.opt("name", role)
	Profile.data["name"] = who
	Profile.data["car"] = App.opt("car", "repo")
	Profile.data["ticket"] = who.md5_text().left(16)
	Net.join_failed.connect(func(why: String) -> void:
		print(who, " JOIN FAILED ", why)
		get_tree().quit(1))
	Net.session_ended.connect(func(why: String) -> void: print(who, " SESSION ENDED ", why))
	Net.player_left.connect(func(s: int, n: String) -> void:
		print("%s: %s (%d) left at %.1f" % [who, n, s, Net.now()])
		if Game.run.phase == Run.P.OVER:
			_tell("left"))
	Game.run.phase_changed.connect(_on_phase)
	Game.fight.changed.connect(_on_fight)
	var b := Game.run.board
	b.counted.connect(_say)
	b.crowned.connect(func(now: int, before: int) -> void: print("%s CROWN %d|%d after %d, seq %d" % [who, b.seq, now, before, b.seq]))
	b.paid.connect(func(slot: int, what: int, points: int) -> void: print("%s PAID %d|%d|%d" % [who, slot, what, points]))
	b.wave_over.connect(func(w: ScoreBoard.Best) -> void: print("%s BEST %s" % [who, w.pack()]))
	b.judged.connect(func(v: ScoreBoard.Verdict) -> void:
		print("%s VERDICT %s" % [who, v.pack()])
		for m in v.list:
			print("%s    %-20s %6d  %-22s %s" % [who, m.name, m.points(), Titles.title(m.title), Titles.reason(m)]))
	var port := int(App.opt("port", "27200"))
	if role == "host":
		print("host ", error_string(Net.host(true, port)))
		for i in int(App.opt("bots", "0")):
			Net.add_bot()
		while Net.humans() < int(App.opt("humans", "2")):
			await get_tree().process_frame
		await get_tree().create_timer(0.5).timeout
		Game.run.start(0)
	else:
		if App.has("late"):
			while not _told(App.opt("late")):
				await get_tree().create_timer(0.3).timeout
		Net.join("127.0.0.1", port)
		await Net.joined
		print(who, " joined as ", Net.my_slot)
	_sit()
	var began := Time.get_ticks_msec()
	while not done and Time.get_ticks_msec() - began < 560000:
		await get_tree().process_frame
		if not away and App.has("goes") and _told(App.opt("goes")):
			await get_tree().create_timer(6.0).timeout
			print(who, " has had enough")
			break
		for word: String in App.opt("cut").split(",", false):
			if not away and not cut.has(word) and _told(word):
				cut.append(word)
				await get_tree().create_timer(5.0 if word != "over" else 9.0).timeout
				_cut_off(10.0)
		_end()
		if not Net.online and not away:
			break
	if role == "host":
		await get_tree().create_timer(3.0).timeout
	print("%s done after %d sums" % [who, sums])
	get_tree().quit()


func _told(word: String) -> bool:
	return FileAccess.file_exists(App.opt("flag")) and FileAccess.get_file_as_string(App.opt("flag")).contains(word + ";")


func _tell(word: String) -> void:
	if role == "host" and App.has("flag"):
		var f := FileAccess.open(App.opt("flag"), FileAccess.READ_WRITE if FileAccess.file_exists(App.opt("flag")) else FileAccess.WRITE)
		f.seek_end()
		f.store_string(word + ";")


## What is on my screen right now, all of it.
func _say() -> void:
	var b := Game.run.board
	if b.rows.is_empty():
		return
	sums += 1
	var line: Array[String] = []
	for r in b.rows:
		line.append("%d:%s:%d%d:%d:%d:%s" % [r.slot, r.name, int(r.bot), int(r.gone), r.since, r.place, ",".join(Array(r.v).map(func(x: int) -> String: return str(x)))])
	print("%s SUMS %d|%d|%s" % [who, b.seq, b.crown, " ".join(line)])


func _sit() -> void:
	while Game.my_car() == null:
		await get_tree().create_timer(0.5 + Net.my_slot * 0.1).timeout
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
		if done:
			return
	_drive()


func _drive() -> void:
	var me := Game.my_car()
	if me == null or me.has_node("Robot"):
		return
	var b := BotDriver.new()
	b.name = "Robot"
	b.car = me
	me.add_child(b)
	Game.driver.car = null


func _pictures() -> void:
	while not Game.main.finale.on:
		await get_tree().process_frame
	var n := 0
	for s: float in [0.8, 3.8, 5.0]:
		await get_tree().create_timer(s).timeout
		n += 1
		await App.shot(ProjectSettings.globalize_path("res://").path_join("../shots/dev/net_%s_%d.jpg" % [App.opt("shots"), n]).simplify_path())


## Who has the cup, and what the paper says.
func _end() -> void:
	var f := Game.main.finale
	var v := Game.run.board.verdict
	if not f.on or f._t < 1.0 or v == null or _told("stop"):
		return
	var has := "Dale"
	for s: int in Game.crew.seats:
		if Game.crew.seats[s].person == f._holder:
			has = Net.players[s].name if Net.players.has(s) else "somebody who has left"
	var line: Array[String] = []
	for r in v.rows():
		line.append("%d:%s%s:%d:%s" % [r.place, r.name, " gone" if r.gone else (" left" if r.left else ""), r.points(), Titles.title(r.merit.title)])
	var all := "%s has the cup, %d people in the picture | %s" % [has, f._poses.size() - 1, " | ".join(line)]
	if all != ends:
		ends = all
		print("%s END %s" % [who, all])


func _cut_off(secs: float) -> void:
	away = true
	var r := Game.run.board.row(Net.my_slot)
	print("%s LINE CUT at %s" % [who, r.v if r else PackedInt32Array()])
	Net._end("The line went dead.", true)
	await get_tree().create_timer(secs).timeout
	Net.join("127.0.0.1", int(App.opt("port", "27200")))
	await Net.joined
	while Game.run.board.row(Net.my_slot) == null:
		await get_tree().process_frame
	print("%s CAME BACK as %d with %s, %s" % [who, Net.my_slot, Game.run.board.row(Net.my_slot).v, "since %d" % Game.run.board.row(Net.my_slot).since])
	away = false
	_sit()


func _on_fight() -> void:
	var f := Game.fight
	match f.phase:
		Fight.F.COUNT, Fight.F.GO:
			if f.me() and f.me().bot == null:
				f.me().bot = FightBot.new(f.me(), 0.6, 0.5)
			if f.phase == Fight.F.COUNT:
				await get_tree().create_timer(1.0 + Net.my_slot * 0.25).timeout
				if f.betting():
					var all := f.all.keys()
					all.sort()
					f.bet(Net.my_slot if f.all.has(Net.my_slot) else int(all[0]))
			else:
				_tell("fight")


## Nobody here drives well enough for how hard the game is, and an evening that ends in its first wave says nothing about the rest: there is
## always another set of batteries until it is meant to be over.
func _lives(run: Run) -> void:
	if not App.has("short"):
		run.spares = 99


## Host: what is still there a moment after the bell goes home. Those who drive here would take minutes for it.
func _sweeps_up(run: Run) -> void:
	var n := run.wave
	while run.phase == Run.P.WAVE and run.wave == n and Net.online:
		await get_tree().create_timer(1.0).timeout
		if run.phase == Run.P.WAVE and run.wave == n and run.over_by() > 6.0:
			Game.horde.wipe()


func _on_phase(p: int) -> void:
	var run := Game.run
	print("%s phase %d wave %d stage %d at %.0f" % [who, p, run.wave, run.stage, Net.now()])
	match p:
		Run.P.PLACE:
			_sit()
		Run.P.INTRO:
			await get_tree().create_timer(0.5).timeout
			_drive()
			if role == "host" and run.stage == 0 and run.wave == 0:
				for s: int in run.earned:
					run.earned[s] = 700
				run._dirty = true
				run.wave = 1
		Run.P.WAVE:
			_tell("wave%d" % run.wave)
			if role == "host":
				_lives(run)
				run._hurry.rpc(Net.now() + float(App.opt("wave", "20")))
				if run.stage == 0 and not App.has("short"):
					_sweeps_up(run)
				if run.stage > 0:
					for s: int in run.board.lines:
						if Net.players[s].name == App.opt("carry"):
							run.board._add(s, ScoreBoard.N.DMG, 200000.0)
			if run.stage > 0 or App.has("short"):
				# That is enough. Everybody lies down until it is over.
				await get_tree().create_timer(20.0 if run.stage > 0 else 9.0).timeout
				run.spares = 0
				while run.phase == Run.P.WAVE and Net.online:
					for s: int in Game.cars.all:
						if Game.cars.all[s].mine and Game.cars.all[s].alive:
							Game.cars.all[s].safe = 0.0
							Game.cars.hurt(s, 9999.0, Vector3.ZERO, "gunhand")
					await get_tree().create_timer(0.5).timeout
		Run.P.SHOP:
			await get_tree().create_timer(3.5 + Net.my_slot * 0.4).timeout
			if run.phase == Run.P.SHOP and run.shops.has(Net.my_slot):
				run.shops[Net.my_slot].shop_like_a_bot()
				run.say_ready()
		Run.P.BOSS:
			_tell("boss")
			if role == "host":
				_lives(run)
				await get_tree().create_timer(float(App.opt("soft", "18"))).timeout
				if Game.boss and not Game.boss.dead:
					Game.boss.hp = minf(Game.boss.hp, Game.boss.max_hp * 0.05)
				# If they do not manage that either, the host does it.
				await get_tree().create_timer(10.0).timeout
				while run.phase == Run.P.BOSS and Game.boss and not Game.boss.dead:
					for q in Game.boss.parts:
						if not q.broken:
							Game.horde.hit(q.foe, 200.0, 0, Vector3.UP, 0.0, Net.my_slot)
							break
					await get_tree().create_timer(0.3).timeout
		Run.P.SPOILS:
			while run.phase == Run.P.SPOILS and run.spoils.state != Spoils.S.VOTE:
				await get_tree().process_frame
			await get_tree().create_timer(1.0 + Net.my_slot * 0.3).timeout
			if run.phase == Run.P.SPOILS:
				run.spoils.point_at(Net.my_slot, 0 if Net.my_slot < 2 else Net.my_slot % run.spoils.prizes.size(), true)
		Run.P.OVER:
			_tell("over")
			if App.has("shots"):
				_pictures()
			if role == "host":
				await get_tree().create_timer(30.0).timeout
				_tell("stop")
			else:
				while Net.online and not _told("stop") and not away:
					await get_tree().create_timer(0.1).timeout
				if away:
					return                                  # It will be over once more.
			await get_tree().create_timer(3.0).timeout
			done = true
