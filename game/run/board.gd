class_name ScoreBoard
extends Node
## Who is how good. The host counts and sends its sums a few times a second. Every screen, the host's own as well, shows the
## last sums that were sent and nothing else, so the same number stands on all of them.

signal counted                                   ## New sums are in.
signal crowned(now: int, before: int)            ## The bottle cap sits on another car. -1: nobody's.
signal paid(slot: int, what: int, points: int)   ## Somebody did something that is worth a word.
signal wave_over(best: Best)
signal judged(v: Verdict)

## What makes points. It is written under the table for everybody to read.
const PER_DAMAGE := 0.1                ## What it took. What goes into somebody who is dead already is worth nothing.
const PER_SIZE := 5.0                  ## A kill, times how big it was: 1 for a Shambler, 22 for a Sheriff.
const HELP := 400
const FIST := 600
const SKULL := 100                     ## Per skull on the board of a jump, for whoever does it first in a wave.
const DOWN := 300

const SEND := 0.25
const STILL := 1.0                     ## Nothing has changed: say so anyway. Whoever has missed something has it then.
const STREAK := 2.2                    ## Seconds between two kills that still belong together.
const WATCH := 6                       ## Physics ticks between two looks at the cars.

## The cap changes hands when somebody is clearly ahead, and not all the time.
const CAP_FROM := 250
const CAP_LEAD := 40
const CAP_LEAD_SHARE := 0.02
const CAP_STAYS := 7.0

## What the host counts. Everything after STREAK only decides who gets which title.
enum N { DMG, BOSS, KILLS, SIZES, HELPS, DOWNS, FIGHTS, BETS, JUMPS, SKULLS, COST, STREAK,
	RAMS, BURNT, BLASTS, STOLEN, LENT, BIG, TAKEN, DRIVEN, PARKED, ROOF, LYING, EDGE, COINS, WON, LOST, HORN, RIDERS, SAME, SPENT, SAVED, COUNT }

## What everybody sees, in the order of the table.
enum C { POINTS, DMG, KILLS, BOSS, HELPS, DOWNS, STREAK, FIGHTS, BETS, JUMPS, COUNT }

## What `paid` is about.
enum Why { HELP, FIST, JUMP, DOWN }

## The host's account of one person.
class Line:
	var slot := -1
	var name := ""
	var human := ""
	var bot := false
	var ticket := ""
	var since := 0                       ## See `since_now`.
	var eve := PackedFloat64Array()
	var act := PackedFloat64Array()
	var wave := PackedFloat64Array()
	var spent0 := 0                      ## Spent before this act.
	var run := 0                         ## The streak that is on...
	var last := -99.0                    ## ...and when it had its last kill.
	var killers: Dictionary[String, int] = {}      ## In this act.
	var killers_eve: Dictionary[String, int] = {}
	var had: Dictionary[String, int] = {}          ## Titles, and how often.

	func _init() -> void:
		eve.resize(N.COUNT)
		act.resize(N.COUNT)
		wave.resize(N.COUNT)

	func add(what: N, much: float) -> void:
		eve[what] += much
		act[what] += much
		wave[what] += much

	func top(what: N, much: float) -> void:
		eve[what] = maxf(eve[what], much)
		act[what] = maxf(act[what], much)
		wave[what] = maxf(wave[what], much)

	func points() -> int:
		return ScoreBoard.points_of(eve)

## What a screen shows of one person.
class Row:
	var slot := -1
	var name := ""
	var human := ""
	var bot := false
	var gone := false                    ## Went home before the others.
	var since := 0
	var place := 0                       ## Among the people who are here, 1 being the best. 0: a bot, or gone.
	var v := PackedInt32Array()
	var merit: Merit                     ## Only in the rows of a verdict...
	var left := false                    ## ...and here somebody has gone home since.

	func _init() -> void:
		v.resize(C.COUNT)

	func points() -> int:
		return v[C.POINTS]

## Who was the best in a wave.
class Best:
	var wave := 0
	var slot := -1
	var name := ""
	var points := 0
	var kills := 0
	var lead := 0
	var second := ""
	var bot := ""                        ## A machine that did better than all people. "": none did.
	var bot_points := 0

	func pack() -> Array:
		return [wave, slot, name, points, kills, lead, second, bot, bot_points]

	static func unpack(a: Array) -> Best:
		var b := Best.new()
		b.wave = int(a[0])
		b.slot = int(a[1])
		b.name = str(a[2])
		b.points = int(a[3])
		b.kills = int(a[4])
		b.lead = int(a[5])
		b.second = str(a[6])
		b.bot = str(a[7])
		b.bot_points = int(a[8])
		return b

## What one person gets when an act or an evening is over.
class Merit:
	var slot := -1
	var name := ""
	var human := ""
	var bot := false
	var gone := false
	var since := 0
	var title := ""                      ## See Titles.
	var value := 0.0
	var who := ""
	var v := PackedInt32Array()          ## As in Row, but only this act.

	func pack() -> Array:
		return [slot, name, human, bot, gone, since, title, value, who, v]

	static func unpack(a: Array) -> Merit:
		var m := Merit.new()
		m.slot = int(a[0])
		m.name = str(a[1])
		m.human = str(a[2])
		m.bot = bool(a[3])
		m.gone = bool(a[4])
		m.since = int(a[5])
		m.title = str(a[6])
		m.value = float(a[7])
		m.who = str(a[8])
		m.v = a[9]
		return m

	func points() -> int:
		return v[C.POINTS]

## The end of an act or of an evening.
class Verdict:
	var evening := false
	var act := 0
	var wave := 0
	var won := false
	var mvp := -1                        ## Nobody, when there is only one person at the table, or none of them has a single point.
	var lead := 0
	var second := ""
	var bot := ""                        ## A machine that did better than all people.
	var share := 0                       ## How much of the boss was the MVP's, in percent.
	var list: Array[Merit] = []          ## Best first. Machines too, where they would stand.

	func of(slot: int) -> Merit:
		for m in list:
			if m.slot == slot and not m.gone:
				return m
		return null

	## How many could have won.
	func people() -> int:
		var n := 0
		for m in list:
			n += int(not m.bot and not m.gone)
		return n

	## Where everybody on the list sits now, in its order. -1: has gone home. Somebody else may have their chair by then, and
	## whoever comes back may get another one.
	func chairs() -> Array[int]:
		var out: Array[int] = []
		var taken: Dictionary[int, bool] = {}
		for m in list:
			var there := not m.gone and Net.players.has(m.slot) and Net.players[m.slot].name == m.name
			out.append(m.slot if there else -1)
			if there:
				taken[m.slot] = true
		for i in list.size():
			for s: int in Net.players:
				if out[i] < 0 and not taken.has(s) and Net.players[s].name == list[i].name and Net.players[s].bot == list[i].bot:
					out[i] = s
					taken[s] = true
		return out

	## The same as the board has, but as it was when this was judged. Whoever comes or goes after that changes no numbers.
	func rows() -> Array[Row]:
		var out: Array[Row] = []
		var at := chairs()
		for i in list.size():
			var r := Row.new()
			r.merit = list[i]
			r.slot = at[i] if at[i] >= 0 else list[i].slot
			r.name = list[i].name
			r.human = list[i].human
			r.bot = list[i].bot
			r.gone = list[i].gone
			r.left = at[i] < 0 and not r.gone
			r.since = list[i].since
			r.v = list[i].v
			out.append(r)
		ScoreBoard.rank(out)
		return out

	func pack() -> Array:
		return [evening, act, wave, won, mvp, lead, second, bot, share, list.map(func(m: Merit) -> Array: return m.pack())]

	static func unpack(a: Array) -> Verdict:
		var d := Verdict.new()
		d.evening = bool(a[0])
		d.act = int(a[1])
		d.wave = int(a[2])
		d.won = bool(a[3])
		d.mvp = int(a[4])
		d.lead = int(a[5])
		d.second = str(a[6])
		d.bot = str(a[7])
		d.share = int(a[8])
		for m: Array in a[9]:
			d.list.append(Merit.unpack(m))
		return d

## What every screen has. Rows are sorted, best first, and those who have gone home last.
var rows: Array[Row] = []
var crown := -1
var seq := 0                           ## Which sums these are. Two screens with the same number show the same.
var best: Best                         ## Of the last wave. Null: there has not been any.
var verdict: Verdict                   ## The last one.
var news: Dictionary[int, bool] = {}   ## Columns in which I have just been better than ever. Only when I play alone.

# The host's own.
var lines: Dictionary[int, Line] = {}
var away: Array[Line] = []             ## Who has gone home, or was cut off and may come back.
var _dirty := false
var _t := 0.0
var _cap_t := -99.0
var _did: Dictionary[int, PackedFloat32Array] = {}      ## Enemy -> who has done how much to it.
var _embers := PackedFloat32Array()    ## Whose fire is still in the boss.
var _hp: Dictionary[int, float] = {}
var _at: Dictionary[int, Vector3] = {}
var _over: Dictionary[int, bool] = {}
var _horns: Dictionary[int, float] = {}
var _grabs: Dictionary[int, int] = {}
var _help: Dictionary[int, Array] = {} ## Dead car -> [who stands round it, when].
var _judged := false
var _first := true                     ## No sums have come in yet.
var _was: Dictionary = {}              ## My records before this evening.


func _init() -> void:
	name = "Board"
	_embers.resize(Net.MAX_PLAYERS)


func _ready() -> void:
	Game.horde.died.connect(_on_died)
	Game.cars.went_down.connect(_on_down)
	Game.cars.came_back.connect(_on_back)
	Game.loot.collected.connect(func(kind: int, slot: int, value: int) -> void:
		if kind == Loot.Kind.COIN:
			_add(slot, N.COINS, value))
	Game.fight.told.connect(func(what: String, slot: int, _by: int) -> void:
		if what == "won" and slot >= 0 and slot != Fight.DALE and multiplayer.is_server():
			_add(slot, N.FIGHTS, 1.0)
			_pay(slot, Why.FIST, FIST))
	Net.player_left.connect(_on_left)
	Game.run.phase_changed.connect(_on_phase)


## An evening begins.
func clear() -> void:
	rows.clear()
	crown = -1
	seq = 0
	best = null
	verdict = null
	news.clear()
	lines.clear()
	away.clear()
	_did.clear()
	_embers.fill(0.0)
	_hp.clear()
	_at.clear()
	_over.clear()
	_horns.clear()
	_grabs.clear()
	_help.clear()
	_cap_t = -99.0
	_judged = false
	_first = true
	_dirty = true
	_t = 0.0
	_was = records().duplicate()
	counted.emit()


## More than one person: then it matters who is better.
func contest() -> bool:
	return Net.humans() > 1


func row(slot: int) -> Row:
	for r in rows:
		if r.slot == slot and not r.gone:
			return r
	return null


static func points_of(a: PackedFloat64Array) -> int:
	return roundi(a[N.DMG] * PER_DAMAGE + a[N.SIZES] * PER_SIZE + a[N.HELPS] * HELP + a[N.FIGHTS] * FIST + a[N.SKULLS] * SKULL - a[N.COST])


## Since when somebody is there, as one number: 0 from the beginning, 1 and up the wave, 100 and up the boss of an act.
func since_now() -> int:
	var r := Game.run
	match r.phase:
		Run.P.IDLE:
			return 0
		Run.P.SHOP:
			return r.wave + 2 if r.in_act() < Run.WAVES - 1 else 100 + r.act
		Run.P.RISE, Run.P.BOSS:
			return 100 + r.act
		Run.P.SPOILS, Run.P.OVER:
			return (r.stage + 1) * Run.WAVES + 1
		Run.P.PLACE, Run.P.INTRO:
			return 0 if r.wave == 0 else r.wave + 1
	return r.wave + 1


static func since_words(v: int) -> String:
	if v <= 0:
		return ""
	return "since %s" % Content.ACTS[v - 100]["boss_name"] if v >= 100 else "since wave %d" % v


# --- The host counts --------------------------------------------------------------------------------------------------------------

## Whose account something goes to. Nobody's, once the evening has been judged: what is on the paper then stays as it is.
func _line(slot: int) -> Line:
	return lines.get(slot) if Game.run.phase != Run.P.OVER else null


func _add(slot: int, what: N, much: float) -> void:
	var l := _line(slot)
	if l:
		l.add(what, much)
		_dirty = true


## Host: so much of what somebody did to an enemy was needed.
func hurt(f: Foe, dmg: float, slot: int) -> void:
	var l := _line(slot)
	if dmg <= 0.0 or l == null:
		return
	l.add(N.DMG, dmg)
	_dirty = true
	if not _did.has(f.id):
		var a := PackedFloat32Array()
		a.resize(Net.MAX_PLAYERS)
		_did[f.id] = a
	_did[f.id][slot] += dmg


## Host: the same for the big one. `ember` of it is still burning in there and only counts once it has.
func hurt_boss(dmg: float, slot: int, ember := 0.0) -> void:
	var l := _line(slot)
	if l == null:
		return
	_embers[slot] += ember
	if dmg > 0.0:
		l.add(N.DMG, dmg)
		l.add(N.BOSS, dmg)
		_dirty = true


## Host: so much of the fire has burnt down. Everybody whose fire it was gets their part.
func burnt_boss(dmg: float) -> void:
	var sum := 0.0
	for e in _embers:
		sum += e
	if sum <= 0.0:
		return
	for s in _embers.size():
		var part := dmg * _embers[s] / sum
		if part > 0.0:
			_embers[s] = maxf(0.0, _embers[s] - part)
			hurt_boss(part, s)


## Host: a jump with a name, and the first to do it in this wave.
func jumped(slot: int, skulls: float) -> void:
	_add(slot, N.JUMPS, 1.0)
	_add(slot, N.SKULLS, skulls)
	_pay(slot, Why.JUMP, roundi(skulls * SKULL))


## Host: a bet was settled. Below zero: it was a bad one.
func bet(slot: int, gain: int) -> void:
	if gain > 0:
		_add(slot, N.BETS, 1.0)
		_add(slot, N.WON, gain)
	else:
		_add(slot, N.LOST, -gain)


func _on_died(f: Foe, slot: int, flags: int) -> void:
	if not multiplayer.is_server():
		return
	var did: PackedFloat32Array = _did.get(f.id, PackedFloat32Array())
	_did.erase(f.id)
	var l := _line(slot)
	if l == null:
		return
	l.add(N.KILLS, 1.0)
	l.add(N.SIZES, size_of(f))
	if f.elite:
		l.add(N.BIG, 1.0)
	if flags & Foe.RAM:
		l.add(N.RAMS, 1.0)
	if flags & Foe.BLAST:
		l.add(N.BLASTS, 1.0)
	if flags & Foe.IGNITE:
		l.add(N.BURNT, 1.0)
	var now := Net.now()
	l.run = l.run + 1 if now - l.last < STREAK else 1
	l.last = now
	l.top(N.STREAK, l.run)
	# Somebody else had done nearly all of it.
	var sum := 0.0
	var most := slot
	for s in did.size():
		sum += did[s]
		if did[s] > did[most]:
			most = s
	if most != slot and did[most] > sum * 0.6 and lines.has(most):
		l.add(N.STOLEN, 1.0)
		lines[most].add(N.LENT, 1.0)
	_dirty = true


## How big somebody was, as the director reckons: a Shambler is 1.
static func size_of(f: Foe) -> float:
	return f.def.cost * (3.0 if f.elite and not f.def.elite else 1.0)


func _on_down(slot: int, cause: String) -> void:
	var l := _line(slot)
	if not multiplayer.is_server() or l == null:
		return
	var cost := clampi(l.points(), 0, DOWN)
	l.add(N.DOWNS, 1.0)
	l.add(N.COST, cost)
	var by := Content.culprit(cause)
	l.killers[by] = int(l.killers.get(by, 0)) + 1
	l.killers_eve[by] = int(l.killers_eve.get(by, 0)) + 1
	_dirty = true
	_pay(slot, Why.DOWN, -cost)


## Host: somebody is back on their wheels. Only with somebody next to them was that a rescue; spare batteries and the
## shop do it, too.
func _on_back(slot: int) -> void:
	var h: Array = _help.get(slot, [])
	_help.erase(slot)
	if not multiplayer.is_server() or h.is_empty() or Net.now() - float(h[1]) > 0.6 or not Game.run.fighting():
		return
	for s: int in h[0]:
		_add(s, N.HELPS, 1.0)
		_pay(s, Why.HELP, HELP)


## Host: what one can only see by watching.
func _watch(dt: float) -> void:
	var run := Game.run
	for s: int in Game.cars.all:
		var c := Game.cars.all[s]
		var p := c.global_position
		var was: Vector3 = _at.get(s, p)
		var hp := float(_hp.get(s, c.hp))
		_at[s] = p
		_hp[s] = c.hp
		var n := c.riders.size()
		var had := int(_grabs.get(s, 0))
		_grabs[s] = n
		if not c.alive:
			var by: Array[int] = []
			for o: Car in Game.cars.all.values():
				if o != c and o.alive and Cars.in_circle(o, c):
					by.append(o.slot)
			if by.is_empty() or c.revive < 0.4:
				if c.revive < 0.2:
					_help.erase(s)
			else:
				_help[s] = [by, Net.now()]
		var l: Line = lines.get(s)
		if l == null or not run.fighting():
			continue
		if hp - c.hp > 0.5:
			l.add(N.TAKEN, hp - c.hp)
		if n > had:
			l.add(N.RIDERS, n - had)
		if not c.alive:
			l.add(N.LYING, dt)
			continue
		var d := p.distance_to(was)
		if d < 6.0:                              # Further than that it was put somewhere.
			l.add(N.DRIVEN, d)
			if d < 0.06:
				l.add(N.PARKED, dt)
			if c.global_basis.y.y < -0.35 and d < 0.6:
				l.add(N.ROOF, dt)
		var over := p.y < -20.0 or maxf(absf(p.x), absf(p.z)) > MapData.HALF + 6.0
		if over and not _over.get(s, false):
			l.add(N.EDGE, 1.0)
		_over[s] = over
		var g: Array = Game.cars.pings.get(s, [])
		if not g.is_empty() and float(g[1]) != float(_horns.get(s, 0.0)):
			_horns[s] = float(g[1])
			l.add(N.HORN, 1.0)
	# Some are over the edge so fast that all there is to see of it is a car in its owner's hand again.
	for s: int in Game.placing.puts:
		if run.fighting() and Game.placing.puts[s].fell and lines.has(s) and not Game.cars.all.has(s) and not _over.get(s, false):
			_over[s] = true
			lines[s].add(N.EDGE, 1.0)


func _sit(slot: int) -> void:
	var p := Net.players[slot]
	for i in away.size():
		if p.ticket != "" and away[i].ticket == p.ticket:
			lines[slot] = away[i]
			away.remove_at(i)
			lines[slot].slot = slot
			lines[slot].run = 0
			_dirty = true
			return
	var l := Line.new()
	l.slot = slot
	l.bot = p.bot
	l.ticket = p.ticket
	l.since = since_now()
	lines[slot] = l
	_dirty = true


func _on_left(slot: int, _who: String) -> void:
	if not multiplayer.is_server() or not lines.has(slot):
		return
	var l := lines[slot]
	lines.erase(slot)
	for d: Dictionary in [_hp, _at, _over, _horns, _grabs, _help]:
		d.erase(slot)
	_embers[slot] = 0.0
	for id: int in _did:
		_did[id][slot] = 0.0
	if not l.bot:
		l.name = Net.gone.name if Net.gone else l.name
		l.human = Net.gone.human if Net.gone else l.human
		away.push_front(l)
		if away.size() > Net.MAX_PLAYERS:
			away.pop_back()
	_dirty = true


func _physics_process(dt: float) -> void:
	var run := Game.run
	if run.phase == Run.P.IDLE or not multiplayer.is_server():
		return
	for s: int in Net.players:
		if not lines.has(s):
			_sit(s)
	if Engine.get_physics_frames() % WATCH == 0:
		_watch(dt * WATCH)
	_t += dt
	if _t >= (SEND if _dirty else STILL):
		_send()


# --- The cap ---------------------------------------------------------------------------------------------------------------------------

func _who_leads() -> int:
	if not contest():
		return -1
	var first := -1
	var most := CAP_FROM - 1
	for s: int in lines:
		var l := lines[s]
		if not l.bot and Net.players.has(s) and l.points() > most:
			most = l.points()
			first = s
	var has := lines.has(crown) and not lines[crown].bot and Net.players.has(crown)
	if not has or first == crown:
		return first
	if first < 0:
		return crown
	# Nobody sees it happen while the prizes or the shop are in front of it.
	if Game.run.phase not in [Run.P.WAVE, Run.P.BOSS, Run.P.INTRO] or Net.now() - _cap_t < CAP_STAYS:
		return crown
	return first if most - lines[crown].points() > maxf(CAP_LEAD, most * CAP_LEAD_SHARE) else crown


# --- What goes out, and what everybody makes of it ---------------------------------------------------------------------------------

func _send() -> void:
	_t = 0.0
	_dirty = false
	var cap := _who_leads()
	if cap != crown:
		_cap_t = Net.now()
	var o := StreamPeerBuffer.new()
	o.put_u32(seq + 1)
	o.put_8(cap)
	o.put_u8(lines.size() + away.size())
	for l: Line in lines.values():
		_put(o, l, false)
	for l in away:
		_put(o, l, true)
	if Net.online:
		_sheet.rpc(o.data_array)
	_read(o.data_array)


func _put(o: StreamPeerBuffer, l: Line, left_: bool) -> void:
	var p: Net.Player = null if left_ else Net.players.get(l.slot)
	if p:
		l.name = p.name
		l.human = p.human
	o.put_8(l.slot)
	o.put_u8(int(l.bot) | int(left_) << 1)
	o.put_u8(clampi(l.since, 0, 255))
	var v := columns(l.eve)
	for i: int in [C.POINTS, C.DMG, C.BOSS]:
		o.put_32(v[i])
	for i: int in [C.KILLS, C.HELPS, C.DOWNS, C.STREAK, C.FIGHTS, C.BETS, C.JUMPS]:
		o.put_u16(clampi(v[i], 0, 65535))
	if left_:
		o.put_utf8_string(l.name)
		o.put_utf8_string(l.human)


static func columns(a: PackedFloat64Array) -> PackedInt32Array:
	var v := PackedInt32Array()
	v.resize(C.COUNT)
	v[C.POINTS] = maxi(0, points_of(a))
	v[C.DMG] = roundi(a[N.DMG])
	v[C.KILLS] = roundi(a[N.KILLS])
	v[C.BOSS] = roundi(a[N.BOSS])
	v[C.HELPS] = roundi(a[N.HELPS])
	v[C.DOWNS] = roundi(a[N.DOWNS])
	v[C.STREAK] = roundi(a[N.STREAK])
	v[C.FIGHTS] = roundi(a[N.FIGHTS])
	v[C.BETS] = roundi(a[N.BETS])
	v[C.JUMPS] = roundi(a[N.JUMPS])
	return v


## On the channel of the phases, so that nothing that belongs to an old evening can come in after the new one has begun.
@rpc("authority", "call_remote", "reliable")
func _sheet(d: PackedByteArray) -> void:
	_read(d)


func _read(d: PackedByteArray) -> void:
	var i := StreamPeerBuffer.new()
	i.data_array = d
	seq = i.get_u32()
	var cap := i.get_8()
	var n := i.get_u8()
	var old: Dictionary[int, Row] = {}
	for r in rows:
		if not r.gone:
			old[r.slot] = r
	rows.clear()
	for k in n:
		var r := Row.new()
		r.slot = i.get_8()
		var flags := i.get_u8()
		r.bot = flags & 1 != 0
		r.gone = flags & 2 != 0
		r.since = i.get_u8()
		for c: int in [C.POINTS, C.DMG, C.BOSS]:
			r.v[c] = i.get_32()
		for c: int in [C.KILLS, C.HELPS, C.DOWNS, C.STREAK, C.FIGHTS, C.BETS, C.JUMPS]:
			r.v[c] = i.get_u16()
		if r.gone:
			r.name = i.get_utf8_string()
			r.human = i.get_utf8_string()
		elif Net.players.has(r.slot):
			r.name = Net.players[r.slot].name
			r.human = Net.players[r.slot].human
		elif old.has(r.slot):
			r.name = old[r.slot].name
			r.human = old[r.slot].human
		rows.append(r)
	rank(rows)
	for r in rows:
		if r.gone:
			continue
		# The rest of the game asks for these.
		var q := Game.run.score(r.slot)
		q.kills = r.v[C.KILLS]
		q.dmg = r.v[C.DMG]
		q.downs = r.v[C.DOWNS]
		q.revives = r.v[C.HELPS]
		q.best = r.v[C.STREAK]
	var before := crown
	crown = cap
	if before != crown and not _first:
		crowned.emit(crown, before)
	_first = false
	counted.emit()


## Best first; who has gone home comes last. Only people who are here have a place.
static func rank(list: Array[Row]) -> void:
	list.sort_custom(func(a: Row, b: Row) -> bool:
		if a.gone != b.gone:
			return b.gone
		return a.points() > b.points() if a.points() != b.points() else a.slot < b.slot)
	var n := 0
	for r in list:
		if not r.bot and not r.gone:
			n += 1
			r.place = n


func _pay(slot: int, what: Why, points: int) -> void:
	if points != 0:
		_paid.rpc(slot, what, points)


@rpc("authority", "call_local", "reliable")
func _paid(slot: int, what: int, points: int) -> void:
	paid.emit(slot, what, points)


# --- Somebody came late ----------------------------------------------------------------------------------------------------------------

## Whoever has just sat down in the middle asks for what there is already.
func ask() -> void:
	_asked.rpc_id(1)


@rpc("any_peer", "call_remote", "reliable")
func _asked() -> void:
	if multiplayer.is_server():
		_told.rpc_id(multiplayer.get_remote_sender_id(), best.pack() if best else [], verdict.pack() if verdict else [])
		_t = STILL


@rpc("authority", "call_remote", "reliable")
func _told(best_: Array, verdict_: Array) -> void:
	best = Best.unpack(best_) if not best_.is_empty() else null
	verdict = Verdict.unpack(verdict_) if not verdict_.is_empty() else null
	counted.emit()


# --- The end of a wave, an act, an evening ----------------------------------------------------------------------------------------------

func _on_phase(p: int) -> void:
	if p in [Run.P.SHOP, Run.P.SPOILS, Run.P.OVER]:
		_keep_records.call_deferred()
	if not multiplayer.is_server():
		return
	var run := Game.run
	match p:
		Run.P.WAVE:
			for l: Line in lines.values():
				l.wave.fill(0.0)
			_did.clear()
		Run.P.SHOP:
			_send()
			_best_of_wave()
		Run.P.SPOILS:
			_send()
			_judge(false)
			# What comes now, fists and bets, belongs to the next act.
			for l: Line in lines.values():
				l.act.fill(0.0)
				l.killers.clear()
				l.spent0 = int(run.spent.get(l.slot, 0))
			_embers.fill(0.0)
			_did.clear()
		Run.P.OVER:
			_send()
			_judge(true)


func _best_of_wave() -> void:
	if not contest():
		return
	var people: Array[Line] = []
	var machine: Line = null
	for l: Line in lines.values():
		if not l.bot:
			people.append(l)
		elif machine == null or points_of(l.wave) > points_of(machine.wave):
			machine = l
	people.sort_custom(func(a: Line, b: Line) -> bool:
		return points_of(a.wave) > points_of(b.wave) if points_of(a.wave) != points_of(b.wave) else a.slot < b.slot)
	if people.size() < 2 or points_of(people[0].wave) <= 0:
		return
	var b := Best.new()
	b.wave = Game.run.wave
	b.slot = people[0].slot
	b.name = people[0].name
	b.points = points_of(people[0].wave)
	b.kills = roundi(people[0].wave[N.KILLS])
	b.lead = b.points - maxi(0, points_of(people[1].wave))
	b.second = people[1].name
	if machine and points_of(machine.wave) > b.points:
		b.bot = machine.name
		b.bot_points = points_of(machine.wave)
	_best.rpc(b.pack())


@rpc("authority", "call_local", "reliable")
func _best(a: Array) -> void:
	best = Best.unpack(a)
	wave_over.emit(best)


## Host: who gets the card, and what is written next to everybody's name.
func _judge(evening: bool) -> void:
	var run := Game.run
	var all: Array[Line] = []
	all.assign(lines.values())
	if evening:
		all.append_array(away)
	if all.is_empty():
		return
	for l in all:
		var spent := int(run.spent.get(l.slot, 0)) if not away.has(l) else 0
		l.act[N.SPENT] = spent - l.spent0
		l.eve[N.SPENT] = spent
		l.act[N.SAVED] = run.money_of(l.slot) if not away.has(l) else 0
		l.eve[N.SAVED] = l.act[N.SAVED]
	var d := Verdict.new()
	d.evening = evening
	d.act = run.act
	d.wave = run.wave
	d.won = run.won
	var sums: Dictionary[Line, PackedFloat64Array] = {}
	for l in all:
		sums[l] = l.eve if evening else l.act
	all.sort_custom(func(a: Line, b: Line) -> bool:
		var ga := away.has(a)
		if ga != away.has(b):
			return not ga
		var pa := points_of(sums[a])
		var pb := points_of(sums[b])
		return pa > pb if pa != pb else a.slot < b.slot)
	var people: Array[Line] = []
	var boss := 0.0
	for l in all:
		boss += sums[l][N.BOSS]
		if not l.bot and not away.has(l):
			people.append(l)
	if people.size() > 1 and points_of(sums[people[0]]) > 0:
		d.mvp = people[0].slot
		d.lead = points_of(sums[people[0]]) - maxi(0, points_of(sums[people[1]]))
		d.second = people[1].name
		d.share = roundi(sums[people[0]][N.BOSS] / maxf(boss, 1.0) * 100.0)
	if all[0].bot and points_of(sums[all[0]]) > 0:
		d.bot = all[0].name
	var got := Titles.deal(all, people, away, sums, evening, run.won)
	for l in all:
		var m := Merit.new()
		m.slot = l.slot
		m.name = l.name
		m.human = l.human
		m.bot = l.bot
		m.gone = away.has(l)
		m.since = l.since
		m.v = columns(sums[l])
		var t: Array = got.get(l, ["", 0.0, ""])
		m.title = str(t[0])
		m.value = float(t[1])
		m.who = str(t[2])
		l.had[m.title] = int(l.had.get(m.title, 0)) + 1
		d.list.append(m)
	_verdict.rpc(d.pack())


@rpc("authority", "call_local", "reliable")
func _verdict(a: Array) -> void:
	verdict = Verdict.unpack(a)
	if verdict.evening and verdict.mvp == Net.my_slot and verdict.mvp >= 0:
		Profile.stat("cups", 1)
		Profile.save()
	judged.emit(verdict)


# --- Alone ------------------------------------------------------------------------------------------------------------------------------

## The best I have ever done on my own, by column, every setting for itself. Waves are kept under -1. (What is under "records" in an
## old profile was done by the rules of 0.4.2. Nobody could be measured against that any more.)
static func records() -> Dictionary:
	var all: Dictionary = Profile.data.get_or_add("bests", {})
	var r: Variant = all.get_or_add(Difficulty.at().id, {})
	return r if r is Dictionary else {}


static func record_key(column: int) -> String:
	return "wave" if column < 0 else str((C.keys()[column] as String).to_lower())


## Only what somebody did by themselves goes into the book, and with the game as it comes out of the box. Whoever has been
## left alone in the middle of an evening had help until then.
func for_the_book() -> bool:
	return not contest() and away.is_empty() and HouseRules.in_words() == ""


## What stood in the book before this evening.
func record_before(column: int) -> int:
	return int(_was.get(record_key(column), 0))


func _keep_records() -> void:
	if Game.run.phase == Run.P.IDLE or not for_the_book():
		return
	var me := row(Net.my_slot)
	if me == null:
		return
	var book := records()
	var now: Dictionary[int, int] = {}
	for c: int in [C.POINTS, C.DMG, C.KILLS, C.BOSS, C.STREAK]:
		now[c] = me.v[c]
	now[-1] = Game.run.wave + 1
	for c: int in now:
		var k := record_key(c)
		if int(now[c]) > int(_was.get(k, 0)):
			news[c] = true
		book[k] = maxi(int(book.get(k, 0)), int(now[c]))
	(Profile.data["bests"] as Dictionary)[Difficulty.at().id] = book
	Profile.save()
