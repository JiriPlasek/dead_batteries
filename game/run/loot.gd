class_name Loot
extends Node3D
## Coins and batteries on the ground. Whoever picks a coin up pays everybody in full, so there is nothing to race for.
## The host decides what drops and pays out; each machine picks up for its own cars, so it feels instant.

signal collected(kind: int, slot: int, value: int)

enum Kind { COIN, AA, D, HEAL, CRATE }

const CAP := 420
const LIFE := 45.0
## Per kind: the line around it, the light behind it, how wide that light is, how tall the column above it, how big it is drawn.
const LINE: Array[Color] = [Color(1.0, 0.93, 0.62), Color(0.93, 1.0, 0.75), Color(0.93, 1.0, 0.75), Color(1.0, 0.95, 0.93), Color(1.0, 0.85, 0.6)]
const GLOW: Array[Color] = [Color(1.0, 0.66, 0.08), Color(0.5, 1.0, 0.08), Color(0.5, 1.0, 0.08), Color(1.0, 0.16, 0.3), Color(1.0, 0.55, 0.1)]
const GLOW_WIDE: Array[float] = [1.3, 2.1, 3.0, 3.3, 3.6]
const COLUMN: Array[float] = [0.0, 0.0, 10.0, 16.0, 28.0]
const DRAWN: Array[float] = [0.5, 0.95, 0.85, 1.1, 1.0]       ## Money lies about in heaps. It must not hide who is standing behind it.
const COIN_GLOW := 0.6                 ## How bright the light behind a coin is, next to that of the things one looks for.
const MEDKIT_AGAIN := 90.0             ## Seconds until there is another one where one lay.
const PER_COIN := 12                   ## Dollars. Dearer coins are a little bigger; there are not more of them.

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
	var home := Vector3.ZERO         ## Where it lay before a car started to pull it in.

var drops: Dictionary[int, Drop] = {}
var spots: PackedVector3Array = []
var spot_kind: PackedInt32Array = []
var _spot_t: PackedFloat32Array = []
var _next := 1
var _mm: Array[MultiMesh] = []
var _halo: MultiMesh
var _column: MultiMesh
var _suck := false
var _chain := 0
var _chain_t := 0.0
var _said_full := 0.0                  ## Seconds until it may say again that there is no room.
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	name = "Loot"


func _ready() -> void:
	_halo = _lights(preload("res://vfx/halo.gdshader"), CAP + 160)
	_column = _lights(preload("res://vfx/beacon.gdshader"), 96)
	for k: String in ["coin", "battery_aa", "battery_d", "medkit", "crate"]:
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
		mi.material_overlay = Outline.thing(LINE[_mm.size()], 1.25 if k != "coin" else 0.8)
		add_child(mi)
		_mm.append(mm)


func _lights(shader: Shader, most: int) -> MultiMesh:
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	var m := ShaderMaterial.new()
	m.shader = shader
	q.material = m
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = q
	mm.instance_count = most
	mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mm


static func _mesh(k: String) -> Mesh:
	var p := "res://assets/pickups/%s.glb" % k
	if k == "medkit" and not ResourceLoader.exists(p):
		p = "res://assets/pickups/wrench_heal.glb"
	if k == "crate":
		return _crate_mesh(p)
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
					# The medkit brings a picture of what glows on it. Everything else glows a little all over.
					bm.emission_enabled = true
					if bm.emission_texture == null:
						bm.emission = bm.albedo_color
						bm.emission_energy_multiplier = 0.55 if k == "coin" else 0.35
					else:
						bm.emission = Color.WHITE
						bm.emission_energy_multiplier = 1.3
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


## Base and lid in one piece, as long as it is shut.
static func _crate_mesh(p: String) -> Mesh:
	if not ResourceLoader.exists(p):
		var b := BoxMesh.new()
		b.size = Vector3(1.5, 1.1, 1.1)
		b.material = Shots._plain(Color("6b4a2a"), 0.0, 0.8, Color(0.1, 0.05, 0.02))
		return b
	var root := (load(p) as PackedScene).instantiate() as Node3D
	var out := ArrayMesh.new()
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var xf := mi.transform
		var up := mi.get_parent()
		while up and up != root and up is Node3D:
			xf = (up as Node3D).transform * xf
			up = up.get_parent()
		for i in mi.mesh.get_surface_count():
			var st := SurfaceTool.new()
			st.append_from(mi.mesh, i, xf)
			st.commit(out)
			var src := mi.mesh.surface_get_material(i)
			out.surface_set_material(out.get_surface_count() - 1, CarVisual.part_material(src.resource_name) if src and CarVisual.PARTS.has(src.resource_name.get_slice(".", 0).to_lower()) else src)
	root.free()
	return out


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
	# What waits where a jump comes down, or in the middle of it.
	for p: Array in data.layout.get("prizes", []):
		add.call(Vector3(p[1], p[2], p[3]), int(p[0]))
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
	d.kind = clampi(kind, 0, 4) as Kind
	if d.kind == Kind.CRATE:
		d.life = 1e8                          # Nobody loses a crate to the clock.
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


## Something to look at, not to pick up.
func show_one(kind: Kind, at: Vector3) -> void:
	var d := Drop.new()
	d.id = -1 - kind
	d.kind = kind
	d.pos = at
	d.still = true
	drops[d.id] = d


## Host: what is lying about, for somebody who just sat down.
func catch_up(peer: int) -> void:
	if Game.run.phase == Run.P.CHANGE:
		return                                    # Their table has the next world on it already, and that is still empty.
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
		d.kind = clampi(i.get_u8(), 0, 4) as Kind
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
		match d.kind:
			Kind.AA:
				_spot_t[d.fixed] = 22.0
			Kind.HEAL:
				_spot_t[d.fixed] = MEDKIT_AGAIN / Difficulty.at().medkits
			Kind.CRATE:
				_spot_t[d.fixed] = 1e9             # One per act.
			_:
				_spot_t[d.fixed] = 45.0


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
	if d.kind == Kind.CRATE and Game.hud:
		Game.hud.note("A crate for everybody", Look.PAPER)
	elif d.kind == Kind.HEAL and Game.hud and _scarce():
		_count_them()
	collected.emit(d.kind, slot, d.value)


## A boss is awake: no medkit grows back until he is dead.
func _scarce() -> bool:
	return Difficulty.at().scarce and Game.boss != null and Game.boss.awake and not Game.boss.dead


## Everybody hears about it, because everybody wants one.
func _count_them() -> void:
	var left := 0
	for d: Drop in drops.values():
		if d.kind == Kind.HEAL:
			left += 1
	var say := "%d medkits left until he is dead" % left
	if left < 2:
		say = "1 medkit left until he is dead" if left == 1 else "No medkits left. Break pieces off him"
	Game.hud.note(say, Look.RED if left < 2 else Look.PAPER)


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
	elif d.kind == Kind.CRATE:
		Sfx.ui("cash_big")
		Game.vfx.sparks(d.pos, Vector3.UP, 26, Color(1.0, 0.65, 0.2))
		Game.vfx.shock(d.pos, 6.0, Color(1.0, 0.65, 0.2), 0.4)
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
	_said_full -= dt
	var data := Game.arena.map.data
	# Not while the table changes: whoever swaps the maps a moment later than the host would throw them away again.
	# And not after the bell either: nobody should keep the last of them alive until everything has grown back.
	if multiplayer.is_server() and Game.run and Game.run.playing() and Game.run.phase != Run.P.CHANGE and not Game.run.after_the_bell():
		var scarce := _scarce()
		for i in spots.size():
			if _spot_t[i] >= 0.0 and not (scarce and spot_kind[i] == Kind.HEAL):
				_spot_t[i] -= dt
				if _spot_t[i] < 0.0:
					_put.rpc(i, _next)
					_next += 1
	# Most of what lies about is far from everybody: that has to be seen at a glance.
	var who: Array[Car] = []
	var at := PackedVector3Array()
	var anybody := false
	var far := 12.0
	for c: Car in Game.cars.all.values():
		if c.alive:
			anybody = true
			if c.mine or _suck:
				who.append(c)
				at.append(c.global_position)
				far = maxf(far, 6.5 * c.build.magnet)
	var glance := 1e9 if _suck else far * far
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
			var g := data.height(d.pos.x, d.pos.z) + (0.65 if d.kind != Kind.COIN else 0.42)
			if d.pos.y < g and d.vel.y < 0.0 and g - d.pos.y < 4.0:
				d.pos.y = g
				if absf(d.vel.y) > 3.0:
					d.vel = Vector3(d.vel.x * 0.6, -d.vel.y * 0.45, d.vel.z * 0.6)
				else:
					d.still = true
			elif d.pos.y < -60.0:
				drops.erase(id)
				continue
		if d.t < 0.35 or not anybody:
			continue
		# A thing only comes to a car that has a use for it. For a full one it stays where it is: for later, or for a friend.
		var best: Car = null
		var bd := glance
		for i in at.size():
			var q := at[i].distance_squared_to(d.pos)
			if q >= bd:
				continue
			var c := who[i]
			if d.kind != Kind.COIN and _full(c, d.kind):
				if q < 9.0 and c.slot == Net.my_slot:
					_say_full(d)
				continue
			bd = q
			best = c
		var pulled := false
		if best and d.fixed < 0:
			var reach := (6.5 if d.kind == Kind.COIN else (5.0 if d.kind == Kind.CRATE else 3.4)) * (best.build.magnet if d.kind == Kind.COIN else 1.0)
			pulled = bd < reach * reach or (_suck and d.kind in [Kind.COIN, Kind.CRATE])
		if pulled:
			if d.pull <= 0.0:
				d.home = d.pos
			d.pull = minf(d.pull + dt * 3.0, 1.0)
			var to := best.middle() - d.pos
			var sp := (10.0 + best.speed_total() + 34.0 * d.pull) * dt
			d.pos += to.limit_length(sp)
			d.still = true
			d.vel = Vector3.ZERO
		elif d.pull > 0.0 and d.kind != Kind.COIN:
			# Let go of halfway: back to where everybody else sees it lying.
			d.pos = d.pos.move_toward(d.home, 16.0 * dt)
			if d.pos.distance_squared_to(d.home) < 0.01:
				d.pull = 0.0
				d.still = false
		if best and best.mine and Horde.car_gap(best, d.pos) < (1.0 if d.fixed < 0 else 1.7):
			d.claimed = 1.0
			_show_taken(d, best.slot)
			_claim.rpc_id(1, id, best.slot)


func _full(c: Car, k: Kind) -> bool:
	if k == Kind.CRATE:
		return false
	if k == Kind.HEAL:
		return c.hp >= c.max_hp() - 0.5
	return c.battery >= c.build.battery - 2.0


## Why it is not coming along, said where the driver is looking and not too often.
func _say_full(d: Drop) -> void:
	if _said_full > 0.0 or Game.hud == null:
		return
	_said_full = 5.0 if d.kind == Kind.HEAL else 15.0
	Game.hud.word(d.pos + Vector3.UP * 1.8, "HEALTH IS FULL" if d.kind == Kind.HEAL else "BATTERY IS FULL", Look.PAPER)


func _process(_dt: float) -> void:
	var n: Array[int] = [0, 0, 0, 0, 0]
	var halos := 0
	var columns := 0
	var t := Time.get_ticks_msec() * 0.001
	for d: Drop in drops.values():
		if d.claimed > 0.0:
			continue
		var i := n[d.kind]
		var mm := _mm[d.kind]
		if i >= mm.instance_count:
			continue
		var s := DRAWN[d.kind]
		if d.life < 1e8 and d.t > d.life - 4.0:
			s *= 0.6 + 0.4 * absf(sin(d.t * 9.0))
		var b: Basis
		var low := 0.0
		if d.kind == Kind.COIN:
			b = Basis(Vector3.UP, t * 3.4 + d.id)
			s *= 1.0 + clampf(d.value * 0.014, 0.0, 0.5)
			low = 0.55 * s                        # Its origin is where it would stand.
		elif d.kind == Kind.CRATE:
			b = Basis(Vector3.UP, t * 0.9 + d.id)
		else:
			b = Basis(Vector3.UP, t * 1.8 + d.id) * Basis(Vector3.RIGHT, 0.5 if d.kind != Kind.HEAL else 0.12)
		var at := d.pos + Vector3.UP * (sin(t * 2.4 + d.id) * 0.12)
		mm.set_instance_transform(i, Transform3D(b.scaled(Vector3.ONE * s), at - Vector3.UP * low))
		n[d.kind] += 1
		if halos < _halo.instance_count:
			_halo.set_instance_transform(halos, Transform3D(Basis.from_scale(Vector3.ONE * GLOW_WIDE[d.kind] * s), at))
			_halo.set_instance_color(halos, Color(GLOW[d.kind], (0.85 + 0.15 * sin(t * 4.0 + d.id * 1.7)) * (COIN_GLOW if d.kind == Kind.COIN else 1.0)))
			halos += 1
		if COLUMN[d.kind] > 0.0 and columns < _column.instance_count:
			_column.set_instance_transform(columns, Transform3D(Basis.from_scale(Vector3(0.55, COLUMN[d.kind], 0.55)), at))
			_column.set_instance_color(columns, GLOW[d.kind])
			columns += 1
	for k in 5:
		_mm[k].visible_instance_count = n[k]
	_halo.visible_instance_count = halos
	_column.visible_instance_count = columns
