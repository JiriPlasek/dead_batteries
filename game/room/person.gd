class_name Person
extends Node3D
## One of the regulars, at human size, facing -Z. All of them share one set of clips. On top of a clip a person can look at
## something, hold something, reach for something, keep the arms busy with a second clip, blink and pull a face.

const DIR := "res://assets/characters/humans/"
const UPPER: Array[String] = ["Spine", "Chest", "UpperChest", "Neck", "Head", "Jaw",
	"LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand"]
const FACES: Array[String] = ["angry", "blink", "grin", "pain"]

static var _lib: AnimationLibrary
static var _about: Dictionary = {}

var id := ""
var body: BodyModel
var skel: Skeleton3D
var size := 1.0                          ## Taller or shorter than the body the clips were made for.
var look_to := Vector3.INF               ## What this person looks at. INF: wherever the clip looks.
var look_w := 0.75
var over := ""                           ## A second clip, only for what is above the belt.
var over_t := 0.0
var over_w := 0.0
var fingers := ""                        ## The right hand's fingers do what they do in this clip...
var fingers_t := 0.0                     ## ...at this moment of it...
var wide := 0.0                          ## ...and are this far on the way to the same grip on something wider.
var rate := 1.0
var alive := true                        ## Blinks.
var faded := 0.0
var _far: Array[MeshInstance3D] = []     ## The same body with a tenth of the triangles.
var after := Callable()                  ## Last word on the pose, for arms that have to be somewhere.
var held: Dictionary[String, Node3D] = {}
var _face: MeshInstance3D
var _shapes: Dictionary[String, int] = {}
var _mood: Dictionary[String, float] = {}
var _want: Dictionary[String, float] = {}
var _blink := 2.0
var _yaw := 0.0
var _pitch := 0.0
var _hands: Dictionary[String, BoneAttachment3D] = {}
var _tracks: Dictionary[String, Dictionary] = {}


static func exists(id_: String) -> bool:
	return BodyModel.exists(DIR, id_)


static func clips() -> AnimationLibrary:
	if _lib == null:
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "anim_library.json"))
		_about = v if v is Dictionary else {}
		var root := (load(DIR + "anim_library.glb") as PackedScene).instantiate()
		var ap: AnimationPlayer = root.find_children("*", "AnimationPlayer", true, false)[0]
		_lib = ap.get_animation_library(ap.get_animation_library_list()[0])
		var all: Dictionary = _about.get("clips", {})
		for c in _lib.get_animation_list():
			var d: Dictionary = all.get(str(c), {})
			_lib.get_animation(c).loop_mode = Animation.LOOP_LINEAR if bool(d.get("loop", false)) else Animation.LOOP_NONE
		root.free()
	return _lib


## What is known about a clip, whoever plays it.
static func facts(c: String) -> Dictionary:
	clips()
	var all: Dictionary = _about.get("clips", {})
	return all.get(c, {})


static func make(id_: String) -> Person:
	var b := BodyModel.make(DIR, id_)
	if b == null:
		return null
	var p := Person.new()
	p.id = id_
	p.name = id_.to_pascal_case()
	p.body = b
	p.skel = b.skel
	p.size = float(b.info.get("motion_scale", 1.0))
	p.add_child(b)
	var ap := AnimationPlayer.new()
	b.get_child(0).add_child(ap)
	ap.root_node = NodePath("..")
	ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	ap.add_animation_library(&"", clips())
	b.anim = ap
	b.info["clips"] = _about.get("clips", {})
	b.skel.motion_scale = p.size
	p._face = b.meshes.get(id_)
	if p._face:
		for f in FACES:
			var i := p._face.find_blend_shape_by_name(f)
			if i >= 0:
				p._shapes[f] = i
	p._blink = randf_range(0.5, 4.0)
	return p


# --- Moving -------------------------------------------------------------------------------------------------------------------

func play(c: String, blend := 0.25, speed := 1.0, from := 0.0) -> void:
	body.play(c, blend, speed, from)


func clip() -> String:
	return body.clip


## Facts about a clip: impact, hold, reach_m, metres_per_cycle...
func about(c: String) -> Dictionary:
	return body.clip_info(c)


func t() -> float:
	return body.anim.current_animation_position if body.anim.is_playing() else body.secs(body.clip)


func done() -> bool:
	return not body.anim.is_playing()


## Keeps the legs and changes what the rest does.
func busy(c: String, at: float, w: float) -> void:
	over = c
	over_t = at
	over_w = w


func feel(f: String, amount: float) -> void:
	_want[f] = amount


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	body.advance(dt * rate)
	if over_w > 0.001 and over != "":
		_mix(over, over_t, over_w)
	if fingers != "":
		_mix(fingers, fingers_t, 1.0, true)
		if wide > 0.001:
			_mix(own("grip_wide"), 0.0, wide, true)
	_look(dt)
	if after.is_valid():
		after.call(dt)
	_faces(dt)


func _mix(c: String, t_: float, w: float, only_fingers := false) -> void:
	var key := c + ("|" if only_fingers else "")
	if not _tracks.has(key):
		var a := body.anim.get_animation(c)
		var d := {}
		for i in a.get_track_count():
			if a.track_get_type(i) == Animation.TYPE_ROTATION_3D:
				var b := skel.find_bone(str(a.track_get_path(i)).get_slice(":", 1))
				var n := skel.get_bone_name(b)
				var finger := n.contains("Thumb") or n.contains("Proximal") or n.contains("Intermediate") or n.contains("Distal")
				if finger and (not only_fingers or n.begins_with("Right")) or UPPER.has(n) and not only_fingers:
					d[i] = b
		_tracks[key] = d
	var anim := body.anim.get_animation(c)
	var at := fposmod(t_, anim.length) if anim.loop_mode != Animation.LOOP_NONE else clampf(t_, 0.0, anim.length)
	var tr: Dictionary = _tracks[key]
	for i: int in tr:
		var b: int = tr[i]
		skel.set_bone_pose_rotation(b, skel.get_bone_pose_rotation(b).slerp(anim.rotation_track_interpolate(i, at), w))


## Neck and head share the turn, the eyes do the rest.
func _look(dt: float) -> void:
	var y := 0.0
	var p := 0.0
	var head := body.bone("Head")
	if look_to != Vector3.INF:
		var from := body.at(head).origin
		var d := global_basis.orthonormalized().inverse() * (look_to - from)
		y = clampf(atan2(-d.x, -d.z), -1.25, 1.25)
		p = clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.75, 0.6)
	var k := 1.0 - exp(-dt * 7.0)
	_yaw = lerpf(_yaw, y * look_w, k)
	_pitch = lerpf(_pitch, p * look_w, k)
	if absf(_yaw) + absf(_pitch) < 0.004:
		return
	var side := global_basis.orthonormalized() * Vector3.RIGHT
	for n: String in ["Neck", "Head"]:
		var w := 0.4 if n == "Neck" else 0.6
		body.bend(body.bone(n), Quaternion(Vector3.UP, _yaw * w) * Quaternion(side, _pitch * w))


func _faces(dt: float) -> void:
	if _face == null:
		return
	_blink -= dt
	if _blink < -0.13:
		_blink = randf_range(1.2, 5.5)
	for f in _shapes:
		var v := float(_want.get(f, 0.0))
		if f == "blink":
			v = maxf(v, 1.0 if alive and _blink < 0.0 else 0.0)
		var old := float(_mood.get(f, 0.0))
		if absf(v - old) < 0.005:
			continue
		_mood[f] = move_toward(old, v, dt * (16.0 if f == "blink" else 7.0))
		_face.set_blend_shape_value(_shapes[f], _mood[f])


# --- Hands --------------------------------------------------------------------------------------------------------------------

## Puts something into a hand, the way the clips expect it ("transmitter", "bottle", "small_object").
func hold(thing: Node3D, as_what: String) -> void:
	var d: Dictionary = (_about.get("props", {}) as Dictionary).get(as_what, {})
	if d.is_empty():
		return
	drop(as_what)
	var hand := str(d["bone"])
	if not _hands.has(hand):
		var ba := BoneAttachment3D.new()
		skel.add_child(ba)
		ba.bone_name = hand
		_hands[hand] = ba
	_hands[hand].add_child(thing)
	var g := grip(as_what)
	thing.transform = Transform3D(g.basis, g.origin * size)
	held[as_what] = thing


## Hands differ. A clip or a thing to hold may have been made for this pair of them.
func own(n: String) -> String:
	var mine := n + "_" + id
	return mine if body.has(mine) or can_hold(mine) else n


## Switching a car on: where the wrist is in the car's own axes, in real metres, at that moment of the clip. The finger
## finds the switch behind the middle of the roof of a car 7 cm long; `length` is how long this one is.
func flick(at: float, length: float) -> Transform3D:
	var d := facts(own("flick_switch"))
	var rows: Array = d["hand_in_car"]
	var f := clampf(at * 30.0, 0.0, rows.size() - 1.001)
	var a: Array = rows[int(f)]
	var b: Array = rows[int(f) + 1]
	var k := f - floorf(f)
	var turn := Quaternion(float(a[3]), float(a[4]), float(a[5]), float(a[6])).normalized().slerp(Quaternion(float(b[3]), float(b[4]), float(b[5]), float(b[6])).normalized(), k)
	var nearer := float((d["switch_in_car"] as Array)[2]) * (length / 0.07 - 1.0) * smoothstep(0.0, 0.45, at)
	return Transform3D(Basis(turn), _v3(a).lerp(_v3(b), k) + Vector3(0, 0, nearer))


func can_hold(what: String) -> bool:
	return (_about.get("props", {}) as Dictionary).has(what)


func drop(what: String) -> void:
	if held.has(what):
		held[what].queue_free()
		held.erase(what)


## Where a thing of that kind sits in the hand: place and turn as the hand bone sees it, for a body of normal size.
func grip(as_what: String) -> Transform3D:
	var d: Dictionary = (_about.get("props", {}) as Dictionary).get(as_what, {})
	if d.is_empty():
		return Transform3D.IDENTITY
	return Transform3D(Basis(_v3(d["basis_x"]), _v3(d["basis_y"]), _v3(d["basis_z"])).orthonormalized(), _v3(d["position"]))


func prop_fact(what: String, key: String, otherwise: float) -> float:
	var d: Dictionary = (_about.get("props", {}) as Dictionary).get(what, {})
	return float(d.get(key, otherwise))


static func _v3(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


## Bends forward from the hips and keeps the legs straight. `lie` metres of the belly go over the edge of the table.
func bow(a: float, lie := 0.0) -> void:
	var side := global_basis.x.normalized()
	if lie > 0.0:
		var k := global_basis.get_scale().x
		var pose := body.pose_of("Hips")
		pose.origin += skel.global_basis.inverse() * ((-global_basis.z.normalized() * lie + Vector3.UP * lie * 0.22) * k)
		body.put("Hips", pose)
	body.bend(body.bone("Hips"), Quaternion(side, -a * 0.55))
	var legs := Quaternion(side, a * 0.55 - atan2(lie, 0.95 * size))
	body.bend(body.bone("LeftUpperLeg"), legs)
	body.bend(body.bone("RightUpperLeg"), legs)
	body.bend(body.bone("Spine"), Quaternion(side, -a * 0.2))
	body.bend(body.bone("Chest"), Quaternion(side, -a * 0.15))
	body.bend(body.bone("UpperChest"), Quaternion(side, -a * 0.1))
	body.bend(body.bone("Neck"), Quaternion(side, a * 0.3))
	body.bend(body.bone("Head"), Quaternion(side, a * 0.2))


## Moves the whole body by so much, as the world measures. For arms that are looked at from their own shoulder.
func shift(by: Vector3) -> void:
	var pose := body.pose_of("Hips")
	pose.origin += skel.global_basis.inverse() * by
	body.put("Hips", pose)


## For looking out of somebody's own eyes: the head is not in the way.
func headless(on: bool) -> void:
	skel.set_bone_pose_scale(body.bone("Head"), Vector3.ONE * (0.001 if on else 1.0))


## Bends an arm so that its wrist gets to a place in the world. `elbow` is where the elbow would rather point.
func reach(side: String, to: Vector3, w := 1.0, elbow := Vector3.DOWN) -> void:
	if w <= 0.001:
		return
	var ua := body.bone(side + "UpperArm")
	var la := body.bone(side + "LowerArm")
	var ha := body.bone(side + "Hand")
	var a := body.at(ua).origin
	var b := body.at(la).origin
	var c := body.at(ha).origin
	var l1 := a.distance_to(b)
	var l2 := b.distance_to(c)
	var way := to - a
	var far := clampf(way.length(), absf(l1 - l2) + 0.01, (l1 + l2) * 0.998)
	way = way.normalized()
	var ca := clampf((l1 * l1 + far * far - l2 * l2) / (2.0 * l1 * far), -1.0, 1.0)
	var pole := (elbow - way * elbow.dot(way)).normalized()
	var e := a + way * (l1 * ca) + pole * (l1 * sqrt(1.0 - ca * ca))
	body.bend(ua, Quaternion.IDENTITY.slerp(Quaternion((b - a).normalized(), (e - a).normalized()), w))
	var b2 := body.at(la).origin
	var c2 := body.at(ha).origin
	body.bend(la, Quaternion.IDENTITY.slerp(Quaternion((c2 - b2).normalized(), (a + way * far - b2).normalized()), w))


## Turns a hand to a rotation in the world.
func turn_hand(side: String, to: Basis, w := 1.0) -> void:
	var b := body.bone(side + "Hand")
	var now := body.at(b).basis.orthonormalized()
	body.bend(b, Quaternion.IDENTITY.slerp((to.orthonormalized() * now.inverse()).get_rotation_quaternion(), w))


## As big as houses and as far away as hills: for that a much simpler mesh on the same bones does.
func distant(on: bool) -> void:
	if on and _far.is_empty() and BodyModel.exists(DIR, id + "_far"):
		var b := BodyModel.make(DIR, id + "_far")
		for m: MeshInstance3D in b.meshes.values():
			m.get_parent().remove_child(m)
			m.owner = null
			skel.add_child(m)
			m.transform = Transform3D.IDENTITY
			m.skeleton = NodePath("..")
			_far.append(m)
		b.free()
	for m in _far:
		m.visible = on
	for m: MeshInstance3D in body.meshes.values():
		m.visible = not on or _far.is_empty()


## Everything one can see of this person, near or far.
func skins() -> Array[MeshInstance3D]:
	var out := _far.duplicate()
	out.append_array(body.meshes.values())
	return out


## 0: here. 1: not in the way any more.
func fade(k: float) -> void:
	if is_equal_approx(k, faded):
		return
	faded = k
	for m: MeshInstance3D in body.meshes.values():
		m.transparency = k


func spot(bone: String) -> Vector3:
	return body.spot(bone)
