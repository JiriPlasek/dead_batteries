extends Node
## Kills the boss of an act and photographs what follows: how he lies there, the loot, the fight for it, the room round him.
##   tools/dev/run.sh -t 240 tools/dev/afterboss.gd --by-hand [--act=1] [--people=4] [--fight=0] [--side=70] [--views=1]
const OUT := "C:/github/personal/dead_batteries/shots/dev/after_%s.jpg"
var _k := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	seed(int(App.opt("seed", "3")))
	Net.host(false)
	for i in int(App.opt("people", "4")) - 1:
		Net.add_bot()
	var act := int(App.opt("act", "1"))
	var run := Game.run
	run.start(act)
	run.stage = act
	while run.phase != Run.P.INTRO:
		if Game.placing.puts.has(0):
			Game.placing.puts[0].clicked = true
		await get_tree().process_frame
	await _secs(1.0)
	run._go(Run.P.RISE, act * Run.WAVES + 3, 0.05)
	while run.phase != Run.P.BOSS:
		await get_tree().process_frame
	Game.driver.car = null
	await _secs(1.0)
	_stand_by()
	Game.boss.hp = 0.0
	Game.boss._check()
	var t := Game.boss.bury_secs()
	print("dead: %s, buried in %.1f s" % [Game.boss.dead, t])
	for i in 6:
		await _secs(t / 6.0)
		if i == 1:
			_stand_by()
		await _shot("dies")
	var was := -1
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < int(App.opt("secs", "110")) * 1000:
		var s := run.spoils.state
		if run.phase == Run.P.SPOILS and s != was:
			was = s
			print("  spoils state %d after %.1f s, room %s" % [was, (Time.get_ticks_msec() - t0) * 0.001, Game.room.shown])
			if s == Spoils.S.VOTE:
				await _shot("vote")
				# Everybody wants the first thing, or everybody something of their own.
				for k: int in Net.players:
					run.spoils._vote(k, 0 if App.opt("fight", "1") == "1" else k % run.spoils.prizes.size(), true)
				run.spoils._bots.clear()
		if s == Spoils.S.FIGHT:
			for x: Fighter in Game.fight.all.values():
				if x.bot == null:
					x.bot = FightBot.new(x, 0.6, 0.5)
		await _secs(1.5)
		await _shot("then")
		if run.phase == Run.P.OVER or run.phase == Run.P.CHANGE:
			print("  phase %d, room %s" % [run.phase, Game.room.shown])
			for i in 5:
				await _secs(1.0)
				await _shot("end")
			break
	if App.has("views") and Game.room.shown:
		for v: String in ["over_table", "whole_room", "dale", "lobby"]:
			Game.main.to_room(v, 0.0)
			await _secs(0.3)
			await _shot("view_" + v)
	get_tree().quit()


## My car where one would watch him go from.
func _stand_by() -> void:
	var c := Game.cars.get_car(0)
	var g := Game.boss.grave()
	var at: Vector3 = g[0]
	var out := Vector3(-at.x, 0.0, -at.z)
	out = Vector3.FORWARD if out.length() < 5.0 else out.normalized()
	var p := at + out.rotated(Vector3.UP, 0.5) * float(App.opt("side", "70"))
	var md := Game.arena.map.data
	p = md.on_ground(p.x, p.z)
	c.place(Transform3D(Basis.looking_at(Vector3(at.x - p.x, 0.0, at.z - p.z)), p + Vector3.UP), Vector3.ZERO)


func _shot(what: String) -> void:
	await App.shot(OUT % ("%02d_%s" % [_k, what]))
	_k += 1


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout
