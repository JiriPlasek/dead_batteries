extends Node
## Lets people hit each other and looks at it.
##   --by-hand --n=2 [--who=ron,kev,...] [--alone] [--watch [--bet]] [--quarrels=2]      who fights; --bet: money on the one on the left
##   --shots [--every=0.5] [--to=20] [--film] [--snap]     pictures; --film starts with the vote; --snap: a picture of every break
##   --runs=40                                              no pictures: how long, who wins, what breaks, and how often
##                                                          somebody is hit again before they could do anything about it
##   --left=spam --right=person                             who the first one is, and the others (fight_people.gd): spam,
##                                                          hold, person, beginner, turtle; bot: the ones the game has
##   With --runs start it with GODOT_ARGS="--headless --fixed-fps 120": a hundred fights take a minute.
const DT := 1.0 / 120.0
const SEEN := 0.28                         ## A person needs this long to do something about what has just happened.
static var OUT := ProjectSettings.globalize_path("res://").path_join("../shots/dev/fight_%s.jpg").simplify_path()

## Somebody being hit: could they have done anything since the last time?
class Victim:
	var last := -9.0                       ## When they were hit last.
	var first := -9.0                      ## And when for the first time in this row. That is what a person reacts to.
	var by := -1
	var what := ""                         ## With what.
	var free_from := -1.0                  ## When they could do something again after that.
	var free_at := -9.0                    ## When they last could.
	var run := 0                           ## Hits in a row without a chance a person can use.
	var never := 0                         ## The same without any chance at all, not even for a machine.
	var earned := false                    ## It began with a parry, with arms that gave way or with a counter.
	var caught := false                    ## The next hit is a counter.
	var story := ""                        ## What it was, and how long after the one before.

var victims: Dictionary[int, Victim] = {}
var _index: Dictionary[int, int] = {}     ## Which place in the list each one has.
var _wind: Array[float] = [0.0, 0.0]       ## Breath of the first in the list and of the others, summed up...
var _winds: Array[int] = [1, 1]            ## ...over so many steps.
var chains := {"3+": 0, "3+ earned": 0, "3+ first": 0, "longest": 0, "never free 3+": 0, "never free longest": 0}
var room: Dictionary[String, Array] = {}   ## After which blow: how long there was to do something before the next one came.
var people: GDScript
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
	people = load(ProjectSettings.globalize_path("res://").path_join("../tools/dev/fight_people.gd").simplify_path()) as GDScript
	get_tree().physics_frame.connect(_eyes)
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
	for x: Fighter in Game.fight.all.values():
		if x.bot and x.bot.has_method(&"heard"):
			x.bot.call(&"heard", what, slot, by)
	if victims.has(slot):
		_count(victims[slot], what, slot, by)


## Real eyes do not stand still while a blow does, so the people look at every step, not only when it is their turn.
func _eyes() -> void:
	for x: Fighter in Game.fight.all.values():
		if x.bot and x.bot.has_method(&"see"):
			x.bot.call(&"see", Game.fight)


func _count(v: Victim, what: String, slot: int, by: int) -> void:
	var now := Net.now()
	var a: Fighter = Game.fight.all.get(by)
	var with := a.move.id if a and a.move else ""
	if what == "counter":
		v.caught = true
	if what in ["hit", "blocked", "parried", "dodged", "opened"] and v.by == by and now - v.last < 1.5 and v.what in Moves.RING and with in Moves.RING:
		if not room.has(v.what):
			room[v.what] = []
		room[v.what].append(now - maxf(v.last + SEEN, v.free_from) if v.free_from >= 0.0 else 0.0)
	if what == "parried" and victims.has(by):
		# It is the other one who stands there now.
		var o := victims[by]
		o.run = 0
		o.never = 0
		o.earned = true
		o.last = now
		o.first = now
		o.by = slot
		o.what = ""
		o.free_from = -1.0
	match what:
		"hit":
			v.never = 1 if v.free_from >= 0.0 else v.never + 1
			var chance := v.free_from >= 0.0 and v.free_at >= v.first + SEEN
			v.run = 1 if chance else v.run + 1
			if v.run == 1:
				v.first = now
			if v.caught or chance:
				v.earned = v.caught
			v.caught = false
			v.story = ("" if v.run == 1 else v.story + "  ") + "%s +%.2f%s" % [with, now - v.last, " (free since %.2f)" % (now - v.free_from) if v.free_from >= 0.0 else ""]
			if v.run == 3 and not v.earned and App.has("why"):
				print("  why  %s" % v.story)
			if v.run == 3:
				chains["3+"] += 1
				chains["3+ earned"] += int(v.earned)
				chains["3+ first"] += int(_index.get(slot, 0) == 0)
			if v.never == 3:
				chains["never free 3+"] += 1
			chains["longest"] = maxi(chains["longest"], v.run)
			chains["never free longest"] = maxi(chains["never free longest"], v.never)
		"opened":
			v.run = 0
			v.never = 0
			v.earned = true
			v.first = now
		_:
			return
	v.last = now
	v.by = by
	v.what = with
	v.free_from = -1.0


func _sample(f: Fight) -> void:
	for s: int in f.all:
		var x := f.all[s]
		if not victims.has(s):
			victims[s] = Victim.new()
		var v := victims[s]
		if x.state in [Fighter.S.READY, Fighter.S.BLOCK, Fighter.S.CHARGE, Fighter.S.HIT, Fighter.S.DODGE] and x.freeze <= 0.0:
			if v.free_from < 0.0:
				v.free_from = Net.now()
			v.free_at = Net.now()
		if f.phase == Fight.F.GO and x.alive():
			var i: int = _index.get(s, 0)
			_index[s] = i
			_wind[mini(i, 1)] += x.breath
			_winds[mini(i, 1)] += 1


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
	var i := 0
	for x: Fighter in f.all.values():
		var kind := App.opt("left") if i == 0 else App.opt("right")
		i += 1
		if x.slot == Fight.DALE and App.opt("right") == "":
			continue
		if kind == "bot":
			x.bot = FightBot.new(x, 0.6, 0.5)
		elif kind != "":
			x.bot = people.new(x, kind) as FightBot
		elif x.bot == null:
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
	var place: Array[int] = []             ## How often who won, in the order they stand in the list.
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
		victims.clear()
		for s: int in f.all:
			_index[s] = (_list(n)[0][1] as Array[int]).find(s)
		await _fast(f)
		secs.append(f.clock())
		var w := f.quarrels[0].winner
		var who := f.title_of(w)
		wins[who] = int(wins.get(who, 0)) + 1
		var order: Array = _list(n)[0][1]
		if place.is_empty():
			place.resize(order.size())
			place.fill(0)
		if order.has(w):
			place[order.find(w)] += 1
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
	print("  ROW %s against %s, %d: won %s of %d; %.0f s (%.0f to %.0f); winner has %.0f left; %.1f bones; three and more in a row without a chance %.2f a fight, longest %d" % [
		App.opt("left", "bot"), App.opt("right", "Dale" if App.has("alone") else "bot"), _list(n)[0][1].size(), place, runs, secs[secs.size() / 2], secs[0], secs[-1],
		left[left.size() / 2] if not left.is_empty() else -1.0, float(sum) / runs, float(chains["3+"]) / runs, chains["longest"]])
	var says := ""
	for m: String in Moves.RING:
		if room.has(m):
			var a: Array = room[m]
			a.sort()
			says += "  after %s %.2f s (one in ten %.2f, %d times)" % [m, a[a.size() / 2], a[a.size() / 10], a.size()]
	print("  hit three times or more without a chance: %d times, %.2f a fight (%d of them earned; %d happened to the first in the list), longest %d; not free for a moment: %d times, longest %d" % [
		chains["3+"], float(chains["3+"]) / runs, chains["3+ earned"], chains["3+ first"], chains["longest"], chains["never free 3+"], chains["never free longest"]])
	print("  breath: first %.0f, others %.0f (on average)" % [_wind[0] / _winds[0], _wind[1] / _winds[1]])
	print("  time to do something before the next blow of the same person:", says)


## From the bell on there is nothing to look at: the fight goes as fast as it can be worked out, the clock goes with it.
func _fast(f: Fight) -> void:
	f.set_physics_process(false)
	Net.hold(true)
	var i := 0
	while f.phase != Fight.F.OVER:
		Net._held += DT
		_eyes()
		f._physics_process(DT)
		_sample(f)
		i += 1
		if i % 1200 == 0:
			await get_tree().process_frame
		if f.clock() > 120.0:
			print("never ends")
			break
	Net.hold(false)
	f.set_physics_process(true)
