class_name CarTuning
## Every number that decides how driving feels. Distances in metres, time in seconds.
## The starting point is Rocket League's published car physics, scaled so that jumps, turns and nitro take the same time.

const GRAVITY := 22.0
const SIZE := CarModels.SIZE

# Ground
const SPEED := 32.0                 ## Top speed on the throttle alone.
const BOOST_SPEED := 55.0           ## Top speed on nitro.
const HARD_SPEED := 78.0            ## Nothing may push the car faster than this.
const ACCEL := 40.0
const BRAKE := 68.0
const COAST := 11.0
const BOOST_ACCEL := 25.0
const GRIP := 15.0                  ## How fast sideways speed dies, per second.
const GRIP_SLIDE := 1.9
const GRIP_RETURN := 0.22           ## Seconds for full grip to come back after a slide.
const STEER_RATE := 17.0
const SLIDE_TURN := 1.62
const SLIDE_TURN_SLOW := 2.5        ## Below 9 m/s: with the drift key held it turns round almost on the spot.
const STICK := 11.0                 ## Pull towards the surface, so walls and loops hold.
const STICK_WALL := 30.0            ## Extra when the surface is steep and the car is moving.
## Speed to turn curvature (1 / radius).
const TURN: Array[Vector2] = [Vector2(0, 0.22), Vector2(8, 0.158), Vector2(15, 0.104), Vector2(24, 0.067), Vector2(32, 0.048),
	Vector2(45, 0.031), Vector2(55, 0.0240), Vector2(80, 0.016)]

# Suspension
const SPRING := 235.0 / SIZE        ## Per unit of mass, all wheels together.
const DAMP_IN := 16.0
const DAMP_OUT := 21.0
const RAY_UP := 0.45 * SIZE         ## Ray start above the wheel centre.
const SAG := 0.140 * SIZE           ## (GRAVITY + STICK) / SPRING: how far it sits down at rest.
const TRAVEL := 0.30 * SIZE
const DROOP := 0.16 * SIZE

# Air
const JUMP := 9.2
const JUMP_HOLD := 32.0
const JUMP_HOLD_TIME := 0.20
const SECOND_JUMP := 9.8
const COYOTE := 0.10
const DODGE_SPEED := 14.5
const DODGE_TIME := 0.62
const PITCH := 13.5
const YAW := 9.5
const ROLL := 46.0
const PITCH_DAMP := 3.2
const YAW_DAMP := 2.4
const ROLL_DAMP := 4.8
const ROLL_STOP := 9.0              ## The same once nobody asks for it any more: it stops where one lets go of it.
const MAX_SPIN := 5.6
const MAX_ROLL := 7.6
const AIR_BOOST := 34.0             ## About one and a half times gravity: enough to fly, never enough to hover.
const AIR_THROTTLE := 3.0
const LEVEL_FORCE := 26.0
const LEVEL_DAMP := 7.0
const SLAM_SPEED := 58.0

# On its roof: seconds to get from there onto its wheels, and how fast it hops off the ground for that
const OVER_STEER := Vector2(0.50, 5.4)    ## Somebody steers.
const OVER_DRIFT := Vector2(0.33, 4.0)    ## Somebody steers and holds the drift key.
const OVER_JUMP := Vector2(0.42, 7.0)     ## Somebody jumps.
const OVER_ALONE := Vector2(0.55, 5.8)    ## Nobody does anything...
const OVER_WAIT := 0.5                    ## ...for so long.

# Walls
const CRASH_SPEED := 100.0 / 3.6    ## From here on running into something solid costs health.
const CRASH_INTO := 16.0            ## ...if it was going at least so fast straight at it.
const CRASH_HURT := Vector2(0.015, 0.05)  ## Share of the health at that speed, and at full nitro.
const CRASH_REST := 1.0

# Battery
const BOOST_COST := 30.0            ## Per second.
const SLAM_COST := 14.0
const SLIDE_GAIN := 15.0            ## Per second while the car is properly sideways.
const TRICKLE := 2.0                ## So that nobody is ever stranded. What charges it is fighting...
const TRICKLE_QUIET := 6.0          ## ...and there is nobody to fight between the waves.
const TRICKLE_DELAY := 1.2
const KILL_GAIN := 3.0
const KILL_GAIN_BIG := 14.0         ## For one with a name.

# Dents
const MOST_DENTED := 0.5            ## Whatever happens, half a car is still a car.
const ONE_BLOW := 0.7               ## No single blow takes more than this share of what a car can take. Two do. Not for the Landlord's inspection: one can hide from that.


static func curvature(speed: float) -> float:
	for i in range(1, TURN.size()):
		if speed <= TURN[i].x:
			return remap(speed, TURN[i - 1].x, TURN[i].x, TURN[i - 1].y, TURN[i].y)
	return TURN[TURN.size() - 1].y
