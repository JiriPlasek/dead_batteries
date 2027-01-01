class_name Trophies
extends Node3D
## What this player has won for good: a battery cast in metal for every setting that counts, on the rim of Dale's table from
## then on, with the first time engraved on its plate. Nothing of it is loaded before there is one to show. Everybody sees
## their own; nothing of this is sent.

const MODEL := "res://assets/room/props/trophy_battery.glb"
const PICTURE := "res://assets/room/props/%s_%s.jpg"
const BALL := "res://assets/room/trophy_ball.jpg"       ## What there is to be seen in them (tools/dev/room_ball.gd --at=...).
const SETS: Dictionary[String, String] = {"norm": "trophy", "worse": "trophy_worse"}        ## Brass, and blackened steel.
## Where they stand on the rim, to the right and to the left of somebody's beer, and how many degrees they are turned towards
## whoever opens the game.
const PLACES: Dictionary[String, Vector4] = {"norm": Vector4(1.20, Room.RIM_Y, 3.590, 18.0), "worse": Vector4(0.74, Room.RIM_Y, 3.586, 14.0)}
## Where the lobby looks from when there is something to show: its usual place has the panel with the cars in front of that part
## of the rim. Further to the right and straighter ahead, so the people stay where they are in the picture.
const LOBBY: Array[Vector3] = [Vector3(-0.16, 1.75, 7.3), Vector3(1.10, 0.95, -1.2)]
## The plate, in the trophy's own metres: its middle, how far it leans back, and how much room there is inside its line.
const PLATE := Vector3(0.0, 0.0259, -0.05315)
const LEAN := 6.1
const WIDE := 0.070
const INK := Color(0.085, 0.048, 0.022, 0.94)
const SHINE: Dictionary[String, float] = {"norm": 3.0, "worse": 5.0}    ## How strongly they show the room around them.
const WARM := Color(1.06, 1.0, 0.90)       ## The strips over the floor are greenish, and brass makes olive of that.
const MONTHS: Array[String] = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

var all: Dictionary[String, Node3D] = {}   ## What stands there, by setting.
var _light := Color.BLACK
static var _fonts: Array[FontFile] = []


func _init() -> void:
	name = "Trophies"


## Before the first picture of the room, which is drawn behind the loading screen: so they are in it, like everything else.
func _ready() -> void:
	set_process(false)
	for id: String in PLACES:
		if not Career.plate(id).is_empty():
			_stand(id)


## Looks into the book and puts up what is missing. To be called when something has just been won. Somebody is playing then, so
## another core reads the files first and it takes a few pictures until the thing stands there.
func refresh() -> void:
	for id: String in PLACES:
		if all.has(id):
			_engrave(all[id], lines(Career.plate(id)))
		elif not Career.plate(id).is_empty():
			var need: Array[String] = [MODEL, BALL, PICTURE % [SETS[id], "diff"], PICTURE % [SETS[id], "arm"]]
			var got: Array[Resource] = []
			for path in need:
				Early.fetch(path, func(r: Resource) -> void:
					got.append(r)
					if got.size() == need.size() and not all.has(id):
						_stand(id))


## The room asks before it shows one of its views.
func into_view(id: String, v: RoomCam.View) -> RoomCam.View:
	if id == "lobby" and not all.is_empty():
		v.at = LOBBY[0]
		v.to = LOBBY[1]
	return v


## The thing itself, standing nowhere yet, so that somebody can hold it as well: 20 cm high, its origin under the middle of it, its
## front towards -z. `says` is what Career.plate() knows. Its metal is its own, get_meta("metal"): where the light is another one,
## it wants another picture to show ("t_room"), another strength ("level") or another colour ("tint").
static func figure(id: String, says: Dictionary) -> Node3D:
	var t := (load(MODEL) as PackedScene).instantiate() as Node3D
	var m := ShaderMaterial.new()
	m.shader = preload("res://room/silver.gdshader")
	for k: String in ["diff", "arm"]:
		m.set_shader_parameter("t_" + k, load(PICTURE % [SETS[id], k]))
	m.set_shader_parameter("t_nor", load(PICTURE % ["trophy", "nor"]))
	m.set_shader_parameter("t_room", load(BALL))
	m.set_shader_parameter("level", SHINE[id])
	m.set_shader_parameter("shade", 1.0)
	m.set_shader_parameter("tint", WARM)
	for q in t.find_children("*", "MeshInstance3D", true, false):
		var mi := q as MeshInstance3D
		mi.material_override = m
		mi.layers = Room.LAYER | Room.LOOSE
	t.set_meta("metal", m)
	_engrave(t, lines(says))
	return t


func _stand(id: String) -> void:
	var p := PLACES[id]
	var t := figure(id, Career.plate(id))
	t.position = Vector3(p.x, p.y, p.z)
	t.rotation.y = PI + deg_to_rad(p.w)
	add_child(t)
	all[id] = t
	_light = Color.BLACK
	set_process(true)


## The lamp over the table is most of what they show. When Dale puts a blue foil in front of it, they know.
func _process(_dt: float) -> void:
	var room := Game.room
	var l := room.lamp_tone * (room.lamp_level * float(room.levels.get(1, 1.0)))
	if l == _light:
		return
	_light = l
	for t: Node3D in all.values():
		(t.get_meta("metal") as ShaderMaterial).set_shader_parameter("tint", WARM * Color.WHITE.lerp(l, 0.6))


# --- The plate -------------------------------------------------------------------------------------------------------------------

## What is on it, the name first. Whatever nobody knows any more is left out.
static func lines(says: Dictionary) -> PackedStringArray:
	var out: PackedStringArray = [str(says.get("name", ""))]
	var car := str(says.get("car", ""))
	var others := int(says.get("people", 1)) - 1
	var with := "" if others < 1 else "with 1 other" if others == 1 else "with %d others" % others
	var title := Content.cars[car].name if Content.cars.has(car) else ""
	if title != "" or with != "":
		out.append(", ".join(PackedStringArray([title, with]).slice(0 if title != "" else 1, 2 if with != "" else 1)))
	var day := str(says.get("date", "")).split("-")
	var when := ""
	if day.size() == 3 and int(day[1]) in range(1, 13):
		when = "%d %s %s" % [int(day[2]), MONTHS[int(day[1]) - 1], day[0]]
	var mins := ceili(float(says.get("secs", 0)) / 60.0)
	if mins > 0:
		when += (", " if when != "" else "") + ("%d min" % mins)
	if when != "":
		out.append(when)
	return out


## Cut into the brass and filled with black: the name as large as it can be, the rest small under it.
static func _engrave(t: Node3D, text: PackedStringArray) -> void:
	for old in t.find_children("Line*", "Label3D", false, false):
		t.remove_child(old)
		old.queue_free()
	if _fonts.is_empty():
		# It is read from close by and seen from four metres away. Without smaller copies of the letters it would flicker there.
		for f: FontFile in [Look.bold, Look.semi]:
			var g := f.duplicate() as FontFile
			g.generate_mipmaps = true
			_fonts.append(g)
	var lean := Basis(Vector3.RIGHT, deg_to_rad(LEAN)) * Basis(Vector3.UP, PI)
	var high: PackedFloat32Array = [0.0115, 0.0038] if text.size() < 2 else [0.0095, 0.0038] if text.size() == 2 else [0.0084, 0.0035, 0.0035]
	var gap: PackedFloat32Array = [0.0, 0.0025, 0.0020]
	var y := 0.0
	for i in text.size():
		y += (high[i] + gap[i]) * 0.5
	for i in text.size():
		var size := 72 if i == 0 else 40
		var l := Label3D.new()
		l.name = "Line%d" % i
		l.font = _fonts[mini(i, 1)]
		l.font_size = size
		l.outline_size = 0
		l.text = text[i].to_upper()
		l.modulate = INK
		l.shaded = false
		l.double_sided = false
		l.layers = Room.LAYER | Room.LOOSE
		l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Capitals are 0.7 as high as the letters are large, and nothing hangs down below them.
		l.pixel_size = high[i] / (size * 0.70)
		l.offset.y = (l.font.get_ascent(size) - l.font.get_descent(size)) * 0.5 - size * 0.35
		var wide := l.font.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x * l.pixel_size
		if wide > WIDE:
			l.pixel_size *= WIDE / wide
		t.add_child(l)
		y -= gap[i]
		l.transform = Transform3D(lean, PLATE + lean * Vector3(0.0, y - high[i] * 0.5, 0.0))
		y -= high[i]
