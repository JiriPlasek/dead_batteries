extends Node
## Two copies of the game at one table. First the guest's computer freezes for a while, as it does while a map loads on a
## slow one, then the host's. Afterwards both still have to sit there. In the end the guest pulls the plug without a
## word, and the host has to notice that too.
##   --role=host|client --port=27200 --secs=9      see net_stall.sh

var role := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	var port := int(App.opt("port", "27200"))
	var stall := int(float(App.opt("secs", "9")) * 1000.0)
	Net.session_ended.connect(func(why: String) -> void: print(role, " LOST THE TABLE: ", why))
	Net.player_left.connect(func(slot: int, who: String) -> void: print(role, " saw ", who, " (", slot, ") leave after ", _t(), " s"))
	if role == "host":
		Net.host(true, port)
		while Net.humans() < 2:
			await get_tree().process_frame
		_start = Time.get_ticks_msec()
		await _wait(1.0)
		await _wait(stall * 0.001 + 1.5)
		print("host after the guest froze: ", "BOTH HERE" if Net.humans() == 2 else "GUEST GONE")
		OS.delay_msec(stall)
		await _wait(2.0)
		print("host after freezing itself: ", "BOTH HERE" if Net.humans() == 2 else "GUEST GONE")
		var from := Time.get_ticks_msec()
		while Net.humans() == 2 and Time.get_ticks_msec() - from < 60000:
			await get_tree().process_frame
		print("host noticed the pulled plug: ", "after %.0f s" % ((Time.get_ticks_msec() - from) * 0.001) if Net.humans() < 2 else "NEVER")
	else:
		Net.join("127.0.0.1", port)
		await Net.joined
		_start = Time.get_ticks_msec()
		await _wait(1.0)
		OS.delay_msec(stall)
		await _wait(1.5 + stall * 0.001 + 1.5)
		print("guest: ", "STILL AT THE TABLE" if Net.active else "OUT")
		await _wait(1.5)
		OS.kill(OS.get_process_id())
	get_tree().quit()


var _start := 0


func _t() -> String:
	return "%.1f" % ((Time.get_ticks_msec() - _start) * 0.001)


func _wait(secs: float) -> void:
	await get_tree().create_timer(secs).timeout
