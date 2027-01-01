class_name Content
## Everything the game can hand you, shoot at you or charge you for. Data only: behaviour lives with the systems that
## read it (weapons/, enemies/, run/item_effects.gd).

enum Rarity { COMMON, UNCOMMON, RARE, EPIC, LEGENDARY, BOSS }

const RARITY_NAMES: Array[String] = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Trophy"]
const RARITY_COLOURS: Array[Color] = [Color("b9b4a6"), Color("6fc24a"), Color("3f9bff"), Color("b05cff"), Color("ff9a1f"), Color("ff3d2e")]


# --- Cars -----------------------------------------------------------------------------------------------------------

class CarDef:
	var id := ""
	var name := ""
	var kind := ""
	var blurb := ""
	var passive := ""
	var hp := 120.0
	var mass := 1.0
	var speed := 1.0
	var accel := 1.0
	var turn := 1.0
	var air := 1.0
	var battery := 100.0
	var gun := "nail_gun"
	var special := ""
	var size := Vector3(1.9, 1.3, 4.2)

	## The same car, this much bigger in every direction. It gets heavier with that, though not as heavy as it ought to.
	func scaled(k: float) -> CarDef:
		var c := CarDef.new()
		for p: Dictionary in get_property_list():
			if int(p["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
				c.set(str(p["name"]), get(str(p["name"])))
		c.size = size * k
		c.mass = mass * pow(k, 1.5)
		return c

static var cars: Dictionary[String, CarDef] = {}


static func _car(id: String, name: String, kind: String, blurb: String, passive: String, special: String, gun: String, v: Dictionary) -> void:
	var c := CarDef.new()
	c.id = id
	c.name = name
	c.kind = kind
	c.blurb = blurb
	c.passive = passive
	c.special = special
	c.gun = gun
	for k: String in v:
		c.set(k, v[k])
	c.size *= CarModels.SIZE
	cars[id] = c


static func _build_cars() -> void:
	_car("repo", "The Repo", "Muscle car", "It belongs to somebody else. It always has.",
		"Elites and bosses pay you 20% more.", "special_rockets", "nail_gun",
		{"hp": 130.0, "mass": 1.0, "size": Vector3(1.9, 1.25, 4.3)})
	_car("widowmaker", "Widowmaker", "Desert buggy", "Built by a man called Trevor. Trevor is no longer with us.",
		"+20% damage while airborne. Best air control.", "special_blades", "staple_gun",
		{"hp": 95.0, "mass": 0.75, "speed": 1.06, "accel": 1.12, "turn": 1.1, "air": 1.3, "size": Vector3(2.0, 1.3, 3.9)})
	_car("fat_tony", "Fat Tony", "Monster pickup", "He is not fat. He is structurally confident.",
		"Double ram damage. Hard to shove.", "special_stomper", "boomstick",
		{"hp": 190.0, "mass": 1.9, "speed": 0.92, "accel": 0.9, "turn": 0.94, "air": 0.8, "size": Vector3(2.5, 2.1, 4.4)})
	_car("mr_drippy", "Mr Drippy", "Ice cream van", "Failed eleven hygiene inspections. Passed one, by post.",
		"In a fight, friends within {18m} heal 1% every 3 seconds. The van itself heals a third of that.", "special_freezer", "glue_gun",
		{"hp": 150.0, "mass": 1.35, "speed": 0.95, "accel": 0.95, "turn": 0.98, "size": Vector3(2.0, 2.1, 4.4)})
	_car("last_ride", "Last Ride", "Hearse", "One careful owner at a time.",
		"Every 40th kill makes your next special free.", "special_coffin", "nail_gun",
		{"hp": 140.0, "mass": 1.3, "speed": 0.98, "turn": 0.95, "size": Vector3(1.9, 1.5, 4.7)})
	_car("low_life", "Low Life", "Lowrider", "Three grand of hydraulics in a four hundred pound car.",
		"A third jump. Flips and whole turns in the air charge the battery.", "special_subwoofer", "staple_gun",
		{"hp": 115.0, "mass": 1.05, "air": 1.15, "battery": 115.0, "size": Vector3(1.9, 1.15, 4.4)})


static func car_ids() -> Array[String]:
	return Array(cars.keys(), TYPE_STRING, "", null)


# --- People ---------------------------------------------------------------------------------------------------------

const HUMANS: Dictionary[String, Array] = {
	"ron": ["Big Ron", "Lorry driver. Divorced three times, twice from the same woman.", "m"],
	"denise": ["Denise", "Night nurse. Has seen what is inside people and was not impressed.", "f"],
	"father_mike": ["Father Mike", "Priest. Says this is outreach.", "m"],
	"kev": ["Kev", "Was a millionaire for nine minutes in 2021.", "m"],
	"svetlana": ["Svetlana", "Boxed for her country. Now does its VAT returns.", "f"],
	"terry": ["Uncle Terry", "Nobody's uncle.", "m"],
	"marcus": ["Marcus", "1998 world RC champion. Will tell you.", "m"],
	"pat": ["Pat", "Seventy-four. Banned from the bowls club for reasons.", "f"],
}


static func human_ids() -> Array[String]:
	return Array(HUMANS.keys(), TYPE_STRING, "", null)


static func human_name(id: String) -> String:
	return HUMANS[id][0] if HUMANS.has(id) else ("Dale" if id == "dale" else "Somebody")


# --- Guns and specials ----------------------------------------------------------------------------------------------

class Gun:
	var id := ""
	var name := ""
	var blurb := ""
	var rarity := Rarity.COMMON
	## bullet, pellets, rocket, flame, glob, saw, beam, chain, rail, mortar, finger, lens, papers, hole, wasps
	var kind := "bullet"
	var dmg := 10.0
	var rate := 6.0
	var count := 1
	var spread := 1.0
	var range_m := 90.0
	var speed := 160.0
	var pierce := 0
	var aoe := 0.0
	var knock := 2.0
	var charge := 0.0
	var colour := Color(1.0, 0.75, 0.35)
	var sfx := "shot_nail"
	var element := Element.NONE        ## What its damage is made of. What it sets off besides is not.
	var price := 0
	var special := false
	var what := ""                     ## Specials: what happens, for somebody who has never seen it.
	var cooldown := 12.0
	var mk3 := ""
	var mk5 := ""

	## How many people a chain reaches.
	func links(mk: int) -> int:
		return count + (2 if mk >= 3 else 0)

	## How many leave with one shot. A chain is one thing that goes from one to the next.
	func at_once(mk: int) -> int:
		if kind == "chain":
			return 1
		return count + (int(MORE.get(kind, 0)) if mk >= 3 else 0)

## What Mk III adds to every shot.
const MORE: Dictionary[String, int] = {"pellets": 3, "rocket": 1, "mortar": 1, "papers": 2, "wasps": 1}

static var guns: Dictionary[String, Gun] = {}


static func _gun(id: String, name: String, rarity: Rarity, kind: String, blurb: String, mk3: String, mk5: String, v: Dictionary) -> void:
	var g := Gun.new()
	g.id = id
	g.name = name
	g.rarity = rarity
	g.kind = kind
	g.blurb = blurb
	g.mk3 = mk3
	g.mk5 = mk5
	for k: String in v:
		g.set(k, v[k])
	g.price = [70, 125, 215, 350, 640, 0][rarity]
	guns[id] = g


static func _build_guns() -> void:
	_gun("nail_gun", "Nail Gun", Rarity.COMMON, "bullet", "For hanging pictures. Of people. By the hands.",
		"Nails go through one more body.", "Every fourth nail sets fire to whoever it hits.",
		{"dmg": 11.0, "rate": 7.5, "spread": 0.7, "range_m": 110.0, "sfx": "shot_nail", "colour": Color(1.0, 0.85, 0.55)})
	_gun("staple_gun", "Staple Gun", Rarity.COMMON, "bullet", "Office supplies, twelve a second.",
		"+25% fire rate.", "Staples slow what they hit.",
		{"dmg": 6.0, "rate": 13.0, "spread": 2.2, "range_m": 75.0, "sfx": "shot_staple", "colour": Color(0.85, 0.92, 1.0)})
	_gun("boomstick", "Boomstick", Rarity.COMMON, "pellets", "Sawn off, handed down, never spoken of.",
		"Three more pellets.", "Both barrels: every third shot fires twice.",
		{"dmg": 9.0, "rate": 1.5, "count": 9, "spread": 5.5, "range_m": 48.0, "knock": 9.0, "sfx": "shot_shotgun", "colour": Color(1.0, 0.7, 0.3)})
	_gun("bottle_rockets", "Bottle Rockets", Rarity.UNCOMMON, "rocket", "Light the blue touch paper and lose a finger.",
		"Fires two at once.", "Each throws four small ones at whoever stands around.",
		{"dmg": 34.0, "rate": 1.9, "speed": 58.0, "aoe": 5.0, "range_m": 130.0, "knock": 8.0, "sfx": "shot_rocket", "colour": Color(1.0, 0.5, 0.2)})
	_gun("hairspray_torch", "Hairspray Torch", Rarity.UNCOMMON, "flame", "Extra firm hold.",
		"Longer flame.", "Burning things spread it to their friends.",
		{"dmg": 5.0, "rate": 14.0, "range_m": 17.0, "spread": 11.0, "pierce": 99, "knock": 0.5, "sfx": "torch_loop", "colour": Color(1.0, 0.45, 0.12), "element": Element.FIRE})
	_gun("glue_gun", "Glue Gun", Rarity.UNCOMMON, "glob", "Slows them down and ruins their clothes.",
		"Bigger puddles.", "Stuck things take 30% more damage.",
		{"dmg": 14.0, "rate": 3.2, "speed": 46.0, "aoe": 3.2, "range_m": 60.0, "knock": 0.0, "sfx": "shot_glue", "colour": Color(0.95, 0.9, 0.7)})
	_gun("saw_launcher", "Saw Launcher", Rarity.RARE, "saw", "Bounces. Keep your arms inside the vehicle.",
		"Two more bounces.", "Three more bounces.",
		{"dmg": 30.0, "rate": 1.7, "speed": 62.0, "pierce": 6, "range_m": 120.0, "knock": 3.0, "sfx": "shot_saw", "colour": Color(0.8, 0.85, 0.9)})
	_gun("jumper_cables", "Jumper Cables", Rarity.RARE, "chain", "Red to dead, black to also dead.",
		"Two more jumps.", "Kills give battery back.",
		{"dmg": 17.0, "rate": 3.6, "count": 4, "range_m": 34.0, "knock": 1.0, "sfx": "zap", "colour": Color(0.55, 0.8, 1.0), "element": Element.ELECTRIC})
	_gun("soldering_beam", "Soldering Beam", Rarity.RARE, "beam", "Smells of burnt dust and regret.",
		"Heats up faster.", "Cuts through everything in line.",
		{"dmg": 6.5, "rate": 15.0, "range_m": 70.0, "knock": 0.2, "sfx": "beam_loop", "colour": Color(1.0, 0.35, 0.15), "element": Element.FIRE})
	_gun("firework_mortar", "Firework Mortar", Rarity.EPIC, "mortar", "Legal in some places. Not here, not there.",
		"Two shells.", "Each shell throws a grand finale of five at whoever stands around.",
		{"dmg": 78.0, "rate": 0.95, "speed": 40.0, "aoe": 8.5, "range_m": 110.0, "knock": 14.0, "sfx": "mortar_shot", "colour": Color(0.9, 0.4, 1.0)})
	_gun("coat_hanger_railgun", "Coat Hanger Railgun", Rarity.EPIC, "rail", "Wire hangers, sixteen capacitors, no supervision.",
		"Charges 30% faster.", "Stuns, and the line stays live for two seconds.",
		{"dmg": 145.0, "rate": 1.0, "charge": 0.55, "range_m": 220.0, "pierce": 99, "knock": 16.0, "sfx": "rail_shot", "colour": Color(0.5, 0.9, 1.0), "element": Element.ELECTRIC})
	_gun("the_finger", "The Finger", Rarity.LEGENDARY, "finger", "Somebody up there does not like them.",
		"Two fingers.", "The whole hand.",
		{"dmg": 260.0, "rate": 0.62, "aoe": 6.5, "range_m": 140.0, "knock": 18.0, "sfx": "finger_descend", "colour": Color(1.0, 0.85, 0.6)})
	_gun("magnifying_glass", "The Magnifying Glass", Rarity.LEGENDARY, "lens", "You did this to ants once. This is how it felt.",
		"Wider spot.", "The ground stays molten.",
		{"dmg": 21.0, "rate": 12.0, "aoe": 3.4, "range_m": 150.0, "knock": 0.0, "sfx": "lens_burn_loop", "colour": Color(1.0, 0.95, 0.7), "element": Element.FIRE})
	_gun("divorce_papers", "Divorce Papers", Rarity.LEGENDARY, "papers", "They find you. They always find you.",
		"Two more copies.", "Half of everything: double cash from kills.",
		{"dmg": 26.0, "rate": 5.0, "count": 2, "speed": 44.0, "aoe": 3.2, "range_m": 120.0, "knock": 3.0, "sfx": "paper_shot", "colour": Color(0.95, 0.93, 0.85)})
	_gun("plughole", "The Plughole", Rarity.LEGENDARY, "hole", "Everything goes down eventually.",
		"Pulls from further away.", "Bursts when it closes.",
		{"dmg": 30.0, "rate": 0.42, "speed": 40.0, "aoe": 11.0, "range_m": 100.0, "knock": 0.0, "sfx": "mortar_shot", "colour": Color(0.55, 0.3, 1.0)})
	_gun("wasp_nest", "Wasp Nest", Rarity.LEGENDARY, "wasps", "Not on your side. They just hate the others more.",
		"More wasps.", "Every kill makes another wasp.",
		{"dmg": 13.0, "rate": 5.5, "count": 1, "speed": 30.0, "range_m": 90.0, "knock": 0.0, "sfx": "wasps_loop", "colour": Color(1.0, 0.8, 0.1)})
	for s: Array in [
		["special_rockets", "Final Notice", "Dear occupier. There will be no further letters.",
			"Six rockets leave the box one after the other. Each finds its own way to somebody near your crosshair and explodes.", 11.0, {"dmg": 48.0, "count": 6, "speed": 52.0, "aoe": 5.5, "knock": 9.0}],
		["special_blades", "Sand Devil", "Trevor's last idea. Also his best.",
			"The car leaps forward and is a blender for two seconds. Cuts everybody close to it, and they go on bleeding. Shields do not help them.", 9.0, {"dmg": 30.0, "aoe": 5.0, "knock": 7.0}],
		["special_stomper", "Ground Rules", "One stomp. Everybody sits down.",
			"Stamps on the ground right where you are. Everybody around you is thrown into the air and comes down stunned.", 10.0, {"dmg": 110.0, "aoe": 16.0, "knock": 20.0}],
		["special_freezer", "Brain Freeze", "Everything in front of you stops having ideas.",
			"A blast of cold in the direction you aim. Whoever is in it stands there frozen, and shields do not help them.", 13.0, {"dmg": 40.0, "aoe": 24.0, "knock": 0.0, "element": Element.FROST}],
		["special_coffin", "Open Casket", "Sorry for your loss. Sorry for theirs, mostly.",
			"Throws a coffin to where you aim. It drags everybody around it together for a second. Then it blows up.", 14.0, {"dmg": 190.0, "aoe": 13.0, "speed": 38.0, "knock": 14.0}],
		["special_subwoofer", "Drop the Bass", "Music for people you want further away.",
			"One beat, and everybody around you flies. Used in the air it throws you higher, too.", 8.0, {"dmg": 60.0, "aoe": 19.0, "knock": 26.0}],
	]:
		var g := Gun.new()
		g.id = s[0]
		g.name = s[1]
		g.blurb = s[2]
		g.what = s[3]
		g.cooldown = s[4]
		g.special = true
		g.kind = "special"
		g.rarity = Rarity.RARE
		for k: String in s[5]:
			g.set(k, s[5][k])
		guns[g.id] = g


## The guns the shop and crates may offer.
static func gun_ids(rarity: Rarity) -> Array[String]:
	var out: Array[String] = []
	for g: Gun in guns.values():
		if not g.special and g.rarity == rarity:
			out.append(g.id)
	return out


# --- Items ----------------------------------------------------------------------------------------------------------

class Item:
	var id := ""
	var name := ""
	var rarity := Rarity.COMMON
	var text := ""
	var joke := ""
	## Per copy. Keys ending in "%" add up as percentages, the rest add up as they are. See Build.recompute.
	var mods: Dictionary = {}
	## The scanned object that stands for it on the bench.
	var model := ""
	## Highest number of copies that still do something. 0 = no limit.
	var cap := 0
	var price := 0

static var items: Dictionary[String, Item] = {}


## A text can name a key, "{use}", and a distance, "{22m}". What that comes to depends on who reads it.
static func words(text: String) -> String:
	var out := text
	for part: String in text.split("{").slice(1):
		var k := part.get_slice("}", 0)
		var far := k.ends_with("m") and k.trim_suffix("m").is_valid_int()
		out = out.replace("{" + k + "}", Units.far(float(k)) if far else Inputs.label(StringName(k)))
	return out


static func _item(id: String, name: String, rarity: Rarity, model: String, text: String, joke: String, mods := {}, cap := 0) -> void:
	var i := Item.new()
	i.id = id
	i.name = name
	i.rarity = rarity
	i.model = model
	i.text = text
	i.joke = joke
	i.mods = mods
	i.cap = cap
	i.price = [45, 85, 150, 260, 480, 0][rarity]
	items[id] = i


static func _build_items() -> void:
	# Common: plain, honest, stack them high.
	_item("tape", "Medical Tape", Rarity.COMMON, "medical_tape", "+25 health.", "Load-bearing.", {"hp": 25.0})
	_item("cheap_cells", "Suspicious Batteries", Rarity.COMMON, "battery_aa", "+20% battery size.", "Warm to the touch. Always.", {"battery%": 20.0})
	_item("ph40", "PH-40", Rarity.COMMON, "lubricant_spray", "+7% speed and acceleration.", "If it moves and it shouldn't, tape. If it doesn't and it should, this.", {"speed%": 7.0, "accel%": 7.0})
	_item("smokes", "Kentucky Aces", Rarity.COMMON, "cigarette_pack", "+8% fire rate.", "You gave up. It didn't take.", {"rate%": 8.0})
	_item("tetanus", "Tetanus", Rarity.COMMON, "rusted_hacksaw", "10% chance on hit to cause bleeding: 60% of the hit over 3 seconds.", "Free with every nail.", {"bleed": 0.10})
	_item("sofa_change", "Sofa Change", Rarity.COMMON, "vintage_wooden_drawer_01", "+10% cash.", "And a biscuit.", {"cash%": 10.0})
	_item("marked_cards", "Loaded Chess Set", Rarity.COMMON, "chess_set", "+5% critical hit chance.", "The bishop has a knife.", {"crit": 0.05})
	_item("bull_bar", "Crowbar on the Front", Rarity.COMMON, "crowbar_01", "+30% ram damage.", "Pedestrian safety rating: no.", {"ram%": 30.0})
	_item("wellies", "Bouncy Wellies", Rarity.COMMON, "rubber_boots", "+16% jump height.", "One left, one also left.", {"jump%": 16.0})
	_item("fridge_magnet", "Metal Detector", Rarity.COMMON, "metal_detector", "+45% pickup range.", "Mostly finds ring pulls.", {"magnet%": 45.0})
	_item("cement", "Cement", Rarity.COMMON, "cement_bag", "Take 6% less damage.", "Not aerodynamic. Not anything.", {"armour": 0.06})
	_item("thermos", "Lay-by Thermos", Rarity.COMMON, "modified_thermos", "Specials recharge 10% faster.", "It is not coffee.", {"special%": 10.0})
	_item("first_aid", "First Aid Box", Rarity.COMMON, "medical_box", "Heal 12% at the start of a wave.", "Contains one plaster and a leaflet.", {"wave_heal": 0.12})
	_item("tape_measure", "Tape Measure", Rarity.COMMON, "measuring_tape_01", "+12% blast size.", "Measured twice. Cut everyone.", {"aoe%": 12.0})
	_item("adrenaline", "Tyre Pump", Rarity.COMMON, "tire_pump", "+7% damage.", "Everything is under more pressure now.", {"dmg%": 7.0})
	_item("tea", "Pot of Tea", Rarity.COMMON, "tea_set_01", "In a fight, heal 8% a minute.", "It fixes nothing. You just stop minding.", {"brew": 0.08}, 3)
	# Uncommon: they start to do things.
	_item("frayed_wiring", "Frayed Wiring", Rarity.UNCOMMON, "circuit_board", "+4% critical hit chance. Critical hits arc to 2 more enemies for half the damage, as electricity.", "Passed inspection. By Dale.", {"arc": 2.0, "crit": 0.04})
	_item("lighter", "Somebody's Lighter", Rarity.UNCOMMON, "vintage_lighter", "12% chance on hit to set enemies on fire.", "Engraved: 'To Brian'. You are not Brian.", {"ignite": 0.12})
	_item("boombox", "Boombox", Rarity.UNCOMMON, "boombox", "Landing from a height sends out a shock wave.", "One tape. It is stuck in there.", {"landing": 1.0})
	_item("propane", "Propane", Rarity.UNCOMMON, "propane_tank", "Enemies you kill have a 14% chance to explode.", "And propane accessories.", {"kill_boom": 0.14})
	_item("plunger", "Plunger", Rarity.UNCOMMON, "plunger", "Ram kills heal 3.", "Do not ask where it has been.", {"ram_heal": 3.0})
	_item("prybar", "Bolt Cutters", Rarity.UNCOMMON, "bolt_cutters_01", "Crates cost 15% less and get dearer more slowly. +15% luck.", "They were like this when I found them.", {"crate%": -15.0, "luck": 0.15}, 5)
	_item("bat", "Rounders Bat", Rarity.UNCOMMON, "baseball_bat", "Every 10th shot hits for triple and, unless it is a flame or a beam, sends them flying.", "It's not baseball, it's rounders.", {"tenth": 2.0})
	_item("life_jacket", "Life Jacket", Rarity.UNCOMMON, "life_jacket", "Below 35% health, take 30% less damage.", "There is no water here.", {"last_stand": 0.30}, 2)
	_item("burnt_rubber", "Burnt Rubber", Rarity.UNCOMMON, "old_tyre", "Powerslides leave a trail of fire.", "Tread depth: philosophical.", {"trail": 1.0})
	_item("duck", "Rubber Duck", Rarity.UNCOMMON, "rubber_duck_toy", "8% chance to ignore a hit completely.", "Quack.", {"dodge": 0.08}, 5)
	_item("steel_toes", "Sledgehammer", Rarity.UNCOMMON, "sledgehammer_01", "Flips hit 80% harder and give 8 battery per hit.", "The precision instrument.", {"flip%": 80.0, "flip_batt": 8.0})
	_item("sprinkler", "Garden Sprinkler", Rarity.UNCOMMON, "garden_sprinkler_01", "Every third kill heals you and friends within {20m} by 1.", "Every drop counts. Not all of it is water.", {"share_heal": 1.0}, 3)
	_item("manhole", "Manhole Cover", Rarity.UNCOMMON, "water_manhole_cover", "Press {use} in the air to come down like one. Every further one hits 50% harder.", "Somebody is going to miss this. Briefly.", {"slam": 1.0})
	_item("eat_me", "Eat Me", Rarity.UNCOMMON, "carrot_cake", "+18% size, +30% health, +25% ram damage, -8% speed.", "It says so on the label. It does not say when to stop.", {"size": 0.18, "hp%": 30.0, "ram%": 25.0, "speed%": -8.0}, 3)
	_item("drink_me", "Drink Me", Rarity.UNCOMMON, "plastic_bottle_gallon", "-15% size, +12% speed and acceleration.", "It was cold in there.", {"size": -0.15, "speed%": 12.0, "accel%": 12.0}, 3)
	_item("petrol", "Other People's Petrol", Rarity.UNCOMMON, "metal_jerrycan", "Hitting somebody gives back 1% of your health, at most once every 4 seconds.", "They won't be needing it.", {"siphon": 0.01}, 3)
	_item("alarm_clock", "Alarm Clock", Rarity.UNCOMMON, "alarm_clock_01", "Using a special gives +30% fire rate for 4 seconds.", "Snooze button is missing. So is Snooze.", {"special_haste": 0.30})
	# Rare: builds start here.
	_item("bucket_battery", "Oil Lamp", Rarity.RARE, "vintage_oil_lamp", "+20% damage while your battery is above 70%.", "Rubbed it. Nothing came out. Phoned the number, nothing.", {"full_power": 0.20})
	_item("gas_mask", "Gas Mask", Rarity.RARE, "old_gas_mask", "Fire and acid do nothing to you, and puddles do not hold you. +40 health.", "Still smells of 1943.", {"hp": 40.0, "hazmat": 1.0}, 0)
	_item("mixtape", "Best of '84", Rarity.RARE, "portable_cassette_player", "Each kill gives +3% fire rate for 5 seconds, up to 10.", "Side B is just someone crying.", {"spree": 0.03})
	_item("gnome", "Garden Gnome", Rarity.RARE, "garden_gnome", "Rides on your roof and throws rocks that stun. Every fourth one is dynamite.", "He has done this before.", {"gnome": 1.0})
	_item("bull", "Bull", Rarity.RARE, "bull_head", "At nitro speed, take 30% less damage and ram for 60% more.", "He was fine with it.", {"bull": 1.0})
	_item("mousetraps", "Mousetraps", Rarity.RARE, "mousetrap", "Drops traps behind you while on nitro. They stun, and whoever was in one goes on bleeding.", "The cheese is real. Dale insisted.", {"traps": 1.0})
	_item("airbag", "Scatter Cushions", Rarity.RARE, "throw_pillows_01", "Once per wave, survive a killing blow and blast everything back.", "Fitted by a professional sofa.", {"airbag": 1.0}, 3)
	_item("accounting", "Creative Accounting", Rarity.RARE, "binder_notebook", "Earn 10% interest at every shop, up to $150.", "It's not fraud if it's in a folder.", {"interest": 0.10}, 3)
	_item("cooking_wine", "Cooking Wine", Rarity.RARE, "wine_bottles_01", "+20% damage. The car pulls to one side a bit.", "For the sauce.", {"dmg%": 20.0, "tipsy": 1.0})
	_item("cctv", "CCTV", Rarity.RARE, "security_camera_01", "Enemies within {22m} of you take 15% more damage from everyone.", "Smile. Or don't. You're dead.", {"marked": 0.15})
	_item("magnum", "Megaphone", Rarity.RARE, "Megaphone_01", "+35% knockback, and knocked enemies hurt each other.", "Point it at the problem.", {"knock%": 35.0, "bowling": 1.0})
	# Epic: loud.
	_item("missile_board", "Missile Brain", Rarity.EPIC, "retro_multimeter", "Every 7 seconds, 3 homing rockets.", "It knows where it is, because it knows where it isn't.", {"auto_missiles": 3.0})
	_item("concrete_cat", "Concrete Cat", Rarity.EPIC, "concrete_cat_statue", "+90 health. Being hit has a 25% chance to stun everything near you.", "Seven of nine lives remain. All heavy.", {"hp": 90.0, "stun_wave": 0.25})
	_item("stopped_watch", "Stopped Watch", Rarity.EPIC, "vintage_pocket_watch", "Your special holds one more charge.", "Right twice a day. Tonight, both times.", {"special_charges": 1.0}, 3)
	_item("moon_rock", "Moon Rock", Rarity.EPIC, "moon_rock_03", "Fall slower while holding jump. +25% damage in the air.", "Certificate of authenticity in crayon.", {"float": 1.0, "air_dmg": 0.25})
	_item("payphone", "Payphone", Rarity.EPIC, "korean_public_payphone_01", "Once per act, get back up at half health.", "Reversed the charges.", {"lives": 1.0}, 3)
	_item("flood_light", "Interrogation Lamp", Rarity.EPIC, "portable_searchlight", "Standing in your headlights: enemies take 30% more damage.", "We have ways of making you flammable.", {"headlight": 0.30})
	# Legendary: the run changes.
	_item("spare_key", "Spare Key to the Shop", Rarity.LEGENDARY, "gate_latch_01", "Everything costs 25% less. One free reroll per shop.", "Dale knows. Dale is tired.", {"price%": -25.0, "free_rerolls": 1.0}, 2)
	_item("katana", "Mall Katana", Rarity.LEGENDARY, "antique_katana_01", "Ramming finishes anything below 30% health. Flips throw a blade wave that leaves people bleeding.", "Folded over one thousand times. In shipping.", {"execute": 0.30, "blade_flip": 1.0}, 2)
	_item("hoard", "Pirate Retirement Plan", Rarity.LEGENDARY, "treasure_chest", "+6% damage for every $100 you are holding, up to +60%.", "Pays out on death. Somebody's.", {"hoard": 0.06})
	_item("chemistry", "Year 9 Chemistry Set", Rarity.LEGENDARY, "chemistry_set", "Fire and bleeding hurt two and a half times as much. Whoever you kill passes on what they had.", "Some of these are not in the periodic table.", {"dot%": 150.0, "contagion": 1.0})
	_item("player_two", "Player Two", Rarity.LEGENDARY, "gamepad", "Your main gun fires a second shot at 50% damage.", "It was never plugged in.", {"echo": 0.50})
	_item("skull", "Marble Bust of Dale", Rarity.LEGENDARY, "marble_bust_01", "+30% damage, +30% fire rate, -40% health.", "He commissioned it himself.", {"dmg%": 30.0, "rate%": 30.0, "hp%": -40.0})
	# Trophies: bosses only.
	_item("earls_hat", "Earl's Hat", Rarity.BOSS, "fishermans_hat", "+60% health. Press {use} in the air and you hit the ground like a building.", "Seventeen feet across. Still has the sweat.", {"hp%": 60.0, "slam%": 100.0, "slam": 1.0})
	_item("earls_smoke", "Earl's Last Smoke", Rarity.BOSS, "cigarette_case", "Everything near you is on fire.", "They do kill, you know.", {"aura_burn": 14.0})
	_item("earls_boot", "Earl's Boot", Rarity.BOSS, "vintage_crutches_01", "Ramming at nitro speed causes an explosion.", "Size four hundred.", {"ram_boom": 60.0})
	_item("rent_book", "The Rent Book", Rarity.BOSS, "clipboard", "Your kills pay $1 extra. Every 25 kills, another $1. It never stops.", "Everybody owes.", {"rent": 1.0})
	_item("antigrav", "Borrowed Anti-gravity", Rarity.BOSS, "vintage_spacecraft_instrument", "Jump as often as you like.", "Return by Tuesday.", {"air_jumps": 99.0})
	_item("saucer_tap", "Tractor Beam", Rarity.BOSS, "signal_flashlight", "Nitro drags enemies in behind you, screaming.", "Not for tractors.", {"drag": 1.0})
	_item("knife_drawer", "The Good Knives", Rarity.BOSS, "fish_knife", "Blades circle your car. Whoever they touch goes on bleeding.", "Not for cheese. We've talked about this.", {"orbit": 3.0})
	_item("dustins_heart", "Dustin's Battery", Rarity.BOSS, "battery_d", "Battery refills by itself, very fast. Nitro costs half.", "Still warm. Still beeping.", {"batt_regen": 14.0, "boost_cost%": -50.0})
	_item("receipt", "Proof of Purchase", Rarity.BOSS, "office_notepads", "+1 copy of every common item you own.", "Non-refundable. So are you.", {"dupe_commons": 1.0})


const TROPHIES: Dictionary[int, Array] = {
	0: ["earls_hat", "earls_smoke", "earls_boot"],
	1: ["rent_book", "antigrav", "saucer_tap"],
	2: ["knife_drawer", "dustins_heart", "receipt"],
}


static func item_ids(rarity: Rarity) -> Array[String]:
	var out: Array[String] = []
	for i: Item in items.values():
		if i.rarity == rarity:
			out.append(i.id)
	return out


# --- Enemies --------------------------------------------------------------------------------------------------------

class EnemyDef:
	var id := ""
	var name := ""
	var act := 0
	## walk, run, boom, shoot, lob, drive, drone, shield, leap, spit, abduct, brute, stride, bite, burrow, and those of FloorFolk
	## A leap's reach is how far it jumps, not how long its arms are.
	var brain := "walk"
	var hp := 30.0
	var speed := 4.0
	var radius := 0.5
	var height := 1.8
	var dmg := 8.0
	var reach := 2.2
	var windup := 0.45
	var cooldown := 1.4
	var cost := 1.0
	var cash := 4
	var mass := 0.08
	## Waves 0 to 3. The first wave this can turn up in.
	var from_wave := 0
	var weight := 10.0
	var limit := 200
	var elite := false
	var flies := false
	## What it is made of decides what comes out: flesh, metal, slime, bug, plastic, bone
	var stuff := "flesh"
	var resists := Element.NONE        ## The one element it takes a quarter less from.
	var models: Array[String] = []
	var scale := 1.0
	var shot_speed := 60.0
	var blinks := false                ## Is suddenly somewhere else when somebody comes at it, and suddenly in front of whoever drives away from it.
	var spring := 17.0                 ## How fast it flies when it jumps at somebody.
	var throws := false                ## Picks up a rock for those who keep their distance.
	var shot_dmg := 0.0                ## Per bullet, for those who also hit with something else. 0: `dmg`.
	var lunge := 0.0                   ## How fast it is over the last few metres when it makes up its mind. 0: it never does.
	var grabs := false                 ## Gets hold of a car and stays on it until it is shaken off.
	var hold := 0.0                    ## What that costs, per second.
	var pack := false                  ## Hunts with others: one howls, all of them go round you, and the one behind you jumps.
	var group := Vector2i.ZERO         ## How many turn up together. Zero: as many as others who think alike.
	var with := ""                      ## Whoever comes along with a pack of these, as soon as his first wave has come.
	var jaws := Vector3.ZERO           ## Holds on with its teeth, which are here in its model while it does.
	var voice := ""                    ## Its own sounds: voice_growl, voice_bite, voice_yelp, voice_howl.
	var index := 0

## Everybody on the map is this much bigger than their model. Bosses have their own size.
const FOE_SIZE := 1.1

static var enemies: Dictionary[String, EnemyDef] = {}
static var enemy_list: Array[EnemyDef] = []


static func _enemy(id: String, name: String, act: int, brain: String, models: Array[String], v: Dictionary) -> void:
	var e := EnemyDef.new()
	e.id = id
	e.name = name
	e.act = act
	e.brain = brain
	e.models = models
	for k: String in v:
		e.set(k, v[k])
	e.scale *= FOE_SIZE
	if e.reach < 8.0:
		e.reach *= FOE_SIZE                   # Longer arms. Guns shoot as far as before.
	e.index = enemy_list.size()
	enemies[id] = e
	enemy_list.append(e)


static func _build_enemies() -> void:
	# Act 1: Nowhere, Arizona
	_enemy("shambler", "Shambler", 0, "walk", ["shambler_a", "shambler_b", "shambler_c"],
		{"hp": 30.0, "speed": 6.4, "dmg": 11.0, "cost": 1.0, "cash": 4, "weight": 100.0, "lunge": 15.0, "grabs": true, "hold": 5.0})
	_enemy("sprinter", "Sprinter", 0, "run", ["sprinter"],
		{"hp": 24.0, "speed": 18.0, "dmg": 12.0, "cost": 1.6, "cash": 6, "from_wave": 1, "weight": 45.0, "windup": 0.25, "cooldown": 1.0, "lunge": 23.0, "grabs": true, "hold": 6.0})
	_enemy("coyote", "Coyote", 0, "leap", ["coyote"],
		{"hp": 40.0, "speed": 21.0, "dmg": 11.0, "radius": 0.75, "height": 1.25, "reach": 12.0, "cost": 2.0, "cash": 8, "from_wave": 1, "weight": 20.0, "limit": 14, "mass": 0.1, "windup": 0.3, "cooldown": 2.6,
			"grabs": true, "hold": 6.0, "pack": true, "group": Vector2i(3, 5), "jaws": Vector3(0.0, 1.26, -0.62), "voice": "coyote"})
	_enemy("bloater", "Bloater", 0, "boom", ["bloater"],
		{"hp": 85.0, "speed": 5.4, "dmg": 36.0, "radius": 0.9, "height": 2.0, "reach": 6.0, "cost": 3.0, "cash": 12, "from_wave": 1, "weight": 16.0, "mass": 0.25, "limit": 10, "windup": 0.6, "lunge": 11.0})
	_enemy("gunhand", "Gunhand", 0, "shoot", ["gunhand"],
		{"hp": 42.0, "speed": 6.0, "dmg": 4.4, "reach": 46.0, "cost": 2.2, "cash": 9, "weight": 20.0, "limit": 14, "windup": 0.6, "cooldown": 3.0, "shot_speed": 80.0})
	_enemy("dynamite_dan", "Dynamite Dan", 0, "lob", ["dynamite_dan"],
		{"hp": 48.0, "speed": 6.5, "dmg": 32.0, "reach": 38.0, "cost": 3.0, "cash": 13, "from_wave": 1, "weight": 14.0, "limit": 10, "windup": 0.7, "cooldown": 3.8})
	_enemy("buzzard", "Buzzard", 0, "drone", ["buzzard"],
		{"hp": 38.0, "speed": 20.0, "dmg": 1.9, "radius": 0.9, "height": 0.8, "reach": 32.0, "cost": 2.6, "cash": 11, "from_wave": 1, "weight": 11.0, "limit": 7, "flies": true, "stuff": "metal", "cooldown": 3.1, "windup": 0.35, "shot_speed": 70.0, "resists": Element.ELECTRIC})
	_enemy("rustler", "Rustler", 0, "drive", ["rustler"],
		{"hp": 170.0, "speed": 34.0, "dmg": 22.0, "shot_dmg": 2.4, "radius": 1.8, "height": 1.7, "reach": 40.0, "cost": 8.0, "cash": 34, "from_wave": 1, "weight": 9.0, "limit": 5, "mass": 0.9, "stuff": "metal", "cooldown": 1.6, "windup": 0.2})
	_enemy("sheriff", "The Sheriff", 0, "shield", ["sheriff"],
		{"hp": 620.0, "speed": 6.6, "dmg": 24.0, "radius": 1.1, "height": 2.6, "reach": 26.0, "cost": 22.0, "cash": 110, "from_wave": 2, "weight": 3.0, "limit": 2, "mass": 1.6, "elite": true, "windup": 0.8, "cooldown": 2.6, "scale": 1.12})
	_enemy("bait", "Bait", 0, "burrow", ["bait"],
		{"hp": 640.0, "speed": 20.0, "dmg": 34.0, "radius": 1.2, "height": 9.2, "reach": 10.0, "cost": 20.0, "cash": 95, "from_wave": 2, "weight": 3.0, "limit": 2, "mass": 3.0, "elite": true, "windup": 1.15, "cooldown": 2.4})
	# Act 2: Area 51 1/2
	_enemy("skitterer", "Skitterer", 1, "leap", ["skitterer"],
		{"hp": 30.0, "speed": 21.0, "dmg": 10.0, "radius": 0.8, "height": 0.9, "reach": 15.0, "spring": 25.0, "cost": 1.1, "cash": 5, "weight": 85.0, "stuff": "slime", "windup": 0.3, "cooldown": 1.5, "grabs": true, "hold": 5.0})
	_enemy("infected", "Infected", 1, "walk", ["infected_soldier", "infected_soldier_b", "infected_scientist"],
		{"hp": 46.0, "speed": 8.4, "dmg": 12.0, "cost": 1.3, "cash": 5, "weight": 70.0, "lunge": 21.0, "grabs": true, "hold": 6.0})
	_enemy("grey", "Grey", 1, "shoot", ["grey"],
		{"hp": 40.0, "speed": 7.0, "dmg": 6.0, "height": 1.6, "reach": 48.0, "cost": 2.2, "cash": 10, "weight": 26.0, "limit": 16, "stuff": "slime", "windup": 0.55, "cooldown": 2.4, "shot_speed": 58.0, "blinks": true})
	_enemy("spitter", "Spitter", 1, "spit", ["spitter"],
		{"hp": 90.0, "speed": 5.6, "dmg": 14.0, "radius": 1.1, "height": 1.5, "reach": 54.0, "cost": 3.4, "cash": 15, "from_wave": 0, "weight": 12.0, "limit": 7, "stuff": "slime", "windup": 0.8, "cooldown": 3.4})
	_enemy("abductor", "Abductor", 1, "abduct", ["abductor"],
		{"hp": 240.0, "speed": 18.0, "dmg": 14.0, "radius": 2.6, "height": 1.6, "reach": 9.0, "cost": 9.0, "cash": 42, "from_wave": 1, "weight": 7.0, "limit": 3, "flies": true, "stuff": "metal", "mass": 1.0, "cooldown": 6.0})
	_enemy("tall_one", "Tall One", 1, "brute", ["tall_one"],
		{"hp": 420.0, "speed": 11.0, "dmg": 32.0, "radius": 1.1, "height": 3.6, "reach": 4.6, "lunge": 19.0, "cost": 11.0, "cash": 55, "from_wave": 1, "weight": 5.0, "limit": 3, "mass": 1.3, "stuff": "slime", "windup": 0.7, "cooldown": 2.4, "throws": true})
	_enemy("strider", "Strider", 1, "stride", ["strider"],
		{"hp": 1150.0, "speed": 7.2, "dmg": 26.0, "shot_dmg": 3.6, "radius": 2.6, "height": 9.0, "reach": 72.0, "cost": 30.0, "cash": 160, "from_wave": 2, "weight": 2.6, "limit": 2, "mass": 3.0, "elite": true, "stuff": "metal", "windup": 1.2, "cooldown": 4.0, "resists": Element.FIRE})
	# Act 3: The Floor
	_enemy("roach", "Cockroach", 2, "roach", ["roach"],
		{"hp": 42.0, "speed": 18.5, "dmg": 15.0, "radius": 0.9, "height": 0.7, "reach": 8.0, "cost": 1.0, "cash": 5, "weight": 100.0, "stuff": "bug", "windup": 0.3, "cooldown": 1.6,
			"grabs": true, "hold": 8.0, "voice": "roach"})
	_enemy("spider", "Spider", 2, "spider", ["spider"],
		{"hp": 115.0, "speed": 12.0, "dmg": 28.0, "radius": 1.2, "height": 1.2, "reach": 12.0, "cost": 2.4, "cash": 11, "weight": 36.0, "limit": 24, "stuff": "bug", "windup": 0.5, "cooldown": 2.4,
			"voice": "spider"})
	_enemy("rifleman", "Plastic Rifleman", 2, "squad", ["plastic_soldier_rifle"],
		{"hp": 55.0, "speed": 7.5, "dmg": 15.0, "shot_dmg": 15.0, "radius": 0.45, "height": 1.8, "reach": 50.0, "cost": 1.8, "cash": 8, "weight": 42.0, "limit": 30, "mass": 0.03, "stuff": "plastic", "cooldown": 1.9, "shot_speed": 90.0,
			"with": "bazooka", "voice": "plastic"})
	# Never comes alone: one of them is with every squad from the second wave on. Whoever stands still for a volley gets a
	# bullet and the rocket, and in the last wave the weakest car survives just that.
	_enemy("bazooka", "Plastic Bazooka", 2, "squad", ["plastic_soldier_bazooka"],
		{"hp": 70.0, "speed": 7.5, "dmg": 28.0, "radius": 0.45, "height": 1.8, "reach": 50.0, "cost": 3.4, "cash": 15, "from_wave": 1, "weight": 0.0, "limit": 9, "mass": 0.03, "stuff": "plastic", "cooldown": 1.9, "shot_speed": 40.0,
			"group": Vector2i(1, 1), "voice": "plastic"})
	_enemy("fly", "Bluebottle", 2, "fly", ["fly"],
		{"hp": 48.0, "speed": 19.0, "dmg": 14.0, "radius": 0.75, "height": 1.25, "reach": 12.0, "cost": 1.8, "cash": 8, "weight": 24.0, "limit": 18, "flies": true, "mass": 0.06, "stuff": "bug", "cooldown": 1.5, "windup": 0.3,
			"grabs": true, "hold": 8.0, "group": Vector2i(3, 3), "voice": "fly"})
	_enemy("teeth", "Chatterteeth", 2, "teeth", ["teeth"],
		{"hp": 190.0, "speed": 18.0, "dmg": 28.0, "radius": 0.85, "height": 1.35, "reach": 7.5, "cost": 3.2, "cash": 15, "from_wave": 1, "weight": 20.0, "limit": 12, "mass": 0.3, "stuff": "plastic", "windup": 0.34, "cooldown": 1.2,
			"grabs": true, "hold": 12.0, "jaws": Vector3(0.0, 0.62, -0.56), "voice": "teeth"})
	_enemy("rat", "The Rat", 2, "rat", ["rat"],
		{"hp": 1700.0, "speed": 11.0, "dmg": 42.0, "radius": 1.45, "height": 3.4, "reach": 9.0, "cost": 30.0, "cash": 165, "from_wave": 2, "weight": 3.0, "limit": 2, "mass": 3.0, "elite": true, "windup": 0.7, "cooldown": 2.6,
			"voice": "rat"})


## Not everything that kills people has a name of its own.
const CULPRITS: Dictionary[String, String] = {"bullet": "a bullet", "blast": "an explosion", "rock": "a rock", "acid": "acid", "fire": "fire", "plasma": "plasma", "butt": "Big Earl's cigarette",
	"earl": "Big Earl", "wave": "Big Earl's footsteps", "kick": "Big Earl's boot", "rope": "Big Earl's rope", "hat": "a hat",
	"landlord": "the Landlord", "repossessed": "a repossession", "stamp": "an eviction", "letter": "a letter from the Landlord", "wall": "a wall",
	"gas": "the gas bill", "inspection": "an inspection of the property", "mower": "the grounds maintenance",
	"estate": "a falling block of flats", "tenants": "the neighbours' furniture", "edge": "the edge of the table"}


static func culprit(cause: String) -> String:
	return enemies[cause].name if enemies.has(cause) else str(CULPRITS.get(cause, "bad luck"))


## What one could have done about it. Everything here has to be true: somebody is going to try it.
const LESSONS: Dictionary[String, String] = {
	"shambler": "Slow, until you stop. If one holds on to you, spin on the spot or hit the nitro.",
	"sprinter": "Once he has jumped he can hardly turn. Go sideways, not away.",
	"coyote": "The one you are not looking at jumps first. When one of them howls, shoot that one.",
	"bloater": "Shoot him from far away. Best while his friends are standing next to him.",
	"gunhand": "He stops to aim, and he sees which way you are turning. Turn the other way, or put him under your wheels.",
	"dynamite_dan": "The ring is where it lands. It is not a parking space.",
	"buzzard": "It aims at where you are going. Stop going there, and get it out of the air early.",
	"rustler": "He wants to ram you. Let him miss, then he is in front of your guns.",
	"sheriff": "His shield only covers the front. Get behind him, or bring something that explodes.",
	"bait": "It comes up where you are about to be. When the sand moves: brake, or turn hard.",
	"skitterer": "They jump from further than you think. Keep them in front of you and do not slow down.",
	"infected": "Shamblers on a salary. If one holds on to you, spin on the spot or hit the nitro.",
	"grey": "Two times out of three it sees you coming and is gone. Shoot it instead.",
	"spitter": "The puddle goes on eating when the spit is over. Round it, not through it.",
	"abductor": "Out of the light, sideways, with nitro. Or shoot it until it lets go.",
	"tall_one": "Far away he throws things. Close up he throws himself. Do not drive in straight lines at either.",
	"strider": "The thin line says who is next. What follows is slower than you are, if you are moving.",
	"bullet": "Somebody had time to aim. Do not give him that.",
	"blast": "Whatever has a ring round it goes off. Be somewhere else.",
	"rock": "Roofs are not out of reach. They have arms.",
	"acid": "Round it, not through it.",
	"fire": "It goes on burning where it lies. So do you.",
	"plasma": "It flies slower than a bullet. You can drive out of its way.",
	"earl": "Look at his hands and feet. What he has lifted comes down where you are.",
	"wave": "Jump when the ring gets to you. One short press is enough.",
	"kick": "He only kicks what is in front of him. Stay behind his heels.",
	"rope": "Jump when it comes round. It comes round more than once.",
	"hat": "It comes back. It always comes back.",
	"butt": "The ring is where he flicks it. It goes on burning there.",
	"landlord": "The red lines know where your turn ends. Turn the other way, or shoot the guns off him.",
	"repossessed": "The light needs a second before it takes hold. Be out of it by then.",
	"stamp": "The print on the ground says where. You have about a second.",
	"letter": "They lie there until somebody drives over them. Do not be somebody.",
	"wall": "It was there before you were. Lift off, turn, then nitro.",
	"gas": "One ring is where you will be, the next one where you are. Do something else every time.",
	"inspection": "Get behind something solid. Where the red light does not reach you are safe.",
	"mower": "Where the red carpet lies he is going to be. Get off it sideways, or put a hangar between you.",
	"estate": "When his boilers are gone he comes down. Do not wait under him.",
	"tenants": "Every ring is a piece of furniture. Drive between them.",
	"edge": "It is a table. It ends.",
}


static func lesson(cause: String) -> String:
	return LESSONS.get(cause, "")


# --- Acts -----------------------------------------------------------------------------------------------------------

const ACTS: Array[Dictionary] = [
	{"id": "desert", "name": "Nowhere, Arizona", "sub": "Dale has never been to America.", "boss": "earl", "boss_name": "Big Earl", "boss_sub": "Has been standing there the whole time", "amb": "amb_desert"},
	{"id": "area", "name": "Area 51½", "sub": "The half is the bit they don't talk about.", "boss": "landlord", "boss_name": "The Landlord", "boss_sub": "Here about the rent", "amb": "amb_alien_night"},
	{"id": "floor", "name": "The Floor", "sub": "Last swept in 2009.", "boss": "dustin", "boss_name": "Dustin", "boss_sub": "Somebody taped knives to him. Nobody is saying who", "amb": "amb_floor"},
]
## Acts that have a map, a crowd and a boss of their own. After the last one it starts again, only worse.
const BOSSES_FIGHT := true              ## Switched off they stay statues, and the act ends after its last wave.
const ACTS_BUILT := 2
## Without what it takes to clear up afterwards: nobody leaves before the last one is dead.
const WAVE_SECS: Array[float] = [65.0, 80.0, 92.0, 105.0]
const SHOP_SECS: Array[float] = [45.0, 45.0, 45.0, 50.0]


# --- Cosmetics ------------------------------------------------------------------------------------------------------

class Cosmetic:
	var id := ""
	var slot := ""
	var name := ""
	var rarity := Rarity.COMMON
	var look: Dictionary = {}

static var skins: Dictionary[String, Cosmetic] = {}


static func _skin(id: String, slot: String, name: String, rarity: Rarity, look := {}) -> void:
	var s := Cosmetic.new()
	s.id = id
	s.slot = slot
	s.name = name
	s.rarity = rarity
	s.look = look
	skins[id] = s


static func _build_skins() -> void:
	# look: mode of the paint shader plus colours. See vfx/car_paint.gdshader.
	_skin("paint_factory", "paint", "Factory Regret", Rarity.COMMON, {})
	_skin("paint_primer", "paint", "Primer, Forever", Rarity.COMMON, {"mode": 0, "a": "6b6a66", "b": "4a4946", "metal": 0.0, "rough": 0.8})
	_skin("paint_brown", "paint", "Seventies Brown", Rarity.COMMON, {"mode": 1, "a": "5b3218", "b": "d98a2b", "rough": 0.35})
	_skin("paint_white", "paint", "Van White", Rarity.COMMON, {"mode": 0, "a": "d9d6cc", "b": "8b8676", "rough": 0.4})
	_skin("paint_olive", "paint", "Surplus", Rarity.COMMON, {"mode": 0, "a": "4c5230", "b": "2d3020", "rough": 0.75})
	_skin("paint_police", "paint", "Not Police", Rarity.UNCOMMON, {"mode": 2, "a": "14161a", "b": "dcdcd6", "rough": 0.25})
	_skin("paint_flames", "paint", "Obvious Flames", Rarity.UNCOMMON, {"mode": 3, "a": "0f0d0c", "b": "ff6a13", "rough": 0.2})
	_skin("paint_camo", "paint", "You Can Still See Me", Rarity.UNCOMMON, {"mode": 4, "a": "6a6a45", "b": "2f3320", "rough": 0.7})
	_skin("paint_rust", "paint", "Barn Find", Rarity.UNCOMMON, {"mode": 5, "a": "3f6b70", "b": "7a3b1a", "rough": 0.7})
	_skin("paint_taxi", "paint", "Fare Dodger", Rarity.UNCOMMON, {"mode": 6, "a": "f0b41c", "b": "121212", "rough": 0.35})
	_skin("paint_candy", "paint", "Midlife Crisis Red", Rarity.RARE, {"mode": 0, "a": "a00712", "b": "3a0004", "metal": 0.75, "rough": 0.14, "flake": 1.0})
	_skin("paint_midnight", "paint", "Three A.M.", Rarity.RARE, {"mode": 0, "a": "0a1a46", "b": "32106b", "metal": 0.85, "rough": 0.16, "flake": 1.0, "shift": 1.0})
	_skin("paint_carbon", "paint", "Carbon Fibre (Sticker)", Rarity.RARE, {"mode": 7, "a": "15161a", "b": "2b2d33", "metal": 0.3, "rough": 0.2})
	_skin("paint_wood", "paint", "Estate Agent", Rarity.RARE, {"mode": 8, "a": "6b3d1c", "b": "2f1708", "rough": 0.3})
	_skin("paint_chrome", "paint", "Vanity", Rarity.EPIC, {"mode": 0, "a": "e8e8ea", "b": "c9ccd2", "metal": 1.0, "rough": 0.04})
	_skin("paint_oil", "paint", "Puddle at a Petrol Station", Rarity.EPIC, {"mode": 9, "a": "0c0c10", "b": "4020a0", "metal": 0.9, "rough": 0.12, "shift": 1.0})
	_skin("paint_blood", "paint", "Rush Hour", Rarity.EPIC, {"mode": 10, "a": "cfc8b6", "b": "6b0808", "rough": 0.35})
	_skin("paint_gold", "paint", "Tax Evasion", Rarity.LEGENDARY, {"mode": 0, "a": "e8a82e", "b": "a05a10", "metal": 1.0, "rough": 0.12, "flake": 0.6})
	_skin("paint_lava", "paint", "Overheating", Rarity.LEGENDARY, {"mode": 11, "a": "120b09", "b": "ff4a0a", "rough": 0.6, "glow": 3.0})
	_skin("paint_void", "paint", "The Loan", Rarity.LEGENDARY, {"mode": 12, "a": "020108", "b": "7a3bff", "rough": 0.2, "glow": 2.0})
	_skin("wheel_stock", "wheel", "Stock", Rarity.COMMON, {"rim": "9a9a9a", "rough": 0.35})
	_skin("wheel_black", "wheel", "Blacked Out", Rarity.COMMON, {"rim": "151515", "rough": 0.4})
	_skin("wheel_white", "wheel", "Steelies", Rarity.COMMON, {"rim": "cfcac0", "rough": 0.5, "metal": 0.0})
	_skin("wheel_red", "wheel", "Red Ones Go Faster", Rarity.UNCOMMON, {"rim": "a3140e", "rough": 0.3, "metal": 0.4})
	_skin("wheel_chrome", "wheel", "Twenty-twos", Rarity.RARE, {"rim": "f0f0f2", "rough": 0.04})
	_skin("wheel_gold", "wheel", "Hundred Spokes", Rarity.EPIC, {"rim": "e2a030", "rough": 0.12})
	_skin("wheel_plasma", "wheel", "Illegal in Kent", Rarity.LEGENDARY, {"rim": "35d6ff", "rough": 0.2, "glow": 3.0})
	_skin("topper_none", "topper", "Bare Aerial", Rarity.COMMON, {})
	_skin("topper_flag", "topper", "Orange Flag", Rarity.COMMON, {"model": "flag", "a": "ff6a13"})
	_skin("topper_dice", "topper", "Fluffy Dice", Rarity.UNCOMMON, {"model": "dice"})
	_skin("topper_duck", "topper", "Emotional Support Duck", Rarity.UNCOMMON, {"model": "rubber_duck_toy"})
	_skin("topper_skull", "topper", "Bull", Rarity.RARE, {"model": "bull_head"})
	_skin("topper_gnome", "topper", "Tiny Gnome", Rarity.RARE, {"model": "garden_gnome"})
	_skin("topper_dale", "topper", "Dale", Rarity.EPIC, {"model": "marble_bust_01"})
	_skin("topper_crown", "topper", "Employee of the Month", Rarity.LEGENDARY, {"model": "crown", "a": "ffb52e"})
	_skin("glow_none", "glow", "No Underglow", Rarity.COMMON, {})
	_skin("glow_blue", "glow", "Car Park Blue", Rarity.UNCOMMON, {"a": "2a6bff"})
	_skin("glow_red", "glow", "Brake Fluid", Rarity.UNCOMMON, {"a": "ff2010"})
	_skin("glow_green", "glow", "Reactor", Rarity.RARE, {"a": "7dff2a"})
	_skin("glow_pink", "glow", "Kebab Shop Pink", Rarity.RARE, {"a": "ff3fb0"})
	_skin("glow_party", "glow", "Seizure Warning", Rarity.LEGENDARY, {"a": "ffffff", "cycle": 1.0})
	_skin("horn_a", "horn", "Standard Horn", Rarity.COMMON, {"sfx": "horn_a"})
	_skin("horn_b", "horn", "Lorry", Rarity.COMMON, {"sfx": "horn_b"})
	_skin("horn_c", "horn", "Sad Clown", Rarity.UNCOMMON, {"sfx": "horn_c"})
	_skin("horn_d", "horn", "Ice Cream, Slowed Down", Rarity.UNCOMMON, {"sfx": "horn_d"})
	_skin("horn_e", "horn", "La Something", Rarity.RARE, {"sfx": "horn_e"})
	_skin("horn_f", "horn", "Goat", Rarity.RARE, {"sfx": "horn_f"})
	_skin("horn_g", "horn", "Foghorn", Rarity.EPIC, {"sfx": "horn_g"})
	_skin("horn_h", "horn", "The Trombone Incident", Rarity.LEGENDARY, {"sfx": "horn_h"})


const SKIN_SLOTS: Array[String] = ["paint", "wheel", "topper", "glow", "horn"]


static func skins_for(slot: String) -> Array[Cosmetic]:
	var out: Array[Cosmetic] = []
	for s: Cosmetic in skins.values():
		if s.slot == slot:
			out.append(s)
	return out


static func random_outfit(seed_: int) -> Dictionary:
	var r := RandomNumberGenerator.new()
	r.seed = hash(seed_ * 7919 + 13)
	var out := {}
	for slot in SKIN_SLOTS:
		var all := skins_for(slot)
		out[slot] = all[r.randi() % all.size()].id
	return out


static func _static_init() -> void:
	_build_cars()
	_build_guns()
	_build_items()
	_build_enemies()
	_build_skins()


# --- Luck -----------------------------------------------------------------------------------------------------------

## Chance of each rarity, common to legendary. `quality` goes up through the run and with luck items.
static func rarity_weights(quality: float) -> Array[float]:
	var q := maxf(quality, 0.0)
	return [100.0 / (1.0 + q * 0.55), 34.0 + 5.0 * q, 11.0 + 6.0 * q, 2.6 + 2.9 * q, 0.5 + 0.95 * q]


## The same for what is in a crate: never common, and most of the time not much better than that. The card says so.
static func crate_weights(quality: float) -> Array[float]:
	var q := maxf(quality, 0.0)
	return [0.0, 72.0, 20.0 + 3.0 * q, 4.2 + 1.2 * q, 1.1 + 0.35 * q]


static func roll_rarity(rng: RandomNumberGenerator, quality: float, at_least := Rarity.COMMON) -> Rarity:
	var w := rarity_weights(quality)
	for i in at_least:
		w[i] = 0.0
	return pick_rarity(rng, w)


static func pick_rarity(rng: RandomNumberGenerator, w: Array[float]) -> Rarity:
	var total := 0.0
	for x in w:
		total += x
	var at := rng.randf() * total
	var last := 0
	for i in w.size():
		if w[i] > 0.0:
			last = i
			at -= w[i]
			if at < 0.0:
				break
	return last as Rarity
