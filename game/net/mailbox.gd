class_name Mailbox
extends RefCounted
## Two games that share nothing but a code leave each other notes on public message boards (MQTT brokers), to say from
## where they will be calling. Where the box is and how the notes are locked both come from the code. The boards see
## random-looking names and random-looking bytes, never the code, a name or an address inside a note.
## Several boards are used at once, so one that is down does not matter.

signal note(what: Dictionary)

const BOARDS: Array[Array] = [["broker.emqx.io", 8883], ["broker.hivemq.com", 8883], ["test.mosquitto.org", 8886]]
const ROUNDS := 6000                   ## Makes guessing codes from what the boards can see expensive.
const MAX_NOTE := 2048

enum St { REST, NAME, TCP, TLS, HELLO, UP }

class Board:
	var host := ""
	var port := 0
	var state := St.REST
	var t := 0.0
	var wait := 0.0                    ## Before it tries again.
	var fails := 0
	var id := IP.RESOLVER_INVALID_ID
	var tcp: StreamPeerTCP
	var tls: StreamPeerTLS
	var in_ := PackedByteArray()
	var quiet := 0.0                   ## Seconds since we last said something.
	var pong := 0.0

var up := 0                            ## How many boards we are on right now.
var _boards: Array[Board] = []
var _seal := PackedByteArray()
var _mac := PackedByteArray()
var _root := ""
var _mine := ""                        ## The topic we read.
var _crypto := Crypto.new()


## `me` is "h" for the host, anything else for a caller.
func open(code: String, me: String) -> void:
	var k := ("dead batteries, table " + code).sha256_buffer()
	var h := HashingContext.new()
	for i in ROUNDS:
		h.start(HashingContext.HASH_SHA256)
		h.update(k)
		k = h.finish()
	_seal = _derive(k, 1)
	_mac = _derive(k, 2)
	_root = "dbt1/" + _derive(k, 3).slice(0, 16).hex_encode() + "/"
	_mine = _root + me
	for b: Array in BOARDS:
		var x := Board.new()
		x.host = b[0]
		x.port = b[1]
		_boards.append(x)


func close() -> void:
	for b in _boards:
		if b.state == St.UP:
			_put(b, PackedByteArray([0xE0, 0]))
		_drop(b)
	_boards.clear()
	up = 0


static func _derive(k: PackedByteArray, n: int) -> PackedByteArray:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(k)
	h.update(PackedByteArray([n]))
	return h.finish()


## Puts a note in the box of `to` on every board we are on.
func leave(to: String, what: Dictionary) -> void:
	var body := lock(JSON.stringify(what).to_utf8_buffer())
	for b in _boards:
		if b.state == St.UP:
			_put(b, _packet(0x30, _text(_root + to) + body))


# --- Locking ---------------------------------------------------------------------------------------------------------------

func lock(plain: PackedByteArray) -> PackedByteArray:
	var pad := 16 - plain.size() % 16
	for i in pad:
		plain.append(pad)
	var iv := _crypto.generate_random_bytes(16)
	var a := AESContext.new()
	a.start(AESContext.MODE_CBC_ENCRYPT, _seal, iv)
	var out := iv + a.update(plain)
	a.finish()
	return out + _sign(out)


func unlock(d: PackedByteArray) -> PackedByteArray:
	if d.size() < 48 or d.size() > MAX_NOTE or d.size() % 16 != 0:
		return PackedByteArray()
	var body := d.slice(0, d.size() - 16)
	if not _crypto.constant_time_compare(_sign(body), d.slice(d.size() - 16)):
		return PackedByteArray()
	var a := AESContext.new()
	a.start(AESContext.MODE_CBC_DECRYPT, _seal, body.slice(0, 16))
	var plain := a.update(body.slice(16))
	a.finish()
	var pad := plain[plain.size() - 1]
	return plain.slice(0, plain.size() - pad) if pad > 0 and pad <= 16 else PackedByteArray()


func _sign(d: PackedByteArray) -> PackedByteArray:
	return _crypto.hmac_digest(HashingContext.HASH_SHA256, _mac, d).slice(0, 16)


# --- The boards ---------------------------------------------------------------------------------------------------------------

func poll(dt: float) -> void:
	up = 0
	for b in _boards:
		_step(b, dt)
		if b.state == St.UP:
			up += 1


func _step(b: Board, dt: float) -> void:
	b.t += dt
	if b.state != St.REST and b.state != St.UP and b.t > 9.0:
		_drop(b)
		return
	match b.state:
		St.REST:
			b.wait -= dt
			if b.wait <= 0.0:
				b.id = IP.resolve_hostname_queue_item(b.host, IP.TYPE_IPV4)
				_go(b, St.NAME)
		St.NAME:
			var s := IP.get_resolve_item_status(b.id) if b.id != IP.RESOLVER_INVALID_ID else IP.RESOLVER_STATUS_ERROR
			if s == IP.RESOLVER_STATUS_DONE:
				var a := IP.get_resolve_item_address(b.id)
				IP.erase_resolve_item(b.id)
				b.id = IP.RESOLVER_INVALID_ID
				b.tcp = StreamPeerTCP.new()
				if a == "" or b.tcp.connect_to_host(a, b.port) != OK:
					_drop(b)
				else:
					_go(b, St.TCP)
			elif s == IP.RESOLVER_STATUS_ERROR:
				_drop(b)
		St.TCP:
			b.tcp.poll()
			match b.tcp.get_status():
				StreamPeerTCP.STATUS_CONNECTED:
					b.tcp.set_no_delay(true)
					b.tls = StreamPeerTLS.new()
					if b.tls.connect_to_stream(b.tcp, b.host) != OK:
						_drop(b)
					else:
						_go(b, St.TLS)
				StreamPeerTCP.STATUS_ERROR, StreamPeerTCP.STATUS_NONE:
					_drop(b)
		St.TLS:
			b.tls.poll()
			match b.tls.get_status():
				StreamPeerTLS.STATUS_CONNECTED:
					# MQTT 3.1.1, clean session, one minute of silence allowed, a name that means nothing.
					var who := "d" + _crypto.generate_random_bytes(8).hex_encode()
					_put(b, _packet(0x10, _text("MQTT") + PackedByteArray([4, 2, 0, 60]) + _text(who)))
					_go(b, St.HELLO)
				StreamPeerTLS.STATUS_HANDSHAKING:
					pass
				_:
					_drop(b)
		St.HELLO, St.UP:
			b.tls.poll()
			if b.tls.get_status() != StreamPeerTLS.STATUS_CONNECTED:
				_drop(b)
				return
			var n := b.tls.get_available_bytes()
			if n > 0:
				var got := b.tls.get_partial_data(n)
				if int(got[0]) != OK:
					_drop(b)
					return
				b.in_.append_array(got[1])
				_read(b)
			b.quiet += dt
			b.pong += dt
			if b.state == St.UP and b.quiet > 25.0:
				_put(b, PackedByteArray([0xC0, 0]))
			if b.state == St.UP and b.pong > 75.0:
				_drop(b)


func _go(b: Board, s: St) -> void:
	b.state = s
	b.t = 0.0


func _drop(b: Board) -> void:
	if b.id != IP.RESOLVER_INVALID_ID:
		IP.erase_resolve_item(b.id)
		b.id = IP.RESOLVER_INVALID_ID
	if b.tls:
		b.tls.disconnect_from_stream()
	if b.tcp:
		b.tcp.disconnect_from_host()
	b.tls = null
	b.tcp = null
	b.in_ = PackedByteArray()
	b.fails += 1
	b.wait = minf(1.0 * pow(2.0, b.fails), 60.0)
	_go(b, St.REST)


func _put(b: Board, d: PackedByteArray) -> void:
	b.quiet = 0.0
	if b.tls and b.tls.put_data(d) != OK:
		b.t = 99.0


func _read(b: Board) -> void:
	while b.in_.size() >= 2:
		var n := 0
		var k := 1
		var i := 1
		while true:
			if i >= b.in_.size():
				return
			n += (b.in_[i] & 127) * k
			k *= 128
			i += 1
			if b.in_[i - 1] & 128 == 0:
				break
			if i > 4:
				_drop(b)
				return
		if n > 65536:
			_drop(b)
			return
		if b.in_.size() < i + n:
			return
		var kind := b.in_[0] >> 4
		var body := b.in_.slice(i, i + n)
		b.in_ = b.in_.slice(i + n)
		b.pong = 0.0
		match kind:
			2:
				if body.size() < 2 or body[1] != 0:
					_drop(b)
					return
				b.fails = 0
				_go(b, St.UP)
				_put(b, _packet(0x82, PackedByteArray([0, 1]) + _text(_mine) + PackedByteArray([0])))
			3:
				if body.size() < 2:
					continue
				var l := body[0] * 256 + body[1]
				if body.size() < 2 + l or body.slice(2, 2 + l).get_string_from_utf8() != _mine:
					continue
				var plain := unlock(body.slice(2 + l))
				if plain.is_empty():
					continue
				var v: Variant = JSON.parse_string(plain.get_string_from_utf8())
				if v is Dictionary:
					note.emit(v)


static func _text(s: String) -> PackedByteArray:
	var u := s.to_utf8_buffer()
	return PackedByteArray([u.size() >> 8, u.size() & 255]) + u


static func _packet(kind: int, body: PackedByteArray) -> PackedByteArray:
	var out := PackedByteArray([kind])
	var n := body.size()
	while true:
		var d := n % 128
		n /= 128
		out.append(d | (128 if n > 0 else 0))
		if n == 0:
			break
	return out + body
