class_name Run
extends Node
## One evening at the table: waves, breaks, money, and how it ends. The host keeps the time, everybody else is told.

signal phase_changed(phase: int)
signal money_changed(slot: int)

enum P { IDLE, INTRO, WAVE, SHOP, RISE, BOSS, SPOILS, OVER, PLACE, CHANGE }

const DustinScore := preload("res://audio/dustin_score.gd")
const INTRO_SECS := 3.0
const WAVES := 4                       ## Per act.
const SHOP_OPENS := 2.6                ## The dead fall over and the coins come in first.
const NO_CLOCK := 36000.0              ## Alone at the table nobody hurries you.
const PICK_SECS := 8.0                 ## For putting a car back that fell off. The others are busy keeping things warm.

class Score:                           ## As the board has it, see there.
	var kills := 0
	var dmg := 0.0
	var downs := 0
	var revives := 0
	var best := 0                     ## Longest streak

var phase := P.IDLE
var act := 0
var stage := 0                         ## Acts started this evening, counted from 0. Goes on when the acts start again.
var wave := 0                          ## Counted over the whole evening.
var won := false
var reached := 0                       ## How far this evening has got, in steps (Career).
var best_before := -1                  ## How far I had ever got on this setting when it began.
var boss_left := -1.0                  ## What the boss still had when everybody was down. -1: he was not there.
var starts := 0.0
var ends := 0.0
var earned: Dictionary[int, int] = {}  ## The host counts what comes in...
var spent: Dictionary[int, int] = {}   ## ...and everybody counts what they spend. So nobody waits for the till.
var crates: Dictionary[int, int] = {}  ## Not opened yet.
var boxes: Dictionary[int, int] = {}   ## How many each has bought this evening. It makes the next one dearer.
var shops: Dictionary[int, Shop] = {}  ## For the cars this machine looks after.
var spoils := Spoils.new()
var scores: Dictionary[int, Score] = {}
var spares := 0                        ## Spare batteries. One set per act, for when nobody is left to help.
var began := 0.0
var lasted := 0.0
var director := Director.new()
var dustin: DustinScore
var rush := Rush.new()                 ## When they all come at once.
var board := ScoreBoard.new()          ## Who is how good.
var nerve: Nerve                       ## Who is running away.
var habits: Habits                     ## What cars do by themselves.
var _sting := 1.0                      ## How hard they hit when this wave began...
var _pace := 1.0                       ## ...and how fast they were. After the bell it gets worse.
var bots: Array[BotDriver] = []
var _purse_t := 0.0
var ready_slots: Dictionary[int, bool] = {}
var _dirty := false
var _dead_t := 0.0
var _rung := false                     ## The bell of this wave has gone.
var _sat_down := 0                     ## The act I came in.
var _booked := false                   ## This run is in the book...
var _told := false                     ## ...and how it ended is, too.
var _beaten := false                   ## Somebody has got all the way in this run. That happens once, however long they go on.
var cause := ""                        ## What took my car apart the last time...
var pain: Dictionary[String, float] = {}            ## ...and where its health went the whole evening, by what it was.
var _falls := 0                        ## Times it was.
var _streak := 0
var _streak_t := 0.0
var _seed := 0
var _rents: Dictionary[int, int] = {}  ## Kills with the rent book in the glove box.
var _kept: Dictionary[int, Dictionary] = {}         ## What somebody who came back had on their car. It is back on once the car is on the table.
var _pocket: Dictionary[int, Dictionary] = {}       ## Where the car lives: what was left of one that fell off, until it is back.
var _coats: Dictionary[String, Dictionary] = {}     ## Host: what people had who got up or were cut off, by who they are.


func _init() -> void:
	name = "Run"
	Game.run = self
	spoils.name = "Spoils"
	add_child(spoils)
	add_child(rush)
	add_child(board)


func _ready() -> void:
	nerve = Nerve.new()
	habits = Habits.new()
	Game.horde.died.connect(_on_died)
	Game.cars.went_down.connect(_on_down)
	Game.cars.hurt_by.connect(func(slot: int, amount: float, _from: Vector3) -> void:
		if slot == Net.my_slot and fighting():
			pain[Game.cars.why] = snappedf(pain.get(Game.cars.why, 0.0) + amount, 0.1))
	Game.cars.came_back.connect(_on_back)
	Net.player_left.connect(func(slot: int, _who: String) -> void:
		if phase != P.IDLE:
			_got_up(slot)
			_all_ready())
	Game.loot.collected.connect(func(kind: int, _slot: int, _value: int) -> void:
		if kind == Loot.Kind.CRATE:
			for s: int in Net.players:
				if build_of(s):
					crates[s] = int(crates.get(s, 0)) + 1)


## Back to nobody at the table.
func stop() -> void:
	walk_out()
	phase = P.IDLE
	_stop_dustin()
	Game.fight.wipe()
	Game.placing.clear()
	Game.change.stop()
	bots.clear()
	shops.clear()
	ready_slots.clear()
	spoils.clear()
	Game.driver.car = null
	Game.cam.target = null
	Game.cars.clear()
	Game.horde.clear()
	Game.shots.clear()
	Game.rounds.clear()
	Game.trails.clear()
	Game.loot.clear()
	Game.arena.put_boss_back()
	phase_changed.emit(phase)


## Somebody has had enough, in the middle of it. That is how this run has ended, then.
func walk_out() -> void:
	if phase != P.IDLE and phase != P.OVER:
		_book()
		_tell("left")


func playing() -> bool:
	return phase not in [P.IDLE, P.OVER]


## Tests that are about driving do not want to wait for hands.
static func by_hand() -> bool:
	return not App.has("dev-script") or App.has("full") or App.has("by-hand")


## Somebody can get hurt.
func fighting() -> bool:
	return phase == P.WAVE or phase == P.BOSS


## The time of this wave is up, and some of them are still standing. Nobody new comes, and the shop waits for the last one.
func after_the_bell() -> bool:
	return phase == P.WAVE and left() <= 0.0


## What somebody drives, also while they have it in their hand. Null: they are not playing.
func build_of(slot: int) -> Build:
	var b: Build = Game.cars.builds.get(slot)
	return b if b else Game.placing.build_of(slot)


## Which wave of this act, 0 to 3.
func in_act() -> int:
	return wave - stage * WAVES


func score(slot: int) -> Score:
	if not scores.has(slot):
		scores[slot] = Score.new()
	return scores[slot]


func money_of(slot: int) -> int:
	return maxi(0, int(earned.get(slot, 0)) - int(spent.get(slot, 0)))


## Money leaves (or, when something was sold, comes back). Called where the car lives.
func spend(slot: int, amount: int) -> void:
	spent[slot] = int(spent.get(slot, 0)) + amount
	_paid.rpc(slot, spent[slot], int(boxes.get(slot, 0)), int(crates.get(slot, 0)))
	money_changed.emit(slot)


@rpc("any_peer", "call_remote", "reliable", 6)
func _paid(slot: int, total: int, bought: int, shut: int) -> void:
	if Net.players.has(slot) and Net.players[slot].peer == multiplayer.get_remote_sender_id():
		spent[slot] = total
		boxes[slot] = bought
		crates[slot] = shut
		money_changed.emit(slot)


func left() -> float:
	return maxf(0.0, ends - Net.now())


func over_by() -> float:
	return Net.now() - ends


# --- Starting ------------------------------------------------------------------------------------------------------------------

## Host: everybody to the table.
func start(act_ := 0) -> void:
	var order: Array[int] = []
	for s: int in Net.players:
		order.append(s)
	order.sort()
	_begin.rpc(act_, order, randi())


@rpc("authority", "call_local", "reliable")
func _begin(act_: int, order: Array[int], seed_: int) -> void:
	act = clampi(act_, 0, Content.ACTS.size() - 1)
	stage = 0
	wave = 0
	won = false
	_seed = seed_
	earned.clear()
	spent.clear()
	crates.clear()
	boxes.clear()
	shops.clear()
	scores.clear()
	_rents.clear()
	_kept.clear()
	_pocket.clear()
	_coats.clear()
	bots.clear()
	spoils.clear()
	board.clear()
	nerve.clear()
	habits.clear()
	_dead_t = 0.0
	reached = 0
	boss_left = -1.0
	best_before = int(Career.of(Difficulty.at().id)["best"])
	_sat_down = 0
	_booked = false
	_told = false
	_beaten = false
	cause = ""
	pain.clear()
	_falls = 0
	Game.fight.wipe()
	director = Director.new()
	director.rng.seed = seed_
	print("Setting: ", Difficulty.at().name, ". House rules: " + HouseRules.in_words() if HouseRules.in_words() != "" else "")
	Game.cars.clear()
	Game.placing.clear()
	Game.change.stop()
	Game.arena.open(act)
	Game.loot.lay_out(Game.arena.map.data)
	spares = Difficulty.spares()
	began = Net.now()
	if by_hand():
		_set_phase(P.PLACE, 0, Net.now(), Net.now() + Placing.SECS)
		Game.main.to_placing()
		Game.placing.begin(order, ends)
	else:
		_set_phase(P.INTRO, 0, Net.now(), Net.now() + INTRO_SECS)
		for i in order.size():
			seat(order[i], _start_line(i, order.size()))
		Game.main.to_table()
	Sfx.music("act%d" % (act + 1))
	Sfx.dale("act%d_start" % (act + 1), 2, 5.0)


## Where cars go that nobody puts down: two and two, looking the way the map wants them to look (east when it does not say).
func _start_line(i: int, n: int) -> Transform3D:
	var d := Game.arena.map.data
	var st: Array = d.layout["start"]
	var b := Basis(Vector3.UP, deg_to_rad(float(st[2])) if st.size() > 2 else -PI * 0.5)
	var at := Vector3(st[0], 0, st[1]) + b.x * ((i / 2) * 7.0 - (n / 2) * 2.5) - b.z * (3.2 if i % 2 == 0 else -3.2)
	at.y = d.height(at.x, at.z) + 1.2
	return Transform3D(b, at)


## Where something was going on just now, for a camera that wants to leave.
func last_place() -> Vector3:
	var c := Game.my_car()
	if c:
		return c.global_position
	return Game.boss.pos if Game.boss else Vector3.ZERO


## Somebody left. The host keeps their things for them, and the chair is empty for whoever comes next.
func _got_up(slot: int) -> void:
	var who := Net.gone
	var had: Dictionary = Game.cars.builds[slot].pack() if Game.cars.builds.has(slot) else _kept.get(slot, {})
	if multiplayer.is_server() and who and not who.bot and who.ticket != "" and not had.is_empty():
		_coats[who.ticket] = {"build": had, "earned": int(earned.get(slot, 0)), "spent": int(spent.get(slot, 0)),
			"crates": int(crates.get(slot, 0)), "boxes": int(boxes.get(slot, 0))}
	Game.cars.remove(slot)
	shops.erase(slot)
	for d: Dictionary in [earned, spent, crates, boxes, scores, ready_slots, _rents, _kept, _pocket]:
		d.erase(slot)


## Something was bolted onto a car that is not on the table yet, on this machine: the others were quicker. It will be on it when it comes.
func keep_build(slot: int, d: Dictionary) -> void:
	if phase == P.IDLE or not Net.players.has(slot):
		return
	d["c"] = _kept[slot]["c"] if _kept.has(slot) else Net.players[slot].car
	_kept[slot] = d


## What is on a car when it comes to the table.
func first_build(slot: int) -> Build:
	return Build.unpack(_kept[slot]) if _kept.has(slot) else Build.start(Net.players[slot].car)


## A car is on the table from now on, with whoever drives it. On every machine.
func seat(slot: int, at: Transform3D) -> void:
	var p: Net.Player = Net.players.get(slot)
	if p == null or phase == P.IDLE or Game.cars.all.has(slot):
		return
	var c := Game.cars.spawn(slot, first_build(slot), at)
	_kept.erase(slot)
	earned[slot] = int(earned.get(slot, 0))
	spent[slot] = int(spent.get(slot, 0))
	if _pocket.has(slot):
		var had := _pocket[slot]
		_pocket.erase(slot)
		c.take_over(had)
		if int(had["wave"]) < wave:
			_new_wave(c)
	if fighting():
		Game.cars.make_room(c)
	if Net.owns_slot(slot):
		# The same shop all evening, or it would offer the same things all over again. Nor does it deal again for somebody
		# who has only been away for a moment.
		if not shops.has(slot):
			shops[slot] = Shop.new(slot, _seed + slot * 101 + 7)
		if phase == P.SHOP and shops[slot].visit < wave:
			_open_shop(slot)
	if p.bot and multiplayer.is_server():
		var b := BotDriver.new()
		b.car = c
		c.add_child(b)
		bots.append(b)
	if slot == Net.my_slot:
		Game.driver.car = c
		Game.driver.cam = Game.cam
		Game.cam.follow(c)


## A car has left the table. If its driver has their hands free they get it back into them and put it down again, the way
## it came to the table in the first place. Otherwise somebody else does it for them (Cars._fetch_fallen).
func can_pick_up(c: Car) -> bool:
	return by_hand() and c.alive and Game.driver.active and phase in [P.INTRO, P.WAVE, P.SHOP, P.BOSS] and not (Game.boss and Game.boss.dead)


## Mine is on the floor.
func pick_up(c: Car) -> void:
	c.hp = maxf(1.0, c.hp - c.max_hp() * Cars.FALL_COST)
	var had := c.left_over()
	had["wave"] = wave
	_pocket[c.slot] = had
	Sfx.dale("left_table", 2, 12.0)
	_picked_up.rpc(c.slot, c.global_position, Net.now() + PICK_SECS, c.build.pack())


@rpc("any_peer", "call_local", "reliable")
func _picked_up(slot: int, at: Vector3, t: float, pack: Dictionary) -> void:
	if not Game.cars._from_owner(slot) or not Game.cars.all.has(slot) or not at.is_finite() or phase in [P.IDLE, P.PLACE, P.CHANGE, P.OVER]:
		return
	_kept[slot] = pack
	if slot == Net.my_slot:
		Game.driver.car = null
		Game.cam.target = null
	Game.cars.remove(slot)
	if slot == Net.my_slot:
		Game.main.to_placing()
	Game.placing.begin([slot] as Array[int], t, at)


## Everybody picks their car up again: the world under it is about to go. What is bolted on stays on.
func take_cars_off() -> void:
	for s: int in Game.cars.builds:
		_kept[s] = Game.cars.builds[s].pack()
	Game.driver.car = null
	Game.cam.target = null
	bots.clear()
	Game.cars.clear()
	for s: int in _kept:
		if Net.players.has(s):
			Game.crew.park(s, str(_kept[s]["c"]), Net.players[s].worn, first_build(s))
	Game.crew.rest_all("arms_folded")


## Host: tell somebody who joined in the middle what is going on.
func catch_up(peer: int, slot: int) -> void:
	var coat: Dictionary = _coats.get(Net.players[slot].ticket, {})
	_coats.erase(Net.players[slot].ticket)
	if not coat.is_empty():
		Net.players[slot].car = str(coat["build"]["c"])
		Net.tell_lobby()
	var order: Array[int] = []
	for s: int in Net.players:
		order.append(s)
	order.sort()
	var packs := {}
	for s: int in Game.cars.builds:
		packs[s] = Game.cars.builds[s].pack()
	# Somebody who sits down late gets what the others have made so far, less a bit for the free time.
	var rich := 0
	for s: int in earned:
		if s != slot:
			rich = maxi(rich, int(earned[s]))
	earned[slot] = int(rich * 0.85)
	spent[slot] = 0
	if not coat.is_empty():
		earned[slot] = coat["earned"]
		spent[slot] = coat["spent"]
		crates[slot] = coat["crates"]
		boxes[slot] = coat["boxes"]
	_dirty = true
	_late.rpc_id(peer, act, order, [phase, stage, wave, starts, ends, spares, won, began, dustin.pack() if dustin else [], Game.horde.hp_scale, _sting, boxes, crates, Game.horde.big_scale], earned, spent, packs, _kept)
	if Game.boss and phase != P.CHANGE:
		# On the same channel as what follows, so that it cannot overtake. While the table changes the one who lies on it here is still the
		# last one, and over there the next one stands already: what has become of the first is none of his business.
		Game.boss.catch_up(peer)
	Game.loot.catch_up(peer)
	_seat_late.rpc(slot, Net.now() + Placing.SECS, coat.get("build", {}))
	spoils.catch_up(peer)
	Game.fight.catch_up(peer)


## Host: a bot that was asked to join in the middle.
func seat_bot(slot: int) -> void:
	var rich := 0
	for s: int in earned:
		rich = maxi(rich, int(earned[s]))
	_seat_late.rpc(slot, Net.now() + Placing.SECS, {})
	earned[slot] = int(rich * 0.85)
	spent[slot] = 0
	_dirty = true


@rpc("authority", "call_remote", "reliable")
func _late(act_: int, order: Array[int], where: Array, earned_: Dictionary[int, int], spent_: Dictionary[int, int], packs: Dictionary, kept: Dictionary) -> void:
	if not Net.active:
		await Net.joined
	_begin(act_, [] as Array[int], randi())
	board.ask()
	for s: int in kept:
		_kept[s] = kept[s]
	# Whoever has a build has a car. The others still hold theirs in their hands.
	var held: Array[int] = []
	for i in order.size():
		var s := order[i]
		if packs.has(s):
			seat(s, _start_line(i, order.size()))
			Game.cars._build(s, packs[s])
		elif s != Net.my_slot:
			held.append(s)
	if int(where[0]) != P.CHANGE:
		Game.placing.begin(held, float(where[4]) if int(where[0]) == P.PLACE else Net.now() + Placing.SECS)
	earned = earned_
	spent = spent_
	stage = int(where[1])
	_sat_down = stage
	spares = int(where[5])
	won = bool(where[6])
	began = float(where[7])
	_set_phase(int(where[0]), int(where[2]), float(where[3]), float(where[4]), where[8] as Array)
	Game.horde.hp_scale = float(where[9])           # This wave was made for those who were there when it began.
	Game.horde.big_scale = float(where[13])
	_sting = float(where[10])
	Game.horde.dmg_scale = _sting
	for s: int in where[11]:
		boxes[s] = int(where[11][s])
	for s: int in where[12]:
		crates[s] = int(where[12][s])
	if phase == P.CHANGE:
		Game.change.join(act)


## Somebody sat down in the middle of it: they put their car down like everybody did, while the rest goes on.
@rpc("authority", "call_local", "reliable")
func _seat_late(slot: int, t: float, had: Dictionary) -> void:
	if Game.cars.all.has(slot):
		return
	if not had.is_empty():
		_kept[slot] = had
	if phase == P.CHANGE:
		return                                  # Everybody gets their car into their hand in a moment, and so do they.
	if by_hand() and phase in [P.PLACE, P.INTRO, P.WAVE, P.SHOP, P.BOSS]:
		Game.placing.begin([slot] as Array[int], maxf(t, ends if phase == P.PLACE else 0.0))
	else:
		seat(slot, _start_line(slot, Net.MAX_PLAYERS))
		if slot == Net.my_slot:
			Game.main.to_table()


# --- Phases ----------------------------------------------------------------------------------------------------------------------------

func _go(p: P, w: int, secs: float) -> void:
	_phase.rpc(p, w, Net.now(), Net.now() + secs)


@rpc("authority", "call_local", "reliable")
func _phase(p: int, w: int, t0: float, t1: float) -> void:
	_set_phase(p, w, t0, t1)


func _set_phase(p: int, w: int, t0: float, t1: float, music_state: Array = []) -> void:
	_stop_dustin()
	phase = p as P
	wave = w
	ready_slots.clear()
	starts = t0
	ends = t1
	rush.stop()
	if phase != P.SPOILS:
		spoils.close_up()
	var host := multiplayer.is_server()
	if phase in [P.WAVE, P.BOSS]:
		Director.tune(wave, Net.players.size())
		_sting = Game.horde.dmg_scale
		_pace = Game.horde.pace
	else:
		Game.horde.calm = true
	match phase:
		P.INTRO:
			if not Game.placing.mine():
				Sfx.ui("countdown_go", -4.0)
		P.WAVE:
			reached = stage * Career.STEPS + in_act()
			Sfx.ui("wave_start")
			Sfx.music("act%d" % (act + 1))
			Sfx.dale("wave_start" if in_act() < WAVES - 1 else "wave_last", 1, 5.0)
			Game.stunts.new_wave()
			if host:
				director.begin(act, wave, mini(in_act(), 3), Net.players.size())
			for s: int in shops:
				var c := Game.cars.get_car(s)
				if c:
					_new_wave(c)
		P.SHOP:
			_book()
			Sfx.ui("wave_clear")
			Sfx.dale("wave_clear", 1, 5.0)
			Sfx.music("shop", 2.5)
			_everybody_up(host)
			if host:
				Game.loot.gather()
			if Game.arena.map:
				Game.arena.map.tidy()
			_open_shops()
		P.RISE:
			reached = stage * Career.STEPS + WAVES
			_book()
			Sfx.music("", 1.2)
			_everybody_up(host)
			if Game.boss:
				Game.boss.wake(t0)
		P.BOSS:
			if Content.ACTS[act]["boss"] == "dustin" and DustinScore.available():
				dustin = DustinScore.new()
				dustin.begin(t0, Net.now(), music_state)
			elif Game.boss == null or not Game.boss.has_a_score():
				Sfx.music("boss%d" % (act + 1), 0.6)
			if host:
				director.begin_boss(act, wave, Net.players.size())
			if Game.boss:
				Game.boss.fight()
		P.SPOILS:
			if host:
				Game.horde.calm = true
				Game.horde.wipe()
				Game.loot.gather()
				spoils.roll()
			_everybody_up(host)
			Game.arena.prepare(next_act())
		P.CHANGE:
			Sfx.music("", 2.0)
			Sfx.dale("transition", 2, 5.0)
			_dead_t = 0.0
		P.OVER:
			lasted = Net.now() - began
			boss_left = Game.boss.share() if not won and reached % Career.STEPS == WAVES and Game.boss else -1.0
			_book()
			if won and not _beaten and counts():
				_beaten = true
				var b := build_of(Net.my_slot)
				Career.beaten(Difficulty.at().id, lasted, b.car if b else "", Net.humans())
				if Game.room:
					Game.room.trophies.refresh()
			_tell("won" if won else "lost")
			Sfx.music("victory" if won else "defeat")
			if won:
				Sfx.dale(_line(["won_" + Difficulty.at().id, "victory"]), 3, 5.0)
			elif boss_left >= 0.0 and boss_left < 0.15:
				Sfx.dale(_line(["lost_close", "defeat"]), 3, 5.0)
			else:
				Sfx.dale(_line(["further", "defeat"] if best_before >= 0 and reached > best_before else ["defeat"]), 3, 5.0)
			Game.horde.calm = true
			# What the table will have to show next, whatever they decide now. Nobody is driving, so it may take its time out of
			# every picture: whoever wants to go again at once should not have to wait for it.
			Game.arena.prepare(next_act() if won else 0, 12.0)
	if phase in [P.RISE, P.SPOILS, P.OVER]:
		Game.placing.hurry()
	phase_changed.emit(phase)


## What a car gets back when the next wave begins.
func _new_wave(c: Car) -> void:
	if c.build.fx("wave_heal") > 0.0:
		Game.cars.heal(c.slot, c.max_hp() * c.build.fx("wave_heal"))
	c.airbags = 0


## The first of these that Dale has something to say about.
static func _line(events: Array) -> String:
	for e: String in events:
		if Sfx._voice_defs.has(e):
			return e
	return events[-1]


## What is done here goes into the book: not under house rules, and not for somebody who only came for the end of it.
func counts() -> bool:
	return HouseRules.in_words() == "" and _sat_down == 0


## What it says when somebody has got all the way. That depends on which way it was.
func won_title() -> Array[String]:
	match Difficulty.now:
		Difficulty.NORM:
			return ["NOT DEAD", "One in twenty. Dale has lost money on this."]
		Difficulty.WORSE:
			return ["NO REFUNDS NEEDED", "Dale has checked the batteries. Twice."]
	return ["STILL RUNNING", "Nobody had money on that."]


## In the book: that there was a run, and how far it has got. Not before its second wave, or its end: until then somebody may just
## have changed their mind about the car.
func _book() -> void:
	if HouseRules.in_words() != "" or (not _booked and reached == 0 and phase not in [P.SHOP, P.OVER]):
		return
	if not _booked:
		_booked = true
		Career.begun(Difficulty.at().id)
	Career.reached(Difficulty.at().id, reached)
	Profile.save()


## One line about it for whoever wants to know how hard it is.
func _tell(how: String) -> void:
	if _told or reached == 0 and how == "left":
		return
	_told = true
	var me: Score = scores.get(Net.my_slot)
	var b := build_of(Net.my_slot)
	Profile.stat("kills", me.kills if me else 0)
	Profile.stat("earned", int(earned.get(Net.my_slot, 0)))
	Profile.stat("seconds", roundi(Net.now() - began))
	Profile.save()
	Career.write_down({"when": Time.get_datetime_string_from_system(), "version": App.version, "level": Difficulty.at().id, "rules": HouseRules.in_words(),
		"people": Net.humans(), "bots": Net.players.size() - Net.humans(), "car": b.car if b else "", "came": _sat_down, "how": how, "reached": reached, "boss": snappedf(boss_left, 0.01),
		"secs": roundi(Net.now() - began), "kills": me.kills if me else 0, "falls": _falls, "by": cause, "lost_to": pain.duplicate(), "money": int(earned.get(Net.my_slot, 0))})


## Host: whoever is lying about gets put back on their wheels.
func _everybody_up(host: bool) -> void:
	if not host:
		return
	Game.horde.calm = true
	Game.horde.wipe()
	for s: int in Game.cars.all:
		if not Game.cars.all[s].alive:
			Game.cars.revive(s, Difficulty.at().revive_hp)


## Every car this machine looks after gets its own counter.
func _open_shops() -> void:
	for s: int in shops:
		if Game.cars.builds.has(s):
			_open_shop(s)


## Bots get theirs over with at once.
func _open_shop(s: int) -> void:
	var b := Game.cars.builds[s]
	if b.fx("interest") > 0.0:
		var got := mini(int(money_of(s) * b.fx("interest")), 150 * b.count("accounting"))
		if got > 0:
			spend(s, -got)
			if s == Net.my_slot and Game.hud:
				Game.hud.note("Interest: $%d" % got)
	shops[s].open()
	if Net.players.has(s) and Net.players[s].bot:
		get_tree().create_timer(SHOP_OPENS + randf_range(0.5, 3.0), false).timeout.connect(func() -> void:
			if phase == P.SHOP and shops.has(s) and Game.cars.builds.has(s):
				shops[s].shop_like_a_bot())


func _stop_dustin() -> void:
	if dustin:
		dustin = null
		Sfx.music("", 0.4)


@rpc("authority", "call_local", "reliable")
func _dustin_phase(target: int, at: float) -> void:
	if dustin:
		dustin.queue(target, at)


func _physics_process(dt: float) -> void:
	if phase == P.IDLE:
		return
	if dustin and Game.boss:
		if Game.boss.dead:
			_stop_dustin()
		else:
			var now := Net.now()
			dustin.tick(now)
			if multiplayer.is_server():
				var target := dustin.request(Game.boss.share(), now)
				if target:
					_dustin_phase.rpc(target, dustin.downbeat(now))
	if _streak_t > 0.0:
		_streak_t -= dt
		if _streak_t <= 0.0:
			_streak = 0
	nerve.watch(dt)
	habits.watch()
	_ring_the_bell()
	if not multiplayer.is_server():
		return
	_purse_t -= dt
	if _dirty and _purse_t <= 0.0:
		_purse_t = 0.2
		_dirty = false
		_purses.rpc(earned)
	if phase == P.OVER:
		return
	if phase == P.PLACE:
		# Everybody has let go: here we go. Nobody holds the others up for long.
		if (Game.placing.waiting() == 0 and not Game.cars.all.is_empty()) or over_by() > 4.0:
			_go(P.INTRO, wave, INTRO_SECS)
		return
	if phase == P.CHANGE:
		if Game.change.finished():
			var order: Array[int] = []
			for s: int in Net.players:
				order.append(s)
			order.sort()
			_hands.rpc(order, Net.now(), Net.now() + Placing.SECS)
		return
	if after_the_bell():
		# The clock has never killed anybody.
		if director.finish(dt, over_by()):
			_next()
	else:
		if phase == P.WAVE:
			director.run(dt, clampf((Net.now() - starts) / maxf(ends - starts, 1.0), 0.0, 1.0))
		elif phase == P.BOSS:
			director.run(dt, 0.5)
		if left() <= 0.0:
			_next()
	# Everybody down at once: that was it. Unless the boss has gone first, then nobody can take that away any more. And as
	# long as somebody has their car in their hand there is still hope.
	if fighting() and not (Game.boss and Game.boss.dead) and not Game.cars.all.is_empty() and Game.cars.alive_cars().is_empty() and Game.placing.waiting() == 0:
		_dead_t += dt
		if spares > 0 and _dead_t > 2.6:
			_dead_t = 0.0
			_use_spares.rpc()
			for s: int in Game.cars.all:
				Game.cars.revive(s, 0.6)
			dale("car_down_solo")
		elif spares <= 0 and _dead_t > 2.2:
			_go(P.OVER, wave, 0.0)
	else:
		_dead_t = 0.0


## Every machine for itself, off the same clock: the bell, and then how much worse they have got since.
func _ring_the_bell() -> void:
	if not after_the_bell():
		_rung = false
		return
	if not _rung:
		_rung = true
		if Game.horde.count() > 0:
			Sfx.ui("after_the_bell" if Sfx.has("after_the_bell") else "posse_horn", -2.0)
			Sfx.dale("after_the_bell", 1, 30.0)
			if Game.hud:
				Game.hud.title("TIME'S UP", "Nobody goes home. The shop opens when the last one is dead.", Look.RED)
	Game.horde.dmg_scale = _sting * Director.rage(over_by())
	Game.horde.pace = _pace * Director.haste(over_by())


@rpc("authority", "call_local", "reliable")
func _use_spares() -> void:
	spares -= 1
	if Game.hud:
		var alone := "That was the spare battery." if spares <= 0 else "A spare battery. There is one more."
		var table := "Spare batteries for everybody. " + ("There are no more." if spares <= 0 else "One more set after this.")
		Game.hud.note(alone if Net.players.size() == 1 else table, Color(0.7, 1.0, 0.3))


## Host: what comes after what.
func _next() -> void:
	match phase:
		P.INTRO:
			_go(P.WAVE, wave, _wave_secs())
		P.WAVE:
			var alone := Net.humans() < 2
			_go(P.SHOP, wave, NO_CLOCK if alone else Content.SHOP_SECS[mini(in_act(), 3)] + SHOP_OPENS)
		P.SHOP:
			if in_act() < WAVES - 1:
				wave += 1
				_go(P.WAVE, wave, _wave_secs())
			elif Game.boss and Content.BOSSES_FIGHT:
				_go(P.RISE, wave, Game.boss.wake_secs())
			else:
				_go(P.SPOILS, wave, NO_CLOCK)
		P.RISE:
			_go(P.BOSS, wave, NO_CLOCK)


## Host: the big one is down.
func boss_died() -> void:
	if phase == P.BOSS:
		_go(P.SPOILS, wave, NO_CLOCK)


## Which act the table shows after this one. After the last of them it starts again.
func next_act() -> int:
	return (act + 1) % Content.ACTS_BUILT


## Host: everybody has their share. That was the act. After the last one there are results, after the others the next one.
func act_done() -> void:
	if act + 1 < Content.ACTS_BUILT:
		_on_we_go.rpc(act + 1, stage + 1, Net.now())
		return
	_won.rpc()
	_go(P.OVER, wave, 0.0)


@rpc("authority", "call_local", "reliable")
func _won() -> void:
	won = true


## Host: everybody back to the lobby, to pick other cars. Works from the results and in the middle of a run.
func to_lobby() -> void:
	if multiplayer.is_server() and phase != P.IDLE:
		for s: int in Net.players:
			Net.players[s].ready = Net.players[s].bot
		_to_lobby.rpc()
		Net.tell_lobby()


@rpc("authority", "call_local", "reliable")
func _to_lobby() -> void:
	Game.main.go_lobby()


## A guest would like that too. Only the host can do it, so the host is told.
func ask_for_lobby() -> void:
	_asked_for_lobby.rpc_id(1, Net.my_slot)


@rpc("any_peer", "call_remote", "reliable")
func _asked_for_lobby(slot: int) -> void:
	if Net.players.has(slot) and Net.players[slot].peer == multiplayer.get_remote_sender_id():
		Game.main.menu.wants_lobby(slot)


## Host: nobody wants to go home. The next act, or the same table again with worse manners.
func go_on() -> void:
	if phase == P.OVER and won and multiplayer.is_server():
		_on_we_go.rpc(next_act(), stage + 1, Net.now())


## The table changes into another act. Cars come off it and are put down again once the next one stands.
@rpc("authority", "call_local", "reliable")
func _on_we_go(act_: int, stage_: int, t0: float) -> void:
	act = act_
	stage = stage_
	won = false
	spares = Difficulty.spares()
	_dead_t = 0.0
	Game.fight.wipe()
	Game.main.menu.close()
	if by_hand():
		_set_phase(P.CHANGE, stage * WAVES, t0, t0 + NO_CLOCK)
		Game.change.begin(act, t0)
		return
	take_cars_off()
	Game.arena.open(act)
	Game.loot.lay_out(Game.arena.map.data)
	_set_phase(P.INTRO, stage * WAVES, t0, t0 + INTRO_SECS)
	var order := _kept.keys()
	for i in order.size():
		seat(order[i], _start_line(i, order.size()))
	Game.main.to_table()
	Sfx.music("act%d" % (act + 1))
	Sfx.dale("act%d_start" % (act + 1), 2, 5.0)


## The next world stands: everybody has their car in their hand again.
@rpc("authority", "call_local", "reliable")
func _hands(order: Array[int], t0: float, t1: float) -> void:
	Game.change.stop()
	_set_phase(P.PLACE, wave, t0, t1)
	Game.main.to_placing()
	Game.placing.begin(order, ends)


## "Get on with it." Once every person has said so, the break is cut short.
func say_ready() -> void:
	if phase in [P.INTRO, P.SHOP, P.RISE] and not ready_slots.has(Net.my_slot):
		_im_ready.rpc(Net.my_slot)


@rpc("any_peer", "call_local", "reliable")
func _im_ready(slot: int) -> void:
	var from := multiplayer.get_remote_sender_id()
	if not Net.players.has(slot) or (from != 0 and Net.players[slot].peer != from) or phase not in [P.INTRO, P.SHOP, P.RISE]:
		return
	ready_slots[slot] = true
	Sfx.ui("lock", -4.0)
	_all_ready()


func _all_ready() -> void:
	if not multiplayer.is_server() or phase not in [P.INTRO, P.SHOP, P.RISE] or ready_slots.is_empty():
		return
	for s: int in Net.players:
		if not Net.players[s].bot and not ready_slots.has(s):
			return
	var secs := 0.4 if phase == P.RISE else 1.0
	if left() > secs:
		_hurry.rpc(Net.now() + secs)


@rpc("authority", "call_local", "reliable")
func _hurry(t: float) -> void:
	ends = t


func _wave_secs() -> float:
	return Content.WAVE_SECS[clampi(in_act(), 0, Content.WAVE_SECS.size() - 1)]


# --- Money and glory ------------------------------------------------------------------------------------------------------------------------

## Host: a coin was picked up. Everybody gets all of it.
func income(value: int, _slot: int) -> void:
	for s: int in Net.players:
		var b := build_of(s)
		if b:
			earned[s] = int(earned.get(s, 0)) + _whole(value * b.cash)
	_dirty = true
	money_changed.emit(-1)


## Host: money for the whole table that nobody had to pick up.
func bonus(value: int) -> void:
	for s: int in Net.players:
		if build_of(s):
			earned[s] = int(earned.get(s, 0)) + value
	_dirty = true
	money_changed.emit(-1)


## Host: money for one person, or from them.
func tip(slot: int, value: int) -> void:
	earned[slot] = int(earned.get(slot, 0)) + value
	_dirty = true
	money_changed.emit(slot)


## Rounds so that it comes out right on average: small coins and small bonuses still add up.
static func _whole(v: float) -> int:
	return int(v) + (1 if randf() < v - int(v) else 0)


@rpc("authority", "call_remote", "reliable", 6)
func _purses(e: Dictionary[int, int]) -> void:
	earned = e
	money_changed.emit(-1)


## What a kill is worth compared with what stands in the table of enemies, for one to eight people. More people means more
## enemies and everybody is paid for all of them, so each one is worth less. What they meet can take more as well, so a table
## earns a little more each than somebody alone: two a tenth, four a third.
const PAY: Array[float] = [0.80, 0.56, 0.43, 0.33, 0.29, 0.265, 0.245, 0.23]


static func share_of(people: int) -> float:
	return PAY[clampi(people, 1, PAY.size()) - 1]


func _on_died(f: Foe, slot: int, flags: int) -> void:
	if slot >= 0:
		var c := Game.cars.get_car(slot)
		if c and c.mine:
			Perks.killed(c, f, flags)
		habits.on_died(slot)
		if slot == Net.my_slot:
			_streak += 1
			_streak_t = ScoreBoard.STREAK
			if Game.hud:
				Game.hud.killed(f, flags, _streak)
			if _streak == 14:
				Sfx.dale("kill_streak", 1, 45.0)
			elif flags & Foe.RAM and randf() < 0.05:
				Sfx.dale("roadkill", 1, 40.0)
	if f.def.brain == "burrow":
		Sfx.dale("worm_dead", 1, 60.0)
	elif f.def.brain == "rat" and slot >= 0:
		Sfx.dale("rat_dead", 1, 60.0)
	if multiplayer.is_server() and slot != -1 and fighting():
		var level := Difficulty.at()
		var worth := f.def.cash * (3.0 if f.elite and not f.def.elite else 1.0) * share_of(Net.players.size()) * (0.5 if phase == P.BOSS else 1.0) * level.cash
		var by: Build = Game.cars.builds.get(slot)
		if by:
			if by.fx("rent") > 0.0:
				worth += by.fx("rent") * _rent(slot)
			if f.elite and by.car == "repo":
				worth *= Habits.BAILIFF
			if flags & Foe.HALVED:
				worth *= 2.0
		var cash := _whole(worth)
		if cash > 0:
			Game.loot.spill(f.pos + Vector3.UP * 0.8, cash, 1 + cash / Loot.PER_COIN)
		# Three or four an act. They are for nothing, and everybody gets one: more of them, and the shop is only for show.
		if f.elite and randf() < (0.35 if f.def.elite else 0.12):
			Game.loot.drop(Loot.Kind.CRATE, f.pos + Vector3.UP * 1.5)
		if randf() < (0.35 if f.elite else 0.016):
			Game.loot.drop(Loot.Kind.AA, f.pos + Vector3.UP)
		# Nobody gets one for being in trouble.
		if randf() < (0.25 if f.elite else 0.007) * level.medkits:
			Game.loot.drop(Loot.Kind.HEAL, f.pos + Vector3.UP)


## The Rent Book: what the next tenant owes.
func _rent(slot: int) -> float:
	_rents[slot] = int(_rents.get(slot, 0)) + 1
	return 1.0 + floorf(_rents[slot] / 25.0)


func _on_down(slot: int, by: String) -> void:
	if slot == Net.my_slot:
		cause = by
		_falls += 1
	if Net.players.size() > 1:
		var up := Game.cars.alive_cars().size()
		Sfx.dale("last_standing" if up == 1 else "car_down", 2, 8.0)


func _on_back(_slot: int) -> void:
	if phase == P.WAVE and Net.players.size() > 1:
		Sfx.dale("revive", 1, 12.0)


## Host: everybody hears Dale say the same kind of thing.
func dale(event: String) -> void:
	_dale.rpc(event)


@rpc("authority", "call_local", "unreliable", 6)
func _dale(event: String) -> void:
	Sfx.dale(event, 2, 10.0)
