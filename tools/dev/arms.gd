extends Node
## Tries weapons and items on a crowd that stands still.
##   --do=guns  --ids=the_finger,plughole --mk=1,3,5   pictures of the guns at work
##   --do=items [--ids=...]                            does every item do what it says? PASS or FAIL for each
##   --do=look --ids=gnome,knife_drawer                pictures of what is bolted on
const OUT := "C:/github/personal/dead_batteries/shots/dev/"
const SPOT := Vector3(-150, 0, -30)

var a: Arena
var h: Horde
var c: Car
var bad := 0


func _ready() -> void:
	Net.host(false)
	a = Game.arena
	a.open(0)
	h = Game.horde
	h.calm = true
	h.hp_scale = 1.0
	for t in 20:
		await get_tree().process_frame
	match App.opt("do", "guns"):
		"guns":
			await _guns()
		"items":
			await _items()
		"look":
			await _look()
	print("ARMS done, bad ", bad)
	get_tree().quit()


func _fresh(build: Build, yaw := 0.9) -> void:
	h.wipe()
	h.clear()
	h.open(a.map.data)
	h.calm = true
	Game.shots.clear()
	a.cars.clear()
	await get_tree().process_frame
	var at := SPOT
	at.y = a.map.data.height(at.x, at.z)
	c = a.cars.spawn(0, build, Transform3D(Basis(Vector3.UP, yaw), at + Vector3(0, 0.8, 0)))
	Game.driver.car = null
	c.control.clear()
	for t in 40:
		await get_tree().physics_frame
	c.safe = 1e9


func _build(guns: Array, items := {}) -> Build:
	var b := Build.start(App.opt("car", "repo"))
	b.guns.clear()
	for g: Array in guns:
		var m := Build.Mount.new()
		m.id = g[0]
		m.mk = g[1]
		b.guns.append(m)
	for k: String in items:
		b.items[k] = items[k]
	b.recompute()
	return b


## A block of them, `n` strong, at a distance in front of the car.
func _crowd(n: int, dist: float, id := "shambler", gap := 2.0) -> Array[Foe]:
	var out: Array[Foe] = []
	var fwd := -c.global_basis.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var side := fwd.cross(Vector3.UP)
	var row := int(ceil(sqrt(n)))
	for i in n:
		var p := c.global_position + fwd * (dist + (i / row) * gap) + side * ((i % row) - (row - 1) * 0.5) * gap
		p.y = Game.ground(p)
		var f := h.spawn(id, p, false)
		if f:
			f.state = Foe.S.MOVE
			f.t = 9.0
			out.append(f)
	return out


func _hold(list: Array[Foe], at: Dictionary) -> void:
	for f in list:
		if f.alive and f.state == Foe.S.MOVE and at.has(f.id) and f.vel.length() < 6.0:
			f.pos = at[f.id]
			f.vel = Vector3.ZERO


func _wait(secs: float) -> void:
	var t := 0.0
	while t < secs:
		await get_tree().physics_frame
		t += 1.0 / Engine.physics_ticks_per_second


func _guns() -> void:
	var ids := App.opt("ids", "the_finger,magnifying_glass,plughole").split(",")
	for id in ids:
		for mk in App.opt("mk", "1,3,5").split(","):
			await _fresh(_build([[id, int(mk)]]))
			var fwd := -c.global_basis.z
			var list := _crowd(int(App.opt("n", "25")), 22.0, App.opt("foe", "shambler"))
			var places := {}
			for f in list:
				places[f.id] = f.pos
			var aim := c.global_position + fwd * 26.0
			aim.y = Game.ground(aim) + 0.6
			a.cam.locked = true
			a.cam.current = true
			a.cam.fov = 62.0
			var eye := c.global_position - fwd * 7.5 + Vector3.UP * 3.6 + fwd.cross(Vector3.UP) * 1.5
			a.cam.look_at_from_position(eye, aim + Vector3.UP * 2.5)
			c.control.aim = aim
			c.control.fire = true
			var hp0 := 0.0
			for f in list:
				hp0 += f.hp
			var shots := int(App.opt("shots", "7"))
			var every := float(App.opt("every", "0.22"))
			for n in shots:
				var t := 0.0
				while t < every:
					await get_tree().physics_frame
					t += 1.0 / Engine.physics_ticks_per_second
					_hold(list, places)
					c.control.aim = aim
				await App.shot(OUT + "arm_%s_%s_%d.jpg" % [id, mk, n])
			c.control.fire = false
			await _wait(1.0)
			var left := 0.0
			var alive := 0
			for f in list:
				if f.alive:
					left += f.hp
					alive += 1
			print("GUN %s mk%s  hp %d -> %d  alive %d of %d" % [id, mk, hp0, left, alive, list.size()])
			await _wait(2.0)


func _look() -> void:
	for id in App.opt("ids", "gnome,knife_drawer").split(","):
		for car in App.opt("cars", "repo").split(","):
			App.opts["car"] = car
			await _fresh(_build([["staple_gun", 1]], {id: int(App.opt("count", "1"))}))
			a.cam.locked = true
			a.cam.current = true
			a.cam.fov = 40.0
			var fwd := -c.global_basis.z
			var side := fwd.cross(Vector3.UP)
			a.cam.look_at_from_position(c.global_position - fwd * 6.5 + side * 5.0 + Vector3.UP * 3.6, c.global_position + Vector3.UP * 1.1)
			await _wait(0.4)
			await App.shot(OUT + "look_%s_%s.jpg" % [id, car])


func _say(ok: bool, id: String, what: String) -> void:
	if not ok:
		bad += 1
	print("%s %s: %s" % ["PASS" if ok else "FAIL", id, what])


func _hp(list: Array[Foe]) -> float:
	var s := 0.0
	for f in list:
		s += maxf(f.hp, 0.0) if f.alive else 0.0
	return s


## One item at a time, against the same thing without it where that makes sense.
func _items() -> void:
	var only := App.opt("ids").split(",", false)
	var tests: Array[String] = ["burnt_rubber", "gnome", "mousetraps", "missile_board", "payphone", "katana", "player_two", "magnum", "steel_toes",
		"earls_smoke", "earls_boot", "knife_drawer", "saucer_tap", "first_aid", "accounting", "prybar", "spare_key"]
	for id in tests:
		if not only.is_empty() and id not in only:
			continue
		await _item(id)


func _item(id: String) -> void:
	await _fresh(_build([["staple_gun", 1]], {id: 1}))
	match id:
		"burnt_rubber":
			var list := _crowd(16, 14.0, "bloater")
			for f in list:
				f.hp = 5000.0
			c.control.throttle = 1.0
			await _wait(0.5)
			c.control.slide = true
			c.control.steer = 1.0
			await _wait(2.2)
			var n := 0
			for z in Game.shots.zones:
				if z.kind == "fire":
					n += 1
			c.control.clear()
			_say(n >= 4, id, "%d patches of fire behind the car" % n)
		"gnome":
			var list := _crowd(9, 16.0, "gunhand")
			var before := _hp(list)
			await _wait(8.0)
			_say(c.gadgets._gnome != null and _hp(list) < before - 40.0, id, "crowd %d -> %d health in 8 s" % [before, _hp(list)])
		"mousetraps":
			c.control.throttle = 1.0
			c.control.boost = true
			await _wait(1.6)
			var laid := c.gadgets._traps.size()
			c.control.clear()
			var at := c.gadgets._traps[0].pos if laid > 0 else Vector3.ZERO
			var f := h.spawn("gunhand", at, false)
			f.state = Foe.S.MOVE
			await _wait(0.6)
			_say(laid >= 3 and (not f.alive or f.hp < f.max_hp - 30.0), id, "%d traps, the one who stepped on one has %d left" % [laid, f.hp if f.alive else 0.0])
		"missile_board":
			var list := _crowd(9, 24.0, "bloater")
			for f in list:
				f.hp = 5000.0
				f.max_hp = 5000.0
			var before := _hp(list)
			await _wait(16.0)
			_say(_hp(list) < before - 100.0, id, "crowd lost %d in 16 s" % (before - _hp(list)))
		"payphone":
			c.safe = 0.0
			a.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
			await _wait(0.1)
			var up := c.alive and c.hp > c.max_hp() * 0.4
			c.safe = 0.0
			a.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
			await _wait(0.1)
			_say(up and not c.alive, id, "first time up again: %s, second time down: %s" % [up, not c.alive])
		"katana":
			var list := _crowd(9, 9.0, "gunhand")
			var before := _hp(list)
			c.control.jump = true
			c.control.jump_pressed = true
			await _wait(0.2)
			c.control.jump = false
			await _wait(0.08)
			c.control.pitch = -1.0
			c.control.jump = true
			c.control.jump_pressed = true
			await _wait(0.1)
			var blades := 0
			for s in Game.shots.shots:
				if s.kind == "blade":
					blades += 1
			await App.shot(OUT + "item_katana.jpg")
			await _wait(1.2)
			c.control.clear()
			_say(blades == 1 and _hp(list) < before - 60.0, id, "%d blade, crowd %d -> %d" % [blades, before, _hp(list)])
		"player_two":
			var list := _crowd(1, 12.0, "bloater")
			list[0].hp = 90000.0
			var hold := {list[0].id: list[0].pos}
			c.control.aim = list[0].centre()
			c.control.fire = true
			for t in 360:
				await get_tree().physics_frame
				_hold(list, hold)
				c.control.aim = list[0].centre()
			var with := 90000.0 - list[0].hp
			await _fresh(_build([["staple_gun", 1]]))
			list = _crowd(1, 12.0, "bloater")
			list[0].hp = 90000.0
			hold = {list[0].id: list[0].pos}
			c.control.fire = true
			for t in 360:
				await get_tree().physics_frame
				_hold(list, hold)
				c.control.aim = list[0].centre()
			var without := 90000.0 - list[0].hp
			c.control.clear()
			_say(with > without * 1.35 and with < without * 1.9, id, "%d damage against %d without" % [with, without])
		"magnum":
			var list := _crowd(16, 9.0, "gunhand", 1.6)
			for f in list:
				f.hp = 900.0
				f.max_hp = 900.0
			var first := list[1]
			h.hit(first, 1.0, Foe.LIFT, -c.global_basis.z, 200.0, 0)
			await _wait(1.0)
			var hurt := 0
			for f in list:
				if f != first and f.hp < 899.0:
					hurt += 1
			_say(hurt >= 2, id, "one thrown, %d others hurt" % hurt)
		"steel_toes":
			var list := _crowd(1, 5.0, "bloater")
			list[0].hp = 9000.0
			c.battery = 20.0
			c.flipping = 0.4
			c.place(Transform3D(c.global_basis, c.global_position + Vector3.UP * 0.3), -c.global_basis.z * 20.0)
			c.flipping = 0.4
			await _wait(0.35)
			_say(c.battery > 26.0, id, "battery 20 -> %d" % c.battery)
		"earls_smoke":
			var list := _crowd(4, 3.5, "bloater")
			for f in list:
				f.hp = 9000.0
			await _wait(3.0)
			_say(_hp(list) < 36000.0 - 90.0, id, "four of them lost %d in 3 s" % (36000.0 - _hp(list)))
		"earls_boot":
			var list := _crowd(9, 26.0, "bloater", 1.8)
			for f in list:
				f.hp = 3000.0
			c.control.throttle = 1.0
			c.control.boost = true
			await _wait(2.0)
			c.control.clear()
			var hurt := 0
			for f in list:
				if f.hp < 2999.0:
					hurt += 1
			_say(hurt >= 4, id, "%d of 9 hurt by driving into the first" % hurt)
		"knife_drawer":
			var list := _crowd(4, 2.8, "bloater", 1.4)
			for f in list:
				f.hp = 9000.0
			await _wait(3.0)
			_say(_hp(list) < 36000.0 - 100.0 and c.gadgets._knives.size() == 3, id, "%d knives, crowd lost %d" % [c.gadgets._knives.size(), 36000.0 - _hp(list)])
		"saucer_tap":
			var list := _crowd(6, -9.0, "shambler")
			var from := list[0].pos
			c.control.throttle = 1.0
			c.control.boost = true
			await _wait(1.0)
			c.control.clear()
			_say(list[0].pos.distance_to(from) > 8.0, id, "pulled along %.1f m" % list[0].pos.distance_to(from))
		_:
			print("SKIP ", id, ": see tools/dev/flow.gd")
