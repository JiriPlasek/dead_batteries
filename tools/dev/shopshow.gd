extends Node
## Goes shopping with real presses and photographs every step.  --size is run.sh's -r
##   --money=900 --visit=2 --people=1 --what=buy,crate,swap,spoils
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(App.opt("seed", "3")))
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("people", "1")) - 1:
		Net.add_bot()
	Game.run.start(0)
	await _secs(1.0)
	var run := Game.run
	var me := Net.my_slot
	run.earned[me] = int(App.opt("money", "900"))
	var shop: Shop = run.shops[me]
	shop.visit = int(App.opt("visit", "2")) - 1
	run.wave = 0
	var what := App.opt("what", "buy,crate,swap").split(",")
	var ui := Game.main.shop
	if "buy" in what or "crate" in what or "swap" in what:
		run._go(Run.P.SHOP, 0, 45.0 if App.has("clock") else Run.NO_CLOCK)
		var t0 := Time.get_ticks_msec()
		while not ui.is_open():
			await get_tree().process_frame
		print("shop open after %.1f s, %d fps" % [(Time.get_ticks_msec() - t0) * 0.001, Engine.get_frames_per_second()])
		await _secs(0.45)
		await App.shot(OUT + "shop_open.jpg")
		await _secs(0.8)
		await App.shot(OUT + "shop_open2.jpg")
	if "buy" in what:
		_press(ui._cards[0])
		await _secs(0.12)
		await App.shot(OUT + "shop_buy1.jpg")
		await _secs(0.25)
		await App.shot(OUT + "shop_buy2.jpg")
		await _secs(1.0)
		_press(ui._cards[3])
		await _secs(0.22)
		await App.shot(OUT + "shop_buy3.jpg")
		await _secs(0.9)
		ui._keep(4)
		await _secs(0.4)
		await App.shot(OUT + "shop_buy4.jpg")
	if "crate" in what:
		run.crates[me] = 2
		ui._refresh()
		_press(ui._crate)
		await _secs(0.7)
		await App.shot(OUT + "crate_1.jpg")
		await _secs(1.2)
		await App.shot(OUT + "crate_2.jpg")
		await _secs(0.85)
		await App.shot(OUT + "crate_3.jpg")
		await _secs(0.12)
		await App.shot(OUT + "crate_4.jpg")
		await _secs(0.9)
		await App.shot(OUT + "crate_5.jpg")
		_press(ui._show._keep)
		await _secs(0.6)
		await App.shot(OUT + "crate_6.jpg")
	if "swap" in what:
		var b: Build = run.shops[me].build()
		for id: String in ["staple_gun", "saw_launcher", "glue_gun", "jumper_cables"]:
			if b.guns.size() < 4 and shop.owned(id) < 0:
				shop.give("gun", id)
		ui._fill(false)
		ui._bench.put_car(shop.build(), Game.my_car().look)
		run.earned[me] = 5000
		shop.offers[0].id = "the_finger"
		shop.offers[0].price = shop.price_for("gun", "the_finger")
		shop.offers[0].sold = false
		ui._fill(false)
		await _secs(0.5)
		_press(ui._cards[0])
		await _secs(0.5)
		await App.shot(OUT + "swap_1.jpg")
		_press(ui._mounts[2])
		await _secs(0.5)
		await App.shot(OUT + "swap_2.jpg")
		_press(ui._mounts[2])
		await _secs(0.4)
		await App.shot(OUT + "swap_3.jpg")
	if "tips" in what:
		# With a real mouse: what one sees when pointing at the things one owns.
		if not ui.is_open():
			run._go(Run.P.SHOP, 0, Run.NO_CLOCK)
			while not ui.is_open():
				await get_tree().process_frame
		for id: String in ["tape", "tape", "tape", "wellies", "wellies", "prybar", "prybar", "prybar", "cooking_wine", "accounting", "duck", "duck", "missile_board", "spare_key", "earls_hat", "gnome", "smokes", "receipt"]:
			shop.give("item", id)
		for id: String in ["staple_gun", "saw_launcher", "boomstick"]:
			shop.give("gun", id)
		ui._fill(false)
		await _secs(0.8)
		var n := 0
		for p: Vector2 in [Vector2(140, 686), Vector2(560, 686), Vector2(190, 776), Vector2(70, 822), Vector2(116, 822), Vector2(210, 822), Vector2(300, 822), Vector2(530, 822), Vector2(1400, 60)]:
			_mouse(p)
			await _secs(0.35)
			await App.shot(OUT + "tip_%d.jpg" % n)
			print("tip %d at %s: %s" % [n, p, ui._tip._head if ui._tip.visible else "none"])
			n += 1
		# And without one.
		ui._owned.grab_focus()
		await _secs(0.2)
		print("focus: ", ui._tip._head if ui._tip.visible else "none")
		for i in 3:
			var e := InputEventAction.new()
			e.action = &"ui_right"
			e.pressed = true
			get_viewport().push_input(e)
			await _secs(0.15)
			print("right: ", ui._tip._head if ui._tip.visible else "none")
	if "again" in what:
		# What the cards say about things one already has.
		if not ui.is_open():
			run._go(Run.P.SHOP, 0, Run.NO_CLOCK)
			while not ui.is_open():
				await get_tree().process_frame
		for id: String in App.opt("have", "katana,tape,tape,life_jacket,life_jacket,ph40,bull").split(","):
			shop.give("item", id)
		shop.give("gun", "boomstick")
		var rounds: Array[Array] = [["nail_gun", "saw_launcher", "katana", "life_jacket", "chemistry"], ["boomstick", "the_finger", "ph40", "bull", "antigrav"], ["nail_gun", "drain", "tape", "player_two", "receipt"]]
		var many := 0
		for r: Array in rounds:
			for i in 5:
				var o := shop.offers[i]
				o.kind = "gun" if i < 2 else "item"
				o.id = str(r[i]) if Content.guns.has(str(r[i])) or Content.items.has(str(r[i])) else ("nail_gun" if i < 2 else "tape")
				o.price = shop.price_for(o.kind, o.id)
				o.sold = false
			ui._fill(true)
			await _secs(1.3)
			var which: Array = [0, 1, 2, 3, 4] if many == 0 else [0, 2, 3]
			for i: int in which:
				ui._cards[i].grab_focus()
				await _secs(0.35)
				await App.shot(OUT + "again_%02d.jpg" % many)
				many += 1
	if "spoils" in what:
		if App.has("rich"):
			for id: String in ["katana", "earls_hat", "player_two", "hoard", "spare_key", "chemistry", "skull", "earls_boot", "earls_smoke"]:
				shop.give("item", id)
		run._go(Run.P.SPOILS, 0, Run.NO_CLOCK)
		run.spoils.until = Net.now() + 0.5
		await _secs(2.4)
		await App.shot(OUT + "spoils_1.jpg")
		_press(Game.main.spoils._cards[1])
		await _secs(6.5)
		await App.shot(OUT + "spoils_2.jpg")
		_press(Game.main.spoils._cards[1])
		for i in 8:
			await _secs(1.2)
			await App.shot(OUT + "spoils_%d.jpg" % (3 + i))
	print("money %d, guns %s, items %s" % [run.money_of(me), str(shop.build().pack()["g"]), str(shop.build().items)])
	get_tree().quit()


func _mouse(p: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = p
	e.global_position = p
	get_viewport().push_input(e, true)


func _press(b: Button) -> void:
	b.grab_focus()
	b.pressed.emit()


func _secs(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout
