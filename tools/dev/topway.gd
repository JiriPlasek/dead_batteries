extends Node
## Where the Landlord goes while he spins, without him: only TopPilot and cars that are pushed along by hand. Hundreds of spins in a minute.
##   GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh -t 100 tools/dev/topway.gd [--spins=150] [--people=4] [--map] [--log] [--lured]
## GUARDS enemies/top_ enemies/landlord_pilot.gd maps/map_data.gd maps/area :: -t 300 --alone --spins=40
## --map draws where there is no room for him. --lured: everybody stands behind something tall, and waits.
const PARTS: Array[String] = ["north-west", "north-east", "south-west", "south-east"]
var bad := 0
var boss: Landlord
var data: MapData
var cars: Array[Car] = []
var yaws: Array[float] = []
var bends: Array[float] = []
var nows := 0.0
var way := TopWay.new()
var wild_ones := false                 ## They drive like the ones in rent.gd: everywhere, up the edge, and into things.
var back := [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
var hides: Array[Vector2] = []
var seen_cars := 0
var at_the_edge := 0
var at_a_wall := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	wild_ones = App.has("careless")
	seed(int(App.opt("seed", "5")))
	Net.by_steps = true
	Net.host(false)
	for i in int(App.opt("people", "4")) - 1:
		Net.add_bot()
	Game.run.start(1)
	for i in 200:
		await get_tree().physics_frame
	Game.driver.car = null
	boss = Game.boss as Landlord
	data = Game.arena.map.data
	while not boss.pilot.done:
		boss.pilot.survey(boss.get_world_3d().direct_space_state, 4096)
	cars.assign(Game.cars.all.values())
	for c in cars:
		c.freeze = true
		yaws.append(0.0)
		hides.append(_flat(c))
		bends.append(0.0)
	var top := TopPilot.new(boss.pilot, data, way)
	if App.has("map"):
		_draw_map(top)
	var t := Time.get_ticks_msec()
	top.finish()
	print("   looking at the whole map takes %d ms, he can go on from %.0f %% of the squares with room, one way or another" % [Time.get_ticks_msec() - t, 100.0 * range(top._shut.size()).filter(func(i: int) -> bool: return top._shut[i] == 1 and top._goes.slice(i * TopPilot.WINDS, (i + 1) * TopPilot.WINDS).has(2)).size() / top._shut.count(1)])
	print("   ", top.knows())
	for lured: bool in ([true] if App.has("lured") else [false] if App.has("alone") else [false, true]):
		_series(top, lured)
	print("TOPWAY ", "%d PROBLEMS" % bad if bad else "all good")
	get_tree().quit(1 if bad else 0)


func _series(top: TopPilot, lured: bool) -> void:
	var n := int(App.opt("spins", "150"))
	var secs := PackedFloat32Array()
	var knocks: Dictionary[int, int] = {}
	var why: Dictionary[String, int] = {}
	var through := 0
	var on_purpose := 0
	var out := -999.0
	var met := 0
	var us := 0
	var worst := 0
	var stands := 0
	var stood := 0
	var grown := 0
	var slow := 0
	var slow_ones: Dictionary[String, int] = {}
	var parts: Dictionary[String, Array] = {}
	for k in n:
		way.clear()
		top.wind_up()
		var before := 0.0
		var diary: Array[String] = []
		var wilds := 0
		nows = 100.0 + k * 100.0
		for i in cars.size():
			_somewhere(i)
			hides[i] = _flat(cars[i])
		# Every part of the map in turn, as far as he can come down there.
		var at := boss.pilot.lands.pick_random() as Vector2
		for i in 200:
			if _part(at) == PARTS[k % 4]:
				break
			at = boss.pilot.lands.pick_random()
		var part := "%s%s" % [_part(at), "" if top.leads(at) == 2 else ", tight"]
		var gets_up := Time.get_ticks_usec()
		way.add(top.stand(nows, at, cars[k % cars.size()]), nows)
		gets_up = Time.get_ticks_usec() - gets_up
		stands += gets_up
		stood = maxi(stood, gets_up)
		var share: float = [0.5, 0.3, 0.1][k % 3]
		var peace := [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
		while way.stops() == INF and nows < 140.0 + k * 100.0:
			nows += 0.05
			for i in cars.size():
				_drives(i, 0.05, lured)
				_count_places(cars[i])
				if nows > float(peace[i]) and nows > 101.8 + k * 100.0 and way.place(nows).distance_to(_flat(cars[i])) < Mower.WIDE:
					peace[i] = nows + 1.2
					met += 1
			while way.end() < nows + Mower.SHOWN + 0.15 and way.stops() == INF:
				var does := top.does
				var mark := top.mark
				var t := Time.get_ticks_usec()
				var p := top.grow(nows, cars, share)
				diary.append("%s%s%s" % [["A", "O", "H"][top.does], "w" if top.wild else "", str(top._way_on(p.at, p.yaw)) + ("" if top._plan.is_empty() else "+")])
				t = Time.get_ticks_usec() - t
				us += t
				worst = maxi(worst, t)
				if t > 8000:
					slow += 1
					var what := "%s%s%s%s%s" % [TopPilot.Does.keys()[does], " tight" if top._tight else "", " without a plan" if top._plan.is_empty() else "", " hit" if p.hit != Vector2.ZERO else "", " end" if p.last else ""]
					slow_ones[what] = maxi(slow_ones.get(what, 0), t / 1000)
				grown += 1
				if p.hit != Vector2.ZERO:
					var c: Car = Game.cars.get_car(mark)
					var d := p.at.distance_to(_flat(c)) if c else -1.0
					var w := "%s%s" % [TopPilot.Does.keys()[does], "" if d < 0.0 else " within 40 m" if d < 40.0 else " within 80 m" if d < 80.0 else " further"]
					why[w] = why.get(w, 0) + 1
					if App.has("log"):
						print("  %d: %.1f s %s at %s, somebody %.0f m, %s, the last knock %.1f s before, %s" % [k, p.t0 - 100.0 - k * 100.0, w, p.at.round(), d, "on purpose" if top.lured > wilds else "", p.t0 - before, "" if top.lured > wilds else " ".join(diary.slice(-26))])
					before = p.t0
					wilds = top.lured
				way.add(p, nows)
			var q := way.place(nows)
			through += 1 if boss.pilot.top_at(q.x, q.y) > data.height(q.x, q.y) + 8.0 else 0
			out = maxf(out, MapData.up_the_edge(q.x, q.y))
		secs.append(way.stops() - 101.8 - k * 100.0)
		on_purpose += top.lured
		var sum: Array = parts.get(part, [0, 0, 0.0])
		parts[part] = [sum[0] + 1, sum[1] + top.bounced - top.lured, sum[2] + way.stops() - 101.8 - k * 100.0]
		knocks[top.bounced] = knocks.get(top.bounced, 0) + 1
	secs.sort()
	var total := 0.0
	for s in secs:
		total += s
	print("TOPWAY %s: %d spins, %.1f s on average (%.1f to %.1f, half of them over %.1f)" % ["lured" if lured else "left alone", n, total / n, secs[0], secs[n - 1], secs[n / 2]])
	for part in parts:
		print("   from the %s: %d spins, %d knocks of his own, %.1f s" % [part, parts[part][0], parts[part][1], parts[part][2] / parts[part][0]])
	print("   cars near the edge %.0f %% of the time, near something tall %.0f %%" % [100.0 * at_the_edge / seen_cars, 100.0 * at_a_wall / seen_cars])
	if App.has("log"):
		print("   the longest to think about, in ms: ", slow_ones)
	knocks.sort()
	print("   thrown back so often: %s (%d of them on purpose), while: %s" % [knocks, on_purpose, why])
	var own := 0
	for k: int in knocks:
		own += k * knocks[k]
	own -= on_purpose
	var good := through == 0 and out < -5.0 and (lured or own <= n * 0.05 and total / n > 14.5)
	bad += 0 if good else 1
	print("   %s: %d times he ran into something nobody had led him to" % ["ok" if good else "BAD", own])
	print("   through something tall %d, furthest out %.0f m, over somebody %.1f times in a spin, %.2f ms for a piece, %.1f at most, %.2f %% over 8, %.1f to get up, %.1f at most" % [through, out, met / float(n), us * 0.001 / grown, worst * 0.001, 100.0 * slow / grown, stands * 0.001 / n, stood * 0.001])


func _part(p: Vector2) -> String:
	return PARTS[(0 if p.y < 0.0 else 2) + (0 if p.x < 0.0 else 1)]


func _flat(c: Car) -> Vector2:
	return Vector2(c.global_position.x, c.global_position.z)


func _somewhere(i: int) -> void:
	for k in 4000:
		var p := Vector2(randf_range(-180, 180), randf_range(-180, 180))
		if Game.arena.map.flow.on_land(p.x, p.y) and boss.pilot._flat(p, 8.0, 1.6):
			yaws[i] = randf() * TAU
			_put(i, p, 0.0)
			return


## Where they are decides what he can do about them.
func _count_places(c: Car) -> void:
	var p := _flat(c)
	seen_cars += 1
	at_the_edge += 1 if MapData.up_the_edge(p.x, p.y) > -36.0 else 0
	for a in 8:
		var w := p + Vector2(12.0, 0.0).rotated(TAU * a / 8.0)
		if boss.pilot.top_at(w.x, w.y) > data.height(w.x, w.y) + 9.0:
			at_a_wall += 1
			break


func _put(i: int, p: Vector2, fast: float) -> void:
	var c := cars[i]
	c.global_position = Vector3(p.x, data.height(p.x, p.y) + 0.5, p.y)
	var w := TopWay.toward(yaws[i])
	c.linear_velocity = Vector3(w.x, 0.0, w.y) * fast
	c.bend = bends[i] if fast > 1.0 else 0.0


## On round whatever is in the way, like somebody who drives for the fun of it. Or behind the next tall thing, away from him.
func _drives(i: int, dt: float, lured: bool) -> void:
	var p := _flat(cars[i])
	if lured:
		# Nobody thinks about that twenty times in a second.
		if (roundi(nows * 20.0) + i) % 5:
			_put(i, p.move_toward(hides[i], 26.0 * dt), 0.0)
			return
		var him := way.place(nows)
		var best := p
		var least := 1e9
		for a in 24:
			for r: float in [0.0, 6.0, 12.0]:
				var q := p + Vector2(r, 0.0).rotated(TAU * a / 24.0)
				if boss.pilot.top_at(q.x, q.y) > data.height(q.x, q.y) + 2.0 or not data.inside(q.x, q.y, 16.0):
					continue
				var d := (him - q).normalized()
				var v := r * 0.05
				var wall := 99.0
				for s: float in [6.0, 10.0, 14.0, 18.0, 22.0, 28.0]:
					var w := q + d * s
					if boss.pilot.top_at(w.x, w.y) > data.height(w.x, w.y) + 9.0:
						wall = s
						break
				v += wall
				if v < least:
					least = v
					best = q
		hides[i] = best
		_put(i, p.move_toward(best, 26.0 * dt), 0.0)
		return
	if wild_ones:
		var turn := sin(nows * 0.6 + i * 2.0) * 1.0
		var w := TopWay.toward(yaws[i])
		var nose := p + w * 3.0
		if nows < float(back[i]):
			yaws[i] += 1.2 * dt
			_put(i, p - w * 8.0 * dt, 0.0)
		elif boss.pilot.top_at(nose.x, nose.y) > data.height(nose.x, nose.y) + 2.5 or MapData.up_the_edge(nose.x, nose.y) > 8.0:
			back[i] = nows + 1.0
		else:
			yaws[i] += turn * dt
			bends[i] = turn
			_put(i, p + w * 32.0 * dt, 32.0)
		return
	if randf() < dt * 0.8:
		bends[i] = randf_range(-1.1, 1.1)
	var go := p + TopWay.toward(yaws[i]) * 26.0 * dt
	var ahead := p + TopWay.toward(yaws[i]) * 9.0
	if boss.pilot.top_at(ahead.x, ahead.y) > data.height(ahead.x, ahead.y) + 1.6 or not data.inside(ahead.x, ahead.y, 20.0):
		yaws[i] += 3.0 * dt * (1.0 if i % 2 == 0 else -1.0)
		go = p
	yaws[i] += bends[i] * dt
	_put(i, go, 26.0)


func _draw_map(top: TopPilot) -> void:
	for z in range(0, LandlordPilot.G, 2):
		var s := ""
		for x in LandlordPilot.G:
			var c := Flow.centre(z * LandlordPilot.G + x)
			s += " " if TopPilot._to_edge(c) < 0.0 else "#" if boss.pilot.top_at(c.x, c.y) > data.height(c.x, c.y) + 8.5 else "x" if top.shut(c) else "."
		print(s)
