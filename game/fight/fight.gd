class_name Fight
extends Node
## More than one finger on the same thing. Everybody who wants something goes round the table to the open floor and whoever
## is left standing takes it home. All quarrels are settled at once; hitting somebody from another quarrel only pushes them.
## Whoever owns a fighter decides what happened to it, the host decides when it is over.

signal changed
signal told(what: String, slot: int, by: int)       ## For the screen: hit, blocked, parried, dodged, snap, down, out, won.

enum F { NONE, CALL, COUNT, GO, OVER }
enum Out { MISSED, PARRIED, BLOCKED, OPENED, SHOVED, HIT, FELLED, OUT }

const CALL_SECS := 5.5                     ## The vote sinks in, up out of the table, what they have to say, over to the floor.
const SINKS_IN := 1.1
const SHOUTING := 2.2                      ## All close-ups together.
const COUNT_SECS := 6.0                    ## Time to put money on it. Only the last three of them are counted.
const BAND := 3.0                          ## The band strikes up so long before the bell.
const LONG := 60.0                         ## After this long everything hurts twice as much...
const LAST := 84.0                         ## ...and after this long the one who looks better wins.
const AFTER_SECS := 4.6
const STAKE := 50                          ## The smallest bet. Whoever has more puts down a fifth of it.
const BETS_UNTIL := 8.0                    ## Those who only watch can still bet so long after the bell. Who fights can back himself until it rings.
const DALE := 8                            ## Fights for himself when nobody else will.
const FLOOR := Rect2(-4.2, 4.3, 8.4, 5.7)
const TABLE_LIGHT := 0.45                  ## The table steps back, the open floor steps forward.
const STRIPS := 1.25
const SEND_EVERY := 4
const ELBOWS := 0.72                       ## Nobody gets closer than this to somebody who only watches.
## Where each quarrel has its place, and where people stand who have come to look.
const MIDDLES: Array[Array] = [[Vector3(0, 0, 7.1)], [Vector3(-2.1, 0, 7.1), Vector3(2.1, 0, 7.1)],
	[Vector3(-2.5, 0, 6.2), Vector3(2.5, 0, 6.2), Vector3(0, 0, 8.6)], [Vector3(-2.4, 0, 5.9), Vector3(2.4, 0, 5.9), Vector3(-2.4, 0, 8.5), Vector3(2.4, 0, 8.5)]]
const LOOKERS: Array[Vector3] = [Vector3(-4.35, 0, 9.2), Vector3(4.3, 0, 4.7), Vector3(4.15, 0, 8.9), Vector3(-2.2, 0, 4.12), Vector3(2.4, 0, 4.12), Vector3(-4.2, 0, 4.7), Vector3(1.6, 0, 9.9), Vector3(-1.2, 0, 9.95), Vector3(0.0, 0, 4.12)]

class Quarrel:
	var prize := 0
	var slots: Array[int] = []
	var winner := -1                       ## Still nobody when it is done: they have all left.
	var done := false
	var since := 0.0                       ## The last one but one fell then. Let it sink in.
	var last := -1                         ## Both went down at once: who takes it.

class Looker:
	var slot := 0
	var person: Person
	var spot := Vector3.ZERO
	var base := "arms_folded"
	var acting := 0.0
	var next := 0.0                        ## When a bottle is at hand again.

class Bottle:
	var from := Vector3.ZERO
	var vel := Vector3.ZERO
	var t := 0.0
	var by := 0
	var node: Node3D
	var spin := Vector3.ZERO

var phase := F.NONE
var quarrels: Array[Quarrel] = []
var all: Dictionary[int, Fighter] = {}
var lookers: Dictionary[int, Looker] = {}
var bottles: Array[Bottle] = []
var bets: Dictionary[int, Array] = {}      ## Who has money on somebody: on whom, in which quarrel, how much, how many times that they win.
var _band := false                         ## It is playing.
var _cocky: Array[int] = []                ## Host: machines that will put money on themselves.
var t_go := 0.0
var t_over := INF
var fx: RoomFx
var xray: XRay
var eye := FightCam.new()
var _walls: Array[Rect2] = []
var _tick := 0
var _punches := 0                          ## Presses since the last tick.
var _blows: Array[Array] = []              ## What of ours has landed in this step: who, with what, how hard, with how much breath, is the limb whole.
var _said := 0.0
var _shot := 0
var _saying: Array = []                    ## In a close-up: the words, whose they are, and their slot.
var _slow_out := INF                       ## When time picks up again, for the ear.
var _chant: AudioStreamPlayer3D
var _cheer := 0.0


func _init() -> void:
	name = "Fight"
	Game.fight = self
	process_priority = 30


func _ready() -> void:
	Net.player_left.connect(_on_left)


func on() -> bool:
	return phase != F.NONE


func me() -> Fighter:
	return all.get(Net.my_slot)


func title_of(slot: int) -> String:
	return "Dale" if slot == DALE else (Net.players[slot].name if Net.players.has(slot) else "?")


static func tint(slot: int) -> Color:
	return Color("d9c08a") if slot == DALE else Net.colour(slot)


func quarrel_of(slot: int) -> Quarrel:
	for q in quarrels:
		if q.slots.has(slot):
			return q
	return null


## Seconds since the bell. Negative: not yet.
func clock() -> float:
	return Net.now() - t_go


func overtime() -> bool:
	return clock() > LONG


# --- From the vote to the bell ------------------------------------------------------------------------------------------------------

## Host: these people want the same things. `list` is made of [prize, [slot, slot...]].
func call_out(list: Array[Array]) -> void:
	_call.rpc(list, Net.now() + CALL_SECS + COUNT_SECS)


@rpc("authority", "call_local", "reliable", 5)
func _call(list: Array[Array], t: float) -> void:
	clear()
	t_go = t
	t_over = INF
	for x in list:
		var q := Quarrel.new()
		q.prize = int(x[0])
		q.slots.assign(x[1])
		quarrels.append(q)
	phase = F.CALL
	_shot = 0
	Game.run.spoils.to_blows()
	changed.emit()


## The way to the floor, cut like a film. Everything hangs on the common clock, so nobody gets there before the others.
func _film() -> void:
	var t := Net.now() - (t_go - COUNT_SECS - CALL_SECS)
	if _shot == 0 and t > SINKS_IN:
		_shot = 1
		Game.main.to_fight()
	var q := quarrel_of(Net.my_slot)
	if q == null:
		q = quarrels[0]
	var n := mini(q.slots.size(), 3)
	var into := t - (CALL_SECS - SHOUTING)
	if into < 0.0 or n == 0:
		return
	var i := mini(int(into / (SHOUTING / n)), n - 1)
	if _shot < 2 + i:
		_shot = 2 + i
		_shout(q.slots[i], i)


func _shout(slot: int, i: int) -> void:
	var p: Person = Game.crew.dale if slot == DALE else Game.crew.person(slot)
	if p == null:
		return
	_saying = [["MINE.", "NO. MINE.", "YOU'RE BOTH WRONG."][i], title_of(slot), slot]
	Game.main.new_scene()
	Game.main.cut(func() -> void:
		Game.room.enter()
		Game.crew.tags = false
		p.feel("angry", 1.0)
		var fwd := -p.global_basis.z.normalized()
		var side := p.global_basis.x.normalized() * (0.45 if i % 2 == 0 else -0.45)
		var head := p.global_position + Vector3.UP * 1.56 * p.size
		if i % 2 == 0 and slot != DALE:
			# A fist on the table takes a head down with it.
			head += fwd * 0.22 - Vector3.UP * 0.16
			var at := head + fwd * 1.55 + side - Vector3.UP * 0.02
			Game.room.cam.go(RoomCam.View.of(at, head - Vector3.UP * 0.12, 46.0, 1.55), 0.0)
			Game.room.cam.go(RoomCam.View.of(at - fwd * 0.18, head - Vector3.UP * 0.12, 42.0, 1.4), 1.2)
			Game.crew.act(slot, "slam_table")
			_fist(slot)
			Game.room.spotlight(head + fwd * 1.1 - side * 1.6 + Vector3.UP * 0.7, head - Vector3.UP * 0.1, 1.2)
		elif slot == DALE:
			# Past his microphone. The shirt is white: a third of the light does.
			side = p.global_basis.x.normalized() * 0.95
			var at := head + fwd * 1.0 + side + Vector3.UP * 0.04
			var to := head - Vector3.UP * 0.13
			Game.room.cam.go(RoomCam.View.of(at, to, 34.0, 1.35), 0.0)
			Game.room.cam.go(RoomCam.View.of(at.lerp(head, 0.15), to, 31.0, 1.15), 1.2)
			p.play("point", 0.1, 1.0)
			Game.room.spotlight(head + fwd * 1.5 + side * 0.25 + Vector3.UP * 0.55, head + fwd * 0.1 - Vector3.UP * 0.1, 0.42, 0.25)
		else:
			var at := head + fwd * 1.35 + side - Vector3.UP * 0.10
			Game.room.cam.go(RoomCam.View.of(at, head - Vector3.UP * 0.08, 40.0, 1.35), 0.0)
			Game.room.cam.go(RoomCam.View.of(at - fwd * 0.22, head - Vector3.UP * 0.06, 36.0, 1.15), 1.2)
			Game.crew.act(slot, "point")
			Game.room.spotlight(head + fwd * 1.1 - side * 1.6 + Vector3.UP * 0.7, head - Vector3.UP * 0.1, 1.2), 0.12)
	Sfx.at("pain_f" if _woman(p.id) else "grunt_m", p.global_position + Vector3.UP * 1.5, 0.0)


## The fist arrives a moment after the clip has begun.
func _fist(slot: int) -> void:
	await get_tree().create_timer(0.433).timeout
	if phase == F.CALL and Game.crew.seats.has(slot):
		Sfx.at("fist_on_table", Crew.over(Game.crew.seats[slot].s, Crew.RIM_IN, Room.RIM_Y), 2.0)
		Game.room.bump(0.07)
		Game.room.cam.shake(0.35)


static func _woman(who: String) -> bool:
	return Content.HUMANS.has(who) and str(Content.HUMANS[who][2]) == "f"


func saying() -> Array:
	return _saying


## Somebody has come in while it was on: they stand and watch.
func catch_up(peer: int) -> void:
	if phase == F.NONE:
		return
	var list: Array[Array] = []
	for q in quarrels:
		list.append([q.prize, q.slots, q.winner, q.done])
	var state := {}
	for f: Fighter in all.values():
		state[f.slot] = [f.hp, f.breath, f.wear, f.broken, f.state, f.pos.x, f.pos.z, f.yaw]
	_join_in.rpc_id(peer, list, t_go, phase, state, bets)


@rpc("authority", "call_remote", "reliable")
func _join_in(list: Array[Array], t: float, phase_: int, state: Dictionary, bets_: Dictionary[int, Array]) -> void:
	clear()
	bets = bets_
	t_go = t
	t_over = INF
	for x in list:
		var q := Quarrel.new()
		q.prize = int(x[0])
		q.slots.assign(x[1])
		q.winner = int(x[2])
		q.done = x[3]
		quarrels.append(q)
	phase = F.CALL
	_shot = 9
	if phase_ == F.CALL:
		return
	Game.main.cut(func() -> void:
		Game.room.enter()
		_line_up())
	phase = phase_ as F
	for s: int in state:
		var f: Fighter = all.get(s)
		if f == null:
			continue
		var a: Array = state[s]
		f.hp = float(a[0])
		f.breath = float(a[1])
		for b: String in a[2]:
			f.wear[b] = float((a[2] as Dictionary)[b])
		for b: String in a[3]:
			f.broken[b] = true
		f.pos = Vector3(float(a[5]), 0, float(a[6]))
		f.yaw = float(a[7])
		f.hear(f.pos, Vector3.ZERO, f.yaw)
		if int(a[4]) == Fighter.S.OUT:
			f.set_state(Fighter.S.OUT)
			f.person.play("ko_back", 0.0, 1.0, 2.4)
			f.person.alive = false
			f.person.feel("blink", 1.0)
		elif int(a[4]) == Fighter.S.WON:
			f.set_state(Fighter.S.WON)
			f.person.play("win_pose", 0.0)
	changed.emit()


## All settled: everybody back round the table, looking the way they look now.
func done() -> void:
	if phase == F.NONE:
		return
	Sfx.music("", 1.0)
	Game.main.cut(func() -> void:
		clear()
		Game.main.among("over_table"))


## Everybody to their places. Seen by nobody: there is a cut in the picture.
func _line_up() -> void:
	phase = F.COUNT
	_saying = []
	Game.main.spoils.shut()
	Game.main.new_scene()
	Game.room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)
	Game.crew.lent = true
	Game.crew.tags = false
	if fx == null:
		fx = RoomFx.new()
		Game.room.add_child(fx)
	if xray == null:
		xray = XRay.new()
		Game.room.add_child(xray)
	_find_walls()
	lights(1.0)
	var middles := MIDDLES[clampi(quarrels.size(), 1, 4) - 1]
	for i in quarrels.size():
		var q := quarrels[i]
		var middle: Vector3 = middles[i % middles.size()]
		var n := q.slots.size()
		for k in n:
			var s := q.slots[k]
			var p: Person = Game.crew.dale if s == DALE else Game.crew.person(s)
			if p == null:
				continue
			var f := Fighter.new()
			f.slot = s
			f.who = p.id
			f.title = title_of(s)
			f.group = i
			f.person = p
			f.size = p.size
			f.peer = 1 if s == DALE or not Net.players.has(s) else Net.players[s].peer
			f.owned = f.peer == multiplayer.get_unique_id()
			var a := TAU * k / n + (0.0 if n == 2 else 0.5)
			f.pos = middle + Vector3(cos(a), 0, sin(a)) * (1.15 if n < 4 else 1.7)
			f.yaw = Fighter.yaw_to(middle - f.pos)
			f.hear(f.pos, Vector3.ZERO, f.yaw)
			for b: String in Moves.BONES:
				f.wear[b] = Moves.BONES[b]
			if f.owned and (s == DALE or Net.players[s].bot):
				f.bot = FightBot.new(f, 0.62, 0.52) if s == DALE else FightBot.new(f, randf_range(0.4, 0.75), randf_range(0.25, 0.6))
			p.visible = true
			p.look_to = Vector3.INF
			p.drop("transmitter")
			p.after = _last_word.bind(f)
			p.feel("angry", 0.8)
			p.play("fight_idle", 0.0, 1.0, randf())
			all[s] = f
	for f: Fighter in all.values():
		f.target = _pick_rival(f)
	var k := 0
	for s: int in Game.crew.seats:
		if not all.has(s):
			_look_on(s, Game.crew.person(s), LOOKERS[k % LOOKERS.size()])
			k += 1
	if Game.crew.dale and not all.has(DALE):
		_look_on(DALE, Game.crew.dale, LOOKERS[k % LOOKERS.size()])
	eye.begin(self)
	if me() and me().bot == null:
		Profile.stat("fights", 1)
	_band = false
	_cocky.clear()
	if multiplayer.is_server():
		for s: int in all:
			if Net.players.has(s) and Net.players[s].bot and randf() < 0.4:
				_cocky.append(s)
	Sfx.dale("fight_start", 3, 5.0)
	changed.emit()


func _look_on(slot: int, p: Person, at: Vector3) -> void:
	if p == null:
		return
	var l := Looker.new()
	l.slot = slot
	l.person = p
	l.spot = at
	l.base = ["arms_folded", "cheer", "idle_stand"][randi() % 3]
	p.visible = true
	p.after = Callable()
	p.drop("transmitter")
	p.position = at
	p.rotation.y = Fighter.yaw_to(Vector3(0, 0, 7.1) - at)
	p.play(l.base, 0.0, 1.0, randf())
	lookers[slot] = l


## The marks on the floor and on the faces stay until the evening is over.
func wipe() -> void:
	clear()
	if fx:
		fx.clear()


## The room's lamps, for a fight or for an ordinary evening. `level` dims all of it.
func lights(level: float) -> void:
	var here := phase in [F.COUNT, F.GO, F.OVER]
	Game.room.dim(1, level * (TABLE_LIGHT if here else 1.0))
	Game.room.dim(2, level * (STRIPS if here else 1.0))
	Game.room.dim(3, level)


## Back to normal, in the middle of it if need be.
func clear() -> void:
	if xray:
		xray.stop()
	for f: Fighter in all.values():
		if is_instance_valid(f.person):
			f.person.after = Callable()
			f.person.over_w = 0.0
			f.person.rate = 1.0
			f.person.fade(0.0)
			f.person.feel("angry", 0.0)
			f.person.feel("pain", 0.0)
	for l: Looker in lookers.values():
		if is_instance_valid(l.person):
			l.person.fade(0.0)
	for b in bottles:
		b.node.queue_free()
	bottles.clear()
	all.clear()
	lookers.clear()
	quarrels.clear()
	bets.clear()
	if fx:
		fx.settle()
	phase = F.NONE
	_saying = []
	_slow_out = INF
	_cheer = 0.0
	Sfx.level(_chant, 0.0)
	lights(1.0)
	if Game.crew:
		Game.crew.take_back()
	changed.emit()


## Behind the loading screen: one of everything a fight can show, so that the first bone costs nothing.
func rehearse() -> void:
	if fx == null:
		fx = RoomFx.new()
		Game.room.add_child(fx)
	if xray == null:
		xray = XRay.new()
		Game.room.add_child(xray)
	var at := Game.room.cam.global_transform * Vector3(0.0, 0.0, -2.0)
	fx.blood(at, Vector3.UP, 6)
	fx.spit(at, Vector3.UP, 4)
	fx.teeth(at, Vector3.UP, 1)
	fx.glass(at, Vector3.UP)
	fx.dust(at)
	fx.mark(at, 0.3, 0, 0.0)
	var bottle := RoomFx.bottle()
	bottle.position = at
	fx.add_child(bottle)
	get_tree().create_timer(1.0).timeout.connect(bottle.queue_free)
	for s: int in Game.crew.seats:
		var f := Fighter.new()
		f.slot = s
		f.who = Game.crew.person(s).id
		f.person = Game.crew.person(s)
		fx.stain(f.person, "Head", f.person.spot("Head"), 0.12)
		xray.show_break(f, "ribs", Net.now() + 30.0)
		break


# --- The clock ------------------------------------------------------------------------------------------------------------------------------

func _unhandled_input(e: InputEvent) -> void:
	if phase == F.NONE or not listening():
		return
	if e.is_action_pressed(&"punch"):
		_punches += 1
	elif e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		eye.turn((e as InputEventMouseMotion).screen_relative * 0.0021 * Settings.pct("game/mouse_sens"))


func listening() -> bool:
	return Game.room.shown and not Game.main.menu.visible and not Game.main.chat.typing()


func _physics_process(dt: float) -> void:
	if phase == F.NONE:
		return
	_tick += 1
	if phase == F.CALL:
		if Net.now() >= t_go - COUNT_SECS:
			Game.main.cut(func() -> void:
				Game.room.enter()
				_line_up(), 0.25)
		return
	if not _band and Net.now() >= t_go - BAND:
		# It comes in with the bell, however long it took to get everybody into their places.
		_band = true
		Sfx.music("brawl", 0.4, BAND - (t_go - Net.now()))
	if phase == F.COUNT and multiplayer.is_server():
		_bots_bet()
	if phase == F.COUNT and Net.now() >= t_go:
		phase = F.GO
		Sfx.ui("brawl_bell_go")
		changed.emit()
	if phase == F.COUNT:
		_listen()
	if phase in [F.GO, F.OVER]:
		_listen()
		for f: Fighter in all.values():
			f.tick(dt, self)
		# Only now: two blows that land in the same moment both land, whoever comes first in the list.
		var blows := _blows
		_blows = []
		for b in blows:
			_arrive(b[0], b[1], b[2], b[3], b[4])
		if Net.online and _tick % SEND_EVERY == 0:
			for f: Fighter in all.values():
				if f.owned:
					_pose.rpc(f.slot, f.pos.x, f.pos.z, f.yaw, f.vel.x + f.shove.x, f.vel.z + f.shove.z, f.breath)
		_fly(dt)
		if multiplayer.is_server():
			_judge()


## My own hands.
func _listen() -> void:
	var f := me()
	var free := listening()
	if f and f.owned and f.bot == null:
		var w := f.wish
		if not free or phase != F.GO:
			w.move = Vector2.ZERO
			w.punch_held = false
			w.power = false
			w.block = false
			_punches = 0
			if free and betting() and Input.is_action_just_pressed(&"ping"):
				bet(f.slot)
			return
		var v := Input.get_vector(&"steer_left", &"steer_right", &"pitch_up", &"pitch_down", 0.15)
		# As the camera sees it, not as the fighter does.
		w.move = v.rotated(angle_difference(f.yaw, eye.yaw))
		w.punch = w.punch or _punches > 0
		w.punch_held = Input.is_action_pressed(&"punch")
		w.power = Input.is_action_pressed(&"power")
		w.kick = w.kick or Input.is_action_just_pressed(&"kick")
		w.head = w.head or Input.is_action_just_pressed(&"headbutt")
		w.block = Input.is_action_pressed(&"block")
		w.dodge = w.dodge or Input.is_action_just_pressed(&"dodge")
		f.target = eye.rival(f, self)
	elif free and lookers.has(Net.my_slot):
		if _punches > 0:
			_throw()
		if Input.is_action_just_pressed(&"power") and open_quarrels() > 1:
			eye.elsewhere()
		if betting():
			var two := pair()
			if Input.is_action_just_pressed(&"steer_left") and not two.is_empty():
				bet(two[0].slot)
			elif Input.is_action_just_pressed(&"steer_right") and two.size() > 1:
				bet(two[1].slot)
	_punches = 0


## Host: who has won what, and is it over?
func _judge() -> void:
	if phase == F.GO:
		_bots_bet()
		var open := false
		for i in quarrels.size():
			var q := quarrels[i]
			if q.done:
				continue
			var up: Array[int] = []
			for s in q.slots:
				if all.has(s) and all[s].alive():
					up.append(s)
			if up.size() > 1 and clock() > LAST:
				up.sort_custom(func(a: int, b: int) -> bool: return all[a].hp > all[b].hp)
				up.resize(1)
			if up.is_empty() and q.since <= 0.0:
				# Both at once. Whoever fell last had more left.
				for s in q.slots:
					if all.has(s) and (up.is_empty() or all[s].done_t < all[up[0]].done_t - 0.02 or absf(all[s].done_t - all[up[0]].done_t) <= 0.02 and randf() < 0.5):
						up = [s]
				q.last = up[0] if not up.is_empty() else -1
			if up.size() > 1:
				open = true
			elif q.since <= 0.0:
				q.since = Net.now()
				open = true
			elif Net.now() < q.since + SINKS_IN + 0.9 and clock() < LAST:
				open = true
			else:
				_won.rpc(i, up[0] if up.size() == 1 else (q.last if q.slots.has(q.last) else (q.slots[0] if not q.slots.is_empty() else -1)))
		if not open:
			_over.rpc(Net.now() + AFTER_SECS)
	elif phase == F.OVER and Net.now() > t_over:
		t_over = INF
		var winners := {}
		for q in quarrels:
			winners[q.prize] = q.winner
		Game.run.spoils.settled(winners)


@rpc("authority", "call_local", "reliable", 5)
func _won(i: int, slot: int) -> void:
	if i < 0 or i >= quarrels.size():
		return
	quarrels[i].winner = slot
	quarrels[i].done = true
	if all.has(slot):
		var f := all[slot]
		var floored := f.state == Fighter.S.OUT
		f.set_state(Fighter.S.WON)
		f.face = FightCam.front(f.pos) + PI + 0.25
		if floored:
			# Both went down at once, and this one gets up first.
			f.person.alive = true
			f.person.feel("blink", 0.0)
			f.person.play("get_up", 0.1, Fighter.UP_SPEED)
			get_tree().create_timer(1.833 / Fighter.UP_SPEED).timeout.connect(func() -> void:
				if all.get(slot) == f and f.state == Fighter.S.WON:
					f.person.play("win_pose", 0.25))
		else:
			f.person.play("win_pose", 0.25)
		f.person.feel("angry", 0.0)
		f.person.feel("grin", 1.0)
	if all.has(slot) and (open_quarrels() == 0 or eye.follows(self, i)):
		eye.look_at_winner(all[slot])
	told.emit("won", slot, -1)
	_pay_out(i, slot)
	Sfx.ui("ko_bell" if quarrels.size() > 1 else "brawl_bell_over")
	Sfx.at("crowd_cheer", Vector3(0, 1.6, 7.0), 0.0)
	if slot == Net.my_slot:
		Profile.stat("fights_won", 1)
	for l: Looker in lookers.values():
		_react(l, "cheer")
	if slot == DALE:
		Sfx.dale("fight_dale_wins", 3, 6.0)
	elif not all.has(DALE):
		Sfx.dale("fight_win", 2, 6.0)
	changed.emit()


@rpc("authority", "call_local", "reliable", 5)
func _over(t: float) -> void:
	phase = F.OVER
	t_over = t
	changed.emit()


func _on_left(slot: int, _who: String) -> void:
	if phase == F.NONE:
		if Game.run.phase != Run.P.IDLE:
			Game.crew.send_home(slot)
		return
	for q in quarrels:
		q.slots.erase(slot)
	if xray and xray.on(slot):
		xray.stop()
	all.erase(slot)
	lookers.erase(slot)
	for f: Fighter in all.values():
		if f.target and f.target.slot == slot:
			f.target = nearest_rival(f)
	Game.crew.send_home(slot)


# --- Doing -----------------------------------------------------------------------------------------------------------------------------------

## The owner of a fighter starts something.
func act(f: Fighter, what: String, extra := Vector2.ZERO) -> void:
	f.begin(what, extra)
	if Net.online:
		_act.rpc(f.slot, what, extra, f.pos.x, f.pos.z, f.yaw, Net.now())


@rpc("any_peer", "call_remote", "reliable", 5)
func _act(slot: int, what: String, extra: Vector2, x: float, z: float, y: float, t: float) -> void:
	var f: Fighter = all.get(slot)
	if f == null or f.owned or multiplayer.get_remote_sender_id() != f.peer or not extra.is_finite():
		return
	if f.state in [Fighter.S.OUT, Fighter.S.WON]:
		return
	f.hear(Vector3(x, 0, z), f.net_vel, y)
	f.begin(what, extra, Net.now() - t)


@rpc("any_peer", "call_remote", "unreliable_ordered", 4)
func _pose(slot: int, x: float, z: float, y: float, vx: float, vz: float, breath: float) -> void:
	var f: Fighter = all.get(slot)
	if f and not f.owned and multiplayer.get_remote_sender_id() == f.peer and is_finite(x + z + y + vx + vz + breath):
		f.hear(Vector3(x, 0, z), Vector3(vx, 0, vz), y)
		f.breath = clampf(breath, 0.0, 100.0)


## The blow of one of ours has got to where it was going.
func strike(f: Fighter) -> void:
	_blows.append([f, f.move, f.power, f.breath, f.fit(f.move.limb)])


## Who is there?
func _arrive(f: Fighter, m: Moves.Move, power: float, wind: float, whole: bool) -> void:
	var best: Fighter
	var least := INF
	for o: Fighter in all.values():
		if o == f or not o.standing():
			continue
		var d := o.pos - f.pos
		var gap := d.length()
		if gap > m.reach * (f.size + o.size) * 0.5 + 0.34:
			continue
		var off := absf(angle_difference(f.yaw, Fighter.yaw_to(d)))
		if off > 0.8:
			continue
		var score := gap + off * 0.6 - (0.9 if o == f.target else 0.0) + (0.5 if o.group != f.group else 0.0)
		if score < least:
			least = score
			best = o
	if best == null:
		# Thin air costs as much again. Whoever only hits out runs dry.
		f.breath = maxf(0.0, f.breath - m.cost)
		return
	if best.owned:
		_land(f.slot, best.slot, m.id, power, wind, whole, Net.now())
	else:
		# They have been hit before they could hit, on this screen. Their machine gets to know it later, and by then their
		# blow may have been sent off already: that one comes too late.
		if best.state == Fighter.S.HIT and not best.landed and best.group == f.group:
			best.spoiled = true
		_land.rpc_id(best.peer, f.slot, best.slot, m.id, power, wind, whole, Net.now())


## Somebody says they have hit one of ours. That is for us to say.
@rpc("any_peer", "call_remote", "reliable", 5)
func _land(a_: int, v_: int, what: String, power: float, wind: float, whole: bool, at: float) -> void:
	var a: Fighter = all.get(a_)
	var v: Fighter = all.get(v_)
	var m := Moves.of(what)
	# In slow motion nobody is hit again, except by what landed at the very moment it began.
	if v == null or m == null or not v.owned or not v.standing() or phase != F.GO or (v.crawling() and v.crawl_from < at - 0.001):
		return
	if a and multiplayer.get_remote_sender_id() not in [0, a.peer]:
		return
	if a and a.spoiled and a.state == Fighter.S.HIT and a.move and a.move.id == what:
		return
	var rival := a == null or a.group == v.group
	var d := (v.pos - a.pos if a else v.pos - Vector3(0, 0, 7)).normalized()
	var dmg := m.damage * (lerpf(0.5, 1.0, power) if what == "heavy" else 1.0) * (Moves.SLAP if wind < Moves.SPENT else 1.0) * (2.0 if overtime() else 1.0)
	var wear := m.bone * (lerpf(0.35, 1.0, power) if what == "heavy" else 1.0)
	if not whole:
		dmg *= 0.45
		wear *= 0.4
	var part: String = m.parts[randi() % m.parts.size()]
	# The shin meets whichever leg is in front.
	if part == "leg_l" and randf() < 0.35:
		part = "leg_r"
	# Caught in the middle of a blow of their own: an arm is in the way.
	var arm := v.move.limb if v.state == Fighter.S.HIT and v.move else ("arm_r" if v.state == Fighter.S.CHARGE else "")
	if arm.begins_with("arm") and what in ["cross", "hook", "heavy"] and randf() < 0.5:
		part = arm
	var out := Out.HIT
	var snap := ""
	var facing := absf(angle_difference(v.yaw, Fighter.yaw_to(-d))) < 1.25
	if v.state == Fighter.S.DODGE and v.t > Moves.DODGE_SAFE.x and v.t < Moves.DODGE_SAFE.y:
		out = Out.MISSED
	elif not rival:
		out = Out.SHOVED
	elif v.state == Fighter.S.BLOCK and facing and not m.through and not part.begins_with("leg"):
		if v.t < Moves.PARRY and v.sharp and what != "bottle":
			out = Out.PARRIED
		else:
			out = Out.BLOCKED
			v.breath -= dmg * 1.7
			part = "arm_l" if randf() < 0.5 else "arm_r"
			wear *= 0.6
			if v.breath <= 0.0 or (what == "heavy" and power > 0.85):
				out = Out.OPENED
			dmg *= 0.15
	if out in [Out.HIT, Out.BLOCKED, Out.OPENED]:
		v.hp -= dmg
		if v.wear.has(part):
			v.wear[part] = v.wear[part] - wear
			if v.wear[part] <= 0.0 and not v.broken.has(part) and m.bone >= 8.0:
				snap = part
		if v.hp <= 0.0:
			out = Out.OUT
			if snap == "" and m.bone >= 16.0:
				snap = "skull"
		elif out == Out.HIT and ((what == "heavy" and power > 0.6) or what == "upper"):
			out = Out.FELLED
	v.hp = maxf(v.hp, 0.0)
	v.breath = maxf(v.breath, 0.0)
	var stun := 0.0
	# Open the way it looked to whoever hit them: they saw it a line's length later than it was, and their blow took as
	# long again to get here.
	var wide := v.open() or v.open_to > Net.now() - 2.0 * clampf(Net.now() - at, 0.0, 0.15) - 0.001
	if out == Out.HIT:
		v.row = v.row + 1 if v.state == Fighter.S.HURT or v.up_t < Moves.FRESH else 1
		stun = (maxf(m.stun, 0.7) if m.stun >= 0.6 else m.stun * (lerpf(0.4, 1.0, power) if what == "heavy" else 1.0)) * (Moves.ROW[v.row - 1] if v.row <= Moves.ROW.size() else 0.0)
		if wind < Moves.SPENT:
			stun *= 0.6
		if wide:
			stun = maxf(stun, Moves.WIDE)
		# Whoever has been parried or had their arms knocked down stays open for as long as they earned it.
		if v.state == Fighter.S.HURT and (v.hurt_clip == "stagger" or v.row > Moves.ROW.size()):
			stun = maxf(stun, v.secs - v.t)
	_took.rpc(v_, a_, what, out, part, snap, v.hp, v.breath, power, stun, wide and out == Out.HIT, d.x, d.z, Net.now())


## What happened to somebody. The same picture for everybody.
@rpc("any_peer", "call_local", "reliable", 5)
func _took(v_: int, a_: int, what: String, out: int, part: String, snap: String, hp: float, breath: float, power: float, stun: float, wide: bool, dx: float, dz: float, t: float) -> void:
	var v: Fighter = all.get(v_)
	var a: Fighter = all.get(a_)
	var m := Moves.of(what)
	if v == null or m == null or multiplayer.get_remote_sender_id() not in [0, v.peer] or v.state in [Fighter.S.OUT, Fighter.S.WON]:
		return
	v.hp = hp
	v.breath = breath
	v.breath_t = 0.0
	var dir := Vector3(dx, 0, dz)
	var at := v.part_at(part)
	var mine := Net.my_slot in [v_, a_]
	var hard := (lerpf(0.4, 1.0, power) if what == "heavy" else 1.0)
	match out:
		Out.MISSED:
			if a:
				a.thrown = Moves.THROWN
			told.emit("dodged", v_, a_)
			return
		Out.PARRIED:
			Sfx.at("parry_clang", at, 0.0)
			fx.spit(v.part_at("arm_l"), -dir, 8)
			v.freeze = 0.08
			v.breath = minf(100.0, v.breath + 25.0)
			if a and a.alive():
				a.reel("stagger", 1.25)
				a.shove = dir * -1.6
				a.freeze = 0.08
			told.emit("parried", v_, a_)
			if mine:
				Game.room.cam.shake(0.5)
				Inputs.rumble(0.7, 0.3, 0.12)
			return
		Out.SHOVED:
			v.shove = dir * m.push * 1.2
			Sfx.at("block_hit", at, -4.0)
			if v.state in [Fighter.S.READY, Fighter.S.BLOCK, Fighter.S.CHARGE]:
				v.reel("hit_body", 0.3)
			told.emit("shoved", v_, a_)
			return
		Out.BLOCKED:
			if a:
				a.thrown = Moves.THROWN
			v.shove = dir * m.push * 0.7
			v.freeze = m.freeze * 0.7
			Sfx.at("block_arms" if randf() < 0.5 else "block_hit", at, -1.0)
			fx.spit(at, dir, 4)
			if what == "heavy" and power > 0.5:
				_react_all("crowd_gasp")
			told.emit("blocked", v_, a_)
		Out.OPENED:
			v.reel("stagger", 1.15)
			v.shove = dir * m.push
			v.freeze = 0.08
			Sfx.at("block_arms", at, 2.0)
			Sfx.at("punch_heavy", at, -4.0)
			told.emit("opened", v_, a_)
		Out.HIT, Out.FELLED, Out.OUT:
			v.hits += 1
			v.freeze = m.freeze * hard
			v.shove = dir * m.push * hard * (1.4 if out != Out.HIT else 1.0)
			_blow(v, m, part, at, dir, hard)
			if out == Out.HIT:
				var left := part != "ribs" and (m.limb == "arm_l" or randf() < 0.3)
				var clip := "hit_body" if part == "ribs" or part.begins_with("leg") or part.begins_with("arm") else ("hit_head_r" if left else "hit_head_l")
				if stun >= 0.6:
					clip = "stagger"
				if stun > 0.0:
					v.reel(clip, maxf(stun, 0.1))
				if wide:
					told.emit("counter", v_, a_)
			elif out == Out.FELLED:
				v.set_state(Fighter.S.DOWN, 1.3 + Fighter.LIE)
				v.person.play("knockdown", 0.05)
				_thud(v, 0.433)
				told.emit("down", v_, a_)
			else:
				_knock_out(v, a, dir)
			if v.hits % 3 == 0 or out != Out.HIT:
				v.voice("pain")
			v.person.feel("pain", 1.0)
			told.emit("hit", v_, a_)
	if a and a.state == Fighter.S.HIT:
		a.freeze = m.freeze * hard
	if mine:
		Game.room.cam.shake(m.shake * hard * (1.0 if v_ == Net.my_slot else 0.7))
		Inputs.rumble(0.3 * hard, 0.8 * hard if v_ == Net.my_slot else 0.4, 0.14)
	if snap != "":
		_snap(v, a, snap, at, dir, t)


## Skin, blood, noise.
func _blow(v: Fighter, m: Moves.Move, part: String, at: Vector3, dir: Vector3, hard: float) -> void:
	var id := m.sound
	if part.begins_with("arm"):
		Sfx.at("block_arms", at, 0.0)
	elif m.id in ["cross", "jab"] and randf() < 0.6:
		id = "punch_" + part
	elif m.id in ["hook", "upper", "heavy"]:
		Sfx.at("punch_" + part, at, 0.0)
	elif id == "kick_leg" and randf() < 0.4:
		id = "kick_shin"
	Sfx.at(id, at, lerpf(-5.0, 1.5, hard) + (1.0 if m.damage > 7.0 else 0.0))
	if part in ["nose", "jaw", "skull"]:
		var worn := 1.0 - clampf(float(v.wear.get(part, 0.0)) / float(Moves.BONES.get(part, 20.0)), 0.0, 1.0)
		var n := int(lerpf(3.0, 16.0, hard * clampf(m.damage / 14.0, 0.2, 1.0)) * (0.5 + worn))
		fx.blood(at, (dir + Vector3.UP * 0.35).normalized() * lerpf(1.5, 3.4, hard), n)
		fx.spit(at, dir * 1.4 + Vector3.UP * 0.4, 3)
		if v.stains < 6 and (worn > 0.35 or v.broken.has(part)) and randf() < 0.6:
			v.stains += 1
			fx.stain(v.person, "Head", at + Vector3(randf_range(-0.02, 0.02), randf_range(-0.03, 0.01), 0), randf_range(0.045, 0.08))
	elif part == "ribs":
		fx.spit(v.part_at("jaw"), v.fwd() + Vector3.UP * 0.3, 5)


## Time stands almost still for two people, and one of them can see why.
func _snap(v: Fighter, a: Fighter, part: String, at: Vector3, dir: Vector3, t: float) -> void:
	v.broken[part] = true
	v.wear[part] = 0.0
	v.crawl_until = t + Moves.BREAK_SECS
	v.crawl_from = t
	if a:
		a.crawl_until = t + Moves.BREAK_SECS
		a.crawl_from = t
	v.freeze = 0.0
	Sfx.at("bone_break_" + part.get_slice("_", 0), at, 2.0)
	fx.blood(at, dir * 2.2 + Vector3.UP, 14 if part in ["nose", "jaw", "skull"] else 5)
	match part:
		"jaw":
			fx.teeth(at, dir * 1.6 + Vector3.UP * 1.4, 3)
		"nose":
			fx.stain(v.person, "Head", at - Vector3.UP * 0.025, 0.105)
			fx.stain(v.person, "UpperChest", at - Vector3.UP * 0.28 * v.size, 0.20)
	if a and a.slot == Net.my_slot or v.slot == Net.my_slot or eye.looks_on(self, v.group):
		if part == "nose":
			# Nothing much to see inside a nose. Plenty comes out of it.
			fx.blood(at, v.fwd() * 1.4 + Vector3.UP * 0.7, 26)
			eye.look_inside(v, part, t + Moves.BREAK_SECS * 0.8)
		elif Settings.on("access/xray"):
			xray.show_break(v, part, t + Moves.BREAK_SECS)
			eye.look_inside(v, part, t + Moves.BREAK_SECS)
			Sfx.ui("bone_xray")
		Sfx.ui("slowmo_in")
		_slow_out = t + Moves.BREAK_SECS - 0.42
		if a and a.slot == Net.my_slot:
			Profile.stat("bones", 1)
	told.emit("snap:" + part, v.slot, a.slot if a else -1)
	_react_all("crowd_ooh")
	if Net.now() > _said:
		_said = Net.now() + 9.0
		var no := PackedStringArray()
		if _woman(v.who) or not part.begins_with("arm"):
			no.append("He'll")
		if part in ["nose", "jaw", "skull"]:
			no.append("bend")
			no.append("breadstick")
		Sfx.dale("fight_bone", 1, 9.0, no)


func _knock_out(v: Fighter, a: Fighter, dir: Vector3) -> void:
	v.set_state(Fighter.S.OUT)
	var back := absf(angle_difference(v.yaw, Fighter.yaw_to(-dir))) < 1.6
	v.person.play("ko_back" if back else "ko_front", 0.06)
	v.person.alive = false
	v.person.feel("angry", 0.0)
	v.person.feel("blink", 1.0)
	_thud(v, 1.167 if back else 1.0)
	v.crawl_until = maxf(v.crawl_until, Net.now() + 0.5)
	told.emit("out", v.slot, a.slot if a else -1)
	_react_all("crowd_cheer")
	if v.slot == DALE:
		Sfx.dale("fight_dale_loses", 3, 3.0)
	elif a == null or a.slot != DALE:
		Sfx.dale("fight_ko", 2, 3.0, PackedStringArray(["He's"]) if _woman(v.who) else PackedStringArray())


## The floor, when the body gets there.
func _thud(v: Fighter, after: float) -> void:
	var gone := func() -> bool: return not all.has(v.slot) or not is_instance_valid(v.person)
	while not gone.call() and v.t < after and v.state in [Fighter.S.DOWN, Fighter.S.OUT]:
		await get_tree().physics_frame
	if gone.call() or v.state not in [Fighter.S.DOWN, Fighter.S.OUT]:
		return
	var at := v.person.spot("Chest")
	at.y = 0.02
	Sfx.at("body_fall_concrete", at, 2.0)
	fx.dust(at)
	Game.room.bump(0.03)
	if v.slot == Net.my_slot or (me() and me().target == v):
		Game.room.cam.shake(0.8)
	if v.state == Fighter.S.OUT:
		fx.pool(v.person.spot("Head"))


# --- Looking on ---------------------------------------------------------------------------------------------------------------------------------

func _react(l: Looker, clip: String) -> void:
	if l.acting > 0.0:
		return
	l.person.play(clip, 0.2)
	l.acting = l.person.body.secs(clip) * (2.0 if clip == "cheer" else 1.0)


## The more there are and the worse it looks, the louder they get.
func _crowd() -> void:
	if _chant == null:
		_chant = Sfx.loop3d("crowd_chant_loop", Game.room)
		_chant.position = Vector3(0, 1.6, 6.5)
	var least := 100.0
	for f: Fighter in all.values():
		least = minf(least, f.hp)
	var up := phase == F.GO and lookers.size() > 1
	_cheer = move_toward(_cheer, (0.25 + 0.6 * (1.0 - least / 100.0)) * minf(1.0, lookers.size() / 4.0) if up else 0.0, get_process_delta_time() * 0.7)
	Sfx.level(_chant, _cheer * (0.35 if xray.busy() else 1.0))


func _react_all(noise: String) -> void:
	Sfx.at(noise, Vector3(0, 1.6, 7.0), -2.0)
	for l: Looker in lookers.values():
		if randf() < 0.6:
			_react(l, ["cheer", "facepalm", "cheer", "point"].pick_random())


## The two a watcher is looking at, in the order of the bars at the top.
func pair() -> Array[Fighter]:
	var out: Array[Fighter] = []
	if eye.watched:
		out.append(eye.watched)
		if eye.watched.target:
			out.append(eye.watched.target)
			if out[1].slot < out[0].slot:
				out.reverse()
	return out


func open_quarrels() -> int:
	var n := 0
	for q in quarrels:
		n += int(not q.done)
	return n


## Is there still time for me to put money on somebody? Whoever fights can only back himself, once, and only until the bell.
func betting() -> bool:
	return bets_close() > 0.0 and Game.run.money_of(Net.my_slot) > 0 and not (all.has(Net.my_slot) and bets.has(Net.my_slot))


## Seconds left for my bet, whether I have the money or not.
func bets_close() -> float:
	if phase not in [F.COUNT, F.GO]:
		return 0.0
	return BETS_UNTIL - clock() if lookers.has(Net.my_slot) else (-clock() if all.has(Net.my_slot) else 0.0)


## What somebody puts down: a fifth of the purse, and at least fifty if it holds that much.
func stake(slot: int) -> int:
	var purse := Game.run.money_of(slot)
	return mini(purse, maxi(STAKE, roundi(purse * 0.02) * 10))


func bet(on_: int) -> void:
	_bet.rpc(Net.my_slot, on_)


## Everybody sees who has faith in whom.
@rpc("any_peer", "call_local", "reliable", 5)
func _bet(slot: int, on_: int) -> void:
	var from := multiplayer.get_remote_sender_id()
	if not phase in [F.COUNT, F.GO] or not Net.players.has(slot) or (from != 0 and Net.players[slot].peer != from) or not all.has(on_):
		return
	if (on_ != slot or clock() > 1.0) if all.has(slot) else (not lookers.has(slot) or clock() > BETS_UNTIL + 1.0):
		return
	var i := all[on_].group
	var much := stake(slot)
	if quarrels[i].done or much <= 0 or (bets.has(slot) and int(bets[slot][0]) == on_):
		return
	bets[slot] = [on_, i, much, quarrels[i].slots.size() - 1]
	if slot == Net.my_slot:
		Sfx.ui("bet_placed")
	elif on_ == slot and quarrels[i].slots.has(Net.my_slot):
		Sfx.ui("vote_clash")
	if lookers.has(slot):
		_react(lookers[slot], "point")


## Host: machines like a flutter, too.
func _bots_bet() -> void:
	if _tick % 50 != 0 or clock() > BETS_UNTIL:
		return
	if not _cocky.is_empty() and clock() > 2.0 - COUNT_SECS and clock() < -0.3:
		var c: int = _cocky.pop_back()
		_bet.rpc(c, c)
		return
	if lookers.is_empty():
		return
	var s: int = lookers.keys().pick_random()
	if Net.players.has(s) and Net.players[s].bot and not bets.has(s) and not all.is_empty():
		_bet.rpc(s, int(all.keys().pick_random()))


## The others lose what they put in. Somebody has left? Then nobody has lost anything.
func _pay_out(i: int, winner: int) -> void:
	for s: int in bets:
		var b := bets[s]
		if int(b[1]) != i or not all.has(int(b[0])) or winner < 0:
			continue
		var gain := int(b[2]) * int(b[3]) if int(b[0]) == winner else -int(b[2])
		if multiplayer.is_server():
			Game.run.tip(s, gain)
			Game.run.board.bet(s, gain)
		if s == Net.my_slot:
			told.emit("bet:%d" % gain, s, winner)


## Something to do for those who only came to look.
func _throw() -> void:
	var l := lookers[Net.my_slot]
	if Net.now() < l.next or phase != F.GO:
		return
	l.next = Net.now() + 3.5
	var f := eye.aimed(self)
	var to := f.part_at("skull") if f else Vector3(0, 1.0, 7.1)
	var from := l.spot + Vector3.UP * 1.65 * l.person.size + (to - l.spot).normalized() * 0.35
	var d := to - from
	var secs := clampf(Vector2(d.x, d.z).length() / 8.0, 0.15, 1.2)
	if f:
		d += (f.vel + f.shove) * secs * 0.6
	_bottle.rpc(Net.my_slot, from, d / secs + Vector3.UP * 4.9 * secs, Net.now() + 0.42)


@rpc("any_peer", "call_local", "reliable", 5)
func _bottle(slot: int, from: Vector3, v: Vector3, t: float) -> void:
	var sender := multiplayer.get_remote_sender_id()
	if phase != F.GO or not lookers.has(slot) or not from.is_finite() or not v.is_finite() or (sender != 0 and Net.players.has(slot) and Net.players[slot].peer != sender):
		return
	var l := lookers[slot]
	l.person.rotation.y = Fighter.yaw_to(v)
	l.acting = 0.0
	l.person.play("throw_bottle", 0.08, 1.25)
	l.acting = 1.0
	await get_tree().create_timer(maxf(0.0, t - Net.now()), false).timeout
	if phase != F.GO:
		return
	var b := Bottle.new()
	b.from = from
	b.vel = v.limit_length(16.0)
	b.by = slot
	b.node = RoomFx.bottle()
	b.spin = Vector3(randf_range(6, 14), randf_range(-3, 3), 0)
	Game.room.add_child(b.node)
	b.node.position = from
	bottles.append(b)
	Sfx.at("bottle_throw", from, 0.0)


func _fly(dt: float) -> void:
	for i in range(bottles.size() - 1, -1, -1):
		var b := bottles[i]
		b.t += dt
		var p := b.from + b.vel * b.t - Vector3.UP * 4.9 * b.t * b.t
		b.node.position = p
		b.node.rotation = b.spin * b.t
		var hit := false
		for f: Fighter in all.values():
			var head := f.part_at("skull")
			if f.standing() and (p.distance_to(head) < 0.24 or (absf(p.x - f.pos.x) + absf(p.z - f.pos.z) < 0.30 and p.y < head.y and p.y > 0.6)):
				hit = true
				if f.owned:
					_land(-1, f.slot, "bottle", 1.0, 100.0, true, Net.now())
				break
		if hit or p.y < 0.03 or absf(p.x) > 6.3 or p.z > 10.5 or b.t > 3.0:
			if not hit and randf() < 0.5:
				Sfx.at("crowd_boo", Vector3(0, 1.6, 7.0), -6.0)
			if hit:
				Sfx.at("bottle_hit", p, 0.0)
			Sfx.at("bottle_break", p, 0.0)
			fx.glass(p, b.vel * 0.25)
			b.node.queue_free()
			bottles.remove_at(i)


# --- Room to move ---------------------------------------------------------------------------------------------------------------------------------

func _find_walls() -> void:
	_walls.clear()
	for d: Dictionary in Game.room.info.get("boxes", []):
		var at: Array = d["at"]
		var h: Array = d["half"]
		if float(at[1]) - float(h[1]) < 1.6:
			_walls.append(Rect2(float(at[0]) - float(h[0]), float(at[2]) - float(h[2]), float(h[0]) * 2.0, float(h[2]) * 2.0))


func keep_inside(f: Fighter) -> void:
	for o: Fighter in all.values():
		if o == f or not o.standing():
			continue
		var d := f.pos - o.pos
		d.y = 0.0
		var least := Fighter.RADIUS * (f.size + o.size)
		if d.length() < least:
			if d.length() < 0.001:
				d = Vector3(0.01, 0, f.slot * 0.01 + 0.01)
			f.pos += d.normalized() * (least - d.length()) * 0.5
	# Those who look on do not step aside.
	for l: Looker in lookers.values():
		var d := Vector2(f.pos.x - l.spot.x, f.pos.z - l.spot.z)
		if d.length() < ELBOWS and d.length() > 0.01:
			d = d.normalized() * ELBOWS
			f.pos.x = l.spot.x + d.x
			f.pos.z = l.spot.z + d.y
	var r := Fighter.RADIUS * f.size
	for w in _walls:
		var g := w.grow(r)
		var p := Vector2(f.pos.x, f.pos.z)
		if g.has_point(p):
			var out: Array[float] = [p.x - g.position.x, g.end.x - p.x, p.y - g.position.y, g.end.y - p.y]
			match out.find(out.min()):
				0: f.pos.x = g.position.x
				1: f.pos.x = g.end.x
				2: f.pos.z = g.position.y
				3: f.pos.z = g.end.y
	f.pos.x = clampf(f.pos.x, FLOOR.position.x, FLOOR.end.x)
	f.pos.z = clampf(f.pos.z, FLOOR.position.y, FLOOR.end.y)
	f.pos.y = 0.0


## At the bell: any of those who are about as near as the nearest. Or everybody would go for the first in the list.
func _pick_rival(f: Fighter) -> Fighter:
	var near := nearest_rival(f)
	var list: Array[Fighter] = []
	for o: Fighter in all.values():
		if near and o != f and o.group == f.group and o.pos.distance_to(f.pos) < near.pos.distance_to(f.pos) + 0.3:
			list.append(o)
	return list.pick_random() if not list.is_empty() else near


func nearest_rival(f: Fighter) -> Fighter:
	var best: Fighter
	var least := INF
	for o: Fighter in all.values():
		if o != f and o.group == f.group and o.alive():
			var d := o.pos.distance_to(f.pos) - (0.6 if o == f.target else 0.0)
			if d < least:
				least = d
				best = o
	return best


# --- The picture ------------------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if phase == F.CALL:
		_film()
		return
	if phase == F.NONE:
		return
	for f: Fighter in all.values():
		f.pose(dt)
		f.person.feel("pain", maxf(0.0, 1.0 - f.t * 1.5) if f.state == Fighter.S.HURT else 0.0)
		if f.target == null or not f.target.alive():
			f.target = nearest_rival(f)
	if Net.now() > _slow_out:
		_slow_out = INF
		Sfx.ui("slowmo_out")
	_crowd()
	for l: Looker in lookers.values():
		if l.acting > 0.0:
			l.acting -= dt
			if l.acting <= 0.0:
				l.person.play(l.base, 0.3)
		var f := _nearest(l.spot)
		if f:
			l.person.look_to = f.pos + Vector3.UP * 1.3
			if l.acting <= 0.0:
				l.person.rotation.y = lerp_angle(l.person.rotation.y, Fighter.yaw_to(f.pos - l.spot), 1.0 - exp(-dt * 2.0))
	eye.update(dt, self)


func _nearest(at: Vector3) -> Fighter:
	var best: Fighter
	for f: Fighter in all.values():
		if f.alive() and (best == null or f.pos.distance_squared_to(at) < best.pos.distance_squared_to(at)):
			best = f
	return best


## After the clip: fists that arrive where the eye thinks they do, and what is broken hangs.
func _last_word(_dt: float, f: Fighter) -> void:
	var p := f.person
	var b := p.body
	if f.state == Fighter.S.HIT and f.move and f.target and f.move.limb.begins_with("arm") and f.target.standing():
		var near := absf(f.t - f.move.at())
		var w := 0.9 * (1.0 - smoothstep(0.03, 0.13, near))
		if w > 0.01 and f.pos.distance_to(f.target.pos) < f.move.reach * (f.size + f.target.size) * 0.5 + 0.35:
			var to := f.target.part_at(f.move.parts[0] if f.move.id != "hook" else "ribs")
			var side := "Left" if f.move.limb == "arm_l" else "Right"
			var from := b.spot(side + "UpperArm")
			p.reach(side, to - (to - from).normalized() * 0.10 * f.size, w, Vector3.DOWN + (Vector3(cos(f.yaw), 0, -sin(f.yaw)) * (-0.8 if side == "Left" else 0.8)))
	var out := f.state == Fighter.S.OUT
	for part: String in f.broken:
		match part:
			"arm_l", "arm_r":
				if out:
					continue
				var s := "Left" if part == "arm_l" else "Right"
				# Hangs from the shoulder, and the wrong way from the elbow.
				var side := Vector3(cos(f.yaw), 0, -sin(f.yaw)) * (-1.0 if s == "Left" else 1.0)
				if f.state != Fighter.S.HIT or f.move == null or f.move.limb != part:
					p.reach(s, b.spot(s + "UpperArm") + (Vector3.DOWN * 0.50 + side * 0.06 + f.fwd() * 0.10) * f.size, 0.85, -f.fwd())
				b.bend(b.bone(s + "LowerArm"), Quaternion(f.fwd(), 0.45 * (1.0 if s == "Left" else -1.0)))
			"jaw":
				b.bend(b.bone("Jaw"), Quaternion(Vector3.UP, 0.16) * Quaternion(f.fwd(), 0.14))
			"leg_l", "leg_r":
				if out:
					continue
				var s := "Left" if part == "leg_l" else "Right"
				b.bend(b.bone(s + "LowerLeg"), Quaternion(f.fwd(), 0.20 * (1.0 if s == "Left" else -1.0)))
