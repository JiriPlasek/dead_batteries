class_name Deck
extends AnimatableBody3D
## Something big that moves by itself and that one can drive on. A car on it stands still when it stands still on the deck,
## wherever that is going: see Car.deck.

const FASTEST := 60.0                  ## Quicker than this it was not driven there but put there.

var now := Transform3D.IDENTITY        ## Where it is after this tick...
var was := Transform3D.IDENTITY        ## ...and where it was one before.
var _dt := 1.0 / 120.0


func _init() -> void:
	sync_to_physics = false
	collision_layer = Boss.DECK
	collision_mask = 0
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


## The shape a car drives on: every triangle of a model.
static func of(mesh: Mesh) -> Deck:
	var d := Deck.new()
	var s := CollisionShape3D.new()
	s.shape = mesh.create_trimesh_shape()
	d.add_child(s)
	return d


## Every physics tick, whether it has moved or not.
func to(xf: Transform3D, dt: float) -> void:
	was = now
	now = xf
	_dt = dt
	global_transform = xf


## It was put somewhere else, because the clock had to be set right: whoever stands on it goes there too.
func take_along() -> void:
	var by := now * was.affine_inverse()
	for c: Car in Game.cars.all.values():
		if c.mine and c.deck == self:
			c.global_transform = by * c.global_transform
			c.reset_physics_interpolation()
	was = now


## How fast the deck is going at this place.
func pace(at: Vector3) -> Vector3:
	var v := (at - was * (now.affine_inverse() * at)) / _dt
	return v if v.length_squared() < FASTEST * FASTEST else Vector3.ZERO


## How fast it turns, and about what. Straight out of the quaternion: for angles as small as the one between two ticks
## its get_axis() is no longer of length one.
func turning() -> Vector3:
	var q := Quaternion((now.basis * was.basis.inverse()).orthonormalized())
	var half := Vector3(q.x, q.y, q.z) * (1.0 if q.w >= 0.0 else -1.0)
	return half * (2.0 / _dt) if half.length_squared() < 0.01 else Vector3.ZERO
