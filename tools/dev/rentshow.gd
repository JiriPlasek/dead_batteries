extends Node
## Wakes the Landlord and photographs what he does, at exactly the moments asked for, from behind a car and from further away.
##   GODOT_ARGS="--fixed-fps 60" tools/dev/run.sh -t 300 tools/dev/rentshow.gd [--what=racks,gas,...] [--hud] [--seed=3]
##   No pictures, only numbers: truth (does every shadow that counts show?), cost (of the red light: -r 1920x1080)
##   What is new: racks, gas, roof, seen, hidden, others, wall, mow, runs, lured, dizzy, loose
##   The rest:    hang, rise, cruise, carousel, beam, stamp, mail, doors, shake, lurch, fall, die   (--shots=8 --dist=52 --height=10 --side=0.7 --fov=62)
##   --people=3   so many at the table   --share=1.0  how much of him is left   --tag=x  goes in front of the names of the pictures
##   --only=car   one of the cameras only: car (the one people play with), far, near
## The pictures are in shots/dev/rent of the copy this is run in. tools/dev/sheet.py puts several of them on one sheet.
const OUT := "../shots/dev/rent/"
const NEW: Array[String] = ["racks", "gas", "roof", "seen", "hidden", "others", "wall", "mow", "runs", "lured", "dizzy", "loose"]

var boss: Landlord
var me: Car
var cam := ""                          ## Which one it is at the moment...
var at := Vector3.INF                  ## ...what it looks at, or him...
var eye := Vector3.INF                 ## ...and for "far" and "near" where it stands.
var fov := 62.0
var drive := Callable()
var data: MapData
var tag := ""
var health := 1.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 40                  # Right before the camera.
	Net.by_steps = true
	seed(int(App.opt("seed", "3")))
	tag = App.opt("tag", "")
	health = float(App.opt("share", "1.0"))
	Profile.data["car"] = App.opt("car", "repo")
	Net.host(false)
	for i in int(App.opt("people", "1")) - 1:
		Net.add_bot()
	Game.run.start(1)
	await _secs(1.5)
	Game.driver.car = null
	data = Game.arena.map.data
	boss = Game.boss as Landlord
	me = Game.my_car()
	var what := App.opt("what", ",".join(NEW)).split(",")
	Game.horde.calm = true
	Game.horde.wipe()
	Game.hud.visible = App.has("hud")
	_park(boss._home + Basis(Vector3.UP, boss._home_yaw) * Vector3(4.0, 0.0, -30.0), boss._home_yaw)
	if "hang" in what:
		for i in 4:
			eye = boss._home + Basis(Vector3.UP, boss._home_yaw) * Vector3(30.0 + i * 4.0, 3.0 + i * 2.0, -70.0 - i * 30.0)
			eye.y = maxf(eye.y, Game.ground(eye) + 2.0)
			await _take("hang", ["far"])
	if "rise" in what:
		Game.run._go(Run.P.RISE, 7, boss.wake_secs())
		for i in 16:
			await _until(boss._rise0 + boss.wake_secs() * (i + 0.4) / 16.0)
			await App.shot(OUT + tag + "rise_%02d.jpg" % i)
	else:
		Game.run._go(Run.P.RISE, 7, 0.05)
	while Game.run.phase != Run.P.BOSS:
		await get_tree().process_frame
	Game.run.set_physics_process(false)        # It is never over, and nobody goes flat.
	Game.horde.calm = true
	Game.horde.wipe()
	boss._free = INF
	boss.hp = boss.max_hp * health
	for k in what:
		if k in ["hang", "rise"]:
			continue
		_fresh()
		if k in NEW or k in ["truth", "cost"]:
			await call("_" + k)
		else:
			await _old(k)
	print("RENTSHOW done")
	get_tree().quit()


func _physics_process(_dt: float) -> void:
	if boss == null or me == null or not is_instance_valid(me):
		return
	boss._pest = INF
	boss._look_at = INF
	if boss.awake and not boss.dead:
		boss.hp = maxf(boss.hp, boss.max_hp * minf(health, 0.95) * 0.98)
	for c: Car in Game.cars.all.values():
		c.battery = 100.0
		if c.alive:
			c.hp = c.full_hp()
	if drive.is_valid():
		drive.call()


func _process(_dt: float) -> void:
	if boss == null or cam == "":
		return
	Game.hud.visible = App.has("hud") and cam == "car"
	if _without > 0:
		for l in boss._eyes._lamps:
			l.visible = l.visible and _without == 2
			l.shadow_enabled = false
		boss._eyes._shade.visible = _without == 2
	elif boss._eyes and not boss._eyes._lamps.is_empty() and not boss._eyes._lamps[0].shadow_enabled:
		for l in boss._eyes._lamps:
			l.shadow_enabled = true
	var to := at if at != Vector3.INF else boss.pos
	if cam == "car":
		Game.cam.locked = false
		if Game.cam.target != me:
			Game.cam.follow(me)
		var d := to - (me.global_position + Vector3.UP * 2.2)
		Game.cam.yaw = atan2(-d.x, -d.z)
		Game.cam.pitch = clampf(atan2(d.y, Vector2(d.x, d.z).length()) - 0.08, -0.5, 0.75)
	else:
		Game.cam.locked = true
		Game.cam.film(eye, to, fov, 0.0)


## The same moment, nearly, from several places: each of them is a sixtieth of a second later.
func _take(name_: String, cams: Array[String] = ["car"]) -> void:
	for c in cams:
		if App.has("only") and c not in App.opt("only").split(",") and cams.size() > 1:
			continue
		cam = c
		for i in 2 if c != "car" else 3:
			await get_tree().process_frame
		await App.shot(OUT + tag + "%s_%02d_%s.jpg" % [name_, _nth(name_ + c), c])
	cam = "car"


var _k: Dictionary[String, int] = {}

func _nth(what: String) -> int:
	_k[what] = int(_k.get(what, -1)) + 1
	return _k[what]


func _until(t: float) -> void:
	while Net.now() < t:
		await get_tree().process_frame


func _secs(s: float) -> void:
	await _until(Net.now() + s)


func _fresh() -> void:
	drive = Callable()
	at = Vector3.INF
	fov = 62.0
	cam = "car"
	boss._free = INF
	for c: Car in Game.cars.all.values():
		if not c.alive:
			Game.cars.revive(c.slot, 1.0)
		c.control.clear()
		if c != me:
			c.freeze = true
			c.place(Transform3D(Basis.IDENTITY, data.on_ground(-196.0 + c.slot * 5.0, -196.0) + Vector3.UP), Vector3.ZERO)


func _park(p: Vector3, yaw := 0.0, c: Car = me) -> void:
	c.freeze = false
	c.place(Transform3D(Basis(Vector3.UP, yaw), data.on_ground(p.x, p.z) + Vector3.UP * 0.5), Vector3.ZERO)
	c.control.clear()


## He stays where he is and looks that way. In the air.
func _hang(p: Vector3, yaw := 0.0) -> void:
	var h := boss.pilot.hover(p.x, p.z)
	boss.flight.stand(Vector3(p.x, h, p.z), yaw, Net.now())
	boss.pilot.goal = Vector2(p.x, p.z)
	boss.pilot.face = yaw


func _seen_from(p: Vector3, out: float, side: float, high: float) -> Vector3:
	var d := p - boss.pos
	d.y = 0.0
	d = d.normalized() if d.length() > 1.0 else Vector3.RIGHT
	var q := p + d * out + d.cross(Vector3.UP) * side
	return Vector3(q.x, maxf(Game.ground(q), Game.ground(p)) + high, q.z)


# --- In the air ---------------------------------------------------------------------------------------------------------------

## The blades under him before he needs them.
func _racks() -> void:
	_hang(boss._home)
	await _secs(1.0)
	var g := boss._home
	_park(g + Vector3(6.0, 0.0, 26.0))
	eye = g + Vector3(17.0, 0.0, 14.0)
	eye.y = Game.ground(eye) + 2.0
	await _secs(0.5)
	await _take("racks", ["car", "far"])
	eye = Vector3(boss.pos.x + 1.0, Game.ground(boss.pos) + 1.5, boss.pos.z + 1.0)
	fov = 95.0
	await _take("racks", ["near"])
	boss._do("beam", 7.6, 0.8, PackedVector3Array(), 0.0, 1.0)          # His eye open: do they get in each other's way?
	await _secs(1.5)
	await _take("racks", ["near"])
	fov = 50.0
	eye = g + Vector3(24.0, 0.0, 4.0)
	eye.y = boss.pos.y - 9.0
	await _take("racks", ["far"])
	boss._do("cruise", 1.0, 0.0)


func _open_place(far: float) -> Vector3:
	for a in 24:
		for r: float in [far, far + 8.0, far - 8.0]:
			var p := boss.pos + Vector3(cos(a * 0.9), 0.0, sin(a * 0.9)) * r
			if data.inside(p.x, p.z, 30.0) and Game.arena.map.flow.can_stand(p.x, p.z) and boss.pilot._flat(Vector2(p.x, p.z), 11.0, 1.4):
				return data.on_ground(p.x, p.z)
	return data.on_ground(boss.pos.x + far, boss.pos.z)


## The gas bill: leaving, hanging over somebody, coming down, hitting.
func _gas(name_ := "gas", p := Vector3.INF) -> void:
	_hang(boss._home)
	await _secs(1.0)
	if p == Vector3.INF:
		p = _open_place(48.0)
	_park(p, atan2(-(boss.pos.x - p.x), -(boss.pos.z - p.z)))
	await _secs(0.6)
	eye = _seen_from(p, 20.0, 24.0, 7.0)
	boss.go("gas", me)
	var m := boss.move
	var chimney := boss._xf * Landlord.CHIMNEY
	for u: float in [0.25, 0.8, 1.4]:
		await _until(m.t0 + u)
		at = chimney + Vector3.UP * 4.0
		fov = 50.0
		await _take(name_ + "_leaves", ["car", "far"])
	at = p + Vector3.UP * 11.0
	fov = 62.0
	await _until(m.t0 + 2.3)
	await _take(name_ + "_hangs", ["car", "far"])
	for u: float in [-0.75, -0.45, -0.2, -0.06, 0.05, 0.16, 0.35]:
		at = p + Vector3.UP * (9.0 if u < -0.3 else 4.0)
		await _until(m.t0 + GasBill.FIRST + u)
		await _take(name_ + "_dives", ["car", "far"])
	at = p + Vector3.UP * 5.0
	await _until(m.t0 + GasBill.FIRST + GasBill.EVERY * 2.0 - 0.3)
	await _take(name_ + "_dives", ["far"])
	await _secs(2.5)


## Under something solid they go off up there.
func _roof() -> void:
	_hang(boss._home)
	await _secs(1.0)
	var q := PhysicsRayQueryParameters3D.new()
	q.collision_mask = 1
	for i in 4000:
		var p := Vector3(randf_range(-150, 150), 0.0, randf_range(-150, 150))
		if not data.inside(p.x, p.z, 30.0) or not Game.arena.map.flow.can_stand(p.x, p.z) or Vector2(p.x - boss.pos.x, p.z - boss.pos.z).length() > 90.0:
			continue
		q.from = data.on_ground(p.x, p.z) + Vector3.UP * 2.0
		q.to = q.from + Vector3.UP * 14.0
		if not me.get_world_3d().direct_space_state.intersect_ray(q).is_empty():
			await _gas("roof", data.on_ground(p.x, p.z))
			return
	print("  roof: there is none")


## Somewhere with something to hide behind: puts him there, and says [where one is seen, where one is not].
func _hide_near(far: float) -> Array[Vector3]:
	_hang(boss._home)
	await _secs(1.0)
	for i in 600:
		var p := Vector3(randf_range(-150, 150), 0.0, randf_range(-150, 150))
		if not data.inside(p.x, p.z, 40.0) or not Game.arena.map.flow.can_stand(p.x, p.z) or data.is_blocked(p.x, p.z) or not boss.pilot._flat(Vector2(p.x, p.z), 6.0, 1.2):
			continue
		p = data.on_ground(p.x, p.z)
		var him := p + Vector3(far, 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
		if not data.inside(him.x, him.z, 50.0):
			continue
		var from := Vector3(him.x, boss.pilot.hover(him.x, him.z) + LandlordBody.EYE_LOW.y - 0.6, him.z)
		if boss._eyes.blocked(from, p + Vector3.UP * 1.1):
			continue
		_park(p)
		await get_tree().physics_frame
		var spot := boss._eyes.shelter(from, me)
		if spot == Vector3.INF or spot.distance_to(p) < 7.0 or spot.distance_to(p) > 17.0:
			continue
		_hang(him, atan2(-(p.x - him.x), -(p.z - him.z)))
		# He settles at another height than the one he was hung up at, and his eye with him.
		await _secs(3.0)
		var real := boss._xf * (LandlordBody.EYE_LOW + Vector3.DOWN * 0.6)
		_park(p)
		await get_tree().physics_frame
		spot = boss._eyes.shelter(real, me)
		if spot == Vector3.INF or spot.distance_to(p) < 7.0 or spot.distance_to(p) > 17.0 or boss._eyes.blocked(real, p + Vector3.UP * 0.8):
			continue
		me.place(Transform3D(Basis(Vector3.UP, atan2(-(spot.x - p.x), -(spot.z - p.z))), p + Vector3.UP * 0.5), Vector3.ZERO)
		await _secs(0.8)
		return [p, spot] as Array[Vector3]
	print("  nowhere to hide?")
	return [me.global_position, me.global_position] as Array[Vector3]


## No pictures: is the shadow one sees the shadow that counts? From many places in the air, for many on the ground: does a wall keep his
## eye off (what the game asks) and does something that throws a shadow stand in the light (what one sees)? Works with --headless.
func _truth() -> void:
	# He stops up to 2 m short of the place he looks from; how much higher or lower is he there than was reckoned with?
	var off := 0
	for n in 4000:
		var w := Vector2(randf_range(-120, 120), randf_range(-120, 120))
		var w2 := w + Vector2.from_angle(randf() * TAU) * randf_range(0.0, 2.0)
		if absf(boss.pilot.hover(w.x, w.y) - boss.pilot.hover(w2.x, w2.y)) > 1.0:
			off += 1
	print("  truth: %.1f %% of the places he looks from are more than 1 m higher or lower than what the hiding place was chosen for" % (off / 40.0))
	var casts: Array[Array] = []           # [triangles, where, its box, what it is]
	for g: MeshInstance3D in Game.arena.map.find_children("*", "MeshInstance3D", true, false):
		if g.mesh == null or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or not g.is_visible_in_tree() or not g.layers & Inspection.SOLID:
			continue
		var box := g.global_transform * g.get_aabb()
		if box.size.length() < 220.0:
			casts.append([g.mesh.generate_triangle_mesh(), g.global_transform.affine_inverse(), box, str(g.get_parent().name)])
	var q := PhysicsRayQueryParameters3D.new()
	q.collision_mask = Inspection.SOLID
	var space := me.get_world_3d().direct_space_state
	var all := 0
	var both := 0
	var only_counts: Dictionary[String, int] = {}
	var only_drawn: Dictionary[String, int] = {}
	var ground := 0
	for n in 60:
		var p := Vector2(randf_range(-150, 150), randf_range(-150, 150))
		var h := p + Vector2.from_angle(randf() * TAU) * randf_range(38.0, 75.0)
		if not data.inside(p.x, p.y, 30.0) or not data.inside(h.x, h.y, 50.0):
			continue
		var from := Vector3(h.x, boss.pilot.hover(h.x, h.y) + LandlordBody.EYE_LOW.y - 0.6, h.y)
		for k in 150:
			var at2 := p + Vector2.from_angle(randf() * TAU) * 22.0 * sqrt(randf())
			if not Game.arena.map.flow.can_stand(at2.x, at2.y) or data.is_blocked(at2.x, at2.y):
				continue
			var to := Vector3(at2.x, data.height(at2.x, at2.y) + 0.65, at2.y)
			q.from = from
			q.to = to
			var hit := space.intersect_ray(q)
			var by := ""
			for c in casts:
				if (c[2] as AABB).intersects_segment(from, to) and not (c[0] as TriangleMesh).intersect_segment((c[1] as Transform3D) * from, (c[1] as Transform3D) * to).is_empty():
					by = c[3]
					break
			all += 1
			if hit and by:
				both += 1
			elif hit:
				var what := hit["collider"] as Node
				var id := str(what.get_meta("structure", what.name))
				if "Ground" in id or "Terrain" in id or "ground" in id:
					ground += 1
				else:
					only_counts[id] = int(only_counts.get(id, 0)) + 1
			elif by:
				only_drawn[by] = int(only_drawn.get(by, 0)) + 1
		await get_tree().process_frame
	print("TRUTH %d places: %d hidden and dark, %d behind a hill, hidden but lit %s, dark but not hidden %s" % [all, both, ground, only_counts, only_drawn])


func _look_at_them(c: Car, hide := Vector3.INF) -> Boss.Move:
	var who := boss._eyes.plan(boss._xf * (LandlordBody.EYE_LOW + Vector3.DOWN * 0.6), [c], 1)
	if who.is_empty() and hide != Vector3.INF:
		who = PackedVector3Array([Vector3(c.slot, Inspection.CHARGE, 0.0), hide])
	boss._post = Vector2(boss.pos.x, boss.pos.z)               # That is where he stays while he looks.
	boss._do("inspect", Inspection.DARK + Inspection.CHARGE + Inspection.AFTER, 0.3, who, Inspection.DARK, 1.0)
	return boss.move


## Somebody stays where he can see them.
func _seen() -> void:
	await _inspected("seen", false)


## Somebody gets behind something.
func _hidden() -> void:
	await _inspected("hidden", true)


func _inspected(name_: String, hides: bool) -> void:
	var p := await _hide_near(52.0)
	var m := _look_at_them(me, p[1])
	var shot := Inspection.shot_at(m)
	var mid := (p[0] + p[1]) * 0.5
	print("  %s: %.1f m from the light into the dark" % [name_, p[0].distance_to(p[1])])
	eye = _seen_from(mid, 24.0, 20.0, 13.0)
	fov = 66.0
	if hides:
		_park(p[1], me.global_rotation.y)
	for u: float in [0.9, m.num + 0.25, m.num + 1.2, shot - 1.0, shot - 0.25, shot + 0.04, shot + 0.16, shot + 0.5, shot + 1.3]:
		await _until(m.t0 + u)
		at = (boss.pos * 0.35 + mid * 0.65) if u < m.num + 0.5 else mid + Vector3.UP * 2.0
		await _take(name_, ["car", "far"])
	at = boss.pos + Vector3.DOWN * 6.0
	await _take(name_, ["car"])
	# Once more, over the whole of it: this is what the fight is remembered by.
	await _until(m.t0 + m.secs + 0.5)
	_fresh()
	_park(p[1] if hides else p[0], me.global_rotation.y)
	await _secs(0.5)
	m = _look_at_them(me, p[1])
	eye = _seen_from(mid, 46.0, -30.0, 26.0)
	at = mid.lerp(boss.pos, 0.3)
	fov = 70.0
	await _until(m.t0 + Inspection.shot_at(m) - 1.6)
	await _take(name_ + "_wide", ["far"])
	eye = _seen_from(mid, 12.0, 9.0, 3.2)
	at = mid.lerp(boss.pos, 0.2)
	await _take(name_ + "_low", ["far"])
	await _until(m.t0 + m.secs + 0.5)


var _without := 0                      ## 1: everything as it is, only the red light and the green paint are off. 2: only its shadows are.

## What the red light with its shadows and the paint costs: by turns a few pictures with and a few without, at 1080p and as many dots as
## 1440p has. One light, and the three there are with six people (--people=3), on cars 30 m from each other.
func _cost() -> void:
	var p := await _hide_near(52.0)
	_park(p[1], me.global_rotation.y)
	var side := (p[1] - boss.pos).cross(Vector3.UP).normalized() * 30.0
	var all := PackedVector3Array()
	for o: Car in Game.cars.all.values():
		if o != me:
			_park(p[1] + side, me.global_rotation.y, o)
			side = -side
		all.append_array([Vector3(o.slot, Inspection.CHARGE, 0.0), p[1]])
	await _secs(0.4)
	_look_at_them(me, p[1])
	var asks: Array[Array] = [[], []]
	for i in 400:
		var t := Time.get_ticks_usec()
		boss._eyes._shade.look(boss._xf * LandlordBody.EYE_LOW, me.global_position, 0.65, float(i % 2), 0.5, 1.0, 1.0 / 60.0)
		asks[i % 2].append((Time.get_ticks_usec() - t) / 1000.0)
	for a: Array in asks:
		a.sort()
	print("  cost: processor, at 60 pictures a second: asking where it is dark %.3f ms, and with the drawing %.3f ms" % [asks[0][100], asks[1][100]])
	var vp := get_viewport()
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	var was := vp.scaling_3d_scale
	for lights: int in [1, all.size() / 2]:
		for big: float in [1.0, 4.0 / 3.0]:
			vp.scaling_3d_scale = big
			_fresh()
			boss._do("inspect", Inspection.DARK + Inspection.CHARGE + Inspection.AFTER, 0.3, _look_at_them(me, p[1]).pts if lights == 1 else all, Inspection.DARK, 1.0)
			var m := boss.move
			await _until(m.t0 + m.num + 0.3)
			var took: Array[Array] = [[], [], []]
			for n in 24:
				_without = n % 3
				for i in 9:
					await get_tree().process_frame
					if i > 4:
						took[n % 3].append(RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid()))
			_without = 0
			for l in boss._eyes._lamps:
				l.shadow_enabled = true
			for a: Array in took:
				a.sort()
			# The card belongs to others as well. The quickest tell what it costs when nobody else is on it.
			var mid := took.map(func(a: Array) -> float: return a[a.size() / 8])
			print("  cost: %d light(s), %d x %d: %.2f ms with, %.2f ms without, so %.2f ms; without shadows %.2f ms" % [lights, vp.get_visible_rect().size.x * big, vp.get_visible_rect().size.y * big, mid[0], mid[1], mid[0] - mid[1], mid[2] - mid[1]])
			await _until(m.t0 + m.secs + 0.3)
	vp.scaling_3d_scale = was


## Somebody else is meant, and I am standing by.
func _others() -> void:
	var p := await _hide_near(52.0)
	var c: Car = null
	for o: Car in Game.cars.all.values():
		if o != me:
			c = o
	if c == null:
		print("  others: needs --people=2")
		return
	_park(p[0], me.global_rotation.y, c)
	var back := _seen_from(p[0], 15.0, 8.0, 0.0)
	_park(back)
	await _secs(0.5)
	var m := _look_at_them(c, p[1])
	at = p[0].lerp(boss.pos, 0.25)
	for u: float in [m.num + 0.3, m.num + 1.6, Inspection.shot_at(m) - 0.3, Inspection.shot_at(m) + 0.05, Inspection.shot_at(m) + 0.3]:
		await _until(m.t0 + u)
		await _take("others", ["car"])
	await _until(m.t0 + m.secs + 0.5)


## The shot into what one is hiding behind, from beside it.
func _wall() -> void:
	var p := await _hide_near(52.0)
	_park(p[1], me.global_rotation.y)
	await _secs(0.4)
	var m := _look_at_them(me, p[1])
	var shot := Inspection.shot_at(m)
	eye = _seen_from(p[1], -2.0, 17.0, 4.0)
	at = p[1].lerp(boss.pos, 0.07)
	fov = 60.0
	for u: float in [shot - 1.5, shot - 0.15, shot + 0.02, shot + 0.10, shot + 0.25, shot + 0.6, shot + 1.2]:
		await _until(m.t0 + u)
		await _take("wall", ["far"])
	await _until(m.t0 + m.secs + 0.5)


# --- On the ground ------------------------------------------------------------------------------------------------------------

func _lie_down() -> void:
	if boss.down:
		if boss.move.kind == "mow":
			while boss.move.kind == "mow":
				await _secs(0.2)
		if boss.move.kind == "dizzy":
			await _until(boss.move.t0 + Mower.DOWN + 1.5)
		boss._free = INF
		return
	_hang(boss._home)
	await _secs(0.5)
	boss._come_down()
	while boss.move.kind != "fall":
		boss._free = INF
		await _secs(0.2)
		if boss.move.kind == "glide" and Net.now() > boss.move.t0 + boss.move.secs:
			boss._come_down()
	boss._free = INF
	await _until(boss.move.t0 + Landlord.DROP + Landlord.WOBBLE + 0.8)


## Getting up: out of the racks, and off.
func _mow() -> void:
	await _lie_down()
	var g := boss.pos
	g.y = 0.0
	var side := Vector3(sin(1.1), 0.0, cos(1.1))
	_park(g + side * 46.0, 1.1)
	eye = g + Vector3(side.z, 0.0, -side.x) * 50.0
	eye.y = Game.ground(eye) + 9.0
	await _secs(0.5)
	boss.go("mow", me)
	var t0 := boss.move.t0
	for u: float in [0.1, 0.45, 0.75, 1.0, 1.25, 1.5, 1.9]:
		await _until(t0 + u)
		at = boss.pos + Vector3.DOWN * 4.0
		await _take("mow", ["car", "far"])


## On his way, as one sees him coming, and from above with the carpet.
func _runs() -> void:
	if boss.move.kind != "mow":
		await _lie_down()
		boss.go("mow", me)
	await _until(boss.move.t0 + Mower.UP + 1.0)
	for i in int(App.opt("shots", "7")):
		if boss.move.kind != "mow":
			break
		# In front of him and off to one side, where somebody is who has just got out of the way.
		var t := Net.now() + 1.15
		var q := boss._mow.way.place(t)
		var go := TopWay.toward(boss._mow.way.on(t).heading(t))
		var n := go.orthogonal() * (1.0 if i % 2 == 0 else -1.0)
		var p := q + n * 31.0
		if not data.inside(p.x, p.y, 8.0):
			p = q - n * 31.0
		var to := boss.pos - Vector3(p.x, 0.0, p.y)
		_park(Vector3(p.x, 0.0, p.y), atan2(-to.x, -to.z))
		await _secs(0.35)
		at = boss.pos + Vector3.DOWN * 5.0
		await _take("runs", ["car"])
		await _secs(0.35)
		at = boss.pos + Vector3.DOWN * 5.0
		eye = Vector3(p.x, Game.ground(Vector3(p.x, 0.0, p.y)) + 17.0, p.y) + Vector3(n.x, 0.0, n.y) * signf((p - q).dot(n)) * 16.0
		await _take("runs", ["car", "far"])
		await _secs(0.9)


## Somebody stands behind something tall, and he runs into it.
func _lured() -> void:
	for i in 4:
		if await _lure():
			return
		await _secs(1.0)
	print("  lured: he did not run into anything")


func _lure() -> bool:
	if boss.move.kind != "mow":
		await _lie_down()
		boss.go("mow", me)
	var t := Net.now() + 1.15
	for i in 1200:
		await get_tree().process_frame
		if boss.move.kind != "mow":
			break
		if i % 90 == 0:
			t = Net.now() + 1.2
			var q := boss._mow.way.place(t)
			var best := Vector2.ZERO
			for k in 200:
				var p := q + Vector2.from_angle(randf() * TAU) * randf_range(20.0, 70.0)
				if data.inside(p.x, p.y, 20.0) and boss.pilot.top_at(p.x, p.y) > data.height(p.x, p.y) + 6.0:
					best = p + (p - q).normalized() * 9.0
					if Game.arena.map.flow.can_stand(best.x, best.y):
						break
			if best != Vector2.ZERO:
				_park(Vector3(best.x, 0.0, best.y))
		var hit: TopWay.Piece = null
		for w in boss._mow.way.pieces:
			if w.hit != Vector2.ZERO and w.t0 > Net.now() + 0.05:
				hit = w
		if hit:
			var wall := Vector3(hit.at.x - hit.hit.x * 17.0, 0.0, hit.at.y - hit.hit.y * 17.0)
			wall.y = Game.ground(wall)
			var s := Vector3(hit.hit.y, 0.0, -hit.hit.x)
			if not data.inside(wall.x + s.x * 46.0, wall.z + s.z * 46.0, 6.0):
				s = -s
			eye = wall + s * 34.0 + Vector3(hit.hit.x, 0.0, hit.hit.y) * 20.0
			eye.y = Game.ground(eye) + 5.0
			at = wall + Vector3.UP * 6.0 + Vector3(hit.hit.x, 0.0, hit.hit.y) * 9.0
			fov = 66.0
			cam = "far"
			for u: float in [-0.25, 0.05, 0.15, 0.3, 0.5]:
				await _until(hit.t0 + u)
				await _take("lured", ["far"])
			return true
	return false


func _dizzy() -> void:
	if boss.move.kind not in ["mow", "dizzy"]:
		await _lie_down()
		boss.go("mow", me)
	while boss.move.kind == "mow":
		await get_tree().process_frame
	var m := boss.move
	boss._free = INF
	var g := m.at
	var to := Rim.toward(m.yaw1)
	var s := to.cross(Vector3.UP)
	# The high side, with his eye in it, is the other one than where he leans.
	_park(g - to * 44.0 + s * 8.0, atan2(to.x, to.z) + PI)
	eye = g + s * 52.0 - to * 16.0
	eye.y = Game.ground(eye) + 10.0
	for u: float in [0.3, 0.8, 1.2, 1.5, 1.66, 1.9, 2.6, 4.0]:
		await _until(m.t0 + u)
		at = g + Vector3.UP * 7.0
		await _take("dizzy", ["car", "far"])
	eye = g - to * 27.0 + s * 9.0
	eye.y = Game.ground(eye) + 3.0
	at = g + Vector3.UP * 7.0
	await _take("dizzy_close", ["far"])


## One of them comes off and runs along the ground.
func _loose() -> void:
	health = 0.15
	boss.hp = boss.max_hp * health
	await _lie_down()
	_park(boss.pos + Vector3(40.0, 0.0, 0.0))
	boss.go("mow", me)
	while boss._mow.runaways.is_empty() and boss.move.kind == "mow":
		await get_tree().process_frame
	for n in 2:
		while boss._mow.runaways.is_empty() and boss.move.kind == "mow":
			await get_tree().process_frame
		if boss._mow.runaways.is_empty():
			return
		var r := boss._mow.runaways[boss._mow.runaways.size() - 1]
		var w := TopWay.toward(r.yaw)
		var s := w.orthogonal()
		var q := r.from + w * 46.0 + s * 9.0
		_park(Vector3(q.x, 0.0, q.y), r.yaw + PI)
		for u: float in [-0.5, -0.25, 0.02, 0.35, 0.7, 1.0]:
			await _until(r.t0 + u)
			if r not in boss._mow.runaways:
				break
			var p := r.place(Net.now())
			at = Vector3(p.x, Game.ground(Vector3(p.x, 0.0, p.y)) + 1.0, p.y)
			eye = at + Vector3(s.x, 0.0, s.y) * 17.0 + Vector3(w.x, 0.0, w.y) * 12.0
			eye.y = Game.ground(eye) + 3.5
			await _take("loose", ["car", "far"])
		await _secs(0.5)


# --- What was there before ----------------------------------------------------------------------------------------------------

func _old(k: String) -> void:
	var secs := 0.0
	match k:
		"cruise":
			boss._do("cruise", 5.0, 0.0)
		"lurch":
			boss.tell("plate", [0, Vector3.UP])
			boss.broke(boss.parts[0])
		"fall":
			boss._come_down()
			while boss.move.kind != "fall":
				await _until(boss.move.t0 + boss.move.secs)
				boss._come_down()
		"die":
			boss.hp = 0.0
			boss._check()
			secs = boss.bury_secs()
		_:
			boss.go(k, me)
	var m := boss.move
	if secs == 0.0:
		secs = m.secs / m.tempo + 0.3
	boss._free = INF
	var n := int(App.opt("shots", "8"))
	for i in n:
		await _until(m.t0 + secs * (i + 0.5) / n)
		var mid: Vector3 = m.pts[1] + Vector3.UP * 8.0 if m.kind == "fall" else boss.pos
		var a := float(App.opt("side", "0.7"))
		eye = mid + Vector3(sin(a), 0.0, cos(a)) * float(App.opt("dist", "52"))
		eye.y = Game.ground(eye) + float(App.opt("height", "10"))
		at = mid + Vector3.DOWN * (2.0 if m.kind == "fall" else 6.0)
		fov = float(App.opt("fov", "62"))
		await _take(k, ["far"])
	await _until(m.t0 + secs + 0.2)
