extends Node
## What a field of coins looks like to somebody who has to fight in it.
##   tools/dev/run.sh tools/dev/coins.gd [--act=0] [--dead=30] [--name=coins]
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	seed(4)
	Net.host(false)
	var a := Game.arena
	a.open(int(App.opt("act", "0")))
	var at := Vector3(-70, 0, 30)
	at.y = a.map.data.height(at.x, at.z) + 0.6
	var c := a.cars.spawn(0, Build.start("repo"), Transform3D(Basis.IDENTITY, at))
	c.safe = 1e9
	a.horde.calm = true
	a.cam.follow(c)
	a.cam.current = true
	Game.driver.car = null
	var ids: Array[String] = ["shambler", "shambler", "shambler", "sprinter", "gunhand", "bloater"]
	for i in int(App.opt("dead", "30")):
		var p := at + Vector3(randf_range(-16, 16), 0, randf_range(-34, -5))
		p.y = a.map.data.height(p.x, p.z) + 0.8
		var cash := Content.enemies[ids[i % ids.size()]].cash
		Game.loot.spill(p, cash, 1 + cash / int(App.opt("per", str(Loot.PER_COIN))))
	for i in 7:
		var p := at + Vector3(randf_range(-12, 12), 0, randf_range(-26, -9))
		p.y = a.map.data.height(p.x, p.z)
		a.horde.spawn(ids[i % ids.size()], p, false)
	Game.loot.drop(Loot.Kind.HEAL, at + Vector3(5, 1, -12))
	for i in 170:
		await get_tree().process_frame
	await App.shot(OUT + App.opt("name", "coins") + ".png")
	for i in 6:
		await get_tree().process_frame
	print("COINS %d lying about" % Game.loot.drops.size())
	get_tree().quit()
