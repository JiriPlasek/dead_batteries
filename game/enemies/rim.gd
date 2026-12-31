class_name Rim
## How a saucer leans, topples and rolls on its edge, the way a coin does that somebody has dropped. Nothing but geometry.

const FLAT := Vector2(22.07, 1.77)     ## The edge it lies on: from its middle out, and down...
const STEEP := Vector2(22.98, 0.46)    ## ...and the one it runs on when it stands up straight.
const REST := 0.4625                   ## Twenty-six and a half degrees: it lies on its edge and its belly then, and gets no flatter...
const SUNK := 0.5                      ## ...except for what it has dug itself in by then.


## Which way is that? The same as for everything that has a yaw.
static func toward(phi: float) -> Vector3:
	return Vector3(-sin(phi), 0.0, -cos(phi))


## How high its middle is while its edge is on the ground.
static func high(lean: float) -> float:
	return maxf(FLAT.x * sin(lean) + FLAT.y * cos(lean), STEEP.x * sin(lean) + STEEP.y * cos(lean))


## How far from under its middle it touches the ground.
static func reach(lean: float) -> float:
	if FLAT.x * sin(lean) + FLAT.y * cos(lean) >= STEEP.x * sin(lean) + STEEP.y * cos(lean):
		return FLAT.x * cos(lean) - FLAT.y * sin(lean)
	return STEEP.x * cos(lean) - STEEP.y * sin(lean)


## Where the whole thing is with its middle over `mid` on the ground, leaning towards phi. `own`: how far it has turned about
## its own middle.
static func about(mid: Vector3, phi: float, lean: float, own: float, sunk := 0.0) -> Transform3D:
	var side := Vector3.UP.cross(toward(phi)).normalized()
	return Transform3D(Basis(side, lean) * Basis(Vector3.UP, own), mid + Vector3.UP * (high(lean) - sunk))


## Settling takes `secs`. After u of them: how far it leans, and how far the spot it touches still has to run round.
static func settle(u: float, secs: float, from: float) -> Vector2:
	var k := clampf(u / secs, 0.0, 1.0)
	return Vector2(REST + (from - REST) * pow(1.0 - k, 1.6), run(secs, secs) - run(k * secs, secs))


## Slowly at first, then quicker and quicker, and then it stops at once. Everybody has heard that sound.
static func run(u: float, secs: float) -> float:
	return u + 6.0 * secs / 3.5 * pow(u / secs, 3.5)


static func dug_in(u: float, secs: float) -> float:
	return SUNK * smoothstep(0.0, 1.0, u / secs)
