class_name Doorman
extends RefCounted
## The host's side of letting friends in from anywhere. A router only lets in answers, so when somebody with the code
## leaves a note saying where they will be calling from, the host calls there first. After that their call is an answer.

const KEEP_EVERY := 10.0
const KNOCK_SECS := 14.0
const MAX_KNOCKS := 12
const MAX_WAYS := 10
const SCATTER := 120.0                 ## Doors tried per second at a router that hands out random numbers.

class Guest:
	var ways: Array[Array] = []        ## [address, port], best guess first.
	var step := 0                      ## Their router counts its port numbers up by this much. 0 = it does not.
	var many := false                  ## They opened a lot of doors at random numbers. One of them will do.
	var from := 0
	var tried := 0
	var due := 0.0
	var t := 0.0
	var tick := 0.0

var ways: Array[Array] = []            ## Everywhere we might be reached, told to whoever has the code.
var fickle := false                    ## Our router is the difficult one.
var heard := 0                         ## Friends who left a note so far.
var _conn: ENetConnection
var _keep: Array = []
var _keep_t := 0.0
var _box: Mailbox
var _guests: Dictionary[String, Guest] = {}


func open(conn: ENetConnection, code: String, my_ways: Array[Array], keep: Array) -> void:
	_conn = conn
	ways = my_ways
	_keep = keep
	_box = Mailbox.new()
	_box.note.connect(_on_note)
	_box.open(code, "h")


func close() -> void:
	if _box:
		_box.close()
	_box = null
	_guests.clear()
	_conn = null


## Friends with the code can find us right now.
func listening() -> bool:
	return _box != null and _box.up > 0


func poll(dt: float) -> void:
	if _conn == null:
		return
	if _box:
		_box.poll(dt)
	_keep_t -= dt
	if _keep_t <= 0.0 and not _keep.is_empty():
		# The router forgets our port number unless we use it.
		_keep_t = KEEP_EVERY
		_conn.socket_send(str(_keep[0]), int(_keep[1]), Stun.question())
	for k: String in _guests.keys():
		var g := _guests[k]
		g.t += dt
		g.tick -= dt
		if g.t > KNOCK_SECS:
			_guests.erase(k)
			continue
		if g.tick <= 0.0:
			g.tick = 0.22
			_call(g)
		if g.many and not g.ways.is_empty():
			g.due = minf(g.due + dt * SCATTER, 12.0)
			while g.due >= 1.0:
				g.due -= 1.0
				# Every port from 1024 up once, in an order that jumps about.
				_conn.socket_send(str(g.ways[0][0]), 1024 + (g.from + g.tried * 40505) % 64512, PackedByteArray([0]))
				g.tried += 1


func _on_note(d: Dictionary) -> void:
	var who := str(d.get("n", ""))
	if who.length() < 8 or who.length() > 40 or not who.is_valid_hex_number():
		return
	if not _guests.has(who):
		if _guests.size() >= MAX_KNOCKS:
			return
		var g := Guest.new()
		g.ways = clean(d.get("w", []))
		g.step = clampi(int(d.get("s", 0)), -16, 16)
		_guests[who] = g
		heard += 1
		_call(g)
	var g := _guests[who]
	if int(d.get("b", 0)) == 1 and not g.many:
		g.many = true
		g.from = randi() % 64512
		g.t = 0.0
	_box.leave(who, {"w": ways, "b": 1 if g.many else 0, "f": 1 if fickle else 0})


## One byte is enough: it opens our router for their answer, and if ours is the router that keeps changing numbers it
## shows them the new one.
func _call(g: Guest) -> void:
	for w in g.ways:
		_conn.socket_send(str(w[0]), int(w[1]), PackedByteArray([0]))
	if g.step != 0 and not g.ways.is_empty():
		# They get another number for us than the one they were told about. It is usually one of the next few.
		for i in 12:
			_conn.socket_send(str(g.ways[0][0]), clampi(int(g.ways[0][1]) + g.step * (2 + i), 1, 65535), PackedByteArray([0]))


## Addresses somebody else sent us: only proper ones, and not too many.
static func clean(v: Variant) -> Array[Array]:
	var out: Array[Array] = []
	if v is Array:
		for w: Variant in v:
			if w is Array and (w as Array).size() == 2 and out.size() < MAX_WAYS:
				var ip := str((w as Array)[0])
				var p := int((w as Array)[1])
				if p > 0 and p < 65536 and is_somewhere(ip):
					out.append([ip, p])
	return out


## One particular machine: not this one, not everybody, not nobody.
static func is_somewhere(ip: String) -> bool:
	if not ip.is_valid_ip_address():
		return false
	if ip.contains(":"):
		# Ordinary IPv6 addresses start with 2 or 3, those of private networks with fc or fd.
		var c := ip.to_lower()
		return c.begins_with("2") or c.begins_with("3") or c.begins_with("fc") or c.begins_with("fd")
	var first := int(ip.get_slice(".", 0))
	return first > 0 and first != 127 and first < 224


## The addresses this machine has by itself: at home, over a VPN, and on IPv6.
static func own_ways(port: int) -> Array[Array]:
	var home: Array[Array] = []
	var six: Array[Array] = []
	for a in IP.get_local_addresses():
		if a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."):
			if a.begins_with("192.168."):
				home.push_front([a, port])
			else:
				home.append([a, port])
		elif a.contains(":") and (a.begins_with("2") or a.begins_with("3")) and not a.begins_with("2001:0:") and not a.begins_with("2002:"):
			six.append([a, port])
	return six.slice(0, 2) + home.slice(0, 4)
