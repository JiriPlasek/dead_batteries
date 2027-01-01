extends Node
## Pictures of what came with the three settings: the count after the bell, going flat, dents, spares, the medal, the shop, and a boss
## who has had enough.
##   tools/dev/run.sh -t 300 -r 1920x1080 tools/dev/hardshow.gd [--what=bell,flat,dents,dead,shop,temper] [--level=norm]
var out := ""
var me: Car


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	out = App.opt("out", "C:/github/personal/dead_batteries/shots/dev/")
	seed(4)
	Career.beaten("norm", 1500.0, "repo", 1)
	Net.host(false)
	Net.add_bot()
	Net.players[1].medal = 2
	Game.run.start(int(App.opt("act", "0")))
	Game.main.menu.visible = false
	while Game.run.phase != Run.P.INTRO or Game.my_car() == null:
		await get_tree().process_frame
	me = Game.my_car()
	Game.driver.car = null
	for w: String in App.opt("what", "bell,flat,dents,dead,shop").split(","):
		await call("_" + w)
	get_tree().quit()


func _bell() -> void:
	Game.run._go(Run.P.WAVE, 1, 2.0)
	await _secs(0.4)
	for c: Car in Game.cars.all.values():
		c.safe = 99.0
	for i in 9:
		var a := TAU * i / 9.0
		Game.horde.spawn(["shambler", "gunhand", "sprinter"][i % 3], Game.horde.spot_near(me.global_position + Vector3(cos(a), 0, sin(a)) * (26.0 + 9.0 * i), 0.0, 8.0))
	await _secs(2.2)
	await App.shot(out + "hard_bell_0.jpg")
	await _secs(1.6)
	await App.shot(out + "hard_bell_1.jpg")
	await _secs(12.0)
	await App.shot(out + "hard_bell_2.jpg")
	Game.horde.wipe()
	await _secs(1.0)


func _flat() -> void:
	Game.run._go(Run.P.WAVE, 1, 500.0)
	await _secs(0.3)
	Game.run.set_physics_process(false)
	Game.horde.wipe()
	await _secs(0.3)
	for i in 12:
		Game.horde.spawn("shambler", Game.horde.spot_near(me.global_position, 60.0, 120.0))
	me.safe = 0.0
	me.hp = me.max_hp() * 0.8
	me.battery = me.build.battery
	var n := Game.run.nerve
	n.clear()
	n.quiet[me.slot] = Difficulty.at().nerve - 2.4
	await _watch(0.5)
	await App.shot(out + "hard_flat_0.jpg")
	await _watch(4.0)
	await App.shot(out + "hard_flat_1.jpg")
	await _watch(3.5)
	await App.shot(out + "hard_flat_2.jpg")
	n.clear()
	Game.run.set_physics_process(true)
	Game.horde.wipe()


func _watch(secs: float) -> void:
	var t := 0.0
	while t < secs:
		Game.run.nerve.watch(1.0 / 120.0)
		for f in Game.horde.list:
			f.stuck = 1.0
		await get_tree().physics_frame
		t += 1.0 / 120.0


func _dents() -> void:
	Game.run._go(Run.P.WAVE, 1, 500.0)
	await _secs(0.3)
	me.safe = 99.0
	me.dents = 3
	me.hp = me.max_hp() * 0.55
	await _secs(0.6)
	await App.shot(out + "hard_dents.jpg")


func _dead() -> void:
	Game.horde.wipe()
	var you := Game.cars.get_car(1)
	you.place(me.global_transform.translated_local(Vector3(3.5, 0.2, -12)), Vector3.ZERO)
	me.safe = 0.0
	me.dents = 0
	for i in 2:
		Game.cars.hurt(0, 9999.0, me.global_position, "sheriff")
	await _secs(1.4)
	await App.shot(out + "hard_dead_team.jpg")
	Game.cars.revive(0, Difficulty.at().revive_hp)
	await _secs(0.5)
	await App.shot(out + "hard_up.jpg")


func _shop() -> void:
	me.safe = 99.0
	me.dents = 2
	me.hp = me.max_hp() * 0.6
	Game.run.earned[0] = 900
	Game.run._go(Run.P.SHOP, 1, 500.0)
	await _secs(4.5)
	await App.shot(out + "hard_shop.jpg")


## Four minutes and a bit with a boss.
func _temper() -> void:
	me.safe = 9999.0
	Game.horde.wipe()
	Game.run._go(Run.P.RISE, Game.run.stage * Run.WAVES + Run.WAVES - 1, 1.0)
	while Game.boss == null or not Game.boss.awake:
		await get_tree().process_frame
	await _secs(3.0)
	Game.run.starts = Net.now() - Boss.PATIENCE - 1.0
	for i in 5:
		await _secs(0.5)
		await App.shot(out + "hard_temper_%d.jpg" % i)
	await _secs(6.0)
	await App.shot(out + "hard_temper_5.jpg")


func _secs(t: float) -> void:
	await get_tree().create_timer(t, true, true).timeout
