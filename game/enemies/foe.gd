class_name Foe
extends RefCounted
## One enemy. The host thinks for it; everybody shows it.

enum S { RISE, MOVE, WINDUP, STRIKE, THROWN, DOWN, FROZEN, LEAP, HELD }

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

var id := 0
var def: Content.EnemyDef
var model: CrowdModel
var thought := 0.0                 ## Host clock when it last moved.
var far := false
var pos := Vector3.ZERO
var vel := Vector3.ZERO
var yaw := 0.0
var tilt := Vector3.UP
var hp := 1.0
var max_hp := 1.0
var state := S.RISE
var t := 0.0
var target := -1
var size := 1.0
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
var stuck := 0.0                   ## Glued: slower and softer.
var frost := 0.0
var stun := 0.0

# Thinking
var ready_at := 0.0
var look_at := 0.0
var strikes := 0
var side := 1.0
var wander := 0.0
var last_try := Vector3.ZERO
var stuck_t := 0.0
var alt := 0.0                     ## Height above ground for things that fly.
var pull := Vector3.ZERO           ## Black holes, coffins, tractor beams. Cleared every step.
var climb := 0.0
var goal := Vector3.ZERO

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


func flying() -> bool:
	return def.flies


func centre() -> Vector3:
	return show + Vector3(0, def.height * size * 0.55, 0)


func radius() -> float:
	return def.radius * size


func top() -> float:
	return def.height * size


## From a point to the surface of this piece.
func skin(p: Vector3) -> float:
	return p.distance_to(Geometry3D.get_closest_point_to_segment(p, cap_a, cap_b)) - size
