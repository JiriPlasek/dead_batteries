class_name MowerArm
extends Node3D
## One of the six arms the Landlord mows with: a kingpin that goes up into his belly, a girder that gets longer, and bolted to the
## end of it a mower blade. In the air the six of them lie in two racks under him, three on either side, clear of his doors,
## his boilers and the shutters of his eye. What it does to anybody is decided in mower.gd; this is only what there is to see.

const MODEL := Mower.MODEL
const HINGE := 6.0                     ## From his middle to the kingpin...
const ELBOW := 9.0                     ## ...from there to the bolt when it is all the way out...
const BLADE := 10.0                    ## ...and from there to the tip.
const DRAWN_IN := 4.1                  ## So much shorter it gets.
const RACKED := -6.75                  ## How high the blades lie in the racks, from his middle.
const LOWERED := 0.34                  ## The first third of the way out they come down, and only then they swing.
## In the racks: where the bolt is, seen from above with his front at -z, and whether the blade points forwards or back from there.
const RACK: Array[Vector3] = [Vector3(-11.2, -5.0, 1.0), Vector3(-12.8, 5.0, -1.0), Vector3(-9.6, 5.0, -1.0), Vector3(11.2, 5.0, -1.0), Vector3(12.8, -5.0, 1.0), Vector3(9.6, -5.0, 1.0)]
const SIGN_ON := 2                     ## Somebody's notice still hangs on this one.

static var _stuff: ShaderMaterial
static var _lit: ShaderMaterial

var out := 0.0                         ## 0: in the rack, 1: mowing.
var blade: Node3D
var _arm: Node3D                       ## Everything that swings round the kingpin...
var _slide: Node3D                     ## ...and what comes out of it.
var _yaw := 0.0                        ## The way it points when it mows...
var _rack_yaw := 0.0                   ## ...how far from there when it is folded...
var _rack_blade := 0.0                 ## ...and the blade from the arm.
var _rack_in := 0.0


## The i-th of them, to be hung on something that turns about the middle of him.
static func make(i: int) -> MowerArm:
	var a := MowerArm.new()
	a.name = "arm_%d" % i
	# Between two shutters of his eye each, so that it can open while they are out.
	a._yaw = TAU * (i + 0.5) / Mower.BLADES
	a.position = Vector3(-sin(a._yaw), 0.0, -cos(a._yaw)) * HINGE
	var r := RACK[i]
	var to := Vector2(r.x - a.position.x, r.y - a.position.z)
	var folded := atan2(-to.x, -to.y)
	a._rack_in = clampf(ELBOW - to.length(), 0.0, DRAWN_IN)
	a._rack_yaw = angle_difference(a._yaw, folded)
	a._rack_blade = angle_difference(folded, PI if r.z > 0.0 else 0.0)
	a._arm = Node3D.new()
	a.add_child(a._arm)
	var root := PartPack.open(MODEL)
	_dress(root)
	for n: String in ["post", "arm", "slide", "blade", "sign"]:
		var p := root.find_child(n, true, false) as Node3D
		p.get_parent().remove_child(p)
		p.owner = null
		match n:
			"post":
				a.add_child(p)
			"arm":
				a._arm.add_child(p)
			"slide":
				a._slide = p
				a._arm.add_child(p)
			"blade":
				a.blade = p
				a._slide.add_child(p)
				p.position = Vector3(0.0, 0.0, -ELBOW)
			"sign":
				if i == SIGN_ON:
					a.blade.add_child(p)
					p.position = Vector3.ZERO
				else:
					p.free()
	root.free()
	a.unfold(0.0)
	return a


## A blade on its own: from the bolt to the tip along -z.
static func loose() -> Node3D:
	var root := PartPack.open(MODEL)
	_dress(root)
	var b := root.find_child("blade", true, false) as Node3D
	b.get_parent().remove_child(b)
	b.owner = null
	b.position = Vector3.ZERO
	root.free()
	return b


static func exists() -> bool:
	return PartPack.exists(MODEL)


static func _dress(root: Node3D) -> void:
	if _stuff == null:
		_stuff = PartPack.material().duplicate() as ShaderMaterial
		_stuff.set_shader_parameter("detail", 0.3)
		_stuff.set_shader_parameter("grime_amount", 0.85)
	for mi in PartPack.pieces(root):
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, _lamps() if PartPack.stuff(mi.mesh, i) == "light_rear" else _stuff)
		mi.set_instance_shader_parameter(&"dirt", 0.0)


## Red, and a lot brighter than on a car: they are there to be seen from the other end of the land.
static func _lamps() -> Material:
	if _lit == null:
		_lit = CarVisual.part_material("light_rear").duplicate() as ShaderMaterial
		_lit.set_shader_parameter("glow", 5.0)
	return _lit


## k: 0 in the rack, 1 all the way out. It swings round first, then it gets longer, and the blade snaps out at the end of it.
func unfold(k: float) -> void:
	out = k
	var swing := smoothstep(LOWERED, 0.82, k)
	var longer := smoothstep(LOWERED + 0.10, 0.90, k)
	var snap := smoothstep(LOWERED + 0.06, 1.0, k)
	# A bit too far and back: it is heavy, and nobody has oiled it.
	snap += sin(clampf((k - 0.80) / 0.20, 0.0, 1.0) * PI) * 0.05
	_arm.rotation.y = _yaw + _rack_yaw * (1.0 - swing)
	_slide.position.z = _rack_in * (1.0 - longer)
	blade.rotation.y = _rack_blade * (1.0 - snap)


## How far down from the rack to where they mow, 0 to 1.
static func lowered(k: float) -> float:
	return smoothstep(0.0, LOWERED + 0.12, k)


## The lamp at the end of it.
func lamp() -> Vector3:
	return blade.global_transform * Vector3(-0.42, 0.1, -9.62)
