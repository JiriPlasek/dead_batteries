class_name Run
extends Node
## One evening at the table: waves, breaks, money, and how it ends. The host keeps the time, everybody else is told.

signal phase_changed(phase: int)
signal money_changed(slot: int)
signal ended(won: bool)

enum P { IDLE, INTRO, WAVE, BREAK, OVER }

const INTRO_SECS := 5.0
const BREAK_SECS := 14.0

class Score:
	var kills := 0
	var dmg := 0.0
	var downs := 0
	var revives := 0
	var best := 0                     ## Longest streak

var phase := P.IDLE
var act := 0
var wave := 0
var starts := 0.0
var ends := 0.0
var money: Dictionary[int, int] = {}
var earned: Dictionary[int, int] = {}
var scores: Dictionary[int, Score] = {}
var spares := 0                        ## Spare batteries, for people without friends.
var began := 0.0
var lasted := 0.0
var director := Director.new()
var bots: Array[BotDriver] = []
var _purse_t := 0.0
var ready_slots: Dictionary[int, bool] = {}
var _dirty := false
var _dead_t := 0.0
var _streak := 0
var _streak_t := 0.0
var _gift_rng := RandomNumberGenerator.new()


func _init() -> void:
	name = "Run"
	Game.run = self


func _ready() -> void:
	Game.horde.died.connect(_on_died)
	Game.horde.struck.connect(func(_f: Foe, d: float, _fl: int, slot: int) -> void:
		if slot >= 0:
			score(slot).dmg += d)
	Game.cars.went_down.connect(_on_down)
	Game.cars.came_back.connect(_on_back)
	Net.player_left.connect(func(slot: int, _who: String) -> void:
		if phase != P.IDLE:
			Game.cars.remove(slot))


## Back to nobody at the table.
func stop() -> void:
	phase = P.IDLE
	bots.clear()
	ready_slots.clear()
	Game.driver.car = null
	Game.cam.target = null
	Game.cars.clear()
	Game.horde.clear()
	Game.shots.clear()
	Game.loot.clear()
	phase_changed.emit(phase)


func playing() -> bool:
	return phase == P.WAVE or phase == P.BREAK or phase == P.INTRO


func score(slot: int) -> Score:
	if not scores.has(slot):
		scores[slot] = Score.new()
	return scores[slot]


func money_of(slot: int) -> int:
	return money.get(slot, 0)


func left() -> float:
	return maxf(0.0, ends - Net.now())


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
	wave = 0
	money.clear()
	earned.clear()
	scores.clear()
	bots.clear()
	_dead_t = 0.0
	director = Director.new()
	director.rng.seed = seed_
	_gift_rng.seed = seed_ + 5
	Game.cars.clear()
	Game.arena.open(act)
	Game.loot.lay_out(Game.arena.map.data)
	spares = 1 if order.size() == 1 else 0
	for i in order.size():
		_seat(order[i], i, order.size())
	began = Net.now()
	_set_phase(P.INTRO, 0, Net.now(), Net.now() + INTRO_SECS)
	Game.main.on_table()
	Sfx.music("act%d" % (act + 1))
	Sfx.dale("act%d_start" % (act + 1), 2, 5.0)


func _seat(slot: int, i: int, n: int) -> void:
	var d := Game.arena.map.data
	var st: Array = d.layout["start"]
	var p: Net.Player = Net.players.get(slot)
	if p == null:
		return
	var row := i / 2
	var x := float(st[0]) + (3.2 if i % 2 == 0 else -3.2)
	var z := float(st[1]) + row * 7.0 - (n / 2) * 2.5
	var at := Vector3(x, d.height(x, z) + 1.2, z)
	var c := Game.cars.spawn(slot, Build.start(p.car), Transform3D(Basis(Vector3.UP, -PI * 0.5), at))
	money[slot] = 0
	earned[slot] = 0
	if p.bot and multiplayer.is_server():
		var b := BotDriver.new()
		b.car = c
		c.add_child(b)
		bots.append(b)
	if slot == Net.my_slot:
		Game.driver.car = c
		Game.driver.cam = Game.cam
		Game.cam.follow(c)
		Game.cam.current = true


## Host: tell somebody who joined in the middle what is going on.
func catch_up(peer: int, slot: int) -> void:
	var order: Array[int] = []
	for s: int in Net.players:
		order.append(s)
	order.sort()
	var packs := {}
	for s: int in Game.cars.builds:
		packs[s] = Game.cars.builds[s].pack()
	_late.rpc_id(peer, act, order, phase, wave, starts, ends, money, packs)
	_tally.rpc_id(peer, _pack_scores())
	Game.loot.catch_up(peer)
	_seat_late.rpc(slot)


@rpc("authority", "call_remote", "reliable")
func _late(act_: int, order: Array[int], phase_: int, wave_: int, starts_: float, ends_: float, money_: Dictionary[int, int], packs: Dictionary) -> void:
	if not Net.active:
		await Net.joined
	_begin(act_, order.filter(func(s: int) -> bool: return s != Net.my_slot), 1)
	for s: int in packs:
		if Game.cars.all.has(s):
			Game.cars._build(s, packs[s])
	money = money_
	_set_phase(phase_, wave_, starts_, ends_)


@rpc("authority", "call_local", "reliable")
func _seat_late(slot: int) -> void:
	if not Game.cars.all.has(slot):
		_seat(slot, slot, Net.MAX_PLAYERS)
		spares = 0


# --- Phases ----------------------------------------------------------------------------------------------------------------------------

func _go(p: P, w: int, secs: float) -> void:
	_phase.rpc(p, w, Net.now(), Net.now() + secs)


@rpc("authority", "call_local", "reliable")
func _phase(p: int, w: int, t0: float, t1: float) -> void:
	_set_phase(p, w, t0, t1)


func _set_phase(p: int, w: int, t0: float, t1: float) -> void:
	phase = p as P
	wave = w
	ready_slots.clear()
	starts = t0
	ends = t1
	match phase:
		P.WAVE:
			Sfx.ui("wave_start")
			Sfx.dale("wave_start" if wave % 4 != 3 else "wave_last", 1, 5.0)
			if multiplayer.is_server():
				director.begin(act, wave, mini(wave, 3), Net.players.size())
		P.BREAK:
			Sfx.ui("wave_clear")
			Sfx.dale("wave_clear", 1, 5.0)
			if multiplayer.is_server():
				Game.horde.calm = true
				Game.horde.wipe()
				Game.loot.gather()
				_gifts()
				for s: int in Game.cars.all:
					if not Game.cars.all[s].alive:
						Game.cars.revive(s, 0.6)
		P.OVER:
			lasted = Net.now() - began
			Sfx.music("defeat")
			Sfx.dale("defeat", 3, 5.0)
			Game.horde.calm = true
	phase_changed.emit(phase)


## Until the shop opens (next release) Dale throws things onto the table himself.
func _gifts() -> void:
	for s: int in Game.cars.builds:
		var b := Build.unpack(Game.cars.builds[s].pack())
		if wave % 2 == 0:
			var r := Content.roll_rarity(_gift_rng, 0.3 + wave * 0.35)
			var pool := Content.gun_ids(r).filter(func(id: String) -> bool: return GunModel.exists(id) and Content.guns[id].kind not in ["finger", "lens", "hole"] and b.slot_for_gun(id) >= 0)
			if pool.is_empty():
				pool = [b.guns[0].id]
			var id: String = pool[_gift_rng.randi() % pool.size()]
			var slot := b.slot_for_gun(id)
			if slot >= 0:
				b.add_gun(id, slot)
				_gift.rpc(s, "gun", id)
		else:
			var r := Content.roll_rarity(_gift_rng, 0.4 + wave * 0.3)
			var pool := Content.item_ids(r).filter(func(id: String) -> bool: return not Perks.LATER.has(id))
			if not pool.is_empty():
				var id: String = pool[_gift_rng.randi() % pool.size()]
				b.add_item(id)
				_gift.rpc(s, "item", id)
		Game.cars.builds[s] = b
		Game.cars.tell_build(s)


@rpc("authority", "call_local", "reliable", 6)
func _gift(slot: int, kind: String, id: String) -> void:
	if Game.hud:
		Game.hud.gift(slot, kind, id)


func _physics_process(dt: float) -> void:
	if phase == P.IDLE:
		return
	if _streak_t > 0.0:
		_streak_t -= dt
		if _streak_t <= 0.0:
			_streak = 0
	if not multiplayer.is_server():
		return
	_purse_t -= dt
	if _dirty and _purse_t <= 0.0:
		_purse_t = 0.2
		_dirty = false
		_purses.rpc(money, earned)
	if phase == P.OVER:
		return
	if phase == P.WAVE:
		director.run(dt, clampf((Net.now() - starts) / maxf(ends - starts, 1.0), 0.0, 1.0))
	if left() <= 0.0:
		match phase:
			P.INTRO:
				_go(P.WAVE, 0, _wave_secs(0))
			P.WAVE:
				_go(P.BREAK, wave, BREAK_SECS)
			P.BREAK:
				_go(P.WAVE, wave + 1, _wave_secs(wave + 1))
	# Everybody down at once: that was it.
	if playing() and not Game.cars.all.is_empty() and Game.cars.alive_cars().is_empty():
		_dead_t += dt
		if spares > 0 and _dead_t > 2.6:
			spares -= 1
			_dead_t = 0.0
			for s: int in Game.cars.all:
				Game.cars.revive(s, 0.6)
			dale("car_down_solo")
		elif spares <= 0 and _dead_t > 2.2:
			_tally.rpc(_pack_scores())
			_go(P.OVER, wave, 0.0)
	else:
		_dead_t = 0.0


## "Get on with it." Once every person has said so, the break is cut short.
func say_ready() -> void:
	if phase in [P.INTRO, P.BREAK] and not ready_slots.has(Net.my_slot):
		_im_ready.rpc(Net.my_slot)


@rpc("any_peer", "call_local", "reliable")
func _im_ready(slot: int) -> void:
	var from := multiplayer.get_remote_sender_id()
	if not Net.players.has(slot) or (from != 0 and Net.players[slot].peer != from) or phase not in [P.INTRO, P.BREAK]:
		return
	ready_slots[slot] = true
	Sfx.ui("lock", -4.0)
	if multiplayer.is_server() and ready_slots.size() >= Net.humans() and left() > 1.0:
		_hurry.rpc(Net.now() + 1.0)


@rpc("authority", "call_local", "reliable")
func _hurry(t: float) -> void:
	ends = t


func _pack_scores() -> Dictionary:
	var d := {}
	for s: int in scores:
		var q := scores[s]
		d[s] = [q.kills, q.dmg, q.downs, q.revives, q.best]
	return d


## The host counted everything; everybody else only saw their own part.
@rpc("authority", "call_remote", "reliable")
func _tally(d: Dictionary) -> void:
	for s: int in d:
		var a: Array = d[s]
		var q := score(s)
		q.kills = int(a[0])
		q.dmg = float(a[1])
		q.downs = int(a[2])
		q.revives = int(a[3])
		q.best = maxi(q.best, int(a[4]))


func _wave_secs(w: int) -> float:
	return Content.WAVE_SECS[mini(w, Content.WAVE_SECS.size() - 1)]


# --- Money and glory ------------------------------------------------------------------------------------------------------------------------

## Host: a coin was picked up. Everybody gets all of it.
func income(value: int, _slot: int) -> void:
	for s: int in Game.cars.builds:
		var got := roundi(value * Game.cars.builds[s].cash)
		money[s] = money.get(s, 0) + got
		earned[s] = earned.get(s, 0) + got
	_dirty = true


@rpc("authority", "call_remote", "reliable", 6)
func _purses(m: Dictionary[int, int], e: Dictionary[int, int]) -> void:
	money = m
	earned = e
	money_changed.emit(-1)


func _on_died(f: Foe, slot: int, flags: int) -> void:
	if slot >= 0:
		score(slot).kills += 1
		var c := Game.cars.get_car(slot)
		if c and c.mine:
			Perks.killed(c, f, flags)
		if slot == Net.my_slot:
			_streak += 1
			_streak_t = 2.2
			score(slot).best = maxi(score(slot).best, _streak)
			if Game.hud:
				Game.hud.killed(f, flags, _streak)
			if _streak == 14:
				Sfx.dale("kill_streak", 1, 45.0)
			elif flags & Foe.RAM and randf() < 0.05:
				Sfx.dale("roadkill", 1, 40.0)
	if multiplayer.is_server() and slot != -1 and phase == P.WAVE:
		var cash := f.def.cash * (3 if f.elite and not f.def.elite else 1)
		Game.loot.spill(f.pos + Vector3.UP * 0.8, cash, 1 + cash / 5)
		if randf() < 0.045 or f.elite:
			Game.loot.drop(Loot.Kind.AA, f.pos + Vector3.UP)
		if randf() < 0.02 or (f.elite and randf() < 0.6):
			Game.loot.drop(Loot.Kind.HEAL, f.pos + Vector3.UP)


func _on_down(slot: int, _cause: String) -> void:
	score(slot).downs += 1
	if Game.cars.all.size() > 1:
		var up := Game.cars.alive_cars().size()
		Sfx.dale("last_standing" if up == 1 else "car_down", 2, 8.0)


func _on_back(slot: int) -> void:
	var c := Game.cars.get_car(slot)
	if c and phase == P.WAVE:
		for o: Car in Game.cars.alive_cars():
			if o != c and o.global_position.distance_to(c.global_position) < Cars.REVIVE_REACH + 1.5:
				score(o.slot).revives += 1
	if phase == P.WAVE and Game.cars.all.size() > 1:
		Sfx.dale("revive", 1, 12.0)


## Host: everybody hears Dale say the same kind of thing.
func dale(event: String) -> void:
	_dale.rpc(event)


@rpc("authority", "call_local", "unreliable", 6)
func _dale(event: String) -> void:
	Sfx.dale(event, 2, 10.0)
