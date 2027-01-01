class_name Director
## Decides who turns up, where, and how many at once. Host only.

const PACKS: Dictionary[String, Vector2i] = {"walk": Vector2i(5, 9), "run": Vector2i(3, 6), "boom": Vector2i(1, 2), "shoot": Vector2i(2, 4), "lob": Vector2i(1, 2),
	"drone": Vector2i(2, 3), "drive": Vector2i(1, 2), "shield": Vector2i(1, 1), "leap": Vector2i(4, 8), "spit": Vector2i(1, 2), "abduct": Vector2i(1, 1), "brute": Vector2i(1, 1),
	"stride": Vector2i(1, 1), "bite": Vector2i(1, 3), "burrow": Vector2i(1, 1), "roach": Vector2i(5, 9), "spider": Vector2i(2, 3), "squad": Vector2i(4, 6), "teeth": Vector2i(1, 3),
	"rat": Vector2i(1, 1)}
## Who runs in a rush, and who comes to watch a boss: whoever comes on foot and in numbers.
const RUNNERS: Array[String] = ["walk", "run", "leap", "roach"]
const WATCHERS: Array[String] = ["walk", "run", "boom", "leap", "roach"]
## Who can be fetched if he has been left behind somewhere.
const FETCHED: Array[String] = ["walk", "run", "boom", "shoot", "lob", "leap", "spit", "roach", "spider", "squad", "teeth"]
## ...and who besides, when everybody else is dead and the shop is waiting.
const FETCHED_LAST: Array[String] = ["bite", "brute", "shield", "stride"]

## How many of the difficult ones may be about, first wave to last, over three acts. What stays at a distance also stays alive,
## so without this a crowd that is not shot quickly turns into nothing but gunmen.
const RAMP: Array[float] = [0.25, 0.42, 0.65, 1.0, 0.7, 0.75, 0.85, 1.0, 0.7, 0.8, 0.9, 1.0]

## When in a wave they all come at once: a taste of it in the first, twice in the later ones.
const RUSHES: Array[Array] = [[0.68], [0.5], [0.3, 0.76], [0.24, 0.62]]
const RUSH_SIZE: Array[float] = [0.7, 1.0, 1.05, 1.4]

## What Dale says when somebody shows up for the first time.
const FIRST_SEEN: Dictionary[String, String] = {"sheriff": "elite_spawn", "rustler": "rustler_spawn", "bloater": "bloater_first",
	"abductor": "saucer_first", "strider": "strider_first", "tall_one": "tall_first", "grey": "grey_first", "coyote": "coyote_first", "bait": "worm_first",
	"roach": "roach_first", "spider": "spider_first", "rifleman": "plastic_first", "teeth": "teeth_first", "fly": "fly_first", "rat": "rat_first"}

## So many of all packs come up in front of somebody and not just somewhere around him, act by act.
const IN_THE_WAY: Array[float] = [0.0, 0.5, 0.75]

## Who walks and has seen no car for so many seconds is fetched.
const LEFT_BEHIND := 7

## When the time of a wave is up, what is left does not go home. So near to somebody it has to be, or it comes up there.
const CLOSE := 46.0
const CALM_DOWN := 20.0                ## Seconds after the bell before they start to get worse: clearing up takes everybody that long.
const WORSE := 0.025                   ## By how much harder they hit for every second after that...
const WORST := 2.2                     ## ...and not harder than that.
const QUICKER := 0.008
const QUICKEST := 1.3
const GIVE_UP := 75.0                  ## Whoever has neither been found nor found anybody by then has got lost.

## The crowd of every wave: how many at once, and how many come in a second. An act begins a little quieter than the one
## before it ended, with worse company.
const CROWD: Array[float] = [30.0, 38.0, 45.0, 57.0, 66.0, 69.0, 74.0, 82.0, 84.0, 88.0, 94.0, 102.0]
const FLOW: Array[float] = [2.8, 3.6, 4.3, 5.5, 6.9, 7.0, 7.3, 7.9, 8.1, 8.4, 8.8, 9.4]

## How much they can take and how hard they hit, wave by wave over three acts, for the setting the game is made for. Both climb
## faster than anybody can buy guns and bodywork, so that nobody arrives at the point where they stop thinking.
const GRIT: Array[float] = [1.7, 1.8, 2.05, 2.8, 5.0, 5.9, 6.8, 8.2, 8.6, 10.4, 12.4, 14.6]
const STING: Array[float] = [1.05, 1.05, 1.15, 1.25, 2.4, 2.2, 2.2, 2.25, 2.45, 2.65, 2.85, 3.05]
const STILL_MORE := 1.18               ## For those who go round again.

## How much of a crowd so many people get. One or two have nobody who takes a part of it off them, so it is less than
## their share.
const SHARE: Array[float] = [0.62, 1.05, 1.65, 2.1, 2.55, 3.0, 3.45, 3.9]
const RATE: Array[float] = [0.62, 1.12, 1.8, 2.3, 2.8, 3.3, 3.8, 4.3]
## How hard they hit so many people, in the first act and from the second on, and how much more they can take for everybody who
## sits down. Whoever is alone has a spare battery instead of friends; more people than that are finished when all of them are
## down, and they pull each other into it. Measured: a wave that costs everybody what a whole car can take finishes one table in
## seven, one and a half times that every second one, whatever its size. Bosses have their own: Boss.together().
const BITE: Array[float] = [1.06, 0.95, 1.0, 1.03, 1.05, 1.06, 1.07, 1.08]
const BITE_ON: Array[float] = [0.76, 0.80, 0.82, 0.76, 0.76, 0.77, 0.79, 0.82]
const TOUGHER := 0.13
## The big ones are made for a table. One or two people get so much of them.
const BIG: Array[float] = [0.7, 0.85]
## The third act has no mercy with anybody: one or two people are hit as hard as a full table, and they get so much more of a
## crowd than their share is according to these numbers.
const FEW: Array[float] = [1.3, 1.12]

var act := 0
var step := 0                          ## Which wave of this act.
var wave := 0                          ## Counted over the whole run.
var players := 1
var purse := 0.0
var elite_t := 25.0
var boss := false                      ## Somebody bigger is on the table: only a few come to watch.
var rng := RandomNumberGenerator.new()
var _pool: Array[Content.EnemyDef] = []
var _seen: Dictionary[String, bool] = {}
var _fetch_t := 0.0
var _rushes: Array = []                 ## Shares of this wave at which there is a rush.
var _front := Vector3.INF               ## Where the one that is on comes from.
var _rush_t := 0.0                      ## Counts down to it, and then on below zero.
var _to_come := 0
var _runners: Array[Foe] = []
var _runner: Content.EnemyDef
var _guests: Array[Dictionary] = []     ## Who turns up for certain: {"who": EnemyDef, "at": share of the wave}, in that order.


func begin(act_: int, wave_: int, in_act: int, players_: int) -> void:
	act = act_
	wave = wave_
	step = clampi(in_act, 0, Run.WAVES - 1)
	players = players_
	purse = 9.0 + 3.0 * players
	elite_t = 28.0
	boss = false
	_rushes = RUSHES[step].duplicate()
	_front = Vector3.INF
	_to_come = 0
	_runners.clear()
	_pool.clear()
	for e in Content.enemy_list:
		if e.act == act and e.from_wave <= in_act and HordeView.has_look(e):
			_pool.append(e)
	_invite(in_act)
	tune(wave, players)


## How much they can take and how hard they hit. Not only for the host: everybody judges for themselves what hits their own
## car, and whatever somebody shoots falls over on their screen first.
static func tune(wave_: int, players_: int) -> void:
	var h := Game.horde
	var level := Difficulty.at()
	var bite := (BITE if wave_ < Run.WAVES else BITE_ON)[clampi(players_, 1, BITE.size()) - 1]
	h.hp_scale = grit(wave_) * (1.0 + TOUGHER * (players_ - 1)) * level.foe_hp * HouseRules.of("foe_hp")
	h.big_scale = BIG[players_ - 1] if players_ <= BIG.size() else 1.0
	h.dmg_scale = sting(wave_) * (bite if wave_ < 2 * Run.WAVES else maxf(bite, 1.0)) * level.foe_dmg * HouseRules.of("foe_dmg")
	h.pace = level.pace
	h.lead = level.lead
	h.bends = level.bends
	h.calm = false


static func few(wave_: int, players_: int) -> float:
	return FEW[players_ - 1] if wave_ >= 2 * Run.WAVES and players_ <= FEW.size() else 1.0


static func grit(wave_: int) -> float:
	return _of(GRIT, wave_)


static func sting(wave_: int) -> float:
	return _of(STING, wave_)


static func _of(curve: Array[float], wave_: int) -> float:
	return curve[mini(wave_, curve.size() - 1)] * pow(STILL_MORE, maxi(wave_ - curve.size() + 1, 0))


## Every machine, for as long as there is somebody left after the bell: how much worse they have got since.
static func rage(secs: float) -> float:
	return minf(1.0 + WORSE * Difficulty.at().anger * maxf(secs - CALM_DOWN, 0.0), WORST)


static func haste(secs: float) -> float:
	return minf(1.0 + QUICKER * Difficulty.at().anger * maxf(secs - CALM_DOWN, 0.0), QUICKEST)


## Chance fills a wave, but it does not introduce anybody. Whoever is new in this wave comes early in it, one kind after
## the other, and from their first wave on there is always one of the big ones. Two in the end, for those who are many.
func _invite(in_act: int) -> void:
	_guests.clear()
	var fresh := _pool.filter(func(e: Content.EnemyDef) -> bool: return e.from_wave == in_act and in_act > 0 and not e.elite and e.weight > 0.0)
	for i in fresh.size():
		_guests.append({"who": fresh[i], "at": 0.10 + 0.34 * i / fresh.size()})
	# The big ones do not come together, unless there are enough people to go round.
	var big := _pool.filter(func(e: Content.EnemyDef) -> bool: return e.elite)
	for i in big.size():
		var at := 0.5 if big.size() == 1 else 0.30 + 0.32 * i / (big.size() - 1)
		_guests.append({"who": big[i], "at": at})
		if in_act > (big[i] as Content.EnemyDef).from_wave and players >= 3:
			_guests.append({"who": big[i], "at": at + 0.27})
	_guests.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["at"]) < float(b["at"]))


## The small fry during a boss fight: something to run over for coins and batteries, and the reason why nobody stands still to
## aim. Never the main problem.
func begin_boss(act_: int, wave_: int, players_: int) -> void:
	begin(act_, wave_, 1, players_)
	boss = true
	purse = 0.0
	_rushes.clear()
	_guests.clear()
	_pool = _pool.filter(func(e: Content.EnemyDef) -> bool: return e.brain in WATCHERS and not e.pack)


## How many may be alive at once.
func ceiling() -> int:
	if boss:
		return mini(7 + 3 * players, 28) if act == 0 else mini(10 + 4 * players, 36)
	return mini(roundi(CROWD[mini(wave, CROWD.size() - 1)] * SHARE[clampi(players, 1, SHARE.size()) - 1] * few(wave, players) * Difficulty.at().crowd), 200)


func flow_rate() -> float:
	if boss:
		return (0.8 + 0.4 * players) * (1.0 if act == 0 else 1.6)
	return FLOW[mini(wave, FLOW.size() - 1)] * RATE[clampi(players, 1, RATE.size()) - 1] * few(wave, players) * Difficulty.at().crowd


func run(dt: float, share: float) -> void:
	# Comes in swells: a push, a breath, a bigger push near the end.
	var swell := 0.75 + 0.55 * sin(share * TAU * 2.5 - 1.2) + 0.5 * smoothstep(0.7, 0.95, share)
	purse += flow_rate() * maxf(swell, 0.25) * dt
	elite_t -= dt
	_fetch_t -= dt
	if _fetch_t <= 0.0:
		_fetch_t = 0.8
		_fetch()
	_run_rush(dt, share)
	var alive := Game.horde.count()
	var room := ceiling() - alive
	if not boss and alive < 5 + players * 2 and purse < 12.0:
		purse += 6.0 * dt
	if not _guests.is_empty() and share >= float(_guests[0]["at"]) and alive < 200:
		var who: Content.EnemyDef = _guests.pop_front()["who"]
		if _alive(who) < maxi(_most(who), 1):
			_pack(who, 1 if who.elite else _together(who).x)
			purse -= who.cost * 0.5
		return
	if room <= 0 or purse < 1.0:
		return
	var e := _pick()
	if e == null:
		return
	var size := _together(e)
	var n := mini(rng.randi_range(size.x, size.y), mini(room, _space_for(e)))
	_pack(e, n)
	purse -= n * e.cost
	if elite_t <= 0.0 and wave >= 2 and not boss:
		elite_t = 32.0
		var big := _pool.filter(func(x: Content.EnemyDef) -> bool: return x.brain in ["walk", "run", "shoot", "roach"])
		if not big.is_empty():
			var p := _place(big[0])
			if p != Vector3.INF:
				Game.horde.spawn((big[rng.randi() % big.size()] as Content.EnemyDef).id, p, true)


## The bell has gone. Nobody new comes, and what is left does not go home: it comes at them, and the longer that takes the worse
## it gets. Nobody has to go looking for it either. True as soon as the last one is dead.
func finish(dt: float, secs: float) -> bool:
	if _front != Vector3.INF:
		_front = Vector3.INF
		_to_come = 0
		_runners.clear()
		Game.run.rush.over(0)
	_fetch_t -= dt
	if _fetch_t > 0.0:
		return false
	_fetch_t = 0.4
	var left := 0
	var lost: Array[Foe] = []
	var now := Net.now()
	for f in Game.horde.list:
		if not f.alive:
			continue
		left += 1
		f.mad = true
		if now - f.last_hit < 2.5 or f.t < 2.0 or f.state != Foe.S.MOVE or Game.cars.nearest_alive(f.pos, CLOSE):
			continue
		if secs > GIVE_UP:
			Game.horde.send_home(f)
		elif f.def.brain in FETCHED or f.def.brain in FETCHED_LAST:
			lost.append(f)
		elif secs > 12.0 and not Game.cars.nearest_alive(f.pos, 90.0):
			Game.horde.come_closer(f)
	if left == 0:
		return true
	if not lost.is_empty():
		lost.resize(mini(lost.size(), 8))
		var c := Game.cars.nearest_alive(lost[0].pos)
		var p := Game.horde.spot_near(c.global_position + Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z) * 1.1, 20.0, CLOSE - 6.0) if c else Vector3.INF
		if p != Vector3.INF:
			for f in lost:
				Game.horde.come_up(f, _beside(p, 2.0 + lost.size() * 0.8))
				f.mad = true
	return false


## They all come at once, from one side. First one hears them, a moment later they are there.
func _run_rush(dt: float, share: float) -> void:
	var rush := Game.run.rush
	if _front == Vector3.INF:
		if _rushes.is_empty() or share < float(_rushes[0]):
			return
		_rushes.pop_front()
		_front = _side()
		if _front == Vector3.INF:
			return
		_runner = _fastest()
		_to_come = roundi((9.0 + 4.5 * players) * RUSH_SIZE[step] / maxf(_runner.cost, 1.0))
		_runners.clear()
		_rush_t = Rush.WARN
		rush.begin(_front)
		return
	_rush_t -= dt
	if _rush_t > 0.0:
		return
	if _to_come > 0:
		if Game.horde.count() > 210:
			_to_come = 0
			return
		var c := Game.cars.nearest_alive(_front)
		var way := (c.global_position - _front if c else Vector3.FORWARD) * Vector3(1, 0, 1)
		var along := way.normalized().cross(Vector3.UP)
		for i in mini(_to_come, 2):
			var f := Game.horde.spawn(_runner.id, _beside(_front + along * rng.randf_range(-Rush.WIDE, Rush.WIDE), 4.0))
			f.mad = true
			_runners.append(f)
			_to_come -= 1
		return
	var left := _runners.reduce(func(n: int, f: Foe) -> int: return n + (1 if f.alive and f.mad else 0), 0) as int
	if left <= _runners.size() / 7 or _rush_t < -Rush.LONG:
		var held := _rush_t > -Rush.LONG
		for f in _runners:
			f.mad = false
		_runners.clear()
		_front = Vector3.INF
		var worth := roundi((14.0 + 6.0 * wave) / 5.0) * 5 if held else 0
		if worth > 0:
			Game.run.bonus(worth)
		rush.over(worth)


## Somewhere in front of where somebody is going, far enough away to see them come.
func _side() -> Vector3:
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		return Vector3.INF
	var c: Car = cars[rng.randi() % cars.size()]
	var v := Vector2(c.linear_velocity.x, c.linear_velocity.z)
	var a := v.angle() if v.length() > 6.0 else rng.randf() * TAU
	for t in 12:
		var b := a + rng.randf_range(-0.9, 0.9) * (1.0 + t * 0.25)
		var p := Game.horde.spot_near(c.global_position + Vector3(cos(b), 0.0, sin(b)) * 68.0, 0.0, 12.0)
		if p != Vector3.INF:
			return p
	return Vector3.INF


## Who runs in a rush: those with the quickest legs there are by now.
func _fastest() -> Content.EnemyDef:
	var best: Content.EnemyDef = _pool[0]
	for e in _pool:
		if e.brain in RUNNERS and not e.elite and not e.pack and (e.speed + rng.randf() * 3.0 > best.speed or best.brain not in RUNNERS):
			best = e
	return best


## Whoever has been left behind comes up again in front of somebody, a pack at a time. Otherwise the slow ones end up standing
## about where nobody is, take up all the room there is, and only the quick ones ever arrive.
func _fetch() -> void:
	var pack: Array[Foe] = []
	for f in Game.horde.list:
		if f.alone >= LEFT_BEHIND and f.state == Foe.S.MOVE and f.def.brain in FETCHED:
			pack.append(f)
			if pack.size() >= 8:
				break
	if pack.size() < 3:
		return
	var p := _place(pack[0].def)
	if p == Vector3.INF:
		return
	for f in pack:
		Game.horde.come_up(f, _beside(p, 2.0 + pack.size() * 0.8))


## Somewhere within `r` of a place where somebody can stand.
func _beside(p: Vector3, r: float) -> Vector3:
	var data := Game.arena.map.data
	var a := rng.randf() * TAU
	var q := p + Vector3(cos(a), 0.0, sin(a)) * sqrt(rng.randf()) * r
	if data.is_blocked(q.x, q.z) or data.is_hole(q.x, q.z) or not Game.horde.flow.can_stand(q.x, q.z):
		q = p
	return data.on_ground(q.x, q.z)


func _alive(e: Content.EnemyDef) -> int:
	var n := 0
	for f in Game.horde.list:
		if f.def == e:
			n += 1
	return n


## How many of these turn up at a time.
static func _together(e: Content.EnemyDef) -> Vector2i:
	return e.group if e.group != Vector2i.ZERO else PACKS.get(e.brain, Vector2i(1, 1))


## How many of these there may be at once. One or two people get one of the big ones at a time.
func _most(e: Content.EnemyDef) -> int:
	if e.limit >= 200:
		return 1000
	if e.elite and players <= 2:
		return 1
	return ceili(e.limit * (0.5 + 0.5 * players / 4.0) * RAMP[mini(act, 2) * Run.WAVES + step])


## How many more there is room for.
func _space_for(e: Content.EnemyDef) -> int:
	return _most(e) - _alive(e)


## Who comes next. The price plays no part in it: the whole pack comes at once and is paid off afterwards, a big one with a
## longer breath behind it. Taking only what there is money for at the moment always ends with the cheapest.
func _pick() -> Content.EnemyDef:
	var can: Array[Content.EnemyDef] = []
	var total := 0.0
	for e in _pool:
		if _space_for(e) > 0:
			can.append(e)
			total += e.weight
	var x := rng.randf() * total
	for e in can:
		x -= e.weight
		if x <= 0.0:
			return e
	return null


func _place(e: Content.EnemyDef) -> Vector3:
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		return Vector3.INF
	var c: Car = cars[rng.randi() % cars.size()]
	# In front of a moving car, so that driving away is not an escape and there is always something to hit.
	var ahead := c.global_position + Vector3(c.linear_velocity.x, 0, c.linear_velocity.z) * 1.3
	if e.brain == "drive" or e.flies:
		return Game.horde.spot_near(c.global_position, 90.0, 140.0)
	if e.pack:
		return Game.horde.spot_near(ahead, 62.0, 95.0)          # One hears them before one sees them.
	if c.speed_total() > 10.0 and rng.randf() < IN_THE_WAY[mini(e.act, 2)]:
		# Nobody on foot is as quick as a car. So they come up where it is going.
		for i in 6:
			var way := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z).normalized().rotated(Vector3.UP, rng.randf_range(-1.1, 1.1))
			var p := Game.horde.spot_near(c.global_position + way * rng.randf_range(44.0, 88.0), 0.0, 6.0)
			if p != Vector3.INF:
				return p
	return Game.horde.spot_near(ahead, 34.0, 72.0)


func _pack(e: Content.EnemyDef, n: int) -> void:
	var p := _place(e)
	if p == Vector3.INF:
		return
	if not _seen.has(e.id):
		_seen[e.id] = true
		if FIRST_SEEN.has(e.id):
			Game.run.dale(FIRST_SEEN[e.id])
	for i in n:
		var f := Game.horde.spawn(e.id, _beside(p, 2.0 + n * 0.8))
		f.howls = e.pack and i == 0
	var more: Content.EnemyDef = Content.enemies.get(e.with)
	if more and more in _pool and _space_for(more) > 0:
		Game.horde.spawn(more.id, _beside(p, 2.0 + n * 0.8))
		purse -= more.cost
