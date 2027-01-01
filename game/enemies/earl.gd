class_name Earl
extends Boss
## Big Earl. Seventeen metres of fibreglass cowboy, and something is living in him. He stands on his plinth for the whole
## act; then he does not.

const DIR := "res://assets/characters/"
const ID := "big_earl"
const SCALE := 9.4
const TALL := 17.0
const PLINTH := 1.2
const LEAD := 0.07                     ## Seconds between deciding and starting, so that the message gets there first.
const FALLS_AT := 0.36                 ## Below this his shins give up, if nobody has shot them away before.
const SCUTTLE := 1.55                  ## How much faster than recorded he crawls.
const ROPE := 21.0
## Out of his six-shooter at one go, by people. They are all meant for somebody. Nobody has ever counted them in front of him.
const SHOTS: Array[int] = [4, 5, 6, 7, 8, 9, 10, 11]
const SHOT_EVERY := 0.86               ## So long between two of them for somebody alone, and less the more of them he has.
const SLUG := 0.16                     ## Seconds his bullet takes. It is the size of a dustbin.
const SEEN := 0.62                     ## For so long there is a ring where it will come down. Enough to do something about it.
const HAT_SECS := 2.9

## Seconds before he may do the same thing again.
const REST: Dictionary[String, float] = {"stomp": 4.5, "punch": 8.0, "kick": 6.0, "gun": 17.0, "lasso": 20.0, "flick": 13.0, "hat": 12.0, "laugh": 34.0, "slam_l": 0.0, "slam_r": 0.0, "crawl": 0.0}
## Clip each move needs, so that he never tries something he has no picture for.
const NEEDS: Dictionary[String, String] = {"stomp": "stomp", "punch": "ground_punch", "kick": "sweep_kick", "gun": "gun_shoot", "lasso": "lasso_low", "flick": "flick", "hat": "throw", "laugh": "laugh",
	"slam_l": "crawl_slam_l", "slam_r": "crawl_slam_r", "crawl": "crawl", "fall": "kneel_fall", "stagger": "stagger"}
const PLATES: Array[String] = ["hat", "face", "shoulder_l", "shoulder_r", "chest", "back", "belly", "forearm_l", "forearm_r", "thigh_l", "thigh_r", "shin_l", "shin_r"]
## What stays on for good. Hitting it helps, but not much.
const REST_OF_HIM: Array[String] = ["foot_l", "foot_r", "hand_l", "hand_r", "upper_arm_l", "upper_arm_r", "hips"]

class Aim:
	var fire := 0.0
	var at := Vector3.ZERO
	var slot := -1
	var warned := false
	var tip := Vector3.ZERO            ## Where the barrel was when it went off.
	var last := Vector3.ZERO

var body: BodyModel
var down := false                      ## On his hands and knees, for good.
var _clock := 0.0
var _start := Vector3.ZERO             ## In front of the plinth.
var _home := Vector3.ZERO
var _home_yaw := 0.0
var _path := PackedVector3Array()
var _run := PackedFloat32Array()       ## Distance along the path at each point.
var _resting := false                  ## The clip of this move is over.
var _grid := AStarGrid2D.new()
var _ready_at: Dictionary[String, float] = {}
var _last := ""
var _walks := 0
var _combo := 0
var _aims: Array[Aim] = []
var _next_shot := 0.0
var _fired := 0
var _rounds := 6
var _up: Array[bool] = [false, false]
var _stare := 0.0                      ## How much his head follows somebody...
var _look := Vector3.ZERO              ## ...and where they are.
var _look_now := Vector3.ZERO
var _arm := 0.0                        ## How much the right arm follows the target of the gun.
var _hat: MeshInstance3D
var _hat_t0 := -1.0
var _hat_dir := 0.0
var _hat_far := 30.0
var _hat_rest: Dictionary[int, float] = {}
var _butt: MeshInstance3D              ## The cigarette in the air.
var _butt_t0 := 0.0
var _butt_secs := 1.0
var _butt_from := Vector3.ZERO
var _butt_to := Vector3.ZERO
var _smokes := 0.0                     ## Until he has lit another one.
var _rope: MeshInstance3D
var _rope_mesh := ImmediateMesh.new()
var _rope_was := 0.0
var _rope_rest: Dictionary[int, float] = {}
var _puff := 0.0
var _shed := 0.0
var _speed := 6.5
var _crawls := 4.0
var _tip := Vector3.ZERO               ## The end of the barrel, as seen from the bone of the gun.
var _creep := 0.0                      ## While nobody is watching.
var _creep_wave := 0


static func exists() -> bool:
	return BodyModel.exists(DIR, ID)


func _ready() -> void:
	title = "Big Earl"
	body = BodyModel.make(DIR, ID)
	add_child(body)
	body.scale = Vector3.ONE * SCALE
	var data := Game.arena.map.data
	for s: Dictionary in data.layout["structures"]:
		if str(s["id"]) == "earl_plinth":
			_home = Vector3(float(s["x"]), 0.0, float(s["z"]))
			_home_yaw = deg_to_rad(float(s["yaw"]))
	_home.y = data.height(_home.x, _home.z) + PLINTH
	_start = _home + Vector3(-sin(_home_yaw), 0, -cos(_home_yaw)) * 11.0
	_start.y = data.height(_start.x, _start.z)
	pos = _home
	yaw = _home_yaw
	_make_parts()
	_make_rope()
	_make_grid(data)
	var stride := float(body.clip_info("walk").get("metres_per_cycle", 1.2)) * SCALE
	_speed = clampf(stride / maxf(body.secs("walk"), 0.1), 4.0, 9.0)
	_crawls = float(body.clip_info("crawl").get("metres_per_cycle", 0.5)) * SCALE / maxf(body.secs("crawl"), 0.1) * SCUTTLE
	_tip = body.mark("muzzle")
	body.pose("statue")
	body.advance(0.0)
	_place()
	_follow()


func _make_parts() -> void:
	for n in PLATES:
		var mi: MeshInstance3D = body.meshes.get("plate_" + n)
		if mi == null:
			push_warning("Earl has no plate_%s" % n)
			continue
		var b := body.owner_of(mi)
		var c := body.fit(mi, b)
		if c.is_empty():
			continue
		add_part(n, b, c[0], c[1], float(c[2]) * SCALE, true, mi)
	var rest: MeshInstance3D = body.meshes.get("shell_body")
	for n in REST_OF_HIM:
		var b := body.bone(n)
		if rest == null or b < 0:
			continue
		var c := body.fit(rest, b)
		if not c.is_empty():
			add_part(n, b, c[0], c[1], float(c[2]) * SCALE, false)


func bone_at(b: int) -> Transform3D:
	return body.at(b)


func _cast_at(p: Part) -> Transform3D:
	return body.loose_at(p.mesh, p.bone)


func middle() -> Vector3:
	return body.spot("spine")


func figure() -> Node3D:
	var f := body.duplicate(0) as Node3D
	f.transform = transform * body.transform
	var out := Node3D.new()
	out.name = "Figure"
	out.add_child(f)
	for l in _loose:
		var piece := l.node.duplicate(0) as MeshInstance3D
		piece.top_level = false
		piece.transform = l.node.global_transform
		out.add_child(piece)
	return out


func toughness() -> float:
	return 27000.0


func plate_share(p: Part) -> float:
	return {"hat": 0.04, "face": 0.05, "chest": 0.07, "back": 0.07, "belly": 0.06, "shin_l": 0.045, "shin_r": 0.045}.get(p.id, 0.04)


func _part(id: String) -> Part:
	for p in parts:
		if p.id == id:
			return p
	return null


# --- Finding his way ----------------------------------------------------------------------------------------------------------

## Four-metre squares he fits into. He steps over things people have to walk round.
func _make_grid(data: MapData) -> void:
	_grid.region = Rect2i(0, 0, Flow.G, Flow.G)
	_grid.cell_size = Vector2(Flow.CELL, Flow.CELL)
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grid.update()
	var f := Game.horde.flow
	for z in Flow.G:
		for x in Flow.G:
			var i := z * Flow.G + x
			var c := Flow.centre(i)
			var bad := 0
			var lo := f.hts[i]
			var hi := lo
			for oz in range(-1, 2):
				for ox in range(-1, 2):
					var nx := x + ox
					var nz := z + oz
					if nx < 0 or nz < 0 or nx >= Flow.G or nz >= Flow.G:
						bad += 9
						continue
					var j := nz * Flow.G + nx
					bad += 1 - f.walk[j]
					lo = minf(lo, f.hts[j])
					hi = maxf(hi, f.hts[j])
			if bad > 2 or f.walk[i] == 0 or hi - lo > 6.0 or not data.inside(c.x, c.y, 26.0):
				_grid.set_point_solid(Vector2i(x, z), true)
	# He is too tall for the motorway.
	for d: Dictionary in data.layout.get("decks", []):
		for p: Array in d["pts"]:
			if float(p[1]) - Decks.DEEP - data.height(p[0], p[2]) > TALL + 0.5:
				continue
			var r := ceili((Decks.HALF + 3.0) / Flow.CELL)
			var at := Vector2i(int((float(p[0]) + 224.0) / Flow.CELL), int((float(p[2]) + 224.0) / Flow.CELL))
			for oz in range(-r, r + 1):
				for ox in range(-r, r + 1):
					var q := at + Vector2i(ox, oz)
					if _grid.is_in_boundsv(q) and Flow.centre(q.y * Flow.G + q.x).distance_to(Vector2(p[0], p[2])) < Decks.HALF + 3.0:
						_grid.set_point_solid(q, true)


func _cell(p: Vector3) -> Vector2i:
	var c := Vector2i(clampi(int((p.x + 224.0) / Flow.CELL), 0, Flow.G - 1), clampi(int((p.z + 224.0) / Flow.CELL), 0, Flow.G - 1))
	if not _grid.is_point_solid(c):
		return c
	for r in range(1, 14):
		var best := Vector2i(-1, -1)
		var bd := 1e9
		for z in range(-r, r + 1):
			for x in range(-r, r + 1):
				if maxi(absi(x), absi(z)) != r:
					continue
				var q := c + Vector2i(x, z)
				if not _grid.is_in_boundsv(q) or _grid.is_point_solid(q):
					continue
				var d := Vector2(q).distance_squared_to(Vector2((p.x + 224.0) / Flow.CELL - 0.5, (p.z + 224.0) / Flow.CELL - 0.5))
				if d < bd:
					bd = d
					best = q
		if best.x >= 0:
			return best
	return c


## The way to somewhere, rounded off and cut short. Empty when he is as close as he can get.
func _way(to: Vector3, stop_short: float, at_most: float) -> PackedVector3Array:
	var ids := _grid.get_id_path(_cell(pos), _cell(to), true)
	var out := PackedVector3Array()
	if ids.size() < 2:
		return out
	var raw := PackedVector2Array([Vector2(pos.x, pos.z)])
	for i in range(1, ids.size()):
		raw.append(Flow.centre(ids[i].y * Flow.G + ids[i].x))
	# Corner cutting, twice: he turns like a lorry.
	for k in 2:
		var s := PackedVector2Array([raw[0]])
		for i in raw.size() - 1:
			s.append(raw[i].lerp(raw[i + 1], 0.25))
			s.append(raw[i].lerp(raw[i + 1], 0.75))
		s.append(raw[raw.size() - 1])
		raw = s
	var total := 0.0
	for i in raw.size() - 1:
		total += raw[i].distance_to(raw[i + 1])
	var want := minf(total - stop_short, at_most)
	if want < 3.0:
		return out
	var run := 0.0
	out.append(Vector3(raw[0].x, 0, raw[0].y))
	for i in raw.size() - 1:
		var d := raw[i].distance_to(raw[i + 1])
		if d < 0.01:
			continue
		if run + d >= want:
			var e := raw[i].lerp(raw[i + 1], (want - run) / d)
			out.append(Vector3(e.x, 0, e.y))
			break
		run += d
		out.append(Vector3(raw[i + 1].x, 0, raw[i + 1].y))
	return out


func _footing(x: float, z: float) -> float:
	var d := Game.arena.map.data
	var h := d.height(x, z)
	return (h * 2.0 + d.height(x + 2.2, z) + d.height(x - 2.2, z) + d.height(x, z + 2.2) + d.height(x, z - 2.2)) / 6.0


# --- The entrance -------------------------------------------------------------------------------------------------------------

const STILL := 1.1                     ## Seconds of nothing at all.
const OFF := 1.9                       ## Stepping down from the plinth.

func _woken() -> float:
	return STILL + body.secs("wake")


func wake_secs() -> float:
	return _woken() + OFF + 2.7


func name_at() -> float:
	return _woken() + OFF + 0.35


func wake(t0: float) -> void:
	super(t0)
	for p in parts:
		p.solid.collision_layer = SOLID
	Game.cam.locked = true


func _rise(t: float, dt: float) -> void:
	_t = t
	var w := _woken()
	if beat(0.0):
		body.pose("statue")
		Sfx.at("servo_twitch", body.spot("head"), 2.0, 0.4)
	if beat(0.35):
		Sfx.dale("boss1_intro", 3, 0.0)
	if beat(STILL):
		body.play("wake", 0.0)
		Sfx.at("giant_groan", body.spot("chest"), 4.0, 0.8)
	for k in 6:
		if beat(STILL + 0.25 + k * 0.5):
			_crumble(0.35 + k * 0.1)
	if t < w:
		pos = _home
	elif t < w + OFF:
		if beat(w):
			body.play("walk", 0.3, body.secs("walk") / OFF)
		var k := (t - w) / OFF
		k = k * k * (3.0 - 2.0 * k) * 0.4 + k * 0.6
		var p := _home.lerp(_start, k)
		var rim := smoothstep(4.0, 6.5, _home.distance_to(Vector3(p.x, _home.y, p.z)))
		p.y = lerpf(_home.y, _footing(p.x, p.z), rim)
		pos = p
	else:
		pos = _start
		if beat(w + OFF):
			body.play("laugh", 0.25)
			Sfx.at("giant_laugh", body.spot("head"), 6.0)
		if beat(name_at()):
			Sfx.ui("boss_intro_sting")
			Game.cam.shake(0.5)
		if beat(w + OFF + body.secs("laugh")):
			body.play("idle", 0.4)
	if t < w:
		_shed -= dt
		if _shed <= 0.0:
			_shed = 0.05
			var p: Part = parts.pick_random()
			Game.vfx.dust(p.foe.show + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * p.r, Vector3.DOWN * 2.0, randf_range(0.6, 1.4), 0.5, 1.0)
	_film(t, dt)


func _crumble(hard: float) -> void:
	for i in 5:
		var p: Part = parts.pick_random()
		Game.vfx.chunks("shell", p.foe.show, Vector3.DOWN * 2.0, 3)
		Game.vfx.dust(p.foe.show, Vector3.DOWN, 1.8, 0.5, 1.2)
	Sfx.at("bone_break", body.spot("chest"), 5.0, 0.45)
	Sfx.at("block_hit", body.spot("shin_l"), 4.0, 0.5)
	Game.cam.shake(hard * 0.6)


## Boots, then the face, then all of him coming down towards you.
func _film(t: float, dt: float) -> void:
	var w := _woken()
	var b := Basis(Vector3.UP, _home_yaw)
	var from: Vector3
	var to: Vector3
	var fov := 42.0
	if t < STILL + 1.1:
		var k := t / (STILL + 1.1)
		from = _home + b * Vector3(3.4 - k * 0.5, -0.2 + k * 0.3, -7.4 + k * 0.4)
		to = _home + b * Vector3(0.0, 1.0 + k * 0.5, 0.0)
		fov = 44.0
	elif t < w:
		var k := (t - STILL - 1.1) / (w - STILL - 1.1)
		var head := body.spot("head")
		from = _home + b * Vector3(-7.0 + k * 1.6, 7.6 + k * 1.4, -12.5 + k * 1.5)
		to = head + Vector3.UP * 0.4
		fov = 40.0 - k * 6.0
	else:
		var k := clampf((t - w) / (wake_secs() - w), 0.0, 1.0)
		from = _start + b * Vector3(7.0 - k * 2.0, 1.1 + k * 0.4, -17.5 - k * 1.5)
		to = pos.lerp(_start, 0.6) + Vector3.UP * (8.6 + k * 0.6)
		fov = 58.0
	from.y = maxf(from.y, Game.ground(from) + 0.5)
	Game.cam.film(from, to, fov, dt)


func fight() -> void:
	super()
	pos = _start
	yaw = _home_yaw
	Game.main.end_scene()
	move = Move.new()
	move.at = pos
	move.yaw0 = yaw
	move.yaw1 = yaw
	move.t0 = Net.now()
	_resting = true
	_stare = 1.0
	body.play("idle", 0.3)


## Before all that: he stands there. Whenever nobody looks, his head has turned a little further.
func _stand(dt: float) -> void:
	var run := Game.run
	if run.phase == Run.P.IDLE or run.act != 0:
		return
	var due := clampi(run.in_act(), 0, 3)
	if due > _creep_wave:
		var cam := Game.cam
		var to := body.spot("head") - cam.global_position
		if to.normalized().dot(-cam.global_basis.z) < 0.35 or to.length() > 170.0:
			_creep_wave = due
			_creep = due / 3.0
			var c := Game.my_car()
			if c:
				_look = c.global_position
				_look_now = _look
	if _creep > 0.0:
		body.pose("statue")
		body.advance(0.0)
		_turn_head(_look_now, _creep)
	_shed -= dt


# --- Thinking (host) ----------------------------------------------------------------------------------------------------------

func _tempo() -> float:
	return 1.0 + 0.32 * (1.0 - share()) + 0.022 * (Net.players.size() - 1)


func _do(kind: String, secs: float, yaw1: float, pause := 0.5, pts := PackedVector3Array(), num := 0.0, tempo := -1.0) -> void:
	var m := Move.new()
	m.kind = kind
	m.tempo = tempo if tempo > 0.0 else _tempo()
	m.t0 = Net.now() + LEAD
	m.secs = secs
	m.at = pos
	m.yaw0 = yaw
	m.yaw1 = yaw + clampf(angle_difference(yaw, yaw1), -PI, PI)
	m.pts = pts
	m.num = num
	_free = m.t0 + secs / m.tempo + pause * lerpf(0.55, 1.0, share()) * breath()
	_ready_at[kind] = _free + float(REST.get(kind, 0.0)) * breath() / m.tempo
	_last = kind
	tell("move", m.pack())


func _offer(bag: Dictionary, kind: String, weight: float, now: float) -> void:
	if kind != _last and float(_ready_at.get(kind, 0.0)) <= now and body.has(NEEDS.get(kind, "")):
		bag[kind] = weight


func think(now: float) -> void:
	if not down and body.has("kneel_fall") and (share() < FALLS_AT or _part("shin_l").broken and _part("shin_r").broken):
		_do("fall", body.secs("kneel_fall") + 0.7, yaw, 0.2, PackedVector3Array(), 0.0, 1.0)
		return
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		if _last != "laugh" and body.has("laugh"):
			_do("laugh", body.secs("laugh"), yaw, 0.2)
		else:
			_free = now + 0.5
			_last = ""
		return
	var near_ := 0
	var close: Car = cars[0]
	var cd := 1e9
	for c in cars:
		var d := Vector2(c.global_position.x - pos.x, c.global_position.z - pos.z).length()
		if d < 15.0:
			near_ += 1
		if d < cd:
			cd = d
			close = c
	# Usually whoever is closest. Now and then somebody who thinks this is not about them.
	var mark := close if randf() < 0.62 else cars.pick_random() as Car
	var to := mark.global_position - pos
	to.y = 0.0
	var d := to.length()
	var want := atan2(-to.x, -to.z)
	var off := absf(angle_difference(yaw, want))
	var bag := {}
	if down:
		# Nobody is out of his reach now: whoever keeps their distance gets what flies up when he hits the ground.
		if _combo < 4 and (d < 22.0 or _walks > 0):
			_offer(bag, "slam_l", 3.0, now)
			_offer(bag, "slam_r", 3.0, now)
		if bag.is_empty() or d > 12.0 and _walks < 2:
			_offer(bag, "crawl", 3.0 if d > 14.0 else 1.0, now)
		if bag.is_empty():
			# Out of breath. This is the moment.
			_combo = 0
			_last = ""
			_free = now + 1.5
			return
	else:
		if d < 24.0:
			_offer(bag, "stomp", 3.0 + near_ * 1.5, now)
			_offer(bag, "lasso", 2.6 + near_, now)
		if d < 17.0:
			_offer(bag, "punch", 2.6, now)
		if d < 14.0:
			_offer(bag, "kick", 4.0 if off < 1.4 else 1.2, now)
		if d > 13.0:
			_offer(bag, "gun", 3.0, now)
			_offer(bag, "flick", 2.4, now)
		if d > 11.0 and _part("hat") and not _part("hat").broken and _hat_t0 < 0.0:
			_offer(bag, "hat", 2.6, now)
		if share() < 0.85:
			_offer(bag, "laugh", 0.9, now)
		if d > 15.0 and _walks < 2:
			bag["walk"] = 3.6
	var kind := _draw(bag)
	if kind == "" or kind == "walk" or kind == "crawl":
		var pace := _crawls if down else _speed
		var way := _way(mark.global_position, 7.5, pace * _tempo() * 3.2)
		if way.size() >= 2:
			var len_ := 0.0
			for i in way.size() - 1:
				len_ += way[i].distance_to(way[i + 1])
			_walks += 1
			if not down:
				_combo = 0
			_do("crawl" if down else "walk", len_ / pace, want, 0.05, way)
			if not down:
				_last = ""
		elif off > 0.5 and not down:
			_do("turn", off / 1.5, want, 0.0)
		elif down:
			_do("slam_l" if randf() < 0.5 else "slam_r", body.secs("crawl_slam_l"), want, 0.35)
			_combo += 1
		elif not bag.is_empty() and kind == "walk":
			# Nowhere to go: whatever they are standing on, he can still reach it with something.
			_walks = 9
			_free = now + 0.05
		else:
			_walks = 0
			_last = ""
			_free = now + 0.4
		return
	_walks = 0
	go(kind, mark)


## Host: one of the things he does, at somebody.
func go(kind: String, mark: Car) -> void:
	var cars := Game.cars.alive_cars()
	var to := mark.global_position - pos
	to.y = 0.0
	var want := atan2(-to.x, -to.z)
	match kind:
		"stomp":
			_do("stomp", body.secs("stomp"), want, 0.45)
		"kick":
			_do("kick", body.secs("sweep_kick"), want, 0.45)
		"punch":
			_do("punch", body.secs("ground_punch"), want, 0.5, _rocks_at(cars, 4 + 2 * Net.players.size()))
		"lasso":
			_do("lasso", 1.4 + 6.0 + 0.6, want, 0.5, PackedVector3Array(), 6.0, 1.0 + 0.16 * (1.0 - share()))
		"gun":
			_fired = 0
			_rounds = SHOTS[clampi(Net.players.size(), 1, SHOTS.size()) - 1]
			_do("gun", 0.8 + _rounds * _shot_every() + 0.8, want, 0.4, PackedVector3Array(), mark.slot)
			_next_shot = move.t0 + 0.75 / move.tempo
		"flick":
			var p := _ahead(mark, 1.6)
			_do("flick", body.secs("flick"), want, 0.5, PackedVector3Array([p]))
		"hat":
			_do("hat", body.secs("throw"), want, 0.6, PackedVector3Array(), clampf(to.length() * 1.15, 24.0, 50.0))
		"laugh":
			_do("laugh", body.secs("laugh"), want, 0.4)
			Game.run.director.purse += 7.0 + 3.0 * Net.players.size()
		"slam_l", "slam_r":
			_combo += 1
			var far := cars.filter(func(c: Car) -> bool: return Vector2(c.global_position.x - pos.x, c.global_position.z - pos.z).length() > 17.0)
			_do(kind, body.secs("crawl_" + kind), want, 0.12, _rocks_at(far, 2 + far.size()) if not far.is_empty() else PackedVector3Array())


func _shot_every() -> float:
	return SHOT_EVERY * (0.5 + 0.5 * SHOTS[0] / _rounds)


## Where pieces of the ground come down: on everybody in turn, where they will be, and then around them.
func _rocks_at(cars: Array, n: int) -> PackedVector3Array:
	var pts := PackedVector3Array()
	for i in n:
		var c: Car = cars[i % cars.size()]
		var p := c.global_position + c.linear_velocity * randf_range(0.5, 1.6) + Vector3(randf_range(-9, 9), 0, randf_range(-9, 9)) * minf(i / float(cars.size()), 1.5)
		p = MapData.held(p, Game.arena.map.data.open_to(c.global_position.y))
		p.y = Game.ground(p) if absf(c.global_position.y - Game.ground(c.global_position)) < 9.0 else c.global_position.y
		pts.append(p)
	return pts


static func _draw(bag: Dictionary) -> String:
	var total := 0.0
	for k: String in bag:
		total += float(bag[k])
	var x := randf() * total
	for k: String in bag:
		x -= float(bag[k])
		if x <= 0.0:
			return k
	return ""


## Where somebody will be, if they keep doing what they are doing.
func _ahead(c: Car, secs: float) -> Vector3:
	var p := MapData.held(c.global_position + c.soon(secs * randf_range(0.6, 1.0), Game.horde.bends), Game.arena.map.data.open_to(c.global_position.y))
	var g := Game.ground(p)
	p.y = g if absf(c.global_position.y - Game.ground(c.global_position)) < 9.0 or c.global_position.y < g else c.global_position.y
	return p


## Host, while something is going on.
func during(now: float) -> void:
	if move.kind == "gun" and _fired < _rounds and now >= _next_shot:
		var cars := Game.cars.alive_cars()
		if cars.is_empty():
			_fired = _rounds
			return
		var c := Game.cars.get_car(int(move.num))
		if c == null or not c.alive or _fired % 2 == 1 and cars.size() > 1:
			c = cars.pick_random()
		_fired += 1
		_next_shot = now + _shot_every() / move.tempo
		var wait := SEEN / move.tempo
		tell("shot", [now + LEAD + wait, _ahead(c, wait + LEAD), c.slot])


func broke(p: Part) -> void:
	Game.loot.spill(p.foe.show, roundi(14.0 * _pay()), 7)
	if randf() < 0.5:
		Game.loot.drop(Loot.Kind.AA, p.foe.show)
	elif randf() < 0.5:
		Game.loot.drop(Loot.Kind.HEAL, p.foe.show)
	if dead or not awake:
		return
	if p.id.begins_with("shin_") and _part("shin_l").broken and _part("shin_r").broken and not down:
		_free = 0.0                       # He finds out at once.
	elif not down and move.kind in ["idle", "walk", "turn", "laugh"] and body.has("stagger") and float(_ready_at.get("stagger", 0.0)) < Net.now():
		_do("stagger", body.secs("stagger"), yaw, 0.1, PackedVector3Array(), 0.0, 1.0)
		_ready_at["stagger"] = Net.now() + 7.0


## More people are paid for the same boss, so each coin is worth a little less.
func _pay() -> float:
	return (1.0 + 0.5 * Game.run.stage) * Run.share_of(Net.players.size()) * (0.6 + 0.4 * Net.players.size()) * Habits.bailiff()


func catch_up(peer: int) -> void:
	if awake and down:
		Game.horde.tell_boss_to(peer, "down", [])
	super(peer)


# --- Playing it (everywhere) --------------------------------------------------------------------------------------------------

func heard(what: String, args: Array) -> void:
	match what:
		"shot":
			var a := Aim.new()
			a.fire = float(args[0])
			a.at = args[1]
			a.slot = int(args[2])
			_aims.append(a)
		"down":
			down = true


func begin(m: Move) -> void:
	super(m)
	_resting = false
	_aims.clear()
	_path = m.pts
	_run.clear()
	if m.kind in ["walk", "crawl"]:
		var s := 0.0
		for i in _path.size():
			if i > 0:
				s += _path[i].distance_to(_path[i - 1])
			_run.append(s)


func _process(dt: float) -> void:
	if Game.arena.map == null or body == null:
		return
	var now := Net.now()
	# A slow computer hands out less time than has passed. What he hits goes by the clock, so his body does too.
	dt = clampf(now - _clock, 0.0, 0.3)
	_clock = now
	var run := Game.run
	if run.phase == Run.P.RISE and not awake:
		_was = _t
		_rise(now - _rise0, dt)
	elif awake:
		var was := _t
		_t = maxf((now - move.t0) * move.tempo, 0.0)
		_play(dt)
		_was = maxf(_t, was)
	else:
		_stand(dt)
		_place()
		return
	_place()
	body.advance(dt)
	_after_pose(now, dt)
	_feet()
	_fly_hat(now, dt)
	_fly_butt(now, dt)
	_run_loose(dt)
	if awake and not dead and share() < 0.7:
		_leak(dt)


func _place() -> void:
	global_position = pos
	var b := Basis(Vector3.UP, yaw)
	if down and awake:
		# On all fours he lies along the ground.
		var f := -b.z
		var a := _footing(pos.x + f.x * 5.0, pos.z + f.z * 5.0)
		var c := _footing(pos.x - f.x * 5.0, pos.z - f.z * 5.0)
		b = b * Basis(Vector3.RIGHT, clampf(atan2(a - c, 10.0), -0.4, 0.4))
	global_basis = b


## Where he is in this move, worked out from nothing but the clock.
func _where() -> void:
	var m := move
	if m.kind in ["walk", "crawl"] and _path.size() >= 2:
		var total := _run[_run.size() - 1]
		var k := clampf(_t / m.secs, 0.0, 1.0)
		k = lerpf(k, smoothstep(0.0, 1.0, k), 0.35)
		var s := total * k
		var here := _along(s)
		pos = Vector3(here.x, _footing(here.x, here.z), here.z)
		var ahead := _along(minf(s + 5.0, total)) - _along(maxf(minf(s, total - 0.5) - 2.0, 0.0))
		if ahead.length() > 0.3:
			var want := atan2(-ahead.x, -ahead.z)
			yaw = lerp_angle(m.yaw0, want, smoothstep(0.0, 0.9, _t))
	else:
		pos = Vector3(m.at.x, _footing(m.at.x, m.at.z), m.at.z)
		var turn := absf(m.yaw1 - m.yaw0)
		yaw = lerpf(m.yaw0, m.yaw1, smoothstep(0.0, clampf(turn * 0.42, 0.25, maxf(m.secs * 0.45, 0.3)) if m.kind != "turn" else m.secs, _t))


func _along(s: float) -> Vector3:
	for i in range(1, _run.size()):
		if s <= _run[i] or i == _run.size() - 1:
			return _path[i - 1].lerp(_path[i], clampf((s - _run[i - 1]) / maxf(_run[i] - _run[i - 1], 0.001), 0.0, 1.0))
	return pos


## When a clip hits something, and where, seen from his feet.
func _hits_at(clip: String, or_else: float) -> float:
	return float(body.clip_info(clip).get("impact", or_else))


func _hits_where(clip: String, or_else: Vector3) -> Vector3:
	var p: Variant = body.clip_info(clip).get("impact_point")
	var v := or_else
	if p is Array and (p as Array).size() == 3:
		v = Vector3(float(p[0]), float(p[1]), float(p[2]))
	v = Vector3(v.x, 0.0, v.z) * SCALE
	var w := Vector3(move.at.x, 0, move.at.z) + Basis(Vector3.UP, move.yaw1) * v
	w.y = Game.ground(w)
	return w


func _play(dt: float) -> void:
	var m := move
	if dead:
		_play_dead()
		return
	_where()
	_stare = move_toward(_stare, 0.0 if m.kind in ["stomp", "punch", "kick", "lasso", "fall", "stagger"] and not _resting else 0.85, dt * 2.5)
	_arm = move_toward(_arm, 0.0, dt * 3.0)
	match m.kind:
		"walk":
			if beat(0.0):
				body.play("walk", 0.35, m.tempo)
		"turn":
			if beat(0.0):
				body.play("walk", 0.3, m.tempo * 0.9)
		"crawl":
			if beat(0.0):
				body.play("crawl", 0.25, m.tempo * SCUTTLE)
		"stomp":
			_clip("stomp", 0.18)
			var hit := _hits_at("stomp", 1.0)
			if beat(0.0):
				Game.vfx.warn(_hits_where("stomp", Vector3(0.12, 0, -0.4)), 7.5, hit / m.tempo)
				Sfx.at("giant_groan", body.spot("chest"), 0.0, randf_range(0.9, 1.1))
			if beat(hit * 0.72):
				Sfx.at("whoosh_heavy", body.spot("foot_r"), 4.0, 0.7)
			if beat(hit):
				_land(_hits_where("stomp", Vector3(0.12, 0, -0.4)), 7.5, 62.0, m.t0 + hit / m.tempo, 44.0)
		"kick":
			_clip("sweep_kick", 0.15)
			var hit := _hits_at("sweep_kick", 0.6)
			var at := m.at + Vector3(-sin(m.yaw1), 0, -cos(m.yaw1)) * 7.5
			if beat(0.0):
				Game.vfx.warn(Game.arena.map.data.on_ground(at.x, at.z), 9.5, hit / m.tempo)
				Sfx.at("whoosh_heavy", body.spot("foot_r"), 3.0, 0.6)
			if beat(hit - 0.08):
				_kick()
		"punch":
			_clip("ground_punch", 0.15)
			var hit := _hits_at("ground_punch", 0.8)
			var at := _hits_where("ground_punch", Vector3(0.1, 0, -0.75))
			if beat(0.0):
				Game.vfx.warn(at, 6.5, hit / m.tempo)
				Sfx.at("giant_groan", body.spot("chest"), 1.0, 1.15)
			if beat(hit):
				_land(at, 6.5, 62.0, -1.0, 0.0)
				_throw_up(at, hit, 24.0)
		"gun":
			_gun(dt)
		"lasso":
			_lasso(dt)
		"flick":
			_clip("flick", 0.2)
			var hit := _hits_at("flick", 0.85)
			if beat(0.0) and not m.pts.is_empty():
				Game.vfx.warn(m.pts[0], 7.0, hit / m.tempo + 1.1, Color(1.0, 0.45, 0.05))
			if beat(hit) and not m.pts.is_empty():
				_flick(m.pts[0], m.t0 + hit / m.tempo)
		"hat":
			_clip("throw", 0.2)
			var hit := _hits_at("throw", 0.75)
			if beat(0.0):
				Sfx.at("whoosh_light", body.spot("head"), 3.0, 0.6)
			if beat(hit):
				_throw_hat(m.t0 + hit / m.tempo, m.yaw1, m.num)
		"laugh":
			_clip("laugh", 0.25)
			if beat(0.1):
				Sfx.at("giant_laugh", body.spot("head"), 5.0)
		"stagger":
			_clip("stagger", 0.1)
			if beat(0.05):
				Sfx.at("giant_groan", body.spot("chest"), 4.0, 1.25)
		"fall":
			if beat(0.0):
				body.play("kneel_fall", 0.15, m.tempo)
				Sfx.at("giant_groan", body.spot("chest"), 6.0, 0.75)
			if beat(0.12):
				_lose_legs()
			if beat(body.when("kneel_fall", 0, 0.67)):
				_knees()
			if beat(_hits_at("kneel_fall", 1.2)):
				var at := _hits_where("kneel_fall", Vector3(0, 0, -0.58))
				squash(at, 6.0, 42.0, 16.0, 10.0, "earl")
				Game.vfx.explosion(at, 6.0, false, true)
				Sfx.at("giant_step", at, 6.0, 0.8)
				Game.cam.shake(0.7, at)
		"slam_l", "slam_r":
			var c := "crawl_" + m.kind
			_clip(c, 0.12)
			var hit := _hits_at(c, 0.75)
			var at := _hits_where(c, Vector3(-0.3 if m.kind == "slam_l" else 0.3, 0, -0.75))
			if beat(0.0):
				Game.vfx.warn(at, 6.5, hit / m.tempo)
			if beat(hit * 0.75):
				Sfx.at("whoosh_heavy", at + Vector3.UP * 5.0, 2.0, 0.8)
			if beat(hit):
				_land(at, 6.5, 55.0, m.t0 + hit / m.tempo, 34.0)
				_throw_up(at, hit, 20.0)
	# Done with it: stand about until the next message.
	if not _resting and _t >= m.secs and m.kind != "idle":
		_resting = true
		if down:
			body.play("crawl", 0.35, 0.12)
		else:
			body.play("idle", 0.35)


func _clip(c: String, blend: float) -> void:
	if beat(0.0):
		body.play(c, blend, move.tempo, 0.0)


## What was in the ground where he has hit it comes down on them.
func _throw_up(at: Vector3, hit: float, dmg: float) -> void:
	for i in move.pts.size():
		var secs := 0.95 + 0.09 * i
		Game.shots.foe_lob(Horde.KIND_ROCK, at + Vector3.UP * 1.5, move.pts[i], secs, dmg * sting(), 3.4, Net.now() - (move.t0 + hit / move.tempo), randf_range(3.5, 5.5), "earl")
		Game.vfx.warn(move.pts[i], 3.2, secs)


## A boot, a fist or a hand comes down.
func _land(at: Vector3, radius: float, dmg: float, wave_t0: float, reach: float) -> void:
	squash(at, radius, dmg, 17.0, 14.0, "earl")
	Game.vfx.explosion(at, radius * 1.05, false, true)
	for i in 14:
		var a := TAU * i / 14.0
		Game.vfx.dust(at + Vector3(cos(a), 0.1, sin(a)) * radius * 0.4, Vector3(cos(a), 0.25, sin(a)) * 11.0, 3.0, 0.7, 1.0)
	Game.vfx.chunks("rock", at, Vector3.UP * 9.0, 22)
	Sfx.at("giant_step", at, 8.0, 0.8)
	Sfx.at("slam_impact", at, 3.0, 0.7)
	Game.cam.shake(1.0, at)
	if wave_t0 > 0.0:
		ripple(at, wave_t0, 24.0, reach, 22.0)


## Plastic only bends so often.
func _lose_legs() -> void:
	down = true
	for n: String in ["shin_l", "shin_r"]:
		var at := body.spot(n)
		Game.vfx.chunks("shell", at, Vector3.UP * 5.0, 30)
		Game.vfx.chunks("bone", at, Vector3.UP * 5.0, 6)
		Game.vfx.blood(at, Vector3.UP * 5.0, 34, "flesh")
		Sfx.at("bone_break", at, 6.0, 0.4)
		Sfx.at("crash_heavy", at, 4.0, 0.6)
		var p := _part(n)
		if multiplayer.is_server() and not p.broken:
			tell("plate", [parts.find(p), Vector3.UP])
			broke(p)
	Game.cam.shake(0.8, pos)


func _knees() -> void:
	var at := Game.arena.map.data.on_ground(pos.x, pos.z)
	squash(at, 8.0, 42.0, 16.0, 10.0, "earl")
	Game.vfx.explosion(at, 8.0, false, true)
	for i in 20:
		var a := TAU * i / 20.0
		Game.vfx.dust(at + Vector3(cos(a), 0.1, sin(a)) * 3.0, Vector3(cos(a), 0.3, sin(a)) * 12.0, 3.6, 0.8, 1.3)
	Sfx.at("giant_fall", at, 5.0)
	Game.cam.shake(0.9, at)


## He has been wanting to do this since he was cast.
func _kick() -> void:
	var f := Vector3(-sin(move.yaw1), 0, -cos(move.yaw1))
	Sfx.at("kick_leg", move.at + f * 8.0, 6.0, 0.5)
	for i in 10:
		var a := move.yaw1 + lerpf(-1.1, 1.1, i / 9.0)
		var p := move.at + Vector3(-sin(a), 0, -cos(a)) * 9.0
		p.y = Game.ground(p) + 0.5
		Game.vfx.dust(p, f * 9.0 + Vector3.UP * 2.0, 2.4, 0.6, 0.8)
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive:
			continue
		var d := c.global_position - move.at
		if absf(d.y) > 6.0:
			continue
		d.y = 0.0
		if d.length() > 15.5 or d.length() > 3.0 and d.normalized().dot(f) < 0.35:
			continue
		Game.cars.hurt(c.slot, 34.0 * sting(), move.at + f * 4.0, "kick", (d.normalized() + f).normalized() * 30.0 + Vector3.UP * 17.0)
		c.shove(Vector3.ZERO, Vector3(randf_range(-6, 6), randf_range(-4, 4), randf_range(-6, 6)))
		Sfx.at("punch_heavy", c.global_position, 4.0, 0.7)
		if c.slot == Net.my_slot:
			Game.cam.shake(0.9)
			Inputs.rumble(1.0, 1.0, 0.35)


# --- Six-shooter --------------------------------------------------------------------------------------------------------------

func _muzzle() -> Vector3:
	return body.at(body.bone("gun")) * _tip


func _gun(dt: float) -> void:
	var m := move
	var last := m.secs - 0.8
	if beat(0.0):
		body.play("gun_draw", 0.15, m.tempo)
		Sfx.at("servo_twitch", body.spot("hand_r"), 4.0, 0.5)
	if beat(body.secs("gun_draw")):
		body.play("gun_aim", 0.1)
	if beat(last):
		body.play("gun_holster", 0.15, m.tempo)
	if _t > 0.4 and _t < last + 0.1:
		_arm = move_toward(_arm, 1.0, dt * 9.0)
	if _aims.is_empty():
		return
	var now := Net.now()
	var a := _aims[0]
	var to := a.at - pos
	var want := atan2(-to.x, -to.z)
	m.yaw1 = yaw + clampf(angle_difference(yaw, want), -3.2 * dt, 3.2 * dt)
	m.yaw0 = m.yaw1
	yaw = m.yaw1
	_look = a.at
	if not a.warned:
		a.warned = true
		Game.vfx.warn(a.at, 3.8, a.fire - now)
	if now < a.fire - SLUG:
		Game.vfx.beam(_muzzle(), a.at, 0.10, Color(1.0, 0.16, 0.08), 0.03)
		return
	if a.tip == Vector3.ZERO:
		a.tip = _muzzle()
		a.last = a.tip
		body.play("gun_shoot", 0.0, m.tempo)
		var dir := (a.at - a.tip).normalized()
		Game.vfx.flash(a.tip, dir, 5.0, Color(1.0, 0.62, 0.25))
		Game.trails.tongue(a.tip, dir, 9.0, Color(1.0, 0.55, 0.2), 0.12)
		Game.vfx.light(a.tip, Color(1.0, 0.7, 0.35), 9.0, 34.0, 0.18)
		for i in 7:
			Game.vfx.smoke(a.tip + dir * i * 0.7, 2.0, 0.6, Color(0.6, 0.57, 0.52), dir * 6.0)
		Sfx.at("sheriff_shot", a.tip, 8.0, 0.55)
		Sfx.at("mortar_shot", a.tip, 6.0, 0.8)
	var k := clampf(1.0 - (a.fire - now) / SLUG, 0.0, 1.0)
	var head := a.tip.lerp(a.at, k)
	var way := (a.at - a.tip).normalized()
	var back := head - way * minf(head.distance_to(a.tip), 11.0)
	Game.trails.strip(back, head, way, way, 0.15, 0.9, 0.0, 1.0, Color(1.0, 0.42, 0.10, 0.0))
	Game.trails.dot(head, 2.2, Color(1.0, 0.6, 0.25))
	Game.trails.leave(a.last, head, 0.5, 0.5, Color(0.52, 0.47, 0.42, 1.0), 0.7, 2.6, 0.0, 0.55)
	a.last = head
	if now < a.fire:
		return
	_aims.pop_front()
	Game.vfx.explosion(a.at, 4.2, false)
	Game.arena.scorch(a.at, 2.0)
	squash(a.at, 4.0, 32.0, 14.0, 8.0, "earl")
	Game.cam.shake(0.35, a.at)


# --- Rope ---------------------------------------------------------------------------------------------------------------------

func _make_rope() -> void:
	_rope = MeshInstance3D.new()
	_rope.mesh = _rope_mesh
	_rope.top_level = true
	_rope.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rope.custom_aabb = AABB(Vector3(-300, -80, -300), Vector3(600, 300, 600))
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("b08a55")
	m.roughness = 0.95
	m.emission_enabled = true
	m.emission = Color("6a3a12")
	m.emission_energy_multiplier = 0.35
	_rope.material_override = m
	_rope.visible = false
	add_child(_rope)


func rehearse(at: Vector3) -> void:
	_rope.visible = true
	_rope.global_transform = Transform3D.IDENTITY
	_tube(PackedVector3Array([at, at + Vector3(2, 1, 0), at + Vector3(4, 0, 0)]), 0.17)


func rehearsed() -> void:
	_rope.visible = false


func _rope_angle(t: float) -> float:
	return move.yaw1 + TAU * maxf(t - 1.4, 0.0)


func _lasso(dt: float) -> void:
	var m := move
	var end := 1.4 + m.num
	if beat(0.0):
		body.play("lasso_spin" if body.has("lasso_spin") else "lasso_low", 0.25, m.tempo)
	if beat(1.4):
		body.play("lasso_low", 0.25, m.tempo)
	for i in int(end) + 1:
		if beat(0.1 + i):
			Sfx.at("whoosh_heavy", pos + Vector3.UP * 4.0, 5.0, 0.75)
	_rope.visible = _t > 0.15 and _t < end + 0.35
	if not _rope.visible:
		return
	var hand := body.spot("hand_r")
	_rope.global_transform = Transform3D.IDENTITY
	if _t < 1.4:
		_draw_loop(hand, _t)
		return
	var out := smoothstep(1.4, 1.85, _t) * (1.0 - smoothstep(end, end + 0.35, _t))
	var ang := _rope_angle(_t)
	_draw_rope(hand, ang, ROPE * out)
	# The end of it drags through the dust.
	_puff -= dt
	if _puff <= 0.0 and out > 0.5:
		_puff = 0.012
		for k: float in [0.95, 0.75, 0.55]:
			var p := _rope_point(ang, k, ROPE * out)
			if p.distance_squared_to(Game.cam.global_position) < 4900.0:
				Game.vfx.dust(p - Vector3.UP * 0.5, Vector3(cos(ang), 0.4, -sin(ang)) * 3.0, 1.1, 0.5, 0.5)
	if _t > 1.75 and _t < end:
		_trip(ang)
	_rope_was = ang


## The rope trails behind the hand: the further out, the later it gets there.
func _rope_point(ang: float, k: float, r: float) -> Vector3:
	var a := ang - k * 1.15
	var p := pos + Vector3(-sin(a), 0, -cos(a)) * r * k
	p.y = Game.ground(p) + 0.75
	return p


func _draw_rope(hand: Vector3, ang: float, r: float) -> void:
	var pts := PackedVector3Array()
	for i in 41:
		var k := i / 40.0
		var p := _rope_point(ang, k, r)
		p = hand.lerp(p, smoothstep(0.0, 0.34, k)) if k < 0.34 else p
		p.y += sin(k * 22.0 - _t * 17.0) * 0.12 * k
		pts.append(p)
	_tube(pts, 0.17)


func should_jump(c: Car) -> bool:
	if super(c):
		return true
	if move.kind != "lasso" or _t < 1.6 or _t > 1.4 + move.num:
		return false
	var d := c.global_position - pos
	var k := Vector2(d.x, d.z).length() / ROPE
	if k < 0.34 or k > 1.05:
		return false
	var left := fposmod(atan2(-d.x, -d.z) - (_rope_angle(_t) - k * 1.15), TAU) / TAU / move.tempo
	return left > 0.06 and left < 0.24


## Overhead, for show and for warning.
func _draw_loop(hand: Vector3, t: float) -> void:
	var pts := PackedVector3Array([hand])
	var mid := hand + Vector3.UP * 1.6
	var r := 2.0 + 3.4 * smoothstep(0.0, 1.2, t)
	for i in 41:
		var a := TAU * (i / 40.0 + t)
		pts.append(mid + Vector3(cos(a) * r, sin(a * 2.0 + t * 5.0) * 0.25, sin(a) * r))
	_tube(pts, 0.17)


func _tube(pts: PackedVector3Array, r: float) -> void:
	_rope_mesh.clear_surfaces()
	_rope_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[PackedVector3Array] = []
	var ns: Array[PackedVector3Array] = []
	for i in pts.size():
		var d := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var side := d.cross(Vector3.UP).normalized() if absf(d.y) < 0.95 else Vector3.RIGHT
		var up := side.cross(d)
		var ring := PackedVector3Array()
		var nn := PackedVector3Array()
		for k in 7:
			var a := TAU * k / 6.0
			var n := side * cos(a) + up * sin(a)
			ring.append(pts[i] + n * r)
			nn.append(n)
		rings.append(ring)
		ns.append(nn)
	for i in pts.size() - 1:
		for k in 6:
			for v: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				_rope_mesh.surface_set_normal(ns[i + v.x][k + v.y])
				_rope_mesh.surface_add_vertex(rings[i + v.x][k + v.y])
	_rope_mesh.surface_end()


func _trip(ang: float) -> void:
	var now := Net.now()
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or float(_rope_rest.get(c.slot, 0.0)) > now:
			continue
		var d := c.global_position - pos
		var r := Vector2(d.x, d.z).length()
		if r < ROPE * 0.34 or r > ROPE + 1.0 or c.in_pipe:
			continue
		var high := c.global_position.y - Game.ground(c.global_position)
		if high > 1.15 or high < -1.5:
			continue
		var k := r / ROPE
		var mine := atan2(-d.x, -d.z)
		var gap := angle_difference(ang - k * 1.15, mine)
		var step := absf(ang - _rope_was) + 0.05
		if gap < -step - 0.02 or gap > 0.06:
			continue
		_rope_rest[c.slot] = now + 0.5
		var along := Vector3(-cos(ang), 0, sin(ang))
		Game.cars.hurt(c.slot, 26.0 * sting(), c.global_position - along * 3.0, "rope", along * 9.0 + Vector3.UP * 7.0)
		c.shove(Vector3.ZERO, Vector3(randf_range(-3, 3), 4.0, randf_range(-3, 3)))
		Sfx.at("punch_light", c.global_position, 4.0, 0.7)
		Game.vfx.dust(c.global_position, Vector3.UP * 2.0, 2.0, 0.6)


# --- Cigarette and hat --------------------------------------------------------------------------------------------------------

func _flick(to: Vector3, t0: float) -> void:
	var c: MeshInstance3D = body.meshes.get("cigarette")
	_butt_from = body.spot("hand_r") if body.has("flick") else body.spot("head")
	_butt_to = to
	_butt_t0 = t0
	_butt_secs = 1.1
	Sfx.at("whoosh_light", _butt_from, 4.0, 0.7)
	if c == null:
		return
	if _butt == null:
		_butt = MeshInstance3D.new()
		_butt.mesh = c.mesh
		for i in c.mesh.get_surface_count():
			_butt.set_surface_override_material(i, c.get_active_material(i))
		_butt.top_level = true
		_butt.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(_butt)
	_butt.visible = true
	c.visible = false
	_smokes = 7.0


func _fly_butt(now: float, dt: float) -> void:
	if _smokes > 0.0:
		_smokes -= dt
		if _smokes <= 0.0 and body.meshes.has("cigarette") and not _face_gone():
			body.meshes["cigarette"].visible = true
			Game.vfx.light(body.spot("head"), Color(1.0, 0.6, 0.25), 4.0, 14.0, 0.5)
	if _butt == null or not _butt.visible:
		return
	var k := (now - _butt_t0) / _butt_secs
	if k >= 1.0:
		_butt.visible = false
		Game.vfx.explosion(_butt_to, 5.0)
		squash(_butt_to, 6.0, 30.0, 10.0, 6.0, "butt", Element.FIRE)
		Game.shots.zone("fire", _butt_to, 7.0, 9.0, 13.0 * sting(), -1, true, "butt")
		return
	k = maxf(k, 0.0)
	var p := _butt_from.lerp(_butt_to, k) + Vector3.UP * sin(k * PI) * 7.0
	var box := _butt.mesh.get_aabb()
	var b := Basis(Vector3(0.6, 0.2, 0.7).normalized(), now * 13.0).scaled(Vector3.ONE * SCALE)
	_butt.global_transform = Transform3D(b, p - b * box.get_center())
	Game.vfx.ember(p, Color(1.0, 0.45, 0.1))
	Game.vfx.smoke(p, 0.8, 0.35, Color(0.5, 0.48, 0.46))


func _face_gone() -> bool:
	var p := _part("face")
	return p != null and p.broken


func _throw_hat(t0: float, dir: float, far: float) -> void:
	var p := _part("hat")
	if p == null or p.broken or _hat_t0 >= 0.0:
		return
	if _hat == null:
		_hat = _cast(p)
		_hat.top_level = true
		add_child(_hat)
	_hat.visible = true
	p.mesh.visible = false
	p.foe.alive = false
	_hat_t0 = t0
	_hat_dir = dir
	_hat_far = far
	_hat_rest.clear()
	Sfx.at("whoosh_heavy", body.spot("head"), 6.0, 0.8)


func _fly_hat(now: float, _dt: float) -> void:
	if _hat_t0 < 0.0:
		return
	var p := _part("hat")
	var u := (now - _hat_t0) / HAT_SECS
	if u >= 1.0 or dead:
		_hat_t0 = -1.0
		_hat.visible = false
		p.foe.alive = true
		p.mesh.visible = not p.broken
		Sfx.at("block_hit", body.spot("head"), 3.0, 0.8)
		return
	var f := Vector3(-sin(_hat_dir), 0, -cos(_hat_dir))
	var side := Vector3(-f.z, 0, f.x)
	var head := body.spot("head") + Vector3.UP * 1.5
	var base := Vector3(head.x, 0, head.z)
	var q := base + f * sin(PI * u) * _hat_far + side * sin(TAU * u) * 9.0
	var low := smoothstep(0.0, 0.26, u) * (1.0 - smoothstep(0.76, 1.0, u))
	q.y = lerpf(head.y, Game.ground(q) + 1.1, low)
	var box := p.mesh.get_aabb()
	var tilt := Basis(side, 0.16 * low) * Basis(Vector3.UP, now * 15.0)
	var b := tilt.scaled(Vector3.ONE * SCALE)
	_hat.global_transform = Transform3D(b, q - b * box.get_center())
	if int(now * 5.0) != int((now - _dt) * 5.0):
		Sfx.at("whoosh_light", q, 4.0, 0.7)
	if low > 0.6 and randf() < 0.6:
		Game.vfx.dust(Vector3(q.x, Game.ground(q) + 0.3, q.z), Vector3.UP * 1.5, 1.5, 0.45, 0.6)
	for c: Car in Game.cars.all.values():
		if not c.mine or not c.alive or float(_hat_rest.get(c.slot, 0.0)) > now:
			continue
		var d := c.global_position - q
		if absf(d.y) < 2.2 and Vector2(d.x, d.z).length() < 3.6:
			_hat_rest[c.slot] = now + 0.8
			Game.cars.hurt(c.slot, 34.0 * sting(), q, "hat", Vector3(d.x, 0, d.z).normalized() * 15.0 + Vector3.UP * 8.0)
			Sfx.at("punch_heavy", q, 3.0, 0.9)


# --- After the animation ------------------------------------------------------------------------------------------------------

func _after_pose(now: float, dt: float) -> void:
	if down:
		for n: String in ["shin_l", "shin_r"]:
			body.skel.set_bone_pose_scale(body.bone(n), Vector3.ONE * 0.001)
	if awake and not dead and _aims.is_empty():
		var c := Game.cars.nearest_alive(pos + Vector3(-sin(yaw), 0, -cos(yaw)) * 12.0)
		if c:
			_look = c.global_position
	if _look != Vector3.ZERO:
		_look_now = _look if _look_now == Vector3.ZERO else _look_now.lerp(_look, 1.0 - exp(-3.5 * dt))
	if _stare > 0.01 and not dead and awake:
		_turn_head(_look_now, _stare)
	if _arm > 0.01 and not _aims.is_empty():
		var b := body.bone("upper_arm_r")
		var from := body.at(b).origin
		var hand := body.spot("hand_r")
		var is_ := (hand - from).normalized()
		var want := (_aims[0].at - from).normalized()
		if is_.dot(want) > -0.6:
			# The gun hangs on his belt as far as the skeleton is concerned: it has to be told to come along.
			var held := body.pose_of("hand_r").affine_inverse() * body.pose_of("gun")
			body.bend(b, Quaternion.IDENTITY.slerp(Quaternion(is_, want), _arm))
			body.put("gun", body.pose_of("hand_r") * held)


## The head turns before the rest of him does.
func _turn_head(at: Vector3, how_much: float) -> void:
	var b := body.bone("head")
	if b < 0 or at == Vector3.ZERO:
		return
	var xf := body.at(b)
	var rest := body.skel.get_bone_global_rest(b).basis.orthonormalized()
	var fwd := (xf.basis.orthonormalized() * rest.inverse() * Vector3.FORWARD).normalized()
	var want := (at - xf.origin).normalized()
	var q := Quaternion(fwd, want) if fwd.dot(want) > -0.98 else Quaternion(Vector3.UP, PI * 0.5)
	var a := q.get_angle()
	if a > 0.95:
		q = Quaternion(q.get_axis(), 0.95)
	body.bend(b, Quaternion.IDENTITY.slerp(q, how_much))


## Every step can be felt.
func _feet() -> void:
	var names := ["hand_l", "hand_r"] if down else ["foot_l", "foot_r"]
	var high := 1.9 if down else 1.75
	for i in 2:
		var p := body.spot(str(names[i]))
		var lift := p.y - Game.ground(p) - (PLINTH if not awake and pos.distance_to(_home) < 2.0 else 0.0)
		if lift > high:
			_up[i] = true
		elif _up[i] and lift < high - 0.55:
			_up[i] = false
			if move.kind in ["walk", "turn", "crawl", "idle"] or not awake:
				_step(p)


func _step(p: Vector3) -> void:
	p.y = Game.ground(p)
	Sfx.at("giant_step", p, 4.0, randf_range(0.92, 1.08))
	Game.cam.shake(0.42, p)
	for i in 9:
		var a := TAU * i / 9.0
		Game.vfx.dust(p + Vector3(cos(a), 0.15, sin(a)) * 1.6, Vector3(cos(a), 0.25, sin(a)) * 6.0, 2.0, 0.6, 0.8)
	Game.vfx.chunks("rock", p, Vector3.UP * 3.0, 4)
	if awake and not dead:
		squash(p, 3.3, 28.0, 13.0, 7.0, "earl")


## What is inside does not like the light.
func _leak(dt: float) -> void:
	_puff -= dt
	if _puff > 0.0 or Settings.num("access/gore") == 0:
		return
	_puff = 0.09
	var open := parts.filter(func(p: Part) -> bool: return p.broken)
	if not open.is_empty():
		var p: Part = open.pick_random()
		Game.vfx.drip(p.foe.show + Vector3(randf_range(-1, 1), randf_range(-1, 0.5), randf_range(-1, 1)) * p.r * 0.8, Vector3.DOWN)


# --- The end of him -----------------------------------------------------------------------------------------------------------

func died() -> void:
	_rope.visible = false
	_t = 0.0
	_was = -1.0
	move = Move.new()
	move.t0 = _died
	move.at = pos
	move.yaw0 = yaw
	move.yaw1 = yaw
	if Net.now() > _died + bury_secs():
		# Whoever comes in after that finds him lying there.
		_t = Net.now() - _died
		_was = _t
		body.pose(_last_clip(), body.secs(_last_clip()))
		return
	Sfx.music("", 0.6)
	Sfx.at("giant_groan", body.spot("chest"), 8.0, 0.65)
	Sfx.dale("boss1_dead", 3, 0.0)


func bury_secs() -> float:
	return body.secs(_last_clip()) + 2.4


func _last_clip() -> String:
	return "crawl_death" if down and body.has("crawl_death") else "death"


func _play_dead() -> void:
	var c := _last_clip()
	if beat(0.0):
		body.play(c, 0.2)
		Sfx.at("boss_dead", pos, 6.0)
	var hit := _hits_at(c, body.secs(c) * 0.6)
	# Everything that still held falls off him.
	var left := parts.filter(func(p: Part) -> bool: return p.plate and not p.broken and p.id != "hat")
	if _t > 0.4 and not left.is_empty() and int(_t * 5.0) != int(_was * 5.0):
		var p: Part = left.pick_random()
		_break(p, Vector3.ZERO)
		Game.vfx.chunks("shell", p.foe.show, Vector3.UP * 3.0, 14)
		Game.vfx.blood(p.foe.show, Vector3.UP * 3.0, 14, "flesh")
		Sfx.at("block_hit", p.foe.show, 4.0, 0.6)
	for i in 2:
		if not down and beat(body.when(c, i, 99.0)):
			_step(body.spot("foot_l" if i == 0 else "foot_r"))
	if not down and beat(body.when(c, 2, 99.0)):
		_knees()
	if beat(hit):
		var f := Vector3(-sin(yaw), 0, -cos(yaw))
		var at := _hits_where(c, Vector3(0, 0, -1.2 if not down else -0.3))
		Sfx.at("giant_fall", at, 8.0)
		Game.cam.shake(1.0, at)
		squash(at, 9.0, 30.0, 18.0, 12.0, "earl")
		ripple(at, Net.now(), 26.0, 60.0, 0.0)
		for k in 3:
			Game.vfx.explosion(pos + f * (3.0 + k * 5.0), 7.0, false, k > 0)
		if multiplayer.is_server():
			for k in 6:
				Game.loot.spill(pos + f * (2.0 + k * 2.4) + Vector3.UP * 2.5, roundi(26.0 * _pay()), 11)
			for k in 2 + Net.players.size() / 2:
				Game.loot.drop(Loot.Kind.HEAL, at + Vector3.UP * 2.0)
