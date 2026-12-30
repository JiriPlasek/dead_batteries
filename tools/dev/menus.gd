extends Node
## Photographs every menu screen.  --views=main,join,lobby,settings,pause,over,credits --tab=video
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	var m := Game.main
	m.arena.open(0)
	var views: PackedStringArray = App.opt("views", "main,join,lobby,settings,over,credits").split(",")
	for v in views:
		match v:
			"main":
				m.menu.open(Menu.V.MAIN)
			"join":
				m.menu.open(Menu.V.JOIN)
			"lobby":
				Net.host(false)
				Net.online = false
				for i in 4:
					Net.add_bot()
				m.menu.open(Menu.V.LOBBY)
			"host":
				Net.host(true, 27177)
				for i in 2:
					Net.add_bot()
				m.menu.open(Menu.V.LOBBY)
			"settings":
				m.menu._tab = App.opt("tab", "video")
				m.menu.open(Menu.V.SETTINGS)
			"credits":
				m.menu.open(Menu.V.CREDITS)
			"over":
				if Net.players.is_empty():
					Net.host(false)
					for i in 4:
						Net.add_bot()
				Game.run.start(0)
				for s: int in Net.players:
					var sc := Game.run.score(s)
					sc.kills = randi_range(20, 400)
					sc.dmg = randf_range(900, 40000)
					sc.best = randi_range(4, 40)
					sc.downs = randi_range(0, 4)
				await get_tree().create_timer(0.5).timeout
				Game.run._set_phase(Run.P.OVER, 4, Net.now(), Net.now())
				Game.run.lasted = 431.0
				m.menu.open(Menu.V.OVER)
			"pause":
				if Net.players.is_empty():
					Net.host(false)
				Game.run.start(0)
				await get_tree().create_timer(1.0).timeout
				m.pause()
		for i in 25:
			await get_tree().process_frame
		await App.shot(OUT + "menu_%s.jpg" % v)
	get_tree().quit()
