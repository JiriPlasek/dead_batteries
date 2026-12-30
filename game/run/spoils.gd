class_name Spoils
extends Node
## What a boss leaves behind. Everybody points at one thing; what more than one person wants has to be settled.
## The host rolls the prizes and has the last word, everybody sees everybody's finger.

signal changed

enum S { NONE, PARTY, VOTE, SETTLE }

const PARTY_SECS := 5.0
const VOTE_SECS := 26.0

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
var _rng := RandomNumberGenerator.new()
var _bots: Dictionary[int, float] = {}


func clear() -> void:
	state = S.NONE
	prizes.clear()
	votes.clear()
	sure.clear()
	got.clear()
	_bots.clear()


func left() -> float:
	return maxf(0.0, until - Net.now())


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
	_lay_out.rpc(out, Net.now() + PARTY_SECS)


@rpc("authority", "call_local", "reliable")
func _lay_out(list: Array[Array], t: float) -> void:
	clear()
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
				_settle()
		S.SETTLE:
			if left() <= 0.0:
				state = S.NONE
				Game.run.act_done()


func _settle() -> void:
	var list: Array[Array] = []
	var happy := {}
	var clash := false
	for i in prizes.size():
		var who: Array[int] = []
		for s: int in votes:
			if votes[s] == i and Net.players.has(s):
				who.append(s)
		who.sort()
		var w := who[_rng.randi() % who.size()] if not who.is_empty() else -1
		if w >= 0:
			happy[w] = true
		clash = clash or who.size() > 1
		list.append([w, who])
	var sorry := {}
	for s: int in Net.players:
		if not happy.has(s) and Game.cars.builds.has(s):
			sorry[s] = Shop.roll_item(_rng, 1.5 + Game.run.stage, Game.cars.builds[s], Content.Rarity.RARE)
	_result.rpc(list, sorry, Net.now() + (8.0 if clash else 4.5))


@rpc("authority", "call_local", "reliable")
func _result(list: Array[Array], sorry: Dictionary, t: float) -> void:
	state = S.SETTLE
	until = t
	for i in mini(list.size(), prizes.size()):
		prizes[i].winner = int(list[i][0])
		prizes[i].rivals.assign(list[i][1])
		if prizes[i].winner >= 0:
			got[prizes[i].winner] = [prizes[i].kind, prizes[i].id, false]
	for s: int in sorry:
		if Content.items.has(str(sorry[s])):
			got[s] = ["item", str(sorry[s]), true]
	for s: int in got:
		if Game.run.shops.has(s) and Game.cars.builds.has(s):
			Game.run.shops[s].force(str(got[s][0]), str(got[s][1]))
	changed.emit()
