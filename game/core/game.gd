class_name Game
## Shortcuts to the parts of the game that exist once. Set by main.gd at start-up.

static var main: Main
static var arena: Arena
static var cars: Cars
static var horde: Horde
static var shots: Shots
static var loot: Loot
static var vfx: Vfx
static var cam: ChaseCam
static var driver: PlayerDriver
static var run: Run
static var hud: Hud


static func my_car() -> Car:
	return cars.get_car(Net.my_slot) if cars else null


static func ground(p: Vector3) -> float:
	return arena.map.data.height(p.x, p.z) if arena and arena.map else 0.0
