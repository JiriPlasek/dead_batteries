class_name Shop
extends RefCounted
## What lies on the counter for one player, what it costs and what happens when they point at it. No pictures in here:
## ui/shop_ui.gd shows it to people, the host uses it directly for bots. Runs on the machine that owns the car.

signal changed

class Offer:
	var kind := "item"                ## gun or item
	var id := ""
	var price := 0
	var sold := false
	var kept := false

	func rarity() -> Content.Rarity:
		return Content.guns[id].rarity if kind == "gun" else Content.items[id].rarity

const GUNS := 2
const ITEMS := 3

var slot := -1
var visit := -1                        ## How many shops this player has been to.
var offers: Array[Offer] = []
var rerolls := 0
var free := 0
var crates_bought := 0
var rng := RandomNumberGenerator.new()


func _init(slot_: int, seed_: int) -> void:
	slot = slot_
	rng.seed = seed_


func build() -> Build:
	return Game.cars.builds.get(slot)


func money() -> int:
	return Game.run.money_of(slot)


# --- What things cost -------------------------------------------------------------------------------------------------

## Everything gets dearer as the night goes on. Dale calls it atmosphere.
func inflation() -> float:
	return 1.0 + 0.14 * visit


func _round(v: float) -> int:
	return maxi(5, roundi(v / 5.0) * 5)


func price_for(kind: String, id: String) -> int:
	var b := build()
	if kind == "gun":
		var base := float(Content.guns[id].price)
		var at := owned(id)
		if at >= 0:
			base *= 0.75 + 0.3 * b.guns[at].mk
		return _round(base * inflation() * b.price)
	return _round(Content.items[id].price * inflation() * b.price)


func reroll_price() -> int:
	if free > 0:
		return 0
	return _round((10.0 + 5.0 * visit) * pow(1.45, rerolls) * build().price)


func crate_price() -> int:
	return _round(75.0 * inflation() * (1.0 + 0.25 * crates_bought) * build().crate * build().price)


func repair_price() -> int:
	var c := Game.cars.get_car(slot)
	if c == null:
		return 0
	var gone := 1.0 - clampf(c.hp / maxf(c.max_hp(), 1.0), 0.0, 1.0)
	return _round(70.0 * gone * inflation() * build().price) if gone > 0.01 else 0


# --- What is on offer -------------------------------------------------------------------------------------------------

func quality() -> float:
	return 0.15 + 0.42 * visit + build().fx("luck")


## Which mount already carries this gun and could still be improved, or -1.
func owned(id: String) -> int:
	var b := build()
	for i in b.guns.size():
		if b.guns[i].id == id and b.guns[i].mk < Build.MAX_MK:
			return i
	return -1


## A new visit: what was kept stays, the rest is new.
func open() -> void:
	visit += 1
	rerolls = 0
	crates_bought = 0
	free = int(build().fx("free_rerolls"))
	_deal()


func reroll() -> bool:
	var p := reroll_price()
	if money() < p:
		return false
	if free > 0:
		free -= 1
	else:
		Game.run.spend(slot, p)
		rerolls += 1
	_deal()
	return true


func _deal() -> void:
	var old := offers
	offers = []
	for i in GUNS + ITEMS:
		if i < old.size() and old[i].kept and not old[i].sold:
			offers.append(old[i])
			continue
		var o := Offer.new()
		o.kind = "gun" if i < GUNS else "item"
		for t in 24:
			o.id = _roll_gun() if o.kind == "gun" else _roll_item()
			if not offers.any(func(x: Offer) -> bool: return x.id == o.id):
				break
		o.price = price_for(o.kind, o.id)
		offers.append(o)
	changed.emit()


func _roll_gun() -> String:
	var b := build()
	# Something for what you already have comes up often: five of a kind should be a plan, not a miracle.
	if rng.randf() < 0.42:
		var mine: Array[String] = []
		for m in b.guns:
			if m.mk < Build.MAX_MK:
				mine.append(m.id)
		if not mine.is_empty():
			return mine[rng.randi() % mine.size()]
	return roll_gun(rng, quality())


func _roll_item() -> String:
	return roll_item(rng, quality(), build())


static func roll_gun(r: RandomNumberGenerator, q: float, at_least := Content.Rarity.COMMON) -> String:
	for t in 20:
		var pool := Content.gun_ids(Content.roll_rarity(r, q, at_least)).filter(func(id: String) -> bool: return GunModel.exists(id))
		if not pool.is_empty():
			return pool[r.randi() % pool.size()]
	return "nail_gun"


static func roll_item(r: RandomNumberGenerator, q: float, b: Build, at_least := Content.Rarity.COMMON) -> String:
	for t in 20:
		var pool := Content.item_ids(Content.roll_rarity(r, q, at_least)).filter(func(id: String) -> bool:
			return not Perks.LATER.has(id) and (Content.items[id].cap == 0 or b.count(id) < Content.items[id].cap))
		if not pool.is_empty():
			return pool[r.randi() % pool.size()]
	return "tape"


# --- Buying -----------------------------------------------------------------------------------------------------------

## Where a gun would go. -1: every mount is taken, something has to come off first.
func place_for(id: String) -> int:
	var at := owned(id)
	return at if at >= 0 else build().slot_for_gun(id)


func can_pay(o: Offer) -> bool:
	return not o.sold and money() >= o.price


## `at` says which gun comes off when all mounts are full. True when it was bought.
func buy(o: Offer, at := -1) -> bool:
	if not can_pay(o):
		return false
	if o.kind == "gun":
		var to := place_for(o.id)
		if to < 0:
			if at < 0:
				return false
			to = at
	Game.run.spend(slot, o.price)
	o.sold = true
	o.kept = false
	give(o.kind, o.id, at)
	# Prices of the rest can change: discounts, or the same gun one mark further on.
	for x in offers:
		if not x.sold:
			x.price = price_for(x.kind, x.id)
	changed.emit()
	return true


## Bolts something on, wherever it came from. Returns the mount for guns, -1 for items or when there was no room.
func give(kind: String, id: String, at := -1) -> int:
	var b := Build.unpack(build().pack())
	var to := -1
	if kind == "gun":
		to = place_for(id)
		if to < 0:
			to = at
			if to < 0:
				return -1
			Game.run.spend(slot, -b.sell_value(to))
		b.add_gun(id, to)
	else:
		b.add_item(id)
	_wear(b)
	return to


## For prizes nobody turns down: when every mount is taken, the cheapest gun makes room.
func force(kind: String, id: String) -> void:
	var at := -1
	if kind == "gun" and place_for(id) < 0:
		var low := INF
		var b := build()
		for i in b.guns.size():
			if b.sell_value(i) < low:
				low = b.sell_value(i)
				at = i
	give(kind, id, at)


func sell(at: int) -> bool:
	var b := Build.unpack(build().pack())
	if at < 0 or at >= b.guns.size() or b.guns.size() < 2:
		return false
	Game.run.spend(slot, -b.sell_value(at))
	b.guns.remove_at(at)
	_wear(b)
	changed.emit()
	return true


## Swaps the gun you aim with one that aims itself.
func promote(at: int) -> void:
	var b := Build.unpack(build().pack())
	if at <= 0 or at >= b.guns.size():
		return
	b.promote(at)
	_wear(b)
	changed.emit()


func _wear(b: Build) -> void:
	var c := Game.cars.get_car(slot)
	var before := c.max_hp() if c else 0.0
	Game.cars.builds[slot] = b
	Game.cars.tell_build(slot)
	if c and c.max_hp() > before and c.alive:
		c.hp = minf(c.hp + c.max_hp() - before, c.max_hp())


func repair() -> bool:
	var p := repair_price()
	var c := Game.cars.get_car(slot)
	if c == null or p <= 0 or money() < p:
		return false
	Game.run.spend(slot, p)
	c.hp = c.max_hp()
	changed.emit()
	return true


# --- Crates -------------------------------------------------------------------------------------------------------------

func buy_crate() -> bool:
	var p := crate_price()
	if money() < p:
		return false
	Game.run.spend(slot, p)
	crates_bought += 1
	Game.run.crates[slot] = int(Game.run.crates.get(slot, 0)) + 1
	changed.emit()
	return true


## Takes one crate off the pile and says what was in it. Nothing is bolted on yet.
func open_crate() -> Offer:
	if int(Game.run.crates.get(slot, 0)) <= 0:
		return null
	Game.run.crates[slot] -= 1
	var o := Offer.new()
	var q := quality() * 1.25 + 0.9
	var least := Content.Rarity.UNCOMMON
	o.kind = "gun" if rng.randf() < 0.32 else "item"
	o.id = roll_gun(rng, q, least) if o.kind == "gun" else roll_item(rng, q, build(), least)
	o.price = scrap_value(o)
	return o


static func scrap_value(o: Offer) -> int:
	var base := Content.guns[o.id].price if o.kind == "gun" else Content.items[o.id].price
	return maxi(5, roundi(base * 0.4 / 5.0) * 5)


# --- People who cannot read ---------------------------------------------------------------------------------------------

## A bot goes shopping: opens its crates, improves what it has, then buys the best thing it can afford.
func shop_like_a_bot() -> void:
	while int(Game.run.crates.get(slot, 0)) > 0:
		var o := open_crate()
		if o and (o.kind == "item" or place_for(o.id) >= 0):
			give(o.kind, o.id)
		elif o:
			Game.run.spend(slot, -o.price)
	var c := Game.cars.get_car(slot)
	if c and c.hp < c.max_hp() * 0.5:
		repair()
	for round_ in 3:
		var best: Offer = null
		var score := 0.0
		for o in offers:
			if not can_pay(o) or (o.kind == "gun" and place_for(o.id) < 0):
				continue
			var s := 1.0 + o.rarity() * 0.8 + rng.randf()
			if o.kind == "gun":
				s += 1.6 if owned(o.id) >= 0 else 0.9
			if s > score:
				score = s
				best = o
		if best:
			buy(best)
		elif money() > reroll_price() * 4 and round_ < 2:
			reroll()
