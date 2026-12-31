class_name Horde
extends Node3D
## Every enemy on the map. The host does the thinking and decides who is dead. Each machine judges for itself what its
## own cars hit and what hits them, so nobody dies to something they did not see.

signal died(f: Foe, slot: int, flags: int)
signal struck(f: Foe, dmg: float, flags: int, slot: int)

const RISE_SECS := 0.95
const DIRECT := 22.0
const SNAP_EVERY := 8                  ## Physics ticks between pictures of the horde: 15 a second.
const LATE := 0.13                     ## How far behind the host the others see it.
const CELLS := 112
const S := Foe.S
const KIND_BULLET := 0
const KIND_PELLETS := 1
const KIND_ROCK := 2
const KIND_DYNAMITE := 3
const KIND_ACID := 4
const KIND_PLASMA := 5
const KIND_ROCKET := 6

enum Ev { WINDUP, SHOT, LOB, BOOM, DEATH }

var foes: Dictionary[int, Foe] = {}
var list: Array[Foe] = []
var parts: Array[Foe] = []             ## What can be hit on the boss. Empty while there is none, or it is asleep.
var flow := Flow.new()
var view: HordeView
var data: MapData
## Set by the director: later waves and bigger groups are tougher.
var hp_scale := 1.0
var dmg_scale := 1.0
var calm := false                      ## Between waves nobody attacks.

var _next := 1
var _tick := 0
var _turn := 0
var _head := PackedInt32Array()
var _link := PackedInt32Array()
var _ev := StreamPeerBuffer.new()
var _hits := StreamPeerBuffer.new()
var _flow_t := 0.0
var _crowd: Dictionary[int, int] = {}
var _ram_rest: Dictionary[int, float] = {}
var _ray := PhysicsRayQueryParameters3D.new()
var _bumped: Dictionary[int, float] = {}  ## Until when a car of mine is not rammed again.
var _strikes: Array[Array] = []        ## [time, foe id, slot] waiting to land on my cars


func _init() -> void:
	name = "Horde"
	_head.resize(CELLS * CELLS)
	_head.fill(-1)
	_ray.collision_mask = 1 | 4


func _ready() -> void:
	view = HordeView.new()
	view.horde = self
	add_child(view)


func open(map: GameMap) -> void:
	clear()
	data = map.data
	flow.finish()
	flow = map.flow
	flow.fresh()


func clear() -> void:
	for f in list:
		if f.node:
			f.node.queue_free()
	foes.clear()
	list.clear()
	for f in parts:
		foes[f.id] = f
	_strikes.clear()
	_ram_rest.clear()
	if view:
		view.clear()


func _exit_tree() -> void:
	flow.finish()


func count() -> int:
	return list.size()


# --- Coming and going -------------------------------------------------------------------------------------------------

## Host only. Everyone else hears about it from the next picture.
func spawn(id: String, at: Vector3, elite := false) -> Foe:
	var d := Content.enemies[id]
	var f := _make(_next, d, elite)
	_next = _next % 65000 + 1
	f.max_hp = d.hp * hp_scale * (3.2 if elite and not d.elite else 1.0)
	f.hp = f.max_hp
	f.pos = at
	f.show = at
	f.last_try = at
	f.state = S.RISE
	f.ready_at = Net.now() + RISE_SECS + randf_range(0.2, 1.0)
	f.side = 1.0 if randf() < 0.5 else -1.0
	f.wander = randf() * TAU
	if d.flies:
		f.alt = 45.0
	var c := Game.cars.nearest_alive(at)
	if c:
		f.yaw = atan2(-(c.global_position.x - at.x), -(c.global_position.z - at.z))
	else:
		f.yaw = randf() * TAU
	f.show_yaw = f.yaw
	return f


func _make(id: int, d: Content.EnemyDef, elite: bool) -> Foe:
	var f := Foe.new()
	f.id = id
	f.def = d
	f.elite = elite or d.elite
	var r := fmod(id * 0.618034, 1.0)
	f.size = d.scale * lerpf(0.93, 1.09, r) * (1.35 if elite and not d.elite else 1.0)
	f.anim_t = r * 3.0
	view.dress(f)
	foes[id] = f
	list.append(f)
	return f


func _drop(f: Foe) -> void:
	f.alive = false
	foes.erase(f.id)
	list.erase(f)
	if f.node:
		f.node.queue_free()
		f.node = null


# --- Questions other systems ask ----------------------------------------------------------------------------------------

func _rebuild_grid() -> void:
	_head.fill(-1)
	if _link.size() < list.size():
		_link.resize(list.size() + 32)
	for i in list.size():
		var p := list[i].show
		var c := clampi(int((p.z + 224.0) * 0.25), 0, CELLS - 1) * CELLS + clampi(int((p.x + 224.0) * 0.25), 0, CELLS - 1)
		_link[i] = _head[c]
		_head[c] = i


## Everybody alive within `r` of a point, measured to their edge.
func near(p: Vector3, r: float) -> Array[Foe]:
	var out: Array[Foe] = []
	var x0 := clampi(int((p.x - r - 3.0 + 224.0) * 0.25), 0, CELLS - 1)
	var x1 := clampi(int((p.x + r + 3.0 + 224.0) * 0.25), 0, CELLS - 1)
	var z0 := clampi(int((p.z - r - 3.0 + 224.0) * 0.25), 0, CELLS - 1)
	var z1 := clampi(int((p.z + r + 3.0 + 224.0) * 0.25), 0, CELLS - 1)
	for z in range(z0, z1 + 1):
		for x in range(x0, x1 + 1):
			var i := _head[z * CELLS + x]
			while i >= 0:
				if i < list.size():
					var f := list[i]
					if f.alive and f.doomed <= 0.0:
						var d := f.centre() - p
						d.y = maxf(absf(d.y) - f.top() * 0.5, 0.0)
						var rr := r + f.radius()
						if d.length_squared() < rr * rr:
							out.append(f)
				i = _link[i]
	if not parts.is_empty():
		var f := _part_near(p, r)
		if f:
			out.append(f)
	return out


## Of somebody big only the closest piece counts: one bang is one hit, however many pieces it reaches.
func _part_near(p: Vector3, r: float) -> Foe:
	var best: Foe = null
	var bd := r
	for f in parts:
		if not f.alive:
			continue
		var d := f.skin(p)
		if d < bd:
			bd = d
			best = f
	return best


func nearest(p: Vector3, r: float, skip: Dictionary = {}) -> Foe:
	var best: Foe = null
	var bd := r * r
	for f in list:
		if f.alive and f.doomed <= 0.0 and f.state != S.RISE and not skip.has(f.id):
			var d := f.centre().distance_squared_to(p)
			if d < bd:
				bd = d
				best = f
	if not parts.is_empty() and not parts.any(func(f: Foe) -> bool: return skip.has(f.id)):
		var f := _part_near(p, sqrt(bd))
		if f:
			best = f
	return best


## The best thing to shoot from here: close, and not behind a wall.
func target_for(from: Vector3, reach: float, facing := Vector3.ZERO, spread := -1.0) -> Foe:
	var best: Foe = null
	var bs := 1e9
	for f in list:
		if not f.alive or f.doomed > 0.0 or (f.state == S.RISE and f.t < 0.5):
			continue
		var to := f.centre() - from
		var d := to.length()
		if d > reach:
			continue
		var s := d * (0.75 if f.elite else 1.0)
		if facing != Vector3.ZERO:
			var k := to.dot(facing) / maxf(d, 0.01)
			if k < spread:
				continue
			s *= 1.6 - k * 0.6
		if s < bs:
			bs = s
			best = f
	for f in parts:
		if not f.alive:
			continue
		var to := f.show - from
		var d := maxf(to.length() - f.size, 0.1)
		if d > reach:
			continue
		# Goes for the soft spots.
		var s := d * (0.8 if f.def.stuff == "shell" else 0.45)
		if facing != Vector3.ZERO:
			var k := to.normalized().dot(facing)
			if k < spread:
				continue
			s *= 1.6 - k * 0.6
		if s < bs:
			bs = s
			best = f
	if best and not clear_line(from, best.centre()):
		return null
	return best


func clear_line(a: Vector3, b: Vector3) -> bool:
	_ray.from = a
	_ray.to = b
	return get_world_3d().direct_space_state.intersect_ray(_ray).is_empty()


## Every enemy along a line, nearest first: [distance, foe].
func along(from: Vector3, dir: Vector3, reach: float, pad := 0.0) -> Array[Array]:
	var out: Array[Array] = []
	for f in list:
		if not f.alive or f.doomed > 0.0:
			continue
		var h := f.top()
		var c := f.show
		c.y += h * 0.5
		var t := (c - from).dot(dir)
		if t < -1.0 or t > reach + 1.0:
			continue
		var q := from + dir * t - c
		var r := f.radius() + pad
		if q.x * q.x + q.z * q.z < r * r and absf(q.y) < h * 0.5 + pad:
			out.append([maxf(t - r * 0.7, 0.0), f])
	if not parts.is_empty():
		var got := _part_along(from, dir, reach, pad)
		if not got.is_empty():
			out.append(got)
	if out.size() > 1:
		out.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return out


## The first piece of the boss on a line.
func _part_along(from: Vector3, dir: Vector3, reach: float, pad: float) -> Array:
	var best: Foe = null
	var bd := reach + 0.5
	var to := from + dir * (reach + 1.0)
	for f in parts:
		if not f.alive:
			continue
		var q := Geometry3D.get_closest_points_between_segments(from, to, f.cap_a, f.cap_b)
		var r := f.size + pad
		var off := q[0].distance_squared_to(q[1])
		if off < r * r:
			var t := maxf(from.distance_to(q[0]) - sqrt(r * r - off), 0.0)
			if t < bd:
				bd = t
				best = f
	return [bd, best] if best else []


# --- Getting hurt -------------------------------------------------------------------------------------------------------

const HIT_BYTES := 12                ## One hit on the wire: id, damage, flags, direction, push, who.


## Something of mine hit an enemy. It shows at once here; the host does the sums. True when this should have killed it.
func hit(f: Foe, dmg: float, flags: int, dir: Vector3, knock: float, slot: int) -> bool:
	if not f.alive or f.doomed > 0.0:
		return false
	# A riot shield stops whatever comes from the front, except things that go off.
	if f.def.brain == "shield" and flags & (Foe.BLAST | Foe.DOT | Foe.RAM | Foe.PIERCE_SHIELD) == 0 and f.stun <= 0.0:
		var face := Vector3(-sin(f.show_yaw), 0, -cos(f.show_yaw))
		if face.dot(-dir) > 0.45:
			dmg *= 0.18
			knock = 0.0
			view.clang(f, dir)
	if f.boss:
		dmg *= f.boss.worth(f)
	if f.stuck > 0.0 and flags & Foe.DOT == 0:
		dmg *= 1.0 + 0.3 * clampf(f.stuck, 0.0, 1.0)
	# A scratch glints, a proper hit lights up.
	f.flash = maxf(f.flash, clampf(0.3 + 1.7 * dmg / maxf(f.max_hp, 1.0), 0.3, 1.0) if flags & Foe.DOT == 0 else 0.2)
	f.last_hit = Net.now()
	struck.emit(f, dmg, flags, slot)
	if multiplayer.is_server():
		_take(f, dmg, flags, dir, knock, slot)
		return not f.alive
	_hits.put_u16(f.id)
	_hits.put_half(dmg)
	_hits.put_u16(flags)
	_hits.put_8(roundi(dir.x * 127.0))
	_hits.put_8(roundi(dir.y * 127.0))
	_hits.put_8(roundi(dir.z * 127.0))
	_hits.put_half(knock)
	_hits.put_u8(slot)
	if f.boss:
		return false
	f.hp -= dmg
	if f.hp <= 0.0:
		f.doomed = 0.9
		view.death(f, flags, dir, knock)
		return true
	return false


@rpc("any_peer", "call_remote", "reliable", 2)
func _hits_in(d: PackedByteArray) -> void:
	if not multiplayer.is_server():
		return
	var from := multiplayer.get_remote_sender_id()
	var i := StreamPeerBuffer.new()
	i.data_array = d
	while i.get_available_bytes() >= HIT_BYTES:
		var id := i.get_u16()
		var dmg := i.get_half()
		var flags := i.get_u16()
		var dir := Vector3(i.get_8() / 127.0, i.get_8() / 127.0, i.get_8() / 127.0)
		var knock := i.get_half()
		var slot := i.get_u8()
		var f: Foe = foes.get(id)
		if f == null or not is_finite(dmg) or not is_finite(knock) or not Net.players.has(slot) or Net.players[slot].peer != from:
			continue
		f.flash = maxf(f.flash, 0.7)
		_take(f, clampf(dmg, 0.0, 20000.0), flags, dir, clampf(knock, 0.0, 200.0), slot)


## Host: the sums.
func _take(f: Foe, dmg: float, flags: int, dir: Vector3, knock: float, slot: int) -> void:
	if not f.alive:
		return
	if f.boss:
		if slot >= 0:
			f.boss.take(f, dmg, flags, dir, slot)
		return
	f.hp -= dmg
	f.hit_by = slot
	if flags & Foe.IGNITE:
		f.burn = maxf(f.burn, 3.5)
		f.burn_dps = maxf(f.burn_dps * 0.6, 0.0) + maxf(dmg * 0.35, 6.0)
		f.burn_by = slot
	if flags & Foe.BLEED:
		f.bleed = 3.0
		f.bleed_dps = maxf(f.bleed_dps, 0.0) + dmg * 0.2
		f.bleed_by = slot
	if flags & Foe.SLOW:
		f.slow = 2.2
	if flags & Foe.STUCK:
		f.stuck = 3.5
	if flags & Foe.STUN:
		f.stun = maxf(f.stun, 1.1 if f.def.mass < 1.0 else 0.5)
	if flags & Foe.FREEZE:
		f.frost = maxf(f.frost, 3.2 if f.def.mass < 1.0 else 1.4)
	if f.hp <= 0.0 or (flags & Foe.EXECUTE and f.hp < f.max_hp * 0.3):
		_kill(f, slot, flags, dir, knock)
		return
	var push := knock * 0.08 / maxf(f.def.mass, 0.05)
	if push > 0.4 and not f.def.flies and f.state != S.HELD:
		if push > 5.5 or flags & Foe.LIFT:
			throw(f, Vector3(dir.x, 0, dir.z).normalized() * minf(push, 26.0) + Vector3.UP * clampf(push * 0.45, 3.0, 12.0))
		else:
			f.vel += Vector3(dir.x, 0, dir.z) * push
	elif f.def.flies:
		f.vel += dir * minf(push, 14.0)


func throw(f: Foe, v: Vector3) -> void:
	if f.def.mass > 1.2:
		f.vel += v * 0.15
		return
	f.vel = v
	f.bowled.clear()
	if f.state != S.THROWN:
		f.state = S.THROWN
		f.t = 0.0


func _kill(f: Foe, slot: int, flags: int, dir: Vector3, power: float) -> void:
	_ev.put_u8(Ev.DEATH)
	_ev.put_u16(f.id)
	_ev.put_8(slot)
	_ev.put_u16(flags)
	_ev.put_8(roundi(clampf(dir.x, -1, 1) * 127.0))
	_ev.put_8(roundi(clampf(dir.y, -1, 1) * 127.0))
	_ev.put_8(roundi(clampf(dir.z, -1, 1) * 127.0))
	_ev.put_u8(clampi(roundi(power * 3.0), 0, 255))
	_put_pos(f.pos)
	f.hp = 0.0
	f.alive = false
	if f.def.brain == "boom":
		_boom_event(f.pos + Vector3.UP * 0.8, f.def.reach, f.def.dmg * dmg_scale, 0)


## Host: everything goes, without rewards. End of a wave, end of a run.
func wipe() -> void:
	for f: Foe in list.duplicate():
		if f.alive:
			_kill(f, -1, Foe.DOT, Vector3.UP, 2.0)


# --- Messages -------------------------------------------------------------------------------------------------------------

func _put_pos(p: Vector3) -> void:
	_ev.put_16(roundi(clampf(p.x, -320, 320) * 100.0))
	_ev.put_16(roundi(clampf(p.y, -320, 320) * 100.0))
	_ev.put_16(roundi(clampf(p.z, -320, 320) * 100.0))


static func _get_pos(i: StreamPeerBuffer) -> Vector3:
	return Vector3(i.get_16() * 0.01, i.get_16() * 0.01, i.get_16() * 0.01)


func _boom_event(at: Vector3, radius: float, dmg: float, kind: int) -> void:
	_ev.put_u8(Ev.BOOM)
	_put_pos(at)
	_ev.put_half(radius)
	_ev.put_half(dmg)
	_ev.put_u8(kind)


@rpc("authority", "call_remote", "reliable", 2)
func _events(d: PackedByteArray) -> void:
	_play(d)


## Things that happened, on every machine including the host's.
func _play(d: PackedByteArray) -> void:
	var i := StreamPeerBuffer.new()
	i.data_array = d
	while i.get_available_bytes() > 0:
		match i.get_u8():
			Ev.WINDUP:
				var id := i.get_u16()
				var slot := i.get_8()
				var at := i.get_float()
				var f: Foe = foes.get(id)
				if f == null:
					continue
				view.windup(f, at - Net.now())
				var c := Game.cars.get_car(slot)
				if c and c.mine:
					_strikes.append([at, id, slot])
			Ev.SHOT:
				var id := i.get_u16()
				var kind := i.get_u8()
				var from := _get_pos(i)
				var dir := Vector3(i.get_16() / 32767.0, i.get_16() / 32767.0, i.get_16() / 32767.0)
				var speed := i.get_half()
				var dmg := i.get_half()
				var t := i.get_float()
				var f: Foe = foes.get(id)
				Game.shots.foe_shot(kind, from, dir, speed, dmg, Net.now() - t, f.def.id if f else "")
				if f:
					view.fired(f, from, dir, kind)
			Ev.LOB:
				var id := i.get_u16()
				var kind := i.get_u8()
				var from := _get_pos(i)
				var to := _get_pos(i)
				var secs := i.get_half()
				var dmg := i.get_half()
				var radius := i.get_half()
				var t := i.get_float()
				var f: Foe = foes.get(id)
				Game.shots.foe_lob(kind, from, to, secs, dmg, radius, Net.now() - t, 1.0, f.def.id if f else "")
				if f:
					view.threw(f)
			Ev.BOOM:
				var at := _get_pos(i)
				var radius := i.get_half()
				var dmg := i.get_half()
				Game.shots.foe_blast(at, radius, dmg, i.get_u8())
			Ev.DEATH:
				var id := i.get_u16()
				var slot := i.get_8()
				var flags := i.get_u16()
				var dir := Vector3(i.get_8() / 127.0, i.get_8() / 127.0, i.get_8() / 127.0)
				var power := i.get_u8() / 3.0
				var at := _get_pos(i)
				var f: Foe = foes.get(id)
				if f == null:
					continue
				f.pos = at
				if f.doomed <= 0.0:
					if not multiplayer.is_server():
						f.show = f.show.lerp(at, 0.5)
					view.death(f, flags, dir, power)
				_drop(f)
				died.emit(f, slot, flags)
			_:
				return


# The boss comes and goes, this does not, so its messages always have an address.

func tell_boss(what: String, args: Array) -> void:
	_boss.rpc(what, args)


func tell_boss_to(peer: int, what: String, args: Array) -> void:
	_boss.rpc_id(peer, what, args)


@rpc("authority", "call_local", "reliable", 2)
func _boss(what: String, args: Array) -> void:
	if Game.boss:
		Game.boss.hear(what, args)


@rpc("authority", "call_remote", "unreliable", 3)
func _boss_state(d: PackedByteArray) -> void:
	if Game.boss:
		Game.boss.read_state(d)


func _send() -> void:
	if _ev.get_size() > 0:
		var d := _ev.data_array
		_ev = StreamPeerBuffer.new()
		if Net.online:
			_events.rpc(d)
		_play(d)
	if not Net.online or _tick % SNAP_EVERY != 0:
		return
	var o := StreamPeerBuffer.new()
	o.put_float(Net.now())
	o.put_u16(list.size())
	for f in list:
		o.put_u16(f.id)
		o.put_u8(f.def.index | (128 if f.elite and not f.def.elite else 0))
		o.put_16(roundi(clampf(f.pos.x, -230, 230) * 140.0))
		o.put_16(roundi(clampf(f.pos.y, -160, 160) * 200.0))
		o.put_16(roundi(clampf(f.pos.z, -230, 230) * 140.0))
		o.put_u8(roundi(fposmod(f.yaw, TAU) / TAU * 255.0))
		o.put_u8(f.state | (16 if f.burn > 0.0 else 0) | (32 if f.slow > 0.0 or f.stuck > 0.0 else 0) | (64 if f.frost > 0.0 else 0) | (128 if f.stun > 0.0 else 0))
		o.put_u8(clampi(ceili(f.hp / f.max_hp * 255.0), 0, 255))
		if o.get_size() > 1080:
			_picture.rpc(o.data_array)
			o = StreamPeerBuffer.new()
			o.put_float(Net.now())
			o.put_u16(list.size())
	_picture.rpc(o.data_array)


@rpc("authority", "call_remote", "unreliable", 3)
func _picture(d: PackedByteArray) -> void:
	if data == null:
		return
	var i := StreamPeerBuffer.new()
	i.data_array = d
	var t := i.get_float()
	i.get_u16()
	while i.get_available_bytes() >= 12:
		var id := i.get_u16()
		var type := i.get_u8()
		var p := Vector3(i.get_16() / 140.0, i.get_16() / 200.0, i.get_16() / 140.0)
		var yaw := i.get_u8() / 255.0 * TAU
		var bits := i.get_u8()
		var hp := i.get_u8() / 255.0
		var f: Foe = foes.get(id)
		if f == null:
			if (type & 127) >= Content.enemy_list.size():
				continue
			f = _make(id, Content.enemy_list[type & 127], type & 128 != 0)
			f.max_hp = f.def.hp * hp_scale * (3.2 if type & 128 else 1.0)
			f.pos = p
			f.show = p
			f.show_yaw = yaw
			f.state = bits & 15
		if f.snaps.size() > 0 and f.snaps[f.snaps.size() - 1][0] >= t:
			continue
		f.seen = Net.now()
		var was := f.state
		f.state = (bits & 15) as Foe.S
		if f.state != was:
			f.t = 0.0
		f.burn = 0.5 if bits & 16 else 0.0
		f.slow = 0.5 if bits & 32 else 0.0
		f.frost = 0.5 if bits & 64 else 0.0
		f.stun = 0.5 if bits & 128 else 0.0
		f.hp = minf(f.hp, hp * f.max_hp) if Net.now() - f.last_hit < 0.3 else hp * f.max_hp
		f.snaps.append(PackedFloat32Array([t, p.x, p.y, p.z, yaw]))
		if f.snaps.size() > 8:
			f.snaps.pop_front()


# --- Every tick -------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if data == null:
		return
	# Sixty times a second is plenty for people on foot; only the cars run at the full 120.
	_tick += 1
	if _tick % 2 != 0:
		return
	dt *= 2.0
	if _tick % 4 == 0:
		_rebuild_grid()
	_land_strikes()
	_ram()
	if multiplayer.is_server():
		_host_tick(dt)
	elif _hits.get_size() > 0 and _tick % 4 == 0:
		_hits_in.rpc_id(1, _hits.data_array)
		_hits = StreamPeerBuffer.new()


func _host_tick(dt: float) -> void:
	_flow_t -= dt
	flow.poll()
	if _flow_t <= 0.0 and not flow.busy():
		_flow_t = 0.22
		var pts := PackedVector2Array()
		for c in Game.cars.alive_cars():
			pts.append(Vector2(c.global_position.x, c.global_position.z))
		flow.request(pts)
	if _tick % 60 == 0:
		_crowd.clear()
		for f in list:
			_crowd[f.target] = _crowd.get(f.target, 0) + 1
			f.far = Game.cars.nearest_alive(f.pos, 85.0) == null
	var now := Net.now()
	# Everybody thinks twenty times a second, those far from any car ten times. The picture runs ahead in between.
	_turn = (_turn + 1) % 6
	for i in range(_turn % 3, list.size(), 3):
		var f := list[i]
		if f.far and (i / 3 + _turn / 3) % 2 == 0:
			continue
		_think(f, minf(now - f.thought, 0.2) if f.thought > 0.0 else dt * 3.0, now)
		f.thought = now
	_send()


func _think(f: Foe, dt: float, now: float) -> void:
	if not f.alive:
		return
	f.t += dt
	_conditions(f, dt)
	if not f.alive:
		return
	if f.pull != Vector3.ZERO:
		f.vel += f.pull * dt
		f.pull = Vector3.ZERO
	if f.frost > 0.0 or f.stun > 0.0:
		if f.state != S.THROWN and f.state != S.RISE:
			f.vel = f.vel.move_toward(Vector3.ZERO, 30.0 * dt)
			_step(f, dt)
			return
	match f.state:
		S.RISE:
			if f.def.flies:
				f.alt = lerpf(f.alt, 8.0, 1.0 - exp(-2.2 * dt))
				f.pos.y = data.height(f.pos.x, f.pos.z) + f.alt
				if f.alt < 12.0:
					_go(f, S.MOVE)
			elif f.t > RISE_SECS or f.def.brain == "drive":
				_go(f, S.MOVE)
		S.THROWN:
			_ballistic(f, dt)
		S.DOWN:
			f.vel = f.vel.move_toward(Vector3.ZERO, 22.0 * dt)
			_step(f, dt)
			if f.t > 0.75:
				_go(f, S.MOVE)
		S.WINDUP:
			f.vel = f.vel.move_toward(Vector3.ZERO, 26.0 * dt)
			_face_target(f, dt)
			_step(f, dt)
			if now >= f.ready_at:
				_strike(f, now)
		S.STRIKE:
			f.vel = f.vel.move_toward(Vector3.ZERO, 26.0 * dt)
			_step(f, dt)
			if f.t > 0.35:
				_go(f, S.MOVE)
		S.LEAP:
			_ballistic(f, dt)
		_:
			_brain(f, dt, now)


func _go(f: Foe, s: Foe.S) -> void:
	f.state = s
	f.t = 0.0


func _conditions(f: Foe, dt: float) -> void:
	if f.burn > 0.0:
		f.burn -= dt
		f.hp -= f.burn_dps * dt
		if f.hp <= 0.0:
			_kill(f, f.burn_by, Foe.DOT | Foe.IGNITE, Vector3.UP, 1.0)
			return
		if f.burn <= 0.0:
			f.burn_dps = 0.0
	if f.bleed > 0.0:
		f.bleed -= dt
		f.hp -= f.bleed_dps * dt
		if f.hp <= 0.0:
			_kill(f, f.bleed_by, Foe.DOT | Foe.BLEED, Vector3.UP, 1.0)
			return
		if f.bleed <= 0.0:
			f.bleed_dps = 0.0
	f.slow = maxf(0.0, f.slow - dt)
	f.stuck = maxf(0.0, f.stuck - dt)
	f.frost = maxf(0.0, f.frost - dt)
	f.stun = maxf(0.0, f.stun - dt)


# --- Moving about ----------------------------------------------------------------------------------------------------------

func _target(f: Foe, now: float) -> Car:
	if now > f.look_at or f.target < 0:
		f.look_at = now + randf_range(0.7, 1.3)
		var best: Car = null
		var bs := 1e9
		for c in Game.cars.alive_cars():
			var s := c.global_position.distance_to(f.pos) + float(_crowd.get(c.slot, 0)) * 0.35 - (8.0 if c.slot == f.target else 0.0)
			if s < bs:
				bs = s
				best = c
		f.target = best.slot if best else -1
	var got := Game.cars.get_car(f.target)
	if got and not got.alive:
		f.target = -1
		return null
	return got


## Distance from a point to the bodywork.
static func car_gap(c: Car, p: Vector3) -> float:
	var l := c.global_transform.affine_inverse() * p
	var h := c.def.size * 0.5
	var q := Vector3(maxf(absf(l.x) - h.x, 0.0), maxf(absf(l.y - h.y) - h.y, 0.0), maxf(absf(l.z) - h.z, 0.0))
	return q.length()


func _blocked_between(a: Vector3, b: Vector3) -> bool:
	var d := Vector2(b.x - a.x, b.z - a.z)
	var n := int(d.length() / 2.5)
	for i in range(1, n):
		var k := float(i) / n
		if data.is_blocked(a.x + d.x * k, a.z + d.y * k):
			return true
	return false


func _brain(f: Foe, dt: float, now: float) -> void:
	var c := _target(f, now)
	if c == null:
		_mill_about(f, dt)
		return
	var to := c.global_position - f.pos
	var flat := Vector2(to.x, to.z)
	var d := flat.length()
	var lifted := c.global_position.y - data.height(c.global_position.x, c.global_position.z)
	var ready := now >= f.ready_at and not calm
	var gap := car_gap(c, f.pos + Vector3(0, minf(f.top() * 0.5, 1.0), 0))
	match f.def.brain:
		"walk", "run", "bite", "boom", "brute":
			if ready and gap < f.def.reach:
				_wind(f, c, now)
				return
			if ready and f.def.brain != "boom" and d < 32.0 and absf(to.y) > 4.0 and lifted > 3.5 and c.speed_total() < 9.0 and randf() < 0.4 * dt:
				_throw_rock(f, c, now)
				return
			var weave := 0.0
			if f.def.brain == "run" and d > 8.0:
				weave = sin(now * 2.6 + f.id) * 0.55
			_travel(f, dt, c, flat, d, to.y, f.def.speed * (1.0 + 0.12 * sin(f.id * 1.7)), weave)
		"shoot", "shield":
			var sees := d < f.def.reach and absf(to.y) < 24.0
			if ready and sees and clear_line(f.pos + Vector3(0, f.top() * 0.8, 0), c.middle()):
				_wind(f, c, now)
				return
			if f.def.brain == "shield" and d > 7.0:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
			elif d < f.def.reach * 0.32:
				_wish(f, dt, -flat / maxf(d, 0.1) * f.def.speed)
				_face_target(f, dt)
			elif d < f.def.reach * 0.7:
				# Circle and look for a gap between shots.
				var side := Vector2(-flat.y, flat.x) / maxf(d, 0.1) * f.side
				if fmod(now + f.id, 7.0) < 0.05:
					f.side = -f.side
				_wish(f, dt, side * f.def.speed * 0.6)
				_face_target(f, dt)
			else:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
		"lob", "spit":
			if ready and d < f.def.reach and d > 8.0:
				_wind(f, c, now)
				return
			if d < 14.0:
				_wish(f, dt, -flat / maxf(d, 0.1) * f.def.speed * 1.2)
			elif d < f.def.reach * 0.75:
				_wish(f, dt, Vector2(-flat.y, flat.x) / d * f.side * f.def.speed * 0.4)
				_face_target(f, dt)
			else:
				_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
		"leap":
			if ready and gap < f.def.reach and d > 2.5:
				_wind(f, c, now)
				return
			_travel(f, dt, c, flat, d, to.y, f.def.speed, sin(now * 3.1 + f.id) * 0.4)
		"drone":
			_fly_about(f, dt, c, to, d, now, ready)
			return
		"drive":
			_drive_about(f, dt, c, flat, d, now, ready)
			return
		_:
			_travel(f, dt, c, flat, d, to.y, f.def.speed, 0.0)
	_step(f, dt)


func _mill_about(f: Foe, dt: float) -> void:
	f.wander += randf_range(-1.0, 1.0) * dt
	var v := Vector2.from_angle(f.wander) * f.def.speed * 0.25
	if f.def.flies:
		f.vel = f.vel.lerp(Vector3(v.x, 0, v.y), 1.0 - exp(-2.0 * dt))
		f.pos += f.vel * dt
		return
	_wish(f, dt, v)
	_step(f, dt)


func _travel(f: Foe, dt: float, c: Car, flat: Vector2, d: float, dy: float, spd: float, weave: float) -> void:
	var dir := Vector2.ZERO
	if d < DIRECT and absf(dy) < 4.0 and not _blocked_between(f.pos, c.global_position):
		dir = flat / maxf(d, 0.01)
	else:
		dir = flow.dir(f.pos.x, f.pos.z)
		if dir == Vector2.ZERO:
			dir = flat / maxf(d, 0.01)
	if weave != 0.0:
		dir = dir.rotated(weave)
	if d < 1.2:
		dir = Vector2.ZERO
	_wish(f, dt, dir * spd)
	# Going nowhere for a while: come up somewhere else instead.
	f.stuck_t += dt
	if f.stuck_t > 1.6:
		if f.pos.distance_squared_to(f.last_try) < 1.0 and d > 9.0 and f.stuck <= 0.0 and f.slow <= 0.0:
			f.strikes += 1
			f.side = -f.side
			f.vel += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * spd
			if f.strikes >= 3:
				f.strikes = 0
				_come_up_elsewhere(f, c)
		else:
			f.strikes = 0
		f.last_try = f.pos
		f.stuck_t = 0.0


func _come_up_elsewhere(f: Foe, c: Car) -> void:
	var p := spot_near(c.global_position, 38.0, 70.0)
	if p != Vector3.INF:
		f.pos = p
		f.show = p
		f.vel = Vector3.ZERO
		f.snaps.clear()
		_go(f, S.RISE)


## A place on foot-friendly ground at some distance from a point, from which that point can be walked to.
func spot_near(p: Vector3, r0: float, r1: float) -> Vector3:
	for i in 24:
		var a := randf() * TAU
		var r := randf_range(r0, r1)
		var x := p.x + cos(a) * r
		var z := p.z + sin(a) * r
		if data.inside(x, z, 20.0) and flow.can_stand(x, z) and flow.reachable(x, z) and not data.is_blocked(x, z) and not data.is_hole(x, z):
			return data.on_ground(x, z)
	return Vector3.INF


func _wish(f: Foe, dt: float, v: Vector2) -> void:
	var k := 1.0
	if f.slow > 0.0:
		k = 0.5
	if f.stuck > 0.0:
		k = 0.22
	v *= k
	var cur := Vector2(f.vel.x, f.vel.z)
	cur = cur.move_toward(v, (10.0 + f.def.speed * 3.0) * dt)
	f.vel.x = cur.x
	f.vel.z = cur.y
	if v.length_squared() > 0.3:
		f.yaw = rotate_toward(f.yaw, atan2(-v.x, -v.y), 9.0 * dt)


func _face_target(f: Foe, dt: float) -> void:
	var c := Game.cars.get_car(f.target)
	if c:
		f.yaw = rotate_toward(f.yaw, atan2(-(c.global_position.x - f.pos.x), -(c.global_position.z - f.pos.z)), 8.0 * dt)


## One step on the ground: keeps apart from others, out of cars and out of walls.
func _step(f: Foe, dt: float) -> void:
	var push := Vector2.ZERO
	var r := f.radius()
	var cx := clampi(int((f.pos.x + 224.0) * 0.25), 1, CELLS - 2)
	var cz := clampi(int((f.pos.z + 224.0) * 0.25), 1, CELLS - 2)
	for z in range(cz - 1, cz + 2):
		for x in range(cx - 1, cx + 2):
			var i := _head[z * CELLS + x]
			while i >= 0:
				if i < list.size():
					var o := list[i]
					if o != f and o.state != S.THROWN:
						var dx := f.pos.x - o.pos.x
						var dz := f.pos.z - o.pos.z
						var want := (r + o.radius()) * 1.15
						var dd := dx * dx + dz * dz
						if dd < want * want:
							var dl := sqrt(dd)
							if dl < 0.02:
								dx = f.side * 0.1
								dl = 0.1
							var w := (want - dl) / dl * clampf(o.def.mass / f.def.mass, 0.25, 1.0)
							push.x += dx * w
							push.y += dz * w
				i = _link[i]
	if push != Vector2.ZERO:
		push = push.limit_length(5.0 * dt) if push.length() * 0.4 > 5.0 * dt else push * 0.4
	for c: Car in Game.cars.all.values():
		var dx := f.pos.x - c.global_position.x
		var dz := f.pos.z - c.global_position.z
		if dx * dx + dz * dz > 25.0 or absf(c.global_position.y - f.pos.y) > 3.0 or c.speed_total() > 12.0:
			continue
		var l := c.global_transform.affine_inverse() * f.pos
		var h := c.def.size * 0.5
		var ox := h.x + r - absf(l.x)
		var oz := h.z + r - absf(l.z)
		if ox > 0.0 and oz > 0.0:
			var out := Vector3(signf(l.x) * ox, 0, 0) if ox < oz else Vector3(0, 0, signf(l.z) * oz)
			out = c.global_basis * out
			push += Vector2(out.x, out.z) * 0.5
	var nx := f.pos.x + f.vel.x * dt + push.x
	var nz := f.pos.z + f.vel.z * dt + push.y
	if not _open(f, nx, nz):
		if _open(f, nx, f.pos.z):
			nz = f.pos.z
			f.vel.z *= 0.3
		elif _open(f, f.pos.x, nz):
			nx = f.pos.x
			f.vel.x *= 0.3
		elif not _open(f, f.pos.x, f.pos.z):
			pass                                # Already inside something: let it walk out.
		else:
			nx = f.pos.x
			nz = f.pos.z
	f.pos.x = clampf(nx, -205.0, 205.0)
	f.pos.z = clampf(nz, -205.0, 205.0)
	var g := data.height(f.pos.x, f.pos.z)
	if g < f.pos.y - 1.6 and f.state == S.MOVE:
		f.vel.y = 0.0
		f.state = S.THROWN                      # Walked off a ledge.
		f.t = 1.0
		return
	f.pos.y = g


func _open(f: Foe, x: float, z: float) -> bool:
	if data.is_blocked(x, z) or data.is_hole(x, z):
		return false
	var rise := data.height(x, z) - f.pos.y
	return rise < 1.1 or rise < 1.6 * Vector2(x - f.pos.x, z - f.pos.z).length()


## Megaphone: whoever flies takes the others along. On the host.
func _bowl(f: Foe) -> void:
	var b: Build = Game.cars.builds.get(f.hit_by)
	var sp := f.vel.length()
	if b == null or b.fx("bowling") <= 0.0 or sp < 6.0:
		return
	for o in near(f.pos + Vector3.UP * 0.7, f.radius() + 0.8):
		if o == f or o.boss or not o.alive or f.bowled.has(o.id):
			continue
		f.bowled[o.id] = true
		o.bowled[f.id] = true
		var dir := (o.pos - f.pos).normalized() * 0.5 + f.vel / sp
		_take(o, sp * 2.6 * b.fx("bowling") * clampf(f.def.mass / 0.08, 1.0, 4.0), Foe.RAM, dir.normalized(), sp * 5.0, f.hit_by)
		f.vel *= 0.86


func _ballistic(f: Foe, dt: float) -> void:
	if f.hit_by >= 0 and f.state == S.THROWN:
		_bowl(f)
	f.vel.y -= 22.0 * dt
	var nx := f.pos.x + f.vel.x * dt
	var nz := f.pos.z + f.vel.z * dt
	if data.is_blocked(nx, nz) and f.pos.y < data.height(nx, nz) + 4.0:
		f.vel.x *= -0.3
		f.vel.z *= -0.3
		nx = f.pos.x
		nz = f.pos.z
	f.pos.x = clampf(nx, -208.0, 208.0)
	f.pos.z = clampf(nz, -208.0, 208.0)
	f.pos.y += f.vel.y * dt
	var g := data.height(f.pos.x, f.pos.z)
	if f.pos.y <= g:
		f.pos.y = g
		var leap := f.state == S.LEAP
		var fall := -f.vel.y
		f.vel.y = 0.0
		if leap:
			_go(f, S.MOVE)
			f.vel *= 0.4
			return
		if fall > 13.0:
			f.hp -= (fall - 13.0) * 4.0
			if f.hp <= 0.0:
				_kill(f, f.hit_by, Foe.RAM, Vector3.UP, 6.0)
				return
		if f.t >= 1.0 and fall < 9.0:
			_go(f, S.MOVE)
		else:
			f.vel *= 0.55
			_go(f, S.DOWN)


# --- Attacking -------------------------------------------------------------------------------------------------------------

func _wind(f: Foe, c: Car, now: float) -> void:
	_go(f, S.WINDUP)
	f.ready_at = now + f.def.windup
	_ev.put_u8(Ev.WINDUP)
	_ev.put_u16(f.id)
	# Only blows that land by touching are judged by the car's owner. The rest arrive as things that fly.
	_ev.put_8(c.slot if f.def.brain in ["walk", "run", "bite", "brute"] else -1)
	_ev.put_float(f.ready_at)


func _strike(f: Foe, now: float) -> void:
	_go(f, S.STRIKE)
	f.ready_at = now + f.def.cooldown * randf_range(0.8, 1.25)
	var c := Game.cars.get_car(f.target)
	if c == null:
		return
	var hand := f.pos + Vector3(-sin(f.yaw), 0, -cos(f.yaw)) * (0.6 * f.size) + Vector3(0, f.top() * 0.72, 0)
	var aim := c.middle()
	match f.def.brain:
		"shoot":
			var d := hand.distance_to(aim)
			aim += c.linear_velocity * minf(d / f.def.shot_speed, 0.9) * randf_range(0.2, 0.75)
			var kind := KIND_BULLET
			if f.def.stuff == "slime":
				kind = KIND_PLASMA
			_shoot(f, kind, hand, aim, 0.03, now)
			if f.strikes % 3 != 2:
				f.ready_at = now + 0.42
				f.strikes += 1
			else:
				f.strikes = 0
		"shield":
			for i in 5:
				_shoot(f, KIND_PELLETS, hand, aim, 0.085, now)
		"lob":
			var d := hand.distance_to(aim)
			var secs := clampf(0.7 + d * 0.032, 0.9, 1.8)
			_lob(f, KIND_ROCKET if f.def.stuff == "plastic" else KIND_DYNAMITE, hand, _lead(c, secs, 0.6), secs, f.def.dmg, 6.0, now)
		"spit":
			for i in 3:
				var secs := randf_range(1.0, 1.6)
				_lob(f, KIND_ACID, hand, _lead(c, secs, 0.5) + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4)), secs, f.def.dmg, 3.4, now)
		"leap":
			var secs := clampf(Vector2(aim.x - f.pos.x, aim.z - f.pos.z).length() / 17.0, 0.3, 1.0)
			var to := aim + c.linear_velocity * secs * 0.7 - f.pos
			f.vel = Vector3(to.x / secs, clampf(to.y / secs + 11.0 * secs, 3.0, 17.0), to.z / secs)
			_go(f, S.LEAP)
		"boom":
			_kill(f, -1, Foe.BLAST, Vector3.UP, 20.0)


func _lead(c: Car, secs: float, how_much: float) -> Vector3:
	var p := c.global_position + c.linear_velocity * secs * how_much
	p.x = clampf(p.x, -210, 210)
	p.z = clampf(p.z, -210, 210)
	p.y = maxf(data.height(p.x, p.z), c.global_position.y - 2.0) if absf(c.global_position.y - data.height(p.x, p.z)) < 12.0 else c.global_position.y
	return p


func _shoot(f: Foe, kind: int, from: Vector3, aim: Vector3, spread: float, now: float) -> void:
	var dir := (aim - from).normalized()
	dir = (dir + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * spread).normalized()
	_ev.put_u8(Ev.SHOT)
	_ev.put_u16(f.id)
	_ev.put_u8(kind)
	_put_pos(from)
	_ev.put_16(roundi(dir.x * 32767.0))
	_ev.put_16(roundi(dir.y * 32767.0))
	_ev.put_16(roundi(dir.z * 32767.0))
	_ev.put_half(f.def.shot_speed)
	_ev.put_half((f.def.shot_dmg if f.def.shot_dmg > 0.0 else f.def.dmg) * dmg_scale * (0.45 if kind == KIND_PELLETS else 1.0))
	_ev.put_float(now)


func _lob(f: Foe, kind: int, from: Vector3, to: Vector3, secs: float, dmg: float, radius: float, now: float) -> void:
	_ev.put_u8(Ev.LOB)
	_ev.put_u16(f.id)
	_ev.put_u8(kind)
	_put_pos(from)
	_put_pos(to)
	_ev.put_half(secs)
	_ev.put_half(dmg * dmg_scale)
	_ev.put_half(radius)
	_ev.put_float(now)


## For cars that think a roof is a safe place.
func _throw_rock(f: Foe, c: Car, now: float) -> void:
	_go(f, S.STRIKE)
	f.ready_at = now + 3.0
	var hand := f.pos + Vector3(0, f.top() * 0.9, 0)
	var secs := clampf(hand.distance_to(c.global_position) * 0.045, 0.7, 1.5)
	_lob(f, KIND_ROCK, hand, c.global_position + c.linear_velocity * secs * 0.7, secs, 7.0, 1.6, now)


## A blow lands when its time comes, if the car on my screen is still in reach of the enemy on my screen.
func _land_strikes() -> void:
	if _strikes.is_empty():
		return
	var now := Net.now() - (0.0 if multiplayer.is_server() else LATE)
	for i in range(_strikes.size() - 1, -1, -1):
		var s: Array = _strikes[i]
		if now < float(s[0]):
			continue
		_strikes.remove_at(i)
		var f: Foe = foes.get(s[1])
		var c := Game.cars.get_car(s[2])
		if f == null or c == null or not f.alive or f.doomed > 0.0 or not c.alive or f.stun > 0.0 or f.frost > 0.0 or f.state == S.THROWN:
			continue
		if f.def.brain == "drive":
			# They hunt in packs and arrive together. One bump at a time is plenty.
			if now < _bumped.get(c.slot, -9.0):
				continue
			_bumped[c.slot] = now + 0.9
		if car_gap(c, f.show + Vector3(0, minf(f.top() * 0.5, 1.0), 0)) < f.def.reach + 0.7:
			var dir := (c.global_position - f.show)
			dir.y = 0.0
			Game.cars.hurt(c.slot, f.def.dmg * dmg_scale * (1.6 if f.elite and not f.def.elite else 1.0), f.centre(), f.def.id,
				dir.normalized() * (14.0 if f.def.brain == "brute" else 1.6))
			view.landed_blow(f, c)


# --- Being run over ----------------------------------------------------------------------------------------------------------

func _ram() -> void:
	var now := Net.now()
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var v := c.linear_velocity
		var sp := v.length()
		if sp < 6.0 and c.flipping <= 0.0:
			continue
		var inv := c.global_transform.affine_inverse()
		var half := c.def.size * 0.5
		for f in near(c.global_position + Vector3(0, half.y, 0), half.z + 0.4):
			var l := inv * f.centre()
			var r := f.radius() + 0.3
			if absf(l.x) > half.x + r or absf(l.z) > half.z + r or absf(l.y - half.y) > half.y + f.top() * 0.5:
				continue
			var key := f.id * 8 + c.slot
			if float(_ram_rest.get(key, -9.0)) > now:
				continue
			var n := f.centre() - (c.global_position + Vector3(0, half.y, 0))
			n.y *= 0.4
			n = n.normalized()
			var rel := v - f.vel
			var closing := maxf(rel.dot(n), sp * 0.55)
			if closing < 7.0 and c.flipping <= 0.0:
				continue
			_ram_rest[key] = now + 0.35
			var dmg := 0.085 * closing * closing * c.build.ram * sqrt(c.def.mass)
			var flags := Foe.RAM
			if c.flipping > 0.0:
				dmg = maxf(dmg, 20.0) + 45.0 * c.build.flip
				flags |= Foe.LIFT
			if c.build.fx("execute") > 0.0:
				flags |= Foe.EXECUTE
			var heavy := clampf(f.def.mass / c.def.mass, 0.0, 3.0)
			var dir := (v.normalized() + n * 0.5 + Vector3.UP * 0.35).normalized()
			var killed := hit(f, dmg, flags, dir, closing * (1.1 if heavy < 0.5 else 0.7), c.slot)
			view.rammed(f, c, closing, killed)
			Perks.rammed(c, f.centre())
			if heavy > 0.5 and not killed:
				c.shove(-n * closing * 0.55 * minf(heavy, 1.4) * sqrt(c.def.mass) + Vector3.UP * 1.5)
			else:
				c.shove(-v * minf(0.028 * (0.6 + heavy * 5.0), 0.2) * sqrt(c.def.mass))
		if not parts.is_empty():
			_ram_part(c, v, now)
	if _tick % 600 == 0:
		_ram_rest.clear()


## Head first into somebody seventeen metres tall. He notices. So do you.
func _ram_part(c: Car, v: Vector3, now: float) -> void:
	var mid := c.global_position + c.global_basis.y * c.def.size.y * 0.5
	var best: Foe = null
	var bd := 0.35
	var at := Vector3.ZERO
	for f in parts:
		if not f.alive:
			continue
		var q := Geometry3D.get_closest_point_to_segment(mid, f.cap_a, f.cap_b)
		var gap := car_gap(c, q) - f.size
		if gap < bd:
			bd = gap
			best = f
			at = q
	if best == null or float(_ram_rest.get(best.id * 8 + c.slot, -9.0)) > now:
		return
	var n := (at - mid).normalized()
	var closing := v.dot(n)
	if closing < 8.0:
		return
	for f in parts:
		_ram_rest[f.id * 8 + c.slot] = now + 0.5
	var dmg := 0.085 * closing * closing * c.build.ram * sqrt(c.def.mass)
	var flags := Foe.RAM
	if c.flipping > 0.0:
		dmg = dmg * 1.3 + 30.0 * c.build.flip
	hit(best, dmg, flags, n, closing, c.slot)
	best.boss.rammed(best, c, closing, at - n * best.size)
	Perks.rammed(c, at - n * best.size)
	c.shove((-n * closing * 0.75 + Vector3.UP * 2.5) * sqrt(c.def.mass))


# --- Things that fly or drive ----------------------------------------------------------------------------------------------------

func _fly_about(f: Foe, dt: float, c: Car, to: Vector3, d: float, now: float, ready: bool) -> void:
	var ang := now * 0.5 * f.side + f.id
	var hold := maxf(f.def.reach * 0.55, 4.0)
	var spot := c.global_position + Vector3(cos(ang) * hold, 0, sin(ang) * hold)
	var floor_y := data.height(f.pos.x, f.pos.z)
	spot.y = maxf(maxf(c.global_position.y, data.height(spot.x, spot.z)) + 5.0 + sin(now * 0.9 + f.id) * 1.5, floor_y + 3.5)
	var bite := f.def.reach < 8.0
	if bite and ready:
		spot = c.global_position + Vector3(0, 0.9, 0)
		if car_gap(c, f.pos) < f.def.reach:
			_wind(f, c, now)
			_ev.put_u8(Ev.WINDUP)
			_ev.put_u16(f.id)
			_ev.put_8(c.slot)
			_ev.put_float(f.ready_at)
			return
	var want := (spot - f.pos)
	want = want.limit_length(1.0) * f.def.speed * clampf(want.length() / 9.0, 0.15, 1.0)
	if f.slow > 0.0:
		want *= 0.5
	f.vel = f.vel.lerp(want, 1.0 - exp(-2.6 * dt))
	f.pos += f.vel * dt
	f.pos.y = maxf(f.pos.y, floor_y + 1.2)
	f.pos.x = clampf(f.pos.x, -212, 212)
	f.pos.z = clampf(f.pos.z, -212, 212)
	f.yaw = rotate_toward(f.yaw, atan2(-to.x, -to.z), 5.0 * dt)
	if not bite and ready and d < f.def.reach and clear_line(f.pos, c.middle()):
		_shoot(f, KIND_BULLET, f.pos + Vector3(-sin(f.yaw), -0.2, -cos(f.yaw)) * 0.9, c.middle() + c.linear_velocity * d / f.def.shot_speed * randf_range(0.1, 0.8), 0.06, now)
		f.strikes += 1
		f.ready_at = now + (0.12 if f.strikes % 5 != 0 else f.def.cooldown * randf_range(0.9, 1.4))


func _drive_about(f: Foe, dt: float, c: Car, flat: Vector2, d: float, now: float, ready: bool) -> void:
	# Comes in for a ram, overshoots, turns round and does it again, shooting on the way.
	var fwd := Vector2(-sin(f.yaw), -cos(f.yaw))
	var goal := flat + Vector2(c.linear_velocity.x, c.linear_velocity.z) * clampf(d / 40.0, 0.0, 0.8)
	var ahead := fwd.dot(goal.normalized())
	if f.goal != Vector3.ZERO:
		var g := Vector2(f.goal.x - f.pos.x, f.goal.z - f.pos.z)
		if g.length() < 10.0 or f.t > 3.2:
			f.goal = Vector3.ZERO
			f.t = 0.0
		else:
			goal = g
	elif d < 9.0 and ahead < 0.3:
		var out := fwd.rotated(randf_range(-0.6, 0.6)) * 38.0
		f.goal = Vector3(clampf(f.pos.x + out.x, -185, 185), 0, clampf(f.pos.z + out.y, -185, 185))
		f.t = 0.0
	var way := goal.normalized()
	if d > 30.0 or _blocked_between(f.pos, f.pos + Vector3(fwd.x, 0, fwd.y) * 14.0):
		var fl := flow.dir(f.pos.x, f.pos.z)
		if fl != Vector2.ZERO:
			way = fl if d > 30.0 else (way + fl).normalized()
	var want := atan2(-way.x, -way.y)
	var spd := Vector2(f.vel.x, f.vel.z).length()
	f.yaw = rotate_toward(f.yaw, want, clampf(spd / 9.0, 0.4, 2.1) * dt)
	fwd = Vector2(-sin(f.yaw), -cos(f.yaw))
	var turn := absf(angle_difference(f.yaw, want))
	var top := f.def.speed * (0.5 if turn > 1.0 else 1.0) * (0.5 if f.slow > 0.0 else 1.0)
	spd = move_toward(spd, top, 16.0 * dt)
	var v := fwd * spd
	var nx := f.pos.x + v.x * dt
	var nz := f.pos.z + v.y * dt
	if data.is_blocked(nx, nz) or data.is_hole(nx, nz) or data.height(nx, nz) - f.pos.y > 1.4:
		f.yaw += 1.8 * dt * f.side * 4.0
		spd *= 0.3
		f.strikes += 1
		if f.strikes > 40:
			f.strikes = 0
			_come_up_elsewhere(f, c)
			return
		v = -fwd * 4.0
		nx = f.pos.x
		nz = f.pos.z
	f.pos.x = clampf(nx, -206, 206)
	f.pos.z = clampf(nz, -206, 206)
	f.vel = Vector3(v.x, 0, v.y)
	var g2 := data.height(f.pos.x, f.pos.z)
	f.climb = f.climb - 22.0 * dt if f.pos.y > g2 + 0.15 else 0.0
	f.pos.y = maxf(g2, f.pos.y + f.climb * dt)
	if ready and d < 42.0 and d > 5.0 and clear_line(f.pos + Vector3.UP * 1.9, c.middle()):
		_shoot(f, KIND_BULLET, f.pos + Vector3.UP * 1.9, c.middle() + c.linear_velocity * d / 80.0 * randf_range(0.2, 0.9), 0.05, now)
		f.wander += 1.0
		f.ready_at = now + (0.13 if int(f.wander) % 7 != 0 else f.def.cooldown)
	if now > f.look_at - 0.5 and car_gap(c, f.pos + Vector3.UP * 0.8) < 1.6 and spd > 11.0 and f.climb == 0.0 and now > f.stuck_t:
		f.stuck_t = now + 1.2
		_ev.put_u8(Ev.WINDUP)
		_ev.put_u16(f.id)
		_ev.put_8(c.slot)
		_ev.put_float(now)
