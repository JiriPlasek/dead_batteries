extends Node
## Lets people hit each other and looks at it.
##   --by-hand --n=2 [--who=ron,kev,...] [--alone] [--watch [--bet]] [--quarrels=2]      who fights; --bet: money on the one on the left
##   --shots [--every=0.5] [--to=20] [--film] [--snap]     pictures; --film starts with the vote; --snap: a picture of every break
##   --runs=40                                              no pictures: how long, who wins, what breaks
const OUT := "C:/github/personal/dead_batteries/shots/dev/fight_%s.jpg"
var hits := {}
var log_ := {}
var snaps := 0
var pending: Array[String] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "5")))
	Net.by_steps = DisplayServer.get_name() == "headless"
	if App.has("full"):
		while not Game.main.menu.visible:
			await get_tree().process_frame
		var stalls := (load("C:/github/personal/dead_batteries/tools/dev/stalls.gd") as GDScript).new() as Node
		stalls.set(&"note", func() -> String:
			var q := Game.fight
			return "phase %d, clock %.1f, xray %s, on %s, faded %s" % [q.phase, q.clock(), q.xray._mesh if q.xray else "-", q.xray._on.who if q.xray and q.xray._on else "-", q.all.values().map(func(x: Fighter) -> String: return "%s %.1f" % [x.who, x.person.faded])])
		add_child(stalls)
	var who := App.opt("who", "ron,kev,svetlana,father_mike,denise,marcus,terry,pat").split(",")
	Profile.data["human"] = who[0]
	Game.arena.open(0)
	Game.room.build()
	Game.crew.open_shop()
	Net.host(false)
	var n := int(App.opt("n", "2"))
	if App.has("alone"):
		n = 1
	for i in n - 1:
		Net.add_bot()
	var k := 0
	for s: int in Net.players:
		Net.players[s].human = who[k % who.size()]
		k += 1
	Game.run.start(0)
	Game.placing.clear()
	Game.main.menu.visible = false
	k = 0
	for s: int in Net.players:
		Game.run.seat(s, Game.run._start_line(k, n))
		k += 1
	Game.driver.car = null
	Game.run._go(Run.P.SPOILS, 3, 9999.0)
	Game.horde.calm = true
	Game.fight.told.connect(_on_told)
	if App.has("ready") or App.has("runs"):
		Game.crew.from_players(true)
		Game.room.enter()
		Game.fight.rehearse()
		for i in 20:
			await get_tree().process_frame
		Game.fight.wipe()
	if App.has("runs"):
		await _balance(int(App.opt("runs", "20")), n)
	else:
		await _show(n)
	get_tree().quit()


func _on_told(what: String, slot: int, by: int) -> void:
	log_[what] = int(log_.get(what, 0)) + 1
	if what.begins_with("snap:"):
		pending.append(what.trim_prefix("snap:"))
	if App.has("say"):
		var f := Game.fight
		print("%6.2f  %-10s %s <- %s" % [f.clock(), what, f.title_of(slot), f.title_of(by) if by >= 0 else "-"])


func _list(n: int) -> Array[Array]:
	var out: Array[Array] = []
	var slots: Array[int] = []
	for s: int in Net.players:
		slots.append(s)
	if App.has("alone"):
		slots.append(Fight.DALE)
	if App.has("watch"):
		slots.erase(Net.my_slot)
	var q := int(App.opt("quarrels", "1"))
	for i in q:
		var part: Array[int] = []
		for j in slots.size():
			if j % q == i:
				part.append(slots[j])
		out.append([i, part])
	return out


func _bots(f: Fight) -> void:
	for x: Fighter in f.all.values():
		if x.bot == null:
			x.bot = FightBot.new(x, float(App.opt("nerve", "0.6")), float(App.opt("wit", "0.5")))


func _show(n: int) -> void:
	var sp := Game.run.spoils
	while sp.state != Spoils.S.VOTE:
		await get_tree().process_frame
	var f := Game.fight
	if App.has("film"):
		for s: int in Net.players:
			sp._vote(s, 0, false)
		if App.has("alone"):
			sp.dale = 0
		for i in 30:
			await get_tree().process_frame
		await App.shot(OUT % "film_00_vote")
		for s: int in Net.players:
			sp._vote(s, 0, true)
		var i := 1
		var t0 := Time.get_ticks_msec()
		while f.phase != Fight.F.GO:
			await _wait(0.32)
			await App.shot(OUT % ("film_%02d" % i))
			i += 1
			if Time.get_ticks_msec() - t0 > 30000:
				break
	else:
		Game.main.to_room("over_table", 0.0)
		f.call_out(_list(n))
		f.t_go = Net.now() + Fight.COUNT_SECS + 0.05
		f._shot = 9
		while f.phase != Fight.F.COUNT:
			await get_tree().process_frame
	_bots(f)
	if App.has("count"):
		for i in 12:
			var line := ""
			for x: Fighter in f.all.values():
				line += "  %s %s" % [x.title, x.pos.snapped(Vector3.ONE * 0.01)]
			print("%.2f cam %s yaw %.2f%s" % [f.clock(), Game.room.cam.global_position.snapped(Vector3.ONE * 0.01), f.eye.yaw, line])
			await App.shot(OUT % ("count_%02d" % i))
			await _wait(0.27)
	if App.has("hurt"):
		for x: Fighter in f.all.values():
			for b: String in x.wear:
				x.wear[b] *= 0.3
	if App.has("bet"):
		var had: Dictionary[int, int] = {}
		for s: int in Net.players:
			Game.run.tip(s, 200)
			had[s] = Game.run.money_of(s)
		f.told.connect(func(what: String, slot: int, _by: int) -> void:
			if what == "won":
				await get_tree().process_frame
				for s: int in f.bets:
					print("%s wins. %s had %d on %s: %d -> %d" % [f.title_of(slot), f.title_of(s), f.bets[s][2], f.title_of(int(f.bets[s][0])), had[s], Game.run.money_of(s)]))
		await _wait(0.5)
		await App.shot(OUT % "bet_0")
		for down: bool in [true, false]:
			var e := InputEventKey.new()
			e.keycode = KEY_A
			e.physical_keycode = KEY_A
			e.pressed = down
			Input.parse_input_event(e)
			await _wait(0.15)
		await _wait(0.3)
		await App.shot(OUT % "bet_1")
	var every := float(App.opt("every", "0.5"))
	var next := 0.0
	var i := 0
	var worst := 0.0
	var frames := 0
	var t1 := Time.get_ticks_usec()
	var to := float(App.opt("to", "20"))
	while f.on() and f.clock() < to and f.phase != Fight.F.OVER:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		if i > 2:
			worst = maxf(worst, (now - t1) / 1000.0)
		t1 = now
		frames += 1
		if App.has("throw") and f.phase == Fight.F.GO and f.lookers.has(Net.my_slot):
			f._throw()
		if App.has("snap"):
			if not pending.is_empty():
				var p: String = pending.pop_front()
				snaps += 1
				for q in 5:
					await _wait(0.16)
					await App.shot(OUT % ("snap_%02d_%s_%d" % [snaps, p, q]))
				t1 = Time.get_ticks_usec()
		elif f.clock() >= next:
			next = f.clock() + every
			await App.shot(OUT % ("%03d" % i))
			i += 1
			t1 = Time.get_ticks_usec()
	print("fight: %s, %d frames, %.0f fps now, worst frame %.1f ms, drops %d marks %d" % [log_, frames, Engine.get_frames_per_second(), worst, f.fx._drops.size(), f.fx._marks])
	if f.phase == Fight.F.OVER or App.has("end"):
		for q in 12:
			await _wait(0.6)
			await App.shot(OUT % ("end_%02d" % q))


func _wait(secs: float) -> void:
	var t := Time.get_ticks_msec() + int(secs * 1000.0)
	while Time.get_ticks_msec() < t:
		await get_tree().process_frame


## Fights without pictures: is it over in good time, is it fair, does something break?
func _balance(runs: int, n: int) -> void:
	var secs: Array[float] = []
	var wins := {}
	var left: Array[float] = []
	var broke: Array[int] = []
	var sp := Game.run.spoils
	while sp.state != Spoils.S.VOTE:
		await get_tree().physics_frame
	for r in runs:
		log_.clear()
		var f := Game.fight
		sp.state = Spoils.S.FIGHT
		f.call_out(_list(n))
		f.t_go = Net.now() + Fight.COUNT_SECS + 0.02
		f._shot = 9
		while f.phase != Fight.F.COUNT:
			await get_tree().physics_frame
		_bots(f)
		if App.has("even"):
			for x: Fighter in f.all.values():
				x.bot = FightBot.new(x, 0.6, 0.5)
		if App.has("silent"):
			f.all[Net.my_slot].bot.nerve = 0.0
		while f.phase != Fight.F.OVER:
			await get_tree().physics_frame
			if f.clock() > 120.0:
				print("never ends")
				break
		secs.append(f.clock())
		var w := f.quarrels[0].winner
		var who := f.title_of(w)
		wins[who] = int(wins.get(who, 0)) + 1
		if f.all.has(w):
			left.append(f.all[w].hp)
		var b := 0
		for k: String in log_:
			if k.begins_with("snap:"):
				b += int(log_[k])
				hits[k] = int(hits.get(k, 0)) + int(log_[k])
			else:
				hits[k] = int(hits.get(k, 0)) + int(log_[k])
		broke.append(b)
		f.clear()
	secs.sort()
	left.sort()
	var sum := 0
	for b in broke:
		sum += b
	print("%d fights of %d: %.0f s shortest, %.0f s in the middle, %.0f s longest; %.1f bones each; the winner has %.0f left (middle)" % [runs, n, secs[0], secs[secs.size() / 2], secs[-1], float(sum) / runs, left[left.size() / 2] if not left.is_empty() else -1.0])
	print("  wins ", wins)
	print("  told ", hits)
