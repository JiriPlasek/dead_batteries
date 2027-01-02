extends Node
## Does all the health that enemies lose land on somebody's account? One of every kind there is gets hit, set on fire, cut
## open and blown up, and what it has lost is compared with what the board has counted. The same with every boss. Whoever
## builds a new way of hurting somebody and forgets to tell the board finds out here.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 300 tools/dev/board_counts.gd [--only=shambler,sheriff]
## GUARDS run/board.gd enemies/ weapons/ car/habits.gd :: -t 300
const HP := 20000.0                    ## So much that nobody dies of it.
const HIT := 160.0
const WAYS: Dictionary[String, int] = {"a hit": 0, "fire": Foe.IGNITE, "a wound": Foe.BLEED, "a bang that burns": Foe.BLAST | Foe.IGNITE, "driving into it": Foe.RAM | Foe.BLEED}
var bad := 0
var kinds := 0
var compared := 0
var left := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(5)
	Net.by_steps = true
	var only := App.opt("only").split(",", false)
	await _table(0)
	for id: String in Content.enemies:
		if only.is_empty() or id in only:
			await _kind(id)
	await _overkill()
	for act in Content.ACTS_BUILT:
		if only.is_empty() or "boss" in only:
			if act > 0:
				await _table(act)
			await _boss()
	print("COUNTS %d kinds, %d compared, %d had gone by themselves, %d bad" % [kinds, compared, left, bad])
	get_tree().quit()


## Me and one more, and nobody comes unless this says so.
func _table(act: int) -> void:
	if Net.active:
		Net.leave()
		Game.run.stop()
	Game.arena.open(act)
	Net.host(false)
	Net.add_bot()
	Game.run.set_physics_process(true)
	Game.run.start(act)
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO or Game.my_car() == null or Game.run.board.lines.size() < 2:
		await get_tree().physics_frame
	Game.run.set_physics_process(false)
	Game.horde.calm = false


## So many ticks, and nobody can do anything to the cars.
func _wait(ticks: int) -> void:
	for i in ticks:
		for s: int in Game.cars.all:
			Game.cars.all[s].safe = 1e9
		await get_tree().physics_frame


func _kind(id: String) -> void:
	kinds += 1
	var foes: Dictionary[String, Foe] = {}
	var d := Game.arena.map.data
	var mid := Game.my_car().global_position
	var i := 0
	for way: String in WAYS:
		var p := mid + Vector3(44.0, 0.0, 0.0).rotated(Vector3.UP, i * 0.35)
		var f := Game.horde.spawn(id, Vector3(p.x, d.height(p.x, p.z), p.z))
		f.max_hp = HP
		f.hp = HP
		foes[way] = f
		i += 1
	await _wait(90)
	for n in 2:
		for way: String in foes:
			foes[way].under = false                  # Some of them live where nobody can hit them.
			Game.horde.hit(foes[way], HIT, WAYS[way], Vector3.RIGHT, 0.0, n)
		await _wait(30)
	await _wait(480)
	for way: String in foes:
		var f := foes[way]
		if not f.alive:
			left += 1
			continue
		var got := 0.0
		for x: float in Game.run.board._did.get(f.id, PackedFloat32Array()):
			got += x
		_same("%s, %s" % [id, way], HP - f.hp, got)
	Game.horde.wipe()
	await _wait(60)


## What was needed counts, and not what was thrown at it.
func _overkill() -> void:
	var l := Game.run.board.lines[0]
	for way: String in ["a hit", "fire"]:
		var f := Game.horde.spawn("shambler", Game.my_car().global_position + Vector3(0.0, 0.0, 40.0))
		await _wait(60)
		f.hp = 30.0
		var before := l.eve[ScoreBoard.N.DMG]
		var kills := l.eve[ScoreBoard.N.KILLS]
		Game.horde.hit(f, 900.0 if way == "a hit" else 10.0, WAYS[way], Vector3.RIGHT, 0.0, 0)
		await _wait(480)
		_same("the last 30 of somebody, with %s that was worth more" % way, 30.0, l.eve[ScoreBoard.N.DMG] - before)
		if l.eve[ScoreBoard.N.KILLS] - kills != 1.0:
			bad += 1
			print("  BAD  that was one kill, not %d" % roundi(l.eve[ScoreBoard.N.KILLS] - kills))


func _boss() -> void:
	var run := Game.run
	run.set_physics_process(true)
	run._go(Run.P.RISE, run.stage * Run.WAVES + 3, 0.05)
	while run.phase != Run.P.BOSS or Game.boss == null or not Game.boss.awake:
		await _wait(1)
	run.set_physics_process(false)
	await _wait(120)
	var boss := Game.boss
	for way: String in WAYS:
		for f: Foe in Game.horde.parts.duplicate():
			for s in 2:
				Game.horde.hit(f, HIT, WAYS[way], Vector3.RIGHT, 0.0, s)
		await _wait(60)
	# Fire and wounds in there take a while.
	for i in 40:
		if boss._dot <= 0.01:
			break
		await _wait(60)
	var got := 0.0
	for l: ScoreBoard.Line in run.board.lines.values():
		got += l.eve[ScoreBoard.N.BOSS]
	_same(boss.title, boss.max_hp - boss.hp, got)
	if boss.dead:
		print("       (and that was the end of it)")


func _same(what: String, lost: float, got: float) -> void:
	compared += 1
	var good := lost > 1.0 and absf(lost - got) <= maxf(0.6, lost * 0.005)
	if not good:
		bad += 1
	if not good or App.has("all"):
		print("  %s %s: has lost %.1f, on the board are %.1f" % ["ok  " if good else "BAD ", what, lost, got])
