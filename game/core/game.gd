class_name Game
## Shortcuts to the parts of the game that exist once. Set by main.gd at start-up.

static var main: Main
static var arena: Arena
static var cars: Cars
static var horde: Horde
static var shots: Shots
static var rounds: Rounds
static var trails: Trails
static var loot: Loot
static var stunts: Stunts
static var vfx: Vfx
static var cam: ChaseCam
static var driver: PlayerDriver
static var run: Run
static var hud: Hud
static var room: Room
static var crew: Crew
static var placing: Placing
static var fight: Fight
static var change: SceneChange
static var boss: Boss                    ## The big one of this act, asleep until its time comes. Null when there is none.


static func my_car() -> Car:
	return cars.get_car(Net.my_slot) if cars else null


static func ground(p: Vector3) -> float:
	return arena.map.data.height(p.x, p.z) if arena and arena.map else 0.0


static func normal(p: Vector3) -> Vector3:
	return arena.map.data.normal(p.x, p.z) if arena and arena.map else Vector3.UP
