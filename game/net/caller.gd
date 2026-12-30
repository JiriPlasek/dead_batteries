class_name Caller
extends RefCounted
## The friend's side: from a code to an open line. Tries every way there might be at once, over one port, and takes the
## first that answers. If that takes too long, or our router gives us a new number for everybody we talk to, it also
## opens a couple of hundred ports and lets the host knock at random: with that many doors one of them is soon hit.

signal progress(text: String)
signal found(ip: String, port: int, local_port: int)
signal failed(why: String)

const PATIENCE := 22.0
const AGAIN := 0.35
const TRY_HARDER := 6.0
const DOORS := 220

class Way:
	var ip := ""
	var port := 0
	var t := 0.0

var how := ""                          ## Afterwards: "home", "internet", "ipv6" or "doors".
var secs := 0.0                        ## How long it took.
var _stun := Stun.new()
var _box := Mailbox.new()
var _udp: PacketPeerUDP
var _hello := _make_hello()
var _ways: Array[Way] = []
var _to: Array = []
var _by_code := true
var _me := ""
var _note_t := 0.0
var _answered := false
var _hard := false                     ## The doors are open.
var _host_knows := false               ## ... and the host knows about them.
var _host_fickle := false
var _doors: Array[PacketPeerUDP] = []
var _doors_t := 0.0
var _over := false


## `ip` and `port` are what the code says. `by_code` is false when somebody typed an address instead.
func start(ip: String, port: int, code: String, by_code := true) -> Error:
	_to = [ip, port]
	_by_code = by_code
	_me = Crypto.new().generate_random_bytes(8).hex_encode()
	var err := _stun.start(0)
	if err != OK:
		return err
	_box.note.connect(_on_note)
	_box.open(code, _me)
	progress.emit("Looking for the table...")
	return OK


func stop() -> void:
	_over = true
	_stun.stop()
	_box.close()
	_ways.clear()
	for u in _doors:
		u.close()
	_doors.clear()
	if _udp:
		_udp.close()
	_udp = null


func poll(dt: float) -> void:
	if _over:
		return
	secs += dt
	_box.poll(dt)
	if not _stun.done:
		_stun.poll(dt)
		if _stun.done:
			_open_line()
		return
	if _udp == null:
		return
	if not _hard and _by_code and _stun.ip != "" and (_stun.fickle or secs > TRY_HARDER):
		_open_doors()
	_note_t -= dt
	if (not _answered or (_hard and not _host_knows)) and _note_t <= 0.0 and _box.up > 0:
		_note_t = 0.8
		_leave_note()
	for w in _ways:
		w.t -= dt
		if w.t <= 0.0:
			w.t = AGAIN
			if _udp.set_dest_address(w.ip, w.port) == OK:
				_udp.put_packet(_hello)
	while _udp.get_available_packet_count() > 0:
		var d := _udp.get_packet()
		var ip := _udp.get_packet_ip()
		var port := _udp.get_packet_port()
		if d.size() == 1:
			# The host is calling us, perhaps from a number nobody told us about.
			_add(ip, port)
		elif d.size() >= 8:
			for w in _ways:
				if w.ip == ip and w.port == port:
					_win(ip, port, _stun.local_port)
					return
	if _hard:
		_watch_doors(dt)
	if not _over and secs > PATIENCE:
		_lose()


func _leave_note() -> void:
	var mine: Array[Array] = []
	if _stun.ip != "":
		mine.append([_stun.ip, _stun.port])
	mine.append_array(Doorman.own_ways(_stun.local_port))
	_box.leave("h", {"n": _me, "w": mine, "s": _stun.step if _stun.fickle and absi(_stun.step) <= 16 else 0, "b": 1 if _hard else 0})


func _open_line() -> void:
	_udp = PacketPeerUDP.new()
	if _udp.bind(_stun.local_port) != OK:
		stop()
		failed.emit("This computer would not open a port. Try again.")
		return
	_add(str(_to[0]), int(_to[1]))
	# Whoever set up their router by hand did it for the usual number.
	_add(str(_to[0]), Net.PORT)
	_add(str(_to[0]), Net.SPARE_PORT)


## The first packet of an ENet connection, written by hand. Godot can only call one address at a time; this way we can
## ask at all of them and see which one the table answers from. It claims a number that no real connection of ours has,
## so late answers do no harm, and the table forgets about it by itself.
static func _make_hello() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.big_endian = true
	b.put_u16(0x8FFF)                  # To nobody in particular, with the time.
	b.put_u16(Time.get_ticks_msec() & 0xFFFF)
	b.put_u8(0x82)                     # Connect, please confirm.
	b.put_u8(0xFF)
	b.put_u16(1)
	b.put_u16(0x0ABC)                  # Our number.
	b.put_u16(0xFFFF)
	for v: int in [1392, 65536, 2, 0, 0, 5000, 2, 2, randi(), 0]:
		b.put_u32(v)
	return b.data_array


func _open_doors() -> void:
	_hard = true
	for i in DOORS:
		var u := PacketPeerUDP.new()
		if u.bind(0) != OK:
			break
		u.set_dest_address(str(_to[0]), int(_to[1]))
		_doors.append(u)
	if _answered:
		progress.emit("The door is stuck. Trying harder...")


func _watch_doors(dt: float) -> void:
	_doors_t -= dt
	var push := _doors_t <= 0.0
	if push:
		_doors_t = 4.0
	for u in _doors:
		if push:
			u.put_packet(PackedByteArray([0]))
		while u.get_available_packet_count() > 0:
			u.get_packet()
			if u.get_packet_ip() == str(_to[0]) and u.get_packet_port() == int(_to[1]):
				_win(str(_to[0]), int(_to[1]), u.get_local_port())
				how = "doors"
				return


func _add(ip: String, port: int) -> void:
	for w in _ways:
		if w.ip == ip and w.port == port:
			return
	if _ways.size() >= 12:
		return
	var w := Way.new()
	w.ip = ip
	w.port = port
	_ways.append(w)


func _on_note(d: Dictionary) -> void:
	if _over or _udp == null:
		return
	if not _answered:
		_answered = true
		progress.emit("Found it. Knocking on the door...")
	_host_knows = int(d.get("b", 0)) == 1
	_host_fickle = int(d.get("f", 0)) == 1
	for w in Doorman.clean(d.get("w", [])):
		_add(str(w[0]), int(w[1]))


func _win(ip: String, port: int, local: int) -> void:
	how = "doors" if local != _stun.local_port else ("ipv6" if ip.contains(":") else ("home" if Net.is_private(ip) else "internet"))
	stop()
	found.emit(ip, port, local)


func _lose() -> void:
	var boards := _box.up
	var why := ""
	if _answered:
		if _host_fickle and not _stun.fickle:
			why = "The table is there, but your friend's router lets nobody in. Swap places: you host, they join you."
		elif _stun.fickle and _host_fickle:
			why = "The table is there, but both your routers hide you too well. One of you needs another connection."
		elif _stun.fickle:
			why = "The table is there, but the routers will not let you through. Yours is the difficult one, as on mobile internet. Try another connection."
		else:
			why = "The table is there, but the routers will not let you through. Try once more, then swap places: you host, they join."
	elif not _by_code:
		why = "Nobody answered at that address. Ask your friend for the code instead: it also works when their router lets nobody in."
	elif boards > 0:
		why = "Nobody is at that table. The code changes every time a table is opened, so ask for the one on their screen now."
	elif _stun.ip == "":
		why = "This computer does not seem to be on the internet."
	else:
		why = "Nobody answered. Check the code, and that your friend is still at the table."
	stop()
	failed.emit(why)
