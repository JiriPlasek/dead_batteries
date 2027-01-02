extends Node
## Plays through the menus the way a person would, with real key presses.  Needs --full.
## GUARDS main.gd run/run.gd room/ ui/menu.gd ui/shop_ui.gd ui/spoils_ui.gd run/spoils.gd run/shop.gd fight/fight.gd core/inputs.gd :: -t 560 window --full
const OUT := "C:/github/personal/dead_batteries/shots/dev/"
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var t0 := Time.get_ticks_msec()
	await _until(func() -> bool: return Game.main.menu.view == Menu.V.MAIN, 90.0, "the title appears")
	print("title after %.1f s" % ((Time.get_ticks_msec() - t0) * 0.001))
	await _secs(1.0)
	await App.shot(OUT + "flow_title.jpg")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.PLACE, 10.0, "Enter on PLAY ALONE starts a run")
	_ok(not Game.main.menu.visible, "the menu is gone")
	_ok(Input.mouse_mode == Input.MOUSE_MODE_CAPTURED, "the mouse belongs to the game")
	_ok(Game.room.shown and Game.placing.puts.has(0) and Game.my_car() == null, "my car is in my hand")
	await _secs(0.8)
	var spot := Game.placing.puts[0].spot
	for i in 12:
		_move(Vector2(30, -14))
		await get_tree().process_frame
	await _secs(0.5)
	_ok(Game.placing.puts[0].spot.distance_to(spot) > 5.0, "the mouse moves the hand (%.0f m on the map)" % Game.placing.puts[0].spot.distance_to(spot))
	_key(KEY_ESCAPE)
	await _secs(0.4)
	_ok(get_tree().paused and Game.main.menu.view == Menu.V.PAUSE, "Escape pauses with the car in the hand")
	await App.shot(OUT + "flow_hand_pause.jpg")
	_key(KEY_ESCAPE)
	await _secs(0.4)
	_ok(not get_tree().paused and Game.placing.puts.has(0), "and gives it back")
	await App.shot(OUT + "flow_hand.jpg")
	_mouse(MOUSE_BUTTON_LEFT, true)
	await _secs(0.08)
	_mouse(MOUSE_BUTTON_LEFT, false)
	var clicked := Time.get_ticks_msec()
	await _until(func() -> bool: return Game.my_car() != null, 2.0, "a click puts it down")
	await _until(func() -> bool: return not Game.room.shown and Game.driver.active, 4.0, "and I drive")
	print("       %.1f s from the click to driving" % ((Time.get_ticks_msec() - clicked) * 0.001))
	_ok(Game.crew.big, "the people are as big as houses")
	var me := Game.my_car()
	await _secs(0.3)
	var start := me.global_transform
	_hold(KEY_W, true)
	await _secs(2.0)
	_ok(me.speed > 15.0, "W drives (%.0f m/s)" % me.speed)
	await App.shot(OUT + "flow_drive.jpg")
	_hold(KEY_SHIFT, true)
	await _secs(0.8)
	_ok(me.boosting and me.speed > 30.0, "Shift is nitro (%.0f m/s)" % me.speed)
	_hold(KEY_SHIFT, false)
	# Jumping where it was put down, on the flat: racing up a hill it may touch the ground again before the second press.
	me.place(start)
	await _secs(0.5)
	await _until(func() -> bool: return me.grounded, 4.0, "all four wheels are down")
	var up := me.linear_velocity.y
	_key(KEY_SPACE)
	await _secs(0.12)
	_ok(not me.grounded and me.linear_velocity.y > up + 3.0, "Space jumps (%.1f m/s up)" % (me.linear_velocity.y - up))
	await _secs(0.2)
	_key(KEY_SPACE)
	await _secs(0.15)
	_ok(me.flipping > 0.0, "Space again with W flips")
	await _secs(1.5)
	_hold(KEY_W, false)
	_mouse(MOUSE_BUTTON_LEFT, true)
	await _secs(0.4)
	_ok(me.control.fire, "left mouse fires")
	_mouse(MOUSE_BUTTON_LEFT, false)
	var stock := me.arsenal.special_stock
	_mouse(MOUSE_BUTTON_RIGHT, true)
	await _secs(0.2)
	_mouse(MOUSE_BUTTON_RIGHT, false)
	_ok(me.arsenal.special_stock < stock, "right mouse uses the special")
	var yaw := Game.cam.yaw
	var m := InputEventMouseMotion.new()
	m.screen_relative = Vector2(200, 0)
	m.relative = Vector2(200, 0)
	Input.parse_input_event(m)
	await _secs(0.1)
	_ok(absf(angle_difference(yaw, Game.cam.yaw)) > 0.1, "the mouse turns the camera")
	# Pause
	_key(KEY_ESCAPE)
	await _secs(0.3)
	_ok(get_tree().paused and Game.main.menu.view == Menu.V.PAUSE, "Escape pauses a solo game")
	var now := Net.now()
	var left := Game.run.left()
	await _secs(1.0)
	_ok(absf(Net.now() - now) < 0.001 and absf(Game.run.left() - left) < 0.001, "the clock stops too")
	await App.shot(OUT + "flow_pause.jpg")
	_key(KEY_ESCAPE)
	await _secs(0.3)
	_ok(not get_tree().paused and not Game.main.menu.visible, "Escape again carries on")
	_ok(Net.now() - now < 1.0, "and no time was lost")
	# Into a wave with a break in it
	Game.run._go(Run.P.WAVE, 0, 6.0)
	await _clear()
	await _until(func() -> bool: return Game.run.phase == Run.P.SHOP, 10.0, "the wave ends and the shop opens")
	Game.run.earned[0] = int(Game.run.earned[0]) + 2000
	await _until(func() -> bool: return Game.main.shop.is_open(), 6.0, "the shop is on the screen")
	_ok(Input.mouse_mode == Input.MOUSE_MODE_VISIBLE, "with a mouse pointer")
	await _secs(1.2)
	await App.shot(OUT + "flow_shop.jpg")
	var things := me.build.guns.size() + me.build.items.size()
	var cash := Game.run.money_of(0)
	_key(KEY_ENTER)
	await _secs(1.2)
	_ok(Game.run.money_of(0) < cash and (me.build.guns.size() + me.build.items.size() > things or me.build.guns[0].mk > 1), "Enter buys the first card ($%d spent)" % (cash - Game.run.money_of(0)))
	await App.shot(OUT + "flow_bought.jpg")
	_key(KEY_R)
	await _until(func() -> bool: return Game.run.phase == Run.P.WAVE and Game.run.wave == 1, 4.0, "R ends the break")
	_ok(not Game.main.shop.is_open() and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED, "the shop is gone and the mouse drives again")
	_ok(me.arsenal.barrels.size() == me.build.guns.size(), "everything I bought is on the roof")
	# The last wave of the act, the table with the loot, and going on
	Game.run._go(Run.P.WAVE, Run.WAVES - 1, 3.0)
	await _clear()
	await _until(func() -> bool: return Game.run.phase == Run.P.SHOP, 8.0, "the last wave ends")
	await _until(func() -> bool: return Game.main.shop.is_open(), 6.0, "one more visit to the shop")
	_key(KEY_R)
	await _until(func() -> bool: return Game.run.phase in [Run.P.RISE, Run.P.SPOILS], 4.0, "then the end of the act")
	if Game.run.phase == Run.P.RISE:
		await _until(func() -> bool: return Game.run.phase == Run.P.BOSS, 12.0, "somebody large gets up")
		await _secs(0.4)
		_ok(Game.driver.active and Game.cam.enabled and not Game.cam.locked, "keys and mouse are mine the moment he stands")
		yaw = Game.cam.yaw
		_move(Vector2(200, 0))
		await _secs(0.1)
		_ok(absf(angle_difference(yaw, Game.cam.yaw)) > 0.1, "the mouse turns the camera without a trip to the menu")
		await _secs(1.5)
		await App.shot(OUT + "flow_boss.jpg")
		me.safe = 1e9
		Game.run.boss_died()
	var sp := Game.run.spoils
	await _until(func() -> bool: return Game.main.spoils.is_open(), 12.0, "the loot is laid out")
	await _until(func() -> bool: return sp.state == Spoils.S.VOTE, 8.0, "and can be picked")
	await _until(func() -> bool: return sp.dale >= 0, 12.0, "Dale has his eye on something")
	await _secs(0.6)
	await App.shot(OUT + "flow_loot.jpg")
	things = me.build.guns.size() + me.build.items.size()
	var card := Game.main.spoils
	for i in 8:
		if card._cards[sp.dale].has_focus():
			break
		_key(KEY_RIGHT)
		await _secs(0.2)
	_ok(card._cards[sp.dale].has_focus(), "I want the same")
	_key(KEY_ENTER)
	await _secs(0.4)
	_key(KEY_ENTER)
	var f := Game.fight
	await _until(func() -> bool: return f.phase == Fight.F.CALL, 8.0, "so there will be a fight")
	await _until(func() -> bool: return f.phase == Fight.F.COUNT, 8.0, "we go over to the open floor")
	_ok(Game.room.shown and f.me() != null and f.all.has(Fight.DALE), "Dale and me")
	await _until(func() -> bool: return f.phase == Fight.F.GO, Fight.COUNT_SECS + 3.0, "the bell")
	_ok(Input.mouse_mode == Input.MOUSE_MODE_CAPTURED, "the mouse belongs to the fight")
	var dale := f.all[Fight.DALE]
	var z := f.me().pos
	_hold(KEY_S, true)
	await _secs(0.5)
	_hold(KEY_S, false)
	_ok(f.me().pos.distance_to(z) > 0.3, "S walks back (%.1f m)" % f.me().pos.distance_to(z))
	_hold(KEY_SHIFT, true)
	await _secs(0.3)
	_ok(f.me().state == Fighter.S.BLOCK, "Shift holds the arms up")
	_hold(KEY_SHIFT, false)
	var hp := dale.hp
	_hold(KEY_W, true)
	var t := 0.0
	while dale.hp >= hp and t < 12.0 and f.phase == Fight.F.GO:
		_mouse(MOUSE_BUTTON_LEFT, true)
		await _secs(0.05)
		_mouse(MOUSE_BUTTON_LEFT, false)
		await _secs(0.15)
		t += 0.2
	_ok(dale.hp < hp, "left mouse hits Dale (after %.1f s)" % t)
	await App.shot(OUT + "flow_fight.jpg")
	f.me().hp = 100.0
	dale.hp = 1.0
	t = 0.0
	while dale.alive() and t < 15.0:
		_mouse(MOUSE_BUTTON_LEFT, true)
		await _secs(0.05)
		_mouse(MOUSE_BUTTON_LEFT, false)
		await _secs(0.15)
		f.me().hp = 100.0
		t += 0.2
	_hold(KEY_W, false)
	_ok(not dale.alive(), "and puts him to sleep")
	await _until(func() -> bool: return f.phase == Fight.F.OVER, 5.0, "that settles it")
	await _until(func() -> bool: return not f.on() and Game.main.spoils.is_open(), 9.0, "back to the table and the cards")
	await _secs(0.8)
	await App.shot(OUT + "flow_settled.jpg")
	# The table changes into the second act
	await _until(func() -> bool: return Game.run.phase == Run.P.CHANGE, 14.0, "I have one, and the table changes")
	me = await _put_down("and I drive in the second act")
	_ok(Game.run.act == 1 and Game.arena.map.id == "area", "in Area 51½")
	_ok(me.build.guns.size() + me.build.items.size() > things or me.build.guns.any(func(g: Build.Mount) -> bool: return g.mk > 1), "with everything I had and the loot")
	await _secs(1.0)
	await App.shot(OUT + "flow_act2.jpg")
	me.safe = 1e9
	Game.run._go(Run.P.RISE, 2 * Run.WAVES - 1, Game.boss.wake_secs())
	await _until(func() -> bool: return Game.run.phase == Run.P.BOSS, 60.0, "the Landlord wants his rent")
	await _secs(2.0)
	await App.shot(OUT + "flow_boss2.jpg")
	Game.run.boss_died()
	await _until(func() -> bool: return Game.main.spoils.is_open(), 25.0, "his things are laid out")
	await _until(func() -> bool: return sp.state == Spoils.S.VOTE and sp.dale >= 0, 20.0, "Dale wants one of them")
	await _secs(0.6)
	for i in 8:
		if card._cards.any(func(c: Control) -> bool: return c.has_focus()) and not card._cards[sp.dale].has_focus():
			break
		_key(KEY_RIGHT)
		await _secs(0.2)
	_ok(not card._cards[sp.dale].has_focus(), "I want another one")
	_key(KEY_ENTER)
	await _secs(0.4)
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.OVER, 30.0, "so nobody fights, and that was the last act")
	_ok(Game.run.won, "that was a win")
	await _until(func() -> bool: return Game.main.menu.view == Menu.V.OVER, 6.0, "the results appear")
	await _secs(0.6)
	await App.shot(OUT + "flow_won.jpg")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.CHANGE and Game.run.stage == 2, 8.0, "KEEP GOING changes the table again")
	me = await _put_down("and it is Arizona again")
	_ok(Game.run.act == 0 and Game.arena.map.id == "desert", "in the first act")
	Game.run._go(Run.P.WAVE, 2 * Run.WAVES, 60.0)
	await _secs(0.5)
	me.safe = 0.0
	# Off the table
	var kit := me.build.guns.size() + me.build.items.size()
	var health := me.hp
	me.place(Transform3D(Basis.IDENTITY, Vector3(247, 1, 31)))
	await _until(func() -> bool: return Game.placing.puts.has(0) and Game.my_car() == null, 4.0, "whoever falls off the table has the car in the hand again")
	await _secs(1.2)
	await App.shot(OUT + "flow_fallen.jpg")
	_mouse(MOUSE_BUTTON_LEFT, true)
	await _secs(0.08)
	_mouse(MOUSE_BUTTON_LEFT, false)
	await _until(func() -> bool: return Game.my_car() != null and Game.my_car().alive and Game.driver.active and not Game.room.shown, 5.0, "a click puts it back and I drive on")
	me = Game.my_car()
	_ok(me.build.guns.size() + me.build.items.size() == kit and me.hp < health, "with everything on it and a few scratches (%.0f of %.0f)" % [me.hp, health])
	await App.shot(OUT + "flow_back.jpg")
	# Dying alone: one spare, then the end
	_ok(Game.run.spares == 1, "there is one spare battery")
	for i in Difficulty.spares():
		me.safe = 0.0
		Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
		_ok(me.alive, "no single blow kills a car that was whole")
		Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
		_ok(not me.alive, "enough damage kills the battery")
		await _secs(1.0)
		await App.shot(OUT + "flow_dead.jpg")
		await _until(func() -> bool: return me.alive, 6.0, "a spare battery gets fitted")
	_ok(me.dents == 1, "coming back leaves a dent")
	me.safe = 0.0
	for i in 2:
		Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
	await _until(func() -> bool: return Game.run.phase == Run.P.OVER, 6.0, "the second time it is over")
	await _until(func() -> bool: return Game.main.menu.view == Menu.V.OVER, 6.0, "the results appear")
	await _secs(0.5)
	await App.shot(OUT + "flow_over.jpg")
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.PLACE and Game.placing.puts.has(0), 8.0, "AGAIN starts another run")
	await _secs(0.6)
	_pad(JOY_BUTTON_A)
	await _until(func() -> bool: return Game.my_car() != null and Game.my_car().alive and Game.driver.active, 5.0, "A on a gamepad puts the car down as well")
	await _secs(1.0)
	_ok(Game.horde.count() == 0 and Game.run.money_of(0) == 0, "with a clean table")
	Game.main.go_home("Test.")
	await _secs(0.5)
	_ok(Game.main.menu.view == Menu.V.MAIN and Game.cars.all.is_empty() and Net.players.is_empty(), "leaving goes back to the title")
	# Bots
	Game.main.menu.open(Menu.V.MAIN)
	await _secs(0.3)
	_key(KEY_DOWN)
	await _secs(0.1)
	_key(KEY_ENTER)
	await _secs(0.4)
	_ok(Game.main.menu.view == Menu.V.LOBBY and Net.players.size() == 4, "PLAY WITH BOTS sits down with three bots")
	(Game.main.menu.find_child("HouseRules", true, false) as Button).grab_focus()
	_key(KEY_ENTER)
	await _secs(0.4)
	_ok(Game.main.menu.view == Menu.V.RULES, "HOUSE RULES opens")
	_key(KEY_RIGHT)
	await _secs(0.15)
	_key(KEY_ENTER)
	await _secs(0.2)
	_ok(HouseRules.percent("foe_hp") == 125, "an arrow gives the enemies a quarter more (%d %%)" % HouseRules.percent("foe_hp"))
	_key(KEY_ESCAPE)
	await _secs(0.4)
	_ok(Game.main.menu.view == Menu.V.LOBBY and Game.main.menu._rules_line.visible, "back in the lobby, where it says so")
	(Game.main.menu.find_child("HouseRules", true, false) as Button).grab_focus()
	await _secs(0.1)
	_key(KEY_UP)
	await _secs(0.15)
	_key(KEY_ENTER)
	await _until(func() -> bool: return Game.run.phase == Run.P.PLACE and Game.placing.puts.size() == 4, 8.0, "START: four people with a car in their hand")
	await _secs(1.0)
	await App.shot(OUT + "flow_hands.jpg")
	_key(KEY_SPACE)
	await _until(func() -> bool: return Game.cars.all.size() == 4 and Game.run.phase != Run.P.PLACE, 15.0, "four cars on the table")
	await _until(func() -> bool: return Game.driver.active, 4.0, "and I drive one of them")
	me = Game.my_car()
	Game.run._go(Run.P.WAVE, 0, 60.0)
	await _secs(3.0)
	_ok(absf(Game.horde.hp_scale - 1.25 * (1.0 + 3.0 * Director.TOUGHER) * Director.grit(0)) < 0.01, "and the enemies are as tough as the host said (x%.2f)" % Game.horde.hp_scale)
	HouseRules.reset()
	# Whether they get through to me in time is their business. Here it is only whether they come, and what happens then.
	Game.horde.calm = true
	Game.horde.wipe()
	me.safe = 0.0
	for i in 2:
		Game.cars.hurt(0, 9999.0, Vector3.ZERO, "test")
	_ok(not me.alive, "I am down in company")
	await _until(func() -> bool: return me.alive, 60.0, "a bot comes to jump-start me")
	await App.shot(OUT + "flow_bots.jpg")
	print("FLOW ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


## The next table stands, my car is in my hand again, and I put it down.
func _put_down(what: String) -> Car:
	await _secs(3.5)
	await App.shot(OUT + "flow_change.jpg")
	await _until(func() -> bool: return Game.run.phase == Run.P.PLACE and Game.placing.puts.has(0), 45.0, "my car is in my hand again")
	await _secs(1.2)
	_mouse(MOUSE_BUTTON_LEFT, true)
	await _secs(0.08)
	_mouse(MOUSE_BUTTON_LEFT, false)
	await _until(func() -> bool: return Game.my_car() != null and Game.my_car().alive and Game.driver.active, 10.0, what)
	return Game.my_car()


func _ok(v: bool, what: String) -> void:
	print("  ok   " if v else "  BAD  ", what)
	bad += 0 if v else 1


## Nobody goes home any more: when the bell has gone, whoever is left has to be dead before the shop opens.
func _clear() -> void:
	var t := 0.0
	while not Game.run.after_the_bell() and t < 15.0:
		await get_tree().process_frame
		t += get_process_delta_time()
	_ok(Game.run.phase == Run.P.WAVE, "the bell alone does not end a wave (%d of them left)" % Game.horde.count())
	Game.horde.wipe()


func _until(f: Callable, secs: float, what: String) -> void:
	var t := 0.0
	while t < secs:
		if f.call():
			_ok(true, "%s (%.1f s)" % [what, t])
			return
		await get_tree().process_frame
		t += get_process_delta_time()
	_ok(false, what)


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _hold(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = down
	Input.parse_input_event(e)


func _key(k: Key) -> void:
	_hold(k, true)
	await get_tree().create_timer(0.06, true, false, true).timeout
	_hold(k, false)


func _move(by: Vector2) -> void:
	var m := InputEventMouseMotion.new()
	m.screen_relative = by
	m.relative = by
	Input.parse_input_event(m)


func _pad(b: JoyButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = b
		e.pressed = down
		Input.parse_input_event(e)
		await get_tree().create_timer(0.08, true, false, true).timeout


func _mouse(b: MouseButton, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = b
	e.pressed = down
	e.position = Vector2(700, 400)
	Input.parse_input_event(e)
