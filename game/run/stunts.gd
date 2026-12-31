class_name Stunts
extends Node
## The jumps with a name on a board. Leave the ground in the right place, come down in the right place, and everybody at
## the table is paid: once per jump and wave. Every machine watches its own drivers, the host keeps the list and pays.

const PER_SKULL := 7.0                 ## Dollars per skull on the board, alone at the table.
const HANG := 0.4                      ## Seconds in the air; less than that was a kerb.
const HIGH := 3.0                      ## How far above or below the middle of a landing place still counts.
const LANDS := 0.35                    ## Seconds on the ground before it counts as landed and not as bounced off.

class Flight:
	var jump := -1
	var back := false                    ## Started at the far end.
	var air := 0.0
	var down := 0.0
	var was := Vector3.ZERO

var jumps: Array = []                  ## From the map: see tools/maps/desert.py.
var paid: Dictionary[int, int] = {}    ## Jump -> who did it first in this wave.
var _flights: Dictionary[int, Flight] = {}


func _init() -> void:
	name = "Stunts"
	Game.stunts = self


func open(data: MapData) -> void:
	jumps = data.layout.get("jumps", [])
	new_wave()


func new_wave() -> void:
	paid.clear()
	_flights.clear()


static func inside(zones: Array, p: Vector3) -> bool:
	for z: Array in zones:
		if absf(p.y - float(z[1])) < HIGH and Vector2(p.x - float(z[0]), p.z - float(z[2])).length_squared() < float(z[3]) * float(z[3]):
			return true
	return false


static func threaded(j: Dictionary, a: Vector3, b: Vector3) -> bool:
	if not j.has("through"):
		return false
	var w: Array = j["through"]
	var m := Vector3(w[0], w[1], w[2])
	return Geometry3D.get_closest_point_to_segment(m, a, b).distance_squared_to(m) < float(w[3]) * float(w[3])


func _physics_process(dt: float) -> void:
	if Game.run == null or not Game.run.fighting() or Engine.get_physics_frames() % 2 != 0:
		return
	for s: int in Game.cars.all:
		var c := Game.cars.all[s]
		if c.mine and Net.players.has(s) and not Net.players[s].bot:
			_watch(c, dt * 2.0)


func _watch(c: Car, dt: float) -> void:
	var p := c.global_position
	var f: Flight = _flights.get(c.slot)
	if not c.alive:
		_flights.erase(c.slot)
		return
	if not c.grounded and c.get_contact_count() == 0:
		if f:
			f.air += dt
			f.down = 0.0
			if f.air > HANG and threaded(jumps[f.jump], f.was, p):
				_made(f, c)
			f.was = p
		return
	if f and f.air > HANG:
		var j: Dictionary = jumps[f.jump]
		if inside(j["a"] if f.back else j["b"], p):
			f.down += dt
			if f.down > LANDS:
				_made(f, c)
			return
	# On the ground: is this the edge of something?
	if f == null:
		f = Flight.new()
	f.jump = -1
	f.air = 0.0
	f.down = 0.0
	f.was = p
	for i in jumps.size():
		var j: Dictionary = jumps[i]
		if inside(j["a"], p):
			f.jump = i
			f.back = false
			break
		if j["both"] and inside(j["b"], p):
			f.jump = i
			f.back = true
			break
	if f.jump >= 0:
		_flights[c.slot] = f
	else:
		_flights.erase(c.slot)


func _made(f: Flight, c: Car) -> void:
	_flights.erase(c.slot)
	_claim.rpc_id(1, f.jump, c.slot)


## Host: is it true, and has it been paid?
@rpc("any_peer", "call_local", "reliable", 5)
func _claim(jump: int, slot: int) -> void:
	if not multiplayer.is_server() or jump < 0 or jump >= jumps.size() or not Net.players.has(slot) or not Game.run.fighting():
		return
	var from := multiplayer.get_remote_sender_id()
	var c := Game.cars.get_car(slot)
	if from != 0 and Net.players[slot].peer != from or c == null:
		return
	# What the host sees is a moment old, so only roughly.
	var j: Dictionary = jumps[jump]
	var near := false
	for z: Array in (j["b"] as Array) + ((j["a"] as Array) if j["both"] else []) + ([j["through"]] if j.has("through") else []):
		near = near or Vector3(z[0], z[1], z[2]).distance_to(c.global_position) < float(z[3]) + 30.0
	if not near:
		return
	var cash := 0
	if not paid.has(jump):
		cash = maxi(1, roundi(PER_SKULL * float(j["skulls"]) * sqrt(Run.share_of(Net.players.size()))))
		Game.run.bonus(cash)
		Game.run.board.jumped(slot, float(j["skulls"]))
	_tell.rpc(jump, slot, cash)


@rpc("authority", "call_local", "reliable", 5)
func _tell(jump: int, slot: int, cash: int) -> void:
	if jump >= jumps.size():
		return
	var c := Game.cars.get_car(slot)
	var called := str(jumps[jump]["title"])
	var me := slot == Net.my_slot
	if cash > 0:
		paid[jump] = slot
	if c:
		Game.vfx.shock(c.global_position, 7.0, Color(1.0, 0.72, 0.25), 0.45)
		Game.vfx.sparks(c.global_position + Vector3.UP, Vector3.UP, 22, Color(1.0, 0.8, 0.35))
	if Game.hud == null:
		return
	if cash <= 0:
		if me and c:
			Game.hud.word(c.global_position + Vector3.UP * 2.6, "AGAIN!", Look.AMBER)
	elif me:
		Game.hud.title(called, "$%d%s" % [cash, " for everybody" if Net.players.size() > 1 else ". Buy something for the pain."], Look.AMBER)
		Sfx.ui("cash_big")
		Sfx.dale("big_air", 1, 14.0)
	else:
		Game.hud.note("%s: %s  +$%d" % [Net.players[slot].name if Net.players.has(slot) else "Somebody", called, cash], Look.AMBER)
		Sfx.ui("cash_big", -8.0)
