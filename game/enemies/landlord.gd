class_name Landlord
extends Boss
## The Landlord. A block of flats that flies on its own four boilers. Through the whole act he hangs over the runway on lengths
## of fishing line and comes a little lower with every wave; then he calls about the rent. Without his boilers he falls out
## of the sky, stands up on the point of his belly and does the grounds: see mower.gd.
##
## Where he is follows from the clock alone, on every machine: in the air from the pieces of flight the host hands out, on
## the ground from the move he is in. One can drive on him all the time.

const LandlordScore := preload("res://enemies/landlord_score.gd")
const LEAD := 0.07                     ## Seconds between deciding and starting, so that the message gets there first.
const BEAM_WIDE := 8.0                 ## The light out of his eye: so wide on the ground...
const BEAM_EYE := 3.4                  ## ...and so wide up there.
const BEAM_ON := 1.0                   ## Seconds until it takes hold of anybody.
const HANGS: Array[float] = [96.0, 84.0, 72.0, 60.0]       ## Over the ground, wave by wave.
const PIVOT := 240.0                   ## Where the lines come from.
const LINES := 9.0                     ## How far from each other they are up there.
const OVER := 24.0                     ## So high he is when it begins.
const SNAPS: Array[float] = [2.5, 2.74, 2.9, 3.0]          ## When the lines go, in his entrance.
const LOWEST := 17.5
const FALLS_AT := 0.50                 ## Below this he cannot stay up, whatever is left of his boilers.
const DROP := 2.40                     ## Seconds from up there to down here. His sounds are cut to that.
const WOBBLE := 4.6
const TIPPED := 0.78                   ## So far he leans over when he hits the ground.
const KEEL := 2.4                      ## So long he takes to go over when he dies while he spins.
const SPUN := 32                       ## Where his decks are while he spins. Nothing but his own question for them looks there.
const DOOR := Vector3(0.0, -4.6, -11.3)
const BACK_DOOR := Vector3(0.0, -4.6, 11.3)
const CHIMNEY := Vector3(-7.4, 12.2, 8.2)
const ONE_MORE := 40.0                 ## If it is further than that to where he can come down, he has something for them on the way.
const SEES := LandlordBody.EYE_LOW + Vector3.DOWN * 0.6     ## From here, and nobody may reckon with anything else.
const LOOKS_AT := 11.0                 ## m/s, on his way to where he can see somebody.
const PRESS_OUT := 0.32                ## Seconds from the door to the ground...
const PRESS_STAYS := 0.95
const PRESS_BACK := 0.5
const PRESS_WARNS := 1.15              ## So long one can see where it is going to be.
const FIRST_PRESS := 1.9               ## Into the move, and then once with every word: [which line, when its words come].
const WORDS: Array[Array] = [[0, 0.26, 1.68, 2.96], [2, 0.26, 1.56, 2.87]]
const PRINTS: Dictionary[String, String] = {"overdue": "OVERDUE", "final": "FINAL NOTICE", "evicted": "EVICTED", "denied": "DENIED"}
const SERIES: Array[Array] = [["overdue", "final", "evicted"], ["denied", "denied", "denied"]]   ## The second one while he says "approved".
const BOLTS := 8
const BOLT_EVERY := 0.075
const BOLT_SPEED := 62.0
const BOLT_WIDE := 2.4                 ## Each of them goes off where it lands. A burst is a strip on the ground, and there is a red line down the middle of it.
const PESTER := Vector2(3.0, 5.0)      ## Seconds between two bursts while he is busy with something else: at his end, and at the beginning.
const SPRINKLE := 0.12                 ## Seconds between two shots of one gun while he turns.
const SPRINKLES := 6.5

const HURRY := 0.8                     ## He has less time than the Sheriff had.
## Seconds before he may do the same thing again.
const PAUSE: Dictionary[String, float] = {"gas": 5.0, "carousel": 34.0, "beam": 26.0, "stamp": 11.0, "mail": 32.0, "doors": 30.0, "shake": 9.0}
const LOOKS_BELOW := 0.92              ## The first time he inspects anybody: when he has lost so much...
const LOOKS_AFTER := 25.0              ## ...or after so long.
const LOOKS_ALONE := 1.4               ## Whoever is alone is the one he looks at every time, and not every second time.
const LOOKS_EVERY := Vector2(24.0, 32.0)
const LOOKS_TWICE := 0.70              ## Below this one look is not enough for him.

## How his underside and his roofs run from the middle outwards: [distance, height].
const UNDER: Array[Vector2] = [Vector2(0, -10.27), Vector2(2, -9.8), Vector2(4, -8.1), Vector2(5, -6.15), Vector2(8, -5.4), Vector2(12, -4.8), Vector2(14, -4.45), Vector2(16, -2.8), Vector2(19, -2.1), Vector2(22, -1.7), Vector2(23, -0.46)]
const ABOVE: Array[Vector2] = [Vector2(0, 2.02), Vector2(13.3, 2.02), Vector2(13.4, 5.5), Vector2(16.6, 5.5), Vector2(16.9, 2.02), Vector2(18.95, 2.42), Vector2(21.5, 2.42), Vector2(23, -0.4)]

class Tower:
	var part: Part
	var mid := Vector3.ZERO
	var half := Vector3.ONE
	var turn := Basis.IDENTITY         ## From the building's walls to the hull.
	var smoke := 0.0

## A gun goes over a strip of ground, from one end to the other.
class Burst:
	var t0 := 0.0
	var gun := 0
	var a := Vector3.ZERO
	var b := Vector3.ZERO
	var fired := 0

## One stamp on the ground.
class Press:
	var hits := 0.0                    ## When.
	var at := Vector3.ZERO
	var yaw := 0.0
	var says := "evicted"
	var stays := PRESS_STAYS
	var takes := PRESS_BACK            ## For the way back.
	var out := false
	var down := false
	var back := false

var body: LandlordBody
var flight := FlightPath.new()
var down := false                      ## On the ground, for good.
var pilot: LandlordPilot               ## Host.
var _house: Deck
var _band: Deck                        ## The ring round it.
var _xf := Transform3D.IDENTITY        ## Where he is, by the physics' own clock...
var _pt := 0.0                         ## ...which is this one.
var _ring := 0.0
var _ring_was := 0.0
var _spin := 0.0
var _sag: Array[float] = [0.0, 0.0, 0.0, 0.0]  ## How far he hangs down where a boiler is missing.
var _left := Vector3.ZERO              ## How far he still leans from the move before: see _sways...
var _left_at := 0.0                    ## ...and since when.
var _home := Vector3.ZERO              ## The ground under him while he hangs there.
var _home_yaw := 0.0
var _high := 96.0
var _from_high := 60.0
var _clock := 0.0
var _up_since := 0.0                   ## When he began to fly.
var _light := 1.0                      ## What things weigh around him.
var _ready_at: Dictionary[String, float] = {}
var _last := ""
var _ran_down: Move = null             ## What he was doing when he died, if he was already on his way over.
var _lands_at := Vector2.INF           ## Host: where he is going to come down, and already on his way to.
var _mark := -1                        ## Host: whom he is after.
var _next := 0.0                       ## Host: the next burst, stamp or tenant.
var _pest := 0.0                       ## Host: the next burst that has nothing to do with what he is doing.
var _count := 0
var _roof: Dictionary[int, float] = {} ## Host: how long somebody has been up there.
var _asked := false                    ## He says only once that he needs it in triplicate.
var _shook := 0.0

var _engines: Array[Part] = []
var _turrets: Array[Part] = []
var _towers: Array[Tower] = []
var _eye: Part
var _hull: Part
var _foot: Part                        ## His stamp, while it is on the ground.
var _bursts: Array[Burst] = []
var _press: Press
var _presses: Array[Press] = []        ## The ones that are still to come.
var _prints: Array[Decal] = []
var _nth := 0                          ## Stamps so far in this move.
var _papers: Dictionary[String, Texture2D] = {}
var _mail := Mail.new()
var _gas := GasBill.new()
var _eyes := Inspection.new()
var _mow := Mower.new()
var _top: TopPilot                     ## Host.
var _mown: Dictionary[int, float] = {} ## Until when he leaves one of the big ones alone.
var _score: LandlordScore              ## Null: there is none yet, and he gets what everybody gets.
var _fell := INF                       ## When he let go.
var _named := false                    ## What this is called has been on the screen.
var _falls := 0                        ## How often he has run down already...
var _loose_at := 0.0                   ## ...and when the next of his blades comes off.
var _look_at := 0.0                    ## Host: when he wants to have a look round the next time...
var _looked: Array[int] = []           ## ...whom he has looked at last...
var _twice := false                    ## ...whether once is going to be enough...
var _post := Vector2.ZERO              ## ...and where he is while he does.
var _warned := false                   ## Dale has said what one does about that.
var _sprinkled: Array[int] = [0, 0, 0, 0, 0, 0]
var _let_go: Dictionary[int, float] = {}       ## Until when the light does not take somebody again.
var _caught: Array[Car] = []
var _pressed: Dictionary[int, float] = {}      ## Until when nobody gets hurt again for being under him.
var _ghost: Dictionary[int, bool] = {}         ## Whose cars pass through him, because there is no room for both.
var _stuck: Dictionary[int, float] = {}
var _ask := PhysicsRayQueryParameters3D.new()
var _puff := 0.0
var _soot := 0.0


static func exists() -> bool:
	return LandlordBody.exists()


func _ready() -> void:
	for k in PRINTS:
		_papers[k] = load("res://assets/fx/stamp_%s.png" % k)
	title = "The Landlord"
	brief = ["TERMINATE THE LEASE", "Four boilers keep him up. Shoot the boilers."]
	quake = "estate"
	crumbs = "metal"
	bulk = 27.0
	resists = Element.ELECTRIC          # He runs on it.
	var data := Game.arena.map.data
	var at: Array = data.layout["boss"]
	_home = data.on_ground(float(at[0]), float(at[1]))
	_home_yaw = deg_to_rad(135.0)
	_high = HANGS[clampi(Game.run.in_act(), 0, 3)]
	_ask.collision_mask = DECK | SPUN
	var d := LandlordBody.decks()
	_house = d[0]
	_band = d[1]
	for deck: Deck in d:
		deck.collision_layer = DECK | 4    # Until it begins he is scenery like everything else.
		add_child(deck)
	_pt = Net.now()
	_xf = pose_at(_pt)
	pos = _xf.origin
	hub = pos
	for k in 2:
		_carry(1.0 / 120.0)
	body = LandlordBody.new()
	add_child(body)
	body.lamps = 0.3
	body.burning = 0.0
	body.place(_xf, 0.0)
	_make_parts()
	_mow.boss = self
	for n: Node3D in [_mail, _gas, _eyes, _mow]:
		add_child(n)
	_follow()
	if multiplayer.is_server():
		pilot = LandlordPilot.new(data)
	Game.cars.went_down.connect(_on_down)


func _exit_tree() -> void:
	super()
	for c: Car in Game.cars.all.values() if Game.cars else []:
		if is_instance_valid(c):
			c.light_at = Vector3.INF
			c.deck = null


## Somebody is out of battery. Now and then he has something to say about that himself.
func _on_down(_slot: int, _cause: String) -> void:
	if awake and not dead:
		Sfx.dale("ll_half", 3, 45.0)


func _make_parts() -> void:
	for e in body.engines:
		var at := e.position
		_engines.append(add_part("engine", -1, Vector3(at.x, -4.4, at.z), Vector3(at.x, -6.6, at.z), 2.1, true, e as MeshInstance3D))
	for g in body.guns:
		_turrets.append(add_part("turret", -1, g.at + Vector3.DOWN * 1.0, g.at + Vector3.DOWN * 2.6, 1.3, true, g.turret as MeshInstance3D))
	var v: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LandlordBody.SOLIDS.get_basename() + ".json"))
	for d: Dictionary in v["towers"]:
		var t := Tower.new()
		t.mid = Vector3(d["centre"][0], d["centre"][1], d["centre"][2])
		t.half = Vector3(d["half"][0], d["half"][1], d["half"][2])
		t.turn = Basis(Vector3.UP, deg_to_rad(float(d["rotation_y_degrees"])))
		var r := minf(t.half.x, t.half.z)
		var up := Vector3.UP * maxf(t.half.y - r, 0.0)
		t.part = add_part(str(d["name"]), -1, t.mid + up, t.mid - up, r, true)
		_towers.append(t)
	_eye = add_part("eye", -1, Vector3(0.0, -5.6, 0.0), Vector3(0.0, -6.2, 0.0), 4.5, false)
	_hull = add_part("hull", -1, Vector3.ZERO, Vector3.ZERO, 1.0, false)
	_hull.foe.broad = true
	_foot = add_part("stamp", -1, Vector3(-4.0, 1.3, 0.0), Vector3(4.0, 1.3, 0.0), 1.6, false)
	_foot.foe.alive = false
	# Only what sticks out needs something to bump into: one drives on the rest of him.
	for p in parts:
		if p not in _engines and p not in _turrets:
			remove_child(p.solid)
			p.solid.queue_free()
			p.solid = null
			p.shape = null


func has_a_score() -> bool:
	return LandlordScore.available()


func toughness() -> float:
	return 32000.0


## Up there he is out of reach for most of what a table of four has on its roofs, and only so many fit round him on the ground.
func by_heads() -> Array[float]:
	return [0.47, 1.35, 1.65, 1.9, 2.15, 2.4, 2.6, 2.8]


## By the time he comes down they can take three times what they could in the desert, and everything he does is meant for one of them.
func together() -> Array[float]:
	return [2.3, 4.2, 4.2, 4.2, 4.3, 4.4, 4.4, 4.4]


func plate_share(p: Part) -> float:
	if p in _engines:
		return 0.10
	return 0.028 if p in _turrets else 0.06


func worth(f: Foe) -> float:
	var p := parts[f.part]
	match p.id:
		"eye":
			return (3.0 if dizzy() else 2.0) if body.gape > 0.4 else 0.3
		"hull":
			return (1.0 if dizzy() else 0.65) if down else 0.4
		"stamp":
			return 1.3
	return (1.4 if p.broken else 1.0) * (1.5 if dizzy() else 1.0)


## Lying there with his blades in the ground. That is when one gets even.
func dizzy() -> bool:
	return move.kind == "dizzy" and _since(_pt) >= Mower.DOWN and not dead


## Nobody can drive on him, and nobody bumps into him: there are six blades between him and everybody else.
func spinning() -> bool:
	var u := _since(_pt)
	return move.kind == "mow" and u > Mower.THROWS - 0.05 or move.kind == "dizzy" and u < Mower.DOWN or move.kind == "keel" and u < KEEL


## How far he has turned on his point.
func own_turn(t: float) -> float:
	var u := _since(t)
	match move.kind:
		"mow":
			return move.yaw0 + Mower.turned(u)
		"dizzy":
			return move.yaw0 - Mower.ran_down(Mower.DOWN) + Mower.ran_down(t - move.t0)
		"keel":
			var k := minf(u, KEEL)
			return move.yaw0 + Mower.TURNS * (k - k * k / (2.0 * KEEL))
	return move.yaw0


func engines_left() -> int:
	var n := 0
	for p in _engines:
		n += 0 if p.broken else 1
	return n


func middle() -> Vector3:
	return pos


## The way he hangs or lies there, for the table in the room.
## One of everything there is about him. Never gets as far as the table.
static func pieces() -> Array[Node]:
	var b := LandlordBody.new()
	b._ready()
	b.mark(true)
	return [b, Mail.sheet(), MowerArm.make(MowerArm.SIGN_ON), GasBill.bottle(), Carpet.new(), Shade.new()] as Array[Node]


func figure() -> Node3D:
	return body.still(_house.now, not awake and not dead, 198.0)


# --- Where he is --------------------------------------------------------------------------------------------------------------

func pose_at(t: float) -> Transform3D:
	if not awake:
		return _rising(t - _rise0) if rising() else _hanging(t)
	if not down:
		return _flying(t)
	var u := _since(t)
	match move.kind:
		"fall":
			if u < DROP:
				return _falling(t, u)
		"mow":
			if u < Mower.UP:
				var up := Mower.rises(move, smoothstep(0.0, 1.3, u), own_turn(t))
				return up if _mow.way.pieces.is_empty() else up.interpolate_with(_mow.spins(t, own_turn(t)), smoothstep(0.9, Mower.UP, u))
			return _mow.spins(t, own_turn(t))
		"dizzy":
			return _mow.falls(move, t, u)
		"keel":
			return _keeling(t, u)
	var g := _lies(u)
	return Rim.about(g[0], g[1], g[2], g[3], g[4])


func _since(t: float) -> float:
	return maxf((t - move.t0) * move.tempo, 0.0)


## On four lines, and there is always a little wind.
func _hanging(t: float) -> Transform3D:
	var b := Basis(Vector3.RIGHT, sin(t * 0.31) * 0.014) * Basis(Vector3.BACK, cos(t * 0.23) * 0.012)
	return Transform3D(b * Basis(Vector3.UP, _home_yaw + sin(t * 0.11) * 0.05), _home + Vector3.UP * PIVOT + b * Vector3.DOWN * (PIVOT - _high))


## The lines go, one after the other. So does he, until he remembers how to do this.
func _rising(u: float) -> Transform3D:
	var held := _hanging(_rise0 + u)
	var last := SNAPS[3]
	if u < SNAPS[0]:
		return held
	var k := clampf((u - last) / 1.45, 0.0, 1.0)
	var y := lerpf(_from_high, LOWEST, k * k * (3.0 - 2.0 * k))
	if k >= 1.0:
		y = lerpf(LOWEST, OVER, smoothstep(0.0, 1.7, u - last - 1.45))
	var tip := 0.13 * smoothstep(SNAPS[0], SNAPS[1], u) * (1.0 - smoothstep(last, last + 0.7, u))
	var w := maxf(u - last - 1.2, 0.0)
	tip -= 0.16 * exp(-1.3 * w) * sin(4.2 * w)
	var side := Basis(Vector3.UP, _home_yaw) * Vector3(1.0, 0.0, 0.4).normalized()
	var xf := Transform3D(Basis(side, tip) * Basis(Vector3.UP, _home_yaw), _home + Vector3.UP * y)
	return held.interpolate_with(xf, smoothstep(SNAPS[0], last, u))


func _flying(t: float) -> Transform3D:
	var p := flight.place(t)
	var v := flight.pace(t)
	var y := flight.facing(t)
	var up := smoothstep(0.0, 2.5, t - _up_since)
	# Forwards into the way he goes, and a little of everything else.
	var lean := Vector3(v.z, 0.0, -v.x) * 0.013 + Vector3(sin(t * 0.71) * 0.018, 0.0, cos(t * 0.53) * 0.016) * up
	p.y += sin(t * 0.9) * 0.45 * up
	var turned := Basis(Vector3.UP, y)
	for i in _engines.size():
		lean += Vector3.UP.cross(turned * _out(i)) * _sag[i]
	var sway := _swayed(t, y)
	lean += Vector3(sway.x, 0.0, sway.z)
	p.y += sway.y
	if _press:
		# The ground pushes back.
		var w := t - _press.hits
		if w > 0.0 and w < 1.2:
			p.y += 1.5 * sin(PI * w / 1.2) * exp(-1.5 * w)
	var a := lean.length()
	return Transform3D((Basis(lean / a, a) if a > 0.0001 else Basis.IDENTITY) * turned, p)


## What the move he is in does to him: how far he leans over for it, and in y how far he drops.
func _sways(t: float, facing: float) -> Vector3:
	var u := _since(t)
	match move.kind:
		"lurch":
			var k := sin(PI * clampf(u / move.secs, 0.0, 1.0))
			var side := Vector3.UP.cross(Basis(Vector3.UP, facing) * _out(clampi(int(move.num), 0, 3)))
			return side * (0.30 * k * k + 0.05 * sin(u * 17.0) * k) + Vector3.DOWN * 5.5 * k * k
		"shake":
			var k := smoothstep(0.3, 1.2, u) * (1.0 - smoothstep(move.secs - 1.0, move.secs, u))
			return Vector3(sin(u * 3.1), 0.0, cos(u * 3.1)) * 0.27 * k
		"carousel":
			var k := smoothstep(0.2, 1.2, u) * (1.0 - smoothstep(move.secs - 0.8, move.secs, u))
			return Vector3(sin(u * 1.6), 0.0, cos(u * 1.6)) * 0.07 * k
	return Vector3.ZERO


## The same with what is left of the move before. He can be interrupted at any time, and whoever is parked up there would
## be shot into the sky if he were straight again from one moment to the next.
func _swayed(t: float, facing: float) -> Vector3:
	return _sways(t, facing) + _left * (1.0 - smoothstep(0.0, 0.9, t - _left_at))


## From his middle to one of his boilers, as seen from the hull.
func _out(i: int) -> Vector3:
	var a := _engines[i].a
	return Vector3(a.x, 0.0, a.z).normalized()


## Out of the sky, one side first.
func _falling(t: float, u: float) -> Transform3D:
	var m := move
	var from := _flying(t)
	var to: Vector3 = m.pts[1]
	var phi := m.yaw1 - Rim.settle(0.0, WOBBLE, TIPPED).y
	var k := u / DROP
	var lean := TIPPED * smoothstep(0.12, 1.0, k)
	var at := from.origin.lerp(to, smoothstep(0.0, 1.0, k))
	at.y = lerpf(m.at.y, to.y + Rim.high(TIPPED), pow(k, 2.3)) + sin(minf(k * 2.4, 1.0) * PI) * 0.8
	var side := Vector3.UP.cross(Rim.toward(phi)).normalized()
	return from.interpolate_with(Transform3D(Basis(side, lean) * Basis(Vector3.UP, m.yaw0), at), smoothstep(0.0, 0.3, k))


## Done for in the middle of a turn: on the way he was going, round and round, and over.
func _keeling(t: float, u: float) -> Transform3D:
	var m := move
	var own := own_turn(t)
	var k := clampf(u / KEEL, 0.0, 1.0)
	var at := m.pts[0].bezier_interpolate(m.pts[0] + m.pts[1] * KEEL / 3.0, m.at, m.at, k)
	at.y = lerpf(Mower.ground(Vector2(at.x, at.z))[0], m.at.y, smoothstep(0.6, 1.0, k))
	var lean := lerpf(m.num, Rim.REST, pow(k, 1.7))
	var phi := m.yaw1 - (1.0 - k) * (1.0 - k) * 11.0 * clampf(m.pts[1].length() / 20.0, 0.0, 1.0)
	var side := Vector3.UP.cross(Rim.toward(phi)).normalized()
	var xf := Transform3D(Basis(side, lean) * Basis(Vector3.UP, own), at + Vector3.UP * (Mower.stands(lean) - Rim.SUNK * smoothstep(0.85, 1.0, k)))
	if u < 0.5 and _ran_down:
		return _mow.falls(_ran_down, t, (t - _ran_down.t0) * _ran_down.tempo).interpolate_with(xf, smoothstep(0.0, 0.5, u))
	if u < 0.5 and not _mow.way.pieces.is_empty() and m.pts[1].length() > 1.0:
		return _mow.spins(t, own).interpolate_with(xf, smoothstep(0.0, 0.5, u))
	return xf


## How he lies or wobbles: [the ground under his middle, which way he leans, how far, his own turn, how deep].
func _lies(u: float) -> Array:
	var m := move
	match m.kind:
		"fall":
			var w := u - DROP
			var s := Rim.settle(w, WOBBLE, TIPPED)
			return [m.pts[1], m.yaw1 - s.y, s.x, m.yaw0, Rim.dug_in(w, WOBBLE)]
		"drop":
			# He dies on the way up, or on the way along: down again from there, as far as it is.
			var s := Rim.settle(u, 2.6, maxf(m.num, Rim.REST))
			var far := clampf((m.num - Rim.REST) / 0.6, 0.0, 1.0)
			return [m.at, m.yaw1 + (Rim.run(2.6, 2.6) - s.y) * far, s.x, m.yaw0, maxf(m.pts[0].y, Rim.dug_in(u, 2.6))]
	return [m.at, m.yaw1, Rim.REST, m.yaw0, Rim.SUNK]


## Every physics tick: what one can drive on goes along.
func _carry(dt: float) -> void:
	var now := Net.now()
	_pt += dt
	var off := now - _pt
	_pt = now if absf(off) > 0.1 else _pt + off * 0.02
	if not awake and not dead and not rising():
		_high = move_toward(_high, HANGS[clampi(Game.run.in_act(), 0, 3)], 1.6 * dt)
	for i in _engines.size():
		_sag[i] = move_toward(_sag[i], 0.045 if _engines[i].broken else 0.0, 0.05 * dt)
	_xf = pose_at(_pt)
	_spin = move_toward(_spin, _spin_want(), 0.9 * dt)
	_ring_was = _ring
	_ring = wrapf(_ring + _spin * dt, -PI, PI)
	_house.to(_xf, dt)
	_band.to(_xf * Transform3D(Basis(Vector3.UP, _ring), Vector3.ZERO), dt)
	if absf(off) > 0.1:
		_house.take_along()
		_band.take_along()
	pos = _xf.origin
	hub = pos
	if down:
		var l := SPUN if spinning() else 0 if dead and move.kind == "keel" and _since(_pt) < KEEL else DECK
		if _house.collision_layer != l:
			_house.collision_layer = l
			_band.collision_layer = l
		if awake and not dead:
			_mow.touch(move.kind, _pt, _since(_pt))


func _spin_want() -> float:
	if dead or down:
		return 0.0
	if not awake:
		return 0.35 if rising() and Net.now() - _rise0 > 1.9 else 0.0
	match move.kind:
		"shake":
			return 1.5 if _since(_pt) < move.secs - 1.0 else 0.2
		"carousel":
			return -0.7
	return 0.14


func _physics_process(dt: float) -> void:
	if Game.arena.map == null or body == null:
		return
	_carry(dt)
	super(dt)
	if not _caught.is_empty():
		for c in _caught:
			_spit(c)
		_caught.clear()
	if Engine.get_physics_frames() % 2 == 0:
		_make_room(dt * 2.0)
	if pilot == null or not multiplayer.is_server():
		return
	_gas.decide(Net.now(), self)
	if not pilot.done:
		var run := Game.run
		if run.phase in [Run.P.WAVE, Run.P.SHOP, Run.P.RISE]:
			pilot.survey(get_world_3d().direct_space_state, 200 if run.phase == Run.P.RISE else 40)
			if pilot.done:
				_ready_to_mow()
	elif awake and not dead and not down and Game.run.phase == Run.P.BOSS:
		_steer(Net.now())
		_pester(Net.now())


## What can be hit goes along with him.
func _follow() -> void:
	for p in parts:
		var xf := _xf
		if p == _foot:
			if _press == null or not _press.down or _press.back:
				p.foe.alive = false
				continue
			p.foe.alive = awake and not dead
			xf = Transform3D(Basis(Vector3.UP, _press.yaw), _press.at)
		var a := xf * p.a
		var b := xf * p.b
		p.foe.cap_a = a
		p.foe.cap_b = b
		p.foe.show = (a + b) * 0.5
		p.foe.pos = p.foe.show
		p.foe.flash = maxf(0.0, p.foe.flash - 0.1)
		if p.solid:
			var up := (b - a).normalized()
			var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.FORWARD).normalized()
			p.solid.global_transform = Transform3D(Basis(side, up, side.cross(up)), p.foe.show)
			p.shape.disabled = dead or p.broken


# --- What there is to hit -----------------------------------------------------------------------------------------------------

func surface_along(from: Vector3, dir: Vector3, reach: float) -> Array:
	_ask.from = from
	_ask.to = from + dir * reach
	var hit := get_world_3d().direct_space_state.intersect_ray(_ask)
	if hit.is_empty():
		return []
	var at: Vector3 = hit["position"]
	var f := _piece(at)
	f.touched = at
	return [from.distance_to(at), f]


func surface_near(p: Vector3, reach: float) -> Array:
	var q := _xf.affine_inverse() * p
	var best := reach
	var at := Vector3.INF
	for t in _towers:
		var l := t.turn.inverse() * (q - t.mid)
		var c := l.clamp(-t.half, t.half)
		var d := l.distance_to(c)
		if d < best:
			best = d
			at = t.mid + t.turn * c
	# Everything else of him is as good as round.
	var r := Vector2(q.x, q.z).length()
	var out := Vector3(q.x, 0.0, q.z) / maxf(r, 0.001)
	var r2 := minf(r, 22.9)
	var y := clampf(q.y, _line(UNDER, r2), _line(ABOVE, r2))
	var skin := out * r2 + Vector3.UP * y
	var d := q.distance_to(skin)
	if d < best:
		best = d
		at = skin
	if at == Vector3.INF:
		return []
	at = _xf * at
	var f := _piece(at)
	f.touched = at
	return [best, f]


## Whose is this spot on him?
func _piece(at: Vector3) -> Foe:
	var q := _xf.affine_inverse() * at
	if q.y > 2.3:
		for t in _towers:
			var l := (t.turn.inverse() * (q - t.mid)).abs()
			if l.x < t.half.x + 0.6 and l.y < t.half.y + 0.8 and l.z < t.half.z + 0.6:
				return t.part.foe
	elif q.y < -5.6 and Vector2(q.x, q.z).length() < 5.4:
		return _eye.foe
	return _hull.foe


static func _line(l: Array[Vector2], r: float) -> float:
	for i in range(1, l.size()):
		if r <= l[i].x:
			return lerpf(l[i - 1].y, l[i].y, (r - l[i - 1].x) / (l[i].x - l[i - 1].x))
	return l[l.size() - 1].y


## The more of his boilers are gone, the less anything weighs around him. Nobody has explained that to him either.
func weight(p: Vector3) -> float:
	if _light > 0.99:
		return 1.0
	return lerpf(_light, 1.0, smoothstep(30.0, 42.0, Vector2(p.x - pos.x, p.z - pos.z).length()))


# --- The light ----------------------------------------------------------------------------------------------------------------

func _lit(u: float) -> float:
	if move.kind != "beam" or down or dead:
		return 0.0
	return smoothstep(0.7, BEAM_ON, u) * (1.0 - smoothstep(move.secs - 0.6, move.secs - 0.2, u))


## Called for every car of this machine, in its own tick.
func pull(c: Car, v: Vector3, at: Vector3, dt: float) -> Vector3:
	if move.kind != "beam" or _lit(_since(_pt)) < 0.7 or not c.alive or c.slamming or c.in_pipe or float(_let_go.get(c.slot, 0.0)) > _pt:
		return v
	var eye := _xf * LandlordBody.EYE_LOW
	var low := Game.ground(eye)
	var side := Vector3(eye.x - at.x, 0.0, eye.z - at.z)
	var k := clampf((at.y - low) / maxf(eye.y - low, 1.0), 0.0, 1.0)
	if at.y > eye.y + 1.0 or at.y < low - 4.0 or side.length() > lerpf(BEAM_WIDE, BEAM_EYE + 0.6, k):
		return v
	if eye.y - at.y < 2.6:
		_let_go[c.slot] = _pt + 2.6
		_caught.append(c)
		return v
	c.beamed = 0.25
	c.light_at = Vector3(eye.x, at.y, eye.z)
	var mine := flight.pace(_pt)
	var along := Vector3(v.x, 0.0, v.z).move_toward(Vector3(mine.x, 0.0, mine.z) + side * 1.5, 14.0 * dt)
	return Vector3(along.x, move_toward(v.y, 6.5, 46.0 * dt), along.z)


## Looked at from close up, and not wanted.
func _spit(c: Car) -> void:
	var eye := _xf * LandlordBody.EYE_LOW
	var away := Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
	Game.cars.hurt(c.slot, 46.0 * sting(), eye, "repossessed", away * 22.0 + Vector3.DOWN * 14.0)
	c.shove(Vector3.ZERO, Vector3(randf_range(-5, 5), randf_range(-3, 3), randf_range(-5, 5)))
	c.clamped = 4.0
	Sfx.at("spat_out", eye, 4.0)
	Sfx.at("clamp_on", c.global_position, 2.0)
	Game.vfx.sparks(c.global_position, Vector3.DOWN, 14, Color(1.0, 0.75, 0.3))
	if c.slot == Net.my_slot:
		Game.hud.word(c.global_position + Vector3.UP * 1.5, "REPOSSESSED", Look.AMBER)
		Game.cam.shake(0.7)
		Inputs.rumble(1.0, 0.7, 0.3)
		Sfx.dale("ll_spat", 2, 6.0)


# --- Under him ----------------------------------------------------------------------------------------------------------------

## How much air there is between a spot and the underside of him. Beside him there is no end to it.
func _air_over(p: Vector3) -> float:
	var q := _xf.affine_inverse() * p
	var r := Vector2(q.x, q.z).length()
	if r > 23.4 or q.y > _line(ABOVE, minf(r, 23.0)) - 0.2:
		return 30.0
	return (_line(UNDER, minf(r, 23.0)) - q.y) * _xf.basis.y.y if _xf.basis.y.y > 0.35 else (30.0 if absf(q.y) > 5.0 else 0.0)


## Two hundred tons and a car do not fit into the same place. Everybody looks after his own.
func _make_room(dt: float) -> void:
	if not down or spinning():
		for slot: int in _ghost:
			var g := Game.cars.get_car(slot)
			if g:
				for d: Deck in [_house, _band]:
					g.remove_collision_exception_with(d)
		_ghost.clear()
		return
	var now := Net.now()
	for c: Car in Game.cars.all.values():
		if not c.mine:
			continue
		var at := c.global_position + c.global_basis.y * 0.4
		var air := _air_over(at)
		var on_ground := c.global_position.y - Game.ground(c.global_position) < 1.6
		var tight := on_ground and air < 0.75 and c.alive
		if tight != _ghost.has(c.slot) and (tight or air > 1.3 or not c.alive):
			for d: Deck in [_house, _band]:
				if tight:
					c.add_collision_exception_with(d)
				else:
					c.remove_collision_exception_with(d)
			if tight:
				_ghost[c.slot] = true
			else:
				_ghost.erase(c.slot)
				_stuck.erase(c.slot)
		if not tight:
			continue
		# Whichever way there is more room.
		var out := Vector3.ZERO
		var most := -99.0
		for i in 12:
			var w := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 12.0)
			var a := _air_over(at + w * 4.0) + _air_over(at + w * 9.0) * 0.4
			if a > most:
				most = a
				out = w
		if not dead and maxf(float(_pressed.get(c.slot, 0.0)), float(_mow.cuts.get(c.slot, 0.0))) < now:
			_pressed[c.slot] = now + 0.8
			Game.cars.hurt(c.slot, 46.0 * sting(), at - out * 2.0, "estate", out * 17.0 + Vector3.UP * 2.0)
			Sfx.at("crash_heavy", at, 2.0, 0.7)
			Game.vfx.dust(at, out * 5.0, 2.2, 0.7)
			if c.slot == Net.my_slot:
				Game.cam.shake(0.8)
				Inputs.rumble(1.0, 1.0, 0.3)
		else:
			c.shove(out * 60.0 * dt * c.def.mass, Vector3.ZERO)
		_stuck[c.slot] = float(_stuck.get(c.slot, 0.0)) + dt
		if float(_stuck[c.slot]) > 0.9:
			_stuck.erase(c.slot)
			_put_beside(c)


## Out from under him, to the nearest place with a sky.
func _put_beside(c: Car) -> void:
	var from := c.global_position
	for r: float in [6.0, 10.0, 15.0, 20.0, 26.0, 32.0]:
		for i in 12:
			var p := from + Vector3(r, 0.0, 0.0).rotated(Vector3.UP, TAU * i / 12.0)
			p.y = Game.ground(p) + 0.6
			if _air_over(p) > 3.0 and Game.arena.map.data.inside(p.x, p.z, 8.0) and not Game.arena.map.data.is_blocked(p.x, p.z):
				c.place(Transform3D(Basis(Vector3.UP, c.global_rotation.y), p), Vector3.ZERO)
				return


func pace_at(p: Vector3) -> Vector3:
	return _house.pace(p)


func rammed(f: Foe, c: Car, closing: float, at: Vector3) -> void:
	Sfx.at("crash_heavy", at, clampf((closing - 25.0) * 0.12, -6.0, 3.0), 0.7)
	Game.vfx.sparks(at, -c.linear_velocity.normalized() + Vector3.UP * 0.5, clampi(int(closing * 0.4), 5, 20))
	Game.vfx.chunks("rock" if f.part >= 10 else "metal", at, -c.linear_velocity * 0.15 + Vector3.UP * 3.0, clampi(int(closing * 0.25), 3, 12))
	if c.slot == Net.my_slot:
		Game.cam.shake(clampf(closing * 0.012, 0.15, 0.6))
		Inputs.rumble(0.5, clampf(closing * 0.025, 0.3, 1.0), 0.2)


func _def(kind: String) -> Content.EnemyDef:
	var d := super(kind)
	d.stuff = "metal"
	d.mass = 200.0
	return d


# --- For people who drive themselves ------------------------------------------------------------------------------------------

func shelter(c: Car) -> Vector3:
	if move.kind != "inspect" or dead:
		return Vector3.INF
	var w := _eyes.on(c.slot)
	var u := _since(_pt)
	if w == null or u < 0.7 or u > Inspection.shot_at(move):
		return Vector3.INF
	# Dark enough here already, and where it will have stopped: that will do.
	if u > move.num - 0.2 and not w.seen:
		var v := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z)
		var at := c.middle() + v * v.length() / 110.0
		if _eyes.blocked(_xf * SEES, at) and _eyes.blocked(_xf * SEES, at + v.normalized() * 1.5):
			return c.global_position
	return w.spot


func keep_off(c: Car) -> Vector2:
	var at := c.global_position
	var d := Vector2(at.x - pos.x, at.z - pos.z)
	if not awake or dead:
		return Vector2.ZERO
	var u := _since(_pt)
	if not down:
		if move.kind == "beam" and u < move.secs - 0.3 and d.length() < BEAM_WIDE + 3.5:
			return d.normalized() if d.length() > 0.5 else Vector2.RIGHT
		var aside := _off_the_line(c)
		return aside if aside != Vector2.ZERO else _mail.away_from(at)
	if move.kind == "fall":
		d = Vector2(at.x - move.pts[1].x, at.z - move.pts[1].z)
		if u < DROP + WOBBLE and d.length() < 27.0:
			return d.normalized()
	elif not dizzy():
		var off := _mow.away(c, _pt, 0.35)
		return off if off != Vector2.ZERO else _round_him(c, d)
	return _mail.away_from(at)


## Straight at somebody who mows with 40 m/s is over in half the time the carpet lies there: round him, then, and not towards him. `d`:
## from him to the car.
func _round_him(c: Car, d: Vector2) -> Vector2:
	var far := d.length()
	var v := Vector2(c.linear_velocity.x, c.linear_velocity.z)
	if move.kind != "mow" or far > 105.0 or far < 1.0 or -v.dot(d) / far < 14.0:
		return Vector2.ZERO
	var side := d.orthogonal() / far
	return side if v.dot(side) >= 0.0 else -side


func should_jump(c: Car) -> bool:
	return super(c) or _mow.jumps(c, _pt)


func berth() -> float:
	return Mower.WIDE + 14.0 if down and not dizzy() else 0.0


## Somebody has seen a red line, a moment ago, and is not going to be where it ends. Every other one nobody notices in time.
func _off_the_line(c: Car) -> Vector2:
	var now := Net.now()
	var at := c.global_position + c.soon(0.5)
	for b in _bursts:
		if now < b.t0 - 0.36 or now > b.t0 + 0.5 or hash(b.t0 + c.slot) % 2 == 0:
			continue
		var from := Vector2(b.a.x, b.a.z)
		var to := Vector2(b.b.x, b.b.z)
		var q := Vector2(at.x, at.z)
		var off := q - Geometry2D.get_closest_point_to_segment(q, from, to)
		if off.length() < 5.0:
			return off.normalized() if off.length() > 0.3 else (to - from).orthogonal().normalized()
	return Vector2.ZERO


# --- The entrance -------------------------------------------------------------------------------------------------------------

func wake_secs() -> float:
	return 9.6


func name_at() -> float:
	return 5.5


func wake(t0: float) -> void:
	super(t0)
	_from_high = _high
	for p in parts:
		if p.solid:
			p.solid.collision_layer = SOLID
	Game.cam.locked = true


func _rise(dt: float) -> void:
	var t := _t
	if beat(0.15):
		Sfx.at("servo_twitch", pos, 6.0, 0.4)
	for i in 4:
		if beat(0.4 + i * 0.42):
			body.burning = (i + 1) * 0.25
			var e := _engines[i].foe.show
			Game.vfx.light(e, LandlordBody.GREEN, 14.0, 60.0, 0.35)
			Game.vfx.star(e + Vector3.DOWN * 2.0, LandlordBody.GREEN, 6.0)
			Sfx.at("ufo_beam_charge", e, 4.0, 0.55 + i * 0.09)
	for i in 5:
		if beat(1.75 + i * 0.13):
			body.lamps = 0.35 + 0.13 * i * (1 if i % 2 == 0 else -1) + 0.08 * i
	if beat(2.35):
		body.lamps = 1.0
		Sfx.dale("boss2_intro", 3, 0.0)
	for i in 4:
		if beat(SNAPS[i] - 1.5):
			Sfx.at("wire_creak", body.wire_at(i), 6.0)
		if beat(SNAPS[i]):
			body.snap(i, Net.now())
			Game.cam.shake(0.25)
	if beat(SNAPS[3]):
		Sfx.at("whoosh_heavy", pos, 8.0, 0.45)
	if beat(SNAPS[3] + 1.2):
		var g := Game.arena.map.data.on_ground(pos.x, pos.z)
		_blast_of_air(g, 1.0)
		Sfx.at("giant_step", g, 8.0, 0.6)
		Sfx.at("ufo_beam_fire", pos, 4.0, 0.5)
		Game.cam.shake(1.0)
	if beat(4.9):
		Sfx.at("eye_open", pos, 6.0)
	if beat(name_at()):
		Sfx.ui("boss_intro_sting")
		Game.cam.shake(0.5)
	if beat(6.1):
		Sfx.dale("ll_intro", 3, 0.0)
	body.open_eye(smoothstep(4.9, 5.7, t))
	if t > SNAPS[3] and t < SNAPS[3] + 2.6:
		_puff -= dt
		if _puff <= 0.0:
			_puff = 0.03
			_wash(1.0)
	_film(t, dt)


## Dust in all directions.
func _blast_of_air(g: Vector3, k: float) -> void:
	for i in 26:
		var a := TAU * i / 26.0
		var w := Vector3(cos(a), 0.0, sin(a))
		var p := g + w * 9.0
		p.y = Game.ground(p) + 0.4
		Game.vfx.dust(p, w * 24.0 * k + Vector3.UP * 3.0, 4.2, 0.8, 1.3)
	Game.arena.map.litter.blow(g, 26.0 * k)


## From down there, the way everybody else sees him, and then a good look at his front door.
func _film(t: float, dt: float) -> void:
	var b := Basis(Vector3.UP, _home_yaw)
	var from: Vector3
	var to: Vector3
	var fov := 60.0
	if t < 4.6:
		var k := smoothstep(0.0, 4.6, t)
		from = _home + b * Vector3(9.0 - k * 5.0, 1.4 + k * 0.8, -26.0 - k * 9.0)
		to = pos + Vector3.DOWN * 5.0
		fov = lerpf(46.0, 66.0, smoothstep(2.6, 4.4, t))
	else:
		# All of him, over his name.
		var k := clampf((t - 4.6) / (wake_secs() - 4.6), 0.0, 1.0)
		var back := smoothstep(0.0, 0.16, k)
		from = _home + b * Vector3(4.0 + k * 13.0, 2.2 + k * 2.0, -35.0 - 18.0 * back)
		to = pos + Vector3.DOWN * (5.0 + 6.5 * back)
		fov = 66.0 - k * 6.0
	from.y = maxf(from.y, Game.ground(from) + 0.6)
	Game.cam.film(from, to, fov, dt)


func fight() -> void:
	super()
	_house.collision_layer = DECK
	_band.collision_layer = DECK
	var now := Net.now()
	flight.stand(_home + Vector3.UP * OVER, _home_yaw, now)
	_up_since = minf(now, Game.run.starts)          # The same for somebody who sits down later.
	_foot.foe.alive = false
	_look_at = now + LOOKS_AFTER
	_fell = INF
	_lands_at = Vector2.INF
	_score = LandlordScore.new() if has_a_score() else null
	if _score:
		_score.begin(Game.run.starts, now)
	move = Move.new()
	move.kind = "cruise"
	move.t0 = now
	body.let_go()
	body.lamps = 1.0
	body.burning = 1.0
	body.mark(true)
	Game.main.end_scene()
	if multiplayer.is_server():
		if pilot == null:
			pilot = LandlordPilot.new(Game.arena.map.data)
		while not pilot.done:
			pilot.survey(get_world_3d().direct_space_state, 4096)
		_ready_to_mow()
		pilot.goal = Vector2(_home.x, _home.z)
		pilot.face = _home_yaw


# --- Thinking (host) ----------------------------------------------------------------------------------------------------------

func _tempo() -> float:
	return 1.0 + 0.26 * (1.0 - share()) + 0.05 * mini(Net.players.size() - 1, 3)


func _do(kind: String, secs: float, pause := 0.5, pts := PackedVector3Array(), num := 0.0, tempo := -1.0) -> void:
	var m := Move.new()
	m.kind = kind
	m.tempo = tempo if tempo > 0.0 else _tempo()
	m.t0 = Net.now() + LEAD
	m.secs = secs
	m.pts = pts
	m.num = num
	if down:
		# From the way he lies when the last one is over.
		var g := _lies(maxf(_since(m.t0), move.secs))
		m.at = g[0]
		m.yaw1 = g[1]
		m.yaw0 = g[3]
	else:
		m.at = flight.place(m.t0)
		m.yaw0 = flight.facing(m.t0)
		m.yaw1 = m.yaw0
	_free = m.t0 + secs / m.tempo + pause * lerpf(0.6, 1.0, share()) * breath() * HURRY
	_ready_at[kind] = _free + float(PAUSE.get(kind, 0.0)) * breath() * HURRY / m.tempo
	_last = kind
	_count = 0
	_next = m.t0
	tell("move", m.pack())


func _offer(bag: Dictionary, kind: String, weight_: float, now: float) -> void:
	if kind != _last and float(_ready_at.get(kind, 0.0)) <= now:
		bag[kind] = weight_


func _marked() -> Car:
	var c := Game.cars.get_car(_mark)
	if c and c.alive:
		return c
	return Game.cars.nearest_alive(pos)


func think(now: float) -> void:
	if down:
		_think_down(now)
		return
	if engines_left() == 0 or share() < FALLS_AT:
		_come_down()
		return
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		_free = now + 0.5
		return
	var c := Game.cars.nearest_alive(pos) if randf() < 0.55 else cars.pick_random() as Car
	_mark = c.slot
	for s: int in _roof:
		if _roof[s] > 4.5:
			_roof[s] = 0.0
			_do("shake", 5.2, 0.6)
			return
	if (now >= _look_at or _looked.is_empty() and share() < LOOKS_BELOW) and _last != "gas" and inspect(cars):
		return
	var d := Vector2(c.global_position.x - pos.x, c.global_position.z - pos.z).length()
	var under := 0
	for o in cars:
		if Vector2(o.global_position.x - pos.x, o.global_position.z - pos.z).length() < 26.0:
			under += 1
	var bag := {}
	_offer(bag, "gas", 6.0, now)
	if d < 45.0:
		_offer(bag, "stamp", 3.2, now)
		_offer(bag, "beam", 0.7, now)
	_offer(bag, "carousel", 0.5 + under * 0.5, now)
	_offer(bag, "mail", 0.6, now)
	if share() < 0.92 and Game.horde.count() < 26:
		_offer(bag, "doors", 0.6, now)
	var kind := Earl._draw(bag)
	if kind == "" or d > 75.0 and randf() < 0.6:
		# Nothing to say: he comes closer.
		_last = ""
		if move.kind != "cruise":
			_do("cruise", 1.2, 0.0)
			_last = ""
		_free = now + 0.8
		return
	go(kind, c)


## Host: one of the things he does, to somebody.
func go(kind: String, mark: Car) -> void:
	_mark = mark.slot
	match kind:
		"gas":
			var cars := Game.cars.alive_cars()
			cars.shuffle()
			var bill := GasBill.address(cars)
			_do("gas", GasBill.secs_of(bill) + 0.2, 0.9, bill, 0.0, 1.0)
		"inspect":
			inspect([mark])
		"carousel":
			_do("carousel", 1.4 + SPRINKLES + 0.6, 0.8)
		"beam":
			_do("beam", 7.6, 0.8, PackedVector3Array(), 0.0, 1.0)
		"stamp":
			var line := -1 if share() > 0.82 else randi() % WORDS.size()
			_do("stamp", FIRST_PRESS + (1.6 if line < 0 else 4.4), 0.6, PackedVector3Array(), line, 1.0)
		"mail":
			_do(kind, 2.6, 0.8, _addresses(7 + 3 * Net.players.size(), 15.0))
		"doors":
			_do("doors", 4.6, 0.6, PackedVector3Array(), 0.0, 1.0)
		"shake":
			_do("shake", 5.2, 0.6)
		"mow":
			_wind_up(mark)


## Host: a look round the property. Only at somebody who can hide from it, and from far enough away that a wall helps. `again`: straight
## after the one before, from round the corner.
func inspect(cars: Array, again := false) -> bool:
	var order := cars.duplicate()
	order.shuffle()
	order.sort_custom(func(a: Car, b: Car) -> bool: return a.slot not in _looked and b.slot in _looked)
	var tries := 0
	for c: Car in order:
		var at := Vector2(c.global_position.x, c.global_position.z)
		var out := Vector2(pos.x, pos.z) - at
		var d := out.length()
		if d > 100.0:
			continue
		out = out / d if d > 1.0 else Vector2.RIGHT.rotated(randf() * TAU)
		var turns: Array[float] = [0.0, 0.5, -0.5, 1.0, -1.0]
		if again:
			turns = [0.75, -0.75, 1.1, -1.1]
			if randf() < 0.5:
				turns.reverse()
		for a in turns:
			tries += 1
			if tries > 7:
				break
			var there := at + out.rotated(a) * maxf(d, Inspection.CLOSE + 2.0)
			var way := there - Vector2(pos.x, pos.z)
			there = Vector2(pos.x, pos.z) + way.limit_length(28.0 if again else 20.0)
			there = there.clamp(Vector2.ONE * -LandlordPilot.EDGE, Vector2.ONE * LandlordPilot.EDGE)
			if there.distance_to(at) < 22.0:
				continue
			var first := Inspection.AGAIN - LEAD if again else Inspection.DARK + clampf((way.length() - 4.0) / 10.0, 0.0, Inspection.MOVES_OFF)
			# Not every place is one he gets to in time, and what he can see from where he really is then is what counts.
			var eye := _will_be(there, Net.now() + LEAD + first + Difficulty.at().look_secs) + Vector3.UP * SEES.y
			# No point in looking at somebody from where he cannot see them.
			if _eyes.blocked(eye, c.middle()) and a != turns[turns.size() - 1]:
				continue
			var rest := order.filter(func(o: Car) -> bool: return o != c)
			var who := _eyes.plan(eye, [c] + rest, Inspection.how_many(cars.size()))
			if who.is_empty() or int(who[0].x) != c.slot:
				continue
			_post = there
			_looked.clear()
			for i in who.size() / 2:
				_looked.append(int(who[i * 2].x))
			_mark = c.slot
			_twice = not again and share() < LOOKS_TWICE
			_do("inspect", first + who[0].y + Inspection.AFTER, 0.3, who, first, 1.0)
			_look_at = _free + randf_range(LOOKS_EVERY.x, LOOKS_EVERY.y) * breath() * (LOOKS_ALONE if Net.players.size() < 2 else 1.0)
			return true
	if not again:
		_look_at = Net.now() + 3.0
	return false


## Where he is at that time if he sets off now.
func _will_be(there: Vector2, t: float) -> Vector3:
	var goal := pilot.goal
	var pace := pilot.pace
	pilot.goal = there
	pilot.pace = LOOKS_AT
	var l := flight.last()
	while l.end() < t:
		l = pilot.plan(l, 0.0)
	pilot.goal = goal
	pilot.pace = pace
	return l.place(t)


## Where people will be, more or less.
func _addresses(n: int, wide: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		return out
	for i in n:
		var c: Car = cars[i % cars.size()]
		var p := c.global_position + c.linear_velocity * randf_range(0.8, 2.4)
		p += Vector3(randf_range(2.0, wide), 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
		p = MapData.held(p, Game.arena.map.data.open_to(c.global_position.y))
		p.y = Game.ground(p)
		out.append(p)
	return out


## Where somebody will be, if they keep doing what they are doing.
func _ahead(c: Car, secs: float, share := randf_range(0.6, 1.0)) -> Vector3:
	var p := MapData.held(c.global_position + c.soon(secs * share, Game.horde.bends), Game.arena.map.data.open_to(c.global_position.y))
	var g := Game.ground(p)
	p.y = g if absf(c.global_position.y - Game.ground(c.global_position)) < 9.0 or c.global_position.y < g else c.global_position.y
	return p


## Host, while something is going on.
func during(now: float) -> void:
	_watch_roof()
	var u := _since(now)
	if engines_left() == 0 and not down and _lands_at == Vector2.INF and move.kind not in ["lurch", "glide", "fall"]:
		_free = now
		return
	match move.kind:
		"inspect":
			if _twice and u > Inspection.shot_at(move) + 0.05:
				_twice = false
				inspect(Game.cars.alive_cars(), true)
		"stamp":
			if _count < _presses_in(move) and u >= _press_at(move, _count) - PRESS_WARNS:
				var hits := move.t0 + _press_at(move, _count)
				_count += 1
				var c := _marked()
				if c == null:
					return
				var door := _door_at(hits)
				var at := _ahead(c, PRESS_WARNS - 0.05)
				var off := Vector2(at.x - door.x, at.z - door.z).limit_length(10.0)
				at = Vector3(door.x + off.x, 0.0, door.z + off.y)
				at.y = Game.ground(at)
				tell("press", [hits, at, flight.facing(hits), _count < _presses_in(move), _nth])
		"doors":
			if _count < 5 + 2 * Net.players.size() and u >= 1.0 + _count * 0.24:
				_count += 1
				var d := _xf * BACK_DOOR
				var p := d + Vector3(randf_range(0.5, 5.0), 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
				p.y = Game.ground(p)
				Game.horde.spawn("grey" if _count % 4 == 0 else "infected", p, false)
		"mow":
			_mows(now)
		"dizzy":
			if _count < int(move.num) and u >= Mower.DOWN + 0.5 + _count * minf(0.45, (move.secs - Mower.DOWN - 1.4) / move.num):
				_throw_out(_count, now + LEAD)
				_count += 1


## Host: the people who live in him throw out what they no longer need. Every other piece goes where somebody will be if they
## change nothing, and the ones in between go where they would like to be instead.
func _throw_out(i: int, t0: float) -> void:
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		return
	var c: Car = cars[i / 2 % cars.size()]
	var far := (_xf * _towers[i % _towers.size()].mid).distance_to(c.global_position)
	if far > 95.0:
		return
	var secs := clampf(0.8 + far * 0.016, 1.0, 2.2)
	var at := _ahead(c, secs + LEAD, randf_range(0.85, 1.0))
	if i % 2 == 1:
		at += Vector3(randf_range(5.0, 10.0), 0.0, 0.0).rotated(Vector3.UP, randf() * TAU)
		at = MapData.held(at, Game.arena.map.data.open_to(c.global_position.y))
		at.y = Game.ground(at)
	tell("out", [t0, i, at, secs])


## Host: whatever he is doing, whoever sits behind his guns goes on shooting, and the fewer guns there are left the less often.
func _pester(now: float) -> void:
	if move.kind in ["inspect", "lurch", "glide", "shake"]:
		_pest = maxf(_pest, now + 1.2)
		return
	var left := _turrets.filter(func(p: Part) -> bool: return not p.broken).size()
	if now < _pest or left == 0:
		return
	var wait := 1.5 if move.kind == "carousel" else lerpf(PESTER.x, PESTER.y, share())
	_pest = now + wait * (1.6 - 0.1 * left) / (0.4 + 0.45 * Net.players.size()) * Difficulty.at().boss_rest
	_shoot_somebody(now)


static func _presses_in(m: Move) -> int:
	return 1 if m.num < 0.0 else 3


## Seconds into the move at which he presses for the i-th time.
static func _press_at(m: Move, i: int) -> float:
	if m.num < 0.0:
		return FIRST_PRESS
	var w: Array = WORDS[clampi(int(m.num), 0, WORDS.size() - 1)]
	return FIRST_PRESS + float(w[1 + i]) - float(w[1])


## Somebody parks up there. The longer they do, the less he likes it.
func _watch_roof() -> void:
	for c: Car in Game.cars.all.values():
		var q := _xf.affine_inverse() * c.global_position
		var up_there := c.alive and Vector2(q.x, q.z).length() < 23.0 and q.y > 1.5 and q.y < 15.5
		_roof[c.slot] = float(_roof.get(c.slot, 0.0)) + 1.0 / 60.0 if up_there else maxf(float(_roof.get(c.slot, 0.0)) - 1.0 / 30.0, 0.0)


## The front door, so many seconds from now, if he goes on like this.
func _door_at(t: float) -> Vector3:
	return flight.place(t) + Basis(Vector3.UP, flight.facing(t)) * DOOR


func _shoot_somebody(now: float) -> void:
	var cars := Game.cars.alive_cars()
	if cars.is_empty():
		return
	var c: Car = cars.pick_random() if randf() < 0.6 else _marked()
	var best := -1
	var bd := 1e9
	for i in 6:
		if _turrets[i].broken or _sprinkles(i) or _bursts.any(func(b: Burst) -> bool: return b.gun == i):
			continue
		var d := _turrets[i].foe.show.distance_to(c.global_position)
		if d < bd:
			bd = d
			best = i
	if best < 0:
		return
	# The strip runs along with the car and goes over it from behind: going on as before is the worst way out. It is no longer
	# than that takes, or only every sixth shot would have to do with anybody.
	var wait := 0.62
	var first := LEAD + wait + bd / BOLT_SPEED
	var bold := randf_range(0.92, 1.04)
	var at := _ahead(c, first, bold)
	var last := _ahead(c, first + (BOLTS - 1) * BOLT_EVERY, bold)
	var way := Vector3(c.linear_velocity.x, 0.0, c.linear_velocity.z).rotated(Vector3.UP, clampf(c.bend * Game.horde.bends * first, -2.4, 2.4))
	way = way.normalized() if way.length() > 4.0 else Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
	way = way.rotated(Vector3.UP, randf_range(-0.15, 0.15))
	var a := at - way * 2.4
	var b := last + way * 2.4
	a.y = maxf(Game.ground(a), at.y - 4.0)
	b.y = maxf(Game.ground(b), last.y - 4.0)
	tell("burst", [now + LEAD + wait, best, a, b])


## Host, every tick he is in the air: where to?
func _steer(now: float) -> void:
	var l := flight.last()
	if now < l.end() - FlightPath.AHEAD:
		return
	var c := _marked()
	pilot.pace = 9.0
	pilot.turn = 0.5
	if c:
		var to := c.global_position - pos
		var flat := Vector2(to.x, to.z)
		if flat.length() > 6.0:
			pilot.face = atan2(-to.x, -to.z)
		var at := Vector2(c.global_position.x, c.global_position.z)
		var ahead := at + Vector2(c.linear_velocity.x, c.linear_velocity.z) * 0.6
		match move.kind:
			"beam":
				pilot.goal = ahead
				pilot.pace = 8.0
			"stamp":
				# So that the front door is over them.
				var f := Basis(Vector3.UP, flight.last().facing(now + 0.8)) * DOOR
				pilot.goal = ahead - Vector2(f.x, f.z)
				pilot.pace = 10.0 if _press == null or now > _press.hits + _press.stays else 4.0
			"carousel", "lurch", "shake":
				pilot.pace = 3.0
				pilot.goal = at
			"inspect":
				pilot.goal = _post
				pilot.pace = LOOKS_AT
			"doors":
				pilot.goal = Vector2(l.at.x, l.at.z)
				pilot.pace = 2.0
			"glide":
				pilot.goal = Vector2(move.pts[0].x, move.pts[0].z)
				pilot.pace = 11.0
			_:
				# Round them, not over them.
				var off := -flat.normalized().rotated(0.7) * 15.0 if flat.length() > 1.0 else Vector2(15.0, 0.0)
				pilot.goal = at + off
				pilot.pace = 9.0 if flat.length() < 80.0 else 13.0
				if _lands_at != Vector2.INF:
					pilot.goal = _lands_at
					pilot.pace = 11.0
	if move.kind == "carousel":
		pilot.face = l.facing(l.end()) + 0.8
		pilot.turn = 0.4
	var n := pilot.plan(l, now)
	tell("leg", n.pack())


# --- On the way down, and there -----------------------------------------------------------------------------------------------

## To the next place where he can lie, and then: down.
func _come_down() -> void:
	# Only the top knows where he can get away from again.
	_ready_to_mow()
	_top.finish()
	var at := pilot.land_near(pos)
	var far := at.distance_to(Vector2(pos.x, pos.z))
	if far > 9.0 and move.kind != "glide":
		var c := Game.cars.nearest_alive(pos)
		_lands_at = at
		if far > ONE_MORE and c:
			go("gas" if _last != "gas" else "mail", c)
			return
		_do("glide", far / 8.0 + 1.0, 0.0, PackedVector3Array([Vector3(at.x, 0.0, at.y)]), 0.0, 1.0)
		return
	_lands_at = Vector2.INF
	var way := Rim.toward(randf() * TAU)
	var near := Game.cars.nearest_alive(pos)
	if near:
		way = Vector3(near.global_position.x - at.x, 0.0, near.global_position.z - at.y)
	_do("fall", DROP + WOBBLE + 0.4, 0.0, PackedVector3Array([Vector3.ZERO, Game.arena.map.data.on_ground(at.x, at.y)]), 0.0, 1.0)
	# He comes to rest with the high side towards somebody: that is where his eye is.
	move.yaw1 = atan2(way.x, way.z)
	tell("move", move.pack())


func _think_down(now: float) -> void:
	var c := Game.cars.nearest_alive(pos)
	if c == null:
		_free = now + 0.5
		return
	go("mow", c)


## Host: where there is room for him down there takes a while to find out, so he begins with that as soon as he knows how tall everything is.
func _ready_to_mow() -> void:
	if _top == null:
		_top = TopPilot.new(pilot, Game.arena.map.data, _mow.way)
		_top.survey()


## Host: up on his point, and off. It is over when he has no more spin left, and nobody knows yet when that is.
func _wind_up(mark: Car) -> void:
	_ready_to_mow()
	_top.finish()
	_top.wind_up()
	_do("mow", 999.0, 0.0, PackedVector3Array(), _falls, 1.0)
	_free = INF
	_loose_at = move.t0 + Mower.UP + 1.0
	tell("way", _top.stand(move.t0, Vector2(move.at.x, move.at.z), mark).pack())


## Host, while he spins: the next bit of his way, always further ahead than the carpet lies.
func _mows(now: float) -> void:
	var w := _mow.way
	if w.pieces.is_empty():
		return
	if w.stops() == INF:
		for i in 4:
			if w.end() > now + Mower.SHOWN + 0.15:
				break
			tell("way", _top.grow(now, Game.cars.alive_cars(), share()).pack())
	elif now >= w.stops() - LEAD:
		_run_down()
		return
	if share() < Mower.LOSES_BELOW and now > _loose_at and _mow.lost.size() < Mower.BLADES - Mower.KEEPS and w.stops() > now + 1.0:
		_loose_at = now + Mower.LOSES_EVERY
		_lose_a_blade(now)


## Host: no more spin left. He goes over where his way ends, and lies there with the high side towards somebody: that is where his eye is.
func _run_down() -> void:
	var l := _mow.way.last()
	var end := l.place(l.end())
	var m := Move.new()
	m.kind = "dizzy"
	m.t0 = l.t0
	m.at = Game.arena.map.data.on_ground(end.x, end.y)
	m.yaw0 = own_turn(l.t0) + Mower.ran_down(Mower.DOWN)
	var near := Game.cars.nearest_alive(m.at)
	var to := near.global_position - m.at if near else Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
	m.yaw1 = atan2(to.x, to.z)
	m.secs = Mower.DOWN + maxf(Mower.LIES - 0.5 * _falls, Mower.LIES_AT_LEAST)
	m.num = 3.0 + 1.5 * Net.players.size()
	_falls += 1
	_count = 0
	_last = "dizzy"
	_free = m.t0 + m.secs
	tell("move", m.pack())


## Host: one of them sets off after somebody, along a straight line, until something stops it.
func _lose_a_blade(now: float) -> void:
	var c := Game.cars.alive_cars().pick_random() as Car if not Game.cars.alive_cars().is_empty() else null
	if c == null:
		return
	var t0 := now + LEAD + Mower.WAITS
	var hub_ := _mow.way.place(t0)
	var to := Vector2(c.global_position.x, c.global_position.z) + Vector2(c.linear_velocity.x, c.linear_velocity.z) * (Mower.WAITS + 0.5) * randf_range(0.5, 1.0)
	var d := (to - hub_).normalized() if to.distance_to(hub_) > 1.0 else Vector2.RIGHT
	var from := hub_ + d * (Mower.WIDE - Mower.RUNAWAY)
	var far := 0.0
	while far < 110.0:
		var p := from + d * (far + 4.0)
		if MapData.up_the_edge(p.x, p.y) > 2.0 or pilot.top_at(p.x, p.y) > Game.arena.map.data.height(p.x, p.y) + 3.0:
			break
		far += 4.0
	if far < 16.0:
		return
	var left := range(Mower.BLADES).filter(func(i: int) -> bool: return i not in _mow.lost)
	tell("loose", [t0, left.pick_random(), from, atan2(-d.x, -d.y), far])


func broke(p: Part) -> void:
	var pay := _pay()
	var big := p in _engines
	Game.loot.spill(p.foe.show, roundi((26.0 if big else 11.0) * pay), 10 if big else 6)
	if big or randf() < 0.4:
		Game.loot.drop(Loot.Kind.AA, p.foe.show)
	if big or randf() < 0.3:
		Game.loot.drop(Loot.Kind.HEAL, p.foe.show)
	if dead or not awake or down or not big:
		return
	if engines_left() == 0:
		_come_down()
	else:
		_do("lurch", 3.4, 0.2, PackedVector3Array(), _engines.find(p), 1.0)


func _pay() -> float:
	return (1.0 + 0.5 * Game.run.stage) * Run.share_of(Net.players.size()) * (0.6 + 0.4 * Net.players.size()) * Habits.bailiff()


## Where he ends up if this was it: [the ground under his middle, which way he leans].
func grave() -> Array:
	if spinning():
		var v := _mow.way.pace(Net.now())
		var end := _top.grave(Vector2(pos.x, pos.z), v) if v.length() > 1.0 else Vector2(pos.x, pos.z)
		return [Game.arena.map.data.on_ground(end.x, end.y), randf() * TAU]
	if down:
		var g := _lies(_since(Net.now())) if not (move.kind == "fall" and _since(Net.now()) < DROP) else [move.pts[1], move.yaw1]
		return [g[0], g[1]]
	var at := pilot.land_near(pos)
	if at.distance_to(Vector2(pos.x, pos.z)) > 45.0:
		at = Vector2(pos.x, pos.z)
	return [Game.arena.map.data.on_ground(at.x, at.y), randf() * TAU]


func catch_up(peer: int) -> void:
	if not awake:
		return
	if down:
		Game.horde.tell_boss_to(peer, "down", [_fell])
	else:
		for i in flight.legs.size():
			Game.horde.tell_boss_to(peer, "leg", flight.legs[i].pack() + [i == 0])
	if dead:
		Game.horde.tell_boss_to(peer, "move", move.pack())
	super(peer)
	for p in _mow.way.pieces:
		Game.horde.tell_boss_to(peer, "way", p.pack())
	for i in _mow.lost:
		Game.horde.tell_boss_to(peer, "loose", _mow.news_of(i))
	for b in _gas.bottles:
		if b.to != Vector3.INF:
			Game.horde.tell_boss_to(peer, "gas", [b.of, b.i, b.to])
	if move.kind == "stamp" and not dead:
		var still: Array[Press] = _presses.duplicate()
		if _press:
			still.push_front(_press)
		for i in still.size():
			var p := still[i]
			if p.hits > Net.now():
				Game.horde.tell_boss_to(peer, "press", [p.hits, p.at, p.yaw, p.stays < PRESS_STAYS, _nth - still.size() + i])


# --- Messages -----------------------------------------------------------------------------------------------------------------

func heard(what: String, args: Array) -> void:
	match what:
		"leg":
			if args.size() > 8 and args[8]:
				flight.legs.clear()        # Somebody who has just come in thinks he still is where he hung.
			flight.add(FlightPath.Leg.unpack(args), Net.now())
		"down":
			down = true
			_lets_go(float(args[0]))
		"burst":
			var b := Burst.new()
			b.t0 = float(args[0])
			b.gun = clampi(int(args[1]), 0, 5)
			b.a = args[2]
			b.b = args[3]
			_bursts.append(b)
			if _bursts.size() == 1:
				Sfx.at("servo_twitch", body.muzzle(b.gun), 0.0, 1.4)
		"gas":
			_gas.lock(float(args[0]), int(args[1]), args[2])
		"way":
			_mow.way.add(TopWay.Piece.unpack(args), Net.now())
		"loose":
			_mow.off(float(args[0]), int(args[1]), args[2], float(args[3]), float(args[4]))
		"out":
			_out_of_the_window(float(args[0]), int(args[1]), args[2], float(args[3]))
		"press":
			var p := Press.new()
			p.hits = float(args[0])
			p.at = args[1]
			p.yaw = float(args[2])
			_nth = int(args[4])            # Somebody who has just come in has not seen the ones before.
			if move.kind == "stamp" and move.num >= 0.0:
				p.says = SERIES[clampi(int(move.num), 0, SERIES.size() - 1)][mini(_nth, 2)]
			_nth += 1
			if args[3]:
				p.stays = 0.42             # There is one more to do.
				p.takes = 0.34
			_presses.append(p)
			Game.vfx.warn(p.at, 6.2, p.hits - Net.now())


## The second part of his music begins with the next bar after that.
func _lets_go(t: float) -> void:
	if t < _fell:
		_fell = t
		if _score:
			_score.drop(t)


func begin(m: Move) -> void:
	var facing := flight.facing(_pt) if not flight.legs.is_empty() else 0.0
	var was := _swayed(_pt, facing) if awake and not down else Vector3.ZERO
	super(m)
	# Somebody who has just sat down hears of it when it has been going on for a while. What is over by then does not happen to them.
	var late := _since(Net.now())
	if late > 0.5:
		_was = late
	_left = was - _sways(_pt, facing)
	_left_at = _pt
	_sprinkled.fill(0)
	_nth = 0
	if m.kind == "fall" and not dead:
		_lets_go(m.t0)
	if m.kind in ["fall", "drop", "mow", "dizzy", "keel"]:        # Also for somebody who came in while he was lying there.
		down = true
	if m.kind in ["carousel", "lurch", "glide", "shake", "fall", "drop"]:
		_bursts = _bursts.filter(func(b: Burst) -> bool: return b.fired > 0)
	if m.kind == "gas":
		_gas.send(m.t0, m.pts)
	if m.kind == "mow":
		_mow.wind_up(m)
	if m.kind == "inspect":
		_eyes.begin(m)
	else:
		_eyes.stop()
	if m.kind == "mail":
		for i in m.pts.size():
			var out := _xf * BACK_DOOR
			var n := Game.arena.map.data.normal(m.pts[i].x, m.pts[i].z)
			_mail.post(out, m.pts[i], n, m.t0 + (0.7 + i * 0.09) / m.tempo, 2.4 + 0.1 * (i % 5))


# --- Playing it (everywhere) --------------------------------------------------------------------------------------------------

func _process(_dt: float) -> void:
	if Game.arena.map == null or body == null:
		return
	var now := Net.now()
	var dt := clampf(now - _clock, 0.0, 0.3)
	_clock = now
	var k := Engine.get_physics_interpolation_fraction()
	body.place(_house.was.interpolate_with(_house.now, k), lerp_angle(_ring_was, _ring, k))
	var run := Game.run
	if run.phase == Run.P.RISE and not awake:
		_was = _t
		_t = now - _rise0
		_rise(dt)
	elif awake:
		if _score and not dead and run.phase == Run.P.BOSS:
			_score.tick(now)
		var was := _t
		_t = _since(now)
		_play(now, dt)
		_was = maxf(_t, was)
	if not awake:
		body.hang(_home + Vector3.UP * PIVOT, LINES, now)
	body.glow(dt)
	if down:
		var l := _xf.basis.y
		var up_side := Vector3(-l.x, 0.0, -l.z).normalized() if Vector2(l.x, l.z).length() > 0.05 else Vector3.ZERO
		var at := _xf * Vector3(0.0, -11.0, 0.0) + up_side * 5.0
		at.y = maxf(at.y, Game.ground(at) + 3.0)
		body.stare(at)
	for p in _engines + _turrets:
		if p.mesh and not p.broken:
			body.flash(p.mesh, p.foe.flash)
	body.flash(body.eye, _eye.foe.flash)
	if not dead:
		_exhaust(dt)
	_burn(dt)
	_run_loose(dt)


func _play(now: float, dt: float) -> void:
	var m := move
	var want := 1.0
	if dead:
		want = 1.0
	elif down:
		want = 0.55
	else:
		want = [0.45, 0.45, 0.55, 0.7, 1.0][engines_left()]
	_light = move_toward(_light, want, dt * 0.5)
	_run_bursts(now, dt)
	_gas.run(now, dt, self)
	_run_press(now)
	_run_beam(now)
	_run_doors()
	_look(now, dt)
	match m.kind:
		"gas":
			if beat(0.0):
				Sfx.dale("ll_gas", 1, 16.0)
		"inspect":
			_inspecting(dt)
		"carousel":
			_carousel(now, dt)
		"beam":
			if beat(0.0):
				Sfx.at("eye_open", pos, 5.0)
				Sfx.at("ufo_beam_charge", pos, 6.0, 0.6)
				Sfx.dale("ll_beam", 2, 9.0)
			if beat(BEAM_ON):
				Sfx.at("ufo_beam_fire", pos, 6.0, 0.6)
			if beat(m.secs - 0.4):
				Sfx.at("eye_close", pos, 3.0)
		"stamp":
			if beat(0.0):
				Sfx.at("shutter_open", _xf * DOOR, 3.0)
				if m.num < 0.0 and not _asked:
					_asked = true
					Sfx.say("ll_stamp", 1)
			if m.num >= 0.0 and beat(FIRST_PRESS - float(WORDS[int(m.num)][1])):
				Sfx.say("ll_stamp", int(WORDS[int(m.num)][0]))
			if beat(m.secs - 0.79):
				Sfx.at("shutter_close", _xf * DOOR, 3.0)
		"mail":
			if beat(0.0):
				Sfx.dale("ll_paper", 1, 14.0)
			if beat(0.6):
				Sfx.at("paper_shot", _xf * BACK_DOOR, 6.0, 0.6)
		"doors":
			if beat(0.0):
				Sfx.dale("ll_doors", 2, 14.0)
				Sfx.at("shutter_open", _xf * BACK_DOOR, 3.0)
			if beat(m.secs - 0.79):
				Sfx.at("shutter_close", _xf * BACK_DOOR, 3.0)
		"shake":
			if beat(0.0):
				Sfx.dale("ll_roof", 2, 9.0)
				Sfx.at("estate_rattle", pos, 6.0)
		"lurch":
			if beat(0.15):
				Sfx.dale("ll_engine", 2, 7.0)
				Sfx.at("estate_rattle", pos, 4.0)
		"glide":
			if beat(0.0):
				Sfx.at("estate_rattle", pos, 6.0)
				Sfx.dale("ll_fall", 3, 0.0)
		"fall":
			_play_fall(now)
		"mow":
			_play_mow()
		"dizzy":
			_play_dizzy()
		"keel":
			if beat(KEEL - Mower.DOWN):
				Sfx.at("mower_down", pos, 8.0)
			if beat(KEEL):
				_slam(m.at, 0.0)
				Game.vfx.explosion(m.at + Vector3.UP * 3.0, 11.0, true)
		"drop":
			if beat(2.6):
				_slam(m.at, 0.0)
	_mow.run(_pt - (1.0 - Engine.get_physics_interpolation_fraction()) / 120.0, dt, m.kind, _t)
	if dead:
		_play_dead(now)


## What he looks at.
func _look(now: float, dt: float) -> void:
	var u := _t
	var open := 0.0
	if dead:
		open = 0.55
	elif down:
		open = 1.0
		if move.kind == "mow" or move.kind == "dizzy" and u < Mower.DOWN:
			open = 0.0                 # That is what he stands on.
		elif move.kind == "fall" and u < DROP + 2.0:
			open = 1.0 if u < DROP else 0.2
	elif move.kind == "beam":
		open = 1.0 if u < move.secs - 0.5 else 0.0
	elif move.kind == "inspect":
		open = 1.0 if u > 0.35 and u < move.secs - 0.5 else 0.0
	elif move.kind in ["lurch", "glide"]:
		open = 1.0 if u < move.secs - 0.4 else 0.0
	elif u > 0.0 and now - _up_since < 1.5:
		open = 1.0
	body.open_eye(move_toward(body.gape, open, dt * 1.8))
	var c := Game.cars.nearest_alive(pos)
	if not dead:
		# While he looks at somebody nobody is home.
		body.lamps = 0.0 if move.kind == "inspect" and u < move.secs - 1.0 else 1.0
	if move.kind == "inspect" and not _eyes.marks.is_empty() and _eyes.marks[0].aim != Vector3.INF:
		body.look_at_place(_eyes.marks[0].aim, dt)
		return
	body.look_at_place(c.global_position if c and not dead and move.kind != "beam" else Vector3.INF, dt)
	if dead or down or c == null:
		return
	for i in 6:
		if not _bursts.any(func(b: Burst) -> bool: return b.gun == i) and not _sprinkles(i):
			body.aim(i, c.global_position, dt, 1.2)


# --- Guns ---------------------------------------------------------------------------------------------------------------------

func _fire(gun: int, to: Vector3, late: float) -> void:
	var tip := body.muzzle(gun)
	var dir := (to - tip).normalized()
	Game.shots.foe_shot(Horde.KIND_PLASMA, tip, dir, BOLT_SPEED, 7.0 * sting(), late, "landlord", BOLT_WIDE)
	Game.vfx.flash(tip, dir, 2.2, Color(0.65, 0.4, 1.0))


func _run_bursts(now: float, dt: float) -> void:
	for i in range(_bursts.size() - 1, -1, -1):
		var b := _bursts[i]
		if dead or down or _turrets[b.gun].broken or now > b.t0 + 2.0:
			_bursts.remove_at(i)
			continue
		var k := clampf((now - b.t0) / (BOLTS * BOLT_EVERY), 0.0, 1.0)
		body.aim(b.gun, b.a.lerp(b.b, k), dt, 9.0)
		if now < b.t0:
			var up := Vector3.UP * 0.3
			Game.vfx.beam(body.muzzle(b.gun), b.a.lerp(b.b, 0.5) + up, 0.07, Color(1.0, 0.16, 0.08), 0.03)
			Game.vfx.beam(b.a + up, b.b + up, 0.22, Color(1.0, 0.16, 0.08), 0.03)
			continue
		while b.fired < BOLTS and now >= b.t0 + b.fired * BOLT_EVERY:
			_fire(b.gun, b.a.lerp(b.b, b.fired / float(BOLTS - 1)), now - b.t0 - b.fired * BOLT_EVERY)
			if b.fired % 2 == 0:
				Sfx.at("alien_shot", body.muzzle(b.gun), 3.0, 0.62)
			b.fired += 1
		if b.fired >= BOLTS:
			_bursts.remove_at(i)


## While he turns every other gun waters the lawn. The ones in between go on looking for somebody.
func _sprinkles(gun: int) -> bool:
	return move.kind == "carousel" and gun % 2 == 0


## Turns like a lawn sprinkler. Everybody works out the same shots from the clock.
func _carousel(now: float, dt: float) -> void:
	var m := move
	if beat(0.0):
		Sfx.at("giant_groan", pos, 2.0, 1.5)
		Sfx.at("ufo_beam_charge", pos, 4.0, 0.9)
		Sfx.dale("ll_guns", 1, 18.0)
	for i in 6:
		if _turrets[i].broken or not _sprinkles(i):
			continue
		body.aim(i, _sprinkle(i, clampf(_t - 1.4, 0.0, SPRINKLES)), dt, 8.0)
		while _sprinkled[i] < int(SPRINKLES / SPRINKLE) and _t >= 1.4 + _sprinkled[i] * SPRINKLE:
			var u := _sprinkled[i] * SPRINKLE
			var late := (_t - 1.4 - u) / m.tempo
			if late < 0.3:
				_fire(i, _sprinkle(i, u), late)
				if _sprinkled[i] % 3 == 0:
					Sfx.at("alien_shot", body.muzzle(i), -2.0, 0.75)
			_sprinkled[i] += 1


## Where gun i shoots at that moment of it.
func _sprinkle(i: int, u: float) -> Vector3:
	var a := move.yaw0 + TAU * i / 6.0 + u * 0.62
	var r := 37.0 - 22.0 * cos(TAU * (u / 4.4 + i / 6.0))
	var p := move.at + Vector3(-sin(a), 0.0, -cos(a)) * r
	p.y = Game.ground(p)
	return p


# --- Eye, stamp and doors -----------------------------------------------------------------------------------------------------

func _run_beam(_now: float) -> void:
	var k := _lit(_t)
	var eye := _xf * LandlordBody.EYE_LOW
	var low := Game.ground(eye)
	body.shine(k, low)
	if move.kind != "beam" or down or dead:
		return
	if beat(0.0):
		Game.vfx.warn(Vector3(eye.x, low, eye.z), BEAM_WIDE, BEAM_ON)
	if k > 0.3 and randf() < 0.8:
		var a := randf() * TAU
		var r := sqrt(randf()) * BEAM_WIDE
		var p := Vector3(eye.x + cos(a) * r, 0.0, eye.z + sin(a) * r)
		p.y = Game.ground(p) + 0.3
		Game.vfx.dust(p, Vector3(-cos(a) * 2.0, randf_range(5.0, 11.0), -sin(a) * 2.0), 1.0, 0.4, 1.2)
		if randf() < 0.4:
			Game.vfx.ember(p + Vector3.UP * randf_range(0.0, 6.0), LandlordBody.EYE_LIGHT, Vector3.UP * 8.0)


## Everything stops, the windows go dark, and then there is only the eye.
func _inspecting(dt: float) -> void:
	var m := move
	var eye := _xf * SEES
	var shot := Inspection.shot_at(m)
	if beat(0.0) and _t < 0.5:
		Sfx.at("inspect_open", pos, 6.0)
		if _warned:
			Sfx.dale("ll_inspect", 3, 5.0)      # At once or not at all: it is his warning.
		else:
			_warned = true
			Sfx.dale("boss2_inspect", 3, 300.0)
	if beat(shot - Inspection.CHARGE) and _t < shot - Inspection.CHARGE + 0.3:
		Sfx.at("inspect_charge", eye, 6.0)
	_eyes.run(m, _t, eye, dt)
	if beat(shot) and _t < shot + 0.4:
		_eyes.fire(eye)


func _run_press(now: float) -> void:
	var opened := 0.0
	if not _presses.is_empty() and (_press == null or now >= _presses[0].hits - PRESS_OUT):
		_press = _presses.pop_front()
	if _press:
		var u := now - _press.hits
		var up := _press.stays + _press.takes
		opened = smoothstep(-1.0, -0.4, u) * (1.0 - smoothstep(up, up + 0.4, u))
		var k := clampf((u + PRESS_OUT) / PRESS_OUT, 0.0, 1.0)
		k = k * k
		if u > _press.stays:
			k = 1.0 - smoothstep(_press.stays, up, u)
		var door := _xf * DOOR
		body.hang_stamp(door, door.lerp(_press.at, k), _press.yaw, k > 0.02)
		if not _press.out and u >= -PRESS_OUT:
			_press.out = true
			Sfx.at("stamp_out", door, 6.0)
		if not _press.down and u >= 0.0:
			_press.down = true
			_stamped(_press)
		if not _press.back and u >= _press.stays:
			_press.back = true
			Sfx.at("stamp_back", _press.at, 2.0)
		if u > up + 0.5 or down:
			body.hang_stamp(door, door, 0.0, false)
			_press = null
	if down:
		_presses.clear()
	if move.kind == "stamp" and not down:
		opened = maxf(opened, smoothstep(0.0, 0.6, _t) * (1.0 - smoothstep(move.secs - 0.5, move.secs, _t)))
	body.open_door(0, 0.0 if down else opened)


func _stamped(p: Press) -> void:
	var hit := false
	for c: Car in Game.cars.all.values():
		hit = hit or c.slot == Net.my_slot and c.alive and c.global_position.distance_to(p.at) < 6.2
	squash(p.at, 5.8, 56.0, 15.0, 10.0, "stamp")
	ripple(p.at, p.hits, 22.0, 27.0, 23.0)
	_crush(p.at, 6.0)
	Game.vfx.explosion(p.at, 5.4, false, true)
	for i in 16:
		var a := TAU * i / 16.0
		Game.vfx.dust(p.at + Vector3(cos(a), 0.1, sin(a)) * 3.0, Vector3(cos(a), 0.3, sin(a)) * 13.0, 2.8, 0.7, 0.9)
	Sfx.at("stamp_hit", p.at, 8.0)
	Sfx.at("slam_impact", p.at, -3.0, 0.6)
	Sfx.at("ink_splat", p.at, 2.0)
	Game.cam.shake(0.9, p.at)
	_print(p)
	if hit:
		Game.hud.word(p.at + Vector3.UP * 3.0, PRINTS[p.says], Look.RED)


## What it says on the ground from now on.
func _print(p: Press) -> void:
	var d := Decal.new()
	d.texture_albedo = _papers[p.says]
	d.size = Vector3(12.0, 5.0, 6.0)
	d.cull_mask = 1
	d.upper_fade = 0.1
	d.lower_fade = 0.1
	d.top_level = true
	add_child(d)
	d.global_transform = Transform3D(Basis(Vector3.UP, p.yaw), p.at)
	_prints.append(d)
	if _prints.size() > 9:
		(_prints.pop_front() as Decal).queue_free()


func _run_doors() -> void:
	var k := 0.0
	if move.kind in ["doors", "mail"] and not down:
		k = smoothstep(0.0, 0.7, _t) * (1.0 - smoothstep(move.secs - 0.7, move.secs, _t))
	body.open_door(1, k)
	var from := _xf * BACK_DOOR
	body.shine_lift(k if move.kind == "doors" and not down else 0.0, from, Game.ground(from))


## Host: whoever stands under it and is not a car does not get up again.
func _crush(at: Vector3, r: float) -> void:
	if not multiplayer.is_server():
		return
	for f in Game.horde.near(at, r):
		if f.boss == null:
			Game.horde._take(f, 9999.0, Foe.BLAST, Vector3.UP, 12.0, -1)


## Host: his own people get what is meant for others, too. The big ones are only half dead afterwards.
func scald(at: Vector3, r: float) -> void:
	if not multiplayer.is_server():
		return
	for f in Game.horde.near(at, r):
		if f.boss == null:
			Game.horde._take(f, f.max_hp * 0.5 if f.elite else 9999.0, Foe.BLAST, Vector3.UP, 12.0, -1)


# --- On the ground ------------------------------------------------------------------------------------------------------------

func _play_fall(now: float) -> void:
	var m := move
	if beat(0.0):
		Sfx.at("estate_fall", pos, 9.0)
		Sfx.at("giant_groan", pos, 6.0, 0.6)
		Game.vfx.warn(m.pts[1], 23.0, DROP - _t, Color(1.0, 0.22, 0.10))
	if not beat(DROP):
		_wobble(m.pts[1], _t - DROP, WOBBLE)
		if beat(DROP + WOBBLE):
			_slam(m.pts[1], 0.0)
			if not dead:
				Sfx.dale("ll_down", 2, 6.0)
		return
	var g: Vector3 = m.pts[1]
	var phi: float = _lies(DROP)[1]
	var edge := g + Rim.toward(phi) * 16.0
	edge.y = Game.ground(edge)
	squash(g, 22.0, 60.0, 24.0, 13.0, "estate")
	ripple(g, m.t0 + DROP, 26.0, 62.0, 31.0)
	_crush(g, 21.0)
	Game.vfx.explosion(edge, 11.0, true)
	for i in 3:
		Game.vfx.explosion(g + Vector3(randf_range(-9, 9), 1.0, randf_range(-9, 9)), 7.0, i == 0, true)
	_blast_of_air(g, 1.4)
	Game.vfx.chunks("rock", edge, Vector3.UP * 13.0, 40)
	Game.vfx.chunks("metal", edge, Vector3.UP * 12.0, 30)
	Sfx.at("giant_fall", g, -8.0, 0.7)
	Sfx.at("explosion_big", edge, -6.0, 0.7)
	Game.cam.shake(1.0, g)
	# Nothing under him survives that.
	if multiplayer.is_server():
		for p in _engines + _turrets:
			if not p.broken:
				tell("plate", [parts.find(p), Vector3.UP])
				broke(p)


## Round and round on his edge, faster and faster, until he lies flat.
func _wobble(g: Vector3, w: float, secs: float) -> void:
	if w <= 0.0 or w >= secs:
		return
	var was := maxf(w - (_t - _was), 0.0)
	if int(Rim.run(w, secs) / PI) != int(Rim.run(was, secs) / PI):
		var l := _lies(_t)
		var p := g + Rim.toward(l[1]) * Rim.reach(l[2])
		p.y = Game.ground(p)
		Sfx.at("rim_wub", p, 5.0, 0.8 + 0.5 * w / secs)
		Sfx.at("slam_impact", p, -2.0, 0.6)
		Game.cam.shake(0.3, p)
		for i in 7:
			Game.vfx.dust(p, Vector3(randf_range(-6, 6), 2.0, randf_range(-6, 6)), 2.6, 0.6, 0.9)
	if randf() < 0.7:
		var l := _lies(_t)
		var p := g + Rim.toward(l[1]) * Rim.reach(l[2])
		p.y = Game.ground(p) + 0.2
		Game.vfx.sparks(p, Vector3.UP, 3)


## All of him comes down flat, once more.
func _slam(g: Vector3, wave_dmg: float) -> void:
	Sfx.at("giant_step", g, 8.0, 0.55)
	Sfx.at("slam_impact", g, 5.0, 0.5)
	Game.cam.shake(0.9, g)
	_blast_of_air(g, 0.75)
	_crush(g, 13.0)
	if wave_dmg > 0.0:
		ripple(g, Net.now(), 25.0, 58.0, wave_dmg)


## Up on his point. Everybody off.
func _play_mow() -> void:
	if beat(0.0) and _t < 0.5:
		Sfx.at("mower_out", pos, 8.0)
		Sfx.at("giant_groan", pos, 4.0, 0.8)
		if _named:
			Sfx.dale("ll_mower", 2, 9.0)
		else:
			_named = true
			Sfx.dale("boss2_mower", 3, 300.0)
			Game.hud.title("GROUNDS MAINTENANCE", "Get off the red carpet. Tall things throw him back.", Look.RED)
	if beat(0.35) and _t < 0.9:
		Sfx.at("mower_up", pos, 8.0)
	if beat(Mower.THROWS):
		_blast_of_air(move.at, 1.2)
		Game.cam.shake(0.7, pos)
		_crush(move.at, 23.0)
	if multiplayer.is_server() and _t > Mower.UP and Engine.get_process_frames() % 5 == 0:
		_mow_down_the_crowd()


func _play_dizzy() -> void:
	var m := move
	if beat(0.0) and _t < 0.5:
		Sfx.at("mower_down", pos, 8.0)
	if beat(Mower.DOWN):
		_slam(m.at, 0.0)
		_crush(m.at, 23.0)
		for i in 5:
			var p := m.at + Rim.toward(m.yaw1 + (i - 2) * 0.35) * 21.0
			p.y = Game.ground(p)
			Game.vfx.chunks("rock", p, Vector3.UP * 11.0, 12)
			Game.vfx.dust(p, Vector3.UP * 6.0, 4.0, 0.9, 1.2)
		Sfx.dale("ll_dizzy", 2, 6.0)


## Host: whoever is in his way and not a car comes apart. The big ones only once in a while.
func _mow_down_the_crowd() -> void:
	var at := Vector3(pos.x, 0.0, pos.z)
	at.y = Game.ground(at)
	for f in Game.horde.near(at, Mower.WIDE):
		if f.boss or absf(f.pos.y - Game.ground(f.pos)) > 3.0:
			continue
		if f.elite:
			if float(_mown.get(f.id, 0.0)) > _pt:
				continue
			_mown[f.id] = _pt + 2.0
		Game.horde._take(f, f.max_hp * 0.5 if f.elite else 9999.0, Foe.BLAST, (f.pos - at).normalized(), 16.0, -1)


## Everywhere: one piece of somebody's furniture, through a window that was shut.
func _out_of_the_window(t0: float, i: int, to: Vector3, secs: float) -> void:
	var late := Net.now() - t0
	if dead or late > secs * 0.8:
		return
	var t: Tower = _towers[i % _towers.size()]
	var from := _xf * (t.mid + t.turn * Vector3(randf_range(-0.7, 0.7) * t.half.x, randf_range(-0.2, 0.8) * t.half.y, (t.half.z + 0.6) * (1.0 if i % 2 == 0 else -1.0)))
	var things := Shots.TENANTS.keys()
	Game.shots.foe_lob(Horde.KIND_ROCK, from, to, secs, 30.0 * sting(), 3.2, late, randf_range(1.35, 1.6), "tenants", things[(i + int(move.t0 * 7.0)) % things.size()])
	Game.vfx.warn(to, 3.0, secs - late)
	Sfx.at("window_break", from, 1.0)
	Game.vfx.chunks("glass", from, (to - from).normalized() * 6.0, 9)


# --- What burns, smokes and falls off -----------------------------------------------------------------------------------------

func _exhaust(dt: float) -> void:
	if down or body.burning <= 0.01:
		return
	for i in 4:
		if _engines[i].broken:
			continue
		var low := body.global_transform * Vector3(_engines[i].b.x, -8.3, _engines[i].b.z)
		var k := (0.8 + randf() * 0.4) * minf(body.burning * 4.0 - i, 1.0)
		if k <= 0.0:
			continue
		Game.trails.dot(low, 5.5 * k, Color(0.30, 1.0, 0.14))
		Game.trails.tongue(low + Vector3.UP, -body.global_basis.y, 8.0 * k, Color(0.22, 0.9, 0.10), 0.03)
		if randf() < dt * 22.0:
			Game.vfx.ember(low, LandlordBody.GREEN, Vector3.DOWN * 9.0)
	if awake:
		_puff -= dt
		if _puff <= 0.0:
			_puff = 0.045
			_wash(0.55)


## What comes down from him goes along the ground.
func _wash(k: float) -> void:
	var high := pos.y - Game.ground(pos)
	if high > 44.0:
		return
	var a := randf() * TAU
	var w := Vector3(cos(a), 0.0, sin(a))
	var p := Vector3(pos.x, 0.0, pos.z) + w * randf_range(8.0, 19.0)
	p.y = Game.ground(p) + 0.3
	Game.vfx.dust(p, w * 12.0 * k + Vector3.UP, 2.4 * k + 0.8, 0.45 * k + 0.1, 1.0)


func _burn(dt: float) -> void:
	_shook += dt
	if _shook < 0.06:
		return
	_shook = 0.0
	for i in 4:
		if _engines[i].broken and not down:
			var p := _xf * (_engines[i].a + Vector3.UP * 1.0)
			Game.vfx.flame(p, 1.8, Vector3.DOWN * 2.0, 0.5)
			Game.vfx.smoke(p + Vector3.UP, 2.4, 0.5, Color(0.10, 0.10, 0.09), Vector3.UP * 4.0)
	for t in _towers:
		if t.part.broken:
			var top := t.mid + t.turn * Vector3(randf_range(-0.7, 0.7) * t.half.x, t.half.y * randf_range(0.1, 1.0), randf_range(-0.7, 0.7) * t.half.z)
			Game.vfx.flame(_xf * top, 2.0, Vector3.UP * 3.0, 0.6)
			if randf() < 0.5:
				Game.vfx.smoke(_xf * top + Vector3.UP * 2.0, 3.0, 0.45, Color(0.08, 0.08, 0.08), Vector3.UP * 6.0)


## Everywhere: a boiler goes, a gun, or everybody in one of his buildings.
func _open(p: Part) -> void:
	var at := p.foe.show
	if p in _engines:
		Game.vfx.explosion(at, 7.5)
		Game.vfx.light(at, LandlordBody.GREEN, 16.0, 70.0, 0.4)
		Game.vfx.shock(at, 16.0, LandlordBody.GREEN, 0.5)
		Game.vfx.chunks("metal", at, Vector3.UP * 3.0, 34)
		Sfx.at("boiler_blow", at, 8.0)
		Sfx.at("explosion_big", at, -6.0, 0.8)
		Game.cam.shake(0.8, at)
	elif p in _turrets:
		Game.vfx.explosion(at, 3.6)
		Game.vfx.chunks("metal", at, Vector3.UP * 3.0, 14)
		Sfx.at("explosion_medium", at, 3.0)
		Game.cam.shake(0.35, at)
	else:
		for i in 4:
			Game.vfx.explosion(at + _xf.basis * Vector3(randf_range(-2, 2), randf_range(-2, 3), randf_range(-2, 2)), 4.0, i < 2, i > 0)
		Game.vfx.chunks("rock", at, Vector3.UP * 7.0, 24)
		Game.vfx.chunks("glass", at, Vector3.UP * 7.0, 24)
		Game.vfx.chunks("wood", at, Vector3.UP * 6.0, 10)
		Sfx.at("explosion_medium", at, 5.0, 0.8)
		Sfx.at("window_break", at, 5.0)
		Game.cam.shake(0.5, at)


func _break(p: Part, dir: Vector3) -> void:
	var was := p.broken
	super(p, dir)
	if was or not p.plate:
		return
	if p in _engines:
		p.foe.alive = false
		body.lose_engine(_engines.find(p))
	elif p in _turrets:
		p.foe.alive = false
		body.lose_gun(_turrets.find(p))


# --- The end of him -----------------------------------------------------------------------------------------------------------

func died() -> void:
	# `pos` and `yaw` have just been set to where he ends up: see grave().
	var at := pos
	var phi := yaw
	var late := Net.now() - _died > bury_secs()
	_bursts.clear()
	_caught.clear()
	_mail.clear()
	_gas.clear()
	_eyes.stop()
	_mow.stop()
	_score = null
	for c: Car in Game.cars.all.values():
		c.light_at = Vector3.INF
	if not late:
		Sfx.music("", 0.6)
		Sfx.at("boss_dead", _xf.origin, 6.0)
		Sfx.dale("ll_dead", 3, 0.0)
	var m := Move.new()
	m.t0 = _died
	m.at = at
	m.yaw1 = phi
	var u := maxf((_died - move.t0) * move.tempo, 0.0)
	if not down:
		m.kind = "fall"
		m.secs = DROP + WOBBLE
		m.at = flight.place(_died)
		m.yaw0 = flight.facing(_died)
		m.pts = PackedVector3Array([Vector3.ZERO, at])
	elif move.kind == "fall" and u < DROP + WOBBLE or move.kind == "keel":
		m = move                       # He is on his way already.
	elif spinning():
		var v := _mow.way.pace(_died) if move.kind != "mow" or u > Mower.UP else Vector2.ZERO
		m.kind = "keel"
		m.secs = KEEL
		_ran_down = move if move.kind == "dizzy" else null
		m.yaw0 = own_turn(_died)
		m.num = 0.0 if move.kind != "mow" or u > Mower.UP else Rim.REST * (1.0 - smoothstep(0.0, 1.3, u))
		if m.num > 0.0:
			m.yaw1 = move.yaw1
		var from := _mow.way.place(_died)
		m.pts = PackedVector3Array([Game.arena.map.data.on_ground(from.x, from.y), Vector3(v.x, 0.0, v.y)])
	else:
		var g := _lies(u)
		m.kind = "drop"
		m.secs = 2.6
		m.yaw0 = g[3]
		m.num = g[2]
		m.pts = PackedVector3Array([Vector3(0.0, g[4], 0.0)])       # As deep in the ground as he is already.
	begin(m)
	_t = _since(Net.now())
	_was = _t if late else 0.0
	if late:
		body.dark()
		for t in _towers:
			t.part.broken = true


func bury_secs() -> float:
	return (DROP + WOBBLE + 1.6 if move.kind == "fall" else 5.4) + maxf(move.t0 - _died, 0.0)


func _play_dead(now: float) -> void:
	var u := now - _died
	var was := u - (_t - _was) / move.tempo
	for i in 9:
		var at := 0.15 + i * 0.36
		if u >= at and was < at:
			var t: Tower = _towers[i % _towers.size()]
			var p := _xf * (t.mid + Vector3(randf_range(-2, 2), randf_range(-3, 3), randf_range(-2, 2)))
			Game.vfx.explosion(p, randf_range(4.0, 7.0), true, i % 2 == 1)
			Game.vfx.chunks("rock", p, Vector3.UP * 7.0, 16)
			Sfx.at("explosion_medium", p, 4.0, randf_range(0.7, 0.9))
			Game.cam.shake(0.4, p)
			body.lamps = maxf(body.lamps - 0.13, 0.05) if i < 8 else 0.0
			if not t.part.broken:
				t.part.broken = true
	var end := move.t0 - _died + (DROP if move.kind == "fall" else KEEL if move.kind == "keel" else 2.2)
	if u >= end and was < end:
		body.dark()
		Sfx.dale("boss2_dead", 3, 0.0)
		if multiplayer.is_server():
			for k in 7:
				Game.loot.spill(pos + Vector3(randf_range(-9, 9), 1.0, randf_range(-9, 9)), roundi(26.0 * _pay()), 11)
			for k in 2 + Net.players.size() / 2:
				Game.loot.drop(Loot.Kind.HEAL, pos + Vector3(randf_range(-7, 7), 1.0, randf_range(-7, 7)))
