class_name Stun
extends RefCounted
## Finds out from which address the internet sees one of our ports, by asking public STUN servers (RFC 5389).
## The question is twenty bytes: a type, a constant and a random number. Nothing about the player is in it.

const SERVERS: Array[Array] = [["stun.cloudflare.com", 3478], ["stun.l.google.com", 19302], ["stun1.l.google.com", 19302]]
const COOKIE := 0x2112A442
const PATIENCE := 1.8

var done := false
var ip := ""                           ## What the first server saw.
var port := 0
var local_port := 0
## The router gives this port a new number for every place we talk to. Friends can't be told a number that works.
var fickle := false
var step := 0                          ## How far apart those numbers are.
var keep: Array = []                   ## [address, port] of a server that answers, to talk to now and then.

var _udp := PacketPeerUDP.new()
var _ids: Array[int] = []              ## Name lookups that are still running.
var _at: Array[String] = []
var _heard: Dictionary[int, Array] = {}
var _t := 0.0
var _ask_t := 0.0


func start(on_port := 0) -> Error:
	var err := _udp.bind(on_port)
	if err != OK:
		return err
	local_port = _udp.get_local_port()
	for s: Array in SERVERS:
		_ids.append(IP.resolve_hostname_queue_item(str(s[0]), IP.TYPE_IPV4))
		_at.append("")
	return OK


func stop() -> void:
	_udp.close()
	for i in _ids:
		if i != IP.RESOLVER_INVALID_ID:
			IP.erase_resolve_item(i)
	_ids.clear()


## Call every frame until `done`. The port is free again by then.
func poll(dt: float) -> void:
	if done:
		return
	_t += dt
	_ask_t -= dt
	for i in _ids.size():
		if _at[i] == "" and _ids[i] != IP.RESOLVER_INVALID_ID and IP.get_resolve_item_status(_ids[i]) == IP.RESOLVER_STATUS_DONE:
			_at[i] = IP.get_resolve_item_address(_ids[i])
			_ask(i)
	if _ask_t <= 0.0:
		_ask_t = 0.3
		for i in _at.size():
			if _at[i] != "" and not _heard.has(i):
				_ask(i)
	while _udp.get_available_packet_count() > 0:
		var got := answer(_udp.get_packet())
		var from := _udp.get_packet_ip()
		if got.is_empty():
			continue
		for i in _at.size():
			if _at[i] == from and not _heard.has(i):
				_heard[i] = got
				if ip == "":
					ip = got[0]
					port = got[1]
					keep = [_at[i], int(SERVERS[i][1])]
				elif int(got[1]) != port:
					fickle = true
					step = int(got[1]) - port
	if _heard.size() >= 2 or _t > PATIENCE:
		done = true
		stop()


func _ask(i: int) -> void:
	_udp.set_dest_address(_at[i], int(SERVERS[i][1]))
	_udp.put_packet(question())


static func question() -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.big_endian = true
	b.put_u16(1)
	b.put_u16(0)
	b.put_u32(COOKIE)
	for i in 3:
		b.put_u32(randi())
	return b.data_array


## [address, port] from a server's answer, or nothing when it is something else.
static func answer(d: PackedByteArray) -> Array:
	if d.size() < 20 or d[0] != 1 or d[1] != 1:
		return []
	var b := StreamPeerBuffer.new()
	b.big_endian = true
	b.data_array = d
	b.seek(20)
	while b.get_available_bytes() >= 4:
		var kind := b.get_u16()
		var n := b.get_u16()
		var next := b.get_position() + n + (4 - n % 4) % 4
		if (kind == 0x0020 or kind == 0x0001) and n >= 8 and b.get_available_bytes() >= 8:
			b.get_u8()
			var family := b.get_u8()
			var p := b.get_u16()
			var a := b.get_u32()
			if family == 1:
				if kind == 0x0020:
					p ^= COOKIE >> 16
					a ^= COOKIE
				return ["%d.%d.%d.%d" % [(a >> 24) & 255, (a >> 16) & 255, (a >> 8) & 255, a & 255], p]
		if next > d.size():
			break
		b.seek(next)
	return []
