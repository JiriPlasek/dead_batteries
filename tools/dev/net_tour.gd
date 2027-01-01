extends Node
## One player of a networked game that goes the whole way round: a wave, the shop, the boss, the prizes and on to the next
## round. After that back to the lobby, where everybody takes another car, and once more to the table.
## Several copies of this play together, see net_tour.sh.
##   --role=host|client --port=27200 --humans=3 --bots=1 --name=A [--first=14] [--soft=12]
##   --flag=file             the host writes into it what is going on: boss, fight, change
##   --late=file --at=boss   sits down when that word turns up
##   --leaves=fight          gets up and goes in the middle of it (or --leaves=change, while the table changes)
##   --returns=12            is only cut off, and comes back after so many seconds: with the same car, guns and money?
##   --freeze=17             the machine hangs for so many seconds while the table changes
##   --falls                 drives off the edge in the first wave and puts the car back by hand
##   --rules=foe_hp:150,...  what the host has changed about everybody's health and damage

var role := ""
var who := ""
var done := false
var away := false
var cut := false
var evening := 0                       ## How many times we have sat down at the table.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	who = App.opt("name", role)
	Profile.data["name"] = who
	Profile.data["car"] = App.opt("car", "repo")
	Net.join_failed.connect(func(why: String) -> void:
		print(who, " JOIN FAILED ", why)
		get_tree().quit(1))
	Net.session_ended.connect(func(why: String) -> void: print(who, " SESSION ENDED ", why))
	Net.player_left.connect(func(s: int, n: String) -> void: print("%s: %s (%d) left at %.1f" % [who, n, s, Net.now()]))
	Net.player_joined.connect(func(s: int) -> void: print("%s: %s (%d) sat down at %.1f" % [who, Net.players[s].name, s, Net.now()]))
	Game.run.phase_changed.connect(_on_phase)
	Game.fight.changed.connect(_on_fight)
	Game.cars.went_down.connect(func(s: int, c: String) -> void: print(who, " sees down ", s, " ", c))
	var port := int(App.opt("port", "27200"))
	if role == "host":
		print("host ", error_string(Net.host(true, port)))
		for i in int(App.opt("bots", "0")):
			Net.add_bot()
		while Net.humans() < int(App.opt("humans", "2")):
			await get_tree().process_frame
		await get_tree().create_timer(0.5).timeout
		Game.run.start(0)
		while Game.run.phase in [Run.P.PLACE, Run.P.INTRO]:
			await get_tree().process_frame
		for s: int in Game.run.earned:
			Game.run.earned[s] = 700
		Game.run._dirty = true
		Game.run._go(Run.P.WAVE, 3, float(App.opt("first", "14")))
	else:
		if who == "c1":
			Career.beaten("norm", 1300.0, "widowmaker", 1)
		if App.has("late"):
			while not _told(App.opt("late"), App.opt("at", "boss")):
				await get_tree().create_timer(0.3).timeout
		Net.join("127.0.0.1", port)
		await Net.joined
		print(who, " joined as ", Net.my_slot)
		if App.has("late"):
			evening = 1
	while Game.my_car() == null:
		await get_tree().create_timer(0.8).timeout
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
	_drive()
	var next := (floorf(Net.now() / 2.0) + 2.0) * 2.0
	var began := Time.get_ticks_msec()
	while not done and Time.get_ticks_msec() - began < 330000:
		await get_tree().process_frame
		if Net.now() > next:
			_say(next)
			next += 2.0
		# The wave does not end before they are dead, and the test has more to see than that.
		if role == "host" and Game.run.after_the_bell() and Game.run.over_by() > 5.0:
			Game.horde.wipe()
		if not Net.online and not away:
			break
	if role == "host":
		await get_tree().create_timer(3.0).timeout          # So that nobody is cut off in the middle of a line.
	print(who, " done")
	get_tree().quit()


func _told(file: String, word: String) -> bool:
	return FileAccess.file_exists(file) and FileAccess.get_file_as_string(file).contains(word)


func _tell(word: String) -> void:
	if role == "host" and App.has("flag"):
		var f := FileAccess.open(App.opt("flag"), FileAccess.READ_WRITE if FileAccess.file_exists(App.opt("flag")) else FileAccess.WRITE)
		f.seek_end()
		f.store_line(word)


## My fists do what a bot's would. Everybody has to have seen the same fight.
func _on_fight() -> void:
	var f := Game.fight
	print("%s fight %d, %d in it, %d looking on" % [who, f.phase, f.all.size(), f.lookers.size()])
	match f.phase:
		Fight.F.COUNT, Fight.F.GO:
			if f.me() and f.me().bot == null:
				f.me().bot = FightBot.new(f.me(), 0.6, 0.5)
			if f.phase == Fight.F.COUNT:
				_bet()
			if f.phase == Fight.F.GO:
				_tell("fight")
				if App.opt("leaves", "") == "fight":
					await get_tree().create_timer(3.0).timeout
					if App.has("returns"):
						_cut_off(float(App.opt("returns")))
						return
					print(who, " has had enough")
					done = true
		Fight.F.OVER:
			await get_tree().create_timer(1.0).timeout
			var line: Array[String] = []
			for s: int in _keys(f.all):
				var x := f.all[s]
				line.append("%d:%d:%s:%d" % [s, roundi(x.hp), "+".join(_keys(x.broken)), int(x.alive())])
			var bets := ",".join(_keys(f.bets).map(func(s: int) -> String: return "%d:%s" % [s, "/".join((f.bets[s] as Array).map(func(v: Variant) -> String: return str(v)))]))
			print("%s FOUGHT %s | %s | bets %s" % [who, ",".join(f.quarrels.map(func(q: Fight.Quarrel) -> String: return "%d>%d" % [q.prize, q.winner])), " ".join(line), bets])


## Everybody puts money on somebody: those who fight on themselves, the others on whoever comes first.
func _bet() -> void:
	var f := Game.fight
	await get_tree().create_timer(1.0 + Net.my_slot * 0.25).timeout
	print("%s may bet: %s, %d s left, purse %d" % [who, f.betting(), roundi(f.bets_close()), Game.run.money_of(Net.my_slot)])
	if f.betting():
		f.bet(Net.my_slot if f.all.has(Net.my_slot) else int(_keys(f.all)[0]))


## What is on my car, or what was put aside for it while no car is on the table.
func _mine() -> Build:
	return Game.cars.builds[Net.my_slot] if Game.cars.builds.has(Net.my_slot) else Game.run.first_build(Net.my_slot)


## The line goes dead. After a while the same person sits down again.
func _cut_off(secs: float) -> void:
	if cut:
		return                             # Once is enough: whoever comes back in the same phase would be cut off again.
	cut = true
	away = true
	print("%s LINE CUT with %s and $%d, score %d" % [who, _kit(_mine()), Game.run.money_of(Net.my_slot), Game.run.score(Net.my_slot).kills])
	Net._end("The line went dead.", true)
	await get_tree().create_timer(secs).timeout
	print(who, " at the menu: view ", Game.main.menu.view, ", cars ", Game.cars.all.size())
	Profile.data["last_table"] = {"ip": "127.0.0.1", "port": int(App.opt("port", "27200")), "code": false, "at": Time.get_unix_time_from_system()}
	Game.main.menu.open(Menu.V.JOIN)
	for b: Node in Game.main.menu.find_children("*", "Button", true, false):
		if (b as Button).text.begins_with("BACK TO THE LAST"):
			(b as Button).pressed.emit()
			break
	await Net.joined
	print(who, " back as ", Net.my_slot, " in phase ", Game.run.phase)
	while Game.my_car() == null:
		await get_tree().create_timer(0.8).timeout
		if Game.placing.puts.has(Net.my_slot):
			Game.placing.puts[Net.my_slot].clicked = true
	await get_tree().create_timer(1.0).timeout
	print("%s CAME BACK with %s and $%d, score %d" % [who, _kit(_mine()), Game.run.money_of(Net.my_slot), Game.run.score(Net.my_slot).kills])
	away = false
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


## Grows or shrinks, as if it had bought something for it.
func _eat(what: String, n: int) -> void:
	var b := Game.my_car().build
	for i in n:
		b.add_item(what)
	Game.cars.tell_build(Net.my_slot)
	print("%s eats %d %s and is %.2f as big" % [who, n, what, Game.my_car().big])


var _falling := false


## Over the edge in the middle of a wave. Everybody has to see the car go and come back with all it had.
func _fall() -> void:
	if _falling:
		return          # The last wave was a short one.
	_falling = true
	await _over_the_edge()
	_falling = false


func _over_the_edge() -> void:
	await get_tree().create_timer(3.0).timeout
	var c := Game.my_car()
	if c == null or not c.alive or Game.run.phase != Run.P.WAVE:
		print(who, " could not fall off")
		return
	_eat("eat_me", 2)
	await get_tree().create_timer(2.0).timeout
	print("%s FALLS with %s, health %d, at %.1f" % [who, _kit(c.build), roundi(c.hp), Net.now()])
	c.place(Transform3D(Basis.IDENTITY, Vector3(247.0, 1.0, 31.0)))
	while not Game.placing.holding(Net.my_slot):
		await get_tree().process_frame
	await get_tree().create_timer(2.6).timeout
	Game.placing.puts[Net.my_slot].clicked = true
	while Game.my_car() == null:
		await get_tree().process_frame
	print("%s IS BACK with %s, health %d, at %.1f" % [who, _kit(Game.my_car().build), roundi(Game.my_car().hp), Net.now()])
	_drive()


func _on_phase(p: int) -> void:
	print("%s phase %d wave %d stage %d left %.1f spares %d" % [who, p, Game.run.wave, Game.run.stage, Game.run.left(), Game.run.spares])
	var run := Game.run
	if p in [Run.P.WAVE, Run.P.BOSS]:
		print("%s RULES %s, foes x%.2f, bites x%.2f, my car %d" % [who, HouseRules.in_words(), Game.horde.hp_scale, Game.horde.dmg_scale,
			roundi(Game.my_car().max_hp()) if Game.my_car() else 0])
		if p == Run.P.WAVE and run.stage == 0 and evening < 2:
			if App.has("falls"):
				_fall()
			elif role == "host" and Game.my_car():
				_eat("drink_me", 1)
	match p:
		Run.P.IDLE:
			if evening == 0 or not Net.online:
				return
			print("%s LOBBY view %d, cars %d, foes %d, loot %d, shots %d" % [who, Game.main.menu.view, Game.cars.all.size(), Game.horde.count(), Game.loot.drops.size(), Game.shots.get_child_count()])
			# Everybody would like something else this time.
			await get_tree().create_timer(1.5 + Net.my_slot * 0.3).timeout
			var ids := Content.car_ids()
			Profile.data["car"] = ids[(ids.find(str(Profile.data["car"])) + 3) % ids.size()]
			Net.update_me(role != "host")
			print("%s after a while: view %d, cars %d, foes %d, loot %d, wants %s" % [who, Game.main.menu.view, Game.cars.all.size(), Game.horde.count(), Game.loot.drops.size(), Profile.data["car"]])
			if role == "host":
				var ready := func() -> bool:
					for q: Net.Player in Net.players.values():
						if not q.bot and q.peer != 1 and not q.ready:
							return false
					return true
				while not ready.call():
					await get_tree().process_frame
				print("host: everybody is ready, off we go")
				await get_tree().create_timer(1.0).timeout
				run.start(0)
		Run.P.CHANGE:
			_tell("change")
			if App.has("freeze"):
				# Their machine stands still through the whole swap, and the others have to go on without them.
				await get_tree().create_timer(2.0).timeout
				print("%s FROZEN at %.1f" % [who, Net.now()])
				OS.delay_msec(int(float(App.opt("freeze")) * 1000.0))
				print("%s thaws at %.1f" % [who, Net.now()])
			if App.opt("leaves", "") == "change":
				await get_tree().create_timer(3.0).timeout
				if App.has("returns"):
					_cut_off(float(App.opt("returns")))
					return
				print(who, " has had enough")
				done = true
		Run.P.PLACE:
			await get_tree().create_timer(1.0 + Net.my_slot * 0.6).timeout
			if Game.placing.puts.has(Net.my_slot):
				Game.placing.puts[Net.my_slot].clicked = true
		Run.P.INTRO:
			if run.stage == 0:
				evening += 1
			await get_tree().create_timer(0.5).timeout
			_drive()
			if evening == 2:
				await get_tree().create_timer(9.0).timeout
				done = true
		Run.P.SHOP:
			await get_tree().create_timer(3.5 + Net.my_slot * 0.4).timeout
			while run.phase == Run.P.SHOP and Game.my_car() == null:
				await get_tree().process_frame      # Drove over the edge at the last moment. The shop waits for whoever has their car in their hand.
			if run.phase == Run.P.SHOP and run.shops.has(Net.my_slot):
				run.shops[Net.my_slot].shop_like_a_bot()
				run.say_ready()
		Run.P.BOSS:
			if role == "host":
				_tell("boss")
				await get_tree().create_timer(float(App.opt("soft", "14"))).timeout
				if Game.boss and not Game.boss.dead:
					# What they have bought by now would not do for him. They came for the prizes.
					Game.boss.hp = minf(Game.boss.hp, Game.boss.max_hp * 0.012)
		Run.P.SPOILS:
			while run.phase == Run.P.SPOILS and run.spoils.state != Spoils.S.VOTE:
				await get_tree().process_frame
			await get_tree().create_timer(1.0 + Net.my_slot * 0.3).timeout
			if run.phase == Run.P.SPOILS:
				# The first two want the same thing.
				run.spoils.point_at(Net.my_slot, 0 if Net.my_slot < 2 else Net.my_slot % run.spoils.prizes.size(), true)
		Run.P.OVER:
			print("%s OVER won %s got %s" % [who, run.won, run.spoils.got])
			if role != "host":
				run.ask_for_lobby()
			if role == "host" and run.won:
				await get_tree().create_timer(4.0).timeout
				print("host was asked for the lobby by ", Game.main.menu._askers.keys())
				run.go_on()
			elif not run.won:
				done = true
		Run.P.WAVE:
			if run.stage > 0 and role == "host":
				await get_tree().create_timer(9.0).timeout
				run.to_lobby()


func _say(t: float) -> void:
	var run := Game.run
	var b := Game.boss
	var boss := "-"
	if b and (b.awake or b.dead):
		boss = "%.3f,%d,%.1f,%.1f,%s,%d" % [b.share(), b.parts.filter(func(p: Boss.Part) -> bool: return p.broken).size(), b.pos.x, b.pos.z, b.move.kind, int(b.dead)]
	var s := run.spoils
	print("%s TOUR %d|level=%d|medals=%s|bell=%d|dents=%s|map=%s|phase=%d|wave=%d|stage=%d|spares=%d|foes=%d|rides=%s|chairs=%s|boss=%s|spoils=%d:%s:%s|money=%s|kit=%s|sizes=%s|cars=%s" % [who, roundi(t), Difficulty.now, ",".join(_keys(Net.players).map(func(k: int) -> String: return "%d=%d" % [k, Net.players[k].medal])), int(run.after_the_bell()),
		",".join(_keys(Game.cars.all).map(func(k: int) -> String: return "%d=%d" % [k, Game.cars.all[k].dents])), Game.arena.map.id if Game.arena.map else "-", run.phase, run.wave, run.stage, run.spares, Game.horde.count(),
		",".join(_keys(Game.cars.builds).map(func(k: int) -> String: return "%d=%s" % [k, Game.cars.builds[k].car])), ",".join(_keys(Net.players).map(func(k: int) -> String: return "%d=%s" % [k, Net.players[k].car])), boss,
		s.state, ",".join(s.prizes.map(func(p: Spoils.Prize) -> String: return "%s>%d" % [p.id, p.winner])), _sorted(s.votes),
		",".join(_keys(Game.cars.all).map(func(k: int) -> String: return "%d=%d" % [k, run.money_of(k)])),
		",".join(_keys(Game.cars.builds).map(func(k: int) -> String: return "%d=%s" % [k, _kit(Game.cars.builds[k])])),
		",".join(_keys(Game.cars.all).map(func(k: int) -> String: return "%d=%.2f/%.2f" % [k, Game.cars.all[k].big, Game.cars.all[k].wheels[1].radius])),
		" ".join(_keys(Game.cars.all).map(func(k: int) -> String: return "%d:%.1f:%.1f:%d:%d" % [k, Game.cars.all[k].global_position.x, Game.cars.all[k].global_position.z, roundi(Game.cars.all[k].hp), int(Game.cars.all[k].alive)]))])


func _keys(d: Dictionary) -> Array:
	var k := d.keys()
	k.sort()
	return k


func _sorted(d: Dictionary) -> String:
	return ",".join(_keys(d).map(func(k: int) -> String: return "%d=%s" % [k, d[k]]))


func _kit(b: Build) -> String:
	var items := b.items.duplicate()
	return "+".join(b.guns.map(func(m: Build.Mount) -> String: return "%s%d" % [m.id, m.mk])) + "+%d" % items.size()
