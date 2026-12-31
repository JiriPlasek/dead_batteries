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
				Game.run.won = v == "won"
				m.menu.open(Menu.V.OVER)
				m.menu.wants_lobby(1)
				m.menu.wants_lobby(3)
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
