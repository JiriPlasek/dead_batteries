extends Node
## Pictures of everything that has an element: cards and tooltips, numbers and shields in a fight, the loadout, the boss.
##   tools/dev/run.sh -t 400 -r 1920x1080 tools/dev/shields.gd [--what=cards,buzzard,strider,landlord,ground,lobby]
var out := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	out = (get_script() as GDScript).resource_path.get_base_dir().path_join("../../shots/dev/").simplify_path() + "/"
	if not out.begins_with("C:"):
		out = App.opt("out", "C:/github/personal/dead_batteries/shots/dev/")
	seed(4)
	Net.host(false)
	Net.add_bot()
	for w: String in App.opt("what", "cards,buzzard,strider,landlord").split(","):
		await call("_" + w)
	get_tree().quit()


func _evening(act: int) -> Car:
	Game.run.set_physics_process(true)
	Game.run.start(act)
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO or Game.my_car() == null:
		await get_tree().process_frame
	Game.run._go(Run.P.WAVE, 0, Run.NO_CLOCK)
	Game.run.set_physics_process(false)
	await _secs(0.5)
	Game.horde.wipe()
	Game.horde.calm = false
	for s: int in Game.cars.all:
		Game.cars.all[s].safe = 1e9
	var c := Game.my_car()
	Game.driver.car = null
	return c


func _arm(c: Car, gun: String, mk := 1, sides: Array = []) -> void:
	c.build.guns.resize(1)
	c.build.guns[0].id = gun
	c.build.guns[0].mk = mk
	for g: String in sides:
		c.build.add_gun(g, c.build.guns.size())
	Game.cars.tell_build(Net.my_slot)


## Holds the trigger on somebody and takes pictures while the numbers fly.
func _shoot(c: Car, f: Foe, name_: String, secs := 1.4, shots := 3) -> void:
	for n in shots:
		var t := 0.0
		while t < secs / shots:
			t += get_process_delta_time()
			if f.alive:
				c.control.aim = f.centre()
				c.arsenal.haste = 0.0
			c.control.fire = true
			c.hp = c.max_hp()
			await get_tree().process_frame
		await App.shot(out + "el_%s_%d.jpg" % [name_, n])
	c.control.fire = false


func _in_front(c: Car, id: String, far: float, side := 0.0, up := 0.0) -> Foe:
	var fwd := -Game.cam.global_basis.z
	fwd = Vector3(fwd.x, 0.0, fwd.z).normalized()
	var p := c.global_position + fwd * far + fwd.cross(Vector3.UP) * side
	p.y = Game.ground(p) + up
	var f := Game.horde.spawn(id, p)
	f.state = Foe.S.MOVE
	f.max_hp *= 40.0
	f.hp = f.max_hp
	return f


func _buzzard() -> void:
	var c := await _evening(0)
	_arm(c, "jumper_cables", 3, ["hairspray_torch", "nail_gun"])
	await _secs(0.6)
	var all: Array[Foe] = []
	for i in 4:
		all.append(_in_front(c, "buzzard", 9.0 + i, (i - 1.5) * 3.0, 3.0))
	all.append(_in_front(c, "shambler", 8.0, 2.0))
	await _secs(0.4)
	await _shoot(c, all[1], "buzzard")
	_press("team")
	await _secs(0.4)
	_press("ready")
	await _secs(0.4)
	await App.shot(out + "el_tab.jpg")
	Input.action_release(&"team")


func _press(what: String) -> void:
	var e := InputEventAction.new()
	e.action = what
	e.pressed = true
	Input.parse_input_event(e)


func _strider() -> void:
	var c := await _evening(1)
	_arm(c, "hairspray_torch", 3, ["jumper_cables"])
	await _secs(0.6)
	var f := _in_front(c, "strider", 12.0)
	await _secs(0.4)
	await _shoot(c, f, "strider")
	_arm(c, "coat_hanger_railgun", 5)
	await _shoot(c, f, "railgun", 2.4, 4)


func _ground() -> void:
	var c := await _evening(1)
	var k := 0
	for kind: String in Shots.GROUND:
		var p := c.global_position + Vector3(-12.0 + 6.0 * k, 0.0, -11.0).rotated(Vector3.UP, Game.cam.yaw)
		p.y = Game.ground(p)
		Game.shots.zone(kind, p, 2.6, 6.0, 0.0, 0, true)
		k += 1
	await _secs(1.0)
	await App.shot(out + "el_ground.jpg")
	print("on the ground from left to right: ", Shots.GROUND.keys())


func _landlord() -> void:
	var c := await _evening(1)
	Game.run.set_physics_process(true)
	Game.run._go(Run.P.RISE, 3, 0.05)
	while Game.run.phase != Run.P.BOSS or Game.boss == null or not Game.boss.awake:
		await get_tree().process_frame
	await _secs(2.0)
	Game.driver.car = null
	_arm(c, "coat_hanger_railgun", 2)
	var f: Foe = Game.horde.parts[0]
	for p: Foe in Game.horde.parts:
		if p.centre().distance_to(c.global_position) < f.centre().distance_to(c.global_position):
			f = p
	await _shoot(c, f, "landlord", 2.0, 3)


func _cards() -> void:
	Game.run.start(0)
	Game.main.menu.visible = false
	await _secs(1.0)
	var run := Game.run
	run.earned[Net.my_slot] = 2400
	var shop: Shop = run.shops[Net.my_slot]
	shop.visit = 3
	var ui := Game.main.shop
	run._go(Run.P.SHOP, 0, Run.NO_CLOCK)
	while not ui.is_open():
		await get_tree().process_frame
	shop.give("gun", "hairspray_torch")
	shop.give("item", "gas_mask")
	var n := 0
	for r: Array in [["jumper_cables", "hairspray_torch", "coat_hanger_railgun", "gas_mask", "frayed_wiring"], ["magnifying_glass", "soldering_beam", "glue_gun", "smokes", "chemistry"]]:
		for i in 5:
			var o := shop.offers[i]
			var id := str(r[i])
			if not Content.guns.has(id) and not Content.items.has(id):
				print("no such thing: ", id)
				id = "nail_gun"
			o.kind = "gun" if Content.guns.has(id) else "item"
			o.id = id
			o.price = shop.price_for(o.kind, o.id)
			o.sold = false
		ui._fill(true)
		await _secs(1.4)
		await App.shot(out + "el_cards_%d.jpg" % n)
		n += 1
		ui._cards[0].grab_focus()
		await _secs(0.4)
		await App.shot(out + "el_cards_%d.jpg" % n)
		n += 1


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout
