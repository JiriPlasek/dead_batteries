extends Node
## A pack hunts a car that drives in circles, or stands: how it looks and how often it gets hold of it.
##   tools/dev/run.sh -t 150 tools/dev/pack.gd [--who=coyote] [--n=5] [--act=0] [--secs=14] [--every=1] [--drive=0.5] [--turn=0.4] [--off=1: a flip as soon as somebody hangs on]
const OUT := "C:/github/personal/dead_batteries/shots/dev/pack_%02d.jpg"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	Game.run.start(int(App.opt("act", "0")))
	await get_tree().create_timer(1.0).timeout
	Game.driver.car = null
	var d := Game.run.director
	Game.run._go(Run.P.WAVE, 1, 900.0)
	d._pool.clear()
	d._rushes.clear()
	d._guests.clear()
	await get_tree().create_timer(0.3).timeout
	Game.horde.wipe()
	await get_tree().create_timer(0.4).timeout
	var me := Game.my_car()
	me.safe = 0.0
	me.control.throttle = float(App.opt("drive", "0.5"))
	me.control.steer = float(App.opt("turn", "0.4"))
	d._pack(Content.enemies[App.opt("who", "coyote")], int(App.opt("n", "5")))
	var every := float(App.opt("every", "1"))
	var secs := float(App.opt("secs", "14"))
	var t := 0.0
	var k := 0
	var hurt := 0.0
	while t < secs:
		await get_tree().create_timer(every).timeout
		t += every
		await App.shot(OUT % k)
		var states: Dictionary[String, int] = {}
		for f in Game.horde.list:
			var s: String = Foe.S.find_key(f.state)
			states[s] = states.get(s, 0) + 1
		var near := Game.horde.list.reduce(func(m: float, f: Foe) -> float: return minf(m, f.pos.distance_to(me.global_position)), 999.0) as float
		print("%4.1f s  hp %3d  on the car %d  nearest %.0f m  %s" % [t, me.hp, me.riders.size(), near, states])
		hurt += me.max_hp() - me.hp
		me.hp = me.max_hp()
		k += 1
		if App.has("off") and me.riders.size() > 0:
			me.control.jump_pressed = true
			await get_tree().create_timer(0.22).timeout
			me.control.pitch = -1.0
			me.control.jump_pressed = true
			await get_tree().create_timer(0.1).timeout
			me.control.pitch = 0.0
	print("hurt %d in %d s, held %d times" % [hurt, secs, Game.horde.riders.held])
	get_tree().quit()
