class_name Finale
extends Node3D
## The end of an evening, as a photograph: the best of them with Dale's cup in their hand, the others round them the way
## people stand who have not won it, and Dale, who would like it back. Every computer sets it up for itself from the same
## verdict; nothing of it is sent.
##
## Those who have got all the way on a setting that counts hold something else: the trophy that is theirs from then on
## (Trophies). Everybody is happy for once, except one.

const CUP := "res://assets/room/props/cup_1994.glb"
const BALL := "res://assets/room/cup_ball.jpg"
const STEM := 0.098                        ## So far above its bottom it is held.
const PALM := Vector3(0.0, 0.088, 0.026)   ## The trophy stands on the flat of the hand: there, as the hand sees it.
const FLAT := 0.9                          ## Seconds into "facepalm": there the hand is flat.
const SPOT := Vector3(-1.45, 0.0, 5.75)    ## Where the best one stands.
const TOWARDS := Vector3(0.80, 0.0, 0.60)  ## Where all of them look: at the camera.
const FOV := 34.0
const CLOSE := 1.5                         ## Seconds with nothing but the cup.
const BACK := 1.9                          ## Seconds from there to everybody.
## Places as the camera sees them: so far to the right in the picture, so far behind the best one, who has the middle. They
## fill up in this order.
const FRONT: Array[Vector2] = [Vector2(0.66, 0.44), Vector2(-0.66, 0.48), Vector2(1.24, 0.66)]
const REAR: Array[Vector2] = [Vector2(0.34, 1.16), Vector2(-0.97, 1.24), Vector2(0.95, 1.30), Vector2(-0.32, 1.12)]

## Somebody in the picture.
class Pose:
	var slot := -1
	var person: Person
	var base := "idle_stand"
	var acts := []                           ## What they do now and then: clips.
	var next := 0.0
	var acting := 0.0
	var at := Vector2.ZERO
	var watch := true                        ## Looks at the cup. The others look at us.

var on := false
var cup: Node3D                            ## Or whatever it is that is held up.
var prize := ""                            ## The setting whose trophy it is. Empty: Dale's cup.
var _verdict: ScoreBoard.Verdict
var _poses: Array[Pose] = []
var _holder: Person                        ## Has the cup.
var _dale_has := false
var _t := 0.0
var _up := 1.0                             ## 1: held up for everybody to see. 0: held in front of the chest.
var _up_want := 1.0
var _turn := 0.0                           ## When it goes up or down next.
var _who := ""                             ## Who was here when they last lined up.
var _far := 5.0
var _tags: Array[Label3D] = []


func _init() -> void:
	name = "Finale"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	visible = false


func _ready() -> void:
	Game.run.phase_changed.connect(func(p: int) -> void:
		if p != Run.P.OVER:
			end())


## Everybody into the picture. For use inside a cut: the camera is close to the cup at once and then goes back.
func begin() -> void:
	on = true
	visible = true
	_t = 0.0
	Game.crew.tags = false
	_gather()
	_lights(true)
	if prize == "":                            # About the other thing he has said what he had to say.
		Sfx.dale("board_finale_alone" if _dale_has else "board_finale", 2, 5.0)
	Game.room.cam.go(view(), 0.0)
	if cup.visible:
		cup.global_position = place(-0.36, 1.95 if not _dale_has else 1.2, 0.0)
		_look_close()


## Seconds until there is more to see than the cup.
func still_close() -> float:
	return maxf(0.0, CLOSE - _t) if on and cup.visible else 0.0


## The table belongs to somebody else again.
func end() -> void:
	if not on:
		return
	on = false
	visible = false
	for q in _poses:
		if is_instance_valid(q.person):
			q.person.after = Callable()
			q.person.fingers = ""
			q.person.look_to = Vector3.INF
			q.person.drop("bottle")
			for f: String in ["grin", "angry", "blink", "pain"]:
				q.person.feel(f, 0.0)
	for l in _tags:
		l.queue_free()
	_tags.clear()
	_poses.clear()
	_holder = null
	_lights(false)
	for s: int in Game.crew.seats:
		Game.crew.seats[s].person.visible = true
	Game.crew.lent = true                      # Whoever has tidied up before us did not know that they were ours.
	Game.crew.take_back()
	if Game.room.shown:
		Game.main.cut(func() -> void: pass, 0.35)


## The big lamp steps back and somebody turns a light on the winner.
func _lights(on_: bool) -> void:
	var room := Game.room
	room.dim(1, 0.55 if on_ else 1.0)
	room.dim(2, 0.40 if on_ else 1.0)
	if on_:
		var f := TOWARDS.normalized()
		var r := f.cross(Vector3.UP) * -1.0
		room.spotlight(SPOT + f * 3.0 + r * -1.5 + Vector3.UP * 3.0, SPOT + Vector3.UP * 1.45, 1.25, 0.12)
	else:
		room.spotlight(Vector3.ZERO, Vector3.ONE, 0.0)


# --- Who stands where ------------------------------------------------------------------------------------------------------------

## Whoever has only come in while everything was being lost has no place in the room yet, and that may be the best one.
func _gather() -> void:
	_verdict = Game.run.board.verdict
	Game.crew.lent = false
	Game.crew.from_players(true)
	Game.crew.lent = true
	_line_up()


func _line_up() -> void:
	_who = _here()
	_poses.clear()
	var crew := Game.crew
	var v := _verdict
	var order: Array[int] = []                 # Best first.
	var best := -1
	if v:
		var chairs := v.chairs()
		for i in chairs.size():
			if chairs[i] >= 0 and crew.seats.has(chairs[i]):
				order.append(chairs[i])
				if v.list[i].slot == v.mvp and not v.list[i].gone:
					best = chairs[i]
	for s: int in Net.players:
		if not order.has(s) and crew.seats.has(s):
			order.append(s)
	prize = _what_for()
	if best < 0 and prize != "":
		# Nobody to be better than, but this one is not Dale's.
		for s in order:
			if Net.players.has(s) and not Net.players[s].bot:
				best = s
				break
	if best >= 0:
		order.erase(best)
		order.push_front(best)
	_fill(best)
	var places: Array[Vector2] = [Vector2.ZERO]
	places.append_array(FRONT)
	places.append_array(REAR)
	var last := order.size() - 1
	for i in order.size():
		var s := order[i]
		var q := Pose.new()
		q.slot = s
		q.person = crew.person(s)
		q.at = places[i % places.size()]
		_character(q, i, last, s == best, Net.players[s].bot)
		_poses.append(q)
	# Those who only came to watch are at the bar.
	for s: int in crew.seats:
		crew.seats[s].person.visible = s < Crew.GUESTS
	# He stands at the end of the front row and does not take his eyes off it.
	var left := 0.0
	for q in _poses:
		if q.at.y < 0.9:
			left = minf(left, q.at.x)
	crew.open_shop()
	if crew.dale:
		var q := Pose.new()
		q.slot = Fight.DALE
		q.person = crew.dale
		q.at = Vector2(left - (0.60 if left < 0.0 else 0.80), 0.62)
		q.base = "arms_folded"
		q.person.visible = true
		_poses.append(q)
	_dale_has = best < 0
	_measure()
	for q in _poses:
		_put(q)
	_holder = crew.dale if _dale_has else crew.person(best)
	_name_them()
	cup.visible = _holder != null
	if _holder:
		_holder.after = _carry.bind(_holder)
		_holder.fingers = "drink" if prize == "" else "facepalm"
		_holder.fingers_t = 1.0 if prize == "" else FLAT
	_up = 0.0 if _dale_has else 1.0
	_up_want = _up
	_turn = 6.5


## Small names over the heads, those behind a bit higher. The name of the one with the cup is on the paper, in big letters.
func _name_them() -> void:
	for l in _tags:
		l.queue_free()
	_tags.clear()
	for q in _poses:
		if q.slot == Fight.DALE or q.person == _holder or Net.humans() < 2:
			continue
		var l := Crew.tag()
		l.text = Net.players[q.slot].name
		l.modulate = Net.colour(q.slot)
		l.pixel_size = 0.0014
		add_child(l)
		_tags.append(l)
		l.set_meta("pose", q)


func _here() -> String:
	var a := Net.players.keys()
	a.sort()
	return str(a)


## How somebody takes it, by how well they did. It is not the same for all of them.
func _character(q: Pose, i: int, last: int, best: bool, bot: bool) -> void:
	var p := q.person
	var won := Game.run.won
	for f: String in ["grin", "angry", "blink", "pain"]:
		p.feel(f, 0.0)
	if best:
		q.base = "idle_stand"
		q.watch = false
		p.feel("grin", 0.9)
		return
	if bot:
		q.watch = false                          # It does not mind. That is the worst thing about it.
		return
	if prize != "":
		# It belongs to all of them.
		p.feel("grin", 0.8)
		q.base = ["idle_stand", "arms_folded"][i % 2]
		q.acts = ["cheer", "cheer", "drink", "point"] if i % 2 else ["drink", "cheer", "point"]
		q.next = 0.6 + i * 0.45
		return
	if last == 0:                              # Nobody else here.
		q.base = "arms_folded"
		q.acts = ["facepalm"] if not won else ["cheer", "point"]
		return
	match i:
		1:
			q.base = "arms_folded"
			q.acts = ["facepalm"]
			p.feel("angry", 0.65)
		2:
			q.acts = ["drink", "drink", "point"]
			p.feel("grin", 0.15)
		3:
			q.base = "arms_folded"
			q.acts = ["point", "facepalm"]
			p.feel("angry", 0.3)
		_:
			q.base = ["idle_stand", "arms_folded"][i % 2]
			q.acts = [["cheer", "point"], ["facepalm", "point"], ["drink"]][i % 3]
	if i == last:
		q.base = "idle_stand"
		q.acts = ["facepalm"]
		p.feel("angry", 0.0)
		p.feel("pain", 0.25)
	q.next = randf_range(1.8, 6.0) + i * 0.7


func _put(q: Pose) -> void:
	var p := q.person
	p.after = Callable()
	p.fingers = ""
	p.drop("transmitter")
	p.alive = q.slot == Fight.DALE or not Net.players.has(q.slot) or not Net.players[q.slot].bot
	# The camera is not in front of them but beside them, so who stands further back has to stand further out.
	var off := _aside()
	p.position = place(off + (q.at.x - off) * (_far + q.at.y) / _far, 0.0, q.at.y)
	# Towards us, and a little towards the one in the middle.
	var look := TOWARDS.normalized().rotated(Vector3.UP, q.at.x * 0.24)
	p.rotation = Vector3(0, atan2(-look.x, -look.z), 0)
	p.play(q.base, 0.0, 1.0, randf() * 2.0)
	if q.acts.has("drink") and not p.held.has("bottle"):
		p.hold(RoomFx.bottle(), "bottle")
	if q.next <= 0.0:
		q.next = 9999.0


## So far to the right of the best one as the camera sees it, so high, and so far behind them.
static func place(right: float, high: float, behind: float) -> Vector3:
	var f := TOWARDS.normalized()
	return SPOT + Vector3.UP.cross(f) * right - f * behind + Vector3.UP * high


# --- The camera ---------------------------------------------------------------------------------------------------------------------

## So much of the picture's width is free: the paper with the numbers has the rest of it.
static func room_for() -> Vector2:
	var full := Game.main.menu.size
	if full.y <= 0.0:
		full = Vector2(1920, 1080)
	return Vector2(30.0, OverPage.sheet_at(full).position.x - 14.0)


## How far away one has to be for all of them to fit in next to the paper.
func _measure() -> void:
	var a := 0.0
	var b := 0.0
	for q in _poses:
		a = minf(a, q.at.x)
		b = maxf(b, q.at.x)
	_span = Vector2(a - (0.62 if _dale_has else 0.36), b + 0.36)        # He holds it next to him.
	var free := room_for()
	var px := (free.y - free.x) / (_span.y - _span.x)
	var full := Game.main.menu.size.y if Game.main.menu.size.y > 0.0 else 1080.0
	_far = clampf(full / (2.0 * tan(deg_to_rad(FOV) * 0.5)) / px, 4.3, 7.4)

var _span := Vector2(-1, 1)


## Pixels to a metre, where they stand.
func _px() -> float:
	return (Game.main.menu.size.y if Game.main.menu.size.y > 0.0 else 1080.0) / (2.0 * tan(deg_to_rad(FOV) * 0.5)) / _far


## So far to the right of the best one the camera stands.
func _aside() -> float:
	var full := Game.main.menu.size
	if full.y <= 0.0:
		full = Vector2(1920, 1080)
	var free := room_for()
	return (full.x * 0.5 - (free.x + free.y) * 0.5) / _px() + (_span.x + _span.y) * 0.5


## Everybody: in the free part of the picture, with the cup right under the heading.
func view() -> RoomCam.View:
	var off := _aside()
	# From the middle of the picture up to there.
	var high := (2.32 if not _dale_has else 1.95) - 0.215 * 2.0 * tan(deg_to_rad(FOV) * 0.5) * _far
	return RoomCam.View.of(place(off, high + 0.12, -_far), place(off, high, 0.0), FOV)


## The cup and nothing else, a bit to the right of the buttons, and slowly further away.
func _look_close() -> void:
	var cam := Game.room.cam
	var f := TOWARDS.normalized()
	var side := Vector3.UP.cross(f)
	var far := (1.0 if prize == "" else 0.66) + 0.16 * _t
	var it := cup.global_transform * Vector3(0.0, _middle(), 0.0) - side * 0.16 * far
	cam.free = true
	cam.aim(it + f * far - Vector3.UP * (0.16 if prize == "" else 0.02) + side * 0.06, it, FOV, far, true)


## How high up the middle of it is.
func _middle() -> float:
	return 0.17 if prize == "" else 0.095


# --- What goes on ---------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	if not on:
		return
	var before := _t
	_t += dt
	if cup.visible and _t < CLOSE:
		_look_close()
	elif before < CLOSE:
		Game.room.cam.go(view(), BACK)
	if _here() != _who or _verdict != Game.run.board.verdict:
		# Somebody has left, or has come to see what is going on. Or the line is slow, and who was the best only gets here now.
		_gather()
		Game.main.cut(func() -> void: Game.room.cam.go(view(), 0.0), 0.35)
		_t = maxf(_t, CLOSE + BACK)
	_turn -= dt
	if _turn <= 0.0 and not _dale_has:
		_up_want = 1.0 - _up_want
		_turn = 4.0 if _up_want > 0.5 else 8.0
	_up = move_toward(_up, _up_want, dt * 1.6)
	var eyes := Game.room.cam.global_position
	var it := cup.global_position + Vector3.UP * _middle()
	for q in _poses:
		var p := q.person
		if not is_instance_valid(p):
			continue
		p.look_to = it if q.watch and p != _holder else eyes
		if q.acting > 0.0:
			q.acting -= dt
			if q.acting <= 0.0:
				p.play(q.base, 0.3)
		q.next -= dt
		if q.next <= 0.0 and not q.acts.is_empty():
			var c: String = q.acts.pick_random()
			if c == "drink" and not p.held.has("bottle") or not p.body.has(c):
				c = "point"
			p.play(c, 0.25)
			q.acting = p.body.secs(c) * (2.0 if c == "cheer" else 1.0) - 0.25
			q.next = q.acting + randf_range(6.0, 14.0)
	for l in _tags:
		var q: Pose = l.get_meta("pose")
		if is_instance_valid(q.person):
			# Those behind have theirs in a line above everybody's heads, and nobody's is behind the cup.
			var p := q.person.spot("Head") + Vector3.UP * 0.25
			if q.at.y > 0.9:
				p.y = maxf(p.y, 2.16)
			elif q.at.x < 0.0:
				p += place(-0.10, 0.0, 0.0) - SPOT
			l.global_position = p
			l.modulate.a = smoothstep(CLOSE + BACK * 0.6, CLOSE + BACK, _t)
			l.outline_modulate.a = 0.85 * l.modulate.a


## The arm with the cup in it, after the clip has had its say. The cup is wherever the fingers really are.
func _carry(_dt: float, p: Person) -> void:
	var k := smoothstep(0.0, 1.0, _up)
	var w := p.global_basis.orthonormalized()
	var right := w.x
	var ahead := -w.z
	var shoulder := p.spot("RightUpperArm")
	var bob := sin(_t * 5.2) * 0.028 * smoothstep(3.6, 0.8, _t) + sin(_t * 1.1) * 0.006
	var high := shoulder + (right * 0.17 + Vector3.UP * (0.54 + bob) + ahead * 0.16) * p.size
	var low := shoulder + (right * -0.04 + Vector3.UP * (-0.20 + bob * 0.4) + ahead * 0.36) * p.size
	var middle := shoulder + (right * 0.24 + Vector3.UP * 0.16 + ahead * 0.42) * p.size
	var at := low.lerp(middle, k).lerp(middle.lerp(high, k), k)
	# Not quite upright: it is heavier than it looks.
	var axis := (Vector3.UP + right * lerpf(-0.10, 0.20, k) + ahead * lerpf(0.10, 0.05, k)).normalized()
	var along := (right * lerpf(-0.75, 0.10, k) + Vector3.UP * lerpf(0.35, 0.75, k) + ahead * lerpf(0.65, 0.35, k)).normalized()
	# The stem is round. So the hand may go round it until it points the way the arm does.
	var g := p.grip("bottle")
	var x := along.cross(axis).normalized()
	var c0 := Basis(x, axis, x.cross(axis))
	var h := g.basis.inverse() * Vector3(0, 1, 0)                          # Where the knuckles are, as the bottle sees it.
	var d := c0.inverse() * along
	var hand := c0 * Basis(Vector3.UP, atan2(d.x, d.z) - atan2(h.x, h.z)) * g.basis.inverse()
	var where := g.origin
	if prize != "":
		# This one has a foot like a brick. It is carried the way a waiter carries something: palm up, fingers pointing away from
		# the head.
		axis = (Vector3.UP + right * 0.05 * k).normalized()
		var out := right * lerpf(-0.60, 0.85, k) + ahead * lerpf(0.80, -0.25, k)
		out = (out - axis * out.dot(axis)).normalized()
		hand = Basis(out.cross(axis), out, axis)
		where = PALM
	var elbow := right * lerpf(0.55, 0.95, k) - Vector3.UP * lerpf(0.75, 0.10, k) - ahead * 0.15
	p.reach("Right", at - hand * (where * p.size), 1.0, elbow)
	p.turn_hand("Right", hand, 1.0)
	var got := p.spot("RightHand") + hand * (where * p.size)
	# Its front is where the camera is.
	var to := Game.room.cam.global_position - got
	to = (to - axis * to.dot(axis)).normalized()
	cup.global_transform = Transform3D(Basis(to.cross(axis), axis, -to).orthonormalized(), got - axis * (STEM if prize == "" else 0.0))


# --- The cup ----------------------------------------------------------------------------------------------------------------------------

## Is this evening worth more than a cup? Nothing in it depends on who asks: all the computers show the same thing.
static func _what_for() -> String:
	var l := Difficulty.at()
	return l.id if Game.run.won and l.counts and HouseRules.in_words() == "" and Trophies.SETS.has(l.id) else ""


## The right thing into the hand of whoever it is.
func _fill(best: int) -> void:
	_open_cup()
	var old := cup.get_node_or_null("Trophy")
	if old:
		old.free()
	(cup.get_child(0) as Node3D).visible = prize == ""
	if prize == "":
		return
	var t := Trophies.figure(prize, _engraving(best))
	t.name = "Trophy"
	# Under this lamp it shows what the cup shows, and it has to be seen from six metres away.
	var metal := t.get_meta("metal") as ShaderMaterial
	metal.set_shader_parameter("t_room", load(BALL))
	metal.set_shader_parameter("level", 9.0)
	cup.add_child(t)


## Everybody finds their own name on it. It is this evening that it says, even if it is not the first one they have won.
func _engraving(best: int) -> Dictionary:
	var run := Game.run
	var slot := Net.my_slot if run.counts() or not Net.players.has(best) else best
	var b := run.build_of(slot)
	return {"name": Net.players[slot].name if Net.players.has(slot) else "", "car": b.car if b else "", "people": Net.humans(), "secs": int(run.lasted),
		"date": Time.get_date_string_from_system()}


func _open_cup() -> void:
	if cup:
		return
	cup = Node3D.new()
	add_child(cup)
	cup.add_child(Node3D.new())
	if ResourceLoader.exists(CUP):
		var n := (load(CUP) as PackedScene).instantiate() as Node3D
		var silver := ShaderMaterial.new()
		silver.shader = preload("res://room/silver.gdshader")
		for k: String in ["diff", "nor", "arm"]:
			silver.set_shader_parameter("t_" + k, Surfaces.tex("cup", k))
		silver.set_shader_parameter("t_room", load(BALL))
		for m in n.find_children("*", "MeshInstance3D", true, false):
			var mi := m as MeshInstance3D
			mi.material_override = silver
			mi.layers = Room.LAYER | Room.LOOSE
		cup.get_child(0).add_child(n)


## Behind the loading screen: the cup once, in front of the room's camera.
func rehearse(on_: bool) -> void:
	_open_cup()
	visible = on_
	cup.visible = on_
	if on_:
		cup.global_position = Game.room.cam.global_transform * Vector3(0.3, -0.2, -1.6)
