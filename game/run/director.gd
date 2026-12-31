class_name Director
## Decides who turns up, where, and how many at once. Host only.

const PACKS: Dictionary[String, Vector2i] = {"walk": Vector2i(5, 9), "run": Vector2i(3, 6), "boom": Vector2i(1, 2), "shoot": Vector2i(2, 4), "lob": Vector2i(1, 2),
	"drone": Vector2i(2, 3), "drive": Vector2i(1, 2), "shield": Vector2i(1, 1), "leap": Vector2i(4, 8), "spit": Vector2i(1, 2), "abduct": Vector2i(1, 1), "brute": Vector2i(1, 1),
	"stride": Vector2i(1, 1), "bite": Vector2i(1, 3)}

## How many of the difficult ones may be about, first wave to last. What stays at a distance also stays alive, so without
## this a crowd that is not shot quickly turns into nothing but gunmen.
const RAMP: Array[float] = [0.25, 0.45, 0.7, 1.0]

## One car has the whole crowd to itself and nobody who fetches it, so it gets less of a crowd than its share.
const ALONE := 0.72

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


func begin(act_: int, wave_: int, in_act: int, players_: int) -> void:
	act = act_
	wave = wave_
	step = clampi(in_act, 0, RAMP.size() - 1)
	players = players_
	purse = 9.0 + 3.0 * players
	elite_t = 28.0
	boss = false
	_pool.clear()
	for e in Content.enemy_list:
		if e.act == act and e.from_wave <= in_act and HordeView.has_look(e):
			_pool.append(e)
	var h := Game.horde
	h.hp_scale = (1.0 + 0.17 * wave + 0.012 * wave * wave) * (1.0 + 0.10 * (players - 1))
	h.dmg_scale = 1.0 + 0.07 * wave
	h.calm = false


## The small fry during a boss fight: something to run over for coins and batteries, never the main problem.
func begin_boss(act_: int, wave_: int, players_: int) -> void:
	begin(act_, wave_, 1, players_)
	boss = true
	purse = 0.0
	_pool = _pool.filter(func(e: Content.EnemyDef) -> bool: return e.brain in ["walk", "run", "boom", "leap"])


## How many may be alive at once.
func ceiling() -> int:
	if boss:
		return mini(7 + 3 * players, 28)
	return mini(roundi((26.0 + 9.0 * wave) * (ALONE if players == 1 else 0.62 + 0.38 * players)), 200)


func flow_rate() -> float:
	if boss:
		return 0.8 + 0.4 * players
	return (2.3 + 0.8 * wave) * (ALONE if players == 1 else 0.62 + 0.42 * players)


func run(dt: float, share: float) -> void:
	# Comes in swells: a push, a breath, a bigger push near the end.
	var swell := 0.75 + 0.55 * sin(share * TAU * 2.5 - 1.2) + 0.5 * smoothstep(0.7, 0.95, share)
	purse += flow_rate() * maxf(swell, 0.25) * dt
	elite_t -= dt
	var alive := Game.horde.count()
	var room := ceiling() - alive
	if not boss and alive < 5 + players * 2 and purse < 12.0:
		purse += 6.0 * dt
	if room <= 0 or purse < 1.0:
		return
	var e := _pick(purse)
	if e == null:
		return
	var size: Vector2i = PACKS.get(e.brain, Vector2i(1, 1))
	var n := clampi(rng.randi_range(size.x, size.y), 1, mini(room, maxi(1, int(purse / e.cost))))
	if e.limit < 200:
		n = mini(n, maxi(0, ceili(e.limit * (0.5 + 0.5 * players / 4.0) * RAMP[step]) - _alive(e)))
	if n <= 0:
		return
	_pack(e, n)
	purse -= n * e.cost
	if elite_t <= 0.0 and wave >= 2 and not boss:
		elite_t = 32.0
		var big := _pool.filter(func(x: Content.EnemyDef) -> bool: return x.brain in ["walk", "run", "shoot"])
		if not big.is_empty():
			var p := _place(big[0])
			if p != Vector3.INF:
				Game.horde.spawn((big[rng.randi() % big.size()] as Content.EnemyDef).id, p, true)


func _alive(e: Content.EnemyDef) -> int:
	var n := 0
	for f in Game.horde.list:
		if f.def == e:
			n += 1
	return n


func _pick(cash: float) -> Content.EnemyDef:
	var total := 0.0
	for e in _pool:
		if e.cost <= cash:
			total += e.weight
	var x := rng.randf() * total
	for e in _pool:
		if e.cost <= cash:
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
	return Game.horde.spot_near(ahead, 34.0, 72.0)


func _pack(e: Content.EnemyDef, n: int) -> void:
	var p := _place(e)
	if p == Vector3.INF:
		return
	if not _seen.has(e.id):
		_seen[e.id] = true
		if e.brain in ["shield", "drive", "boom"]:
			Game.run.dale({"shield": "elite_spawn", "drive": "rustler_spawn", "boom": "bloater_first"}[e.brain])
	for i in n:
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * (2.0 + n * 0.8)
		var q := p + Vector3(cos(a) * r, 0, sin(a) * r)
		var data := Game.arena.map.data
		if data.is_blocked(q.x, q.z) or data.is_hole(q.x, q.z) or not Game.horde.flow.can_stand(q.x, q.z):
			q = p
		Game.horde.spawn(e.id, data.on_ground(q.x, q.z))
