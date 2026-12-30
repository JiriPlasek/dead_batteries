class_name Loot
extends Node3D
## Coins and batteries on the ground. Whoever picks a coin up pays everybody in full, so there is nothing to race for.
## The host decides what drops and pays out; each machine picks up for its own cars, so it feels instant.

signal collected(kind: int, slot: int, value: int)

enum Kind { COIN, AA, D, HEAL }

const CAP := 420
const LIFE := 45.0

class Drop:
	var id := 0
	var kind := Kind.COIN
	var value := 1
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var t := 0.0
	var life := LIFE
	var still := false
	var pull := 0.0
	var fixed := -1                  ## Which of the map's battery spots this lies on.
	var claimed := 0.0

var drops: Dictionary[int, Drop] = {}
var spots: PackedVector3Array = []
var spot_kind: PackedInt32Array = []
var _spot_t: PackedFloat32Array = []
var _next := 1
var _mm: Array[MultiMesh] = []
var _suck := false
var _chain := 0
var _chain_t := 0.0
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	name = "Loot"


func _ready() -> void:
	for k: String in ["coin", "battery_aa", "battery_d", "wrench_heal"]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _mesh(k)
		mm.instance_count = CAP if k == "coin" else 96
		mm.visible_instance_count = 0
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(mi)
		_mm.append(mm)


static func _mesh(k: String) -> Mesh:
	var p := "res://assets/pickups/%s.glb" % k
	if ResourceLoader.exists(p):
		var root := (load(p) as PackedScene).instantiate()
		var ms := root.find_children("*", "MeshInstance3D", true, false)
		if not ms.is_empty():
			var mi := ms[0] as MeshInstance3D
			var mesh: Mesh = mi.mesh.duplicate()
			for i in mesh.get_surface_count():
				var m := mesh.surface_get_material(i)
				if m is BaseMaterial3D:
					var bm := m.duplicate() as BaseMaterial3D
					bm.emission_enabled = true
					bm.emission = bm.albedo_color
					bm.emission_energy_multiplier = 0.25
					mesh.surface_set_material(i, bm)
			root.free()
			return mesh
		root.free()
	var c := CylinderMesh.new()
	c.radial_segments = 20
	c.rings = 1
	match k:
		"coin":
			c.top_radius = 0.5
			c.bottom_radius = 0.5
			c.height = 0.1
			c.material = Shots._plain(Color("e0a030"), 1.0, 0.25, Color(0.35, 0.2, 0.02))
		"battery_aa":
			c.top_radius = 0.24
			c.bottom_radius = 0.24
			c.height = 1.3
			c.material = Shots._plain(Color("8fd01a"), 0.5, 0.3, Color(0.15, 0.4, 0.02))
		"battery_d":
			c.top_radius = 0.5
			c.bottom_radius = 0.5
			c.height = 1.2
			c.material = Shots._plain(Color("d8b02a"), 0.6, 0.3, Color(0.4, 0.3, 0.02))
		_:
			c.top_radius = 0.6
			c.bottom_radius = 0.6
			c.height = 0.5
			c.material = Shots._plain(Color("c8201a"), 0.2, 0.4, Color(0.4, 0.02, 0.02))
	return c


func clear() -> void:
	drops.clear()
	spots.clear()
	spot_kind.clear()
	_spot_t.clear()
	_suck = false


## Batteries that belong to the map. The same on every machine because everybody works them out from the same map.
func lay_out(data: MapData) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = hash(data.id)
	var add := func(p: Vector3, kind: int) -> void:
		spots.append(p)
		spot_kind.append(kind)
		_spot_t.append(0.0)
	for key: String in ["road", "canyon"]:
		var last := Vector2(9999, 9999)
		for p: Array in data.layout.get(key, []):
			var q := Vector2(p[0], p[p.size() - 1])
			if q.distance_to(last) > 34.0 and data.inside(q.x, q.y, 30.0):
				last = q
				var o := q + Vector2(r.randf_range(-3, 3), r.randf_range(-3, 3))
				add.call(data.on_ground(o.x, o.y) + Vector3.UP * 1.1, Kind.AA)
	if data.tunnel.size() > 2:
		var n := data.tunnel_s[data.tunnel_s.size() - 1]
		for k in 5:
			add.call(data.tunnel_pos(n * (0.12 + 0.19 * k)) + Vector3.UP * 1.1, Kind.AA)
	# The big ones are where only somebody showing off would go.
	if data.layout.has("bridge"):
		var a: Array = data.layout["bridge"]["a"]
		var b: Array = data.layout["bridge"]["b"]
		var m := Vector2((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
		add.call(Vector3(m.x, maxf(data.height(a[0], a[1]), data.height(b[0], b[1])) + 7.5, m.y), Kind.D)
	var tries := 0
	var big := 0
	while big < 7 and tries < 400:
		tries += 1
		var x := r.randf_range(-190, 190)
		var z := r.randf_range(-190, 190)
		if data.normal(x, z).y > 0.93 and not data.is_blocked(x, z) and not data.is_hole(x, z) and (data.height(x, z) > 9.0 or data.height(x, z) < -7.0):
			var near := false
			for s in spots:
				near = near or Vector2(s.x - x, s.z - z).length() < 50.0
			if not near:
				big += 1
				add.call(data.on_ground(x, z) + Vector3.UP * 1.3, Kind.D)
	for i in 14:
		for t in 30:
			var x := r.randf_range(-180, 180)
			var z := r.randf_range(-180, 180)
			if data.normal(x, z).y > 0.9 and not data.is_blocked(x, z) and not data.is_hole(x, z):
				add.call(data.on_ground(x, z) + Vector3.UP * 1.1, Kind.AA)
				break


# --- Host ---------------------------------------------------------------------------------------------------------------------

## Money falls out of somebody.
func spill(at: Vector3, cash: int, coins: int) -> void:
	coins = clampi(coins, 1, 18)
	_spill.rpc(at, cash, coins, _next, randi())
	_next += coins


func drop(kind: Kind, at: Vector3) -> void:
	_drop_one.rpc(kind, at, _next, randi())
	_next += 1


@rpc("authority", "call_local", "reliable", 5)
func _spill(at: Vector3, cash: int, coins: int, id: int, seed_: int) -> void:
	_rng.seed = seed_
	for i in coins:
		var d := Drop.new()
		d.id = id + i
		d.value = cash / coins + (1 if i < cash % coins else 0)
		d.pos = at
		var a := _rng.randf() * TAU
		var k := _rng.randf_range(2.0, 6.5) + coins * 0.2
		d.vel = Vector3(cos(a) * k, _rng.randf_range(6.0, 11.0), sin(a) * k)
		drops[d.id] = d
	if drops.size() > CAP:
		for k: int in drops.keys().slice(0, drops.size() - CAP):
			if drops[k].fixed < 0:
				drops.erase(k)


@rpc("authority", "call_local", "reliable", 5)
func _drop_one(kind: int, at: Vector3, id: int, seed_: int) -> void:
	_rng.seed = seed_
	var d := Drop.new()
	d.id = id
	d.kind = clampi(kind, 0, 3) as Kind
	d.pos = at
	var a := _rng.randf() * TAU
	d.vel = Vector3(cos(a) * 3.0, 9.0, sin(a) * 3.0)
	drops[id] = d


@rpc("authority", "call_local", "reliable", 5)
func _put(spot: int, id: int) -> void:
	if spot >= spots.size():
		return
	var d := Drop.new()
	d.id = id
	d.fixed = spot
	d.kind = spot_kind[spot] as Kind
	d.pos = spots[spot]
	d.still = true
	d.life = 1e9
	drops[id] = d


## Host: what is lying about, for somebody who just sat down.
func catch_up(peer: int) -> void:
	var o := StreamPeerBuffer.new()
	for d: Drop in drops.values():
		o.put_u32(d.id)
		o.put_u8(d.kind)
		o.put_u16(clampi(d.value, 0, 65535))
		o.put_16(d.fixed)
		for v: float in [d.pos.x, d.pos.y, d.pos.z]:
			o.put_float(v)
	_lying_about.rpc_id(peer, o.data_array, _next)


@rpc("authority", "call_remote", "reliable", 5)
func _lying_about(raw: PackedByteArray, next: int) -> void:
	# The map is still being built when this arrives.
	while Game.run.phase == Run.P.IDLE:
		await get_tree().process_frame
		if not Net.online:
			return
	var i := StreamPeerBuffer.new()
	i.data_array = raw
	while i.get_available_bytes() >= 21:
		var d := Drop.new()
		d.id = i.get_u32()
		d.kind = clampi(i.get_u8(), 0, 3) as Kind
		d.value = i.get_u16()
		d.fixed = i.get_16()
		d.pos = Vector3(i.get_float(), i.get_float(), i.get_float())
		d.still = true
		d.t = 1.0
		if d.fixed >= 0:
			d.life = 1e9
		drops[d.id] = d
	_next = next


## Everything on the ground flies to somebody. End of a wave.
func gather() -> void:
	_gather.rpc()


@rpc("authority", "call_local", "reliable", 5)
func _gather() -> void:
	_suck = true
	get_tree().create_timer(4.0).timeout.connect(func() -> void: _suck = false)


## Somebody's car touched something. The first claim counts.
@rpc("any_peer", "call_local", "reliable", 5)
func _claim(id: int, slot: int) -> void:
	if not multiplayer.is_server() or not drops.has(id) or not Net.players.has(slot):
		return
	var from := multiplayer.get_remote_sender_id()
	if from != 0 and Net.players[slot].peer != from:
		return
	var d := drops[id]
	_taken.rpc(id, slot)
	if d.kind == Kind.COIN and Game.run:
		Game.run.income(d.value, slot)
	if d.fixed >= 0 and d.fixed < _spot_t.size():
		_spot_t[d.fixed] = 22.0 if d.kind == Kind.AA else 45.0


@rpc("authority", "call_local", "reliable", 5)
func _taken(id: int, slot: int) -> void:
	if not drops.has(id):
		return
	var d := drops[id]
	drops.erase(id)
	var mine := Net.owns_slot(slot)
	if d.claimed <= 0.0:
		_show_taken(d, slot)
	if mine:
		var c := Game.cars.get_car(slot)
		if c and c.alive:
			match d.kind:
				Kind.AA:
					c.charge(35.0)
				Kind.D:
					c.charge(999.0)
					c.battery_free = maxf(c.battery_free, 3.0)
				Kind.HEAL:
					Game.cars.heal(slot, c.max_hp() * 0.25)
	collected.emit(d.kind, slot, d.value)


func _show_taken(d: Drop, slot: int) -> void:
	var me := slot == Net.my_slot
	if d.kind == Kind.COIN:
		if me or _suck:
			_chain = _chain + 1 if _chain_t > 0.0 else 0
			_chain_t = 0.7
			Sfx.step("coin_pickup", _chain % 10 if _chain < 10 else 6 + _chain % 4, -4.0)
		else:
			Sfx.at("coin_pickup", d.pos, -10.0)
		Game.vfx.sparks(d.pos, Vector3.UP, 3, Color(1.0, 0.8, 0.3))
	else:
		if me:
			Sfx.ui("battery_pickup")
		else:
			Sfx.at("battery_pickup", d.pos)
		Game.vfx.sparks(d.pos, Vector3.UP, 12, Color(0.7, 1.0, 0.25) if d.kind != Kind.HEAL else Color(1.0, 0.4, 0.35))
		Game.vfx.shock(d.pos, 3.0, Color(0.7, 1.0, 0.25) if d.kind != Kind.HEAL else Color(1.0, 0.4, 0.35), 0.3)


# --- Every tick --------------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if Game.arena.map == null or Engine.get_physics_frames() % 4 != 1:
		return
	dt *= 4.0
	_chain_t -= dt
	var data := Game.arena.map.data
	if multiplayer.is_server() and Game.run and Game.run.playing():
		for i in spots.size():
			if _spot_t[i] >= 0.0:
				_spot_t[i] -= dt
				if _spot_t[i] < 0.0:
					_put.rpc(i, _next)
					_next += 1
	var mine: Array[Car] = []
	var all: Array[Car] = []
	for c: Car in Game.cars.all.values():
		if c.alive:
			all.append(c)
			if c.mine:
				mine.append(c)
	for id: int in drops.keys():
		var d := drops[id]
		d.t += dt
		if d.claimed > 0.0:
			d.claimed -= dt
			continue
		if d.t > d.life:
			drops.erase(id)
			continue
		if not d.still:
			d.vel.y -= 22.0 * dt
			d.pos += d.vel * dt
			var g := data.height(d.pos.x, d.pos.z) + 0.65
			if d.pos.y < g and d.vel.y < 0.0 and g - d.pos.y < 4.0:
				d.pos.y = g
				if absf(d.vel.y) > 3.0:
					d.vel = Vector3(d.vel.x * 0.6, -d.vel.y * 0.45, d.vel.z * 0.6)
				else:
					d.still = true
			elif d.pos.y < -60.0:
				drops.erase(id)
				continue
		if d.t < 0.35 or all.is_empty():
			continue
		var best: Car = null
		var bd := 1e9
		for c in all if _suck else mine:
			var q := c.global_position.distance_squared_to(d.pos)
			if q < bd:
				bd = q
				best = c
		if best == null:
			continue
		var reach := (6.5 if d.kind == Kind.COIN else 3.4) * (best.build.magnet if d.kind == Kind.COIN else 1.0)
		if d.fixed < 0 and (bd < reach * reach or (_suck and d.kind == Kind.COIN)):
			d.pull = minf(d.pull + dt * 3.0, 1.0)
			var to := best.global_position + Vector3.UP * 0.6 - d.pos
			var sp := (10.0 + best.speed_total() + 34.0 * d.pull) * dt
			d.pos += to.limit_length(sp)
			d.still = true
			d.vel = Vector3.ZERO
		if best.mine and Horde.car_gap(best, d.pos) < (1.0 if d.fixed < 0 else 1.7):
			if d.kind != Kind.COIN and _full(best, d.kind):
				continue
			d.claimed = 1.0
			_show_taken(d, best.slot)
			_claim.rpc_id(1, id, best.slot)


func _full(c: Car, k: Kind) -> bool:
	if k == Kind.HEAL:
		return c.hp >= c.max_hp() - 0.5
	return c.battery >= c.build.battery - 2.0


func _process(_dt: float) -> void:
	var n: Array[int] = [0, 0, 0, 0]
	var t := Time.get_ticks_msec() * 0.001
	for d: Drop in drops.values():
		if d.claimed > 0.0:
			continue
		var i := n[d.kind]
		var mm := _mm[d.kind]
		if i >= mm.instance_count:
			continue
		var s := 1.0
		if d.life < 1e8 and d.t > d.life - 4.0:
			s = 0.6 + 0.4 * absf(sin(d.t * 9.0))
		var b: Basis
		if d.kind == Kind.COIN:
			b = Basis(Vector3.UP, t * 3.4 + d.id) * Basis(Vector3.RIGHT, PI * 0.5)
			s *= 0.62 + clampf(d.value * 0.012, 0.0, 0.35)
		else:
			b = Basis(Vector3.UP, t * 1.8 + d.id) * Basis(Vector3.RIGHT, 0.5)
		mm.set_instance_transform(i, Transform3D(b.scaled(Vector3.ONE * s), d.pos + Vector3.UP * sin(t * 2.4 + d.id) * 0.12))
		n[d.kind] += 1
	for k in 4:
		_mm[k].visible_instance_count = n[k]
