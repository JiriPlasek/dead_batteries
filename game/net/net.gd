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

const PORT := 27115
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
	var ping_ms := 0

	func pack() -> Dictionary:
		return {"s": slot, "p": peer, "n": name, "b": bot, "r": ready, "c": car, "h": human, "w": worn, "g": ping_ms}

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
		p.ping_ms = int(d.get("g", 0))
		return p

var players: Dictionary[int, Player] = {}
var my_slot := -1
var online := false
## True once the host accepted us (or we are the host).
var active := false
var external_ip := ""
var upnp_state := "off"
var upnp_mapped := false
var port := PORT
## The host closes the door to brand new players only when the table is full; joining mid-run is allowed.
var found_games: Dictionary[String, Dictionary] = {}

var _clock_offset := 0.0
var _held := -1.0
var _best_rtt := 999.0
var _ping_t := 0.0
var _beacon: PacketPeerUDP
var _beacon_t := 0.0
var _listen: PacketPeerUDP
var _upnp: UPNP
var _upnp_thread: Thread
var _join_deadline := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	multiplayer.peer_disconnected.connect(_on_peer_gone)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(func() -> void: _fail("Nobody answered. Check the code, and that the host is still there."))
	multiplayer.server_disconnected.connect(func() -> void: _end("The host has gone home."))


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
	return _held if _held >= 0.0 else Time.get_ticks_usec() * 0.000001 + _clock_offset


## Stops the clock while a solo game is paused.
func hold(on: bool) -> void:
	if on and _held < 0.0:
		_held = now()
	elif not on and _held >= 0.0:
		_clock_offset = _held - Time.get_ticks_usec() * 0.000001
		_held = -1.0


func my_look() -> Dictionary:
	return {"n": str(Profile.data["name"]), "c": str(Profile.data["car"]), "h": str(Profile.data["human"]), "w": Profile.data["worn"]}


# --- Starting and stopping ------------------------------------------------------------------------------------------

func host(open_to_others: bool, on_port := PORT) -> Error:
	leave()
	port = on_port
	if open_to_others:
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_server(port, 24)
		if err != OK:
			return err
		peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
		multiplayer.multiplayer_peer = peer
		online = true
		_start_beacon()
		_start_upnp()
	active = true
	my_slot = 0
	var p := _make_player(0, 1, my_look())
	players[0] = p
	lobby_changed.emit()
	return OK


func join(address: String, on_port := PORT) -> Error:
	leave()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, on_port)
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
	if online:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	if upnp_mapped and _upnp:
		_upnp.delete_port_mapping(port, "UDP")
	upnp_mapped = false
	upnp_state = "off"
	external_ip = ""
	online = false
	active = false
	my_slot = -1
	players.clear()
	_clock_offset = 0.0
	_best_rtt = 999.0
	_join_deadline = 0.0


func _fail(reason: String) -> void:
	leave()
	join_failed.emit(reason)


func _end(reason: String) -> void:
	var was := active
	leave()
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
	return p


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
	_clock_offset = host_now - Time.get_ticks_usec() * 0.000001
	_join_deadline = 0.0


func _push_lobby() -> void:
	var all: Array[Dictionary] = []
	for p: Player in players.values():
		all.append(p.pack())
	if online:
		_lobby.rpc(all)
	lobby_changed.emit()


@rpc("authority", "call_remote", "reliable")
func _lobby(all: Array[Dictionary]) -> void:
	var gone: Array[int] = []
	var next: Dictionary[int, Player] = {}
	for d in all:
		var p := Player.unpack(d)
		next[p.slot] = p
	for s: int in players:
		if not next.has(s):
			gone.append(s)
	var old := players
	players = next
	for s in gone:
		player_left.emit(s, old[s].name)
	if not active and players.has(my_slot):
		active = true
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
	p.ready = ready
	p.ping_ms = players[slot].ping_ms
	players[slot] = p
	_push_lobby()


func slot_of(peer: int) -> int:
	for s: int in players:
		if players[s].peer == peer and not players[s].bot:
			return s
	return -1


func _on_peer_gone(peer: int) -> void:
	if not multiplayer.is_server():
		return
	var s := slot_of(peer)
	if s >= 0:
		remove_player(s)


func remove_player(slot: int) -> void:
	if not multiplayer.is_server() or not players.has(slot) or slot == my_slot:
		return
	var p := players[slot]
	players.erase(slot)
	if online and not p.bot and multiplayer.get_peers().has(p.peer):
		_refuse(p.peer, "The host has shown you the door.")
	_push_lobby()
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
	_poll_beacons(dt)
	if online and active and not multiplayer.is_server():
		_ping_t -= dt
		if _ping_t <= 0.0:
			_ping_t = 0.25 if _best_rtt > 900.0 else 1.0
			_ping.rpc_id(1, Time.get_ticks_usec() * 0.000001, int(minf(_best_rtt, 9.0) * 1000.0))


@rpc("any_peer", "call_remote", "unreliable")
func _ping(sent: float, rtt_ms: int) -> void:
	if multiplayer.is_server():
		var peer := multiplayer.get_remote_sender_id()
		var s := slot_of(peer)
		if s >= 0:
			players[s].ping_ms = rtt_ms
		_pong.rpc_id(peer, sent, now())


@rpc("authority", "call_remote", "unreliable")
func _pong(sent: float, host_now: float) -> void:
	var t := Time.get_ticks_usec() * 0.000001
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
	_beacon.set_dest_address("255.255.255.255", BEACON_PORT)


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


## Asks the home router to let friends in. Runs on a thread because routers think slowly.
func _start_upnp() -> void:
	if App.is_test_run() or App.has("no-upnp"):
		return
	upnp_state = "asking"
	_upnp = UPNP.new()
	_upnp_thread = Thread.new()
	_upnp_thread.start(_upnp_work.bind(port))


func _upnp_work(p: int) -> void:
	var ok := false
	var ip := ""
	if _upnp.discover(2500, 2, "InternetGatewayDevice") == UPNP.UPNP_RESULT_SUCCESS and _upnp.get_gateway() and _upnp.get_gateway().is_valid_gateway():
		ok = _upnp.add_port_mapping(p, p, "Dead Batteries", "UDP", 0) == UPNP.UPNP_RESULT_SUCCESS
		ip = _upnp.query_external_address()
	_upnp_done.call_deferred(ok, ip)


func _upnp_done(ok: bool, ip: String) -> void:
	_upnp_thread.wait_to_finish()
	if not online:
		return
	upnp_mapped = ok
	external_ip = ip
	upnp_state = "open" if ok and ip.is_valid_ip_address() and not is_private(ip) else "closed"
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
		return {"ip": ip, "port": int(hp[1]) if hp.size() > 1 and hp[1].is_valid_int() else PORT}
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
