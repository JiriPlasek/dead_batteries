class_name Foe
extends RefCounted
## One enemy. The host thinks for it; everybody shows it.

## The last four are for those who live on the floor: on its back with its legs in the air, on a thread, taking aim with the
## others, run down and being wound up. There is room for two more: a picture of the horde has four bits for this.
enum S { RISE, MOVE, WINDUP, STRIKE, THROWN, DOWN, FROZEN, LEAP, HELD, LUNGE, FLAT, HANG, AIM, SPENT }

const CRIT := 1
const IGNITE := 2
const BLEED := 4
const SLOW := 8
const STUN := 16
const FREEZE := 32
const RAM := 64
const BLAST := 128
const STUCK := 256
const EXECUTE := 512
const DOT := 1024
const PIERCE_SHIELD := 2048
const LIFT := 4096
const HALVED := 8192                ## Divorce papers, final version: this one pays double.
const HOME := 16384                 ## The Rounders Bat's tenth: whoever this hits leaves the ground.

var id := 0
var def: Content.EnemyDef:
	set(v):
		def = v
		_measure()
var model: CrowdModel
var thought := 0.0                 ## Host clock when it last moved.
var far := false
var over := Vector3.INF            ## Host: where he is climbing to, straight over whatever is in the way.
var pos := Vector3.ZERO
var vel := Vector3.ZERO
var yaw := 0.0
var tilt := Vector3.UP
var hp := 1.0
var max_hp := 1.0
var state := S.RISE
var t := 0.0
var target := -1
var size := 1.0:
	set(v):
		size = v
		_measure()
var elite := false
var alive := true
var gone := 0                      ## Body parts already lost.

# Conditions, in seconds left
var burn := 0.0
var burn_dps := 0.0
var burn_by := -1
var bleed := 0.0
var bleed_dps := 0.0
var bleed_by := -1
var slow := 0.0
var stuck := 0.0                   ## Glued: slower.
var soaked := 0.0                  ## Glued with the best there is: softer, too.
var frost := 0.0
var stun := 0.0

# Thinking
var ready_at := 0.0
var look_at := 0.0
var strikes := 0
var side := 1.0
var wander := 0.0
var howls := false                 ## The first of a pack: it still has to tell the others.
var last_try := Vector3.ZERO
var stuck_t := 0.0
var alt := 0.0                     ## Height above ground for things that fly.
var pull := Vector3.ZERO           ## Black holes, coffins, tractor beams. Cleared every step.
var climb := 0.0
var goal := Vector3.ZERO
var how := 0                       ## What it is winding up for: Horde.How.
var blink_at := 0.0                ## Not before then does it step out of somebody's way again.
var shrugged := -9.0               ## When it last took less from something of mine than I threw at it.

# All or nothing over the last few metres, and what comes of it. Whose car it hangs on is the same on every machine.
var lunge_at := 0.0                ## Not before then does it try again.
var lunge_end := 0.0
var mad := false                   ## Part of a rush: faster, and does not think twice.
var rides := -1                    ## Whose car it is holding on to.
var seat := 0                      ## ...and where on it.
var hang := Transform3D.IDENTITY   ## How that looks.
var gnaw := 0.0                    ## Seconds until it bites again.

# Lights it works with. The same on every machine.
var grip := -1                     ## Whose car its beam has got hold of.
var grip_till := 0.0
var ray_slot := -1                 ## Whom its heat ray is after.
var ray_t0 := 0.0                  ## When the ray comes on. Until then it is only a thin line.
var ray_at := Vector3.ZERO         ## Where it touches the ground.
var ray_end := Vector3.ZERO        ## Where it really ends: there may be something in between.
var ray_tick := 0.0

# A jump that hurts whoever it touches
var air_till := -9.0               ## Counts as in the air until then.
var bit := false                   ## It has had its bite on this one.

# Under the ground, and out of it
var under := false                 ## Nobody can do anything to it at present, or see it.
var spine: PackedVector3Array = [] ## Somebody who is long and bends: points along its middle, as far as they can be seen.

# Those who live on the floor
var kind: FloorKind                ## Thinks for it, if it is one of them.
var beat := -1                     ## Which of its bursts, darts or rounds it is in.
var veer := 0.0                    ## How far off the straight way it runs in this one.
var scared := 0.0                  ## Until then it runs from the light.
var back := false                  ## It has got up again once. That was it.
var due := 0.0                     ## When what it is at comes to its point: lands, lets go, runs down.
var swing_at := -9.0               ## When it last began to swing something. The same on every machine.

# Showing
var show := Vector3.ZERO
var show_yaw := 0.0
var struck := true
var anim: StringName = &"walk"
var act: StringName = &"attack"        ## What its present attack looks like: a blow, a shot, a throw.
var anim_t := 0.0
var from_row := 0.0
var mix := 0.0
var flash := 0.0
var row := 0.0
var rate := 1.0
var clip := Vector3.ZERO           ## Where the frames of its present movement are: see CrowdModel.anims...
var clip_of := &""                 ## ...and which movement that is.
var last_hit := -9.0
var hit_by := -1
var bowled: Dictionary[int, bool] = {}     ## Whom it already knocked over on this flight.
var seen := 0.0
var snaps: Array[PackedFloat32Array] = []     ## t, x, y, z, yaw
var doomed := 0.0                  ## Dead on my screen, not confirmed yet.
var node: Node3D                   ## Vehicles, drones and other things that are one model each.

# One piece of somebody much bigger: a capsule, `size` thick, that follows the model.
var boss: Boss
var part := -1
var cap_a := Vector3.ZERO
var cap_b := Vector3.ZERO
var broad := false                 ## Too big to have a middle: it is hit where it is hit, and nobody aims at it by himself.
var touched := Vector3.ZERO        ## ...which was here, the last time.


# Its measures. Guns and explosions ask for these thousands of times a second, so they are only worked out once.
var wide := 0.0                    ## From the middle to the side.
var tall := 0.0
var chest := 0.0                   ## Where one aims.
var mid := 0.0                     ## The middle of what can be shot...
var half := 0.0                    ## ...and how far that goes up and down from there. A walker's legs are too thin to count.
var digs := false                  ## Comes from under the ground and is too long to stand in one place: see Horde.worms.
var strides := false               ## Has legs one can drive between.


func _measure() -> void:
	if def == null:
		return
	digs = def.brain in ["burrow", "rat"]
	strides = def.brain == "stride"
	wide = def.radius * size
	tall = def.height * size
	chest = tall * (0.76 if strides else 0.55)
	mid = tall * (0.76 if strides else 0.5)
	half = tall * (0.25 if strides else 0.5)


func flying() -> bool:
	return def.flies


func centre() -> Vector3:
	if broad:
		return touched
	if spine.size() > 1:
		return spine[spine.size() / 2]
	return Vector3(show.x, show.y + chest, show.z)


## The part of it that is closest to a point. For most that is their middle.
func core(p: Vector3) -> Vector3:
	if spine.size() < 2:
		return centre()
	var best := spine[0]
	for i in spine.size() - 1:
		var q := Geometry3D.get_closest_point_to_segment(p, spine[i], spine[i + 1])
		if q.distance_squared_to(p) < best.distance_squared_to(p):
			best = q
	return best


## How much of something made like this gets through to it.
func lets_in(flags: int) -> float:
	var e := boss.resists if boss else def.resists
	return 1.0 - Element.LESS if e != Element.NONE and e == Element.of(flags) else 1.0


func radius() -> float:
	return wide


func top() -> float:
	return tall


## From a point to the surface of this piece.
func skin(p: Vector3) -> float:
	return p.distance_to(Geometry3D.get_closest_point_to_segment(p, cap_a, cap_b)) - size
