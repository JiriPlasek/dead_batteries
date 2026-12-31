class_name Spoils
extends Node
## What a boss leaves behind. Everybody points at one thing; what more than one person wants has to be settled.
## The host rolls the prizes and has the last word, everybody sees everybody's finger.
## Whoever wins a gun and has no mount left for it says which one comes off, and the others wait for that.

signal changed

enum S { NONE, PARTY, VOTE, FIGHT, SETTLE }

const PARTY_SECS := 5.0
const VOTE_SECS := 26.0
const SWAP_SECS := 20.0                ## To say which gun comes off. Alone there is no clock.

class Prize:
	var kind := "item"
	var id := ""
	var winner := -1
	var rivals: Array[int] = []

var state := S.NONE
var prizes: Array[Prize] = []
var votes: Dictionary[int, int] = {}
var sure: Dictionary[int, bool] = {}
var got: Dictionary[int, Array] = {}   ## What each person goes home with: kind, id, whether it is a consolation.
var until := 0.0
var dale := -1                         ## Alone with Dale: this is the one he would like himself.
var fought := false                    ## It has been settled by hand.
var thinking: Array[int] = []          ## Who still has to say which gun comes off.
var swap := ""                         ## The gun I have won and have no mount for.
var swap_until := INF
var _rng := RandomNumberGenerator.new()
var _bots: Dictionary[int, float] = {}


func clear() -> void:
	state = S.NONE
	prizes.clear()
	votes.clear()
	sure.clear()
	got.clear()
	_bots.clear()
	dale = -1
	fought = false
	thinking.clear()
	swap = ""


func left() -> float:
	return maxf(0.0, until - Net.now())


## Who points at prize `i`, Dale among them.
func wanting(i: int) -> Array[int]:
	var who: Array[int] = []
	for s: int in votes:
		if votes[s] == i and Net.players.has(s):
			who.append(s)
	who.sort()
	if dale == i:
		who.append(Fight.DALE)
	return who


## The host's house, the host's rules.
static func fists() -> bool:
	return int(Settings.num("game/loot_rows")) == 0


# --- Host -------------------------------------------------------------------------------------------------------------

## One thing fewer than there are people, but never fewer than three or more than six.
func roll() -> void:
	_rng.randomize()
	var n := clampi(Net.players.size() - 1, 3, 6)
	var out: Array[Array] = []
	var trophies: Array = (Content.TROPHIES[Game.run.act] as Array).filter(func(id: String) -> bool: return not Perks.LATER.has(id))
	trophies.shuffle()
	for id: String in trophies.slice(0, 2 if n < 5 else 3):
		out.append(["item", id])
	var guns := Content.gun_ids(Content.Rarity.LEGENDARY).filter(func(id: String) -> bool: return GunModel.exists(id))
	guns.shuffle()
	var items := Content.item_ids(Content.Rarity.LEGENDARY).filter(func(id: String) -> bool: return not Perks.LATER.has(id))
	items.shuffle()
	var gun_first := _rng.randf() < 0.6
	while out.size() < n:
		var pool := guns if gun_first else items
		gun_first = not gun_first
		if pool.is_empty():
			out.append(["item", Shop.roll_item(_rng, 4.0, Build.start("repo"), Content.Rarity.EPIC)])
		else:
			out.append(["gun" if pool == guns else "item", pool.pop_back()])
	# Nobody else at the table to argue with? Dale has his eye on something, too. There is always something he does not want.
	var his := _rng.randi() % mini(2, out.size()) if Net.players.size() == 1 and fists() else -1
	_lay_out.rpc(out, his, Net.now() + PARTY_SECS)


@rpc("authority", "call_local", "reliable")
func _lay_out(list: Array[Array], his: int, t: float) -> void:
	clear()
	dale = his
	for x in list:
		var p := Prize.new()
		p.kind = str(x[0])
		p.id = str(x[1])
		if (p.kind == "gun" and Content.guns.has(p.id)) or (p.kind == "item" and Content.items.has(p.id)):
			prizes.append(p)
	state = S.PARTY
	until = t
	changed.emit()


@rpc("authority", "call_local", "reliable")
func _open_vote(t: float) -> void:
	state = S.VOTE
	until = t
	changed.emit()


## Point at something. Pointing again at the same thing means it.
func point_at(slot: int, i: int, really := false) -> void:
	if state == S.VOTE:
		_vote.rpc(slot, i, really)


@rpc("any_peer", "call_local", "reliable")
func _vote(slot: int, i: int, really: bool) -> void:
	var from := multiplayer.get_remote_sender_id()
	if state != S.VOTE or i < 0 or i >= prizes.size() or not Net.players.has(slot) or (from != 0 and Net.players[slot].peer != from):
		return
	if votes.get(slot, -1) != i:
		votes[slot] = i
		Sfx.ui("vote_clash" if votes.values().count(i) > 1 else "vote_cast")
	if really:
		sure[slot] = true
	else:
		sure.erase(slot)
	changed.emit()


func _physics_process(_dt: float) -> void:
	if swap != "" and Net.now() > swap_until:
		choose(Game.run.shops[Net.my_slot].least() if Game.run.shops.has(Net.my_slot) else -1)
	if state == S.NONE or not multiplayer.is_server() or Game.run.phase != Run.P.SPOILS:
		return
	match state:
		S.PARTY:
			if left() <= 0.0:
				_open_vote.rpc(Net.now() + (VOTE_SECS if Net.humans() > 1 else Run.NO_CLOCK))
				for s: int in Net.players:
					if Net.players[s].bot:
						_bots[s] = Net.now() + randf_range(1.5, 7.0)
		S.VOTE:
			for s: int in _bots:
				if Net.now() > _bots[s] and Net.players.has(s):
					# Bots look at what the others want. Most of the time they are polite about it.
					var pick := _rng.randi() % prizes.size()
					for t in 6:
						if votes.values().has(pick) and randf() < 0.75:
							pick = _rng.randi() % prizes.size()
					_vote.rpc(s, pick, true)
					_bots[s] = INF
			var all := true
			for s: int in Net.players:
				all = all and sure.has(s)
			if left() <= 0.0 or (all and not Net.players.is_empty()):
				_close()
		S.SETTLE:
			for s: int in thinking.duplicate():
				if not Net.players.has(s):
					thinking.erase(s)
			if left() <= 0.0 and (thinking.is_empty() or Net.now() > swap_until + 2.0):
				state = S.NONE
				Game.run.act_done()


## Host: the fingers are down. What more than one wants is settled by hand, or by a coin where the house prefers that.
func _close() -> void:
	var clash: Array[Array] = []
	for i in prizes.size():
		var who := wanting(i)
		if who.size() > 1:
			clash.append([i, who])
	if clash.is_empty() or not fists():
		_settle({})
	else:
		state = S.FIGHT
		Game.fight.call_out(clash)


## On every machine: they are getting up.
func to_blows() -> void:
	state = S.FIGHT
	changed.emit()


## Host: the fight has an answer for every prize there was a fight about.
func settled(winners: Dictionary) -> void:
	if state == S.FIGHT:
		_settle(winners)


func _settle(winners: Dictionary) -> void:
	var list: Array[Array] = []
	var happy := {}
	var clash := false
	for i in prizes.size():
		var who := wanting(i)
		var w := -1
		if winners.has(i):
			w = int(winners[i])
			if w != Fight.DALE and not Net.players.has(w):
				w = -1
		elif not who.is_empty():
			# Dale does not take what nobody has fought him for.
			var people := who.filter(func(s: int) -> bool: return s != Fight.DALE or who.size() > 1)
			w = people[_rng.randi() % people.size()] if not people.is_empty() else -1
		if w >= 0:
			happy[w] = true
		clash = clash or who.size() > 1
		list.append([w, who])
	var sorry := {}
	for s: int in Net.players:
		if not happy.has(s) and Game.cars.builds.has(s):
			sorry[s] = Shop.roll_item(_rng, 1.5 + Game.run.stage, Game.cars.builds[s], Content.Rarity.RARE)
	# Who has to make room for a gun first. Bots know by themselves.
	var full: Array[int] = []
	for i in prizes.size():
		var s := int(list[i][0])
		if prizes[i].kind == "gun" and Net.players.has(s) and not Net.players[s].bot and Game.cars.builds.has(s) and Game.cars.builds[s].slot_for_gun(prizes[i].id) < 0:
			full.append(s)
	var by_hand := not winners.is_empty()
	_result.rpc(list, sorry, full, by_hand, Net.now() + (8.0 if clash and not by_hand else 5.5))


@rpc("authority", "call_local", "reliable")
func _result(list: Array[Array], sorry: Dictionary, full: Array[int], by_hand: bool, t: float) -> void:
	state = S.SETTLE
	until = t
	fought = by_hand
	thinking = full
	swap_until = t + SWAP_SECS if Net.humans() > 1 else INF
	if by_hand:
		Game.fight.done()
	for i in mini(list.size(), prizes.size()):
		prizes[i].winner = int(list[i][0])
		prizes[i].rivals.assign(list[i][1])
		if prizes[i].winner >= 0 and prizes[i].winner != Fight.DALE:
			got[prizes[i].winner] = [prizes[i].kind, prizes[i].id, false]
	for s: int in sorry:
		if Content.items.has(str(sorry[s])):
			got[s] = ["item", str(sorry[s]), true]
	for s: int in got:
		if not Game.run.shops.has(s) or not Game.cars.builds.has(s):
			continue
		var kind := str(got[s][0])
		var id := str(got[s][1])
		if s == Net.my_slot and thinking.has(s) and Game.run.shops[s].place_for(id) < 0:
			swap = id
		else:
			Game.run.shops[s].squeeze_in(kind, id)
			if s == Net.my_slot and thinking.has(s):
				_made_up.rpc(s)
	changed.emit()


## I have won a gun and every mount is taken: this one makes room for it. -1: none of them, Dale buys the new one.
func choose(at: int) -> void:
	if swap == "":
		return
	var id := swap
	swap = ""
	var shop: Shop = Game.run.shops.get(Net.my_slot)
	if shop:
		if at >= 0:
			shop.give("gun", id, at)
		else:
			shop.cash_in("gun", id)
	_made_up.rpc(Net.my_slot)


@rpc("any_peer", "call_local", "reliable")
func _made_up(slot: int) -> void:
	var from := multiplayer.get_remote_sender_id()
	if Net.players.has(slot) and (from == 0 or Net.players[slot].peer == from):
		thinking.erase(slot)
		until = maxf(until, Net.now() + 1.8)       # Long enough to see what one has done.
		changed.emit()


## The evening goes on, whatever has been decided until now. Nobody loses what they have won.
func close_up() -> void:
	if swap != "":
		choose(Game.run.shops[Net.my_slot].least() if Game.run.shops.has(Net.my_slot) else -1)
	state = S.NONE


## Host: somebody has sat down in the middle of the sharing out.
func catch_up(peer: int) -> void:
	if state == S.NONE:
		return
	var list: Array[Array] = []
	for p in prizes:
		list.append([p.kind, p.id])
	_late.rpc_id(peer, list, dale, votes, sure, state, until)


@rpc("authority", "call_remote", "reliable")
func _late(list: Array[Array], his: int, votes_: Dictionary[int, int], sure_: Dictionary[int, bool], state_: int, t: float) -> void:
	_lay_out(list, his, t)
	votes = votes_
	sure = sure_
	state = state_ as S
	changed.emit()
