extends Node
## Somebody hangs on to a car. Every place, for every kind that does it, from behind the car and from the side.
##   tools/dev/run.sh -t 150 tools/dev/held.gd [--who=shambler,sprinter] [--act=0] [--car=repo] [--view=chase,side,front] [--off=1: throws them off with a flip] [--bare: only the picture]
const OUT := "C:/github/personal/dead_batteries/shots/dev/held_"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	Game.run.start(int(App.opt("act", "0")))
	await get_tree().create_timer(1.0).timeout
	Game.driver.car = null
	Game.run._go(Run.P.WAVE, 0, 900.0)
	Game.run.director._pool.clear()
	Game.run.director._rushes.clear()
	Game.run.director._guests.clear()
	await get_tree().create_timer(0.3).timeout
	Game.horde.wipe()
	await get_tree().create_timer(0.4).timeout
	var me := Game.my_car()
	var start := me.global_transform
	Game.cam.shake(0.0)
	Game.hud.visible = not App.has("bare")
	for who in App.opt("who", "shambler,sprinter").split(","):
		for v in App.opt("view", "chase,side,front").split(","):
			me.place(start, Vector3.ZERO)
			me.hp = me.max_hp()
			me.safe = 0.0
			await get_tree().create_timer(0.5).timeout
			var them: Array[Foe] = []
			for i in Riders.TALL.size() if v != "chase" else 3:
				var f := Game.horde.spawn(who, me.global_position + Vector3(2.0, 0, 2.0 + i))
				f.hp = 1e6
				f.max_hp = 1e6
				f.state = Foe.S.HELD
				f.rides = me.slot
				f.seat = i
				Game.horde.tell_ride(f, me.slot, i)
				them.append(f)
			me.control.throttle = 0.55
			for k in int(App.opt("shots", "2")):
				await get_tree().create_timer(0.55).timeout
				me.hp = me.max_hp()
				if v != "chase":
					Game.cam.locked = true
					var b := me.global_basis
					var from := me.global_position + (b.x * 4.2 + b.z * 0.6 if v == "side" else -b.z * 4.6 + b.x * 1.8) + Vector3.UP * 1.7
					Game.cam.film(from, me.global_position + Vector3.UP * 0.6, 55.0, 0.0)
				else:
					Game.cam.locked = false
				await get_tree().process_frame
				await App.shot("%s%s_%s_%d.jpg" % [OUT, who, v, k])
			if App.has("off") and v == "chase":
				me.control.jump = true
				me.control.jump_pressed = true
				await get_tree().create_timer(0.22).timeout
				me.control.pitch = -1.0
				me.control.jump_pressed = true
				for k in 4:
					await get_tree().create_timer(0.09).timeout
					await App.shot("%s%s_off_%d.jpg" % [OUT, who, k])
			me.control.throttle = 0.0
			for f in them:
				if f.alive:
					Game.horde._kill(f, -1, Foe.DOT, Vector3.UP, 1.0)
			await get_tree().create_timer(0.3).timeout
	get_tree().quit()
