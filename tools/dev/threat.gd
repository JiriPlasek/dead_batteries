extends Node
## Who of them is a danger to somebody who never stands still? One car drives round the map at full speed, gets out of the way of
## whatever it can see coming and does not shoot. Each kind is alone on the table with it, as many as two people get of them.
## Says what each costs in a minute, in shares of a whole car, and how much of that hit it while it was driving: a driver who gets
## stuck in a corner is hit by anybody.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 900 tools/dev/threat.gd [--act=1] [--secs=60] [--only=grey,…] [--seed=1] [--wave=2]
## With a window: what it looks like to the driver, so many pictures of each kind, a third of a second apart, from the moment one
## of them makes up its mind:  GODOT_ARGS="--fixed-fps 30" tools/dev/run.sh -t 600 tools/dev/threat.gd --shots=6 --only=spitter

class Racer extends BotDriver:
	var posts: Array[Vector3] = []
	var at := 0

	func _think() -> void:
		foe = null
		_awake = true
		goal = posts[at]
		if Vector2(goal.x - car.global_position.x, goal.z - car.global_position.z).length() < 26.0:
			at = (at + 1) % posts.size()
			goal = posts[at]

const PLENTY := {"walk": 30, "run": 18, "leap": 30, "roach": 30}

var cost: Dictionary[String, float] = {}
var moving := 0.0
var blows := 0
var pace := 0.0                        ## How fast it has been going lately.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "1")))
	Net.by_steps = true
	Profile.data["car"] = "repo"
	Net.host(false)
	Net.add_bot()
	var act := int(App.opt("act", "1"))
	var step := int(App.opt("wave", "2"))
	var secs := float(App.opt("secs", "60"))
	Game.run.start(act)
	await get_tree().create_timer(0.5).timeout
	for b in get_tree().root.find_children("*", "BotDriver", true, false):
		b.queue_free()
	Game.driver.car = null
	var run := Game.run
	run.stage = act
	run._go(Run.P.WAVE, act * Run.WAVES + step, 9999.0)
	run.set_physics_process(false)
	run.director.begin(act, act * Run.WAVES + step, step, 2)
	Game.cars.remove(1)
	var me := Game.my_car()
	var d := Racer.new()
	d.car = me
	for i in 14:
		for k in 30:
			var p := Game.horde.spot_near(Vector3(cos(TAU * i / 14.0), 0, sin(TAU * i / 14.0)) * (95.0 + 20.0 * sin(i * 2.1)), 0.0, 12.0)
			if p.is_finite() and absf(p.y - Game.ground(p)) < 1.0 and p.y > -4.0:
				d.posts.append(p)
				break
	me.add_child(d)
	Game.cars.hurt_by.connect(func(slot: int, much: float, _from: Vector3) -> void:
		if slot == 0:
			cost[Game.cars.why] = cost.get(Game.cars.why, 0.0) + much / me.max_hp()
			if Game.cars.why not in ["wall", "edge"] and pace > 14.0:
				moving += much / me.max_hp()
				blows += 1
			me.hp = me.max_hp())
	var shots := int(App.opt("shots", "0"))
	var only := App.opt("only", "").split(",", false)
	var all := 0.0
	for e in Content.enemy_list:
		if e.act != act or not only.is_empty() and e.id not in only:
			continue
		Game.horde.wipe()
		await _ticks(60)
		cost.clear()
		blows = 0
		moving = 0.0
		var n := PLENTY.get(e.brain, 0) as int
		if n == 0 or e.limit < 200:
			n = mini(n if n > 0 else 99, maxi(run.director._most(e), 1))
		var fast := 0.0
		var left := 0
		for i in roundi(secs * 120.0):
			if i % 60 == 0:
				var miss := n - Game.horde.count()
				if miss > 0:
					run.director._pack(e, mini(miss, run.director._together(e).y))
				run.director._fetch()
			if shots > 0 and i > 360 and (left > 0 or _near(me)):
				if left == 0:
					left = shots
				if i % 40 == 0:
					await App.shot("%s_%s_%d.png" % [App.opt("out", "C:/github/personal/dead_batteries/.cache/shots/threat"), e.id, shots - left])
					left -= 1
					if left == 0:
						break
			me.battery = maxf(me.battery, me.build.battery * 0.5)
			fast += me.speed_total()
			pace = lerpf(pace, me.speed_total(), 0.02)
			await get_tree().physics_frame
		var wall := float(cost.get("wall", 0.0)) + float(cost.get("edge", 0.0))
		var sum := (cost.values().reduce(func(a: float, b: float) -> float: return a + b, 0.0) as float) - wall
		all += moving
		print("THREAT %-12s %2d of them: %.2f cars a minute while driving (%d blows), %.2f all in all, walls %.2f, %.0f m/s" % [e.id, n, moving * 60.0 / secs, blows, sum * 60.0 / secs, wall * 60.0 / secs, fast / (secs * 120.0)])
	print("THREAT all %.2f" % (all * 60.0 / secs))
	get_tree().quit()


func _near(me: Car) -> bool:
	for f in Game.horde.list:
		if f.state in [Foe.S.WINDUP, Foe.S.AIM, Foe.S.STRIKE] and f.pos.distance_to(me.global_position) < 60.0 \
				and (-me.global_basis.z).dot((f.pos - me.global_position).normalized()) > 0.5:
			return true
	return false


func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame
