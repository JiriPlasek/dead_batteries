extends Node
## One car and one kind of enemy, filmed from the side. Says what it does and what it costs.
##   --id=abductor  --n=1  --act=1  --at=-40,0 (along the runway, right of it; on map 1 x,z)  --far=18  --secs=14
##   --every=0.25 (pictures; 0: none)  --name=duel  --drive=stand|line|circle|flee|ram|bot|escape  --speed=20  --die=8 (kill it then)
##   --tease=1.5 (a pin prick every so often)  --look=0.5 (0: at the car, 1: at the enemy)  --cam=side|chase|high  --back=26 (metres)  --god=1  --hurt=0.4 (starts with that much of its health)

const OUT := "C:/github/personal/dead_batteries/shots/dev/"

var car: Car
var _last := Vector3.ZERO           ## Where the first one was when it was last alive.


func _ready() -> void:
	Net.host(false)
	var a := Game.arena
	var act := int(App.opt("act", "1"))
	a.open(act)
	var h := Game.horde
	var data := a.map.data
	var w := App.opt("at", "-40,0").split(",")
	var at := Vector3(float(w[0]), 0, float(w[1]))
	if act == 1:
		at = Vector3((at.x + at.z) * 0.70710678, 0, (at.z - at.x) * 0.70710678)
	at.y = data.height(at.x, at.z)
	car = a.cars.spawn(0, Build.start(App.opt("car", "repo")), Transform3D(Basis(Vector3.UP, 0.0), at + Vector3.UP * 0.6))
	Game.driver.car = null
	car.safe = 0.0
	h.hp_scale = 1.0
	h.dmg_scale = 1.0
	h.calm = false
	a.cam.follow(car)
	var bot: BotDriver = null
	if App.opt("drive") == "bot":
		bot = BotDriver.new()
		bot.car = car
		add_child(bot)
	for k in 30:
		await get_tree().physics_frame
	var id := App.opt("id", "abductor")
	var foes: Array[Foe] = []
	for k in int(App.opt("n", "1")):
		var ang := TAU * k / maxf(float(App.opt("n", "1")), 1.0) + 0.7
		var p := at + Vector3(cos(ang), 0, sin(ang)) * float(App.opt("far", "18"))
		var f := h.spawn(id, data.on_ground(p.x, p.z), App.has("elite"))
		f.hp = f.max_hp * float(App.opt("hurt", "1"))
		foes.append(f)
	var secs := float(App.opt("secs", "14"))
	var every := float(App.opt("every", "0.25"))
	var t := 0.0
	var shot := 0.0
	var n := 0
	var said := ""
	var hp := car.hp
	var lost := 0.0
	var top := 0.0
	var died := {}
	while t < secs:
		await get_tree().physics_frame
		t += 1.0 / 120.0
		_steer(t, foes)
		if App.has("god"):
			lost += maxf(hp - car.hp, 0.0)
			car.hp = car.max_hp()
			hp = car.hp
		top = maxf(top, car.global_position.y - data.height(car.global_position.x, car.global_position.z))
		var f := foes[0]
		if App.has("die") and t > float(App.opt("die")):
			for o in foes:
				if o.alive:
					h._kill(o, 0, Foe.BLAST, Vector3(0.6, 0.3, 0.2), 14.0)
		if App.has("tease") and fmod(t, float(App.opt("tease"))) < 1.0 / 121.0 and f.alive:
			h.hit(f, 1.0, 0, Vector3.FORWARD, 0.0, 0)
		var now := "%s %s grip %d ray %d" % [Foe.S.keys()[f.state], "alive" if f.alive else "dead", f.grip, f.ray_slot]
		if now != said:
			said = now
			print("%6.2f s  %-34s foe (%.1f, %.1f, %.1f)  car (%.1f, %.1f, %.1f) %.0f m/s  %.1f m apart  hp %.0f lost %.0f" % [t, now, f.show.x, f.show.y, f.show.z, car.global_position.x, car.global_position.y,
				car.global_position.z, car.speed_total(), Vector2(f.show.x - car.global_position.x, f.show.z - car.global_position.z).length(), car.hp, lost])
		if every > 0.0 and t >= shot:
			shot += every
			_film(foes)
			await App.shot(OUT + "%s_%03d.jpg" % [App.opt("name", "duel"), n])
			n += 1
	print("DUEL %s: car lost %.0f, highest %.1f m, %d pictures" % [id, lost if App.has("god") else car.max_hp() - car.hp, top, n])
	get_tree().quit()


func _steer(t: float, foes: Array[Foe]) -> void:
	var c := car.control
	var how := App.opt("drive", "stand")
	if how == "bot":
		return
	c.clear()
	var v := float(App.opt("speed", "20"))
	match how:
		"line":
			c.throttle = 1.0 if car.speed < v else 0.0
		"circle":
			c.throttle = 1.0 if car.speed < v else 0.0
			c.steer = 0.55
		"flee":
			var away := car.global_position - foes[0].show
			c.steer = clampf(-angle_difference(car.global_basis.get_euler().y, atan2(-away.x, -away.z)) * 2.0, -1.0, 1.0)
			c.throttle = 1.0 if car.speed < v else 0.0
		"ram":
			var to := foes[0].show - car.global_position
			var tall := foes[0].node as StriderModel
			if tall:
				# Its legs are what there is to hit.
				var near := 99.0
				for g in tall.legs:
					var d := Vector2(g.at.x - car.global_position.x, g.at.z - car.global_position.z).length()
					if d < near:
						near = d
						to = g.at - car.global_position
			c.steer = clampf(-angle_difference(car.global_basis.get_euler().y, atan2(-to.x, -to.z)) * 2.0, -1.0, 1.0)
			c.throttle = 1.0 if car.speed < v else 0.0
			c.boost = v > 32.0
		"escape":
			if car.hauler and car.air_time > float(App.opt("after", "1.2")):
				c.throttle = 1.0
				c.pitch = -1.0
				c.jump_pressed = App.has("flip") and car.flipping <= 0.0
				c.boost = not App.has("flip")


func _film(foes: Array[Foe]) -> void:
	var cam := Game.arena.cam
	if App.opt("cam", "side") == "chase":
		return
	cam.locked = true
	var mid := car.middle()
	var f := foes[0]
	if f.alive:
		_last = f.centre()
	if f.alive or App.has("die"):
		mid = mid.lerp(_last, float(App.opt("look", "0.5")))
	var back := float(App.opt("back", "26"))
	var dir := Vector3(0.55, 0.32, 0.8) if App.opt("cam", "side") == "side" else Vector3(0.2, 1.4, 0.5)
	cam.look_at_from_position(mid + dir.normalized() * back, mid)
