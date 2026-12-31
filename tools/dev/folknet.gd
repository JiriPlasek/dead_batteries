extends Node
## Those who live on the floor, with other people at the table: a host, a guest, and one who comes in the middle of it. The host
## lets one kind after the other loose on the guest's car. Every copy of the game writes down what it sees and what happens to its
## own car, and the host compares. Started by folknet.sh, all of them without a picture.
##   --role=host|guest|late --port=27700 --flag=<file that says when to come> [--who=spider,squad,teeth,fly,rat,roach,late]

var role := ""
var me: Car
var horde: Horde
var data: MapData
var at := Vector3.ZERO                 ## Where the guest's car stands.
var room := 0.0
var bad := 0
var hurt := 0.0
var last_hurt := 0.0
var over := false
var here: Dictionary[String, bool] = {}           ## On the host: whose game is ready.
var said: Dictionary[String, Dictionary] = {}     ## On the host: what the others have seen this time.


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	role = App.opt("role", "host")
	Profile.data["name"] = role
	Profile.data["car"] = App.opt("car", "repo")
	Net.join_failed.connect(func(why: String) -> void:
		print(role, " JOIN FAILED ", why)
		get_tree().quit(1))
	Net.session_ended.connect(func(why: String) -> void:
		print(role, " SESSION ENDED ", why)
		get_tree().quit())
	Game.cars.hurt_by.connect(func(slot: int, much: float, _from: Vector3) -> void:
		if slot == Net.my_slot and Game.my_car():
			hurt += much
			last_hurt = Net.now()
			Game.my_car().hp = Game.my_car().max_hp())
	var port := int(App.opt("port", "27700"))
	if role == "host":
		print("host ", error_string(Net.host(true, port)))
		while Net.humans() < 2:
			await get_tree().process_frame
		await _secs(0.5)
		Game.run.start(2)
		while Game.run.phase in [Run.P.PLACE, Run.P.INTRO, Run.P.IDLE]:
			_put_down()
			await get_tree().process_frame
		Game.run.stage = 2
		Game.run._go(Run.P.WAVE, 9, 9000.0)
	else:
		while role == "late" and not FileAccess.file_exists(App.opt("flag", "")):
			await _secs(0.25)
		Net.join("127.0.0.1", port)
		await Net.joined
		print(role, " joined as ", Net.my_slot)
	while Game.my_car() == null or Game.run.phase != Run.P.WAVE:
		Game.run.stage = 2
		_put_down()
		await _secs(0.2)
	Game.driver.car = null
	horde = Game.horde
	data = Game.arena.map.data
	me = Game.my_car()
	me.control.clear()
	if role != "host":
		_here.rpc_id(1, role)
		while not over:
			await _secs(0.5)
		await _secs(0.5)
		get_tree().quit()
		return
	_widest()
	print("host the widest place: %.0v, %.0f m to all sides" % [at, room])
	while not here.has("guest"):
		await _secs(0.2)
	for who in App.opt("who", "spider,squad,teeth,fly,rat,roach,late").split(","):
		await _nobody()
		await call("_" + who)
	print("FOLKNET %d bad" % bad)
	_over.rpc()
	await _secs(1.0)
	get_tree().quit()


@rpc("any_peer", "call_remote", "reliable")
func _here(who: String) -> void:
	here[who] = true


@rpc("authority", "call_local", "reliable")
func _over() -> void:
	over = true


func _put_down() -> void:
	if Game.placing.puts.has(Net.my_slot):
		Game.placing.puts[Net.my_slot].clicked = true


func _secs(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _tell(good: bool, what: String) -> void:
	print("%s  %s" % ["GOOD" if good else "BAD ", what])
	bad += 0 if good else 1


static func _flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func _widest() -> void:
	for gx in range(-180, 181, 10):
		for gz in range(-180, 181, 10):
			if not horde.flow.on_land(gx, gz) or not horde.flow.can_stand(gx, gz):
				continue
			var y := data.height(gx, gz)
			var r := 60.0
			for a in 24:
				var d := Vector2.from_angle(a * TAU / 24.0)
				var k := 2.0
				while k < r:
					var x := gx + d.x * k
					var z := gz + d.y * k
					if data.is_blocked(x, z) or data.is_hole(x, z) or not data.inside(x, z, 12.0) or absf(data.height(x, z) - y) > 1.2:
						r = k
						break
					k += 2.0
			if r > room:
				room = r
				at = Vector3(gx, y, gz)


## Host: an empty floor.
func _nobody() -> void:
	var d := Game.run.director
	d._pool.clear()
	d._rushes.clear()
	d._guests.clear()
	horde.wipe()
	await _secs(0.4)
	horde.folk.clear()


func _park(p: Vector3, yaw := 0.0) -> void:
	me.control.clear()
	me.place(Transform3D(Basis(Vector3.UP, yaw), data.on_ground(p.x, p.z) + Vector3.UP * 0.4), Vector3.ZERO)
	me.safe = 0.0


## Host: everybody looks at this for so long, and then says what there was to see. `arg` is whatever they have to know.
func _look(what: String, secs: float, arg := 0) -> void:
	said.clear()
	_watch.rpc(what, at, Net.now() + secs, arg)


func _heard(n: int) -> bool:
	var t0 := Net.now()
	while said.size() < n and Net.now() < t0 + 40.0:
		await _secs(0.1)
	return said.size() >= n


@rpc("authority", "call_local", "reliable")
func _watch(what: String, where: Vector3, until: float, arg: int) -> void:
	if me == null:
		return
	at = where
	hurt = 0.0
	# The guest stands in the middle, everybody else well away from it.
	_park(at if role == "guest" else at + Vector3(4.0 if role == "late" else 0.0, 0.0, 46.0))
	var r: Dictionary = await call("_see_" + what, until, arg)
	r["hurt"] = hurt
	if multiplayer.is_server():
		said[role] = r
	else:
		_says.rpc_id(1, role, r)


@rpc("any_peer", "call_remote", "reliable")
func _says(who: String, r: Dictionary) -> void:
	said[who] = r


func _guest() -> Car:
	for s: int in Net.players:
		if Net.players[s].name == "guest":
			return Game.cars.get_car(s)
	return null


func _spawn(id: String, x: float, z: float) -> Foe:
	return horde.spawn(id, data.on_ground(at.x + x, at.z + z))


# --- The spider: the same mark on both, it lands where that was, and only the guest gets the web ------------------------------------

func _see_spider(until: float, _arg: int) -> Dictionary:
	var s := horde.folk.spiders
	var r := {"mark": Vector3.INF, "land": 0.0, "warned": 0.0, "off": 99.0, "thread": 0.0, "webbed": 0.0, "hit": 0.0}
	var mine := -1
	while Net.now() < until:
		await get_tree().physics_frame
		for id: int in s._lines:
			var l := s._lines[id]
			var f: Foe = horde.foes.get(id)
			if f == null:
				continue
			if l.go <= 0.0 and f.state == Foe.S.HANG:
				r["thread"] = maxf(float(r["thread"]), l.top.y - f.show.y)
				if role == "guest" and mine < 0 and f.show.y - data.height(f.show.x, f.show.z) < 6.0 and _flat(me.global_position, l.foot) > 1.0:
					_park(l.foot)              # Right under it.
			elif l.go > 0.0 and mine < 0:
				mine = id
				r["mark"] = l.to
				r["land"] = l.land
				r["warned"] = l.land - Net.now()
			if id == mine and l.judged and float(r["off"]) > 90.0:
				r["off"] = _flat(f.show, l.to)
		var g := _guest()
		if g and g.webbed > 0.0:
			r["webbed"] = float(r["webbed"]) + 1.0 / 120.0
		if hurt > 0.0 and float(r["hit"]) == 0.0:
			r["hit"] = Net.now()
	return r


func _spider() -> void:
	horde.calm = false
	_look("spider", 12.0)
	await _secs(0.5)
	_spawn("spider", 12.0, 0.0)
	await _heard(2)
	var h := said["host"]
	var g := said["guest"]
	_tell((g["mark"] as Vector3).distance_to(h["mark"]) < 0.05 and absf(float(g["land"]) - float(h["land"])) < 0.05 and float(g["warned"]) > 0.8 and float(g["off"]) < 0.3 and float(g["thread"]) > 3.0,
		"spider: the guest's mark is %.2f m from the host's, it lands %.3f s apart; the guest has %.2f s of warning, it comes down %.2f m from the mark; %.0f m of thread" % [
		(g["mark"] as Vector3).distance_to(h["mark"]), absf(float(g["land"]) - float(h["land"])), g["warned"], g["off"], g["thread"]])
	_tell(float(g["hurt"]) > 0.0 and float(h["hurt"]) <= 0.0 and float(g["webbed"]) > 0.8 and float(h["webbed"]) > 0.6 and absf(float(g["hit"]) - float(g["land"])) < 0.25,
		"spider: guest %.0f health, host %.0f; hit %.2f s after it landed; the web on the guest's car: %.1f s for him, %.1f s for the host" % [
		g["hurt"], h["hurt"], float(g["hit"]) - float(g["land"]), g["webbed"], h["webbed"]])


# --- Plastic soldiers: one volley on both ---------------------------------------------------------------------------------------------

## arg 1: the guest drives off as soon as the lines stand still. The rocket misses him then; one of the bullets may not.
func _see_squad(until: float, arg: int) -> Dictionary:
	var s := horde.folk.soldiers
	var r := {"shout": 0.0, "due": 0.0, "held": 0.0, "first": 0.0, "last": 0.0, "n": 0, "close": 99.0, "rocket": 99.0}
	var known: Dictionary[int, bool] = {}
	while Net.now() < until:
		await get_tree().physics_frame
		var now := Net.now()
		if float(r["first"]) > 0.0 and now > float(r["first"]) + 2.0:
			break
		for o: Soldiers.Order in s._orders.values():
			if float(r["shout"]) == 0.0:
				r["shout"] = now
				r["due"] = o.at
			if float(r["held"]) == 0.0 and o.point != Vector3.INF:
				r["held"] = now
				if arg == 1 and role == "guest":
					me.control.throttle = 1.0
					me.control.boost = true
		for x in Game.shots.shots:
			if x.by == "bazooka" or x.by == "rifleman":
				var what := "rocket" if x.by == "bazooka" else "close"
				r[what] = minf(float(r[what]), x.pos.distance_to(me.middle()))
			if known.has(x.get_instance_id()) or not (x.by in ["rifleman", "bazooka"]):
				continue
			known[x.get_instance_id()] = true
			if int(r["n"]) == 0:
				r["first"] = now
			if now < float(r["first"]) + 1.0:
				r["n"] = int(r["n"]) + 1
				r["last"] = now
	me.control.clear()
	return r


func _squad() -> void:
	var stayed := 0.0
	for how in 2:
		await _nobody()
		horde.calm = false
		_look("squad", 16.0, how)
		await _secs(0.5)
		for i in 5:
			_spawn("rifleman", (i - 2) * 1.8, -30.0)
		_spawn("bazooka", 0.0, -32.0)
		await _heard(2)
		var h := said["host"]
		var g := said["guest"]
		var good := int(g["n"]) == 6 and int(h["n"]) == 6 and float(g["last"]) - float(g["first"]) < 0.06 and absf(float(g["first"]) - float(g["due"])) < 0.2 and absf(float(g["due"]) - float(h["due"])) < 0.01
		_tell(good and float(h["hurt"]) <= 0.0 and (float(g["hurt"]) > 20.0 if how == 0 else float(g["hurt"]) < stayed * 0.55),
			"squad: the guest hears them %.2f s before they fire, their lines stand still for %.2f s; %d shots within %.0f ms, %.0f ms after the time that was said (host: %d within %.0f ms); a guest who %s loses %.0f health, the host %.0f (bullets %.1f m and rocket %.1f m from the middle of his car)" % [
			float(g["due"]) - float(g["shout"]), float(g["first"]) - float(g["held"]), g["n"], (float(g["last"]) - float(g["first"])) * 1000.0, (float(g["first"]) - float(g["due"])) * 1000.0,
			h["n"], (float(h["last"]) - float(h["first"])) * 1000.0, ["stays", "drives off when they do"][how], g["hurt"], h["hurt"], g["close"], g["rocket"]])
		stayed = float(g["hurt"])


# --- Teeth: they hold on to the guest until the spring has run down ----------------------------------------------------------------------

func _see_teeth(until: float, _arg: int) -> Dictionary:
	var r := {"states": "", "held": 0.0, "from": 0.0, "till": 0.0, "due": 0.0, "gap": 0.0}
	var was := -1
	var guest := _guest().slot
	while Net.now() < until:
		await get_tree().physics_frame
		for f in horde.list:
			if f.def.id != "teeth" or not f.alive:
				continue
			if f.state != was:
				was = f.state
				r["states"] = str(r["states"]) + " " + str(Foe.S.keys()[was]).to_lower()
			if f.rides == guest:
				if float(r["from"]) == 0.0:
					r["from"] = Net.now()
					r["due"] = f.due
				r["till"] = Net.now()
				r["held"] = float(r["till"]) - float(r["from"])
		if float(r["till"]) > 0.0 and Net.now() > float(r["till"]) + 1.0:
			break
	return r


func _teeth() -> void:
	horde.calm = false
	_look("teeth", 32.0)
	await _secs(0.5)
	_spawn("teeth", 0.0, -20.0)
	await _heard(2)
	var h := said["host"]
	var g := said["guest"]
	# The host may have given the leap up before it hears that the guest has been bitten, and on a busy computer the short
	# fall off the bumper lies between two pictures.
	var same := func(x: Variant) -> String: return str(x).replace(" move held", " held").replace(" thrown", "")
	_tell(float(g["held"]) > 0.8 and absf(float(g["held"]) - float(h["held"])) < 0.4 and float(g["hurt"]) > 8.0 and float(h["hurt"]) <= 0.0 and absf(float(g["due"]) - float(h["due"])) < 0.02 and same.call(g["states"]) == same.call(h["states"]),
		"teeth: on the guest's bumper for %.1f s (host sees %.1f s) and off it %.2f s after the time that was said, %.0f health for him and %.0f for the host; states:%s | host:%s" % [
		g["held"], h["held"], float(g["till"]) - float(g["due"]), g["hurt"], h["hurt"], g["states"], h["states"]])


# --- Flies: gone when the guest pulls the trigger, and they sit down on him ---------------------------------------------------------------

func _see_fly(until: float, arg: int) -> Dictionary:
	var r := {"shots": 0, "hits": 0, "second": 0, "sat": 0, "most": 0, "off": 0, "slipped": 0, "aside": 99.0}
	var s := horde.folk.flies
	var guest := _guest()
	var was := 0
	var g: Content.Gun = Content.guns["nail_gun"]
	var slips0 := s.slipped
	while Net.now() < until:
		await get_tree().physics_frame
		if arg == 1:
			# They sit on him, and he makes a somersault every three seconds.
			var n := guest.riders.size()
			if n > was:
				r["sat"] = int(r["sat"]) + n - was
			r["most"] = maxi(int(r["most"]), n)
			was = n
			if role == "guest" and n > 0 and me.grounded:
				await _secs(1.2)
				var had := me.riders.size()
				await _somersault()
				r["off"] = int(r["off"]) + had - me.riders.size()
				was = me.riders.size()
			continue
		if role != "guest" or int(r["shots"]) >= 30:
			continue
		var best: Foe = null
		for f in s.mine:
			if f.state == Foe.S.MOVE and f.vel.length() < 9.0 and Net.now() > f.blink_at and f.centre().distance_to(me.middle()) > 4.8:
				best = f
		if best == null:
			continue
		r["shots"] = int(r["shots"]) + 1
		var hp := best.hp
		var from := me.middle()
		var dir := (best.centre() - from).normalized()
		me.arsenal._bullet(from, dir, g, 0.5, 0, 0)
		var slips: bool = s._slips.has(best.id)      # Else another one was in the way.
		await _secs(0.12)
		# What is drawn is ahead of what the host says.
		var to := best.centre() - from + s.lie(best, Transform3D(Basis(), Vector3.ZERO), 0.0).origin
		if best.hp < hp:
			r["hits"] = int(r["hits"]) + 1
		elif slips:
			r["aside"] = minf(float(r["aside"]), (to - dir * to.dot(dir)).length())
		await _secs(0.25)
	r["slipped"] = s.slipped - slips0
	return r


func _somersault() -> void:
	me.control.jump = true
	me.control.jump_pressed = true
	await _secs(0.12)
	me.control.jump = false
	await _secs(0.06)
	me.control.pitch = -1.0
	me.control.throttle = 1.0
	me.control.jump = true
	me.control.jump_pressed = true
	await _secs(0.1)
	me.control.clear()
	await _secs(0.8)


func _fly() -> void:
	horde.calm = true
	_look("fly", 26.0)
	await _secs(0.5)
	for i in 3:
		_spawn("fly", (i - 1) * 3.0, -20.0)
	await _heard(2)
	var h := said["host"]
	var g := said["guest"]
	_tell(int(g["shots"]) >= 20 and int(g["hits"]) <= int(g["shots"]) * 0.35 and absi(int(h["slipped"]) - (int(g["shots"]) - int(g["hits"]))) <= 2 and float(g["aside"]) > 0.9,
		"flies: %d single shots of the guest, dead on: %d hit, the host has seen %d get out of the way; on the guest's screen they are at least %.1f m aside after 0.12 s" % [g["shots"], g["hits"], h["slipped"], g["aside"]])
	horde.calm = false
	_look("fly", 20.0, 1)
	await _heard(2)
	h = said["host"]
	g = said["guest"]
	_tell(int(g["sat"]) >= 3 and int(h["sat"]) >= int(g["sat"]) - 2 and int(g["off"]) >= 2 and float(g["hurt"]) > 5.0 and float(h["hurt"]) <= 0.0,
		"flies: sat down on the guest %d times (host sees %d), up to %d at once, %d shaken off by somersaults; %.0f health in 20 s" % [g["sat"], h["sat"], g["most"], g["off"], g["hurt"]])


# --- The rat: the trap comes past at the same time for both, and he can jump over it ---------------------------------------------------------

## arg 0: he stands still. 1: he jumps. 2: he shoots at it from its left and from its right.
func _see_rat(until: float, arg: int) -> Dictionary:
	var s := horde.folk.rats
	var r := {"told": 0.0, "at": 0.0, "hit": 0.0, "swept": 0, "cleared": 0, "burst": 0.0, "left": 0.0, "right": 0.0, "trap": Vector3.ZERO, "spine": 0}
	var swept := s.swept
	var cleared := s.cleared
	var jumped := false
	var shot := 0
	while Net.now() < until:
		await get_tree().physics_frame
		var f: Foe = null
		for x in horde.list:
			if x.def.id == "rat" and x.alive:
				f = x
		if f == null:
			continue
		r["spine"] = f.spine.size()
		var l := s._look(f)
		if f.state == Foe.S.RISE or role != "guest":
			if f.state == Foe.S.RISE and l.burst and float(r["burst"]) == 0.0:
				r["burst"] = Net.now()
			if role != "guest":
				if l.act == Rats.SWING and float(r["told"]) == 0.0:
					r["told"] = Net.now()
					r["at"] = l.at
				continue
		if arg == 2:
			if f.state == Foe.S.MOVE and shot < 2:
				# From three metres to its left, then to its right.
				var side := Vector3(-cos(f.show_yaw), 0.0, sin(f.show_yaw)) * (1.0 if shot == 0 else -1.0)
				var hp := f.hp
				horde.hit(f, 40.0, 0, -side, 0.0, me.slot)
				r["left" if shot == 0 else "right"] = hp - f.hp
				shot += 1
				await _secs(0.5)
			continue
		if l.act == Rats.SWING and float(r["told"]) == 0.0:
			r["told"] = Net.now()
			r["at"] = l.at
		if arg == 1 and not jumped and float(r["at"]) > 0.0 and Net.now() > float(r["at"]) - 0.38:
			jumped = true
			me.control.jump = true
			me.control.jump_pressed = true
		if s.swept > swept and float(r["hit"]) == 0.0:
			r["hit"] = Net.now()
			r["trap"] = l.trap
	me.control.clear()
	r["swept"] = s.swept - swept
	r["cleared"] = s.cleared - cleared
	return r


func _rat() -> void:
	var s := horde.folk.rats
	for how in 2:
		await _nobody()
		horde.calm = true
		_look("rat", 8.0, how)
		await _secs(0.4)
		# So that the guest's car stands to its right, as far away as its trap comes.
		var f := _spawn("rat", 0.0, -30.0)
		var t0 := Net.now()
		while f.state == Foe.S.RISE and Net.now() < t0 + 5.0:
			await get_tree().physics_frame
		await _secs(0.3)
		f.yaw = 0.0
		f.pos = data.on_ground(at.x - 6.2, at.z - Rats.HIPS * f.size)
		f.vel = Vector3.ZERO
		s._minds[f.id].lost = true
		s._minds[f.id].lost_at = Net.now()
		await _secs(0.5)
		s._swing(f, s._minds[f.id], Net.now())
		await _heard(2)
		var h := said["host"]
		var g := said["guest"]
		_tell(absf(float(g["at"]) - float(h["at"])) < 0.01 and absf(float(g["burst"]) - float(h["burst"])) < 0.25 and float(h["hurt"]) <= 0.0
			and (int(g["swept"]) == 1 and float(g["hurt"]) > 10.0 if how == 0 else int(g["swept"]) == 0 and int(g["cleared"]) == 1 and float(g["hurt"]) <= 0.0),
			"rat: comes through the floor %.2f s apart; the guest hears of the swing %.2f s before the trap is past its nose; he %s: hit %d times%s, over it %d times, %.0f health" % [
			absf(float(g["burst"]) - float(h["burst"])), float(g["at"]) - float(g["told"]), ["stands beside it", "jumps"][how], g["swept"],
			" (%.2f s before that)" % (float(g["at"]) - float(g["hit"])) if int(g["swept"]) > 0 else "", g["cleared"], g["hurt"]])
	await _nobody()
	horde.calm = true
	_look("rat", 6.0, 2)
	await _secs(0.3)
	var f := _spawn("rat", 0.0, -20.0)
	var hp := f.hp
	await _heard(2)
	var g := said["guest"]
	_tell(roundi(g["left"]) == 60 and roundi(g["right"]) == 40 and absf(hp - f.hp - 100.0) < 1.0, "rat: a shot of 40 by the guest takes %.0f from its left and %.0f from its right; on the host it has lost %.0f in all" % [g["left"], g["right"], hp - f.hp])


# --- The light -------------------------------------------------------------------------------------------------------------------------------

func _see_roach(until: float, arg: int) -> Dictionary:
	var r := {"near": 0, "on": 0, "far": 0, "n": 0, "left": 0}
	var guest := _guest()
	# arg: in so many milliseconds the light goes on.
	var on := until - 5.0
	while Net.now() < on:
		await get_tree().physics_frame
	r["on"] = guest.riders.size()
	for f in horde.list:
		if f.alive and _flat(f.show, guest.global_position) < 14.0:
			r["near"] = int(r["near"]) + 1
	while Net.now() < on + 0.7:
		await get_tree().physics_frame
	r["left"] = guest.riders.size()
	while Net.now() < on + 3.0:
		await get_tree().physics_frame
	for f in horde.list:
		if f.alive:
			r["n"] = int(r["n"]) + 1
			r["far"] = int(r["far"]) + (1 if _flat(f.show, guest.global_position) > 14.0 else 0)
	return r


func _roach() -> void:
	horde.calm = false
	_look("roach", 17.0)
	var on := Net.now() + 12.0
	await _secs(0.3)
	horde.lights(false)
	for i in 14:
		_spawn("roach", cos(i * TAU / 14.0) * 22.0, sin(i * TAU / 14.0) * 22.0)
	while Net.now() < on:
		await get_tree().physics_frame
	horde.lights(true)
	await _heard(2)
	var h := said["host"]
	var g := said["guest"]
	_tell(int(g["near"]) >= 5 and int(g["on"]) >= 1 and int(g["left"]) == 0 and int(g["far"]) >= int(g["n"]) - 1 and absi(int(g["far"]) - int(h["far"])) <= 1,
		"roaches: light on with %d of them within 14 m of the guest and %d on his car; after 0.7 s %d are left on it, after 3 s %d of %d are further away than that (host: %d of %d)" % [
		g["near"], g["on"], g["left"], g["far"], g["n"], h["far"], h["n"]])


# --- Somebody comes in the middle of it ------------------------------------------------------------------------------------------------------

## Everybody writes down who is there at the same moment. arg 1: but first the others forget all they know, like somebody who has
## only just come, or whose line was dead for a while.
func _see_late(until: float, arg: int) -> Dictionary:
	if arg == 1 and not multiplayer.is_server():
		for f: Foe in horde.list.duplicate():
			horde._drop(f)
		horde.folk.clear()
	while Net.now() < until - 0.5:
		await get_tree().physics_frame
	var r := {}
	for f in horde.list:
		if f.alive:
			var more := 0
			match f.def.id:
				"spider":
					more = 1 if horde.folk.spiders._lines.has(f.id) else 0
				"teeth":
					more = 1 if f.node is TeethModel else 0
				"rat":
					more = f.spine.size()
			r[f.id] = [f.def.id, f.state, f.pos if multiplayer.is_server() else f.show, f.vel.length(), more, f.rides]
	return r


func _late() -> void:
	var f := FileAccess.open(App.opt("flag", ""), FileAccess.WRITE)
	f.store_string("come")
	f.close()
	horde.calm = true
	for i in 5:
		_spawn("roach", -20.0 + i * 3.0, -26.0)
	for i in 3:
		_spawn("fly", i * 3.0, -20.0)
	for i in 4:
		_spawn("rifleman", 16.0 + i * 2.0, -24.0)
	_spawn("bazooka", 20.0, -26.0)
	_spawn("spider", -12.0, 4.0)
	_spawn("spider", 14.0, 6.0)
	_spawn("teeth", 0.0, -30.0)
	_spawn("rat", -24.0, 10.0)
	var t0 := Net.now()
	while Net.humans() < 3 and Net.now() < t0 + 60.0:
		await _secs(0.2)
	while Net.now() < t0 + 90.0 and not here.has("late"):
		await _secs(0.2)
	await _secs(1.0)
	for k in 3:
		_look("late", [3.0, 9.0, 4.0][k] as float, k / 2)
		if k == 1:
			horde.calm = false
			for i in 6:
				_spawn("roach", -9.0 + i * 3.0, -14.0)
		await _heard(3)
		for who: String in ["guest", "late"]:
			var r: Dictionary = said.get(who, {})
			var h := said["host"]
			var missing := 0
			var other := 0
			var astray := 0
			var riding := 0
			var worst := 0.0
			var odd := ""
			var kinds: Dictionary[String, bool] = {}
			for id: Variant in h:
				if id is String:
					continue
				var a: Array = h[id]
				if not r.has(id):
					missing += 1
					odd += " no %s" % a[0]
					continue
				var b: Array = r[id]
				kinds[str(a[0])] = true
				if int(a[1]) != int(b[1]):
					other += 1
					odd += " %s %s/%s" % [a[0], Foe.S.keys()[int(a[1])], Foe.S.keys()[int(b[1])]]
				# They see everything a little late.
				var off := maxf(0.0, (a[2] as Vector3).distance_to(b[2]) - float(a[3]) * 0.2)
				if off > worst:
					worst = off
				if off > 1.0:
					odd += " %s %.1f m" % [a[0], off]
				if int(a[5]) != int(b[5]):
					astray += 1
					odd += " %s rides %d/%d" % [a[0], a[5], b[5]]
				riding += 1 if int(a[5]) >= 0 else 0
				if int(a[4]) != int(b[4]):
					odd += " %s %d/%d" % [a[0], a[4], b[4]]
			_tell(missing == 0 and other <= 3 and worst < 2.5 and astray <= 1 and kinds.size() >= (7 if k == 0 else 3),
				"%s, %s: %d of %d there (%d kinds), %d in another state just then, at most %.1f m from where the host has them; %d ride on a car, %d of them not for him; %.0f health%s" % [
				["peace", "they bite", "all forgotten and seen anew"][k], who, h.size() - 1 - missing, h.size() - 1, kinds.size(), other, worst, riding, astray, r.get("hurt", -1.0), " |" + odd if odd else ""])
