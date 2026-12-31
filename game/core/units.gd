class_name Units
## How far and how fast, in what the player is used to. The game itself only knows metres and seconds.


static func imperial() -> bool:
	return Settings.num("game/units") == 1


## "18 m" or "59 ft".
static func far(m: float) -> String:
	return "%d ft" % roundi(m * 3.281) if imperial() else "%d m" % roundi(m)


static func pace(metres_a_second: float) -> int:
	return roundi(metres_a_second * (2.237 if imperial() else 3.6))


static func pace_name() -> String:
	return "MPH" if imperial() else "KM/H"
