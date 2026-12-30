extends Node
## Internet play for real: one copy hosts and writes down its code, the other knows nothing but the code.
##   --do=host|join --file=<where the code goes> [--secs=20] [--blind=1: leave out every address but the outside one] --internet

var file := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	file = App.opt("file")
	Profile.data["name"] = App.opt("do")
	var secs := float(App.opt("secs", "20"))
	if App.opt("do") == "host":
		var t0 := Time.get_ticks_msec()
		var err := Net.host(true, int(App.opt("port", str(Net.PORT))))
		print("host: ", error_string(err))
		while Net.code() == "":
			await get_tree().process_frame
		print("host: code after %.1f s, door %s" % [(Time.get_ticks_msec() - t0) * 0.001, Net.door])
		while not Net.door_ready():
			await get_tree().process_frame
		print("host: ready after %.1f s, door %s" % [(Time.get_ticks_msec() - t0) * 0.001, Net.door])
		var f := FileAccess.open(file, FileAccess.WRITE)
		f.store_string(Net.code())
		f.close()
		Net.player_joined.connect(func(s: int) -> void: print("host: somebody sat down on chair ", s))
		Net.player_left.connect(func(s: int, who: String) -> void: print("host: ", who, " left chair ", s))
		while (Time.get_ticks_msec() - t0) * 0.001 < secs:
			await get_tree().create_timer(1.0).timeout
			if int((Time.get_ticks_msec() - t0) * 0.001) % 5 == 0:
				print("host: door %s, %d people, peers %s" % [Net.door, Net.humans(), multiplayer.get_peers()])
		print("host: going home")
		Net.leave()
		await get_tree().create_timer(1.0).timeout
	else:
		while not FileAccess.file_exists(file):
			await get_tree().create_timer(0.2).timeout
		await get_tree().create_timer(0.3).timeout
		var a := Net.from_code(FileAccess.get_file_as_string(file))
		Net.join_progress.connect(func(t: String) -> void: print("friend: ", t))
		var out := [""]
		Net.join_failed.connect(func(why: String) -> void: out[0] = "FAILED: " + why)
		Net.joined.connect(func() -> void: out[0] = "SAT DOWN on chair %d" % Net.my_slot)
		Net.session_ended.connect(func(why: String) -> void: print("friend: ended: ", why))
		var t0 := Time.get_ticks_msec()
		print("friend: calling, ", error_string(Net.call_up(str(a["ip"]), int(a["port"]), not a.has("typed"))))
		while out[0] == "":
			await get_tree().process_frame
		print("friend: %s after %.1f s" % [out[0], (Time.get_ticks_msec() - t0) * 0.001])
		if Net.active:
			for i in 4:
				await get_tree().create_timer(1.0).timeout
				print("friend: ping %d ms, %d at the table" % [Net.me().ping_ms if Net.me() else -1, Net.players.size()])
	get_tree().quit()
