extends Node
## Photographs every menu screen, with the room behind it.
##   --by-hand --views=main,person,car,join,lobby,settings,pause,over,won,credits --tab=video [--scroll=600] [--human=pat] [--car=repo] [--bots=4]
const OUT := "C:/github/personal/dead_batteries/shots/dev/"


func _ready() -> void:
	var m := Game.main
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	m.arena.open(0)
	if App.has("human"):
		Profile.data["human"] = App.opt("human")
	if App.has("car"):
		Profile.data["car"] = App.opt("car")
	m.crew.open_shop()
	var bots := int(App.opt("bots", "4"))
	var views: PackedStringArray = App.opt("views", "main,join,lobby,settings,over,credits").split(",")
	for v in views:
		match v:
			"main":
				m.menu.open(Menu.V.MAIN)
			"person", "car":
				m.look_at_me(v)
			"join":
				m.menu.open(Menu.V.JOIN)
			"lobby":
				Net.host(false)
				Net.online = false
				for i in bots:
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
				if App.has("scroll"):
					await get_tree().create_timer(0.3).timeout
					for sc: ScrollContainer in m.menu.find_children("*", "ScrollContainer", true, false):
						sc.scroll_vertical = int(App.opt("scroll", "0"))
			"credits":
				m.menu.open(Menu.V.CREDITS)
			"alone":
				Net.host(false)
				m.menu.open(Menu.V.LOBBY)
			"guest":
				# What somebody sees who is not the host: the same screen with a stranger's network under it.
				var far := Far.new()
				m.multiplayer.multiplayer_peer = far
				m.menu.open(Menu.V.OVER)
			"over", "won":
				if Net.players.is_empty():
					Net.host(false)
					for i in bots:
						Net.add_bot()
				Game.run.start(0)
				Game.placing.until = Net.now()
				for s: int in Net.players:
					var sc := Game.run.score(s)
					sc.kills = randi_range(20, 400)
					sc.dmg = randf_range(900, 40000)
					sc.best = randi_range(4, 40)
					sc.downs = randi_range(0, 4)
				while Game.placing.waiting() > 0 or Game.room.shown:
					await get_tree().process_frame
				Game.run.won = v == "won"
				Game.run.phase = Run.P.OVER
				Game.run.lasted = 431.0
				await m.rise()
				m.menu.open(Menu.V.OVER)
				m.menu.wants_lobby(1)
				m.menu.wants_lobby(3)
			"pause":
				if Net.players.is_empty():
					Net.host(false)
				Game.run.start(0)
				await get_tree().create_timer(1.0).timeout
				m.pause()
		await get_tree().create_timer(2.4, true, false, true).timeout
		var t0 := Time.get_ticks_usec()
		for i in 30:
			await get_tree().process_frame
		var vp := get_viewport().get_viewport_rid()
		print("%-8s %.1f ms a frame, gpu %.1f, cpu %.1f, draws %d, tris %.2fM" % [v, (Time.get_ticks_usec() - t0) / 30000.0, RenderingServer.viewport_get_measured_render_time_gpu(vp), RenderingServer.viewport_get_measured_render_time_cpu(vp),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
		await App.shot(OUT + "menu_%s.jpg" % v)
	get_tree().quit()


## A connection to nobody, seen from the other end.
class Far extends MultiplayerPeerExtension:
	func _get_unique_id() -> int:
		return 2

	func _is_server() -> bool:
		return false

	func _is_server_relay_supported() -> bool:
		return false

	func _get_connection_status() -> MultiplayerPeer.ConnectionStatus:
		return MultiplayerPeer.CONNECTION_CONNECTED

	func _get_available_packet_count() -> int:
		return 0

	func _get_max_packet_size() -> int:
		return 1200

	func _poll() -> void:
		pass

	func _close() -> void:
		pass

	func _disconnect_peer(_p: int, _force: bool) -> void:
		pass

	func _put_packet_script(_b: PackedByteArray) -> Error:
		return OK

	func _set_target_peer(_p: int) -> void:
		pass

	func _set_transfer_channel(_c: int) -> void:
		pass

	func _get_transfer_channel() -> int:
		return 0

	func _set_transfer_mode(_m: MultiplayerPeer.TransferMode) -> void:
		pass

	func _get_transfer_mode() -> MultiplayerPeer.TransferMode:
		return MultiplayerPeer.TRANSFER_MODE_RELIABLE

	func _set_refuse_new_connections(_on: bool) -> void:
		pass

	func _is_refusing_new_connections() -> bool:
		return false
