extends Node
## Does anybody lose their chair because the computers are slow? Two or three copies at one table, each of which takes far too
## long for every picture, either in the lobby or while the table collapses into act three. Writes down which sign of life
## went out and which came in, and how much of what need not arrive ENet still sends at all (throttle, 32 is everything).
##   --role=host|client --port=27200 --humans=2 --what=lobby|change --slow=0.35 --secs=40 [--quits]    see net_hush.sh
## --fight=10: for so many seconds before it there is as much to say as in a fight, and then hardly anything.
## With --quits the guest is gone at the end without a word, and the host has to notice.

var role := ""
var who := ""
var _sent: Array[float] = []           ## Guest: when a ping went out...
var _came: Array[float] = []           ## ...and when an answer came. Host: when it heard from a guest.
var _last := {}
var _ping_at := 0.0
var _low := 32
var _slow := 0.0
var _rng := RandomNumberGenerator.new()
var _t0 := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000
	role = App.opt("role", "host")
	who = App.opt("name", role)
	_rng.seed = hash(who)
	Profile.data["name"] = who
	Net.session_ended.connect(func(why: String) -> void: print("%s THROWN OUT at %.1f: %s" % [who, _t(), why]))
	Net.join_failed.connect(func(why: String) -> void:
		print("%s COULD NOT JOIN: %s" % [who, why])
		get_tree().quit(1))
	Net.player_left.connect(func(_s: int, n: String) -> void: print("%s: %s LEFT at %.1f" % [who, n, _t()]))
	var port := int(App.opt("port", "27200"))
	var change := App.opt("what", "lobby") == "change"
	var secs := float(App.opt("secs", "40"))
	if role == "host":
		Net.host(true, port)
		while Net.humans() < int(App.opt("humans", "2")):
			await get_tree().process_frame
		await _wait(1.0)
		if change:
			Game.run.start(1)
			while Game.run.phase in [Run.P.PLACE, Run.P.INTRO]:
				_let_go()
				await get_tree().process_frame
			Game.run._go(Run.P.SPOILS, 7, 300.0)
			await _wait(1.5)
			Game.run.act_done()
	else:
		Net.join("127.0.0.1", port)
		await Net.joined
		while change and Game.run.phase != Run.P.CHANGE:
			_let_go()
			await get_tree().process_frame
	var till := _wall() + float(App.opt("fight", "0"))
	while _wall() < till and Net.active:
		if role == "host":
			_news.rpc(Net.now())
		else:
			_news.rpc_id(1, Net.now())
		await get_tree().process_frame
	_t0 = _wall()
	_slow = float(App.opt("slow", "0.35"))
	print("%s slow from now on, %.2f s for every picture" % [who, _slow])
	while _t() < secs and Net.active:
		await get_tree().process_frame
	_slow = 0.0
	_report()
	if role == "host" and App.has("quits") and Net.active:
		var from := _t()
		while Net.humans() > 1 and _t() - from < 60.0:
			await get_tree().process_frame
		print("host noticed after %.0f s" % (_t() - from) if Net.humans() < 2 else "host NEVER noticed")
	elif role != "host" and App.has("quits"):
		await _wait(1.0)
		OS.kill(OS.get_process_id())
	elif Net.active:
		await _wait(4.0)
	print("%s END online %s, %d people, phase %d, map %s, %d cars" % [who, Net.active, Net.humans(), Game.run.phase,
		Game.arena.map.id if Game.arena.map else "-", Game.cars.all.size()])
	if role == "host":
		await _wait(2.0)
	get_tree().quit()


@rpc("any_peer", "call_remote", "reliable")
func _news(_t_: float) -> void:
	pass


func _let_go() -> void:
	if Game.placing.puts.has(Net.my_slot):
		Game.placing.puts[Net.my_slot].clicked = true


func _wall() -> float:
	return Time.get_ticks_usec() * 0.000001


func _t() -> float:
	return _wall() - _t0


func _wait(secs: float) -> void:
	await get_tree().create_timer(secs).timeout


var _said := 0.0


func _process(_dt: float) -> void:
	if _t0 == 0.0 or not Net.online:
		return
	var e := multiplayer.multiplayer_peer as ENetMultiplayerPeer
	var lines: Array[String] = []
	var quiet := 0.0
	for id in multiplayer.get_peers():
		if role != "host" and id != 1:
			continue
		var l := e.get_peer(id)
		var th := int(l.get_statistic(ENetPacketPeer.PEER_PACKET_THROTTLE))
		_low = mini(_low, th)
		lines.append("throttle %d, there and back %d ms" % [th, l.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME)])
	if role == "host":
		for p: Net.Player in Net.players.values():
			if p.peer != 1 and not p.bot:
				quiet = maxf(quiet, _wall() - p.heard)
				_heard(p.slot, p.heard)
	else:
		quiet = Net.silence()
		_heard(0, Net._heard)
		var at: Variant = Net.get("_ping_at") if "_ping_at" in Net else floorf(Net.door_secs)     # The old one cannot be asked.
		if float(at) != _ping_at:
			_sent.append(_t())
		_ping_at = float(at)
	if _t() > _said:
		_said = _t() + 2.0
		print("%s %5.1f  silent for %4.1f s | %s" % [who, _t(), quiet, " | ".join(lines)])
	if _slow > 0.0:
		OS.delay_msec(int(_slow * 1000.0 * _rng.randf_range(0.5, 1.35)))


## Heard from them, and not just been lenient because the picture took so long.
func _heard(slot: int, at: float) -> void:
	if at != float(_last.get(slot, 0.0)) and _wall() - at < 0.9 and absf(at - Net._frame_at) < 0.6:
		_came.append(_t())
	_last[slot] = at


func _report() -> void:
	var gap := 0.0
	var was := 0.0
	for t in _came:
		gap = maxf(gap, t - was)
		was = t
	gap = maxf(gap, _t() - was)
	print("%s HUSH sent %d, came %d, longest silence %.1f s, lowest throttle %d" % [who, _sent.size(), _came.size(), gap, _low])
	print("%s sent at %s" % [who, " ".join(_sent.map(func(t: float) -> String: return "%.1f" % t))])
	print("%s came at %s" % [who, " ".join(_came.map(func(t: float) -> String: return "%.1f" % t))])
