extends RefCounted
## Every situation in which the scoreboard is on the screen, with as many people as wanted and numbers as after an act:
## for the previews (board_paper.gd) and for the real pictures (board_shots.gd).

const NAMES: Array[String] = ["Uninsured Keith", "The Right Honourable", "Nige", "Part-time Maureen", "xX_Destroyer1994_Xx", "Bo", "Suspicious Clive", "Wing Commander Wendy"]
const ALL: Array[String] = ["corner", "tale", "wave", "shop", "card", "minutes", "tab", "alone"]
var _all: Dictionary[int, Net.Player] = {}


## So many people with numbers as after an act, counted by the real thing.
func company(n: int) -> void:
	var b := Game.run.board
	var bots := int(App.opt("bots", "0"))
	if _all.is_empty():
		_all = Net.players.duplicate()
	Net.players.clear()
	for i in n:
		Net.players[i] = _all[i]
	b.away.clear()
	for i in n:
		var p := Net.players[i]
		p.bot = i >= n - bots
		p.name = "Off-brand Gary" if p.bot else NAMES[i]
		p.human = Content.human_ids()[i % 8]
		if not b.lines.has(i):
			b._sit(i)
		b.lines[i].bot = p.bot
		b.lines[i].name = p.name
		b.lines[i].human = p.human
		b.lines[i].since = 3 if App.has("late") and i == n - 1 else 0
	for s: int in b.lines.keys():
		if s >= n:
			b.lines.erase(s)
	seed(n)
	var N := ScoreBoard.N
	for i in n:
		var l := b.lines[i]
		var k := lerpf(1.0, 0.42, i / maxf(n - 1, 1)) if not l.bot else 1.1
		var all := {N.DMG: 61000 * k * randf_range(0.8, 1.2), N.KILLS: 460 * k * randf_range(0.8, 1.2), N.SIZES: 700 * k, N.BOSS: 24000 * k * randf_range(0.4, 1.4), N.HELPS: randi() % 5, N.DOWNS: randi() % 4, N.STREAK: 30 + randi() % 60,
			N.FIGHTS: int(i == 1), N.BETS: int(i == 2) * 2, N.WON: 340 * int(i == 2), N.LOST: 0, N.JUMPS: randi() % 3, N.SKULLS: randi() % 4, N.COST: 300, N.RAMS: randi() % 80, N.BURNT: randi() % 40, N.BLASTS: randi() % 90, N.STOLEN: randi() % 50,
			N.LENT: randi() % 50, N.BIG: randi() % 3, N.TAKEN: 200 + randi() % 700, N.DRIVEN: 8000 + randi() % 4000, N.PARKED: randi() % 30, N.ROOF: randi() % 9, N.LYING: randi() % 40, N.EDGE: randi() % 3, N.COINS: 500 + randi() % 400, N.RIDERS: randi() % 20}
		for c in N.COUNT:
			for a: PackedFloat64Array in [l.eve, l.act, l.wave]:
				a[c] = all.get(c, 0.0)
	if App.has("gone") and n > 2:
		var l := ScoreBoard.Line.new()
		l.name = "Regional Sandra"
		l.human = "svetlana"
		l.eve[N.DMG] = 9000
		l.eve[N.KILLS] = 71
		l.eve[N.DOWNS] = 3
		b.away.append(l)
	b._cap_t = -99.0
	b.crown = -1
	b._send()
	b._judge(false)
	Game.run.phase = Run.P.SHOP
	b._best_of_wave()


## The wave is over, or the boss: whoever was hanging on to a car has died with the rest of them.
func _shaken_off(now: Callable) -> void:
	var c := Game.my_car()
	var hung: Array[Foe] = []
	if c:
		hung.assign(c.riders)
		c.riders.clear()
	await now.call()
	if c:
		c.riders.assign(hung)


## Puts everything where it belongs for this picture. Drawing is up to whoever asks: `now` is called when all is ready.
## Gives back which old screenshot the preview lies on.
func scene(what: String, ui: Control, hud: Control, now: Callable) -> String:
	var run := Game.run
	var b := run.board
	ui.visible = true
	ui._slips.clear()
	ui._on_counted()
	ui._tale_t = 99.0
	ui._card_t = 9.0
	ui._best_t = 9.0
	ui._card = b.verdict
	ui._best = b.best
	ui._held = 0.0
	ui._minutes = 0.0
	hud._title_t = 99.0
	run.wave = 2
	run.starts = Net.now() - 40.0
	run.ends = Net.now() + 35.0
	run.phase = Run.P.WAVE
	match what:
		"corner":
			# The first one has just gone past the second one, for picking somebody up.
			var a: int = b.rows[0].slot
			var z: int = b.rows[1].slot
			ui._slips[a].up = 0.9
			ui._slips[a].y = 0.12
			ui._slips[z].down = 0.8
			ui._slips[z].y = 0.88
			ui._on_paid(a, ScoreBoard.Why.HELP, 400)
			ui._slips[a].paid[0][2] = 0.6
			# The last one is down, and the one before them has only just come, with the car still in their hand.
			var last := Net.players.size() - 1
			Game.cars.all[last].alive = false
			var away := Game.cars.all[last - 1]
			if last > 1:
				Game.cars.all.erase(last - 1)
			await now.call()
			Game.cars.all[last - 1] = away
			Game.cars.all[last].alive = true
			return "drive_town_2.jpg"
		"tale":
			ui._on_crowned(1, 0)
			ui._tale_t = 1.6
			await now.call()
			return "map_area_huts.jpg"
		"wave":
			run.phase = Run.P.SHOP
			run.starts = Net.now() - 1.4
			hud._title = "THEY'RE DEAD"
			hud._sub = "The shop is opening. Wipe your wheels."
			hud._title_col = Look.GREEN
			hud._title_t = 1.2
			ui._best_t = 1.6
			await _shaken_off(now)
			return "drive_quarry_2.jpg"
		"shop":
			run.phase = Run.P.SHOP
			await now.call()
			return ""
		"card":
			run.phase = Run.P.SPOILS
			run.spoils.state = Spoils.S.PARTY
			ui._card_t = 4.5
			ui._dealt = 99
			hud._title = "%s IS DOWN" % str(Content.ACTS[run.act]["boss_name"]).to_upper()
			hud._sub = "Somebody should go through the pockets."
			hud._title_col = Look.GREEN
			hud._title_t = 1.2
			hud._said = "It's Marcus. Don't ask him about it. Somebody's asked him about it."
			hud._said_by = "dale"
			hud._said_t = 3.0
			await _shaken_off(now)
			hud._said_t = 0.0
			return "change_00.jpg"
		"minutes":
			run.phase = Run.P.CHANGE
			ui._minutes = 1.0
			ui._dealt = 99
			await now.call()
			return "change_12.jpg"
		"tab":
			ui._held = 1.0
			await now.call()
			return "drive_canyon_5.jpg"
		"alone":
			var keep := Net.players.duplicate()
			for s: int in Net.players.keys():
				if s != 0:
					Net.players.erase(s)
			var gone := b.lines[1]
			b.lines.erase(1)
			b._was = {"points": 7200, "dmg": 80000, "kills": 390, "boss": 21000, "streak": 61, "wave": 7}
			b._send()
			ui._held = 1.0
			await now.call()
			Net.players.assign(keep)
			b.lines[1] = gone
			b._send()
			return "drive_canyon_5.jpg"
	return ""
