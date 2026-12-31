extends Node
## One player of a networked game that goes the whole way round: a wave, the shop, the boss, the prizes and on to the next
## round. After that back to the lobby, where everybody takes another car, and once more to the table.
## Several copies of this play together, see net_tour.sh.
##   --role=host|client --port=27200 --humans=3 --bots=1 --name=A [--late=boss] [--first=14] [--soft=12]

var role := ""
var who := ""
var done := false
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
	Game.run.phase_changed.connect(_on_phase)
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
		for s: int in Game.run.earned:
			Game.run.earned[s] = 700
		Game.run._dirty = true
		Game.run._go(Run.P.WAVE, 3, float(App.opt("first", "14")))
	else:
		if App.has("late"):
			# The host's log says when it is time.
			while not FileAccess.file_exists(App.opt("late")):
				await get_tree().create_timer(0.3).timeout
		Net.join("127.0.0.1", port)
		await Net.joined
		print(who, " joined as ", Net.my_slot)
	while Game.my_car() == null:
		await get_tree().process_frame
	_drive()
	var next := (floorf(Net.now() / 2.0) + 2.0) * 2.0
	var began := Time.get_ticks_msec()
	while not done and Time.get_ticks_msec() - began < 330000:
		await get_tree().process_frame
		if Net.now() > next:
			_say(next)
			next += 2.0
		if not Net.online:
			break
	if role == "host":
		await get_tree().create_timer(3.0).timeout          # So that nobody is cut off in the middle of a line.
	print(who, " done")
	get_tree().quit()


func _drive() -> void:
	var me := Game.my_car()
	if me == null or me.has_node("Robot"):
		return
	var b := BotDriver.new()
	b.name = "Robot"
	b.car = me
	me.add_child(b)
	Game.driver.car = null


func _on_phase(p: int) -> void:
	print("%s phase %d wave %d stage %d left %.1f spares %d" % [who, p, Game.run.wave, Game.run.stage, Game.run.left(), Game.run.spares])
	var run := Game.run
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
			if run.phase == Run.P.SHOP and run.shops.has(Net.my_slot):
				run.shops[Net.my_slot].shop_like_a_bot()
				run.say_ready()
		Run.P.BOSS:
			if role == "host":
				if App.has("flag"):
					FileAccess.open(App.opt("flag"), FileAccess.WRITE).store_line("now")
				await get_tree().create_timer(float(App.opt("soft", "14"))).timeout
				if Game.boss and not Game.boss.dead:
					Game.boss.hp = minf(Game.boss.hp, Game.boss.max_hp * 0.10)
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
	print("%s TOUR %d|phase=%d|wave=%d|stage=%d|spares=%d|foes=%d|rides=%s|chairs=%s|boss=%s|spoils=%d:%s:%s|money=%s|kit=%s|cars=%s" % [who, roundi(t), run.phase, run.wave, run.stage, run.spares, Game.horde.count(),
		",".join(_keys(Game.cars.builds).map(func(k: int) -> String: return "%d=%s" % [k, Game.cars.builds[k].car])), ",".join(_keys(Net.players).map(func(k: int) -> String: return "%d=%s" % [k, Net.players[k].car])), boss,
		s.state, ",".join(s.prizes.map(func(p: Spoils.Prize) -> String: return "%s>%d" % [p.id, p.winner])), _sorted(s.votes),
		",".join(_keys(Game.cars.all).map(func(k: int) -> String: return "%d=%d" % [k, run.money_of(k)])),
		",".join(_keys(Game.cars.builds).map(func(k: int) -> String: return "%d=%s" % [k, _kit(Game.cars.builds[k])])),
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
