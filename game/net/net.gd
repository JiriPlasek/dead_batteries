extends Node
## The session: who is at the table, how they got there, and the clock everybody shares.
## The host is always peer 1. A solo game is simply a session nobody else can join.

signal lobby_changed
signal joined
signal join_failed(reason: String)
signal session_ended(reason: String)
signal player_joined(slot: int)
signal player_left(slot: int, who: String)
signal chat_line(slot: int, text: String)
signal address_known
signal join_progress(text: String)

const PORT := 27115
const SPARE_PORT := 27125              ## When something else on this computer has the first one.
const BEACON_PORT := 27116
const MAX_PLAYERS := 8
const PROTOCOL := 1
const COLOURS: Array[Color] = [
	Color("e8432b"), Color("3aa0ff"), Color("f2b632"), Color("6fd14a"), Color("c06bff"), Color("ff7a1a"), Color("35d6c4"), Color("ff6fa8")]
const CODE_CHARS := "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"

class Player:
	var slot := 0
	var peer := 1
	var name := ""
	var bot := false
	var ready := false
	var car := "repo"
	var human := "ron"
	var worn: Dictionary = {}
	var medal := 0                     ## The hardest setting they have ever got through (Career.medal).
	var ping_ms := 0
	var heard := 0.0                   ## Host: when they last said something.
	var ticket := ""                   ## Host: who this is, whatever they call themselves today.

	func pack() -> Dictionary:
		return {"s": slot, "p": peer, "n": name, "b": bot, "r": ready, "c": car, "h": human, "w": worn, "m": medal, "g": ping_ms}

	static func unpack(d: Dictionary) -> Player:
		var p := Player.new()
		p.slot = clampi(int(d.get("s", 0)), 0, MAX_PLAYERS - 1)
		p.peer = int(d.get("p", 1))
		p.name = str(d.get("n", "?")).left(20)
		p.bot = bool(d.get("b", false))
		p.ready = bool(d.get("r", false))
		p.car = str(d.get("c", "repo"))
		p.human = str(d.get("h", "ron"))
		p.worn = d.get("w", {}) if d.get("w", {}) is Dictionary else {}
		p.medal = clampi(int(d.get("m", 0)), 0, Difficulty.all.size() - 1)
		p.ping_ms = int(d.get("g", 0))
		return p

var players: Dictionary[int, Player] = {}
var gone: Player                       ## Whoever the last player_left was about.
var my_slot := -1
var online := false
## True once the host accepted us (or we are the host).
var active := false
## How friends get in. off: nobody can. asking: still finding out. open: the router lets everybody through.
## note: with the code, the two games find each other. hard: the same, but this connection makes it difficult.
## home: only from this network.
var door := "off"
var door_secs := 0.0                   ## Since the table was opened.
var external_ip := ""
var external_port := 0
var port := PORT
## The host closes the door to brand new players only when the table is full; joining mid-run is allowed.
var found_games: Dictionary[String, Dictionary] = {}

var by_steps := false
var _clock_offset := 0.0
var _held := -1.0
var _best_rtt := 999.0
var _ping_at := 0.0                    ## When I say something next, by the clock on the wall.
var _beacon: PacketPeerUDP
var _beacon_t := 0.0
var _listen: PacketPeerUDP
var _stun: Stun
var _doorman: Doorman
var _caller: Caller
var _called := {}                      ## Whom we are calling, and how.
var lost := false                      ## The last table did not end, we only lost touch with it.
var _session := 0                      ## Counts tables, so that a slow router's answer never lands on the next one.
var _close_door := Callable()          ## Undoes what the router was asked to do.
var _closing := -1
var _join_deadline := 0.0
var _here_at := 0.0                    ## When I say that I am still here, in a way that cannot get lost.
var _heard := 0.0                      ## When the host last said something.

var _frame_at := 0.0

## A slow computer that is busy loading says nothing for quite a while. Nobody loses their chair because of that.
const PATIENCE := 25.0
const STILL_HERE := 3.0
const LINE_PATIENCE := 70.0            ## The line itself waits longer, so that it is always us who decide.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	multiplayer.peer_connected.connect(_on_peer_here)
	multiplayer.peer_disconnected.connect(_on_peer_gone)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(func() -> void: _fail("Nobody answered. Check the code, and that the host is still there."))
	multiplayer.server_disconnected.connect(func() -> void:
		_end("The host has gone home."))


func _exit_tree() -> void:
	leave()
	Sticky.finish()
	if _closing >= 0:
		WorkerThreadPool.wait_for_task_completion(_closing)


func is_host() -> bool:
	return multiplayer.is_server()


func me() -> Player:
	return players.get(my_slot)


func colour(slot: int) -> Color:
	return COLOURS[clampi(slot, 0, COLOURS.size() - 1)]


func owns_slot(slot: int) -> bool:
	return players.has(slot) and players[slot].peer == multiplayer.get_unique_id()


func humans() -> int:
	var n := 0
	for p: Player in players.values():
		n += 0 if p.bot else 1
	return n


## Seconds on the host's clock. Everything timed over the network uses this.
func now() -> float:
	return _held if _held >= 0.0 else _ticks() + _clock_offset


## Test runs that play faster than real time go by the steps of the game, not by the clock on the wall.
func _ticks() -> float:
	return Engine.get_physics_frames() / float(Engine.physics_ticks_per_second) if by_steps else Time.get_ticks_usec() * 0.000001


## Stops the clock while a solo game is paused.
func hold(on: bool) -> void:
	if on and _held < 0.0:
		_held = now()
	elif not on and _held >= 0.0:
		_clock_offset = _held - _ticks()
		_held = -1.0


func my_look() -> Dictionary:
	return {"n": str(Profile.data["name"]), "c": str(Profile.data["car"]), "h": str(Profile.data["human"]), "w": Profile.data["worn"], "m": Career.medal(), "t": str(Profile.data["ticket"])}


# --- Starting and stopping ------------------------------------------------------------------------------------------

func host(open_to_others: bool, on_port := PORT) -> Error:
	leave()
	HouseRules.lay_out()
	Difficulty.lay_out()
	port = on_port
	if open_to_others:
		var err := OK
		if _may_go_outside():
			# First ask how the internet sees this port, then open the table on it.
			_stun = Stun.new()
			err = _stun.start(port)
			door = "asking"
		else:
			err = _open_table()
			door = "home"
		if err != OK:
			_stun = null
			door = "off"
			return err
		online = true
		door_secs = 0.0
		_start_beacon()
	active = true
	my_slot = 0
	var p := _make_player(0, 1, my_look())
	players[0] = p
	lobby_changed.emit()
	return OK


func _open_table() -> Error:
	var peer := ENetMultiplayerPeer.new()
	# More chairs than players: callers trying several ways in at once take a few for a moment.
	var err := peer.create_server(port, 64)
	if err != OK:
		return err
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	return OK


## Automated tests stay on this computer unless they say otherwise.
func _may_go_outside() -> bool:
	return App.has("internet") or not (App.is_test_run() or App.has("no-upnp"))


## The table we last sat at, if that was not long ago: for whoever was cut off and wants to go back.
func last_table() -> Dictionary:
	var t: Dictionary = Profile.data.get("last_table", {})
	return t if Time.get_unix_time_from_system() - float(t.get("at", 0.0)) < 3.0 * 3600.0 else {}


## Joins whoever this code or address belongs to, by whatever way there is.
func call_up(address: String, on_port := PORT, by_code := true) -> Error:
	_called = {"ip": address, "port": on_port, "code": by_code}
	if is_private(address) or not address.is_valid_ip_address() or not _may_go_outside():
		return join(address, on_port)
	leave()
	_caller = Caller.new()
	_caller.progress.connect(func(t: String) -> void: join_progress.emit(t))
	_caller.failed.connect(func(why: String) -> void: _fail(why))
	_caller.found.connect(func(ip: String, p: int, local: int) -> void:
		print("[net] line open after %.1f s: %s" % [_caller.secs, _caller.how])
		join_progress.emit("Asking for a chair...")
		var err := join(ip, p, local)
		if err != OK:
			_fail("Found a way in, but could not use it: %s." % error_string(err)))
	var err := _caller.start(address, on_port, to_code(address, on_port), by_code)
	if err != OK:
		_caller = null
	return err


func join(address: String, on_port := PORT, from_port := 0) -> Error:
	leave()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, on_port, 0, 0, 0, from_port)
	if err != OK:
		return err
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	online = true
	_join_deadline = Time.get_ticks_msec() * 0.001 + 12.0
	return OK


func leave() -> void:
	stop_listening()
	_stop_beacon()
	_session += 1
	if _doorman:
		_doorman.close()
	_doorman = null
	if _stun:
		_stun.stop()
	_stun = null
	if _caller:
		_caller.stop()
	_caller = null
	if online:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	if _close_door.is_valid():
		_closing = WorkerThreadPool.add_task(_close_door)
	_close_door = Callable()
	door = "off"
	external_ip = ""
	external_port = 0
	online = false
	active = false
	my_slot = -1
	players.clear()
	HouseRules.now.clear()
	_clock_offset = 0.0
	_best_rtt = 999.0
	_join_deadline = 0.0
	_ping_at = 0.0
	_here_at = 0.0


func _fail(reason: String) -> void:
	leave()
	join_failed.emit(reason)


func _end(reason: String, lost_touch := false) -> void:
	var was := active
	leave()
	lost = lost_touch
	if was:
		session_ended.emit(reason)
	else:
		join_failed.emit(reason)


func _make_player(slot: int, peer: int, look: Dictionary) -> Player:
	var p := Player.new()
	p.slot = slot
	p.peer = peer
	var n := str(look.get("n", "")).strip_edges().left(20)
	p.name = n if n != "" else "Nobody"
	p.car = str(look.get("c", "repo"))
	p.human = str(look.get("h", "ron"))
	p.worn = look.get("w", {}) if look.get("w", {}) is Dictionary else {}
	p.medal = clampi(int(look.get("m", 0)), 0, Difficulty.all.size() - 1)
	p.ticket = str(look.get("t", "")).left(32)
	p.heard = _wall()
	return p


## Everybody at the table is somebody else. Whoever asks for a person who is already there gets another one, unless it is
## only a bot that has to make room, and then only before the evening has begun.
func _person_for(slot: int, want: String) -> String:
	var ids := Content.human_ids()
	if not ids.has(want):
		want = ids[0]
	var free: Array[String] = []
	for id in ids:
		if person_free(slot, id):
			free.append(id)
	if free.has(want) or free.is_empty():
		return want
	for s: int in players:
		if s != slot and players[s].human == want and players[s].bot and Game.run.phase == Run.P.IDLE:
			players[s].human = free.pick_random()
			players[s].name = Content.human_name(players[s].human)
			return want
	return free[0]


func person_free(slot: int, id: String) -> bool:
	for s: int in players:
		if s != slot and players[s].human == id:
			return false
	return true


func free_slot() -> int:
	for i in MAX_PLAYERS:
		if not players.has(i):
			return i
	return -1


# --- Handshake ------------------------------------------------------------------------------------------------------

func _on_connected() -> void:
	_hello.rpc_id(1, PROTOCOL, App.version, my_look())


@rpc("any_peer", "call_remote", "reliable")
func _hello(protocol: int, version: String, look: Dictionary) -> void:
	if not multiplayer.is_server():
		return
	var peer := multiplayer.get_remote_sender_id()
	if protocol != PROTOCOL or version != App.version:
		_refuse(peer, "Different version. The host has %s, you have %s." % [App.version, version.left(12)])
		return
	var slot := free_slot()
	if slot < 0:
		# A real person beats a bot to the chair.
		for s: int in players:
			if players[s].bot:
				remove_player(s)
				slot = s
				break
	if slot < 0:
		_refuse(peer, "The table is full.")
		return
	players[slot] = _make_player(slot, peer, look)
	players[slot].human = _person_for(slot, players[slot].human)
	_welcome.rpc_id(peer, slot, now())
	_push_lobby()
	player_joined.emit(slot)


func _refuse(peer: int, reason: String) -> void:
	_refused.rpc_id(peer, reason)
	await get_tree().create_timer(0.6).timeout
	if online and multiplayer.get_peers().has(peer):
		multiplayer.multiplayer_peer.disconnect_peer(peer)


@rpc("authority", "call_remote", "reliable")
func _refused(reason: String) -> void:
	_fail(reason)


@rpc("authority", "call_remote", "reliable")
func _welcome(slot: int, host_now: float) -> void:
	my_slot = slot
	_clock_offset = host_now - _wall()
	_join_deadline = 0.0


func _push_lobby() -> void:
	var all: Array[Dictionary] = []
	for p: Player in players.values():
		all.append(p.pack())
	if online:
		_lobby.rpc(all, HouseRules.now, Difficulty.now)
	lobby_changed.emit()


## Host: something about the players changed that nobody asked for.
func tell_lobby() -> void:
	_push_lobby()


@rpc("authority", "call_remote", "reliable")
func _lobby(all: Array[Dictionary], rules: Dictionary, level: int) -> void:
	HouseRules.take(rules)
	Difficulty.take(level)
	var missing: Array[int] = []
	var next: Dictionary[int, Player] = {}
	for d in all:
		var p := Player.unpack(d)
		next[p.slot] = p
	for s: int in players:
		if not next.has(s):
			missing.append(s)
	var old := players
	players = next
	for s in missing:
		gone = old[s]
		player_left.emit(s, gone.name)
	if not active and players.has(my_slot):
		active = true
		if not _called.is_empty():
			_called["at"] = Time.get_unix_time_from_system()
			Profile.data["last_table"] = _called
			Profile.save()
		joined.emit()
	lobby_changed.emit()


## Tell everybody about a change to my own entry (car, looks, ready).
func update_me(ready: bool) -> void:
	if not active:
		return
	if multiplayer.is_server():
		_apply_look(my_slot, my_look(), ready)
	else:
		_look.rpc_id(1, my_look(), ready)


@rpc("any_peer", "call_remote", "reliable")
func _look(look: Dictionary, ready: bool) -> void:
	if multiplayer.is_server():
		var s := slot_of(multiplayer.get_remote_sender_id())
		if s >= 0:
			_apply_look(s, look, ready)


func _apply_look(slot: int, look: Dictionary, ready: bool) -> void:
	var p := _make_player(slot, players[slot].peer, look)
	p.human = _person_for(slot, p.human)
	p.ready = ready
	p.ping_ms = players[slot].ping_ms
	players[slot] = p
	_push_lobby()


func slot_of(peer: int) -> int:
	for s: int in players:
		if players[s].peer == peer and not players[s].bot:
			return s
	return -1


## Both ends, as soon as there is a line between them.
func _on_peer_here(peer: int) -> void:
	if not multiplayer.is_server() and peer != 1:
		return                             # Another guest. The host stands between us.
	_heard = _wall()
	var e := multiplayer.multiplayer_peer as ENetMultiplayerPeer
	var line := e.get_peer(peer) if e else null
	if line:
		line.set_timeout(32, int(LINE_PATIENCE * 1000.0), int(LINE_PATIENCE * 1000.0))


func _wall() -> float:
	return Time.get_ticks_usec() * 0.000001


## Seconds since the host last said something, for a guest.
func silence() -> float:
	return _wall() - _heard if online and not multiplayer.is_server() else 0.0


## Who has said nothing for longer than that: on a guest's screen only the host, on the host's everybody.
func silent(secs: float) -> Array[String]:
	var out: Array[String] = []
	if not online or not active:
		return out
	if not multiplayer.is_server():
		if silence() > secs:
			out.append("the host")
		return out
	for p: Player in players.values():
		if not p.bot and p.peer != 1 and _wall() - p.heard > secs:
			out.append(p.name)
	return out


## Everybody says something once a second. Whoever has not for a long time is gone.
func _listen_for_silence() -> void:
	var t := _wall()
	var gap := t - _frame_at
	_frame_at = t
	if gap > 0.5:
		# It was us who heard nothing.
		_heard = minf(t, _heard + gap)
		for p: Player in players.values():
			p.heard = minf(t, p.heard + gap)
	if not online or not active:
		return
	if not multiplayer.is_server():
		if silence() > PATIENCE:
			_end("Lost touch with the host. If the table is still there, your chair and your things are too.", true)
		return
	for s: int in players.keys():
		var p := players[s]
		if not p.bot and p.peer != 1 and t - p.heard > PATIENCE:
			remove_player(s, "The table has not heard from you for too long.")


func _on_peer_gone(peer: int) -> void:
	if not multiplayer.is_server():
		return
	var s := slot_of(peer)
	if s >= 0:
		remove_player(s)


func remove_player(slot: int, why := "The host has shown you the door.") -> void:
	if not multiplayer.is_server() or not players.has(slot) or slot == my_slot:
		return
	var p := players[slot]
	players.erase(slot)
	if online and not p.bot and multiplayer.get_peers().has(p.peer):
		_refuse(p.peer, why)
	_push_lobby()
	gone = p
	player_left.emit(slot, p.name)


func add_bot() -> int:
	if not multiplayer.is_server():
		return -1
	var s := free_slot()
	if s < 0:
		return -1
	var cars := Content.car_ids()
	var people := Content.human_ids()
	var taken: Array[String] = []
	for q: Player in players.values():
		taken.append(q.human)
	var free_people := people.filter(func(h: String) -> bool: return not taken.has(h))
	var human: String = free_people.pick_random() if not free_people.is_empty() else people.pick_random()
	var p := _make_player(s, 1, {"n": Content.human_name(human), "c": cars[s % cars.size()], "h": human, "w": Content.random_outfit(s)})
	p.bot = true
	p.ready = true
	players[s] = p
	_push_lobby()
	player_joined.emit(s)
	return s


# --- Chat -----------------------------------------------------------------------------------------------------------

func say(text: String) -> void:
	text = text.strip_edges().left(140)
	if text != "" and active:
		_chat.rpc(my_slot, text)


@rpc("any_peer", "call_local", "reliable")
func _chat(slot: int, text: String) -> void:
	var from := multiplayer.get_remote_sender_id()
	if players.has(slot) and (players[slot].peer == from or from == 0):
		chat_line.emit(slot, text.left(140))


# --- Clock and ping -------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if _join_deadline > 0.0 and Time.get_ticks_msec() * 0.001 > _join_deadline:
		_fail("Nobody answered. Check the code, and that the host is still there.")
		return
	door_secs += dt
	_listen_for_silence()
	# Held here because any of them can be the reason that we leave, and then nobody else holds them.
	var caller := _caller
	var stun := _stun
	var doorman := _doorman
	if caller:
		caller.poll(dt)
	if stun:
		stun.poll(dt)
		if stun.done and _stun == stun:
			_outside_known()
	if doorman:
		doorman.poll(dt)
	_poll_beacons(dt)
	if online and active and _wall() >= _here_at:
		_here_at = _wall() + STILL_HERE
		if multiplayer.is_server():
			_here.rpc()
		else:
			_here.rpc_id(1)
	if online and active and not multiplayer.is_server():
		# Not by adding up dt: a picture never counts for more than five steps of the physics there, a 24th of a second. Somebody
		# whose computer took two seconds for each said something once in fifty, and was shown the door for being silent.
		if _wall() >= _ping_at:
			_ping_at = _wall() + (0.25 if _best_rtt > 900.0 else 1.0)
			_ping.rpc_id(1, _wall(), int(minf(_best_rtt, 9.0) * 1000.0))


## Pings may get lost, and on a line that has become slow ENet throws nearly all of them away by itself, 31 out of 32. It only thinks
## better of it when something arrives that has to, and while the table changes there is hardly anything like that. So this one
## has to arrive. It has a channel of its own, so that it does not wait behind something big.
@rpc("any_peer", "call_remote", "reliable", 7)
func _here() -> void:
	var from := multiplayer.get_remote_sender_id()
	if multiplayer.is_server():
		var s := slot_of(from)
		if s >= 0:
			players[s].heard = _wall()
	elif from == 1:
		_heard = _wall()


@rpc("any_peer", "call_remote", "unreliable")
func _ping(sent: float, rtt_ms: int) -> void:
	if multiplayer.is_server():
		var peer := multiplayer.get_remote_sender_id()
		var s := slot_of(peer)
		if s >= 0:
			players[s].ping_ms = rtt_ms
			players[s].heard = _wall()
		_pong.rpc_id(peer, sent, now())


@rpc("authority", "call_remote", "unreliable")
func _pong(sent: float, host_now: float) -> void:
	var t := _wall()
	_heard = t
	var rtt := t - sent
	# The quickest round trips say most about the true offset. Let the record fade so the clock can follow drift.
	_best_rtt = minf(_best_rtt + 0.002, rtt) if _best_rtt < 900.0 else rtt
	var target := host_now + rtt * 0.5 - t
	if absf(target - _clock_offset) > 0.25:
		_clock_offset = target
	elif rtt < _best_rtt * 1.35 + 0.004:
		_clock_offset = lerpf(_clock_offset, target, 0.12)
	if players.has(my_slot):
		players[my_slot].ping_ms = int(rtt * 1000.0)


# --- Finding each other ---------------------------------------------------------------------------------------------

func _start_beacon() -> void:
	_beacon = PacketPeerUDP.new()
	_beacon.set_broadcast_enabled(true)
	# Tests keep to this computer: somebody on the same network may be looking for a real table.
	_beacon.set_dest_address("127.0.0.1" if App.is_test_run() else "255.255.255.255", BEACON_PORT)


func _stop_beacon() -> void:
	if _beacon:
		_beacon.close()
	_beacon = null


func start_listening() -> void:
	found_games.clear()
	if _listen:
		return
	_listen = PacketPeerUDP.new()
	if _listen.bind(BEACON_PORT) != OK:
		_listen = null


func stop_listening() -> void:
	if _listen:
		_listen.close()
	_listen = null


func _poll_beacons(dt: float) -> void:
	if _beacon and active:
		_beacon_t -= dt
		if _beacon_t <= 0.0:
			_beacon_t = 1.0
			_beacon.put_packet(JSON.stringify({"game": "dead_batteries", "v": App.version, "name": me().name if me() else "?",
				"n": players.size(), "h": humans(), "port": port}).to_utf8_buffer())
	if _listen:
		var t := Time.get_ticks_msec() * 0.001
		while _listen.get_available_packet_count() > 0:
			var raw := _listen.get_packet().get_string_from_utf8()
			var ip := _listen.get_packet_ip()
			var v: Variant = JSON.parse_string(raw)
			if v is Dictionary and (v as Dictionary).get("game") == "dead_batteries":
				var d: Dictionary = v
				found_games["%s:%d" % [ip, int(d.get("port", PORT))]] = {"ip": ip, "port": int(d.get("port", PORT)),
					"name": str(d.get("name", "?")).left(20), "n": int(d.get("n", 0)), "v": str(d.get("v", "?")).left(12), "t": t}
		for k: String in found_games.keys():
			if t - float(found_games[k]["t"]) > 4.0:
				found_games.erase(k)


# --- Letting friends in from outside ------------------------------------------------------------------------------------------

## We know how the internet sees us, or that it does not. Opens the table and waits for friends with the code.
func _outside_known() -> void:
	var s := _stun
	_stun = null
	var err := _open_table()
	if err != OK:
		_end("The port for the table was taken at the last moment. Try again.")
		return
	external_ip = s.ip
	external_port = s.port
	print("[net] seen from outside: ", "yes" if s.ip != "" else "no", ", port number changes: ", s.fickle)
	if external_ip != "":
		door = "hard" if s.fickle else "note"
		var ways: Array[Array] = [[external_ip, external_port]]
		if external_port != port:
			ways.append([external_ip, port])
		ways.append_array(Doorman.own_ways(port))
		_doorman = Doorman.new()
		_doorman.fickle = s.fickle
		_doorman.open((multiplayer.multiplayer_peer as ENetMultiplayerPeer).host, to_code(external_ip, external_port), ways, s.keep)
		address_known.emit()
	# Otherwise the router is our last hope, and the code waits for its answer: it must not change once it is on the screen.
	_ask_router()


## Friends with the code can get in right now, as far as we can tell.
func door_ready() -> bool:
	return door == "open" or door == "home" or (_doorman != null and _doorman.listening())


## What to tell friends. Empty while we don't know yet.
func code() -> String:
	if not online or door == "asking":
		return ""
	if external_ip != "":
		return to_code(external_ip, external_port)
	return to_code(lan_ip(), port)


## Asks the home router to let everybody through. Runs on a thread because routers think slowly.
func _ask_router() -> void:
	var t := Thread.new()
	var for_session := _session
	var p := port
	t.start(func() -> void:
		var got := _router_work(p)
		_router_done.call_deferred(t, for_session, got))


## [opened, outside address, outside port, how to close it again]
func _router_work(p: int) -> Array:
	var u := UPNP.new()
	if u.discover(2000, 2, "InternetGatewayDevice") == UPNP.UPNP_RESULT_SUCCESS and u.get_gateway() and u.get_gateway().is_valid_gateway():
		# For four hours, so that nothing stays open if we never get to close it. Some routers only know "for ever".
		if u.add_port_mapping(p, p, "Dead Batteries", "UDP", 14400) == UPNP.UPNP_RESULT_SUCCESS \
				or u.add_port_mapping(p, p, "Dead Batteries", "UDP", 0) == UPNP.UPNP_RESULT_SUCCESS:
			return [true, u.query_external_address(), p, func() -> void: u.delete_port_mapping(p, "UDP")]
	# The other way routers can be asked: NAT-PMP, always at the router's own address, which usually ends in 1 or 254.
	for a in IP.get_local_addresses():
		if a.count(".") != 3 or not is_private(a) or a.begins_with("127.") or a.begins_with("169.254.") or a.begins_with("100."):
			continue
		for last: String in [".1", ".254"]:
			var gate := a.substr(0, a.rfind(".")) + last
			var who := _nat_pmp(gate, PackedByteArray([0, 0]), 12)
			if who.is_empty():
				continue
			var ask := func(secs: int) -> PackedByteArray:
				var b := StreamPeerBuffer.new()
				b.big_endian = true
				b.put_u32(0x00010000)
				b.put_u16(p)
				b.put_u16(p if secs > 0 else 0)
				b.put_u32(secs)
				return _nat_pmp(gate, b.data_array, 16)
			var got: PackedByteArray = ask.call(14400)
			if not got.is_empty():
				return [true, "%d.%d.%d.%d" % [who[8], who[9], who[10], who[11]], got[10] * 256 + got[11], func() -> void: ask.call(0)]
	return [false, "", 0, Callable()]


static func _nat_pmp(gate: String, what: PackedByteArray, size: int) -> PackedByteArray:
	var u := PacketPeerUDP.new()
	if u.connect_to_host(gate, 5351) != OK:
		return PackedByteArray()
	for i in 3:
		u.put_packet(what)
		for k in 16:
			OS.delay_msec(15)
			while u.get_available_packet_count() > 0:
				var d := u.get_packet()
				if d.size() >= size and d[1] == what[1] + 128 and d[2] == 0 and d[3] == 0:
					return d
	return PackedByteArray()


func _router_done(t: Thread, session: int, got: Array) -> void:
	t.wait_to_finish()
	if session != _session or not online:
		if (got[3] as Callable).is_valid():
			_closing = WorkerThreadPool.add_task(got[3])
		return
	print("[net] router opened the door: ", got[0])
	if got[0]:
		_close_door = got[3]
		var ip := str(got[1])
		if external_ip == "" and ip.is_valid_ip_address() and not is_private(ip):
			external_ip = ip
			external_port = int(got[2])
		# A router behind another router opens a door that leads to a corridor.
		if ip != "" and ip == external_ip:
			door = "open"
			if _doorman:
				_doorman.ways.push_front([ip, int(got[2])])
	if door == "asking":
		door = "home"
	address_known.emit()


static func is_private(ip: String) -> bool:
	if ip.begins_with("10.") or ip.begins_with("192.168.") or ip.begins_with("127.") or ip.begins_with("169.254."):
		return true
	var p := ip.split(".")
	if p.size() != 4:
		return true
	return (p[0] == "172" and int(p[1]) >= 16 and int(p[1]) < 32) or (p[0] == "100" and int(p[1]) >= 64 and int(p[1]) < 128)


static func lan_ip() -> String:
	var best := "127.0.0.1"
	for a in IP.get_local_addresses():
		if a.is_valid_ip_address() and a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."):
			if a.begins_with("192.168."):
				return a
			best = a
	return best


## Four address bytes and two port bytes as ten easy characters.
static func to_code(ip: String, p: int) -> String:
	var v := 0
	for b in ip.split("."):
		v = v * 256 + clampi(int(b), 0, 255)
	v = v * 65536 + clampi(p, 0, 65535)
	var s := ""
	for i in 10:
		s = CODE_CHARS[v & 31] + s
		v >>= 5
	return s.left(5) + "-" + s.right(5)


## Accepts a join code or a plain address. Returns {} when it is neither.
static func from_code(text: String) -> Dictionary:
	var t := text.strip_edges().to_upper()
	if t.count(".") == 3 or t == "LOCALHOST":
		var hp := t.split(":")
		var ip := "127.0.0.1" if hp[0] == "LOCALHOST" else hp[0]
		if not ip.is_valid_ip_address():
			return {}
		return {"ip": ip, "port": int(hp[1]) if hp.size() > 1 and hp[1].is_valid_int() else PORT, "typed": true}
	t = t.replace("-", "").replace(" ", "").replace("0", "O").replace("1", "I").replace("O", "Q").replace("I", "J")
	if t.length() != 10:
		return {}
	var v := 0
	for c in t:
		var i := CODE_CHARS.find(c)
		if i < 0:
			return {}
		v = v * 32 + i
	var p := v & 65535
	v >>= 16
	return {"ip": "%d.%d.%d.%d" % [(v >> 24) & 255, (v >> 16) & 255, (v >> 8) & 255, v & 255], "port": p}
