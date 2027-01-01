class_name Crew
extends Node3D
## The regulars round the table: who stands where, and what they are up to. The same people at both sizes: in the room
## they are people, and for whoever drives they are as tall as the sky.

const WAY := 4.05                          ## Feet go round the table this far from its middle...
const ROUND := 1.30                        ## ...and round its corners like this.
const LEG := (WAY - ROUND) * 2.0 + PI * 0.5 * ROUND        ## Once round is four of these; 0 is the middle of the back.
const ONCE := LEG * 4.0
## Where the seats are, in the order they fill up: first the ones that face the menu's camera.
const SPOTS: Array[float] = [0.0, 2.3, LEG * 3.0 + 1.3, LEG + 1.6, -2.3, LEG - 1.3, LEG * 3.0 - 1.6, LEG * 2.0 - 1.25]
const RIM_IN := 0.47                       ## From the feet to the middle of the rim.
const PACE := 1.7                          ## Metres a second round the table.
const COMPANY := 4                         ## Never fewer people than this round a table where something is going on.
const GUESTS := 20                         ## Whoever only watches has a number from here on.
const DALE_AT := Vector3(-5.75, 0, -4.1)
## Off the map a car is as long as a finger, 7 cm. On the map it is smaller. Nobody notices it shrink.
const IN_HAND := 1.04 / CarModels.SIZE

class Seat:
	var slot := 0
	var person: Person
	var s := 0.0                             ## Where on the way round the table.
	var want := 0.0
	var speed := 0.0
	var haste := 1.0
	var turn := 0.0                          ## Turned towards where they are walking.
	var base := "idle_stand"
	var acting := 0.0                        ## Seconds left of something done once.
	var look := Vector3.INF                  ## In the room's own metres.
	var mood := 0.0
	# The hand with the car in it.
	var bending := false
	var hand := Vector3.ZERO                 ## Where the middle of the car should be, in the room's own metres...
	var turned := Basis.IDENTITY             ## ...and how it is turned.
	var held: CarVisual                      ## The car itself. It is wherever the fingers really are.
	var held_size := 1.0
	var held_half := 0.0                     ## From its wheels to its middle.
	var held_long := 0.07                    ## Nose to tail, right now.
	var flick := -1.0                        ## Seconds into letting go of it and switching it on. Below zero: still held.
	var lift := 0.0                          ## The hand leaves, this many metres up.
	var bow := 0.0
	var lie := 0.0
	var close := 0.0
	var miss := 0.0                          ## Metres between the wrist and where it should be.
	var eyes := false                        ## Somebody looks out of this head: only the arm matters...
	var eye := Vector3.ZERO                  ## ...and this is where they look from.
	var pad: Node3D                          ## The transmitter.
	var car: CarVisual                       ## Theirs, waiting on the rim in front of them.
	var car_is := ""

var seats: Dictionary[int, Seat] = {}
var dale: Person
var big := false
var lent := false                          ## Somebody else tells them what to do: there is a fight on.
var tags := false                          ## Names over the heads.
var _tags: Dictionary[int, Label3D] = {}
var _t := 0.0


func _init() -> void:
	name = "Crew"
	Game.crew = self
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


# --- The way round the table ----------------------------------------------------------------------------------------------------

## Feet at a point of the way round the table, facing the table.
static func way(s: float) -> Transform3D:
	s = fposmod(s, ONCE)
	var leg := int(s / LEG)
	var u := s - leg * LEG
	var a := WAY - ROUND
	var p: Vector2
	var into: Vector2
	if u < a:
		p = Vector2(-u, -WAY)
		into = Vector2(0, 1)
	elif u < a + ROUND * PI * 0.5:
		var g := (u - a) / ROUND
		into = Vector2(sin(g), cos(g))
		p = Vector2(-a, -a) - into * ROUND
	else:
		p = Vector2(-WAY, -a + u - a - ROUND * PI * 0.5)
		into = Vector2(1, 0)
	for i in leg:
		p = Vector2(p.y, -p.x)
		into = Vector2(into.y, -into.x)
	return Transform3D(Basis(Vector3.UP, atan2(-into.x, -into.y)), Vector3(p.x, 0, p.y))


## A place over the table, seen from somebody's feet: so far in, so far to their right, so high.
static func over(s: float, inward: float, y: float, right := 0.0) -> Vector3:
	var w := way(s)
	return w.origin - w.basis.z * inward + w.basis.x * right + Vector3.UP * y


## The other way round: who has this place over the table straight in front of them, and how far in it is.
static func whence(p: Vector3) -> Vector2:
	var a := WAY - ROUND
	var q := Vector2(p.x, p.z)
	var leg := 0
	while leg < 3 and not (q.x <= 0.0 and q.y <= 0.0):
		q = Vector2(-q.y, q.x)
		leg += 1
	var x := -q.x
	var z := -q.y
	if x > a and z > a:
		var into := Vector2(x - a, z - a)
		return Vector2(leg * LEG + a + atan2(into.x, into.y) * ROUND, ROUND - into.length())
	if z >= x:
		return Vector2(leg * LEG + x, WAY - z)
	return Vector2(leg * LEG + a + ROUND * PI * 0.5 + a - z, WAY - x)


## The shorter way from one point of the round to another.
static func between(from: float, to: float) -> float:
	return wrapf(to - from, -ONCE * 0.5, ONCE * 0.5)


## The room's own metres to wherever this is in the world right now, and back.
func out(p: Vector3) -> Vector3:
	return global_transform * p


## Somewhere on the map, as the people round the table see it.
func seen(p: Vector3) -> Vector3:
	return p if big else Room.on_table(p)


# --- Who is there ----------------------------------------------------------------------------------------------------------------

func seat(slot: int, who: String, spot := -1) -> Seat:
	if not Person.exists(who):
		who = "ron"
	var q: Seat = seats.get(slot)
	var at: float = SPOTS[posmod(spot if spot >= 0 else slot, SPOTS.size())]
	if q == null:
		q = Seat.new()
		q.slot = slot
		q.s = at
		q.want = at
		seats[slot] = q
	elif q.person.id == who:
		return q
	else:
		_drop_person(q)
	q.person = Person.make(who)
	add_child(q.person)
	q.person.after = _after.bind(q)
	_shadows(q.person)
	q.person.transform = way(q.s)
	q.person.play(q.base, 0.0, 1.0, randf() * 2.0)
	return q


func _drop_person(q: Seat) -> void:
	if q.person:
		q.person.queue_free()
	q.person = null
	q.pad = null


func send_home(slot: int) -> void:
	if seats.has(slot):
		_drop_person(seats[slot])
		park(slot, "")
		seats.erase(slot)


func empty() -> void:
	for s: int in seats.keys():
		send_home(s)


func person(slot: int) -> Person:
	return seats[slot].person if seats.has(slot) else null


## Everybody who is playing. With `company` there are a few more who only came to watch, so that nobody plays in an
## empty room.
func from_players(company := false) -> void:
	var used: Array[String] = []
	for s: int in Net.players:
		used.append(Net.players[s].human)
	var more: Array[String] = []
	if company:
		if _here.is_empty():
			_here = Content.human_ids()
			_here.shuffle()
		var pool := _here + Content.human_ids()
		for id in pool:
			if more.size() + Net.players.size() < COMPANY and not used.has(id) and not more.has(id):
				more.append(id)
	for s: int in seats.keys():
		if not Net.players.has(s) and s - GUESTS not in range(more.size()):
			send_home(s)
	for s: int in Net.players:
		seat(s, Net.players[s].human)
	for i in more.size():
		seat(GUESTS + i, more[i], SPOTS.size() - 1 - i)
		rest(GUESTS + i, ["arms_folded", "idle_stand"][i % 2])


## Nobody has sat down yet: me, and whoever is here every Thursday anyway.
func regulars(me: String, car: String, worn: Dictionary) -> void:
	var others := Content.human_ids()
	others.erase(me)
	if _here.is_empty() or _here.has(me):
		others.shuffle()
		_here = others.slice(0, 3)
	for s: int in seats.keys():
		if s > 3:
			send_home(s)
	seat(0, me)
	park(0, car, worn)
	rest(0, "idle_stand")
	for i in 3:
		seat(i + 1, _here[i])
		park(i + 1, "")
		rest(i + 1, ["arms_folded", "idle_stand", "idle_controller"][i])


var _here: Array[String] = []


## Somebody's car on the rim in front of them, nose towards whoever comes to look at it. "" takes it away.
func park(slot: int, car: String, worn := {}, build: Build = null) -> void:
	var q: Seat = seats.get(slot)
	if q == null:
		return
	var key := car + JSON.stringify(worn) + (JSON.stringify(build.pack()) if build else "") if car != "" else ""
	if q.car_is == key:
		return
	q.car_is = key
	if q.car:
		q.car.queue_free()
		q.car = null
	if car == "":
		return
	q.car = CarVisual.make(car, worn)
	q.car.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	q.car.bolt(build if build else Build.start(car))
	q.car.shrink_lights(Room.SCALE)
	add_child(q.car)
	q.car.transform = Transform3D((way(q.s).basis * Basis(Vector3.UP, PI - 0.75)).scaled(Vector3.ONE * Room.SCALE * CarModels.SIZE * IN_HAND * (build.size if build else 1.0)), over(q.s, RIM_IN, Room.RIM_Y))


func unpark() -> void:
	for s: int in seats:
		park(s, "")


## The owner of the place, behind his counter.
func open_shop() -> void:
	if dale or not Person.exists("dale"):
		return
	dale = Person.make("dale")
	add_child(dale)
	dale.position = DALE_AT
	dale.rotation.y = -PI * 0.5 - 0.35
	dale.play("arms_folded", 0.0)
	_shadows(dale)


## As big as houses, for whoever drives. Or back to normal.
func giants(on: bool) -> void:
	big = on
	transform = Transform3D(Basis.from_scale(Vector3.ONE / Room.SCALE), Vector3(0, -Room.TABLE_Y / Room.SCALE, 0)) if on else Transform3D.IDENTITY
	for q: Seat in seats.values():
		_shadows(q.person)
	if dale:
		dale.visible = not on


func _shadows(p: Person) -> void:
	p.distant(big)
	for m in p.skins():
		m.layers |= Room.LAYER | Room.LOOSE
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if big else GeometryInstance3D.SHADOW_CASTING_SETTING_ON


# --- What they do ----------------------------------------------------------------------------------------------------------------

## Something done once: a cheer, a hand in the face, a fist on the table.
func act(slot: int, clip: String, speed := 1.0) -> void:
	var q: Seat = seats.get(slot)
	if q == null or q.person == null or q.bending or not q.person.body.has(clip):
		return
	q.person.play(clip, 0.2, speed)
	q.acting = q.person.body.secs(clip) / speed - 0.2


## What somebody does when nothing else is going on.
func rest(slot: int, clip: String) -> void:
	var q: Seat = seats.get(slot)
	if q and q.base != clip:
		q.base = clip
		if q.acting <= 0.0:
			q.person.play(clip, 0.35)


func rest_all(clip: String) -> void:
	for s: int in seats:
		rest(s, clip)


## Puts the transmitter into somebody's hands, or takes it away.
func give_pad(q: Seat, on: bool) -> void:
	if on == (q.pad != null):
		return
	if not on:
		q.person.drop("transmitter")
		q.pad = null
		return
	q.pad = PartPack.open("res://assets/pickups/transmitter.glb")
	for mi in PartPack.pieces(q.pad):
		for i in mi.mesh.get_surface_count():
			var k := PartPack.stuff(mi.mesh, i)
			mi.set_surface_override_material(i, PartPack.material() if k == "parts" else CarVisual.part_material(k))
	q.person.hold(q.pad, "transmitter")


## The fight is over: back to where they were.
func take_back() -> void:
	if not lent:
		return
	lent = false
	for q: Seat in seats.values():
		if q.person == null:
			continue
		q.person.alive = true
		q.person.feel("blink", 0.0)
		q.person.after = _after.bind(q)
		q.acting = 0.0
		q.person.play(q.base, 0.0)
	if dale:
		dale.alive = true
		dale.feel("blink", 0.0)
		dale.position = DALE_AT
		dale.rotation.y = -PI * 0.5 - 0.35
		dale.play("arms_folded", 0.0)
		dale.visible = not big


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	_name_tags()
	if lent:
		return
	_t += dt
	for q: Seat in seats.values():
		if q.person == null:
			continue
		_walk(q, dt)
		_mind(q, dt)
	if dale and dale.visible:
		dale.look_to = out(Vector3(0.0, 1.0, 0.0))


func _walk(q: Seat, dt: float) -> void:
	var way_left := between(q.s, q.want)
	var v := clampf(way_left * 5.0, -PACE * q.haste, PACE * q.haste)
	q.speed = lerpf(q.speed, v, 1.0 - exp(-9.0 * dt))
	q.s = fposmod(q.s + q.speed * dt, ONCE)
	var going := absf(q.speed) > 0.22
	q.turn = lerpf(q.turn, -signf(q.speed) * 1.0 if going else 0.0, 1.0 - exp(-6.0 * dt))
	var p := q.person
	var w := way(q.s)
	p.transform = Transform3D(w.basis * Basis(Vector3.UP, q.turn), w.origin - w.basis.z * q.close)
	if going and p.clip() != "walk":
		p.play("walk", 0.2)
	elif not going and p.clip() == "walk":
		p.play(q.base, 0.25)
		q.acting = 0.0
	p.rate = clampf(absf(q.speed) / (1.03 * p.size), 0.5, 1.8) if p.clip() == "walk" else 1.0


func _mind(q: Seat, dt: float) -> void:
	var p := q.person
	if q.acting > 0.0:
		q.acting -= dt
		if q.acting <= 0.0:
			p.play(q.base, 0.3)
	give_pad(q, q.base == "idle_controller" and q.acting <= 0.0 and not q.bending)
	p.look_to = out(q.look) if q.look != Vector3.INF else Vector3.INF
	q.close = lerpf(q.close, 0.30 if q.bending else 0.0, 1.0 - exp(-7.0 * dt))
	if not q.bending:
		q.bow = lerpf(q.bow, 0.0, 1.0 - exp(-6.0 * dt))
		q.lie = lerpf(q.lie, 0.0, 1.0 - exp(-6.0 * dt))
		q.flick = -1.0
		q.lift = 0.0


# --- Reaching over the table ---------------------------------------------------------------------------------------------------

## After the clip has had its say: bends over the rim until the arm is long enough, and holds the car.
func _after(dt: float, q: Seat) -> void:
	var p := q.person
	if p == null:
		return                                  # They have just left the table.
	if q.bow > 0.01 or q.lie > 0.01:
		p.bow(q.bow, q.lie)
	if not q.bending:
		return
	var k := global_basis.get_scale().x
	var room := global_basis.orthonormalized()
	var w := way(q.s).basis
	var fwd := -w.z
	var grip := p.grip(p.own("car"))
	# Hands were made to fit a car 2.6 cm high. A higher one hangs lower in them: it is always held by the roof.
	var top := q.held_half - 0.013
	var car := Transform3D(room * q.turned, out(q.hand + q.turned.y * top))
	var hand := car.basis * grip.basis.inverse()
	var wrist := car.origin - hand * (grip.origin * p.size * k)
	if q.flick >= 0.0:
		var f := p.flick(q.flick, q.held_long)
		hand = car.basis * f.basis
		wrist = car.origin + car.basis * (f.origin * k) + Vector3.UP * q.lift * k
	var b := p.body
	if q.eyes:
		b.bend(b.bone("Hips"), Quaternion(room * Vector3.UP, 0.75))
	var shoulder := b.spot("RightUpperArm")
	var arm := shoulder.distance_to(b.spot("RightLowerArm")) + b.spot("RightLowerArm").distance_to(b.spot("RightHand"))
	if q.eyes:
		# Nobody sees this body but its owner, and the owner sees one arm. So the shoulder goes where it looks right, and
		# the rest turns out of the picture.
		q.bow = 0.0
		q.lie = 0.0
		var from := out(q.eye + w * Vector3(0.23, -0.20, 0.10)) - wrist
		p.shift(wrist + from.normalized() * clampf(from.length(), arm * 0.6, arm * 0.93) - shoulder)
	else:
		# Too short an arm: bend further, and at last lie on the rim.
		var off := shoulder.distance_to(wrist) / maxf(arm, 0.001) - 0.9
		q.bow = clampf(q.bow + off * dt * 9.0, 0.12, 1.4)
		q.lie = clampf(q.lie + (off * dt * 5.0 if q.bow > 1.35 or off < 0.0 else 0.0), 0.0, 0.32)
	p.reach("Right", wrist, 1.0, room * (w.x * 0.9 - Vector3.UP * 0.5 if q.eyes else w.x * 0.8 + Vector3.UP * 0.45 - fwd * 0.2))
	p.turn_hand("Right", hand, 1.0)
	var got := b.spot("RightHand")
	q.miss = got.distance_to(wrist)
	if q.held and q.held.visible:
		var mid := global_transform.affine_inverse() * (got + hand * (grip.origin * p.size * k))
		q.held.transform = Transform3D(q.turned.scaled(Vector3.ONE * q.held_size), mid - q.turned.y * (q.held_half + top))
	if q.eyes:
		return
	var rim := out(over(q.s, RIM_IN - 0.05, Room.RIM_Y + 0.045, -0.24))
	p.reach("Left", rim, clampf(q.bow * 2.0, 0.0, 1.0), room * (-w.x * 0.7 + Vector3.UP * 0.2 - fwd * 0.4))


# --- Names -----------------------------------------------------------------------------------------------------------------------

static func tag() -> Label3D:
	var l := Label3D.new()
	l.font = Look.bold
	l.font_size = 44
	l.outline_size = 14
	l.outline_modulate = Color(0.02, 0.018, 0.014, 0.85)
	l.pixel_size = 0.0021
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.shaded = false
	l.double_sided = false
	l.no_depth_test = false
	l.render_priority = 2
	return l


func _name_tags() -> void:
	for s: int in _tags.keys():
		if not tags or not seats.has(s) or not Net.players.has(s) or seats[s].eyes:
			_tags[s].queue_free()
			_tags.erase(s)
	if not tags:
		return
	for s: int in seats:
		if not Net.players.has(s) or seats[s].person == null or seats[s].eyes:
			continue
		if not _tags.has(s):
			_tags[s] = tag()
			add_child(_tags[s])
		var t := _tags[s]
		t.text = Net.players[s].name
		t.modulate = Net.colour(s)
		t.position = to_local(seats[s].person.spot("Head")) + Vector3.UP * 0.34
